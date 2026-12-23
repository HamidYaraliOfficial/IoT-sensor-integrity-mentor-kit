"""Optional PostgreSQL persistence adapter for production-like integration tests.

The adapter intentionally mirrors the SQLiteStore's core ingestion contract.
It does not enable TimescaleDB extensions or hypertables; those require a
separate deployment decision and workload-specific validation.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .monitoring_records import decode_monitoring_snapshot, normalize_monitoring_report
from .trust_monitoring_records import (
    decode_trust_calibration_snapshot,
    normalize_trust_calibration_report,
)
from .outbox_records import decode_outbox_event, prepare_outbox_records
from .online_stream_records import (
    OnlineStreamStateConflictError,
    decode_online_stream_event,
    decode_online_stream_state,
    prepare_online_stream_event,
    prepare_online_stream_state,
)

from .online_state_records import (
    OnlineMonitorStateConflictError,
    decode_online_monitor_state,
    normalize_expected_revision,
    prepare_online_monitor_state,
)


_REQUIRED_COLUMNS = {
    "timestamp",
    "received_at",
    "event_time",
    "sensor_id",
    "device_id",
    "sensor_type",
    "value",
    "unit",
    "sequence_number",
}
_TIME_COLUMNS = ("timestamp", "received_at", "event_time")


class PostgresStore:
    """PostgreSQL store with transactional inserts and parameterized SQL.

    Install the optional dependency with `pip install -e ".[database]"`.
    Supply a SQLAlchemy URL or set IOT_POSTGRES_URL. Secrets must be injected
    by the runtime environment or a secret manager, never committed to Git.
    """

    def __init__(self, url: str | None = None) -> None:
        try:
            from sqlalchemy import create_engine, text
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError(
                "PostgreSQL support requires the optional 'database' extra"
            ) from exc

        dsn = url or os.getenv("IOT_POSTGRES_URL")
        if not dsn:
            raise ValueError("Provide url or set IOT_POSTGRES_URL")
        self._text = text
        self._engine = create_engine(
            dsn,
            pool_pre_ping=True,
            pool_recycle=1800,
            future=True,
        )

    def initialize(self) -> None:
        """Create the version-controlled PostgreSQL schema if it is absent."""
        schema_path = Path(__file__).with_name("schema_postgres.sql")
        statements = [
            statement.strip()
            for statement in schema_path.read_text(encoding="utf-8").split(";")
            if statement.strip()
        ]
        with self._engine.begin() as connection:
            for statement in statements:
                connection.exec_driver_sql(statement)

    def health_check(self) -> dict[str, Any]:
        """Check connectivity and confirm that the required schema is migrated."""
        required_tables = (
            "devices",
            "sensors",
            "scenarios",
            "sensor_measurements",
            "attack_events",
            "attack_event_sensors",
            "detection_results",
            "system_logs",
            "model_monitoring_snapshots",
            "trust_calibration_monitoring_snapshots",
            "online_monitor_states",
            "online_stream_states",
            "online_stream_events",
            "online_event_outbox",
        )
        with self._engine.connect() as connection:
            version = connection.execute(
                self._text("SELECT version()")
            ).scalar_one()
            table_checks = connection.execute(
                self._text(
                    """
                    SELECT
                        to_regclass('public.devices') IS NOT NULL
                        AND to_regclass('public.sensors') IS NOT NULL
                        AND to_regclass('public.scenarios') IS NOT NULL
                        AND to_regclass('public.sensor_measurements') IS NOT NULL
                        AND to_regclass('public.attack_events') IS NOT NULL
                        AND to_regclass('public.attack_event_sensors') IS NOT NULL
                        AND to_regclass('public.detection_results') IS NOT NULL
                        AND to_regclass('public.system_logs') IS NOT NULL
                        AND to_regclass('public.model_monitoring_snapshots') IS NOT NULL
                        AND to_regclass('public.trust_calibration_monitoring_snapshots') IS NOT NULL
                        AND to_regclass('public.online_monitor_states') IS NOT NULL
                        AND to_regclass('public.online_stream_states') IS NOT NULL
                        AND to_regclass('public.online_stream_events') IS NOT NULL
                        AND to_regclass('public.online_event_outbox') IS NOT NULL
                        AND EXISTS (
                            SELECT 1
                            FROM information_schema.columns
                            WHERE table_schema = current_schema()
                              AND table_name = 'model_monitoring_snapshots'
                              AND column_name = 'model_artifact_sha256'
                        )
                    """
                )
            ).scalar_one()
        if not table_checks:
            raise RuntimeError(
                "PostgreSQL schema is incomplete; run Alembic migrations "
                "with the schema-owner account before starting the API"
            )
        return {
            "status": "ok",
            "postgres_version": str(version),
            "required_tables": len(required_tables),
        }

    def _insert_security_event(self, connection: Any, event: Any) -> int:
        """Insert an audit event on an existing database transaction."""
        statement = self._text(
            """INSERT INTO system_logs
            (occurred_at, level, event_type, device_id, request_id, message)
            VALUES (:occurred_at, :level, :event_type, :device_id, :request_id, :message)
            RETURNING log_id"""
        )
        log_id = connection.execute(
            statement,
            {
                "occurred_at": event.occurred_at_utc(),
                "level": event.level,
                "event_type": event.event_type,
                "device_id": event.actor_device_id,
                "request_id": event.request_id,
                "message": event.to_message(),
            },
        ).scalar_one()
        return int(log_id)

    def record_security_event(self, event: Any) -> int:
        """Persist a structured authorization decision without storing credentials."""
        with self._engine.begin() as connection:
            return self._insert_security_event(connection, event)

    @staticmethod
    def _timestamp(value: Any, column: str) -> datetime:
        parsed = pd.to_datetime(value, utc=True, errors="raise")
        if pd.isna(parsed):
            raise ValueError(f"{column} contains a missing timestamp")
        return parsed.to_pydatetime()

    def store_dataframe(
        self,
        data: pd.DataFrame,
        *,
        generator_version: str = "0.1.0",
        random_seed: int = 42,
        security_event: Any | None = None,
        outbox_events: list[dict[str, Any]] | None = None,
    ) -> int:
        """Persist measurements and optional synthetic attack-event metadata.

        When supplied, the security audit event is committed atomically with
        the measurement batch in the same PostgreSQL transaction.

        All rows are inserted in one database transaction. Source identity and
        sequence duplicates are deliberately retained to preserve replay
        evidence. Input data is copied and never mutated.
        """
        missing = _REQUIRED_COLUMNS - set(data.columns)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
        if data.empty:
            raise ValueError("data cannot be empty")

        frame = data.copy(deep=True)
        for column in _TIME_COLUMNS:
            frame[column] = pd.to_datetime(frame[column], utc=True, errors="raise")
            if frame[column].isna().any():
                raise ValueError(f"{column} contains missing timestamps")

        numeric_values = pd.to_numeric(frame["value"], errors="coerce")
        if numeric_values.isna().any() or not numeric_values.map(
            lambda value: pd.notna(value) and float("-inf") < float(value) < float("inf")
        ).all():
            raise ValueError("value contains invalid or non-finite numeric entries")
        frame["value"] = numeric_values.astype(float)

        for column in ("sensor_id", "device_id", "sensor_type", "unit"):
            if frame[column].isna().any() or frame[column].astype(str).str.strip().eq("").any():
                raise ValueError(f"{column} contains empty values")

        now = datetime.now(timezone.utc)
        prepared_outbox = prepare_outbox_records(outbox_events, created_at=now)
        if "scenario_id" not in frame.columns:
            frame["scenario_id"] = "unspecified"
        else:
            frame["scenario_id"] = (
                frame["scenario_id"]
                .fillna("unspecified")
                .astype(str)
                .str.strip()
                .replace("", "unspecified")
            )
        scenario_ids = frame["scenario_id"].unique().tolist()

        device_rows = [
            {"device_id": str(device_id), "device_name": str(device_id), "created_at": now}
            for device_id in frame["device_id"].drop_duplicates().tolist()
        ]
        sensor_frame = frame[
            ["sensor_id", "device_id", "sensor_type", "unit"]
        ].drop_duplicates()
        if sensor_frame.groupby("sensor_id").size().gt(1).any():
            raise ValueError(
                "A sensor_id must have one device_id, sensor_type and unit per batch"
            )
        sensor_rows = [
            {
                "sensor_id": str(row.sensor_id),
                "device_id": str(row.device_id),
                "sensor_type": str(row.sensor_type),
                "unit": str(row.unit),
                "created_at": now,
            }
            for row in sensor_frame.itertuples(index=False)
        ]
        scenario_rows = [
            {
                "scenario_id": scenario_id,
                "scenario_name": scenario_id,
                "generator_version": generator_version,
                "random_seed": int(random_seed),
                "configuration_json": json.dumps(
                    {"source": "PostgresStore.store_dataframe"},
                    ensure_ascii=False,
                ),
                "created_at": now,
            }
            for scenario_id in scenario_ids
        ]

        event_rows: list[dict[str, Any]] = []
        event_sensor_rows: list[dict[str, str]] = []
        if {"attack_event_id", "label", "attack_type"}.issubset(frame.columns):
            labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
            event_frame = frame.loc[
                labels.eq(1) & frame["attack_event_id"].notna()
            ]
            for event_id, group in event_frame.groupby("attack_event_id", sort=False):
                attack_type_value = group["attack_type"].iloc[0]
                if pd.isna(attack_type_value) or not str(attack_type_value).strip():
                    raise ValueError(
                        f"Attack event {event_id!r} is missing attack_type"
                    )
                event_rows.append(
                    {
                        "attack_event_id": str(event_id),
                        "scenario_id": str(group["scenario_id"].iloc[0]),
                        "attack_type": str(attack_type_value),
                        "start_time": group["event_time"].min().to_pydatetime(),
                        "end_time": group["event_time"].max().to_pydatetime(),
                        "description": "Synthetic educational attack event",
                        "ground_truth_status": "known",
                    }
                )
                for sensor_id in group["sensor_id"].astype(str).unique():
                    event_sensor_rows.append(
                        {"attack_event_id": str(event_id), "sensor_id": sensor_id}
                    )

        measurement_rows: list[dict[str, Any]] = []
        for row in frame.itertuples(index=False):
            values = row._asdict()
            label_value = values.get("label")
            attack_type = values.get("attack_type")
            event_id = values.get("attack_event_id")
            scenario_id = values.get("scenario_id")
            measurement_rows.append(
                {
                    "timestamp": values["timestamp"].to_pydatetime(),
                    "received_at": values["received_at"].to_pydatetime(),
                    "event_time": values["event_time"].to_pydatetime(),
                    "sensor_id": str(values["sensor_id"]),
                    "value": float(values["value"]),
                    "sequence_number": int(values["sequence_number"]),
                    "source_record_id": str(values.get("source_record_id", "")),
                    "scenario_id": (
                        str(scenario_id) if pd.notna(scenario_id) else "unspecified"
                    ),
                    "point_label": (
                        int(label_value)
                        if label_value is not None and pd.notna(label_value)
                        else None
                    ),
                    "attack_type": (
                        str(attack_type)
                        if attack_type is not None and pd.notna(attack_type)
                        else None
                    ),
                    "attack_event_id": (
                        str(event_id)
                        if event_id is not None and pd.notna(event_id)
                        else None
                    ),
                }
            )

        statements = {
            "devices": self._text(
                """INSERT INTO devices (device_id, device_name, created_at)
                   VALUES (:device_id, :device_name, :created_at)
                   ON CONFLICT (device_id) DO NOTHING"""
            ),
            "sensors": self._text(
                """INSERT INTO sensors
                   (sensor_id, device_id, sensor_type, unit, created_at)
                   VALUES (:sensor_id, :device_id, :sensor_type, :unit, :created_at)
                   ON CONFLICT (sensor_id) DO NOTHING"""
            ),
            "scenarios": self._text(
                """INSERT INTO scenarios
                   (scenario_id, scenario_name, generator_version, random_seed,
                    configuration_json, created_at)
                   VALUES (:scenario_id, :scenario_name, :generator_version,
                           :random_seed, :configuration_json, :created_at)
                   ON CONFLICT (scenario_id) DO NOTHING"""
            ),
            "events": self._text(
                """INSERT INTO attack_events
                   (attack_event_id, scenario_id, attack_type, start_time, end_time,
                    description, ground_truth_status)
                   VALUES (:attack_event_id, :scenario_id, :attack_type, :start_time,
                           :end_time, :description, :ground_truth_status)
                   ON CONFLICT (attack_event_id) DO NOTHING"""
            ),
            "event_sensors": self._text(
                """INSERT INTO attack_event_sensors (attack_event_id, sensor_id)
                   VALUES (:attack_event_id, :sensor_id)
                   ON CONFLICT (attack_event_id, sensor_id) DO NOTHING"""
            ),
            "measurements": self._text(
                """INSERT INTO sensor_measurements
                   (timestamp, received_at, event_time, sensor_id, value, sequence_number,
                    source_record_id, scenario_id, point_label, attack_type, attack_event_id)
                   VALUES (:timestamp, :received_at, :event_time, :sensor_id, :value,
                           :sequence_number, :source_record_id, :scenario_id,
                           :point_label, :attack_type, :attack_event_id)"""
            ),
            "outbox": self._text(
                """INSERT INTO online_event_outbox
                   (outbox_id, event_json, status, attempt_count, created_at)
                   VALUES (:outbox_id, :event_json, 'pending', 0, :created_at)"""
            ),
        }

        # One transaction ensures a failed event or measurement insert does not
        # leave partial device/sensor/scenario metadata behind.
        with self._engine.begin() as connection:
            # Sensor IDs are device-owned identities. Do not let an authenticated
            # device attach new measurements to a sensor already owned by another.
            for sensor_row in sensor_rows:
                existing_sensor = connection.execute(
                    self._text(
                        "SELECT device_id, sensor_type, unit FROM sensors "
                        "WHERE sensor_id = :sensor_id"
                    ),
                    {"sensor_id": sensor_row["sensor_id"]},
                ).mappings().one_or_none()
                if existing_sensor is not None:
                    if str(existing_sensor["device_id"]) != sensor_row["device_id"]:
                        raise ValueError(
                            f"Sensor {sensor_row['sensor_id']!r} belongs to another device"
                        )
                    if (
                        str(existing_sensor["sensor_type"]) != sensor_row["sensor_type"]
                        or str(existing_sensor["unit"]) != sensor_row["unit"]
                    ):
                        raise ValueError(
                            f"Sensor {sensor_row['sensor_id']!r} metadata cannot be changed"
                        )
            if device_rows:
                connection.execute(statements["devices"], device_rows)
            if sensor_rows:
                connection.execute(statements["sensors"], sensor_rows)
                # Re-read after ON CONFLICT to close the concurrent first-writer
                # race: a competing device may have registered this sensor ID.
                for sensor_row in sensor_rows:
                    persisted_sensor = connection.execute(
                        self._text(
                            "SELECT device_id, sensor_type, unit FROM sensors "
                            "WHERE sensor_id = :sensor_id"
                        ),
                        {"sensor_id": sensor_row["sensor_id"]},
                    ).mappings().one()
                    if (
                        str(persisted_sensor["device_id"]) != sensor_row["device_id"]
                        or str(persisted_sensor["sensor_type"]) != sensor_row["sensor_type"]
                        or str(persisted_sensor["unit"]) != sensor_row["unit"]
                    ):
                        raise ValueError(
                            f"Sensor {sensor_row['sensor_id']!r} identity conflicts with registered metadata"
                        )
            if scenario_rows:
                connection.execute(statements["scenarios"], scenario_rows)
            if event_rows:
                connection.execute(statements["events"], event_rows)
            if event_sensor_rows:
                connection.execute(statements["event_sensors"], event_sensor_rows)
            connection.execute(statements["measurements"], measurement_rows)
            if security_event is not None:
                self._insert_security_event(connection, security_event)
            if prepared_outbox:
                connection.execute(statements['outbox'], prepared_outbox)

        return len(measurement_rows)



    def claim_online_event_outbox(
        self, worker_id: str, *, limit: int = 32, lease_seconds: int = 60
    ) -> list[dict[str, Any]]:
        """Lease pending or expired outbox rows with SKIP LOCKED."""
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise ValueError("worker_id must contain 1-128 non-whitespace characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        statement = self._text(
            """WITH candidates AS (
                SELECT outbox_id
                FROM online_event_outbox
                WHERE status = 'pending'
                   OR (status = 'leased' AND lease_expires_at <= now())
                ORDER BY created_at, outbox_id
                LIMIT :limit
                FOR UPDATE SKIP LOCKED
            )
            UPDATE online_event_outbox AS outbox
            SET status = 'leased',
                lease_owner = :worker_id,
                lease_expires_at = now() + (:lease_seconds * interval '1 second'),
                attempt_count = outbox.attempt_count + 1
            FROM candidates
            WHERE outbox.outbox_id = candidates.outbox_id
            RETURNING outbox.outbox_id, outbox.event_json, outbox.attempt_count"""
        )
        with self._engine.begin() as connection:
            rows = connection.execute(
                statement,
                {"limit": limit, "worker_id": worker_id.strip(), "lease_seconds": lease_seconds},
            ).mappings().all()
        return [
            {
                "outbox_id": str(row["outbox_id"]),
                "event": decode_outbox_event(str(row["event_json"])),
                "attempt_count": int(row["attempt_count"]),
            }
            for row in rows
        ]

    def mark_online_event_outbox_published(self, outbox_id: str, worker_id: str) -> bool:
        """Mark a row published only for the Worker holding its current lease."""
        if not isinstance(outbox_id, str) or not outbox_id.strip():
            raise ValueError("outbox_id must be non-empty")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-empty")
        statement = self._text(
            """UPDATE online_event_outbox
            SET status = 'published', published_at = now(), lease_owner = NULL,
                lease_expires_at = NULL, last_error = NULL
            WHERE outbox_id = :outbox_id
              AND status = 'leased' AND lease_owner = :worker_id"""
        )
        with self._engine.begin() as connection:
            result = connection.execute(
                statement, {"outbox_id": outbox_id.strip(), "worker_id": worker_id.strip()}
            )
            return result.rowcount == 1

    def release_online_event_outbox(self, outbox_id: str, worker_id: str, error: str) -> bool:
        """Return a failed publication to pending under the current lease owner."""
        if not isinstance(outbox_id, str) or not outbox_id.strip():
            raise ValueError("outbox_id must be non-empty")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-empty")
        if not isinstance(error, str) or not error.strip():
            raise ValueError("error must be non-empty")
        statement = self._text(
            """UPDATE online_event_outbox
            SET status = 'pending', lease_owner = NULL, lease_expires_at = NULL,
                last_error = :last_error
            WHERE outbox_id = :outbox_id
              AND status = 'leased' AND lease_owner = :worker_id"""
        )
        with self._engine.begin() as connection:
            result = connection.execute(
                statement,
                {
                    "last_error": error.strip()[:1000],
                    "outbox_id": outbox_id.strip(),
                    "worker_id": worker_id.strip(),
                },
            )
            return result.rowcount == 1

    def outbox_count(self, status: str | None = None) -> int:
        """Count outbox rows, optionally by delivery status."""
        if status is not None and status not in {"pending", "leased", "published"}:
            raise ValueError("unsupported outbox status")
        query = (
            "SELECT COUNT(*) FROM online_event_outbox"
            if status is None
            else "SELECT COUNT(*) FROM online_event_outbox WHERE status = :status"
        )
        with self._engine.connect() as connection:
            result = connection.execute(self._text(query), {"status": status})
            return int(result.scalar_one())

    def outbox_oldest_age_seconds(self, status: str = "pending") -> float | None:
        """Return the age of the oldest pending or leased outbox row."""
        if status not in {"pending", "leased"}:
            raise ValueError("status must be pending or leased")
        statement = self._text(
            """SELECT EXTRACT(EPOCH FROM (now() - MIN(created_at)))
            FROM online_event_outbox WHERE status = :status"""
        )
        with self._engine.connect() as connection:
            value = connection.execute(statement, {"status": status}).scalar_one()
        return None if value is None else max(0.0, float(value))

    def outbox_expired_lease_count(self) -> int:
        """Count leased outbox rows whose lease deadline has passed."""
        statement = self._text(
            """SELECT COUNT(*) FROM online_event_outbox
            WHERE status = 'leased' AND lease_expires_at <= now()"""
        )
        with self._engine.connect() as connection:
            return int(connection.execute(statement).scalar_one())

    def prune_published_outbox(self, before: datetime) -> int:
        """Delete published outbox rows older than an explicit retention cutoff."""
        if not isinstance(before, datetime) or before.tzinfo is None:
            raise ValueError("before must be a timezone-aware datetime")
        statement = self._text(
            """DELETE FROM online_event_outbox
            WHERE status = 'published' AND published_at < :before"""
        )
        with self._engine.begin() as connection:
            result = connection.execute(
                statement, {"before": before.astimezone(timezone.utc)}
            )
            return int(result.rowcount)

    def store_predictions(
        self,
        data: pd.DataFrame,
        predictions: Any,
        *,
        anomaly_scores: Any | None = None,
        experiment_id: str | None = None,
    ) -> int:
        """Persist model outputs aligned to data rows, never ground-truth labels."""
        required = {"sensor_id", "event_time"}
        missing = required - set(data.columns)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
        if data.empty:
            raise ValueError("data cannot be empty")
        raw = np.asarray(predictions)
        if raw.ndim != 1 or raw.size != len(data) or not np.isin(raw, [0, 1, False, True]).all():
            raise ValueError("predictions must be a binary one-dimensional array aligned to data")
        predicted = raw.astype(int)
        if anomaly_scores is None:
            scores = predicted.astype(float)
        else:
            scores = np.asarray(anomaly_scores, dtype=float)
            if scores.ndim != 1 or scores.size != len(data):
                raise ValueError("anomaly_scores must be one-dimensional and aligned to data")
            if not np.isfinite(scores).all() or (scores < 0).any():
                raise ValueError("anomaly_scores must contain finite non-negative values")

        frame = data[["sensor_id", "event_time"]].copy()
        if frame["sensor_id"].isna().any() or frame["sensor_id"].astype(str).str.strip().eq("").any():
            raise ValueError("sensor_id must contain non-empty values")
        frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")
        records = [
            {
                "experiment_id": experiment_id,
                "sensor_id": str(sensor_id),
                "event_time": event_time.to_pydatetime(),
                "anomaly_score": float(score),
                "predicted_label": int(label),
                "predicted_attack_type": None,
                "attack_event_id": None,
            }
            for sensor_id, event_time, score, label in zip(
                frame["sensor_id"], frame["event_time"], scores, predicted, strict=True
            )
        ]
        statement = self._text(
            """INSERT INTO detection_results
            (experiment_id, sensor_id, event_time, anomaly_score, predicted_label,
             predicted_attack_type, attack_event_id)
            VALUES (:experiment_id, :sensor_id, :event_time, :anomaly_score,
                    :predicted_label, :predicted_attack_type, :attack_event_id)"""
        )
        with self._engine.begin() as connection:
            registered = set(
                connection.execute(self._text("SELECT sensor_id FROM sensors")).scalars().all()
            )
            unknown = sorted(set(frame["sensor_id"].astype(str)) - registered)
            if unknown:
                raise ValueError(
                    "Measurements must be stored before predictions; unknown sensors: "
                    + ", ".join(unknown)
                )
            connection.execute(statement, records)
        return len(records)

    def detection_count(self, sensor_id: str | None = None) -> int:
        """Count persisted model outputs, optionally for one sensor."""
        query = (
            "SELECT COUNT(*) FROM detection_results WHERE sensor_id = :sensor_id"
            if sensor_id is not None
            else "SELECT COUNT(*) FROM detection_results"
        )
        params = {"sensor_id": sensor_id} if sensor_id is not None else {}
        with self._engine.connect() as connection:
            return int(connection.execute(self._text(query), params).scalar_one())

    def measurement_count(self, sensor_id: str | None = None) -> int:
        """Count stored rows, optionally limited to one sensor."""
        query = (
            "SELECT COUNT(*) FROM sensor_measurements WHERE sensor_id = :sensor_id"
            if sensor_id is not None
            else "SELECT COUNT(*) FROM sensor_measurements"
        )
        params = {"sensor_id": sensor_id} if sensor_id is not None else {}
        with self._engine.connect() as connection:
            return int(connection.execute(self._text(query), params).scalar_one())

    def store_monitoring_report(self, report: Any) -> int:
        """Persist one validated model-monitoring window and return its row ID."""
        record = normalize_monitoring_report(report)
        statement = self._text(
            """INSERT INTO model_monitoring_snapshots
            (model_name, model_version, model_artifact_sha256, observed_at, sample_count, anomaly_rate,
             latency_p50_ms, latency_p95_ms, missing_rates_json, psi_by_feature_json,
             alerts_json, labelled_metrics_json, created_at)
            VALUES (:model_name, :model_version, :model_artifact_sha256, :observed_at, :sample_count,
                    :anomaly_rate, :latency_p50_ms, :latency_p95_ms,
                    :missing_rates_json, :psi_by_feature_json, :alerts_json,
                    :labelled_metrics_json, :created_at)
            RETURNING monitoring_id"""
        )
        with self._engine.begin() as connection:
            monitoring_id = connection.execute(statement, record).scalar_one()
        return int(monitoring_id)

    def store_trust_calibration_report(
        self, report: Any, *, created_at: Any | None = None
    ) -> int:
        """Persist one labelled calibration-drift window idempotently."""
        record = normalize_trust_calibration_report(report, created_at=created_at)
        statement = self._text(
            """INSERT INTO trust_calibration_monitoring_snapshots
            (model_name, model_version, policy_sha256, dataset_fingerprint,
             label_policy_fingerprint, window_id, observed_at, sample_count,
             trusted_label_count, untrusted_label_count, status, report_json, created_at)
            VALUES (:model_name, :model_version, :policy_sha256, :dataset_fingerprint,
                    :label_policy_fingerprint, :window_id, :observed_at, :sample_count,
                    :trusted_label_count, :untrusted_label_count, :status, :report_json,
                    :created_at)
            ON CONFLICT (model_name, model_version, window_id) DO NOTHING
            RETURNING monitoring_id"""
        )
        with self._engine.begin() as connection:
            row = connection.execute(statement, record).first()
            if row is not None:
                return int(row[0])
            existing = connection.execute(
                self._text(
                    """SELECT monitoring_id, report_json
                    FROM trust_calibration_monitoring_snapshots
                    WHERE model_name = :model_name
                      AND model_version = :model_version
                      AND window_id = :window_id"""
                ),
                {
                    "model_name": record["model_name"],
                    "model_version": record["model_version"],
                    "window_id": record["window_id"],
                },
            ).mappings().one_or_none()
            if existing is None:
                raise RuntimeError("trust calibration snapshot insert was not visible")
            if str(existing["report_json"]) != record["report_json"]:
                raise ValueError(
                    "window_id already exists for this policy version with different report content"
                )
            return int(existing["monitoring_id"])

    def trust_calibration_count(
        self,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> int:
        """Count trust-calibration windows globally or for one policy version."""
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        query = (
            "SELECT COUNT(*) FROM trust_calibration_monitoring_snapshots "
            "WHERE model_name = :model_name AND model_version = :model_version"
            if model_name is not None
            else "SELECT COUNT(*) FROM trust_calibration_monitoring_snapshots"
        )
        params = (
            {"model_name": model_name, "model_version": model_version}
            if model_name is not None
            else {}
        )
        with self._engine.connect() as connection:
            return int(connection.execute(self._text(query), params).scalar_one())


    def trust_calibration_archive_bounds(self) -> tuple[int, int]:
        """Capture a stable upper record ID and row count for append-only export."""
        statement = self._text(
            """SELECT COALESCE(MAX(monitoring_id), 0) AS upper_bound,
                      COUNT(*) AS row_count
            FROM trust_calibration_monitoring_snapshots"""
        )
        with self._engine.connect() as connection:
            row = connection.execute(statement).mappings().one()
        return int(row["upper_bound"]), int(row["row_count"])

    def trust_calibration_archive_page(
        self,
        *,
        after_monitoring_id: int = 0,
        upper_bound_id: int,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        """Read a stable keyset page bounded by the export's initial upper ID."""
        for name, value in (
            ("after_monitoring_id", after_monitoring_id),
            ("upper_bound_id", upper_bound_id),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} must be a non-negative integer")
        if after_monitoring_id > upper_bound_id:
            raise ValueError("after_monitoring_id cannot exceed upper_bound_id")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        statement = self._text(
            """SELECT * FROM trust_calibration_monitoring_snapshots
            WHERE monitoring_id > :after_id AND monitoring_id <= :upper_bound
            ORDER BY monitoring_id ASC
            LIMIT :limit"""
        )
        with self._engine.connect() as connection:
            rows = connection.execute(
                statement,
                {
                    "after_id": after_monitoring_id,
                    "upper_bound": upper_bound_id,
                    "limit": limit,
                },
            ).mappings().all()
        return [decode_trust_calibration_snapshot(row) for row in rows]

    def trust_calibration_history(
        self,
        *,
        limit: int = 100,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return persisted trust-calibration windows in reverse chronological order."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        where = ""
        params: dict[str, Any] = {"limit": limit}
        if model_name is not None:
            if not isinstance(model_name, str) or not model_name.strip():
                raise ValueError("model_name must be a non-empty string")
            if not isinstance(model_version, str) or not model_version.strip():
                raise ValueError("model_version must be a non-empty string")
            where = "WHERE model_name = :model_name AND model_version = :model_version"
            params.update(
                model_name=model_name.strip(),
                model_version=model_version.strip(),
            )
        statement = self._text(
            f"""SELECT * FROM trust_calibration_monitoring_snapshots
            {where}
            ORDER BY observed_at DESC, monitoring_id DESC
            LIMIT :limit"""
        )
        with self._engine.connect() as connection:
            rows = connection.execute(statement, params).mappings().all()
        return [decode_trust_calibration_snapshot(row) for row in rows]

    def monitoring_count(
        self,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> int:
        """Count monitoring snapshots globally or for one model version."""
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        query = (
            "SELECT COUNT(*) FROM model_monitoring_snapshots "
            "WHERE model_name = :model_name AND model_version = :model_version"
            if model_name is not None
            else "SELECT COUNT(*) FROM model_monitoring_snapshots"
        )
        params = (
            {"model_name": model_name, "model_version": model_version}
            if model_name is not None
            else {}
        )
        with self._engine.connect() as connection:
            return int(connection.execute(self._text(query), params).scalar_one())

    def latest_monitoring_reports(self, *, limit: int = 100) -> list[dict[str, Any]]:
        """Return the latest persisted monitoring window for each model version."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        statement = self._text(
            """SELECT monitoring_id, model_name, model_version, model_artifact_sha256, observed_at, sample_count,
                      anomaly_rate, latency_p50_ms, latency_p95_ms, missing_rates_json,
                      psi_by_feature_json, alerts_json, labelled_metrics_json, created_at
               FROM (
                   SELECT monitoring_id, model_name, model_version, model_artifact_sha256, observed_at, sample_count,
                          anomaly_rate, latency_p50_ms, latency_p95_ms, missing_rates_json,
                          psi_by_feature_json, alerts_json, labelled_metrics_json, created_at,
                          ROW_NUMBER() OVER (
                              PARTITION BY model_name, model_version
                              ORDER BY observed_at DESC, monitoring_id DESC
                          ) AS row_number
                   FROM model_monitoring_snapshots
               ) AS ranked
               WHERE row_number = 1
               ORDER BY observed_at DESC, model_name, model_version
               LIMIT :limit"""
        )
        with self._engine.connect() as connection:
            rows = connection.execute(statement, {"limit": limit}).mappings().all()
        return [decode_monitoring_snapshot(row) for row in rows]

    def monitoring_history(
        self,
        *,
        limit: int = 100,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> list[dict[str, Any]]:
        """Return persisted monitoring snapshots in reverse chronological order."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        where = ""
        params: dict[str, Any] = {"limit": limit}
        if model_name is not None:
            if not isinstance(model_name, str) or not model_name.strip():
                raise ValueError("model_name must be a non-empty string")
            if not isinstance(model_version, str) or not model_version.strip():
                raise ValueError("model_version must be a non-empty string")
            where = "WHERE model_name = :model_name AND model_version = :model_version"
            params.update(
                model_name=model_name.strip(),
                model_version=model_version.strip(),
            )
        statement = self._text(
            f"""SELECT monitoring_id, model_name, model_version, model_artifact_sha256, observed_at, sample_count,
                       anomaly_rate, latency_p50_ms, latency_p95_ms, missing_rates_json,
                       psi_by_feature_json, alerts_json, labelled_metrics_json, created_at
                FROM model_monitoring_snapshots
                {where}
                ORDER BY observed_at DESC, monitoring_id DESC
                LIMIT :limit"""
        )
        with self._engine.connect() as connection:
            rows = connection.execute(statement, params).mappings().all()
        return [decode_monitoring_snapshot(row) for row in rows]

    def save_online_monitor_state(
        self,
        monitor_id: str,
        snapshot: Any,
        *,
        expected_revision: int = 0,
    ) -> int:
        """Create/update one shared monitor snapshot using optimistic CAS.

        Revision zero is create-only. Updates must provide the revision most
        recently read; a stale writer receives OnlineMonitorStateConflictError.
        """
        expected = normalize_expected_revision(expected_revision)
        record = prepare_online_monitor_state(monitor_id, snapshot)
        params = {
            **record,
            "updated_at": record["updated_at"],
        }

        with self._engine.begin() as connection:
            if expected == 0:
                statement = self._text(
                    """INSERT INTO online_monitor_states
                    (monitor_id, schema_version, revision, state_json, state_sha256, updated_at)
                    VALUES (:monitor_id, :schema_version, 1, :state_json, :state_sha256, :updated_at)
                    ON CONFLICT (monitor_id) DO NOTHING
                    RETURNING revision"""
                )
                row = connection.execute(statement, params).first()
            else:
                statement = self._text(
                    """UPDATE online_monitor_states
                    SET schema_version = :schema_version,
                        revision = revision + 1,
                        state_json = :state_json,
                        state_sha256 = :state_sha256,
                        updated_at = :updated_at
                    WHERE monitor_id = :monitor_id AND revision = :expected_revision
                    RETURNING revision"""
                )
                row = connection.execute(
                    statement,
                    {**params, "expected_revision": expected},
                ).first()
        if row is None:
            raise OnlineMonitorStateConflictError(
                f"online monitor {record['monitor_id']!r} does not match expected revision {expected}"
            )
        return int(row[0])

    def load_online_monitor_state(self, monitor_id: str) -> dict[str, Any] | None:
        """Load and SHA-256 verify a shared online-monitor state snapshot."""
        normalized = prepare_online_monitor_state(
            monitor_id,
            {"schema_version": 1, "config": {}, "sensors": {}},
        )["monitor_id"]
        with self._engine.connect() as connection:
            row = connection.execute(
                self._text(
                    """SELECT monitor_id, schema_version, revision, state_json,
                              state_sha256, updated_at
                       FROM online_monitor_states WHERE monitor_id = :monitor_id"""
                ),
                {"monitor_id": normalized},
            ).mappings().one_or_none()
        if row is None:
            return None
        return decode_online_monitor_state(
            monitor_id=str(row["monitor_id"]),
            schema_version=int(row["schema_version"]),
            revision=int(row["revision"]),
            state_json=str(row["state_json"]),
            state_sha256=str(row["state_sha256"]).strip(),
            updated_at=row["updated_at"],
        )


    def create_online_stream_state(
        self,
        stream_id: str,
        device_id: str,
        snapshot: Any,
        *,
        initial_sequence: int = 0,
    ) -> int:
        """Register a device stream with a frozen fitted monitor and initial cursor."""
        record = prepare_online_stream_state(
            stream_id, device_id, snapshot, last_sequence=initial_sequence
        )
        with self._engine.begin() as connection:
            row = connection.execute(
                self._text(
                    """INSERT INTO online_stream_states
                    (stream_id, device_id, schema_version, revision, last_sequence,
                     last_event_id, state_json, state_sha256, updated_at)
                    VALUES (:stream_id, :device_id, :schema_version, 1, :last_sequence,
                            :last_event_id, :state_json, :state_sha256, :updated_at)
                    ON CONFLICT (stream_id) DO NOTHING
                    RETURNING revision"""
                ),
                record,
            ).first()
        if row is None:
            raise OnlineStreamStateConflictError(
                f"online stream {record['stream_id']!r} already exists"
            )
        return int(row[0])

    def load_online_stream_state(self, stream_id: str) -> dict[str, Any] | None:
        """Load and verify one device stream's monitor snapshot and sequence cursor."""
        from .online_state_records import normalize_monitor_id

        normalized = normalize_monitor_id(stream_id)
        with self._engine.connect() as connection:
            row = connection.execute(
                self._text(
                    """SELECT stream_id, device_id, schema_version, revision, last_sequence,
                              last_event_id, state_json, state_sha256, updated_at
                       FROM online_stream_states WHERE stream_id = :stream_id"""
                ),
                {"stream_id": normalized},
            ).mappings().one_or_none()
        if row is None:
            return None
        return decode_online_stream_state(
            stream_id=str(row["stream_id"]),
            device_id=str(row["device_id"]),
            schema_version=int(row["schema_version"]),
            revision=int(row["revision"]),
            last_sequence=int(row["last_sequence"]),
            last_event_id=str(row["last_event_id"]),
            state_json=str(row["state_json"]),
            state_sha256=str(row["state_sha256"]).strip(),
            updated_at=row["updated_at"],
        )

    def find_online_stream_events(
        self, stream_id: str, sequence_number: int, source_record_id: str
    ) -> dict[str, Any]:
        """Find a replay by either sequence or source identity, verifying its digest."""
        from .online_state_records import normalize_monitor_id

        normalized = normalize_monitor_id(stream_id)
        with self._engine.connect() as connection:
            by_sequence = connection.execute(
                self._text(
                    """SELECT stream_id, sequence_number, source_record_id, result_json,
                              result_sha256, processed_at
                       FROM online_stream_events
                       WHERE stream_id = :stream_id AND sequence_number = :sequence_number"""
                ),
                {"stream_id": normalized, "sequence_number": sequence_number},
            ).mappings().one_or_none()
            by_source = connection.execute(
                self._text(
                    """SELECT stream_id, sequence_number, source_record_id, result_json,
                              result_sha256, processed_at
                       FROM online_stream_events
                       WHERE stream_id = :stream_id AND source_record_id = :source_record_id"""
                ),
                {"stream_id": normalized, "source_record_id": source_record_id},
            ).mappings().one_or_none()
        def decode(row):
            if row is None:
                return None
            return decode_online_stream_event(
                stream_id=str(row["stream_id"]),
                sequence_number=int(row["sequence_number"]),
                source_record_id=str(row["source_record_id"]),
                result_json=str(row["result_json"]),
                result_sha256=str(row["result_sha256"]).strip(),
                processed_at=row["processed_at"],
            )
        return {"by_sequence": decode(by_sequence), "by_source_record_id": decode(by_source)}

    def commit_online_stream_event(
        self,
        stream_id: str,
        device_id: str,
        sequence_number: int,
        source_record_id: str,
        snapshot: Any,
        result: Any,
        *,
        expected_revision: int,
    ) -> int:
        """Atomically advance monitor state and append the event's replay record."""
        from .online_state_records import normalize_expected_revision

        expected = normalize_expected_revision(expected_revision)
        if expected < 1:
            raise ValueError("expected_revision must be positive for stream event commits")
        state = prepare_online_stream_state(
            stream_id, device_id, snapshot,
            last_sequence=sequence_number,
            last_event_id=source_record_id,
        )
        event = prepare_online_stream_event(
            state["stream_id"], sequence_number, source_record_id, result
        )
        with self._engine.begin() as connection:
            updated = connection.execute(
                self._text(
                    """UPDATE online_stream_states
                       SET schema_version = :schema_version,
                           revision = revision + 1,
                           last_sequence = :last_sequence,
                           last_event_id = :last_event_id,
                           state_json = :state_json,
                           state_sha256 = :state_sha256,
                           updated_at = :updated_at
                       WHERE stream_id = :stream_id
                         AND device_id = :device_id
                         AND revision = :expected_revision
                         AND last_sequence = :previous_sequence
                       RETURNING revision"""
                ),
                {
                    **state,
                    "expected_revision": expected,
                    "previous_sequence": sequence_number - 1,
                },
            ).first()
            if updated is None:
                with connection.begin_nested():
                    current = connection.execute(
                        self._text(
                            "SELECT revision, last_sequence FROM online_stream_states "
                            "WHERE stream_id = :stream_id"
                        ),
                        {"stream_id": state["stream_id"]},
                    ).mappings().one_or_none()
                actual = None if current is None else int(current["revision"])
                raise OnlineStreamStateConflictError(
                    f"stale online stream revision: expected {expected}, found {actual}"
                )
            connection.execute(
                self._text(
                    """INSERT INTO online_stream_events
                    (stream_id, sequence_number, source_record_id, result_json,
                     result_sha256, processed_at)
                    VALUES (:stream_id, :sequence_number, :source_record_id, :result_json,
                            :result_sha256, :processed_at)"""
                ),
                event,
            )
        return int(updated[0])

    def close(self) -> None:
        """Release the SQLAlchemy connection pool."""
        self._engine.dispose()

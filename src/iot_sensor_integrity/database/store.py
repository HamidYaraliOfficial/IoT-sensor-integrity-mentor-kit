"""SQLite persistence adapter for the training reference system."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.simulation.sensor_simulator import SENSOR_SPECS
from .monitoring_records import decode_monitoring_snapshot, normalize_monitoring_report
from .trust_monitoring_records import (
    decode_trust_calibration_snapshot,
    normalize_trust_calibration_report,
)
from .outbox_records import decode_outbox_event, prepare_outbox_records
from .online_stream_records import (
    OnlineStreamSequenceConflictError,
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


class SQLiteStore:
    """Manage a local SQLite database using parameterized SQL statements."""

    def __init__(self, path: str | Path = "data/iot_integrity.sqlite3") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        """Create tables and indexes from the version-controlled schema."""
        schema_path = Path(__file__).with_name("schema.sql")
        sql = schema_path.read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.executescript(sql)
            monitoring_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(model_monitoring_snapshots)"
                ).fetchall()
            }
            if "model_artifact_sha256" not in monitoring_columns:
                connection.execute(
                    "ALTER TABLE model_monitoring_snapshots "
                    "ADD COLUMN model_artifact_sha256 TEXT"
                )

    def health_check(self) -> dict[str, Any]:
        with self.connect() as connection:
            row = connection.execute("SELECT sqlite_version() AS version").fetchone()
        return {"status": "ok", "sqlite_version": str(row["version"])}

    @staticmethod
    def _insert_security_event(connection: sqlite3.Connection, event: Any) -> int:
        """Insert an audit event on an existing transaction connection."""
        cursor = connection.execute(
            """INSERT INTO system_logs
            (occurred_at, level, event_type, device_id, request_id, message)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                event.occurred_at_utc().isoformat(),
                event.level,
                event.event_type,
                event.actor_device_id,
                event.request_id,
                event.to_message(),
            ),
        )
        return int(cursor.lastrowid)

    def record_security_event(self, event: Any) -> int:
        """Persist a structured authorization decision without storing credentials."""
        with self.connect() as connection:
            return self._insert_security_event(connection, event)

    def store_dataframe(
        self,
        data: pd.DataFrame,
        *,
        generator_version: str = "0.1.0",
        random_seed: int = 42,
        security_event: Any | None = None,
        outbox_events: list[dict[str, Any]] | None = None,
    ) -> int:
        """Persist a validated sensor dataset and its known attack events.

        When supplied, security_event is committed in the same transaction as
        the measurement rows so the API never acknowledges an unaudited batch.

        Raw source identity duplicates are retained because replay evidence must
        be storable. All SQL values are bound parameters, not string formatting.
        """
        required = {
            "timestamp", "received_at", "event_time", "sensor_id", "device_id",
            "sensor_type", "value", "unit", "sequence_number",
        }
        missing = required - set(data.columns)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
        if data.empty:
            raise ValueError("data cannot be empty")

        frame = data.copy(deep=True)
        time_columns = ["timestamp", "received_at", "event_time"]
        for column in time_columns:
            frame[column] = pd.to_datetime(frame[column], utc=True, errors="raise")
        if not pd.to_numeric(frame["value"], errors="coerce").notna().all():
            raise ValueError("value contains non-numeric entries")

        now = utc_now_iso()
        prepared_outbox = prepare_outbox_records(outbox_events, created_at=now)
        scenario_ids = (
            frame["scenario_id"].dropna().astype(str).unique().tolist()
            if "scenario_id" in frame.columns
            else ["unspecified"]
        )
        scenario_ids = scenario_ids or ["unspecified"]

        with self.connect() as connection:
            devices = frame[["device_id"]].drop_duplicates()
            connection.executemany(
                "INSERT OR IGNORE INTO devices(device_id, device_name, created_at) VALUES (?, ?, ?)",
                [(str(row.device_id), str(row.device_id), now) for row in devices.itertuples()],
            )

            sensors = frame[
                ["sensor_id", "device_id", "sensor_type", "unit"]
            ].drop_duplicates()
            if sensors.groupby("sensor_id").size().gt(1).any():
                raise ValueError(
                    "A sensor_id must have one device_id, sensor_type and unit per batch"
                )
            sensor_values = []
            for row in sensors.itertuples(index=False):
                existing = connection.execute(
                    "SELECT device_id, sensor_type, unit FROM sensors WHERE sensor_id = ?",
                    (str(row.sensor_id),),
                ).fetchone()
                if existing is not None:
                    if str(existing["device_id"]) != str(row.device_id):
                        raise ValueError(
                            f"Sensor {row.sensor_id!r} belongs to another device"
                        )
                    if (
                        str(existing["sensor_type"]) != str(row.sensor_type)
                        or str(existing["unit"]) != str(row.unit)
                    ):
                        raise ValueError(
                            f"Sensor {row.sensor_id!r} metadata cannot be changed"
                        )
            for row in sensors.itertuples(index=False):
                spec = SENSOR_SPECS.get(str(row.sensor_type), {})
                sensor_values.append((
                    str(row.sensor_id),
                    str(row.device_id),
                    str(row.sensor_type),
                    str(row.unit),
                    spec.get("minimum"),
                    spec.get("maximum"),
                    now,
                ))
            connection.executemany(
                """INSERT OR IGNORE INTO sensors
                (sensor_id, device_id, sensor_type, unit, min_value, max_value, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                sensor_values,
            )

            for scenario_id in scenario_ids:
                connection.execute(
                    """INSERT OR IGNORE INTO scenarios
                    (scenario_id, scenario_name, generator_version, random_seed,
                     configuration_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        scenario_id,
                        scenario_id,
                        generator_version,
                        int(random_seed),
                        json.dumps({"source": "store_dataframe"}, ensure_ascii=False),
                        now,
                    ),
                )

            if {"attack_event_id", "label", "attack_type"}.issubset(frame.columns):
                event_rows = frame.loc[
                    frame["label"].fillna(0).astype(int).eq(1)
                    & frame["attack_event_id"].notna()
                ]
                for event_id, group in event_rows.groupby("attack_event_id", sort=False):
                    sensor_event_ids = group["sensor_id"].astype(str).unique().tolist()
                    scenario_id = str(group["scenario_id"].iloc[0]) if "scenario_id" in group else None
                    connection.execute(
                        """INSERT OR IGNORE INTO attack_events
                        (attack_event_id, scenario_id, attack_type, start_time, end_time,
                         description, ground_truth_status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (
                            str(event_id),
                            scenario_id,
                            str(group["attack_type"].iloc[0]),
                            group["event_time"].min().isoformat(),
                            group["event_time"].max().isoformat(),
                            "Synthetic educational attack event",
                            "known",
                        ),
                    )
                    connection.executemany(
                        """INSERT OR IGNORE INTO attack_event_sensors
                        (attack_event_id, sensor_id) VALUES (?, ?)""",
                        [(str(event_id), sensor_id) for sensor_id in sensor_event_ids],
                    )

            records = []
            for row in frame.itertuples(index=False):
                values = row._asdict()
                scenario = str(values.get("scenario_id", "unspecified"))
                label = values.get("label")
                if pd.isna(label):
                    label = None
                attack_type = values.get("attack_type")
                if pd.isna(attack_type):
                    attack_type = None
                event_id = values.get("attack_event_id")
                if pd.isna(event_id):
                    event_id = None
                records.append((
                    values["timestamp"].isoformat(),
                    values["received_at"].isoformat(),
                    values["event_time"].isoformat(),
                    str(values["sensor_id"]),
                    float(values["value"]),
                    int(values["sequence_number"]),
                    str(values.get("source_record_id", "")),
                    scenario,
                    None if label is None else int(label),
                    attack_type,
                    event_id,
                ))
            connection.executemany(
                """INSERT INTO sensor_measurements
                (timestamp, received_at, event_time, sensor_id, value, sequence_number,
                 source_record_id, scenario_id, point_label, attack_type, attack_event_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                records,
            )
            if security_event is not None:
                self._insert_security_event(connection, security_event)
            if prepared_outbox:
                connection.executemany(
                    """INSERT INTO online_event_outbox
                    (outbox_id, event_json, status, attempt_count, created_at)
                    VALUES (?, ?, 'pending', 0, ?)""",
                    [(row['outbox_id'], row['event_json'], row['created_at']) for row in prepared_outbox],
                )
        return len(frame)



    def claim_online_event_outbox(
        self, worker_id: str, *, limit: int = 32, lease_seconds: int = 60
    ) -> list[dict[str, Any]]:
        """Lease pending or expired outbox rows without double-claiming."""
        if not isinstance(worker_id, str) or not worker_id.strip() or len(worker_id) > 128:
            raise ValueError("worker_id must contain 1-128 non-whitespace characters")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if isinstance(lease_seconds, bool) or not isinstance(lease_seconds, int) or lease_seconds < 1:
            raise ValueError("lease_seconds must be a positive integer")
        now = datetime.now(timezone.utc)
        now_text = now.isoformat()
        expires_text = (now + timedelta(seconds=lease_seconds)).isoformat()
        claimed: list[dict[str, Any]] = []
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            rows = connection.execute(
                """SELECT outbox_id, event_json, attempt_count
                FROM online_event_outbox
                WHERE status = 'pending'
                   OR (status = 'leased' AND lease_expires_at <= ?)
                ORDER BY created_at, outbox_id
                LIMIT ?""",
                (now_text, limit),
            ).fetchall()
            for row in rows:
                result = connection.execute(
                    """UPDATE online_event_outbox
                    SET status = 'leased', lease_owner = ?, lease_expires_at = ?,
                        attempt_count = attempt_count + 1
                    WHERE outbox_id = ?
                      AND (status = 'pending'
                           OR (status = 'leased' AND lease_expires_at <= ?))""",
                    (worker_id.strip(), expires_text, row["outbox_id"], now_text),
                )
                if result.rowcount == 1:
                    claimed.append({
                        "outbox_id": str(row["outbox_id"]),
                        "event": decode_outbox_event(str(row["event_json"])),
                        "attempt_count": int(row["attempt_count"]) + 1,
                    })
        return claimed

    def mark_online_event_outbox_published(self, outbox_id: str, worker_id: str) -> bool:
        """Mark a row published only for the Worker holding its current lease."""
        if not isinstance(outbox_id, str) or not outbox_id.strip():
            raise ValueError("outbox_id must be non-empty")
        if not isinstance(worker_id, str) or not worker_id.strip():
            raise ValueError("worker_id must be non-empty")
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            result = connection.execute(
                """UPDATE online_event_outbox
                SET status = 'published', published_at = ?, lease_owner = NULL,
                    lease_expires_at = NULL, last_error = NULL
                WHERE outbox_id = ? AND status = 'leased' AND lease_owner = ?""",
                (now, outbox_id.strip(), worker_id.strip()),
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
        with self.connect() as connection:
            result = connection.execute(
                """UPDATE online_event_outbox
                SET status = 'pending', lease_owner = NULL, lease_expires_at = NULL,
                    last_error = ?
                WHERE outbox_id = ? AND status = 'leased' AND lease_owner = ?""",
                (error.strip()[:1000], outbox_id.strip(), worker_id.strip()),
            )
            return result.rowcount == 1

    def outbox_count(self, status: str | None = None) -> int:
        """Count outbox rows, optionally by delivery status."""
        if status is not None and status not in {"pending", "leased", "published"}:
            raise ValueError("unsupported outbox status")
        with self.connect() as connection:
            if status is None:
                row = connection.execute("SELECT COUNT(*) AS count FROM online_event_outbox").fetchone()
            else:
                row = connection.execute(
                    "SELECT COUNT(*) AS count FROM online_event_outbox WHERE status = ?",
                    (status,),
                ).fetchone()
        return int(row["count"])

    def outbox_oldest_age_seconds(self, status: str = "pending") -> float | None:
        """Return the age of the oldest pending or leased outbox row."""
        if status not in {"pending", "leased"}:
            raise ValueError("status must be pending or leased")
        with self.connect() as connection:
            row = connection.execute(
                "SELECT MIN(created_at) AS created_at FROM online_event_outbox WHERE status = ?",
                (status,),
            ).fetchone()
        created_at = row["created_at"] if row is not None else None
        if not created_at:
            return None
        timestamp = datetime.fromisoformat(str(created_at))
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - timestamp.astimezone(timezone.utc)).total_seconds()
        return max(0.0, float(age))

    def outbox_expired_lease_count(self) -> int:
        """Count leased outbox rows whose lease deadline has passed."""
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as connection:
            row = connection.execute(
                """SELECT COUNT(*) AS count FROM online_event_outbox
                WHERE status = 'leased' AND lease_expires_at <= ?""",
                (now,),
            ).fetchone()
        return int(row["count"])

    def prune_published_outbox(self, before: datetime) -> int:
        """Delete published outbox rows older than an explicit retention cutoff."""
        if not isinstance(before, datetime) or before.tzinfo is None:
            raise ValueError("before must be a timezone-aware datetime")
        with self.connect() as connection:
            result = connection.execute(
                "DELETE FROM online_event_outbox WHERE status = 'published' AND published_at < ?",
                (before.astimezone(timezone.utc).isoformat(),),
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
        """Persist model outputs aligned to data rows; ignore ground-truth columns."""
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
            (experiment_id, str(sensor), timestamp.isoformat(), float(score), int(label), None, None)
            for sensor, timestamp, score, label in zip(
                frame["sensor_id"], frame["event_time"], scores, predicted, strict=True
            )
        ]
        with self.connect() as connection:
            registered = {
                str(row["sensor_id"])
                for row in connection.execute("SELECT sensor_id FROM sensors").fetchall()
            }
            unknown = sorted(set(frame["sensor_id"].astype(str)) - registered)
            if unknown:
                raise ValueError(
                    "Measurements must be stored before predictions; unknown sensors: "
                    + ", ".join(unknown)
                )
            connection.executemany(
                """INSERT INTO detection_results
                (experiment_id, sensor_id, event_time, anomaly_score, predicted_label,
                 predicted_attack_type, attack_event_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                records,
            )
        return len(records)

    def detection_count(self) -> int:
        """Return the number of persisted model-output rows."""
        with self.connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS count FROM detection_results"
            ).fetchone()
        return int(row["count"])

    def measurement_count(self) -> int:
        """Return the number of stored measurement rows."""
        with self.connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS count FROM sensor_measurements"
            ).fetchone()
        return int(row["count"])

    def store_monitoring_report(self, report: Any) -> int:
        """Persist one validated model-monitoring window and return its row ID."""
        record = normalize_monitoring_report(report)
        with self.connect() as connection:
            cursor = connection.execute(
                """INSERT INTO model_monitoring_snapshots
                (model_name, model_version, model_artifact_sha256, observed_at, sample_count, anomaly_rate,
                 latency_p50_ms, latency_p95_ms, missing_rates_json, psi_by_feature_json,
                 alerts_json, labelled_metrics_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    record["model_name"],
                    record["model_version"],
                    record["model_artifact_sha256"],
                    record["observed_at"].isoformat(),
                    record["sample_count"],
                    record["anomaly_rate"],
                    record["latency_p50_ms"],
                    record["latency_p95_ms"],
                    record["missing_rates_json"],
                    record["psi_by_feature_json"],
                    record["alerts_json"],
                    record["labelled_metrics_json"],
                    record["created_at"].isoformat(),
                ),
            )
            return int(cursor.lastrowid)

    def store_trust_calibration_report(
        self, report: Any, *, created_at: Any | None = None
    ) -> int:
        """Persist one labelled calibration-drift window idempotently."""
        record = normalize_trust_calibration_report(report, created_at=created_at)
        with self.connect() as connection:
            connection.execute(
                """INSERT OR IGNORE INTO trust_calibration_monitoring_snapshots
                (model_name, model_version, policy_sha256, dataset_fingerprint,
                 label_policy_fingerprint, window_id, observed_at, sample_count,
                 trusted_label_count, untrusted_label_count, status, report_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    record["model_name"],
                    record["model_version"],
                    record["policy_sha256"],
                    record["dataset_fingerprint"],
                    record["label_policy_fingerprint"],
                    record["window_id"],
                    record["observed_at"].isoformat(),
                    record["sample_count"],
                    record["trusted_label_count"],
                    record["untrusted_label_count"],
                    record["status"],
                    record["report_json"],
                    record["created_at"].isoformat(),
                ),
            )
            row = connection.execute(
                """SELECT monitoring_id, report_json
                FROM trust_calibration_monitoring_snapshots
                WHERE model_name = ? AND model_version = ? AND window_id = ?""",
                (record["model_name"], record["model_version"], record["window_id"]),
            ).fetchone()
            if row is None:
                raise RuntimeError("trust calibration snapshot insert was not visible")
            if str(row["report_json"]) != record["report_json"]:
                raise ValueError(
                    "window_id already exists for this policy version with different report content"
                )
            return int(row["monitoring_id"])

    def trust_calibration_count(
        self,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> int:
        """Count trust-calibration windows globally or for one policy version."""
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        if model_name is None:
            query = (
                "SELECT COUNT(*) AS count "
                "FROM trust_calibration_monitoring_snapshots"
            )
            params: tuple[str, ...] = ()
        else:
            query = (
                "SELECT COUNT(*) AS count FROM trust_calibration_monitoring_snapshots "
                "WHERE model_name = ? AND model_version = ?"
            )
            params = (model_name, model_version)
        with self.connect() as connection:
            row = connection.execute(query, params).fetchone()
        return int(row["count"])


    def trust_calibration_archive_bounds(self) -> tuple[int, int]:
        """Capture a stable upper record ID and row count for append-only export."""
        with self.connect() as connection:
            row = connection.execute(
                """SELECT COALESCE(MAX(monitoring_id), 0) AS upper_bound,
                          COUNT(*) AS row_count
                FROM trust_calibration_monitoring_snapshots"""
            ).fetchone()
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
        with self.connect() as connection:
            rows = connection.execute(
                """SELECT * FROM trust_calibration_monitoring_snapshots
                WHERE monitoring_id > ? AND monitoring_id <= ?
                ORDER BY monitoring_id ASC
                LIMIT ?""",
                (after_monitoring_id, upper_bound_id, limit),
            ).fetchall()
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
        params: list[Any] = []
        if model_name is not None:
            if not isinstance(model_name, str) or not model_name.strip():
                raise ValueError("model_name must be a non-empty string")
            if not isinstance(model_version, str) or not model_version.strip():
                raise ValueError("model_version must be a non-empty string")
            where = "WHERE model_name = ? AND model_version = ?"
            params.extend((model_name.strip(), model_version.strip()))
        params.append(limit)
        query = f"""SELECT * FROM trust_calibration_monitoring_snapshots
            {where}
            ORDER BY observed_at DESC, monitoring_id DESC
            LIMIT ?"""
        with self.connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [decode_trust_calibration_snapshot(row) for row in rows]

    def monitoring_count(
        self,
        model_name: str | None = None,
        model_version: str | None = None,
    ) -> int:
        """Count monitoring snapshots globally or for one model version."""
        if (model_name is None) != (model_version is None):
            raise ValueError("model_name and model_version must be supplied together")
        if model_name is None:
            query = "SELECT COUNT(*) AS count FROM model_monitoring_snapshots"
            params: tuple[str, ...] = ()
        else:
            query = (
                "SELECT COUNT(*) AS count FROM model_monitoring_snapshots "
                "WHERE model_name = ? AND model_version = ?"
            )
            params = (model_name, model_version)
        with self.connect() as connection:
            row = connection.execute(query, params).fetchone()
        return int(row["count"])

    def latest_monitoring_reports(self, *, limit: int = 100) -> list[dict[str, Any]]:
        """Return the latest persisted monitoring window for each model version."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be an integer between 1 and 1000")
        query = """
            SELECT monitoring_id, model_name, model_version, model_artifact_sha256, observed_at, sample_count,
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
            LIMIT ?
        """
        with self.connect() as connection:
            rows = connection.execute(query, (limit,)).fetchall()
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
        params: list[Any] = []
        where = ""
        if model_name is not None:
            if not isinstance(model_name, str) or not model_name.strip():
                raise ValueError("model_name must be a non-empty string")
            if not isinstance(model_version, str) or not model_version.strip():
                raise ValueError("model_version must be a non-empty string")
            where = "WHERE model_name = ? AND model_version = ?"
            params.extend((model_name.strip(), model_version.strip()))
        params.append(limit)
        query = f"""
            SELECT monitoring_id, model_name, model_version, model_artifact_sha256, observed_at, sample_count,
                   anomaly_rate, latency_p50_ms, latency_p95_ms, missing_rates_json,
                   psi_by_feature_json, alerts_json, labelled_metrics_json, created_at
            FROM model_monitoring_snapshots
            {where}
            ORDER BY observed_at DESC, monitoring_id DESC
            LIMIT ?
        """
        with self.connect() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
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
        updated_at = record["updated_at"].isoformat()

        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                "SELECT revision FROM online_monitor_states WHERE monitor_id = ?",
                (record["monitor_id"],),
            ).fetchone()

            if expected == 0:
                if current is not None:
                    raise OnlineMonitorStateConflictError(
                        f"online monitor {record['monitor_id']!r} already exists"
                    )
                revision = 1
                connection.execute(
                    """INSERT INTO online_monitor_states
                    (monitor_id, schema_version, revision, state_json, state_sha256, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        record["monitor_id"],
                        record["schema_version"],
                        revision,
                        record["state_json"],
                        record["state_sha256"],
                        updated_at,
                    ),
                )
                return revision

            if current is None or int(current["revision"]) != expected:
                actual = None if current is None else int(current["revision"])
                raise OnlineMonitorStateConflictError(
                    f"stale online monitor revision: expected {expected}, found {actual}"
                )
            revision = expected + 1
            cursor = connection.execute(
                """UPDATE online_monitor_states
                SET schema_version = ?, revision = ?, state_json = ?,
                    state_sha256 = ?, updated_at = ?
                WHERE monitor_id = ? AND revision = ?""",
                (
                    record["schema_version"],
                    revision,
                    record["state_json"],
                    record["state_sha256"],
                    updated_at,
                    record["monitor_id"],
                    expected,
                ),
            )
            if cursor.rowcount != 1:
                raise OnlineMonitorStateConflictError(
                    f"online monitor {record['monitor_id']!r} changed during update"
                )
        return revision

    def load_online_monitor_state(self, monitor_id: str) -> dict[str, Any] | None:
        """Load and SHA-256 verify a shared online-monitor state snapshot."""
        normalized = prepare_online_monitor_state(
            monitor_id,
            {"schema_version": 1, "config": {}, "sensors": {}},
        )["monitor_id"]
        with self.connect() as connection:
            row = connection.execute(
                """SELECT monitor_id, schema_version, revision, state_json,
                          state_sha256, updated_at
                   FROM online_monitor_states WHERE monitor_id = ?""",
                (normalized,),
            ).fetchone()
        if row is None:
            return None
        return decode_online_monitor_state(
            monitor_id=str(row["monitor_id"]),
            schema_version=int(row["schema_version"]),
            revision=int(row["revision"]),
            state_json=str(row["state_json"]),
            state_sha256=str(row["state_sha256"]),
            updated_at=str(row["updated_at"]),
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
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            existing = connection.execute(
                "SELECT revision FROM online_stream_states WHERE stream_id = ?",
                (record["stream_id"],),
            ).fetchone()
            if existing is not None:
                raise OnlineStreamStateConflictError(
                    f"online stream {record['stream_id']!r} already exists"
                )
            connection.execute(
                """INSERT INTO online_stream_states
                (stream_id, device_id, schema_version, revision, last_sequence,
                 last_event_id, state_json, state_sha256, updated_at)
                VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?)""",
                (
                    record["stream_id"], record["device_id"], record["schema_version"],
                    record["last_sequence"], record["last_event_id"], record["state_json"],
                    record["state_sha256"], record["updated_at"].isoformat(),
                ),
            )
        return 1

    def load_online_stream_state(self, stream_id: str) -> dict[str, Any] | None:
        """Load and verify one device stream's monitor snapshot and sequence cursor."""
        from .online_state_records import normalize_monitor_id

        normalized = normalize_monitor_id(stream_id)
        with self.connect() as connection:
            row = connection.execute(
                """SELECT stream_id, device_id, schema_version, revision, last_sequence,
                          last_event_id, state_json, state_sha256, updated_at
                   FROM online_stream_states WHERE stream_id = ?""",
                (normalized,),
            ).fetchone()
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
            state_sha256=str(row["state_sha256"]),
            updated_at=str(row["updated_at"]),
        )

    def find_online_stream_events(
        self, stream_id: str, sequence_number: int, source_record_id: str
    ) -> dict[str, Any]:
        """Find a replay by either sequence or source identity, verifying its digest."""
        from .online_state_records import normalize_monitor_id

        normalized = normalize_monitor_id(stream_id)
        with self.connect() as connection:
            by_sequence = connection.execute(
                """SELECT stream_id, sequence_number, source_record_id, result_json,
                          result_sha256, processed_at
                   FROM online_stream_events
                   WHERE stream_id = ? AND sequence_number = ?""",
                (normalized, sequence_number),
            ).fetchone()
            by_source = connection.execute(
                """SELECT stream_id, sequence_number, source_record_id, result_json,
                          result_sha256, processed_at
                   FROM online_stream_events
                   WHERE stream_id = ? AND source_record_id = ?""",
                (normalized, source_record_id),
            ).fetchone()
        def decode(row):
            if row is None:
                return None
            return decode_online_stream_event(
                stream_id=str(row["stream_id"]),
                sequence_number=int(row["sequence_number"]),
                source_record_id=str(row["source_record_id"]),
                result_json=str(row["result_json"]),
                result_sha256=str(row["result_sha256"]),
                processed_at=str(row["processed_at"]),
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
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            current = connection.execute(
                """SELECT device_id, revision, last_sequence
                   FROM online_stream_states WHERE stream_id = ?""",
                (state["stream_id"],),
            ).fetchone()
            if current is None or int(current["revision"]) != expected:
                actual = None if current is None else int(current["revision"])
                raise OnlineStreamStateConflictError(
                    f"stale online stream revision: expected {expected}, found {actual}"
                )
            if str(current["device_id"]) != state["device_id"]:
                raise OnlineStreamStateConflictError("online stream device identity changed")
            expected_sequence = int(current["last_sequence"]) + 1
            if sequence_number != expected_sequence:
                raise OnlineStreamSequenceConflictError(
                    f"expected sequence {expected_sequence}, received {sequence_number}"
                )
            revision = expected + 1
            cursor = connection.execute(
                """UPDATE online_stream_states
                   SET schema_version = ?, revision = ?, last_sequence = ?,
                       last_event_id = ?, state_json = ?, state_sha256 = ?, updated_at = ?
                   WHERE stream_id = ? AND revision = ? AND last_sequence = ?""",
                (
                    state["schema_version"], revision, state["last_sequence"],
                    state["last_event_id"], state["state_json"], state["state_sha256"],
                    state["updated_at"].isoformat(), state["stream_id"], expected,
                    expected_sequence - 1,
                ),
            )
            if cursor.rowcount != 1:
                raise OnlineStreamStateConflictError("online stream cursor changed during commit")
            try:
                connection.execute(
                    """INSERT INTO online_stream_events
                    (stream_id, sequence_number, source_record_id, result_json,
                     result_sha256, processed_at)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        event["stream_id"], event["sequence_number"],
                        event["source_record_id"], event["result_json"],
                        event["result_sha256"], event["processed_at"].isoformat(),
                    ),
                )
            except sqlite3.IntegrityError as exc:
                raise OnlineStreamSequenceConflictError(
                    "sequence or source_record_id is already present in the event ledger"
                ) from exc
        return revision

    def backup(self, destination: str | Path) -> Path:
        """Create a consistent SQLite backup using the online backup API."""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as source, sqlite3.connect(target) as backup:
            source.backup(backup)
        return target

    def close(self) -> None:
        """Included for API symmetry; connections are context-managed."""
        return None


def utc_now_iso() -> str:
    """Return an aware UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()

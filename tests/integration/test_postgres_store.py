"""Integration tests requiring a real PostgreSQL service."""

from __future__ import annotations

import json
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

from iot_sensor_integrity.database import PostgresStore, SQLiteStore  # noqa: E402
from iot_sensor_integrity.database.trust_calibration_archive import (
    export_trust_calibration_archive,
    restore_trust_calibration_archive,
    verify_trust_calibration_archive,
)  # noqa: E402
from iot_sensor_integrity.monitoring import ModelMonitor  # noqa: E402
from iot_sensor_integrity.security.audit import SecurityAuditEvent  # noqa: E402


@pytest.fixture
def postgres_store() -> PostgresStore:
    url = os.environ.get("IOT_POSTGRES_URL")
    if not url:
        pytest.skip("IOT_POSTGRES_URL is not configured")
    store = PostgresStore(url)
    store.initialize()
    yield store
    store.close()


def test_postgres_store_persists_idempotent_trust_calibration_windows(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    report = {
        "model_name": f"trust-policy-{suffix}",
        "model_version": "1.0.0",
        "policy_sha256": "a" * 64,
        "dataset_fingerprint": "b" * 64,
        "label_policy_fingerprint": "c" * 64,
        "window_id": "window-001",
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "sample_count": 40,
        "trusted_label_count": 20,
        "untrusted_label_count": 20,
        "status": "alert",
        "baseline_metrics": {
            "brier_score": 0.08,
            "log_loss": 0.25,
            "expected_calibration_error": 0.04,
            "false_accept_rate": 0.02,
            "trusted_recall": 0.90,
        },
        "window_metrics": {
            "accuracy": 0.70,
            "precision": 0.75,
            "trusted_recall": 0.80,
            "false_accept_rate": 0.10,
            "specificity": 0.90,
            "balanced_accuracy": 0.85,
            "f1": 0.77,
            "brier_score": 0.20,
            "log_loss": 0.55,
            "expected_calibration_error": 0.25,
            "maximum_calibration_error": 0.4,
            "mean_predicted_trust_probability": 0.6,
            "observed_trusted_rate": 0.5,
        },
        "metric_deltas": {
            "brier_score": 0.12,
            "log_loss": 0.30,
            "expected_calibration_error": 0.21,
            "false_accept_rate": 0.08,
            "trusted_recall": -0.10,
        },
        "alerts": ["calibration:brier_degradation", "decision:false_accept_rate"],
    }

    monitoring_id = postgres_store.store_trust_calibration_report(report)
    assert postgres_store.trust_calibration_count(
        report["model_name"], report["model_version"]
    ) == 1
    assert postgres_store.store_trust_calibration_report(report) == monitoring_id
    assert postgres_store.trust_calibration_count() >= 1

    history = postgres_store.trust_calibration_history(
        model_name=report["model_name"],
        model_version=report["model_version"],
    )
    assert len(history) == 1
    assert history[0]["monitoring_id"] == monitoring_id
    assert history[0]["policy_sha256"] == report["policy_sha256"]
    assert history[0]["dataset_fingerprint"] == report["dataset_fingerprint"]
    assert history[0]["label_policy_fingerprint"] == report["label_policy_fingerprint"]
    assert history[0]["window_metrics"]["brier_score"] == pytest.approx(0.20)
    assert history[0]["alerts"] == report["alerts"]

    conflicting = dict(report)
    conflicting["window_metrics"] = dict(report["window_metrics"])
    conflicting["window_metrics"]["brier_score"] = 0.21
    with pytest.raises(ValueError, match="different report content"):
        postgres_store.store_trust_calibration_report(conflicting)
    assert postgres_store.trust_calibration_count(
        report["model_name"], report["model_version"]
    ) == 1


def test_postgres_store_initializes_and_commits_measurements_atomically(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    device_id = f"pg-device-{suffix}"
    sensor_id = f"pg-sensor-{suffix}"
    scenario_id = f"pg-scenario-{suffix}"
    event_id = f"pg-event-{suffix}"
    now = datetime.now(timezone.utc).replace(microsecond=0)
    later = now + timedelta(seconds=1)

    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "value": 21.4,
                "unit": "C",
                "sequence_number": 10,
                "source_record_id": "same-source-id",
                "scenario_id": scenario_id,
                "label": 0,
                "attack_type": None,
                "attack_event_id": None,
            },
            {
                "timestamp": later,
                "received_at": later,
                "event_time": later,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "value": 95.0,
                "unit": "C",
                "sequence_number": 10,
                "source_record_id": "same-source-id",
                "scenario_id": scenario_id,
                "label": 1,
                "attack_type": "false_data_injection",
                "attack_event_id": event_id,
            },
        ]
    )
    before = postgres_store.measurement_count(sensor_id)
    assert postgres_store.store_dataframe(
        frame,
        generator_version="integration-test",
        random_seed=2026,
    ) == 2
    assert postgres_store.measurement_count(sensor_id) == before + 2
    assert postgres_store.health_check()["status"] == "ok"

    # Duplicate source identity and sequence values are retained as replay
    # evidence rather than silently discarded by a uniqueness constraint.
    assert postgres_store.store_dataframe(
        frame.iloc[[1]].copy(),
        generator_version="integration-test",
        random_seed=2026,
    ) == 1
    assert postgres_store.measurement_count(sensor_id) == before + 3


def test_postgres_store_rejects_bad_data_before_writing(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": f"pg-invalid-sensor-{suffix}",
                "device_id": f"pg-invalid-device-{suffix}",
                "sensor_type": "temperature",
                "value": float("nan"),
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": f"pg-invalid-scenario-{suffix}",
            }
        ]
    )
    before = postgres_store.measurement_count()
    with pytest.raises(ValueError, match="non-finite"):
        postgres_store.store_dataframe(frame)
    assert postgres_store.measurement_count() == before



def test_postgres_store_rolls_back_metadata_when_measurement_insert_fails(
    postgres_store: PostgresStore,
) -> None:
    from sqlalchemy.exc import IntegrityError

    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-rollback-sensor-{suffix}"
    device_id = f"pg-rollback-device-{suffix}"
    scenario_id = f"pg-rollback-scenario-{suffix}"
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "value": 20.0,
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": scenario_id,
                "label": 2,  # Violates the database CHECK (0, 1, NULL).
            }
        ]
    )

    with pytest.raises(IntegrityError):
        postgres_store.store_dataframe(frame)

    # Device, sensor and scenario metadata are written in the same transaction
    # as measurements. A constraint failure must roll all of them back.
    with postgres_store._engine.connect() as connection:
        counts = connection.execute(
            postgres_store._text(
                """
                SELECT
                    (SELECT COUNT(*) FROM devices WHERE device_id = :device_id) AS devices,
                    (SELECT COUNT(*) FROM sensors WHERE sensor_id = :sensor_id) AS sensors,
                    (SELECT COUNT(*) FROM scenarios WHERE scenario_id = :scenario_id) AS scenarios
                """
            ),
            {
                "device_id": device_id,
                "sensor_id": sensor_id,
                "scenario_id": scenario_id,
            },
        ).mappings().one()
    assert counts["devices"] == 0
    assert counts["sensors"] == 0
    assert counts["scenarios"] == 0


def test_postgres_store_normalizes_missing_scenario_to_unspecified(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-unspecified-sensor-{suffix}"
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": f"pg-unspecified-device-{suffix}",
                "sensor_type": "temperature",
                "value": 19.8,
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": None,
            }
        ]
    )
    before = postgres_store.measurement_count(sensor_id)
    assert postgres_store.store_dataframe(frame) == 1
    assert postgres_store.measurement_count(sensor_id) == before + 1



def test_postgres_store_persists_model_predictions_without_ground_truth_leakage(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc).replace(microsecond=0)
    later = now + timedelta(seconds=1)
    sensor_id = f"pg-prediction-sensor-{suffix}"
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": f"pg-prediction-device-{suffix}",
                "sensor_type": "temperature",
                "value": 20.0,
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": f"pg-prediction-scenario-{suffix}",
                "label": 0,
                "attack_type": "normal",
                "attack_event_id": None,
            },
            {
                "timestamp": later,
                "received_at": later,
                "event_time": later,
                "sensor_id": sensor_id,
                "device_id": f"pg-prediction-device-{suffix}",
                "sensor_type": "temperature",
                "value": 95.0,
                "unit": "C",
                "sequence_number": 2,
                "scenario_id": f"pg-prediction-scenario-{suffix}",
                "label": 1,
                "attack_type": "false_data_injection",
                "attack_event_id": f"pg-ground-truth-event-{suffix}",
            },
        ]
    )
    with pytest.raises(ValueError, match="stored before predictions"):
        postgres_store.store_predictions(frame, [0, 1])

    postgres_store.store_dataframe(frame, generator_version="integration-test")
    assert postgres_store.store_predictions(
        frame,
        [0, 1],
        anomaly_scores=[0.1, 4.2],
    ) == 2
    assert postgres_store.detection_count(sensor_id) == 2

    with postgres_store._engine.connect() as connection:
        rows = connection.execute(
            postgres_store._text(
                """SELECT predicted_label, anomaly_score, predicted_attack_type, attack_event_id
                   FROM detection_results WHERE sensor_id = :sensor_id
                   ORDER BY event_time"""
            ),
            {"sensor_id": sensor_id},
        ).mappings().all()
    assert [row["predicted_label"] for row in rows] == [0, 1]
    assert [row["anomaly_score"] for row in rows] == pytest.approx([0.1, 4.2])
    assert all(row["predicted_attack_type"] is None for row in rows)
    assert all(row["attack_event_id"] is None for row in rows)


def test_postgres_store_rejects_misaligned_or_nonfinite_predictions(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-invalid-prediction-sensor-{suffix}"
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": f"pg-invalid-prediction-device-{suffix}",
                "sensor_type": "temperature",
                "value": 20.0,
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": f"pg-invalid-prediction-scenario-{suffix}",
            }
        ]
    )
    postgres_store.store_dataframe(frame)
    before = postgres_store.detection_count(sensor_id)
    with pytest.raises(ValueError, match="binary"):
        postgres_store.store_predictions(frame, [2])
    with pytest.raises(ValueError, match="finite non-negative"):
        postgres_store.store_predictions(frame, [1], anomaly_scores=[float("nan")])
    assert postgres_store.detection_count(sensor_id) == before



def test_postgres_store_rejects_sensor_identity_claimed_by_another_device(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-owned-sensor-{suffix}"
    original = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": f"pg-owner-{suffix}",
                "sensor_type": "temperature",
                "value": 20.0,
                "unit": "degC",
                "sequence_number": 1,
                "source_record_id": f"{sensor_id}:1",
            }
        ]
    )
    postgres_store.store_dataframe(original)
    before = postgres_store.measurement_count(sensor_id)

    forged = original.copy(deep=True)
    forged["device_id"] = f"pg-attacker-{suffix}"
    forged["sequence_number"] = 2
    forged["source_record_id"] = f"{sensor_id}:2"

    with pytest.raises(ValueError, match="belongs to another device"):
        postgres_store.store_dataframe(forged)

    assert postgres_store.measurement_count(sensor_id) == before



def test_postgres_store_rejects_sensor_metadata_mutation(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-fixed-sensor-{suffix}"
    original = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": f"pg-fixed-device-{suffix}",
                "sensor_type": "temperature",
                "value": 20.0,
                "unit": "degC",
                "sequence_number": 1,
                "source_record_id": f"{sensor_id}:1",
            }
        ]
    )
    postgres_store.store_dataframe(original)
    before = postgres_store.measurement_count(sensor_id)

    mutated = original.copy(deep=True)
    mutated["sensor_type"] = "pressure"
    mutated["unit"] = "kPa"
    mutated["sequence_number"] = 2
    mutated["source_record_id"] = f"{sensor_id}:2"

    with pytest.raises(ValueError, match="metadata cannot be changed"):
        postgres_store.store_dataframe(mutated)

    assert postgres_store.measurement_count(sensor_id) == before



def test_postgres_store_persists_model_monitoring_snapshots(
    postgres_store: PostgresStore,
) -> None:
    rng = np.random.default_rng(42)
    reference = pd.DataFrame(
        {
            "temperature_z": rng.normal(0.0, 1.0, 120),
            "pressure_delta": rng.normal(0.0, 0.8, 120),
        }
    )
    model_name = f"pg-sensor-detector-{uuid.uuid4().hex}"
    model_version = "2.1.0"
    monitor = ModelMonitor(model_name, model_version).fit_reference(reference)
    current = reference.copy(deep=True)
    current["temperature_z"] += 4.0
    report = monitor.evaluate(
        current,
        predictions=np.ones(len(current), dtype=int),
        inference_latency_ms=np.full(len(current), 12.0),
    )

    before = postgres_store.monitoring_count(model_name, model_version)
    monitoring_id = postgres_store.store_monitoring_report(report)

    assert monitoring_id > 0
    assert postgres_store.monitoring_count(model_name, model_version) == before + 1

    with postgres_store._engine.connect() as connection:
        row = connection.execute(
            postgres_store._text(
                """SELECT model_name, model_version, sample_count, anomaly_rate,
                          missing_rates_json, psi_by_feature_json, alerts_json,
                          labelled_metrics_json, model_artifact_sha256
                   FROM model_monitoring_snapshots WHERE monitoring_id = :monitoring_id"""
            ),
            {"monitoring_id": monitoring_id},
        ).mappings().one()

    import json

    assert row["model_name"] == model_name
    assert row["model_version"] == model_version
    assert row["sample_count"] == 120
    assert row["anomaly_rate"] == pytest.approx(1.0)
    assert json.loads(row["missing_rates_json"])["temperature_z"] == pytest.approx(0.0)
    assert json.loads(row["psi_by_feature_json"])["temperature_z"] > 0.0
    assert "feature_drift:temperature_z" in json.loads(row["alerts_json"])
    assert row["labelled_metrics_json"] is None
    assert row["model_artifact_sha256"] is None

    newer = report.to_dict()
    expected_artifact_digest = "b" * 64
    newer["model_artifact_sha256"] = expected_artifact_digest
    newer["observed_at"] = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
    newer_id = postgres_store.store_monitoring_report(newer)
    latest = [
        item for item in postgres_store.latest_monitoring_reports()
        if item["model_name"] == model_name and item["model_version"] == model_version
    ]
    assert len(latest) == 1
    assert latest[0]["monitoring_id"] == newer_id
    assert latest[0]["sample_count"] == 120
    assert latest[0]["missing_rates"]["temperature_z"] == pytest.approx(0.0)
    assert latest[0]["psi_by_feature"]["temperature_z"] > 0.0
    assert "feature_drift:temperature_z" in latest[0]["alerts"]
    assert latest[0]["labelled_metrics"] is None
    assert latest[0]["model_artifact_sha256"] == expected_artifact_digest
    with pytest.raises(ValueError, match="between 1 and 1000"):
        postgres_store.latest_monitoring_reports(limit=0)


def test_postgres_store_rejects_invalid_monitoring_report_atomically(
    postgres_store: PostgresStore,
) -> None:
    report = {
        "model_name": "bad-detector",
        "model_version": "v1",
        "observed_at": "2026-12-20T12:00:00+00:00",
        "sample_count": 10,
        "anomaly_rate": 1.5,
        "latency_p50_ms": 1.0,
        "latency_p95_ms": 2.0,
        "missing_rates": {"temperature_z": 0.0},
        "psi_by_feature": {"temperature_z": 0.0},
        "alerts": [],
        "labelled_metrics": None,
    }
    before = postgres_store.monitoring_count()
    with pytest.raises(ValueError, match="anomaly_rate"):
        postgres_store.store_monitoring_report(report)
    assert postgres_store.monitoring_count() == before



def test_postgres_store_persists_security_authorization_audit(
    postgres_store: PostgresStore,
) -> None:
    event = SecurityAuditEvent(
        request_id=f"request-{uuid.uuid4().hex}",
        occurred_at=datetime.now(timezone.utc),
        outcome="allowed",
        reason="access_granted",
        actor_sub="mentor-postgres-test",
        actor_issuer="https://identity.example.test/",
        roles=("mentor",),
        scopes=("models:read",),
        models_returned=2,
    )

    log_id = postgres_store.record_security_event(event)
    with postgres_store._engine.connect() as connection:
        row = connection.execute(
            postgres_store._text(
                "SELECT level, event_type, request_id, message "
                "FROM system_logs WHERE log_id = :log_id"
            ),
            {"log_id": log_id},
        ).mappings().one()

    payload = json.loads(row["message"])
    assert row["level"] == "INFO"
    assert row["event_type"] == "security.authorization"
    assert row["request_id"] == event.request_id
    assert payload["outcome"] == "allowed"
    assert payload["models_returned"] == 2
    assert "Bearer " not in row["message"]



def test_postgres_measurement_batch_and_device_audit_commit_atomically(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-audit-sensor-{suffix}"
    device_id = f"pg-audit-device-{suffix}"
    request_id = f"pg-audit-{suffix}"
    frame = pd.DataFrame(
        [{
            "timestamp": now,
            "received_at": now,
            "event_time": now,
            "sensor_id": sensor_id,
            "device_id": device_id,
            "sensor_type": "temperature",
            "value": 20.5,
            "unit": "degC",
            "sequence_number": 1,
            "source_record_id": f"{sensor_id}:1",
            "scenario_id": f"pg-audit-scenario-{suffix}",
        }]
    )
    event = SecurityAuditEvent(
        request_id=request_id,
        occurred_at=now,
        outcome="allowed",
        reason="measurement_batch_accepted",
        action="ingest",
        resource="measurements",
        actor_device_id=device_id,
        http_status=201,
        records_received=1,
        records_accepted=1,
    )

    assert postgres_store.store_dataframe(frame, security_event=event) == 1
    assert postgres_store.measurement_count(sensor_id) == 1
    with postgres_store._engine.connect() as connection:
        row = connection.execute(
            postgres_store._text(
                "SELECT event_type, device_id, request_id, message "
                "FROM system_logs WHERE request_id = :request_id"
            ),
            {"request_id": request_id},
        ).mappings().one()
    payload = json.loads(row["message"])
    assert row["event_type"] == "security.ingestion"
    assert row["device_id"] == device_id
    assert payload["records_accepted"] == 1


def test_postgres_store_persists_device_key_management_audit(
    postgres_store: PostgresStore,
) -> None:
    event = SecurityAuditEvent(
        request_id=f"key-rotation-{uuid.uuid4().hex}",
        occurred_at=datetime.now(timezone.utc),
        outcome="allowed",
        reason="device_key_reload_succeeded",
        actor_sub="administrator-postgres-test",
        actor_issuer="https://identity.example.test/",
        roles=("administrator",),
        scopes=("device-keys:rotate",),
        action="rotate",
        resource="device_keys",
    )

    log_id = postgres_store.record_security_event(event)
    with postgres_store._engine.connect() as connection:
        row = connection.execute(
            postgres_store._text(
                "SELECT level, event_type, request_id, device_id, message "
                "FROM system_logs WHERE log_id = :log_id"
            ),
            {"log_id": log_id},
        ).mappings().one()

    payload = json.loads(row["message"])
    assert row["level"] == "INFO"
    assert row["event_type"] == "security.credential_management"
    assert row["request_id"] == event.request_id
    assert row["device_id"] is None
    assert payload["action"] == "rotate"
    assert payload["resource"] == "device_keys"
    assert payload["actor_sub"] == "administrator-postgres-test"
    assert payload["scopes"] == ["device-keys:rotate"]
    assert "secret-value" not in row["message"]
    assert "access-token" not in row["message"]



def test_postgres_store_persists_online_monitor_state_with_compare_and_swap(
    postgres_store: PostgresStore,
) -> None:
    from iot_sensor_integrity.detection.online import (
        OnlineDetectorConfig,
        OnlineSensorIntegrityMonitor,
    )
    from iot_sensor_integrity.database import OnlineMonitorStateConflictError

    suffix = uuid.uuid4().hex
    monitor_id = f"postgres-monitor-{suffix}"
    config = OnlineDetectorConfig(min_reference_samples=5)
    monitor = OnlineSensorIntegrityMonitor(config).fit(
        {"temperature": np.linspace(18.0, 22.0, 20)}
    )
    monitor.update("temperature", 24.0)
    snapshot = monitor.state_dict()

    assert postgres_store.load_online_monitor_state(monitor_id) is None
    assert postgres_store.save_online_monitor_state(
        monitor_id, snapshot, expected_revision=0
    ) == 1

    loaded = postgres_store.load_online_monitor_state(monitor_id)
    assert loaded is not None
    assert loaded["revision"] == 1
    assert loaded["state"] == snapshot
    restored = OnlineSensorIntegrityMonitor(config).load_state_dict(loaded["state"])
    assert restored.state_dict() == snapshot

    restored.update("temperature", 25.0)
    updated_snapshot = restored.state_dict()
    assert postgres_store.save_online_monitor_state(
        monitor_id, updated_snapshot, expected_revision=1
    ) == 2

    with pytest.raises(OnlineMonitorStateConflictError, match="expected revision 1"):
        postgres_store.save_online_monitor_state(
            monitor_id, snapshot, expected_revision=1
        )
    final = postgres_store.load_online_monitor_state(monitor_id)
    assert final is not None
    assert final["revision"] == 2
    assert final["state"] == updated_snapshot



def test_postgres_online_monitor_state_allows_only_one_concurrent_cas_writer(
    postgres_store: PostgresStore,
) -> None:
    from iot_sensor_integrity.database import OnlineMonitorStateConflictError
    from iot_sensor_integrity.detection.online import (
        OnlineDetectorConfig,
        OnlineSensorIntegrityMonitor,
    )

    monitor_id = f"postgres-cas-concurrent-{uuid.uuid4().hex}"
    rng = np.random.default_rng(42)
    config = OnlineDetectorConfig(min_reference_samples=5)
    monitor = OnlineSensorIntegrityMonitor(config).fit(
        {"temperature": rng.normal(20.0, 0.5, 50)}
    )
    base = monitor.state_dict()
    assert postgres_store.save_online_monitor_state(
        monitor_id, base, expected_revision=0
    ) == 1

    changed_a = json.loads(json.dumps(base))
    changed_a["sensors"]["temperature"]["observations_seen"] += 1
    changed_b = json.loads(json.dumps(base))
    changed_b["sensors"]["temperature"]["observations_seen"] += 2
    barrier = Barrier(2)

    def write(candidate):
        worker_store = PostgresStore(os.environ["IOT_POSTGRES_URL"])
        barrier.wait(timeout=10)
        try:
            return ("saved", worker_store.save_online_monitor_state(
                monitor_id, candidate, expected_revision=1
            ))
        except OnlineMonitorStateConflictError:
            return ("conflict", None)
        finally:
            worker_store.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(write, (changed_a, changed_b)))

    assert sorted(result for result, _ in outcomes) == ["conflict", "saved"]
    final = postgres_store.load_online_monitor_state(monitor_id)
    assert final is not None
    assert final["revision"] == 2
    assert final["state"] in (changed_a, changed_b)



def test_postgres_measurement_audit_and_outbox_share_one_transaction(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    sensor_id = f"pg-outbox-sensor-{suffix}"
    device_id = f"pg-outbox-device-{suffix}"
    scenario_id = f"pg-outbox-scenario-{suffix}"
    outbox_id = f"pg-outbox-{suffix}"
    frame = pd.DataFrame([{
        "timestamp": now,
        "received_at": now,
        "event_time": now,
        "sensor_id": sensor_id,
        "device_id": device_id,
        "sensor_type": "temperature",
        "value": 22.5,
        "unit": "degC",
        "sequence_number": 1,
        "source_record_id": f"{sensor_id}:1",
        "scenario_id": scenario_id,
    }])
    event = {
        "outbox_id": outbox_id,
        "event": {
            "device_id": device_id,
            "sensor_id": sensor_id,
            "sequence_number": 1,
            "source_record_id": f"{sensor_id}:1",
            "value": 22.5,
        },
    }
    audit = SecurityAuditEvent(
        request_id=uuid.uuid4().hex,
        occurred_at=now,
        outcome="allowed",
        reason="measurement_batch_accepted",
        action="ingest",
        resource="measurements",
        actor_device_id=device_id,
        http_status=201,
        records_received=1,
        records_accepted=1,
    )
    assert postgres_store.store_dataframe(
        frame, security_event=audit, outbox_events=[event]
    ) == 1
    assert postgres_store.outbox_count("pending") >= 1

    claimed = postgres_store.claim_online_event_outbox(
        f"worker-{suffix}", limit=10, lease_seconds=60
    )
    selected = next(item for item in claimed if item["outbox_id"] == outbox_id)
    assert selected["event"]["sensor_id"] == sensor_id
    assert selected["attempt_count"] == 1
    worker_id = f"worker-{suffix}"
    assert postgres_store.mark_online_event_outbox_published(outbox_id, worker_id) is True
    assert postgres_store.mark_online_event_outbox_published(outbox_id, worker_id) is False
    assert postgres_store.outbox_count("published") >= 1



def test_postgres_outbox_lease_is_exclusive_and_expired_lease_is_reclaimable(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    device_id = f"pg-outbox-lease-device-{suffix}"
    sensor_id = f"pg-outbox-lease-sensor-{suffix}"
    source_record_id = f"{sensor_id}:1"
    outbox_id = f"pg-outbox-lease-{suffix}"
    frame = pd.DataFrame(
        [{
            "timestamp": now,
            "received_at": now,
            "event_time": now,
            "sensor_id": sensor_id,
            "device_id": device_id,
            "sensor_type": "temperature",
            "value": 20.5,
            "unit": "degC",
            "sequence_number": 1,
            "source_record_id": source_record_id,
            "scenario_id": f"pg-outbox-lease-scenario-{suffix}",
        }]
    )
    envelope = {
        "outbox_id": outbox_id,
        "event": {
            "device_id": device_id,
            "sensor_id": sensor_id,
            "sequence_number": 1,
            "source_record_id": source_record_id,
            "value": 20.5,
        },
    }
    assert postgres_store.store_dataframe(
        frame,
        outbox_events=[envelope],
    ) == 1

    barrier = Barrier(2)

    def claim(worker_id: str):
        worker_store = PostgresStore(os.environ["IOT_POSTGRES_URL"])
        try:
            barrier.wait(timeout=10)
            return worker_id, worker_store.claim_online_event_outbox(
                worker_id, limit=1, lease_seconds=60
            )
        finally:
            worker_store.close()

    workers = (f"pg-outbox-worker-a-{suffix}", f"pg-outbox-worker-b-{suffix}")
    with ThreadPoolExecutor(max_workers=2) as executor:
        claims = list(executor.map(claim, workers))

    successful = [(worker_id, rows) for worker_id, rows in claims if rows]
    empty = [(worker_id, rows) for worker_id, rows in claims if not rows]
    assert len(successful) == 1
    assert len(empty) == 1
    owner, rows = successful[0]
    assert rows[0]["outbox_id"] == outbox_id
    assert rows[0]["attempt_count"] == 1

    # Expire the original lease through the administrative test connection.
    with postgres_store._engine.begin() as connection:
        connection.execute(
            postgres_store._text(
                """UPDATE online_event_outbox
                SET lease_expires_at = now() - interval '1 second'
                WHERE outbox_id = :outbox_id"""
            ),
            {"outbox_id": outbox_id},
        )

    next_owner = empty[0][0]
    reclaimed = postgres_store.claim_online_event_outbox(
        next_owner, limit=1, lease_seconds=60
    )
    assert len(reclaimed) == 1
    assert reclaimed[0]["outbox_id"] == outbox_id
    assert reclaimed[0]["attempt_count"] == 2

    # The stale lease owner cannot publish after another worker reclaimed it.
    assert postgres_store.mark_online_event_outbox_published(outbox_id, owner) is False
    assert postgres_store.mark_online_event_outbox_published(outbox_id, next_owner) is True
    assert postgres_store.outbox_count("published") >= 1


def test_postgres_outbox_age_and_expired_lease_metrics(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    device_id = f"pg-outbox-monitor-device-{suffix}"
    sensor_id = f"pg-outbox-monitor-sensor-{suffix}"
    outbox_id = f"pg-outbox-monitor-{suffix}"
    frame = pd.DataFrame([{
        "timestamp": now,
        "received_at": now,
        "event_time": now,
        "sensor_id": sensor_id,
        "device_id": device_id,
        "sensor_type": "temperature",
        "value": 20.5,
        "unit": "degC",
        "sequence_number": 1,
        "source_record_id": f"{sensor_id}:1",
        "scenario_id": f"pg-outbox-monitor-scenario-{suffix}",
    }])
    envelope = {
        "outbox_id": outbox_id,
        "event": {
            "device_id": device_id,
            "sensor_id": sensor_id,
            "sequence_number": 1,
            "source_record_id": f"{sensor_id}:1",
            "value": 20.5,
        },
    }

    assert postgres_store.outbox_oldest_age_seconds("pending") is None
    assert postgres_store.outbox_expired_lease_count() == 0
    assert postgres_store.store_dataframe(frame, outbox_events=[envelope]) == 1
    pending_age = postgres_store.outbox_oldest_age_seconds("pending")
    assert pending_age is not None and 0.0 <= pending_age < 5.0

    worker_id = f"pg-monitor-worker-{suffix}"
    claimed = postgres_store.claim_online_event_outbox(worker_id, limit=1, lease_seconds=60)
    assert len(claimed) == 1
    assert claimed[0]["outbox_id"] == outbox_id
    leased_age = postgres_store.outbox_oldest_age_seconds("leased")
    assert leased_age is not None and leased_age >= 0.0
    assert postgres_store.outbox_oldest_age_seconds("pending") is None

    with postgres_store._engine.begin() as connection:
        connection.execute(
            postgres_store._text(
                """UPDATE online_event_outbox
                SET lease_expires_at = now() - interval '1 second'
                WHERE outbox_id = :outbox_id"""
            ),
            {"outbox_id": outbox_id},
        )
    assert postgres_store.outbox_expired_lease_count() == 1

    reclaimed = postgres_store.claim_online_event_outbox(
        f"{worker_id}-retry", limit=1, lease_seconds=60
    )
    assert len(reclaimed) == 1
    assert reclaimed[0]["outbox_id"] == outbox_id
    assert postgres_store.outbox_expired_lease_count() == 0
    assert postgres_store.mark_online_event_outbox_published(
        outbox_id, f"{worker_id}-retry"
    )
    assert postgres_store.outbox_oldest_age_seconds("leased") is None

    with pytest.raises(ValueError, match="status must be pending or leased"):
        postgres_store.outbox_oldest_age_seconds("published")


def test_postgres_model_monitoring_history_returns_ordered_snapshots(
    postgres_store: PostgresStore,
) -> None:
    rng = np.random.default_rng(2026)
    reference = pd.DataFrame(
        {
            "temperature_z": rng.normal(0.0, 1.0, 80),
            "pressure_delta": rng.normal(0.0, 0.8, 80),
        }
    )
    current = reference.copy(deep=True)
    current["temperature_z"] += 3.0
    model_name = f"pg-history-detector-{uuid.uuid4().hex}"
    model_version = "1.0.0"
    monitor = ModelMonitor(model_name, model_version).fit_reference(reference)

    first = monitor.evaluate(
        current,
        predictions=np.zeros(len(current), dtype=int),
        inference_latency_ms=np.full(len(current), 8.0),
        observed_at=datetime(2026, 12, 22, 10, 0, tzinfo=timezone.utc),
    )
    second = monitor.evaluate(
        current,
        predictions=np.ones(len(current), dtype=int),
        inference_latency_ms=np.full(len(current), 12.0),
        observed_at=datetime(2026, 12, 22, 11, 0, tzinfo=timezone.utc),
    )
    other_model = ModelMonitor("pg-history-other", "2.0.0").fit_reference(reference)
    other_report = other_model.evaluate(
        current,
        predictions=np.zeros(len(current), dtype=int),
        inference_latency_ms=np.full(len(current), 9.0),
        observed_at=datetime(2026, 12, 22, 10, 30, tzinfo=timezone.utc),
    )
    first_id = postgres_store.store_monitoring_report(first)
    other_id = postgres_store.store_monitoring_report(other_report)
    second_id = postgres_store.store_monitoring_report(second)

    history = postgres_store.monitoring_history(limit=1000)
    recent_ids = [
        row["monitoring_id"]
        for row in history
        if row["monitoring_id"] in {first_id, other_id, second_id}
    ]
    assert recent_ids == [second_id, other_id, first_id]

    filtered = postgres_store.monitoring_history(
        limit=10,
        model_name=model_name,
        model_version=model_version,
    )
    assert [row["monitoring_id"] for row in filtered] == [second_id, first_id]
    assert filtered[0]["latency_p50_ms"] == pytest.approx(12.0)
    assert filtered[0]["sample_count"] == 80
    assert filtered[0]["alerts"]

    with pytest.raises(ValueError, match="supplied together"):
        postgres_store.monitoring_history(model_version=model_version)



def test_postgres_trust_history_archive_restores_to_sqlite_with_provenance(
    postgres_store: PostgresStore,
    tmp_path,
) -> None:
    suffix = uuid.uuid4().hex
    created_at = datetime(2026, 12, 22, 12, 30, tzinfo=timezone.utc)
    report = {
        "model_name": f"trust-archive-pg-{suffix}",
        "model_version": "1.0.0",
        "policy_sha256": "a" * 64,
        "dataset_fingerprint": "b" * 64,
        "label_policy_fingerprint": "c" * 64,
        "window_id": "postgres-window-001",
        "observed_at": created_at.isoformat(),
        "sample_count": 40,
        "trusted_label_count": 20,
        "untrusted_label_count": 20,
        "status": "ok",
        "baseline_metrics": {
            "brier_score": 0.08,
            "log_loss": 0.25,
            "expected_calibration_error": 0.04,
            "false_accept_rate": 0.02,
            "trusted_recall": 0.90,
        },
        "window_metrics": {
            "accuracy": 0.90,
            "precision": 0.92,
            "trusted_recall": 0.88,
            "false_accept_rate": 0.04,
            "specificity": 0.96,
            "balanced_accuracy": 0.92,
            "f1": 0.90,
            "brier_score": 0.10,
            "log_loss": 0.30,
            "expected_calibration_error": 0.06,
            "maximum_calibration_error": 0.12,
            "mean_predicted_trust_probability": 0.61,
            "observed_trusted_rate": 0.60,
        },
        "metric_deltas": {
            "brier_score": 0.02,
            "log_loss": 0.05,
            "expected_calibration_error": 0.02,
            "false_accept_rate": 0.02,
            "trusted_recall": -0.02,
        },
        "alerts": [],
    }
    postgres_store.store_trust_calibration_report(report, created_at=created_at)

    archive_dir = tmp_path / "postgres-trust-archive"
    export_result = export_trust_calibration_archive(
        postgres_store,
        archive_dir,
        page_size=1,
    )
    verified = verify_trust_calibration_archive(archive_dir)
    assert export_result["record_count"] == verified["record_count"]
    assert verified["verification"] == "ok"

    restored_store = SQLiteStore(tmp_path / "restored-from-postgres.sqlite3")
    restored_store.initialize()
    try:
        first = restore_trust_calibration_archive(restored_store, archive_dir)
        second = restore_trust_calibration_archive(restored_store, archive_dir)
        assert first["records_added"] == export_result["record_count"]
        assert second["records_added"] == 0
        assert second["records_already_present"] == export_result["record_count"]

        restored = restored_store.trust_calibration_history(
            model_name=report["model_name"],
            model_version=report["model_version"],
        )
        assert len(restored) == 1
        assert restored[0]["created_at"] == created_at.isoformat()
        assert restored[0]["policy_sha256"] == report["policy_sha256"]
        assert restored[0]["dataset_fingerprint"] == report["dataset_fingerprint"]
        assert restored[0]["label_policy_fingerprint"] == report["label_policy_fingerprint"]
        assert restored[0]["window_id"] == report["window_id"]
    finally:
        restored_store.close()

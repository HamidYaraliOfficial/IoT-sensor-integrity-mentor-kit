"""SQLite persistence tests for registered trust-calibration drift windows."""
from __future__ import annotations

import hashlib

import numpy as np
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection import fit_calibrated_sensor_trust_policy, predict_sensor_trust_policy
from iot_sensor_integrity.monitoring import TrustCalibrationDriftConfig, TrustCalibrationDriftMonitor
from iot_sensor_integrity.registry import ModelArtifactRegistry, register_sensor_trust_policy


_FEATURES = (
    "freshness",
    "signal_quality",
    "physical_consistency",
    "history_reliability",
)


def _split(prefix: str):
    labels = np.tile(np.asarray([0, 0, 0, 0, 1, 1, 1, 1], dtype=np.int8), 4)
    indices = np.arange(len(labels))
    jitter = (indices % 4) * 0.006
    negative = labels == 0
    values = {
        "freshness": np.where(negative, 0.18, 0.88) + jitter,
        "signal_quality": np.where(negative, 0.24, 0.92) + jitter,
        "physical_consistency": np.where(negative, 0.20, 0.94) + jitter,
        "history_reliability": np.where(negative, 0.16, 0.86) + jitter,
    }
    authentic = np.ones(len(labels), dtype=bool)
    authentic[np.arange(0, len(labels), 8)] = False
    features = {
        **{key: np.clip(value, 0.0, 1.0) for key, value in values.items()},
        "message_authentic": authentic,
    }
    groups = np.repeat([f"{prefix}-sensor-{index}" for index in range(4)], 8)
    return features, labels, groups


def _monitor(tmp_path):
    arguments = {}
    for split_name in ("weight_fit", "calibration", "operating", "holdout"):
        features, labels, groups = _split(split_name)
        arguments[f"{split_name}_features"] = features
        arguments[f"{split_name}_labels"] = labels
        arguments[f"{split_name}_group_ids"] = groups
    policy = fit_calibrated_sensor_trust_policy(
        **arguments,
        max_false_accept_rate=0.0,
        min_trusted_recall=0.80,
    )
    registry = ModelArtifactRegistry(tmp_path / "policy-registry")
    record = register_sensor_trust_policy(
        registry,
        policy,
        model_name="persisted-trust",
        version="1.0.0",
        dataset_fingerprint=hashlib.sha256(b"canonical-window-dataset").hexdigest(),
        label_policy_fingerprint=hashlib.sha256(b"approved-label-protocol").hexdigest(),
    )
    features, labels, _groups = _split("holdout")
    prediction = predict_sensor_trust_policy(features, policy)
    drift_monitor = TrustCalibrationDriftMonitor.from_registry(
        registry,
        model_name="persisted-trust",
        version="1.0.0",
        config=TrustCalibrationDriftConfig(min_window_samples=16),
    )
    report = drift_monitor.evaluate_window(
        window_id="window-0001",
        probabilities=prediction["calibrated_trust_probability"],
        labels=labels,
        message_authentic=features["message_authentic"],
    )
    return policy, record, report, drift_monitor, features, labels


def test_sqlite_persists_registered_trust_calibration_window_and_policy_identity(tmp_path) -> None:
    _policy, record, report, _monitor_value, _features, _labels = _monitor(tmp_path)
    store = SQLiteStore(tmp_path / "trust-monitoring.sqlite3")
    store.initialize()

    monitoring_id = store.store_trust_calibration_report(report)
    assert store.trust_calibration_count() == 1
    assert store.trust_calibration_count("persisted-trust", "1.0.0") == 1

    # Retries for the same immutable window are idempotent.
    assert store.store_trust_calibration_report(report) == monitoring_id
    assert store.trust_calibration_count() == 1

    history = store.trust_calibration_history(
        model_name="persisted-trust",
        model_version="1.0.0",
    )
    assert len(history) == 1
    saved = history[0]
    assert saved["monitoring_id"] == monitoring_id
    assert saved["policy_sha256"] == record["sha256"]
    assert saved["dataset_fingerprint"] == record["dataset_fingerprint"]
    assert saved["label_policy_fingerprint"] == record["tags"]["label_policy_fingerprint"]
    assert saved["window_id"] == "window-0001"
    assert saved["sample_count"] == 32
    assert saved["status"] == "ok"
    assert saved["window_metrics"]["brier_score"] == pytest.approx(
        dict(report.window_metrics)["brier_score"]
    )


def test_sqlite_rejects_reuse_of_window_id_with_different_report(tmp_path) -> None:
    _policy, _record, report, monitor, features, labels = _monitor(tmp_path)
    store = SQLiteStore(tmp_path / "duplicate-window.sqlite3")
    store.initialize()
    store.store_trust_calibration_report(report)

    prediction = predict_sensor_trust_policy(features, _policy)
    changed = prediction["calibrated_trust_probability"].copy()
    changed[features["message_authentic"]] = 1.0 - changed[
        features["message_authentic"]
    ]
    conflicting = monitor.evaluate_window(
        window_id=report.window_id,
        probabilities=changed,
        labels=labels,
        message_authentic=features["message_authentic"],
    )
    with pytest.raises(ValueError, match="different report content"):
        store.store_trust_calibration_report(conflicting)
    assert store.trust_calibration_count() == 1


def test_sqlite_persists_insufficient_sample_alert_without_calling_it_healthy(tmp_path) -> None:
    _policy, record, _report, monitor, _features, _labels = _monitor(tmp_path)
    report = monitor.evaluate_window(
        window_id="window-too-small",
        probabilities=[0.8, 0.0, 0.9],
        labels=[1, 0, 1],
        message_authentic=[True, False, True],
    )
    assert report.status == "insufficient_samples"

    store = SQLiteStore(tmp_path / "insufficient-window.sqlite3")
    store.initialize()
    store.store_trust_calibration_report(report)
    saved = store.trust_calibration_history()[0]
    assert saved["policy_sha256"] == record["sha256"]
    assert saved["window_metrics"] == {}
    assert saved["alerts"] == ["insufficient_samples_or_class_support"]


def test_sqlite_rejects_invalid_policy_hash_and_inconsistent_label_counts(tmp_path) -> None:
    _policy, _record, report, _monitor_value, _features, _labels = _monitor(tmp_path)
    store = SQLiteStore(tmp_path / "invalid-window.sqlite3")
    store.initialize()
    payload = report.to_dict()
    payload["policy_sha256"] = "not-a-sha"
    with pytest.raises(ValueError, match="policy_sha256"):
        store.store_trust_calibration_report(payload)

    payload = report.to_dict()
    payload["trusted_label_count"] += 1
    with pytest.raises(ValueError, match="sum to sample_count"):
        store.store_trust_calibration_report(payload)
    assert store.trust_calibration_count() == 0


def test_sqlite_history_validates_filters_and_limit(tmp_path) -> None:
    _policy, _record, report, _monitor_value, _features, _labels = _monitor(tmp_path)
    store = SQLiteStore(tmp_path / "history-window.sqlite3")
    store.initialize()
    store.store_trust_calibration_report(report)
    with pytest.raises(ValueError, match="supplied together"):
        store.trust_calibration_history(model_name="persisted-trust")
    with pytest.raises(ValueError, match="between 1 and 1000"):
        store.trust_calibration_history(limit=0)

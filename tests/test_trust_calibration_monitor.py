"""Label-aware calibration drift monitoring for registry-loaded trust policies."""
from __future__ import annotations

import hashlib

import numpy as np
import pytest

from iot_sensor_integrity.detection import fit_calibrated_sensor_trust_policy, predict_sensor_trust_policy
from iot_sensor_integrity.monitoring.trust_calibration import (
    TrustCalibrationDriftConfig,
    TrustCalibrationDriftMonitor,
)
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


def _registry(tmp_path):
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
        model_name="sensor-trust",
        version="1.0.0",
        dataset_fingerprint=hashlib.sha256(b"canonical-four-split-bundle").hexdigest(),
        label_policy_fingerprint=hashlib.sha256(b"approved-label-policy").hexdigest(),
    )
    return registry, record, policy, _split("holdout")


def test_registered_policy_monitor_compares_window_to_frozen_holdout_baseline(tmp_path) -> None:
    registry, record, policy, (features, labels, _groups) = _registry(tmp_path)
    monitor = TrustCalibrationDriftMonitor.from_registry(
        registry,
        model_name="sensor-trust",
        version="1.0.0",
        config=TrustCalibrationDriftConfig(min_window_samples=16),
    )
    inference = predict_sensor_trust_policy(features, policy)
    report = monitor.evaluate_window(
        window_id="plant-a-window-0001",
        probabilities=inference["calibrated_trust_probability"],
        labels=labels,
        message_authentic=features["message_authentic"],
    )

    assert report.status == "ok"
    assert report.alerts == ()
    assert report.policy_sha256 == record["sha256"]
    assert report.dataset_fingerprint == record["dataset_fingerprint"]
    assert report.label_policy_fingerprint == record["tags"]["label_policy_fingerprint"]
    assert dict(report.metric_deltas)["brier_score"] == pytest.approx(0.0)
    assert report.to_dict()["model_version"] == "1.0.0"


def test_degraded_probabilities_raise_calibration_and_operating_alerts(tmp_path) -> None:
    registry, _record, policy, (features, labels, _groups) = _registry(tmp_path)
    monitor = TrustCalibrationDriftMonitor.from_registry(
        registry,
        model_name="sensor-trust",
        version="1.0.0",
        config=TrustCalibrationDriftConfig(
            min_window_samples=16,
            max_brier_degradation=0.0,
            max_log_loss_degradation=0.0,
            max_expected_calibration_error=0.0,
            max_false_accept_increase=0.0,
            max_trusted_recall_drop=0.0,
        ),
    )
    inference = predict_sensor_trust_policy(features, policy)
    degraded = inference["calibrated_trust_probability"].copy()
    authenticated = features["message_authentic"]
    degraded[authenticated] = 1.0 - degraded[authenticated]

    report = monitor.evaluate_window(
        window_id="plant-a-window-degraded",
        probabilities=degraded,
        labels=labels,
        message_authentic=authenticated,
    )

    assert report.status == "alert"
    assert any(item.startswith("calibration:") for item in report.alerts)
    assert dict(report.window_metrics)["brier_score"] > dict(report.baseline_metrics)["brier_score"]


def test_small_or_single_class_window_is_reported_as_insufficient_not_healthy(tmp_path) -> None:
    registry, _record, _policy, _split_data = _registry(tmp_path)
    monitor = TrustCalibrationDriftMonitor.from_registry(
        registry,
        model_name="sensor-trust",
        version="1.0.0",
        config=TrustCalibrationDriftConfig(min_window_samples=16),
    )
    report = monitor.evaluate_window(
        window_id="plant-a-window-small",
        probabilities=[0.8, 0.7, 0.0],
        labels=[1, 1, 0],
        message_authentic=[True, True, False],
    )
    assert report.status == "insufficient_samples"
    assert report.window_metrics == ()
    assert "insufficient_samples_or_class_support" in report.alerts


@pytest.mark.parametrize(
    ("probabilities", "labels", "authentic", "message"),
    [
        ([0.9], [1, 0], [True], "aligned"),
        ([0.9], [1], [1], "boolean array"),
        ([0.9], [1], [False], "labelled untrusted"),
        ([0.9], [0], [False], "zero trust probability"),
        ([float("nan")], [0], [True], "finite 1D"),
        ([1.2], [1], [True], "finite 1D"),
        ([0.9], [2], [True], "binary integer"),
    ],
)
def test_monitor_rejects_malformed_window_data(
    tmp_path, probabilities, labels, authentic, message
) -> None:
    registry, _record, _policy, _split_data = _registry(tmp_path)
    monitor = TrustCalibrationDriftMonitor.from_registry(
        registry, model_name="sensor-trust", version="1.0.0"
    )
    with pytest.raises(ValueError, match=message):
        monitor.evaluate_window(
            window_id="invalid-window",
            probabilities=probabilities,
            labels=labels,
            message_authentic=authentic,
        )


def test_monitor_rejects_naive_timestamps_and_invalid_window_ids(tmp_path) -> None:
    from datetime import datetime

    registry, _record, _policy, (features, labels, _groups) = _registry(tmp_path)
    monitor = TrustCalibrationDriftMonitor.from_registry(
        registry, model_name="sensor-trust", version="1.0.0"
    )
    inference = predict_sensor_trust_policy(features, _policy)
    with pytest.raises(ValueError, match="timezone-aware"):
        monitor.evaluate_window(
            window_id="naive-time",
            probabilities=inference["calibrated_trust_probability"],
            labels=labels,
            message_authentic=features["message_authentic"],
            observed_at=datetime(2026, 12, 22, 12, 0),
        )
    with pytest.raises(ValueError, match="window_id"):
        monitor.evaluate_window(
            window_id=" ",
            probabilities=inference["calibrated_trust_probability"],
            labels=labels,
            message_authentic=features["message_authentic"],
        )


def test_monitor_config_rejects_invalid_tolerances() -> None:
    with pytest.raises(ValueError, match="max_expected_calibration_error"):
        TrustCalibrationDriftConfig(max_expected_calibration_error=1.1)
    with pytest.raises(ValueError, match="min_window_samples"):
        TrustCalibrationDriftConfig(min_window_samples=1)

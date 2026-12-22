from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.monitoring import ModelMonitor, ModelMonitoringPolicy
from iot_sensor_integrity.registry import ModelArtifactRegistry


def reference_frame(seed: int = 42, samples: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "temperature_z": rng.normal(0.0, 1.0, samples),
            "pressure_delta": rng.normal(0.0, 0.8, samples),
            "sequence_gap": rng.poisson(0.2, samples).astype(float),
        }
    )


def test_stable_window_has_no_drift_alert_and_keeps_reference_frozen() -> None:
    reference = reference_frame()
    monitor = ModelMonitor("sensor-detector", "1.0.0")
    monitor.fit_reference(reference)
    before = {name: values.copy() for name, values in monitor._reference.items()}

    report = monitor.evaluate(
        reference.copy(),
        predictions=np.zeros(len(reference), dtype=int),
        inference_latency_ms=np.full(len(reference), 5.0),
    )

    assert report.sample_count == len(reference)
    assert report.model_name == "sensor-detector"
    assert report.model_version == "1.0.0"
    assert report.alerts == ()
    assert all(value == pytest.approx(0.0) for value in report.psi_by_feature.values())
    assert monitor.feature_names == tuple(reference.columns)
    for name in before:
        np.testing.assert_array_equal(monitor._reference[name], before[name])


def test_shifted_feature_distribution_emits_feature_drift_alert() -> None:
    reference = reference_frame()
    monitor = ModelMonitor(
        "sensor-detector",
        "1.0.0",
        policy=ModelMonitoringPolicy(psi_threshold=0.15),
    ).fit_reference(reference)

    shifted = reference.copy(deep=True)
    shifted["temperature_z"] += 8.0
    report = monitor.evaluate(
        shifted,
        predictions=np.zeros(len(shifted), dtype=int),
        inference_latency_ms=np.full(len(shifted), 4.0),
    )

    assert report.psi_by_feature["temperature_z"] > 0.15
    assert "feature_drift:temperature_z" in report.alerts


def test_missingness_anomaly_rate_and_latency_alerts_are_separate() -> None:
    reference = reference_frame()
    monitor = ModelMonitor(
        "sensor-detector",
        "2.0.0",
        policy=ModelMonitoringPolicy(
            max_missing_rate=0.1,
            max_anomaly_rate=0.3,
            max_latency_p95_ms=50.0,
        ),
    ).fit_reference(reference)
    current = reference.copy(deep=True)
    current.loc[:100, "pressure_delta"] = np.nan
    predictions = np.ones(len(current), dtype=int)
    latency = np.full(len(current), 120.0)

    report = monitor.evaluate(current, predictions, latency)

    assert report.missing_rates["pressure_delta"] > 0.1
    assert "missing_rate:pressure_delta" in report.alerts
    assert "anomaly_rate" in report.alerts
    assert "inference_latency_p95" in report.alerts
    assert report.latency_p95_ms == pytest.approx(120.0)
    assert report.anomaly_rate == pytest.approx(1.0)


def test_labelled_quality_is_optional_and_not_required_for_monitoring() -> None:
    reference = reference_frame(samples=40)
    monitor = ModelMonitor("detector", "v1").fit_reference(reference)
    predictions = np.array([0, 1, 1, 1], dtype=int)
    features = reference.iloc[:4].copy()

    unlabeled = monitor.evaluate(features, predictions, [1.0, 2.0, 3.0, 4.0])
    labelled = monitor.evaluate(
        features,
        predictions,
        [1.0, 2.0, 3.0, 4.0],
        y_true=np.array([0, 0, 1, 1]),
    )

    assert unlabeled.labelled_metrics is None
    assert labelled.labelled_metrics is not None
    assert labelled.labelled_metrics["tp"] == 2
    assert labelled.labelled_metrics["tn"] == 1
    assert labelled.labelled_metrics["fp"] == 1
    assert labelled.to_dict()["labelled_metrics"]["f1"] == pytest.approx(0.8)


def test_constant_reference_feature_detects_a_later_shift() -> None:
    reference = pd.DataFrame({"flat_feature": np.zeros(100)})
    monitor = ModelMonitor("detector", "v1").fit_reference(reference)
    changed = pd.DataFrame({"flat_feature": np.full(100, 10.0)})

    report = monitor.evaluate(changed, np.zeros(100), np.ones(100))

    assert report.psi_by_feature["flat_feature"] > 0.2
    assert "feature_drift:flat_feature" in report.alerts


def test_schema_prediction_latency_and_label_alignment_are_validated() -> None:
    reference = reference_frame(samples=40)
    monitor = ModelMonitor("detector", "v1").fit_reference(reference)
    with pytest.raises(ValueError, match="exactly"):
        monitor.evaluate(
            reference.rename(columns={"temperature_z": "temperature"}),
            np.zeros(40),
            np.ones(40),
        )
    with pytest.raises(ValueError, match="binary"):
        monitor.evaluate(reference, np.full(40, 2), np.ones(40))
    with pytest.raises(ValueError, match="aligned"):
        monitor.evaluate(reference, np.zeros(40), np.ones(39))
    with pytest.raises(ValueError, match="finite and non-negative"):
        monitor.evaluate(reference, np.zeros(40), np.full(40, np.nan))
    with pytest.raises(ValueError, match="aligned"):
        monitor.evaluate(reference, np.zeros(40), np.ones(40), y_true=np.zeros(39))


def test_reference_requires_minimum_finite_samples_and_numeric_feature() -> None:
    monitor = ModelMonitor(
        "detector",
        "v1",
        policy=ModelMonitoringPolicy(min_reference_samples=30),
    )
    with pytest.raises(ValueError, match="finite reference samples"):
        monitor.fit_reference(pd.DataFrame({"x": [1.0, 2.0, np.nan]}))
    with pytest.raises(ValueError, match="finite reference samples"):
        monitor.fit_reference(pd.DataFrame({"x": ["bad"] * 40}))


def test_registered_model_artifact_is_verified_before_each_monitoring_window(
    tmp_path,
) -> None:
    artifact = tmp_path / "weights.bin"
    artifact.write_bytes(b"synthetic-model")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    registered = registry.register(
        artifact,
        model_name="detector",
        version="v1",
        algorithm="isolation-forest",
        framework="scikit-learn",
    )
    monitor = ModelMonitor(
        "detector",
        "v1",
        registry=registry,
    ).fit_reference(reference_frame())

    artifact_copy = tmp_path / "registry" / registered["artifact_path"]
    assert registry.verify("detector", "v1")
    report = monitor.evaluate(
        reference_frame(),
        np.zeros(300),
        np.ones(300),
    )
    assert report.model_artifact_sha256 == registered["sha256"]
    assert report.to_dict()["model_artifact_sha256"] == registered["sha256"]

    artifact_copy.write_bytes(b"tampered-model")
    with pytest.raises(RuntimeError, match="failed verification"):
        monitor.evaluate(
            reference_frame(),
            np.zeros(300),
            np.ones(300),
        )


def test_report_contains_utc_timestamp_and_json_safe_values() -> None:
    reference = reference_frame(samples=40)
    monitor = ModelMonitor("detector", "v1").fit_reference(reference)
    report = monitor.evaluate(reference, np.zeros(40), np.ones(40))
    assert report.observed_at.endswith("+00:00")
    assert report.to_dict()["sample_count"] == 40

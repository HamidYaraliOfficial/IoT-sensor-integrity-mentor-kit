import numpy as np
import pytest

from iot_sensor_integrity.detection.drift import (
    DriftConfig,
    MultiSensorDriftMonitor,
    PageHinkleyDriftDetector,
)


def test_persistent_positive_shift_is_detected():
    rng = np.random.default_rng(42)
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=50, delta=0.2, threshold=8.0)
    ).fit(rng.normal(0.0, 1.0, 200))
    results = detector.update_many([2.5] * 20)
    first_alarm = next(i for i, result in enumerate(results) if result.drift_detected)
    assert first_alarm < 10
    assert results[-1].direction == "positive"


def test_persistent_negative_shift_is_detected():
    rng = np.random.default_rng(43)
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=50, delta=0.2, threshold=8.0)
    ).fit(rng.normal(0.0, 1.0, 200))
    results = detector.update_many([-2.5] * 20)
    assert any(result.drift_detected for result in results)
    assert results[-1].direction == "negative"


def test_stable_stream_does_not_alarm_with_conservative_threshold():
    rng = np.random.default_rng(44)
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=50, delta=0.25, threshold=25.0)
    ).fit(rng.normal(0.0, 1.0, 300))
    results = detector.update_many(rng.normal(0.0, 1.0, 500))
    assert not any(result.drift_detected for result in results)


def test_missing_values_do_not_change_evidence_or_score_count():
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=10)
    ).fit(np.linspace(1.0, 2.0, 20))
    result = detector.update(None)
    assert result.observations_seen == 1
    assert result.observations_scored == 0
    assert result.positive_statistic == 0.0
    result = detector.update(float("nan"))
    assert result.observations_seen == 2
    assert result.observations_scored == 0


def test_reference_baseline_is_frozen_until_explicit_refit():
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=20)
    ).fit(np.linspace(10.0, 12.0, 50))
    location = detector.baseline_location
    scale = detector.baseline_scale
    detector.update_many([100.0] * 30)
    assert detector.baseline_location == location
    assert detector.baseline_scale == scale


def test_reset_clears_alarm_state_but_retains_baseline():
    detector = PageHinkleyDriftDetector(
        DriftConfig(min_reference_samples=10, delta=0.1, threshold=3.0)
    ).fit(np.linspace(0.0, 1.0, 30))
    baseline = detector.baseline_location
    assert detector.update_many([5.0] * 10)[-1].drift_detected
    detector.reset_monitoring()
    result = detector.update(0.5)
    assert not result.drift_detected
    assert result.observations_seen == 1
    assert detector.baseline_location == baseline


def test_multisensor_monitor_keeps_sensor_states_separate():
    monitor = MultiSensorDriftMonitor(
        DriftConfig(min_reference_samples=10, delta=0.1, threshold=3.0)
    ).fit(
        {
            "temperature": np.linspace(20.0, 21.0, 30),
            "pressure": np.linspace(100.0, 102.0, 30),
        }
    )
    temperature_result = monitor.update("temperature", 30.0)
    pressure_result = monitor.update("pressure", 101.0)
    assert temperature_result.drift_detected
    assert not pressure_result.drift_detected
    assert pressure_result.observations_seen == 1
    assert monitor.sensors == ("temperature", "pressure")


def test_unknown_sensor_and_invalid_references_fail_closed():
    monitor = MultiSensorDriftMonitor().fit({"known": np.arange(30, dtype=float)})
    with pytest.raises(KeyError, match="no fitted reference"):
        monitor.update("unknown", 1.0)
    with pytest.raises(ValueError, match="at least"):
        PageHinkleyDriftDetector(DriftConfig(min_reference_samples=10)).fit([1, 2, 3])
    with pytest.raises(ValueError, match="one-dimensional"):
        PageHinkleyDriftDetector().fit(np.ones((10, 2)))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"min_reference_samples": 2},
        {"delta": -0.1},
        {"threshold": 0.0},
        {"scale_floor": 0.0},
    ],
)
def test_invalid_configuration_is_rejected(kwargs):
    with pytest.raises(ValueError):
        DriftConfig(**kwargs)

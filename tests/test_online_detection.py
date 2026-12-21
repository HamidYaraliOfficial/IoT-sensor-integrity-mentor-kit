"""Tests for stateful per-sensor online anomaly detection."""
from __future__ import annotations

import numpy as np
import pytest

from iot_sensor_integrity.detection.online import (
    OnlineDetectorConfig,
    OnlineSensorIntegrityMonitor,
)


def _monitor(**kwargs) -> OnlineSensorIntegrityMonitor:
    config = OnlineDetectorConfig(
        min_reference_samples=30,
        zscore_threshold=3.0,
        ewma_alpha=0.2,
        ewma_threshold=3.0,
        cusum_drift=0.5,
        cusum_threshold=4.0,
        min_votes=2,
        **kwargs,
    )
    rng = np.random.default_rng(42)
    return OnlineSensorIntegrityMonitor(config).fit(
        {
            "temperature": rng.normal(20.0, 0.5, 200),
            "pressure": rng.normal(100.0, 1.0, 200),
        }
    )


def test_online_detector_scores_single_samples_and_votes_on_persistent_shift() -> None:
    monitor = _monitor()

    normal = monitor.update("temperature", 20.1)
    assert normal.scored
    assert normal.observation_index == 1
    assert normal.is_anomaly is False
    assert normal.observations_scored == 1

    results = monitor.update_many("temperature", [25.0] * 8)
    assert any(result.is_anomaly for result in results)
    assert results[-1].cusum_positive is not None
    assert results[-1].direction == "positive"
    assert results[-1].baseline_location == normal.baseline_location


def test_online_detector_keeps_sensor_states_isolated() -> None:
    monitor = _monitor()

    temperature = monitor.update_many("temperature", [30.0] * 6)[-1]
    pressure = monitor.update("pressure", 100.0)

    assert temperature.is_anomaly is True
    assert pressure.is_anomaly is False
    assert pressure.observation_index == 1
    assert pressure.observations_scored == 1
    assert pressure.baseline_location != temperature.baseline_location


def test_missing_values_are_seen_but_not_scored_or_voted() -> None:
    monitor = _monitor()

    result = monitor.update("temperature", None)
    assert result.observation_index == 1
    assert result.scored is False
    assert result.is_anomaly is None
    assert result.votes == ()
    assert result.robust_zscore is None
    assert result.observations_seen == 1
    assert result.observations_scored == 0

    result = monitor.update("temperature", float("nan"))
    assert result.observations_seen == 2
    assert result.observations_scored == 0
    assert result.is_anomaly is None


@pytest.mark.parametrize("value", [True, "not-a-number", object()])
def test_invalid_values_do_not_mutate_stream_state(value) -> None:
    monitor = _monitor()

    with pytest.raises(ValueError, match="value must be numeric"):
        monitor.update("temperature", value)

    result = monitor.update("temperature", 20.0)
    assert result.observation_index == 1
    assert result.observations_seen == 1


def test_reference_baseline_is_frozen_during_online_updates() -> None:
    monitor = _monitor()
    baseline = monitor.baseline("temperature")

    monitor.update_many("temperature", [100.0] * 30)

    assert monitor.baseline("temperature") == baseline


def test_reset_clears_stream_state_without_refitting_baseline() -> None:
    monitor = _monitor()
    baseline = monitor.baseline("temperature")
    assert monitor.update_many("temperature", [100.0] * 10)[-1].is_anomaly

    monitor.reset_monitoring("temperature")
    next_result = monitor.update("temperature", 20.0)

    assert next_result.observation_index == 1
    assert next_result.observations_scored == 1
    assert not next_result.is_anomaly
    assert monitor.baseline("temperature") == baseline


def test_unknown_sensors_are_not_auto_enrolled() -> None:
    monitor = _monitor()

    with pytest.raises(KeyError, match="no fitted online calibration"):
        monitor.update("new-device", 25.0)


def test_online_sensor_count_is_bounded() -> None:
    rng = np.random.default_rng(1)
    config = OnlineDetectorConfig(min_reference_samples=5, max_sensors=1)
    monitor = OnlineSensorIntegrityMonitor(config)

    with pytest.raises(ValueError, match="max_sensors"):
        monitor.fit(
            {
                "sensor-a": rng.normal(0.0, 1.0, 10),
                "sensor-b": rng.normal(0.0, 1.0, 10),
            }
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"zscore_threshold": 0.0},
        {"ewma_alpha": 0.0},
        {"ewma_threshold": float("nan")},
        {"cusum_drift": -0.1},
        {"cusum_threshold": 0.0},
        {"min_votes": 4},
        {"max_sensors": 0},
        {"scale_floor": 0.0},
    ],
)
def test_invalid_online_configuration_is_rejected(kwargs) -> None:
    with pytest.raises(ValueError):
        OnlineDetectorConfig(**kwargs)

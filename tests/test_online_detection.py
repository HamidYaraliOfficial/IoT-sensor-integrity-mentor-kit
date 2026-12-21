"""Tests for stateful per-sensor online anomaly detection."""
from __future__ import annotations

import json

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



def test_online_state_snapshot_round_trips_and_preserves_next_prediction() -> None:
    monitor = _monitor()
    monitor.update_many("temperature", [20.1, None, 25.0, 25.5, 24.9])
    monitor.update_many("pressure", [100.2, 101.0])

    snapshot = json.loads(json.dumps(monitor.state_dict(), allow_nan=False))
    restored = OnlineSensorIntegrityMonitor(monitor.config).load_state_dict(snapshot)

    assert restored.state_dict() == snapshot
    assert monitor.update("temperature", 26.0) == restored.update("temperature", 26.0)
    assert monitor.update("pressure", 99.0) == restored.update("pressure", 99.0)


def test_online_state_snapshot_rejects_mismatched_config_without_mutation() -> None:
    source = _monitor()
    source.update("temperature", 25.0)
    snapshot = source.state_dict()
    snapshot["config"]["min_votes"] = 1

    target = _monitor()
    target.update_many("pressure", [102.0, 103.0])
    before = target.state_dict()

    with pytest.raises(ValueError, match="config does not match"):
        target.load_state_dict(snapshot)
    assert target.state_dict() == before


def test_online_state_snapshot_validation_is_atomic() -> None:
    source = _monitor()
    source.update_many("temperature", [25.0, 26.0])
    invalid = source.state_dict()
    invalid["sensors"]["temperature"]["cusum_negative"] = -1.0

    target = _monitor()
    target.update("pressure", 102.0)
    before = target.state_dict()

    with pytest.raises(ValueError, match="CUSUM state"):
        target.load_state_dict(invalid)
    assert target.state_dict() == before


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("baseline_scale", 0.0, "baseline_scale"),
        ("ewma_state", float("inf"), "must be finite"),
        ("observations_scored", -1, "non-negative integer"),
        ("observations_seen", 1.5, "non-negative integer"),
    ],
)
def test_online_state_snapshot_rejects_invalid_sensor_state(field, value, message) -> None:
    monitor = _monitor()
    invalid = monitor.state_dict()
    invalid["sensors"]["temperature"][field] = value

    with pytest.raises(ValueError, match=message):
        monitor.load_state_dict(invalid)



def test_online_state_file_save_and_load_restore_processing_continuity(tmp_path) -> None:
    monitor = _monitor()
    monitor.update_many("temperature", [20.1, None, 25.0, 25.5])
    monitor.update("pressure", 101.5)
    snapshot_path = tmp_path / "nested" / "state" / "online-monitor.json"

    saved_path = monitor.save_state(snapshot_path)

    assert saved_path == snapshot_path.resolve()
    assert saved_path.is_file()

    restored = _monitor()
    restored.load_state(saved_path)
    assert restored.state_dict() == monitor.state_dict()
    assert restored.update("temperature", 26.0) == monitor.update("temperature", 26.0)


def test_online_state_file_invalid_json_does_not_mutate_monitor(tmp_path) -> None:
    snapshot_path = tmp_path / "broken.json"
    snapshot_path.write_text("{invalid", encoding="utf-8")
    monitor = _monitor()
    monitor.update_many("pressure", [102.0, 103.0])
    before = monitor.state_dict()

    with pytest.raises(ValueError, match="not valid JSON"):
        monitor.load_state(snapshot_path)
    assert monitor.state_dict() == before


@pytest.mark.parametrize("timeout", [0, -1, float("inf"), True, "1"])
def test_online_state_file_rejects_invalid_lock_timeout(tmp_path, timeout) -> None:
    monitor = _monitor()
    with pytest.raises(ValueError, match="lock_timeout_seconds"):
        monitor.save_state(tmp_path / "state.json", lock_timeout_seconds=timeout)

from __future__ import annotations

import numpy as np
import pytest

from iot_sensor_integrity.detection.online import (
    OnlineDetectorConfig,
    OnlineSensorIntegrityMonitor,
)


def _assert_monitor_state_close(left: dict, right: dict) -> None:
    left_state = left["sensors"]["sensor-a"]
    right_state = right["sensors"]["sensor-a"]
    for field in ("observations_seen", "observations_scored"):
        assert left_state[field] == right_state[field]
    for field in (
        "baseline_location",
        "baseline_scale",
        "ewma_state",
        "cusum_positive",
        "cusum_negative",
    ):
        assert left_state[field] == pytest.approx(right_state[field], rel=1e-12, abs=1e-12)


@pytest.mark.parametrize(
    "config",
    [
        OnlineDetectorConfig(min_votes=1),
        OnlineDetectorConfig(min_votes=2, ewma_alpha=0.2),
        OnlineDetectorConfig(min_votes=3, ewma_alpha=0.5, cusum_drift=0.25),
        OnlineDetectorConfig(
            min_votes=2,
            zscore_threshold=2.75,
            ewma_threshold=2.25,
            cusum_threshold=3.5,
            ewma_alpha=1.0,
        ),
    ],
)
def test_predict_many_matches_scalar_update_flags_masks_and_terminal_state(config):
    rng = np.random.default_rng(20261225)
    reference = rng.normal(loc=100.0, scale=4.0, size=250)
    samples = rng.normal(loc=100.0, scale=4.0, size=1800)
    samples[300:330] += 18.0
    samples[900:940] -= 21.0
    samples[::83] = np.nan
    samples[17] = np.inf
    samples[18] = -np.inf

    values = samples.astype(object)
    values[44] = None
    values[45] = "101.25"  # scalar update accepts numeric strings through float()
    values[46] = 103  # integer values have the same scalar semantics

    scalar = OnlineSensorIntegrityMonitor(config).fit({"sensor-a": reference})
    batch = OnlineSensorIntegrityMonitor(config).fit({"sensor-a": reference})

    # Start from a non-zero EWMA/CUSUM state and non-zero observation counters.
    prefix = [100.1, 101.2, 98.4, None, 130.0, 70.0, float("nan")]
    for value in prefix:
        scalar.update("sensor-a", value)
        batch.update("sensor-a", value)

    expected_results = [scalar.update("sensor-a", value) for value in values]
    expected_scored = np.asarray([result.scored for result in expected_results], dtype=bool)
    expected_predictions = np.asarray(
        [bool(result.is_anomaly) if result.scored else False for result in expected_results],
        dtype=bool,
    )

    actual_predictions, actual_scored = batch.predict_many("sensor-a", values)

    np.testing.assert_array_equal(actual_scored, expected_scored)
    np.testing.assert_array_equal(actual_predictions, expected_predictions)
    _assert_monitor_state_close(scalar.state_dict(), batch.state_dict())


def test_predict_many_matches_scalar_update_for_numpy_float_array():
    config = OnlineDetectorConfig(min_votes=2)
    reference = np.linspace(10.0, 20.0, 90)
    values = np.asarray(
        [11.0, 12.0, 35.0, np.nan, 40.0, 8.0, np.inf, 18.0, -np.inf, 22.0],
        dtype=float,
    )
    scalar = OnlineSensorIntegrityMonitor(config).fit({"sensor-a": reference})
    batch = OnlineSensorIntegrityMonitor(config).fit({"sensor-a": reference})

    expected = [scalar.update("sensor-a", value) for value in values]
    flags, scored = batch.predict_many("sensor-a", values)

    np.testing.assert_array_equal(
        flags,
        np.asarray([bool(row.is_anomaly) if row.scored else False for row in expected]),
    )
    np.testing.assert_array_equal(scored, np.asarray([row.scored for row in expected]))
    _assert_monitor_state_close(scalar.state_dict(), batch.state_dict())


@pytest.mark.parametrize(
    "values",
    [
        [True, False],
        np.asarray([True, False], dtype=bool),
        [[1.0, 2.0], [3.0, 4.0]],
        ["not-a-number"],
    ],
)
def test_predict_many_rejects_invalid_input_without_mutating_state(values):
    monitor = OnlineSensorIntegrityMonitor().fit({"sensor-a": np.arange(50, dtype=float)})
    before = monitor.state_dict()
    with pytest.raises(ValueError):
        monitor.predict_many("sensor-a", values)
    assert monitor.state_dict() == before


def test_predict_many_empty_sequence_is_a_no_op():
    monitor = OnlineSensorIntegrityMonitor().fit({"sensor-a": np.arange(50, dtype=float)})
    before = monitor.state_dict()
    flags, scored = monitor.predict_many("sensor-a", [])
    assert flags.size == 0
    assert scored.size == 0
    assert monitor.state_dict() == before

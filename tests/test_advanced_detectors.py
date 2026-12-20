import numpy as np
import pytest

from iot_sensor_integrity.detection.advanced_detectors import (
    cusum_detector, ewma_detector, fuse_binary_votes, iqr_detector, stuck_at_detector,
)


def test_ewma_detects_a_step_change_and_preserves_missing_values():
    values = np.r_[np.zeros(30), np.full(8, 5.0), np.nan]
    result = ewma_detector(values, alpha=0.25, threshold=3.0, warmup=20)
    assert result["alarm"].shape == values.shape
    assert result["alarm"][30:38].any()
    assert np.isnan(result["score"][-1])
    assert not result["alarm"][-1]


def test_cusum_detects_a_persistent_positive_shift():
    values = np.r_[np.zeros(30), np.full(10, 4.0)]
    result = cusum_detector(values, drift=0.25, threshold=3.0, warmup=20)
    assert result["alarm"][30:].any()
    assert np.all(result["negative"] == 0.0)


def test_iqr_flags_extreme_value_using_reference_only():
    reference = [10.0, 10.1, 9.9, 10.2, 9.8, 10.0, 10.1, 9.9]
    values = [10.0, 10.1, 100.0]
    result = iqr_detector(values, reference_values=reference)
    assert result["alarm"][-1]
    assert result["upper_bound"] < 100.0


def test_stuck_at_detects_constant_window_but_not_earlier_samples():
    values = np.r_[np.arange(10, dtype=float), np.full(12, 4.0)]
    flags = stuck_at_detector(values, window=8, min_run=7, tolerance=0.0)
    assert not flags[:10].any()
    assert flags[17:].all()


def test_vote_fusion_requires_multiple_detectors():
    result = fuse_binary_votes(
        {"a": [True, False, True], "b": [True, True, False], "c": [False, True, False]},
        min_votes=2,
    )
    np.testing.assert_array_equal(result["votes"], [2, 2, 1])
    np.testing.assert_array_equal(result["alarm"], [True, True, False])


@pytest.mark.parametrize("call", [
    lambda: ewma_detector([1, 2, 3], alpha=0),
    lambda: cusum_detector([1, 2, 3], threshold=0),
    lambda: iqr_detector([1, 2, 3], multiplier=0),
    lambda: stuck_at_detector([1, 2, 3], window=1),
    lambda: fuse_binary_votes({}, min_votes=1),
])
def test_invalid_parameters_raise_value_error(call):
    with pytest.raises(ValueError):
        call()

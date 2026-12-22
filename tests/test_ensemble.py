"""Tests for calibration-only weighted detector fusion."""
from __future__ import annotations

import numpy as np
import pytest

from iot_sensor_integrity.detection.ensemble import (
    fit_calibrated_weighted_ensemble,
    predict_calibrated_weighted_ensemble,
)


def _calibration_data():
    labels = np.asarray([0] * 10 + [1] * 10, dtype=int)
    strong = np.asarray([0.1] * 10 + [0.9] * 10, dtype=float)
    weak = np.asarray(
        [0.8, 0.1, 0.2, 0.7, 0.1, 0.2, 0.1, 0.2, 0.1, 0.2]
        + [0.9, 0.8, 0.1, 0.9, 0.2, 0.8, 0.9, 0.2, 0.9, 0.8],
        dtype=float,
    )
    return {"strong": strong, "weak": weak}, labels


def test_calibrated_ensemble_weights_stronger_detector_more_heavily() -> None:
    scores, labels = _calibration_data()

    calibration = fit_calibrated_weighted_ensemble(scores, labels)

    weights = dict(zip(calibration.detector_names, calibration.weights, strict=True))
    utility = dict(
        zip(calibration.detector_names, calibration.detector_youden_j, strict=True)
    )
    assert weights["strong"] > weights["weak"]
    assert utility["strong"] > utility["weak"]
    assert sum(calibration.weights) == pytest.approx(1.0)
    assert calibration.uniform_weight_fallback is False
    assert 0.0 <= calibration.threshold <= 1.0


def test_calibrated_ensemble_predicts_using_frozen_state_only() -> None:
    calibration_scores, labels = _calibration_data()
    calibration = fit_calibrated_weighted_ensemble(calibration_scores, labels)

    # Prediction receives only base detector scores; labels are not part of this API.
    result = predict_calibrated_weighted_ensemble(
        {
            "strong": [0.1, 0.9, 0.1, 0.9],
            "weak": [0.2, 0.8, 0.1, 0.9],
        },
        calibration,
    )

    assert result["anomaly_score"].shape == (4,)
    assert result["predicted_label"].tolist() == [0, 1, 0, 1]
    assert result["detector_names"] == calibration.detector_names
    assert result["threshold"] == calibration.threshold


def test_all_uninformative_detectors_use_explicit_uniform_fallback() -> None:
    labels = np.asarray([0, 0, 1, 1], dtype=int)
    calibration = fit_calibrated_weighted_ensemble(
        {
            "constant_a": [0.4, 0.4, 0.4, 0.4],
            "constant_b": [0.2, 0.2, 0.2, 0.2],
        },
        labels,
    )

    assert calibration.uniform_weight_fallback is True
    assert calibration.weights == pytest.approx((0.5, 0.5))
    assert calibration.detector_youden_j == (0.0, 0.0)


def test_calibration_rejects_bad_scores_labels_and_class_imbalance() -> None:
    with pytest.raises(ValueError, match="finite"):
        fit_calibrated_weighted_ensemble(
            {"detector": [0.1, float("nan"), 0.8, 0.9]},
            [0, 0, 1, 1],
        )
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        fit_calibrated_weighted_ensemble(
            {"detector": [-0.1, 0.1, 0.8, 0.9]},
            [0, 0, 1, 1],
        )
    with pytest.raises(ValueError, match="both normal"):
        fit_calibrated_weighted_ensemble(
            {"detector": [0.1, 0.2, 0.3, 0.4]},
            [0, 0, 0, 0],
        )


def test_prediction_rejects_changed_detector_set_and_invalid_score_range() -> None:
    scores, labels = _calibration_data()
    calibration = fit_calibrated_weighted_ensemble(scores, labels)

    with pytest.raises(ValueError, match="detector names"):
        predict_calibrated_weighted_ensemble(
            {"other": [0.1, 0.2]},
            calibration,
        )
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        predict_calibrated_weighted_ensemble(
            {"strong": [0.1, 1.2], "weak": [0.2, 0.3]},
            calibration,
        )



def test_false_positive_constraint_is_enforced_using_calibration_only():
    scores, labels = _calibration_data()
    calibration = fit_calibrated_weighted_ensemble(
        scores,
        labels,
        max_false_positive_rate=0.0,
        min_recall=0.8,
    )

    assert calibration.calibration_false_positive_rate == 0.0
    assert calibration.calibration_recall >= 0.8
    assert "FPR<=0" in calibration.threshold_policy
    result = predict_calibrated_weighted_ensemble(scores, calibration)
    assert result["threshold_policy"] == calibration.threshold_policy


def test_infeasible_operating_constraints_fail_closed():
    with pytest.raises(ValueError, match="no calibration threshold satisfies"):
        fit_calibrated_weighted_ensemble(
            {"constant": [0.4, 0.4, 0.4, 0.4]},
            [0, 0, 1, 1],
            max_false_positive_rate=0.0,
            min_recall=1.0,
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"max_false_positive_rate": -0.1},
        {"max_false_positive_rate": 1.1},
        {"max_false_positive_rate": float("nan")},
        {"min_recall": -0.1},
        {"min_recall": True},
    ],
)
def test_operating_constraints_are_validated(kwargs):
    scores, labels = _calibration_data()
    with pytest.raises(ValueError, match="must be a finite value in"):
        fit_calibrated_weighted_ensemble(scores, labels, **kwargs)

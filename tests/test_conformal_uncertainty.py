from __future__ import annotations

import numpy as np
import pytest

from iot_sensor_integrity.evaluation.conformal import (
    conformal_classification_metrics,
    conformal_abstention_decisions,
    selective_classification_metrics,
    fit_split_conformal_classifier,
    predict_conformal_sets,
)


def test_split_conformal_returns_sets_and_empirical_coverage():
    rng = np.random.default_rng(2026)
    calibration_probabilities = rng.dirichlet([1.5, 1.5, 1.5], size=3_000)
    calibration_labels = np.asarray(
        [rng.choice(3, p=row) for row in calibration_probabilities],
        dtype=int,
    )
    test_probabilities = rng.dirichlet([1.5, 1.5, 1.5], size=3_000)
    test_labels = np.asarray(
        [rng.choice(3, p=row) for row in test_probabilities],
        dtype=int,
    )

    calibration = fit_split_conformal_classifier(
        calibration_probabilities, calibration_labels, alpha=0.1
    )
    prediction_sets = predict_conformal_sets(test_probabilities, calibration)
    report = conformal_classification_metrics(test_labels, prediction_sets)

    assert report["n_samples"] == len(test_labels)
    assert report["empirical_coverage"] >= 0.87
    assert report["average_set_size"] >= 1.0
    assert report["empty_set_rate"] == 0.0
    assert all(len(prediction_set) >= 1 for prediction_set in prediction_sets)


def test_smaller_alpha_produces_no_smaller_calibration_quantile():
    probabilities = np.asarray(
        [
            [0.8, 0.1, 0.1],
            [0.7, 0.2, 0.1],
            [0.6, 0.3, 0.1],
            [0.9, 0.05, 0.05],
            [0.5, 0.3, 0.2],
        ]
    )
    labels = np.zeros(5, dtype=int)
    conservative = fit_split_conformal_classifier(probabilities, labels, alpha=0.1)
    relaxed = fit_split_conformal_classifier(probabilities, labels, alpha=0.4)
    assert conservative.quantile >= relaxed.quantile


def test_finite_sample_order_statistic_and_full_set_fallback():
    probabilities = np.tile([0.8, 0.2], (5, 1))
    labels = np.zeros(5, dtype=int)
    calibration = fit_split_conformal_classifier(probabilities, labels, alpha=0.1)
    assert calibration.order_statistic == 6
    assert calibration.quantile == 1.0
    prediction = predict_conformal_sets([[0.6, 0.4]], calibration)
    assert prediction == [(0, 1)]


def test_metrics_report_coverage_and_set_efficiency():
    report = conformal_classification_metrics(
        [0, 1, 2, 1],
        [(0,), (0, 1), (), (1, 2)],
    )
    assert report == {
        "n_samples": 4,
        "empirical_coverage": 0.75,
        "average_set_size": 1.25,
        "singleton_rate": 0.25,
        "empty_set_rate": 0.25,
    }


@pytest.mark.parametrize("alpha", [0.0, 1.0, -0.1, 1.1, float("nan"), True])
def test_invalid_alpha_is_rejected(alpha):
    with pytest.raises(ValueError, match="alpha"):
        fit_split_conformal_classifier([[0.6, 0.4]], [0], alpha=alpha)


def test_invalid_probability_matrices_are_rejected():
    with pytest.raises(ValueError, match="sum to 1"):
        fit_split_conformal_classifier([[0.6, 0.6]], [0])
    with pytest.raises(ValueError, match="finite"):
        fit_split_conformal_classifier([[float("nan"), 0.0]], [0])
    with pytest.raises(ValueError, match="class range"):
        fit_split_conformal_classifier([[0.6, 0.4]], [2])


def test_class_count_must_match_calibration_state():
    calibration = fit_split_conformal_classifier(
        [[0.8, 0.2], [0.7, 0.3]], [0, 1], alpha=0.5
    )
    with pytest.raises(ValueError, match="class count"):
        predict_conformal_sets([[0.4, 0.3, 0.3]], calibration)


def test_metrics_require_aligned_labels_and_prediction_sets():
    with pytest.raises(ValueError, match="aligned"):
        conformal_classification_metrics([0, 1], [(0,)])
    with pytest.raises(ValueError, match="class indices"):
        conformal_classification_metrics([0], [("class-0",)])

def test_conformal_abstention_accepts_only_singleton_sets():
    assert conformal_abstention_decisions(
        [(1,), (0, 2), (), (2,)]
    ) == [1, None, None, 2]


def test_selective_metrics_report_coverage_abstention_and_risk():
    decisions = conformal_abstention_decisions(
        [(0,), (0, 1), (), (1,)]
    )
    report = selective_classification_metrics(
        [0, 1, 2, 1],
        decisions,
    )
    assert report == {
        "n_samples": 4,
        "accepted_count": 2,
        "abstained_count": 2,
        "selective_coverage": 0.5,
        "abstention_rate": 0.5,
        "correct_accepted_count": 2,
        "selective_accuracy": 1.0,
        "selective_risk": 0.0,
    }


def test_selective_metrics_handle_all_abstentions_without_false_zero_accuracy():
    report = selective_classification_metrics([0, 1], [None, None])
    assert report["selective_coverage"] == 0.0
    assert report["abstention_rate"] == 1.0
    assert report["accepted_count"] == 0
    assert report["selective_accuracy"] is None
    assert report["selective_risk"] is None


def test_abstention_decisions_reject_invalid_prediction_sets():
    with pytest.raises(ValueError, match="integers"):
        conformal_abstention_decisions([(1.0,)])
    with pytest.raises(ValueError, match="non-negative"):
        conformal_abstention_decisions([(-1,)])
    with pytest.raises(ValueError, match="duplicate"):
        conformal_abstention_decisions([(1, 1)])


def test_selective_metrics_reject_invalid_or_misaligned_decisions():
    with pytest.raises(ValueError, match="aligned"):
        selective_classification_metrics([0, 1], [0])
    with pytest.raises(ValueError, match="integer"):
        selective_classification_metrics([0], ["class-0"])


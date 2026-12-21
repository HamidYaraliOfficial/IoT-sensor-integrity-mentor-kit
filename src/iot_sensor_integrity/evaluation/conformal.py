"""Split conformal prediction sets for multi-class sensor-integrity models."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, isfinite
from typing import Any

import numpy as np


@dataclass(frozen=True)
class SplitConformalThreshold:
    """Finite-sample split-conformal calibration state."""

    alpha: float
    quantile: float
    n_calibration: int
    n_classes: int
    order_statistic: int


def _probability_matrix(probabilities: Any) -> np.ndarray:
    values = np.asarray(probabilities, dtype=float)
    if values.ndim != 2 or values.shape[0] < 1 or values.shape[1] < 2:
        raise ValueError("probabilities must be a non-empty 2D array with at least two classes")
    if not np.isfinite(values).all():
        raise ValueError("probabilities must be finite")
    if (values < 0.0).any() or (values > 1.0).any():
        raise ValueError("probabilities must lie in [0, 1]")
    if not np.allclose(values.sum(axis=1), 1.0, rtol=0.0, atol=1e-6):
        raise ValueError("each probability row must sum to 1")
    return values


def _class_indices(y_true: Any, n_samples: int, n_classes: int) -> np.ndarray:
    labels = np.asarray(y_true)
    if labels.ndim != 1 or labels.shape[0] != n_samples:
        raise ValueError("y_true must be one-dimensional and aligned with probabilities")
    try:
        integer_labels = labels.astype(int)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("class labels must be integer indices from 0 to n_classes - 1") from exc
    if not np.equal(labels, integer_labels).all():
        raise ValueError("class labels must be integer indices from 0 to n_classes - 1")
    if (integer_labels < 0).any() or (integer_labels >= n_classes).any():
        raise ValueError("class labels are outside the probability matrix class range")
    return integer_labels


def fit_split_conformal_classifier(
    calibration_probabilities: Any,
    calibration_labels: Any,
    *,
    alpha: float = 0.1,
) -> SplitConformalThreshold:
    """Calibrate a class-probability threshold on a dedicated calibration split.

    Nonconformity is 1 - probability assigned to the true class. The selected
    order statistic is ceil((n + 1) * (1 - alpha)), using the conservative
    finite-sample convention. If the requested order statistic is n + 1, the
    threshold is set to 1.0, producing the full class set.
    """
    if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not isfinite(alpha):
        raise ValueError("alpha must be a finite number in (0, 1)")
    if not 0.0 < float(alpha) < 1.0:
        raise ValueError("alpha must be a finite number in (0, 1)")

    probabilities = _probability_matrix(calibration_probabilities)
    labels = _class_indices(calibration_labels, len(probabilities), probabilities.shape[1])
    n_calibration = len(labels)
    order = ceil((n_calibration + 1) * (1.0 - float(alpha)))
    if order > n_calibration:
        quantile = 1.0
    else:
        nonconformity = 1.0 - probabilities[np.arange(n_calibration), labels]
        quantile = float(np.sort(nonconformity)[order - 1])

    return SplitConformalThreshold(
        alpha=float(alpha),
        quantile=quantile,
        n_calibration=n_calibration,
        n_classes=probabilities.shape[1],
        order_statistic=order,
    )


def predict_conformal_sets(
    probabilities: Any,
    calibration: SplitConformalThreshold,
) -> list[tuple[int, ...]]:
    """Return class-index prediction sets using a previously fitted threshold."""
    if not isinstance(calibration, SplitConformalThreshold):
        raise TypeError("calibration must be a SplitConformalThreshold")
    values = _probability_matrix(probabilities)
    if values.shape[1] != calibration.n_classes:
        raise ValueError("probability class count differs from the calibration state")

    included = (1.0 - values) <= calibration.quantile + 1e-12
    return [
        tuple(int(index) for index in np.flatnonzero(row))
        for row in included
    ]


def conformal_abstention_decisions(prediction_sets: Any) -> list[int | None]:
    """Return a class only for singleton conformal sets; otherwise abstain.

    Empty and multi-class sets are deliberately mapped to None. This keeps
    uncertainty from being silently converted into an arbitrary argmax label.
    """
    try:
        sets = list(prediction_sets)
    except TypeError as exc:
        raise ValueError("prediction_sets must be an iterable of class-index sets") from exc
    if not sets:
        raise ValueError("at least one prediction set is required")

    decisions: list[int | None] = []
    for prediction_set in sets:
        try:
            values = list(prediction_set)
        except TypeError as exc:
            raise ValueError("each prediction set must be iterable") from exc
        if any(
            isinstance(value, bool) or not isinstance(value, (int, np.integer))
            for value in values
        ):
            raise ValueError("prediction set class indices must be integers")
        normalized = [int(value) for value in values]
        if any(value < 0 for value in normalized):
            raise ValueError("prediction set class indices must be non-negative")
        if len(set(normalized)) != len(normalized):
            raise ValueError("prediction sets must not contain duplicate class indices")
        decisions.append(normalized[0] if len(normalized) == 1 else None)
    return decisions


def selective_classification_metrics(
    y_true: Any,
    decisions: Any,
) -> dict[str, float | int | None]:
    """Report coverage and error only over non-abstained conformal decisions.

    Selective coverage is the fraction of samples receiving a singleton class
    prediction. Selective accuracy/risk are None when no sample is accepted,
    avoiding a misleading zero-accuracy claim for an empty prediction policy.
    """
    labels = np.asarray(y_true)
    if labels.ndim != 1 or labels.size == 0:
        raise ValueError("y_true must be a non-empty one-dimensional array")
    try:
        integer_labels = labels.astype(int)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("class labels must be integer indices") from exc
    if not np.equal(labels, integer_labels).all() or (integer_labels < 0).any():
        raise ValueError("class labels must be non-negative integer indices")

    try:
        selected = list(decisions)
    except TypeError as exc:
        raise ValueError("decisions must be an iterable") from exc
    if len(selected) != len(integer_labels):
        raise ValueError("decisions must be aligned with y_true")

    accepted_values: list[int] = []
    accepted_labels: list[int] = []
    for label, decision in zip(integer_labels, selected, strict=True):
        if decision is None:
            continue
        if isinstance(decision, bool) or not isinstance(decision, (int, np.integer)):
            raise ValueError("each accepted decision must be an integer class index")
        decision_value = int(decision)
        if decision_value < 0:
            raise ValueError("decision class indices must be non-negative")
        accepted_values.append(decision_value)
        accepted_labels.append(int(label))

    accepted_count = len(accepted_values)
    correct_count = sum(
        predicted == actual
        for predicted, actual in zip(accepted_values, accepted_labels, strict=True)
    )
    selective_accuracy = (
        correct_count / accepted_count if accepted_count else None
    )
    return {
        "n_samples": int(len(integer_labels)),
        "accepted_count": accepted_count,
        "abstained_count": int(len(integer_labels) - accepted_count),
        "selective_coverage": float(accepted_count / len(integer_labels)),
        "abstention_rate": float(1.0 - accepted_count / len(integer_labels)),
        "correct_accepted_count": int(correct_count),
        "selective_accuracy": (
            float(selective_accuracy) if selective_accuracy is not None else None
        ),
        "selective_risk": (
            float(1.0 - selective_accuracy)
            if selective_accuracy is not None
            else None
        ),
    }


def conformal_classification_metrics(y_true: Any, prediction_sets: Any) -> dict[str, float | int]:
    """Summarize empirical coverage and prediction-set efficiency.

    Class labels are zero-based integer indices. Empty sets count as uncovered.
    """
    labels = np.asarray(y_true)
    if labels.ndim != 1:
        raise ValueError("y_true must be one-dimensional")
    try:
        integer_labels = labels.astype(int)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("class labels must be integer indices") from exc
    if not np.equal(labels, integer_labels).all():
        raise ValueError("class labels must be integer indices")
    if len(prediction_sets) != len(integer_labels):
        raise ValueError("prediction_sets must be aligned with y_true")

    normalized: list[set[int]] = []
    for prediction_set in prediction_sets:
        try:
            values = [int(value) for value in prediction_set]
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("each prediction set must contain integers for class indices") from exc
        if any(value < 0 for value in values):
            raise ValueError("prediction set class indices must be non-negative")
        if any(not isinstance(value, (int, np.integer)) for value in prediction_set):
            raise ValueError("prediction set class indices must be integers")
        normalized.append(set(values))

    if not normalized:
        raise ValueError("at least one prediction set is required")
    sizes = np.asarray([len(values) for values in normalized], dtype=float)
    covered = np.asarray(
        [label in predicted for label, predicted in zip(integer_labels, normalized, strict=True)],
        dtype=float,
    )
    return {
        "n_samples": int(len(normalized)),
        "empirical_coverage": float(covered.mean()),
        "average_set_size": float(sizes.mean()),
        "singleton_rate": float(np.mean(sizes == 1.0)),
        "empty_set_rate": float(np.mean(sizes == 0.0)),
    }

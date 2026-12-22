"""Calibration-only weighted fusion for heterogeneous anomaly detector scores.

Base detectors produce scores in [0, 1]. Fusion weights and the final operating
threshold are fitted on a dedicated labelled calibration split, never on the
evaluation/test partition.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from typing import Any

import numpy as np


@dataclass(frozen=True)
class CalibratedWeightedEnsemble:
    """Immutable calibration state for weighted anomaly-score fusion."""

    detector_names: tuple[str, ...]
    weights: tuple[float, ...]
    detector_youden_j: tuple[float, ...]
    detector_thresholds: tuple[float, ...]
    threshold: float
    n_calibration: int
    calibration_balanced_accuracy: float
    calibration_precision: float
    calibration_recall: float
    calibration_f1: float
    calibration_false_positive_rate: float
    threshold_policy: str
    uniform_weight_fallback: bool


def _validate_score_matrix(
    detector_scores: Mapping[str, Sequence[float] | np.ndarray],
) -> tuple[tuple[str, ...], np.ndarray]:
    if not isinstance(detector_scores, Mapping) or not detector_scores:
        raise ValueError("detector_scores must be a non-empty mapping")
    names = tuple(sorted(detector_scores))
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError("detector names must be non-empty strings")
    columns: list[np.ndarray] = []
    expected_size: int | None = None
    for name in names:
        values = np.asarray(detector_scores[name], dtype=float)
        if values.ndim != 1 or values.size == 0:
            raise ValueError(f"scores for {name!r} must be a non-empty one-dimensional array")
        if expected_size is None:
            expected_size = int(values.size)
        elif values.size != expected_size:
            raise ValueError("all detector score arrays must have equal lengths")
        if not np.isfinite(values).all():
            raise ValueError(f"scores for {name!r} must be finite")
        if (values < 0.0).any() or (values > 1.0).any():
            raise ValueError(f"scores for {name!r} must lie in [0, 1]")
        columns.append(values)
    return names, np.column_stack(columns)


def _validate_binary_labels(labels: Any, n_samples: int) -> np.ndarray:
    values = np.asarray(labels)
    if values.ndim != 1 or values.size != n_samples:
        raise ValueError("calibration labels must be one-dimensional and aligned with scores")
    try:
        integer = values.astype(int)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("calibration labels must be binary integers 0/1") from exc
    if not np.equal(values, integer).all() or not np.isin(integer, [0, 1]).all():
        raise ValueError("calibration labels must contain only binary values 0/1")
    if np.unique(integer).size != 2:
        raise ValueError("calibration split must contain both normal and anomalous classes")
    return integer


def _binary_rates(labels: np.ndarray, predictions: np.ndarray) -> dict[str, float]:
    positive = labels == 1
    negative = labels == 0
    tp = int(np.sum(positive & (predictions == 1)))
    fp = int(np.sum(negative & (predictions == 1)))
    fn = int(np.sum(positive & (predictions == 0)))
    tn = int(np.sum(negative & (predictions == 0)))
    recall = tp / (tp + fn) if tp + fn else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    f1 = (
        2.0 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )
    return {
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "false_positive_rate": float(fpr),
        "balanced_accuracy": float(0.5 * (recall + (1.0 - fpr))),
    }


def _validate_rate_constraint(value: float | None, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite value in [0, 1]")
    converted = float(value)
    if not isfinite(converted) or not 0.0 <= converted <= 1.0:
        raise ValueError(f"{name} must be a finite value in [0, 1]")
    return converted


def fit_calibrated_weighted_ensemble(
    calibration_scores: Mapping[str, Sequence[float] | np.ndarray],
    calibration_labels: Sequence[int] | np.ndarray,
    *,
    max_false_positive_rate: float | None = None,
    min_recall: float | None = None,
) -> CalibratedWeightedEnsemble:
    """Fit non-negative Youden-J weights and a validation-only operating threshold.

    Each base detector receives weight max(best empirical TPR - FPR, 0), where
    its operating point is selected from that detector's calibration scores.
    The final ensemble threshold maximizes balanced accuracy on the calibration
    partition. Optional false-positive and recall constraints are enforced on
    that same partition; if no threshold satisfies them, fitting fails closed.

    The caller must keep this calibration partition separate from model
    training and final evaluation/test data. Reported calibration metrics are
    descriptive values on the calibration split, not test-performance estimates.
    """
    maximum_fpr = _validate_rate_constraint(
        max_false_positive_rate, "max_false_positive_rate"
    )
    minimum_recall = _validate_rate_constraint(min_recall, "min_recall")
    names, matrix = _validate_score_matrix(calibration_scores)
    labels = _validate_binary_labels(calibration_labels, matrix.shape[0])
    if matrix.shape[0] < 4:
        raise ValueError("at least four calibration samples are required")

    youden_values: list[float] = []
    detector_thresholds: list[float] = []
    for column in range(matrix.shape[1]):
        detector_values = matrix[:, column]
        candidates = np.unique(np.concatenate(([0.0, 1.0], detector_values)))
        operating_points: list[tuple[float, float]] = []
        for threshold in candidates:
            rates = _binary_rates(labels, detector_values >= float(threshold))
            youden_j = rates["recall"] - rates["false_positive_rate"]
            operating_points.append((youden_j, float(threshold)))
        best_j, best_detector_threshold = max(
            operating_points, key=lambda item: (item[0], item[1])
        )
        youden_values.append(max(0.0, float(best_j)))
        detector_thresholds.append(best_detector_threshold)

    total_weight = float(sum(youden_values))
    uniform_fallback = total_weight <= 1e-12
    if uniform_fallback:
        weights = np.full(matrix.shape[1], 1.0 / matrix.shape[1], dtype=float)
    else:
        weights = np.asarray(youden_values, dtype=float) / total_weight

    ensemble_scores = matrix @ weights
    candidates = np.unique(np.concatenate(([0.0, 1.0], ensemble_scores)))
    feasible: list[tuple[tuple[float, ...], float, dict[str, float]]] = []
    for threshold in candidates:
        rates = _binary_rates(labels, ensemble_scores >= float(threshold))
        if maximum_fpr is not None and rates["false_positive_rate"] > maximum_fpr:
            continue
        if minimum_recall is not None and rates["recall"] < minimum_recall:
            continue
        key = (
            rates["balanced_accuracy"],
            rates["f1"],
            rates["recall"],
            -rates["false_positive_rate"],
            -abs(float(threshold) - 0.5),
            float(threshold),
        )
        feasible.append((key, float(threshold), rates))
    if not feasible:
        constraints = []
        if maximum_fpr is not None:
            constraints.append(f"FPR <= {maximum_fpr:g}")
        if minimum_recall is not None:
            constraints.append(f"recall >= {minimum_recall:g}")
        raise ValueError(
            "no calibration threshold satisfies the requested operating constraints: "
            + " and ".join(constraints)
        )
    _key, best_threshold, best_rates = max(feasible, key=lambda item: item[0])
    if maximum_fpr is None and minimum_recall is None:
        policy = "max_balanced_accuracy"
    else:
        policy_parts = []
        if maximum_fpr is not None:
            policy_parts.append(f"FPR<={maximum_fpr:g}")
        if minimum_recall is not None:
            policy_parts.append(f"recall>={minimum_recall:g}")
        policy = "max_balanced_accuracy_subject_to_" + "_and_".join(policy_parts)

    return CalibratedWeightedEnsemble(
        detector_names=names,
        weights=tuple(float(value) for value in weights),
        detector_youden_j=tuple(float(value) for value in youden_values),
        detector_thresholds=tuple(detector_thresholds),
        threshold=float(best_threshold),
        n_calibration=int(matrix.shape[0]),
        calibration_balanced_accuracy=best_rates["balanced_accuracy"],
        calibration_precision=best_rates["precision"],
        calibration_recall=best_rates["recall"],
        calibration_f1=best_rates["f1"],
        calibration_false_positive_rate=best_rates["false_positive_rate"],
        threshold_policy=policy,
        uniform_weight_fallback=uniform_fallback,
    )


def predict_calibrated_weighted_ensemble(
    detector_scores: Mapping[str, Sequence[float] | np.ndarray],
    calibration: CalibratedWeightedEnsemble,
) -> dict[str, Any]:
    """Fuse new detector scores using frozen calibration weights/threshold."""
    if not isinstance(calibration, CalibratedWeightedEnsemble):
        raise TypeError("calibration must be a CalibratedWeightedEnsemble")
    names, matrix = _validate_score_matrix(detector_scores)
    if names != calibration.detector_names:
        raise ValueError("detector names/order differ from the calibration state")
    weights = np.asarray(calibration.weights, dtype=float)
    if weights.shape != (matrix.shape[1],) or not np.isfinite(weights).all():
        raise ValueError("calibration weights do not match detector scores")
    if (weights < 0.0).any() or not np.isclose(weights.sum(), 1.0):
        raise ValueError("calibration weights must be non-negative and sum to 1")
    if not isfinite(calibration.threshold) or not 0.0 <= calibration.threshold <= 1.0:
        raise ValueError("calibration threshold must lie in [0, 1]")

    fused_scores = matrix @ weights
    return {
        "anomaly_score": fused_scores,
        "predicted_label": (fused_scores >= calibration.threshold).astype(np.int8),
        "threshold": calibration.threshold,
        "detector_names": calibration.detector_names,
        "detector_weights": calibration.weights,
        "uniform_weight_fallback": calibration.uniform_weight_fallback,
        "threshold_policy": calibration.threshold_policy,
    }

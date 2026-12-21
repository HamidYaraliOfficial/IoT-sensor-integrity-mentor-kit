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
    threshold: float
    n_calibration: int
    calibration_balanced_accuracy: float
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
    matrix = np.column_stack(columns)
    return names, matrix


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


def _balanced_accuracy(labels: np.ndarray, predictions: np.ndarray) -> float:
    positive = labels == 1
    negative = labels == 0
    true_positive_rate = float(np.mean(predictions[positive] == 1))
    true_negative_rate = float(np.mean(predictions[negative] == 0))
    return 0.5 * (true_positive_rate + true_negative_rate)


def fit_calibrated_weighted_ensemble(
    calibration_scores: Mapping[str, Sequence[float] | np.ndarray],
    calibration_labels: Sequence[int] | np.ndarray,
) -> CalibratedWeightedEnsemble:
    """Fit non-negative Youden-J weights and a balanced-accuracy threshold.

    Each base detector receives weight max(TPR - FPR, 0), computed only on the
    supplied calibration partition. If all detectors have non-positive
    discriminative utility, uniform weights are used rather than silently
    assigning a negative contribution. The final ensemble threshold maximizes
    balanced accuracy over the calibration ensemble scores. Ties prefer a
    threshold nearest 0.5 and then the higher threshold to reduce false alarms.

    The caller must keep this calibration partition separate from model
    training and final evaluation/test data.
    """
    names, matrix = _validate_score_matrix(calibration_scores)
    labels = _validate_binary_labels(calibration_labels, matrix.shape[0])
    if matrix.shape[0] < 4:
        raise ValueError("at least four calibration samples are required")

    youden_values: list[float] = []
    for column in range(matrix.shape[1]):
        predictions = matrix[:, column] >= 0.5
        positive = labels == 1
        negative = labels == 0
        tpr = float(np.mean(predictions[positive]))
        fpr = float(np.mean(predictions[negative]))
        youden_values.append(max(0.0, tpr - fpr))

    total_weight = float(sum(youden_values))
    uniform_fallback = total_weight <= 1e-12
    if uniform_fallback:
        weights = np.full(matrix.shape[1], 1.0 / matrix.shape[1], dtype=float)
    else:
        weights = np.asarray(youden_values, dtype=float) / total_weight

    ensemble_scores = matrix @ weights
    candidates = np.unique(
        np.concatenate(
            (
                np.asarray([0.0, 1.0]),
                ensemble_scores,
            )
        )
    )
    scored_candidates: list[tuple[float, float, float]] = []
    for threshold in candidates:
        predictions = ensemble_scores >= float(threshold)
        balanced = _balanced_accuracy(labels, predictions)
        scored_candidates.append(
            (balanced, -abs(float(threshold) - 0.5), float(threshold))
        )
    best_balanced, _proximity, best_threshold = max(scored_candidates)

    return CalibratedWeightedEnsemble(
        detector_names=names,
        weights=tuple(float(value) for value in weights),
        detector_youden_j=tuple(float(value) for value in youden_values),
        threshold=float(best_threshold),
        n_calibration=int(matrix.shape[0]),
        calibration_balanced_accuracy=float(best_balanced),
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
    }

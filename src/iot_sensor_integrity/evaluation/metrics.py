"""Dependency-light classification metrics with explicit zero-division handling."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np


def point_metrics(
    y_true: Sequence[int], y_pred: Sequence[int]
) -> dict[str, float | int]:
    """Compute confusion counts, precision, recall, F1, accuracy, and FPR."""
    actual = np.asarray(y_true, dtype=int)
    predicted = np.asarray(y_pred, dtype=int)
    if actual.ndim != 1 or predicted.ndim != 1 or actual.shape != predicted.shape:
        raise ValueError("y_true and y_pred must be one-dimensional arrays of equal length")
    if actual.size == 0:
        raise ValueError("at least one label is required")
    if not np.isin(actual, [0, 1]).all() or not np.isin(predicted, [0, 1]).all():
        raise ValueError("binary labels must be 0 or 1")

    tp = int(np.sum((actual == 1) & (predicted == 1)))
    tn = int(np.sum((actual == 0) & (predicted == 0)))
    fp = int(np.sum((actual == 0) & (predicted == 1)))
    fn = int(np.sum((actual == 1) & (predicted == 0)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total = tp + tn + fp + fn
    return {
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "accuracy": (tp + tn) / total,
        "precision": precision, "recall": recall, "f1": f1,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
    }


def multiclass_metrics(
    y_true: Sequence[str],
    y_pred: Sequence[str],
) -> dict[str, Any]:
    """Compute macro/weighted metrics and a labelled confusion matrix."""
    actual = np.asarray(y_true, dtype=str)
    predicted = np.asarray(y_pred, dtype=str)
    if actual.ndim != 1 or predicted.ndim != 1 or actual.shape != predicted.shape:
        raise ValueError("y_true and y_pred must be one-dimensional arrays of equal length")
    if actual.size == 0 or np.any(actual == "") or np.any(predicted == ""):
        raise ValueError("labels must be non-empty")
    classes = sorted(set(actual.tolist()) | set(predicted.tolist()))
    per_class: dict[str, dict[str, float | int]] = {}
    f1_values: list[float] = []
    precision_values: list[float] = []
    recall_values: list[float] = []
    supports: list[int] = []
    matrix = np.zeros((len(classes), len(classes)), dtype=int)
    class_to_index = {name: index for index, name in enumerate(classes)}
    for true_label, predicted_label in zip(actual, predicted, strict=True):
        matrix[class_to_index[true_label], class_to_index[predicted_label]] += 1
    for index, name in enumerate(classes):
        tp = int(matrix[index, index])
        fp = int(matrix[:, index].sum() - tp)
        fn = int(matrix[index, :].sum() - tp)
        support = int(matrix[index, :].sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[name] = {
            "precision": precision, "recall": recall, "f1": f1, "support": support
        }
        f1_values.append(f1)
        precision_values.append(precision)
        recall_values.append(recall)
        supports.append(support)
    total_support = sum(supports)
    weighted_f1 = (
        float(np.average(f1_values, weights=supports)) if total_support else 0.0
    )
    return {
        "accuracy": float(np.trace(matrix) / matrix.sum()),
        "macro_precision": float(np.mean(precision_values)),
        "macro_recall": float(np.mean(recall_values)),
        "macro_f1": float(np.mean(f1_values)),
        "weighted_f1": weighted_f1,
        "classes": classes,
        "confusion_matrix": matrix.tolist(),
        "per_class": per_class,
    }

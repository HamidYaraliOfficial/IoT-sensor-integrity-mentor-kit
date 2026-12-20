"""Model-agnostic permutation feature importance.

This implementation measures score reduction after permuting one feature.
It is an association-based explanation, not a causal effect or SHAP value.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

import numpy as np
import pandas as pd

PredictFn = Callable[[pd.DataFrame], Any]
ScoreFn = Callable[[np.ndarray, np.ndarray], float]


def permutation_feature_importance(
    X: pd.DataFrame,
    y: Sequence[Any] | np.ndarray,
    predict_fn: PredictFn,
    score_fn: ScoreFn,
    *,
    n_repeats: int = 10,
    random_state: int | None = 42,
    group_labels: Sequence[Any] | np.ndarray | None = None,
) -> pd.DataFrame:
    """Estimate score reduction caused by independently permuting each feature.

    X must be a held-out feature matrix. predict_fn accepts a DataFrame and may
    return class labels or probability/score arrays. score_fn must be a
    higher-is-better metric accepting (y_true, prediction).

    If group_labels is supplied, values are shuffled independently within
    each group (for example, within each sensor). This preserves group
    membership and each group's feature-value distribution.

    Importance is baseline_score minus permuted_score. Negative values mean
    that permutation improved the metric. Quantiles measure repeat variability,
    not population-level confidence intervals.
    """
    if not isinstance(X, pd.DataFrame):
        raise TypeError("X must be a pandas DataFrame")
    if len(X) < 2:
        raise ValueError("X must contain at least two observations")
    if X.shape[1] == 0:
        raise ValueError("X must contain at least one feature")
    if not X.columns.is_unique:
        raise ValueError("X must have unique feature names")
    if not callable(predict_fn) or not callable(score_fn):
        raise TypeError("predict_fn and score_fn must be callable")
    if isinstance(n_repeats, bool) or not isinstance(n_repeats, int) or n_repeats < 1:
        raise ValueError("n_repeats must be a positive integer")

    labels = np.asarray(y)
    if labels.ndim != 1 or labels.shape[0] != len(X):
        raise ValueError("y must be one-dimensional and aligned with X")

    group_codes: np.ndarray | None = None
    if group_labels is not None:
        groups = np.asarray(group_labels)
        if groups.ndim != 1 or groups.shape[0] != len(X):
            raise ValueError("group_labels must be one-dimensional and aligned with X")
        group_codes, _ = pd.factorize(groups, sort=False, use_na_sentinel=False)

    def evaluate(frame: pd.DataFrame) -> float:
        prediction = np.asarray(predict_fn(frame.copy(deep=True)))
        if prediction.ndim not in (1, 2) or prediction.shape[0] != len(frame):
            raise ValueError("predict_fn must return a 1D or 2D array aligned with X")
        try:
            score = float(score_fn(labels.copy(), prediction))
        except (TypeError, ValueError, FloatingPointError) as exc:
            raise ValueError("score_fn could not score the supplied predictions") from exc
        if not np.isfinite(score):
            raise ValueError("score_fn must return a finite numeric value")
        return score

    baseline_score = evaluate(X)
    rng = np.random.default_rng(random_state)
    records: list[dict[str, Any]] = []

    for feature in X.columns:
        original_values = X[feature].to_numpy(copy=True)
        repeat_importances: list[float] = []
        for _ in range(n_repeats):
            permutation = np.arange(len(X))
            if group_codes is None:
                permutation = rng.permutation(permutation)
            else:
                for code in pd.unique(group_codes):
                    positions = np.flatnonzero(group_codes == code)
                    permutation[positions] = rng.permutation(positions)

            shuffled = X.copy(deep=True)
            shuffled[feature] = original_values[permutation]
            permuted_score = evaluate(shuffled)
            repeat_importances.append(baseline_score - permuted_score)

        values = np.asarray(repeat_importances, dtype=float)
        records.append(
            {
                "feature": feature,
                "importance_mean": float(np.mean(values)),
                "importance_std": float(np.std(values, ddof=1)) if n_repeats > 1 else 0.0,
                "importance_q025": float(np.quantile(values, 0.025)),
                "importance_q975": float(np.quantile(values, 0.975)),
                "baseline_score": baseline_score,
                "n_repeats": n_repeats,
            }
        )

    result = pd.DataFrame.from_records(records)
    return result.sort_values(
        "importance_mean", ascending=False, kind="stable"
    ).reset_index(drop=True)

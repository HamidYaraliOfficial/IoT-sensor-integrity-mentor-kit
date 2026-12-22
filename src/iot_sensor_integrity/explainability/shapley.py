"""Model-agnostic interventional Shapley-value approximation.

Feature values are drawn from a clean reference set and replaced along random
feature orderings. This is not a conditional/counterfactual explanation and may
construct off-manifold combinations when features are correlated.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

PredictScoreFn = Callable[[pd.DataFrame], Any]


def shapley_feature_attribution(
    reference_features: pd.DataFrame,
    instance: pd.Series | pd.DataFrame,
    predict_score_fn: PredictScoreFn,
    *,
    n_permutations: int = 128,
    background_samples: int | None = None,
    random_state: int | None = 42,
) -> pd.DataFrame:
    """Estimate interventional Shapley attributions for one numeric observation.

    The expected model score over sampled healthy reference rows is the
    baseline. For each random permutation, features are replaced one at a
    time by the observation's values. The mean score increment assigned to a
    feature is its estimated Shapley value.

    The returned attribution standard error and quantiles describe Monte Carlo
    variation across permutations, not a population confidence interval.
    The method is model-agnostic but interventional: replacing correlated
    features independently can produce combinations outside the data manifold.
    """
    if not isinstance(reference_features, pd.DataFrame):
        raise TypeError("reference_features must be a pandas DataFrame")
    if reference_features.empty:
        raise ValueError("reference_features must contain at least one row")
    if reference_features.shape[1] == 0:
        raise ValueError("reference_features must contain at least one feature")
    if not reference_features.columns.is_unique:
        raise ValueError("reference_features must have unique feature names")
    if any(not isinstance(name, str) or not name.strip() for name in reference_features.columns):
        raise ValueError("feature names must be non-empty strings")
    if not callable(predict_score_fn):
        raise TypeError("predict_score_fn must be callable")
    if (
        isinstance(n_permutations, bool)
        or not isinstance(n_permutations, int)
        or n_permutations < 1
        or n_permutations > 10_000
    ):
        raise ValueError("n_permutations must be an integer between 1 and 10000")
    if background_samples is None:
        effective_background_samples = min(32, len(reference_features))
    else:
        if (
            isinstance(background_samples, bool)
            or not isinstance(background_samples, int)
            or background_samples < 1
            or background_samples > 256
        ):
            raise ValueError("background_samples must be an integer between 1 and 256")
        if background_samples > len(reference_features):
            raise ValueError("background_samples cannot exceed the number of reference rows")
        effective_background_samples = background_samples
    if random_state is not None and (
        isinstance(random_state, bool) or not isinstance(random_state, int)
    ):
        raise ValueError("random_state must be an integer or None")

    feature_count = reference_features.shape[1]
    total_model_rows = n_permutations * feature_count * effective_background_samples
    if total_model_rows > 5_000_000:
        raise ValueError("requested Shapley workload exceeds 5000000 model rows")

    numeric_reference = reference_features.apply(pd.to_numeric, errors="coerce")
    reference_values = numeric_reference.to_numpy(dtype=np.float64)
    if not np.isfinite(reference_values).all():
        raise ValueError("reference_features must contain only finite numeric values")

    if isinstance(instance, pd.Series):
        one_row = instance.to_frame().T
    elif isinstance(instance, pd.DataFrame):
        one_row = instance.copy(deep=True)
    else:
        raise TypeError("instance must be a pandas Series or DataFrame")
    if len(one_row) != 1:
        raise ValueError("instance must contain exactly one observation")
    if not one_row.columns.is_unique:
        raise ValueError("instance must have unique feature names")
    if not one_row.columns.equals(reference_features.columns):
        raise ValueError("instance features must exactly match reference feature names and order")
    numeric_instance = one_row.apply(pd.to_numeric, errors="coerce")
    instance_values = numeric_instance.to_numpy(dtype=np.float64)
    if instance_values.shape != (1, feature_count) or not np.isfinite(instance_values).all():
        raise ValueError("instance must contain only finite numeric feature values")
    instance_vector = instance_values[0]

    def predict(frame: pd.DataFrame) -> np.ndarray:
        raw = np.asarray(predict_score_fn(frame.copy(deep=True)))
        if raw.ndim != 1 or raw.shape[0] != len(frame):
            raise ValueError("predict_score_fn must return one 1D score per input row")
        try:
            scores = raw.astype(np.float64, copy=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("predict_score_fn must return numeric scores") from exc
        if not np.isfinite(scores).all():
            raise ValueError("predict_score_fn must return finite scores")
        return scores

    rng = np.random.default_rng(random_state)
    selected_indices = rng.choice(
        len(reference_features),
        size=effective_background_samples,
        replace=False,
    )
    background = numeric_reference.iloc[selected_indices].copy(deep=True).reset_index(drop=True)
    baseline_scores = predict(background)
    baseline_score = float(np.mean(baseline_scores))
    instance_frame = pd.DataFrame([instance_vector], columns=reference_features.columns)
    prediction_score = float(predict(instance_frame)[0])

    permutation_attributions = np.zeros(
        (n_permutations, feature_count),
        dtype=np.float64,
    )
    for permutation_index in range(n_permutations):
        order = rng.permutation(feature_count)
        current = background.copy(deep=True)
        previous_scores = baseline_scores.copy()
        for feature_index in order:
            current.iloc[:, feature_index] = instance_vector[feature_index]
            next_scores = predict(current)
            permutation_attributions[permutation_index, feature_index] = float(
                np.mean(next_scores - previous_scores)
            )
            previous_scores = next_scores

    mean_attributions = np.mean(permutation_attributions, axis=0)
    total_attribution = float(np.sum(mean_attributions))
    efficiency_residual = total_attribution - (prediction_score - baseline_score)
    records: list[dict[str, Any]] = []
    for feature_index, feature in enumerate(reference_features.columns):
        values = permutation_attributions[:, feature_index]
        attribution_std = (
            float(np.std(values, ddof=1)) if n_permutations > 1 else 0.0
        )
        records.append(
            {
                "feature": feature,
                "shapley_value": float(mean_attributions[feature_index]),
                "mean_absolute_attribution": float(np.mean(np.abs(values))),
                "attribution_std": attribution_std,
                "attribution_se": attribution_std / np.sqrt(n_permutations),
                "attribution_q025": float(np.quantile(values, 0.025)),
                "attribution_q975": float(np.quantile(values, 0.975)),
                "baseline_score": baseline_score,
                "prediction_score": prediction_score,
                "efficiency_residual": efficiency_residual,
                "n_permutations": n_permutations,
                "background_samples": effective_background_samples,
            }
        )

    result = pd.DataFrame.from_records(records)
    return result.sort_values(
        "mean_absolute_attribution",
        ascending=False,
        kind="stable",
    ).reset_index(drop=True)

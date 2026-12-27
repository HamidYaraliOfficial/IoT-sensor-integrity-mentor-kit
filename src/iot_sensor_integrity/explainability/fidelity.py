"""Model-agnostic deletion/recovery diagnostic for feature explanations.

The benchmark replaces features in attribution order and compares the resulting
score recovery toward a representative healthy reference row with random
feature-order controls. It is a perturbation diagnostic, not a causal or
conditional explanation-quality guarantee.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

PredictScoreFn = Callable[[pd.DataFrame], Any]


def explanation_fidelity_benchmark(
    reference_features: pd.DataFrame,
    instance: pd.Series | pd.DataFrame,
    attributions: pd.DataFrame,
    predict_score_fn: PredictScoreFn,
    *,
    attribution_column: str = "shapley_value",
    n_random_orders: int = 64,
    background_samples: int | None = None,
    random_state: int | None = 42,
) -> dict[str, Any]:
    """Compare attribution-ranked feature deletion with random deletion orders.

    A representative row is selected from a sampled healthy reference subset:
    the sampled row closest to the subset's coordinate-wise median after
    IQR-scaled distance. The model score for this row is the baseline. Features
    are then replaced one by one with values from that same row.

    ordered_recovery_auc is the mean normalized reduction in absolute distance
    from the baseline score over the deletion path. Random-order AUCs are
    calculated with the same baseline and feature replacements. A positive
    ordered_lift_vs_random means the supplied ranking moves the model score
    toward the healthy-reference baseline faster than random feature order.

    This is a dataset/model-specific perturbation diagnostic. Feature
    replacement can create off-manifold combinations, especially for
    correlated or physically constrained sensors. The score is not a causal
    effect, a conditional explanation, nor a population-level confidence bound.
    """
    if not isinstance(reference_features, pd.DataFrame):
        raise TypeError("reference_features must be a pandas DataFrame")
    if reference_features.empty:
        raise ValueError("reference_features must contain at least one row")
    if reference_features.shape[1] == 0:
        raise ValueError("reference_features must contain at least one feature")
    if not reference_features.columns.is_unique:
        raise ValueError("reference_features must have unique feature names")
    if not isinstance(instance, (pd.Series, pd.DataFrame)):
        raise TypeError("instance must be a pandas Series or DataFrame")
    if isinstance(instance, pd.Series):
        one_row = instance.to_frame().T
    else:
        one_row = instance.copy(deep=True)
    if len(one_row) != 1:
        raise ValueError("instance must contain exactly one observation")
    if not one_row.columns.is_unique:
        raise ValueError("instance must have unique feature names")
    if not one_row.columns.equals(reference_features.columns):
        raise ValueError("instance features must exactly match reference feature names and order")
    if not callable(predict_score_fn):
        raise TypeError("predict_score_fn must be callable")

    if (
        isinstance(n_random_orders, bool)
        or not isinstance(n_random_orders, int)
        or n_random_orders < 1
        or n_random_orders > 10_000
    ):
        raise ValueError("n_random_orders must be an integer between 1 and 10000")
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
    if not isinstance(attributions, pd.DataFrame):
        raise TypeError("attributions must be a pandas DataFrame")
    if not attributions.columns.is_unique:
        raise ValueError("attributions must have unique column names")
    if not attributions.columns.is_unique:
        raise ValueError("attributions must have unique column names")
    if "feature" not in attributions.columns:
        raise ValueError("attributions must contain a 'feature' column")
    if attribution_column not in attributions.columns:
        raise ValueError(f"attributions must contain {attribution_column!r}")

    feature_names = list(reference_features.columns)
    if any(not isinstance(name, str) or not name.strip() for name in feature_names):
        raise ValueError("feature names must be non-empty strings")
    attribution_names = attributions["feature"].tolist()
    if (
        len(attribution_names) != len(feature_names)
        or len(set(attribution_names)) != len(feature_names)
    ):
        raise ValueError("attributions must contain exactly one row per reference feature")
    if set(attribution_names) != set(feature_names):
        raise ValueError("attribution feature names must exactly match reference feature names")
    attribution_values = pd.to_numeric(
        attributions.set_index("feature").loc[feature_names, attribution_column],
        errors="coerce",
    ).to_numpy(dtype=np.float64)
    if not np.isfinite(attribution_values).all():
        raise ValueError("attribution values must be finite numeric values")

    reference_numeric = reference_features.apply(pd.to_numeric, errors="coerce")
    reference_values = reference_numeric.to_numpy(dtype=np.float64)
    if not np.isfinite(reference_values).all():
        raise ValueError("reference_features must contain only finite numeric values")
    instance_numeric = one_row.apply(pd.to_numeric, errors="coerce")
    instance_values = instance_numeric.to_numpy(dtype=np.float64)
    if (
        instance_values.shape != (1, len(feature_names))
        or not np.isfinite(instance_values).all()
    ):
        raise ValueError("instance must contain only finite numeric feature values")
    instance_vector = instance_values[0]

    feature_count = len(feature_names)
    model_rows = 2 + feature_count * (n_random_orders + 1)
    model_cells = model_rows * feature_count
    if model_rows > 1_000_000 or model_cells > 5_000_000:
        raise ValueError(
            "requested fidelity workload exceeds 1000000 model rows or 5000000 model cells"
        )

    rng = np.random.default_rng(random_state)
    selected_indices = rng.choice(
        len(reference_numeric),
        size=effective_background_samples,
        replace=False,
    )
    background = reference_numeric.iloc[selected_indices].to_numpy(dtype=np.float64)
    center = np.median(background, axis=0)
    q25 = np.quantile(background, 0.25, axis=0)
    q75 = np.quantile(background, 0.75, axis=0)
    scale = q75 - q25
    fallback_scale = np.std(background, axis=0)
    scale = np.where(scale > 0, scale, np.where(fallback_scale > 0, fallback_scale, 1.0))
    candidate_distance = np.sum(np.abs(background - center) / scale, axis=1)
    baseline_position = int(np.argmin(candidate_distance))
    baseline_vector = background[baseline_position].copy()

    def predict(frame: pd.DataFrame) -> np.ndarray:
        raw = np.asarray(predict_score_fn(frame.copy(deep=True)))
        if raw.ndim != 1 or raw.shape[0] != len(frame):
            raise ValueError("predict_score_fn must return one 1D score per input row")
        try:
            values = raw.astype(np.float64, copy=False)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("predict_score_fn must return numeric scores") from exc
        if not np.isfinite(values).all():
            raise ValueError("predict_score_fn must return finite scores")
        return values

    endpoints = pd.DataFrame(
        [instance_vector, baseline_vector],
        columns=feature_names,
    )
    endpoint_scores = predict(endpoints)
    instance_score = float(endpoint_scores[0])
    baseline_score = float(endpoint_scores[1])
    initial_distance = abs(instance_score - baseline_score)

    ranking = sorted(
        range(feature_count),
        key=lambda index: (-abs(float(attribution_values[index])), index),
    )
    ordered_rows: list[np.ndarray] = []
    current = instance_vector.copy()
    for feature_index in ranking:
        current = current.copy()
        current[feature_index] = baseline_vector[feature_index]
        ordered_rows.append(current)
    ordered_scores = predict(pd.DataFrame(ordered_rows, columns=feature_names))

    random_orders = [rng.permutation(feature_count) for _ in range(n_random_orders)]
    random_rows: list[np.ndarray] = []
    for order in random_orders:
        current = instance_vector.copy()
        for feature_index in order:
            current = current.copy()
            current[feature_index] = baseline_vector[feature_index]
            random_rows.append(current)
    random_scores = predict(pd.DataFrame(random_rows, columns=feature_names))
    random_score_matrix = random_scores.reshape(n_random_orders, feature_count)

    def recovery(distances: np.ndarray) -> np.ndarray:
        if initial_distance <= 1e-12:
            return np.full(distances.shape, np.nan, dtype=np.float64)
        return 1.0 - distances / initial_distance

    ordered_distances = np.abs(ordered_scores - baseline_score)
    ordered_recovery = recovery(ordered_distances)
    random_distances = np.abs(random_score_matrix - baseline_score)
    random_recovery = recovery(random_distances)
    if initial_distance <= 1e-12:
        random_aucs = np.full(n_random_orders, np.nan, dtype=np.float64)
    else:
        random_aucs = np.mean(random_recovery, axis=1)

    if initial_distance <= 1e-12:
        ordered_auc = None
        random_auc_mean = None
        random_auc_std = None
        random_auc_q025 = None
        random_auc_q975 = None
        lift = None
    else:
        ordered_auc = float(np.mean(ordered_recovery))
        random_auc_mean = float(np.mean(random_aucs))
        random_auc_std = float(np.std(random_aucs, ddof=1)) if n_random_orders > 1 else 0.0
        random_auc_q025 = float(np.quantile(random_aucs, 0.025))
        random_auc_q975 = float(np.quantile(random_aucs, 0.975))
        lift = ordered_auc - random_auc_mean

    previous_ordered_distances = np.concatenate(
        ([initial_distance], ordered_distances[:-1])
    )
    ordered_monotonicity_violations = int(
        np.sum(ordered_distances > previous_ordered_distances + 1e-12)
    )
    previous_random_distances = np.concatenate(
        (
            np.full((n_random_orders, 1), initial_distance, dtype=np.float64),
            random_distances[:, :-1],
        ),
        axis=1,
    )
    random_monotonicity_violations = np.sum(
        random_distances > previous_random_distances + 1e-12,
        axis=1,
    )

    curve_rows = [
        {
            "step": 0,
            "feature_removed": None,
            "attribution": None,
            "score": instance_score,
            "distance_to_baseline": float(initial_distance),
            "baseline_recovery_fraction": 0.0 if initial_distance > 1e-12 else None,
        }
    ]
    for step, feature_index in enumerate(ranking, start=1):
        recovery_value = ordered_recovery[step - 1]
        curve_rows.append(
            {
                "step": step,
                "feature_removed": feature_names[feature_index],
                "attribution": float(attribution_values[feature_index]),
                "score": float(ordered_scores[step - 1]),
                "distance_to_baseline": float(ordered_distances[step - 1]),
                "baseline_recovery_fraction": (
                    float(recovery_value) if np.isfinite(recovery_value) else None
                ),
            }
        )
    curve = pd.DataFrame.from_records(curve_rows)
    # Keep the initial feature_removed value as Python None, not pandas 3 NaN.
    curve["feature_removed"] = pd.Series(
        [row["feature_removed"] for row in curve_rows], dtype=object
    )

    return {
        "summary": {
            "baseline_score": baseline_score,
            "instance_score": instance_score,
            "initial_distance_to_baseline": float(initial_distance),
            "ordered_recovery_auc": ordered_auc,
            "random_order_recovery_auc_mean": random_auc_mean,
            "random_order_recovery_auc_std": random_auc_std,
            "random_order_recovery_auc_q025": random_auc_q025,
            "random_order_recovery_auc_q975": random_auc_q975,
            "ordered_lift_vs_random": lift,
            "ordered_monotonicity_violations": ordered_monotonicity_violations,
            "random_monotonicity_violations_mean": float(
                np.mean(random_monotonicity_violations)
            ),
            "n_features": feature_count,
            "n_random_orders": n_random_orders,
            "background_samples": effective_background_samples,
            "baseline_selection": "sampled_reference_medoid",
            "attribution_column": attribution_column,
            "random_state": random_state,
            "metric_available": initial_distance > 1e-12,
        },
        "ordered_curve": curve,
    }

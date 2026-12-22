"""Local, model-agnostic feature ablation for one sensor observation.

The reported score changes are perturbation effects relative to a clean
reference median. They are not causal effects or SHAP/Shapley values.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

PredictScoreFn = Callable[[pd.DataFrame], Any]


def local_feature_ablation(
    reference_features: pd.DataFrame,
    instance: pd.Series | pd.DataFrame,
    predict_score_fn: PredictScoreFn,
) -> pd.DataFrame:
    """Explain one observation by replacing each feature with its clean median.

    The reference frame must contain only approved, healthy reference data.
    The prediction function must return one finite numeric score per row.
    For classifiers, pass a wrapper that returns the score/probability of the
    class of interest, for example a wrapper around predict_proba[:, 1].

    score_change is the original instance score minus the score after
    replacing the named feature with its reference median. It describes a
    single-feature perturbation and is not additive; interactions and
    correlated-feature dependencies are not resolved.
    """
    if not isinstance(reference_features, pd.DataFrame):
        raise TypeError("reference_features must be a pandas DataFrame")
    if reference_features.empty or not reference_features.columns.is_unique:
        raise ValueError("reference_features must be non-empty with unique columns")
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

    medians: dict[str, float] = {}
    observed: dict[str, float] = {}
    for feature in reference_features.columns:
        reference_values = pd.to_numeric(
            reference_features[feature], errors="coerce"
        ).to_numpy(dtype=float)
        finite_reference = reference_values[np.isfinite(reference_values)]
        if finite_reference.size == 0:
            raise ValueError(f"reference feature {feature!r} has no finite numeric values")
        medians[feature] = float(np.median(finite_reference))

        value = pd.to_numeric(one_row[feature], errors="coerce").to_numpy(dtype=float)
        if value.shape != (1,) or not np.isfinite(value[0]):
            raise ValueError(f"instance feature {feature!r} must be finite and numeric")
        observed[feature] = float(value[0])

    def evaluate(frame: pd.DataFrame) -> float:
        prediction = np.asarray(predict_score_fn(frame.copy(deep=True)))
        if prediction.ndim != 1 or prediction.shape[0] != 1:
            raise ValueError("predict_score_fn must return one 1D score per input row")
        try:
            score = float(prediction[0])
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("predict_score_fn must return numeric scores") from exc
        if not np.isfinite(score):
            raise ValueError("predict_score_fn must return finite scores")
        return score

    original_score = evaluate(one_row)
    records: list[dict[str, Any]] = []
    for feature in reference_features.columns:
        perturbed = one_row.copy(deep=True)
        perturbed.loc[:, feature] = medians[feature]
        ablated_score = evaluate(perturbed)
        delta = original_score - ablated_score
        records.append(
            {
                "feature": feature,
                "observed_value": observed[feature],
                "reference_median": medians[feature],
                "prediction_score": original_score,
                "ablated_score": ablated_score,
                "score_change": float(delta),
                "absolute_score_change": float(abs(delta)),
            }
        )

    result = pd.DataFrame.from_records(records)
    return result.sort_values(
        "absolute_score_change", ascending=False, kind="stable"
    ).reset_index(drop=True)

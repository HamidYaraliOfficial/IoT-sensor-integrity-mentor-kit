"""Deletion-baseline fidelity diagnostics with random-order controls."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.explainability.fidelity import explanation_fidelity_benchmark


def _inputs():
    reference = pd.DataFrame(
        {
            "temperature_z": [0.0, 1.0, 2.0],
            "pressure_delta": [0.0, 1.0, 2.0],
        }
    )
    instance = pd.Series({"temperature_z": 5.0, "pressure_delta": 2.0})
    attributions = pd.DataFrame(
        {
            "feature": ["temperature_z", "pressure_delta"],
            "shapley_value": [10.0, 1.0],
        }
    )
    def predictor(frame: pd.DataFrame) -> np.ndarray:
        return (
            frame["temperature_z"].to_numpy()
            + frame["pressure_delta"].to_numpy()
        )
    return reference, instance, attributions, predictor


def test_ranked_deletion_recovers_reference_baseline_faster_than_random_order():
    reference, instance, attributions, predictor = _inputs()
    result = explanation_fidelity_benchmark(
        reference,
        instance,
        attributions,
        predictor,
        n_random_orders=200,
        background_samples=3,
        random_state=21,
    )
    summary = result["summary"]
    curve = result["ordered_curve"]
    assert summary["baseline_score"] == pytest.approx(2.0)
    assert summary["instance_score"] == pytest.approx(7.0)
    assert summary["ordered_recovery_auc"] == pytest.approx(0.9)
    assert summary["random_order_recovery_auc_mean"] == pytest.approx(0.75, abs=0.04)
    assert summary["ordered_lift_vs_random"] > 0.1
    assert summary["metric_available"] is True
    assert summary["background_samples"] == 3
    assert curve["feature_removed"].tolist() == [None, "temperature_z", "pressure_delta"]
    assert curve["baseline_recovery_fraction"].iloc[1] == pytest.approx(0.8)
    assert curve["baseline_recovery_fraction"].iloc[2] == pytest.approx(1.0)


def test_wrong_attribution_ranking_scores_worse_than_correct_ranking():
    reference, instance, attributions, predictor = _inputs()
    correct = explanation_fidelity_benchmark(
        reference,
        instance,
        attributions,
        predictor,
        n_random_orders=100,
        background_samples=3,
        random_state=10,
    )
    reversed_attributions = attributions.copy(deep=True)
    reversed_attributions["shapley_value"] = reversed_attributions[
        "shapley_value"
    ].iloc[::-1].to_numpy()
    reversed_result = explanation_fidelity_benchmark(
        reference,
        instance,
        reversed_attributions,
        predictor,
        n_random_orders=100,
        background_samples=3,
        random_state=10,
    )
    assert correct["summary"]["ordered_recovery_auc"] > reversed_result["summary"]["ordered_recovery_auc"]


def test_fidelity_benchmark_is_reproducible_and_does_not_mutate_inputs():
    reference, instance, attributions, predictor = _inputs()
    reference_before = reference.copy(deep=True)
    instance_before = instance.copy(deep=True)
    attributions_before = attributions.copy(deep=True)
    kwargs = {
        "reference_features": reference,
        "instance": instance,
        "attributions": attributions,
        "predict_score_fn": predictor,
        "n_random_orders": 25,
        "random_state": 123,
    }
    first = explanation_fidelity_benchmark(**kwargs)
    second = explanation_fidelity_benchmark(**kwargs)
    pd.testing.assert_frame_equal(first["ordered_curve"], second["ordered_curve"])
    assert first["summary"] == second["summary"]
    pd.testing.assert_frame_equal(reference, reference_before)
    pd.testing.assert_series_equal(instance, instance_before)
    pd.testing.assert_frame_equal(attributions, attributions_before)


def test_fidelity_benchmark_adapts_default_background_for_small_reference():
    reference, instance, attributions, predictor = _inputs()
    result = explanation_fidelity_benchmark(
        reference,
        instance,
        attributions,
        predictor,
        n_random_orders=5,
    )
    assert result["summary"]["background_samples"] == len(reference)


def test_fidelity_benchmark_handles_zero_distance_without_division_by_zero():
    reference = pd.DataFrame({"x": [1.0, 2.0, 3.0]})
    instance = pd.Series({"x": 2.0})
    attributions = pd.DataFrame({"feature": ["x"], "shapley_value": [0.0]})
    result = explanation_fidelity_benchmark(
        reference,
        instance,
        attributions,
        lambda frame: np.ones(len(frame)),
        n_random_orders=3,
    )
    assert result["summary"]["metric_available"] is False
    assert result["summary"]["ordered_recovery_auc"] is None
    assert result["summary"]["random_order_recovery_auc_mean"] is None
    assert result["ordered_curve"]["baseline_recovery_fraction"].tolist() == [None, None]


@pytest.mark.parametrize(
    ("reference", "instance", "attributions", "predictor", "error", "message"),
    [
        (
            {"x": [1.0, 2.0]},
            pd.Series({"x": 3.0}),
            pd.DataFrame({"feature": ["x"], "shapley_value": [1.0]}),
            lambda frame: np.ones(len(frame)),
            TypeError,
            "DataFrame",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"x": 3.0}),
            pd.DataFrame({"feature": ["x", "x"], "shapley_value": [1.0, 2.0]}),
            lambda frame: np.ones(len(frame)),
            ValueError,
            "exactly one row per reference feature",
        ),
        (
            pd.DataFrame({"x": [1.0, np.nan]}),
            pd.Series({"x": 3.0}),
            pd.DataFrame({"feature": ["x"], "shapley_value": [1.0]}),
            lambda frame: np.ones(len(frame)),
            ValueError,
            "finite numeric",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"z": 3.0}),
            pd.DataFrame({"feature": ["x"], "shapley_value": [1.0]}),
            lambda frame: np.ones(len(frame)),
            ValueError,
            "exactly match",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"x": 3.0}),
            pd.DataFrame({"feature": ["x"], "shapley_value": [np.nan]}),
            lambda frame: np.ones(len(frame)),
            ValueError,
            "attribution values must be finite",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"x": 3.0}),
            pd.DataFrame({"feature": ["x"], "shapley_value": [1.0]}),
            lambda frame: np.ones((len(frame), 1)),
            ValueError,
            "one 1D score",
        ),
    ],
)
def test_fidelity_benchmark_rejects_invalid_inputs(
    reference, instance, attributions, predictor, error, message
):
    with pytest.raises(error, match=message):
        explanation_fidelity_benchmark(
            reference,
            instance,
            attributions,
            predictor,
            n_random_orders=5,
        )


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"n_random_orders": 0}, "between 1 and 10000"),
        ({"n_random_orders": True}, "between 1 and 10000"),
        ({"background_samples": 0}, "between 1 and 256"),
        ({"background_samples": 4}, "cannot exceed"),
        ({"random_state": True}, "integer or None"),
    ],
)
def test_fidelity_benchmark_rejects_invalid_sampling_configuration(kwargs, message):
    reference, instance, attributions, predictor = _inputs()
    with pytest.raises(ValueError, match=message):
        explanation_fidelity_benchmark(
            reference,
            instance,
            attributions,
            predictor,
            **kwargs,
        )


def test_fidelity_benchmark_rejects_workload_over_limit_before_prediction():
    feature_count = 100
    reference = pd.DataFrame(
        np.ones((3, feature_count)),
        columns=[f"feature_{index}" for index in range(feature_count)],
    )
    instance = pd.Series(np.full(feature_count, 2.0), index=reference.columns)
    attributions = pd.DataFrame(
        {"feature": reference.columns, "shapley_value": np.ones(feature_count)}
    )

    def should_not_run(_frame):
        raise AssertionError("predictor must not run when workload exceeds the limit")

    with pytest.raises(ValueError, match="1000000 model rows"):
        explanation_fidelity_benchmark(
            reference,
            instance,
            attributions,
            should_not_run,
            n_random_orders=10_000,
        )

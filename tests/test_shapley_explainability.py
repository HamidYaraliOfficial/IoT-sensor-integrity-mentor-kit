"""Model-agnostic interventional Shapley attribution tests."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.explainability import shapley_feature_attribution


def _reference() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "temperature_z": [0.0, 1.0, 2.0, 3.0],
            "pressure_delta": [0.0, 1.0, 2.0, 3.0],
        }
    )


def test_shapley_attributions_satisfy_efficiency_for_an_additive_model() -> None:
    reference = _reference()
    instance = pd.Series({"temperature_z": 5.0, "pressure_delta": 2.0})
    def predictor(frame: pd.DataFrame) -> np.ndarray:
        return (
            2.0 * frame["temperature_z"].to_numpy()
            - 3.0 * frame["pressure_delta"].to_numpy()
        )

    report = shapley_feature_attribution(
        reference,
        instance,
        predictor,
        n_permutations=128,
        background_samples=4,
        random_state=7,
    )
    attribution = report.set_index("feature")["shapley_value"]

    # Mean reference values are 1.5 for both features.
    assert attribution["temperature_z"] == pytest.approx(7.0)
    assert attribution["pressure_delta"] == pytest.approx(-1.5)
    assert attribution.sum() == pytest.approx(5.5)
    assert report["efficiency_residual"].iloc[0] == pytest.approx(0.0, abs=1e-12)
    assert report["baseline_score"].iloc[0] == pytest.approx(-1.5)
    assert report["prediction_score"].iloc[0] == pytest.approx(4.0)


def test_shapley_is_reproducible_and_does_not_mutate_inputs() -> None:
    reference = _reference()
    instance = pd.Series({"temperature_z": 4.0, "pressure_delta": 5.0})
    reference_before = reference.copy(deep=True)
    instance_before = instance.copy(deep=True)

    def predictor(frame: pd.DataFrame) -> np.ndarray:
        x = frame["temperature_z"].to_numpy()
        z = frame["pressure_delta"].to_numpy()
        return x * z + 2.0 * x - z

    kwargs = {
        "reference_features": reference,
        "instance": instance,
        "predict_score_fn": predictor,
        "n_permutations": 96,
        "background_samples": 4,
        "random_state": 123,
    }
    first = shapley_feature_attribution(**kwargs)
    second = shapley_feature_attribution(**kwargs)
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(reference, reference_before)
    pd.testing.assert_series_equal(instance, instance_before)
    assert set(first["feature"]) == set(reference.columns)
    assert (first["attribution_se"] >= 0).all()
    assert first["n_permutations"].eq(96).all()
    assert first["background_samples"].eq(4).all()


def test_shapley_handles_a_single_feature_and_single_permutation() -> None:
    reference = pd.DataFrame({"x": [0.0, 2.0, 4.0]})
    instance = pd.Series({"x": 8.0})
    result = shapley_feature_attribution(
        reference,
        instance,
        lambda frame: frame["x"].to_numpy() ** 2,
        n_permutations=1,
        background_samples=3,
    )
    assert result.loc[0, "feature"] == "x"
    assert result.loc[0, "attribution_std"] == 0.0
    assert result.loc[0, "attribution_se"] == 0.0
    assert result.loc[0, "shapley_value"] == pytest.approx(
        result.loc[0, "prediction_score"] - result.loc[0, "baseline_score"]
    )


@pytest.mark.parametrize(
    ("reference", "instance", "predictor", "kwargs", "error", "message"),
    [
        (
            {"x": [1.0, 2.0]},
            pd.Series({"x": 3.0}),
            lambda frame: np.ones(len(frame)),
            {},
            TypeError,
            "DataFrame",
        ),
        (
            pd.DataFrame(),
            pd.Series({"x": 1.0}),
            lambda frame: np.ones(len(frame)),
            {},
            ValueError,
            "at least one row",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0], "x2": [3.0, 4.0]}).set_axis(["x", "x"], axis=1),
            pd.Series([1.0, 2.0], index=["x", "x"]),
            lambda frame: np.ones(len(frame)),
            {},
            ValueError,
            "unique",
        ),
        (
            pd.DataFrame({"x": [1.0, np.nan]}),
            pd.Series({"x": 2.0}),
            lambda frame: np.ones(len(frame)),
            {},
            ValueError,
            "finite numeric",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"z": 2.0}),
            lambda frame: np.ones(len(frame)),
            {},
            ValueError,
            "exactly match",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.DataFrame({"x": [2.0, 3.0]}),
            lambda frame: np.ones(len(frame)),
            {},
            ValueError,
            "exactly one observation",
        ),
        (
            pd.DataFrame({"x": [1.0, 2.0]}),
            pd.Series({"x": 3.0}),
            lambda frame: np.ones((len(frame), 1)),
            {},
            ValueError,
            "one 1D score",
        ),
    ],
)
def test_shapley_rejects_invalid_inputs(
    reference, instance, predictor, kwargs, error, message
) -> None:
    frame = reference if isinstance(reference, pd.DataFrame) else reference
    with pytest.raises(error, match=message):
        shapley_feature_attribution(frame, instance, predictor, **kwargs)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"n_permutations": 0}, "between 1 and 10000"),
        ({"n_permutations": True}, "between 1 and 10000"),
        ({"n_permutations": 10_001}, "between 1 and 10000"),
        ({"background_samples": 0}, "between 1 and 256"),
        ({"background_samples": True}, "between 1 and 256"),
        ({"background_samples": 5}, "cannot exceed"),
        ({"random_state": True}, "integer or None"),
    ],
)
def test_shapley_rejects_invalid_sampling_configuration(kwargs, message) -> None:
    with pytest.raises(ValueError, match=message):
        shapley_feature_attribution(
            _reference(),
            pd.Series({"temperature_z": 4.0, "pressure_delta": 5.0}),
            lambda frame: frame.sum(axis=1).to_numpy(),
            **kwargs,
        )


def test_shapley_rejects_nonfinite_predictor_scores() -> None:
    with pytest.raises(ValueError, match="finite"):
        shapley_feature_attribution(
            _reference(),
            pd.Series({"temperature_z": 4.0, "pressure_delta": 5.0}),
            lambda frame: np.full(len(frame), np.nan),
            background_samples=4,
        )


def test_shapley_rejects_excessive_model_workload_before_prediction() -> None:
    reference = pd.DataFrame(np.ones((256, 200)), columns=[f"f{index}" for index in range(200)])
    instance = pd.Series(np.ones(200), index=reference.columns)

    def should_not_run(_frame):
        raise AssertionError("predictor must not run when workload is over the limit")

    with pytest.raises(ValueError, match="5000000 model rows"):
        shapley_feature_attribution(
            reference,
            instance,
            should_not_run,
            n_permutations=1000,
            background_samples=32,
        )


def test_shapley_defaults_background_size_to_small_reference_length() -> None:
    reference = pd.DataFrame({"x": [1.0, 3.0], "z": [2.0, 4.0]})
    instance = pd.Series({"x": 5.0, "z": 6.0})
    result = shapley_feature_attribution(
        reference,
        instance,
        lambda frame: frame["x"].to_numpy() + frame["z"].to_numpy(),
        n_permutations=16,
        random_state=11,
    )
    assert result["background_samples"].eq(2).all()

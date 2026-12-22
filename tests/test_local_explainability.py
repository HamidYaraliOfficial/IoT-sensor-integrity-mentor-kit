from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.explainability import local_feature_ablation


def test_local_ablation_reports_signed_score_change_against_clean_medians():
    reference = pd.DataFrame(
        {
            "temperature_z": [0.0, 1.0, 2.0, 3.0],
            "pressure_delta": [10.0, 11.0, 12.0, 13.0],
        }
    )
    instance = pd.Series({"temperature_z": 8.0, "pressure_delta": 8.0})

    report = local_feature_ablation(
        reference,
        instance,
        lambda frame: frame.sum(axis=1).to_numpy(),
    )

    assert report.iloc[0]["feature"] == "temperature_z"
    assert report.loc[report["feature"] == "temperature_z", "reference_median"].iloc[0] == 1.5
    assert report.loc[report["feature"] == "temperature_z", "score_change"].iloc[0] == 6.5
    assert report.loc[report["feature"] == "pressure_delta", "reference_median"].iloc[0] == 11.5
    assert report.loc[report["feature"] == "pressure_delta", "score_change"].iloc[0] == -3.5
    assert report["absolute_score_change"].tolist() == [6.5, 3.5]


def test_local_ablation_supports_classifier_probability_wrapper_and_dataframe_row():
    reference = pd.DataFrame({"x": [0.0, 1.0, 2.0], "z": [4.0, 5.0, 6.0]})
    instance = pd.DataFrame([{"x": 3.0, "z": 7.0}])

    def positive_probability(frame):
        return 1.0 / (1.0 + np.exp(-frame.sum(axis=1).to_numpy()))

    first = local_feature_ablation(reference, instance, positive_probability)
    second = local_feature_ablation(reference, instance, positive_probability)
    pd.testing.assert_frame_equal(first, second)
    assert set(first["feature"]) == {"x", "z"}
    assert (first["score_change"] > 0).all()


@pytest.mark.parametrize(
    "reference, instance, predictor, error, message",
    [
        ({"x": [1, 2]}, pd.Series({"x": 3}), lambda x: [1], TypeError, "DataFrame"),
        (pd.DataFrame({"x": [1, 2]}), pd.DataFrame({"x": [1], "y": [2]}), lambda x: [1], ValueError, "exactly match"),
        (pd.DataFrame({"x": [np.nan, np.inf]}), pd.Series({"x": 2}), lambda x: [1], ValueError, "no finite"),
        (pd.DataFrame({"x": [1, 2]}), pd.Series({"x": np.nan}), lambda x: [1], ValueError, "finite and numeric"),
        (pd.DataFrame({"x": [1, 2]}), pd.DataFrame([[1, 2]], columns=["x", "x"]), lambda x: [1], ValueError, "unique"),
    ],
)
def test_local_ablation_rejects_invalid_inputs(reference, instance, predictor, error, message):
    with pytest.raises(error, match=message):
        local_feature_ablation(reference, instance, predictor)


def test_local_ablation_rejects_wrong_predictor_shapes_and_nonfinite_scores():
    reference = pd.DataFrame({"x": [1.0, 2.0]})
    instance = pd.Series({"x": 3.0})

    with pytest.raises(ValueError, match="one 1D score"):
        local_feature_ablation(reference, instance, lambda frame: [[1.0]])
    with pytest.raises(ValueError, match="finite"):
        local_feature_ablation(reference, instance, lambda frame: [np.nan])
    with pytest.raises(ValueError, match="numeric"):
        local_feature_ablation(reference, instance, lambda frame: ["not-a-score"])


def test_local_ablation_does_not_mutate_reference_or_instance():
    reference = pd.DataFrame({"x": [0.0, 2.0], "y": [3.0, 5.0]})
    instance = pd.Series({"x": 9.0, "y": 10.0})
    reference_before = reference.copy(deep=True)
    instance_before = instance.copy(deep=True)

    local_feature_ablation(reference, instance, lambda frame: frame.sum(axis=1).to_numpy())

    pd.testing.assert_frame_equal(reference, reference_before)
    pd.testing.assert_series_equal(instance, instance_before)

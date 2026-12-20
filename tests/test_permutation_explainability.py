from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.explainability import permutation_feature_importance


def accuracy(y_true, prediction):
    return float(np.mean(np.asarray(y_true) == np.asarray(prediction)))


def test_predictive_feature_ranks_above_noise_feature():
    rng = np.random.default_rng(42)
    signal = np.tile([0, 1], 100)
    frame = pd.DataFrame({"signal": signal, "noise": rng.normal(size=len(signal))})
    report = permutation_feature_importance(
        frame,
        signal,
        lambda data: (data["signal"].to_numpy() >= 0.5).astype(int),
        accuracy,
        n_repeats=30,
        random_state=7,
    )
    assert report.iloc[0]["feature"] == "signal"
    assert report.loc[report["feature"] == "signal", "importance_mean"].iloc[0] > 0.35
    assert abs(report.loc[report["feature"] == "noise", "importance_mean"].iloc[0]) < 0.03


def test_within_sensor_permutation_preserves_group_level_explanation():
    groups = np.repeat(["sensor-A", "sensor-B"], 20)
    feature = np.r_[np.arange(20, dtype=float), np.arange(20, dtype=float) + 100.0]
    labels = np.r_[np.zeros(20, dtype=int), np.ones(20, dtype=int)]
    frame = pd.DataFrame({"sensor_signature": feature})
    def predictor(data):
        return (data["sensor_signature"].to_numpy() > 50).astype(int)

    global_result = permutation_feature_importance(
        frame, labels, predictor, accuracy, n_repeats=20, random_state=9
    )
    grouped_result = permutation_feature_importance(
        frame, labels, predictor, accuracy, n_repeats=20,
        random_state=9, group_labels=groups
    )
    assert global_result.iloc[0]["importance_mean"] > 0.3
    assert grouped_result.iloc[0]["importance_mean"] == pytest.approx(0.0)


def test_results_are_reproducible_and_input_is_not_mutated():
    rng = np.random.default_rng(5)
    frame = pd.DataFrame({"x": rng.normal(size=50), "z": rng.normal(size=50)})
    original = frame.copy(deep=True)
    labels = (frame["x"] > 0).astype(int).to_numpy()
    kwargs = {
        "X": frame,
        "y": labels,
        "predict_fn": lambda data: (data["x"].to_numpy() > 0).astype(int),
        "score_fn": accuracy,
        "n_repeats": 12,
        "random_state": 123,
    }
    first = permutation_feature_importance(**kwargs)
    second = permutation_feature_importance(**kwargs)
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(frame, original)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"n_repeats": 0}, "positive integer"),
        ({"n_repeats": True}, "positive integer"),
        ({"group_labels": [1, 2]}, "aligned"),
    ],
)
def test_invalid_arguments_are_rejected(kwargs, message):
    frame = pd.DataFrame({"x": [1, 2, 3]})
    with pytest.raises(ValueError, match=message):
        permutation_feature_importance(
            frame, [0, 1, 1], lambda data: data["x"].to_numpy(),
            accuracy, **kwargs
        )


def test_predictor_output_must_be_row_aligned():
    frame = pd.DataFrame({"x": [1, 2, 3]})
    with pytest.raises(ValueError, match="aligned"):
        permutation_feature_importance(
            frame, [0, 1, 1], lambda data: np.array([1, 2]), accuracy
        )


def test_scorer_must_return_a_finite_value():
    frame = pd.DataFrame({"x": [1, 2, 3]})
    with pytest.raises(ValueError, match="finite"):
        permutation_feature_importance(
            frame, [0, 1, 1], lambda data: np.array([0, 1, 1]),
            lambda y, pred: float("nan")
        )


def test_duplicate_feature_names_and_non_dataframe_inputs_are_rejected():
    duplicate = pd.DataFrame([[1, 2], [3, 4]], columns=["x", "x"])
    with pytest.raises(ValueError, match="unique"):
        permutation_feature_importance(
            duplicate, [0, 1], lambda data: np.array([0, 1]), accuracy
        )
    with pytest.raises(TypeError, match="DataFrame"):
        permutation_feature_importance(
            [[1], [2]], [0, 1], lambda data: np.array([0, 1]), accuracy
        )

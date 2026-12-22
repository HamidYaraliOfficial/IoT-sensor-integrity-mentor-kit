"""Tests for group-disjoint sensor trust calibration and holdout reliability."""
from __future__ import annotations

import inspect

import numpy as np
import pytest

from iot_sensor_integrity.detection.trust_calibration import (
    fit_calibrated_sensor_trust_policy,
    predict_sensor_trust_policy,
)

_FEATURES = (
    "freshness",
    "signal_quality",
    "physical_consistency",
    "history_reliability",
)


def _split(prefix: str) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
    labels = np.tile(np.asarray([0, 0, 0, 0, 1, 1, 1, 1], dtype=np.int8), 4)
    indices = np.arange(len(labels))
    jitter = (indices % 4) * 0.006
    negative = labels == 0
    values = {
        "freshness": np.where(negative, 0.18, 0.88) + jitter,
        "signal_quality": np.where(negative, 0.24, 0.92) + jitter,
        "physical_consistency": np.where(negative, 0.20, 0.94) + jitter,
        "history_reliability": np.where(negative, 0.16, 0.86) + jitter,
    }
    authenticity = np.ones(len(labels), dtype=bool)
    authenticity[np.arange(0, len(labels), 8)] = False
    features = {
        **{name: np.clip(column, 0.0, 1.0) for name, column in values.items()},
        "message_authentic": authenticity,
    }
    groups = np.repeat([f"{prefix}-sensor-{index}" for index in range(4)], 8)
    return features, labels, groups


def _fit(**overrides):
    splits = {
        "weight_fit": _split("weight"),
        "calibration": _split("calibration"),
        "operating": _split("operating"),
        "holdout": _split("holdout"),
    }
    arguments = {}
    for name, (features, labels, groups) in splits.items():
        arguments[f"{name}_features"] = features
        arguments[f"{name}_labels"] = labels
        arguments[f"{name}_group_ids"] = groups
    policy_options = {
        "max_false_accept_rate": 0.0,
        "min_trusted_recall": 0.80,
    }
    policy_options.update(overrides)
    return fit_calibrated_sensor_trust_policy(**arguments, **policy_options), splits


def test_trust_policy_uses_four_group_disjoint_splits_and_holdout_metrics() -> None:
    policy, splits = _fit()

    assert policy.feature_names == _FEATURES
    assert len(policy.feature_weights) == 4
    assert sum(policy.feature_weights) == pytest.approx(1.0)
    assert all(value >= 0.0 for value in policy.feature_weights)
    assert policy.authenticity_weight == pytest.approx(0.25)
    assert policy.platt_slope >= 0.0
    assert policy.acceptance_threshold >= 0.0
    assert policy.n_weight_fit == len(splits["weight_fit"][1])
    assert policy.n_calibration == len(splits["calibration"][1])
    assert policy.n_operating == len(splits["operating"][1])
    assert policy.n_holdout == len(splits["holdout"][1])
    assert min(
        policy.n_weight_fit_groups,
        policy.n_calibration_groups,
        policy.n_operating_groups,
        policy.n_holdout_groups,
    ) >= 2
    operating = dict(policy.operating_metrics)
    assert operating["false_accept_rate"] <= policy.max_false_accept_rate
    assert operating["trusted_recall"] >= policy.min_trusted_recall

    metrics = dict(policy.holdout_metrics)
    assert metrics["false_accept_rate"] == 0.0
    assert metrics["trusted_recall"] >= 0.80
    assert 0.0 <= metrics["brier_score"] <= 1.0
    assert 0.0 <= metrics["log_loss"]
    assert 0.0 <= metrics["expected_calibration_error"] <= 1.0
    assert 0.0 <= metrics["maximum_calibration_error"] <= 1.0
    calibration_prior = float(np.mean(splits["calibration"][1]))
    expected_baseline = float(
        np.mean((calibration_prior - splits["holdout"][1]) ** 2)
    )
    assert metrics["calibration_prevalence_brier_baseline"] == pytest.approx(
        expected_baseline
    )
    assert sum(item[0] for item in policy.reliability_bins) == policy.n_holdout


def test_prediction_api_has_no_label_argument_and_preserves_authentication_veto() -> None:
    policy, _ = _fit()
    parameters = inspect.signature(predict_sensor_trust_policy).parameters
    assert "labels" not in parameters
    assert "y_true" not in parameters

    features = {
        "freshness": np.asarray([0.2, 0.9, 0.7, 0.99]),
        "signal_quality": np.asarray([0.2, 0.9, 0.7, 0.99]),
        "physical_consistency": np.asarray([0.2, 0.9, 0.7, 0.99]),
        "history_reliability": np.asarray([0.2, 0.9, 0.7, 0.99]),
        "message_authentic": np.asarray([True, True, True, False]),
    }
    result = predict_sensor_trust_policy(features, policy)

    assert result["heuristic_trust_score"].shape == (4,)
    assert result["calibrated_trust_probability"].shape == (4,)
    assert result["trusted"].shape == (4,)
    assert result["hard_veto"].tolist() == [False, False, False, True]
    assert result["calibrated_trust_probability"][3] == 0.0
    assert not bool(result["trusted"][3])
    assert result["calibrated_trust_probability"][1] >= result[
        "calibrated_trust_probability"
    ][0]


def test_policy_serialization_names_the_label_contract_and_probability_scope() -> None:
    policy, _ = _fit()
    data = policy.to_dict()

    assert data["method"] == "group_disjoint_youden_weights_platt_scaling"
    assert data["label_contract"]["1"].startswith("trusted observation")
    assert data["sample_counts"]["holdout"] == policy.n_holdout
    assert data["independent_group_counts"]["holdout"] == policy.n_holdout_groups
    assert data["operating_metrics"]["false_accept_rate"] <= policy.max_false_accept_rate
    assert data["calibration_prevalence"] == policy.calibration_prevalence
    assert data["holdout_metrics"]["brier_score"] == dict(policy.holdout_metrics)[
        "brier_score"
    ]
    assert "not proof" in data["probability_scope"]


def test_holdout_labels_cannot_change_fitted_weights_platt_or_threshold() -> None:
    policy, splits = _fit()
    arguments = {}
    for name in ("weight_fit", "calibration", "operating", "holdout"):
        features, labels, groups = splits[name]
        arguments[f"{name}_features"] = features
        arguments[f"{name}_labels"] = labels.copy()
        arguments[f"{name}_group_ids"] = groups
    holdout_features = splits["holdout"][0]
    authentic = holdout_features["message_authentic"]
    arguments["holdout_labels"][authentic] = (
        1 - arguments["holdout_labels"][authentic]
    )

    alternative = fit_calibrated_sensor_trust_policy(
        **arguments,
        max_false_accept_rate=0.0,
        min_trusted_recall=0.80,
    )

    assert alternative.feature_weights == pytest.approx(policy.feature_weights)
    assert alternative.platt_intercept == pytest.approx(policy.platt_intercept)
    assert alternative.platt_slope == pytest.approx(policy.platt_slope)
    assert alternative.acceptance_threshold == pytest.approx(policy.acceptance_threshold)
    assert alternative.holdout_metrics != policy.holdout_metrics


def test_calibration_rejects_sensor_group_overlap_between_splits() -> None:
    splits = {
        "weight_fit": _split("weight"),
        "calibration": _split("calibration"),
        "operating": _split("operating"),
        "holdout": _split("holdout"),
    }
    args = {}
    for name, (features, labels, groups) in splits.items():
        args[f"{name}_features"] = features
        args[f"{name}_labels"] = labels
        args[f"{name}_group_ids"] = groups.copy()
    args["calibration_group_ids"][0] = args["weight_fit_group_ids"][0]

    with pytest.raises(ValueError, match="group leakage"):
        fit_calibrated_sensor_trust_policy(**args)


def test_authentication_failure_must_be_labelled_untrusted() -> None:
    splits = {
        "weight_fit": _split("weight"),
        "calibration": _split("calibration"),
        "operating": _split("operating"),
        "holdout": _split("holdout"),
    }
    args = {}
    for name, (features, labels, groups) in splits.items():
        args[f"{name}_features"] = features
        args[f"{name}_labels"] = labels.copy()
        args[f"{name}_group_ids"] = groups
    args["weight_fit_labels"][0] = 1

    with pytest.raises(ValueError, match="authentication failures must be labelled untrusted"):
        fit_calibrated_sensor_trust_policy(**args)


def test_infeasible_operating_constraints_fail_closed() -> None:
    def constant_split(prefix: str):
        labels = np.asarray([0, 0, 1, 1] * 2, dtype=np.int8)
        return (
            {
                **{name: np.full(8, 0.5) for name in _FEATURES},
                "message_authentic": np.ones(8, dtype=bool),
            },
            labels,
            np.repeat([f"{prefix}-a", f"{prefix}-b"], 4),
        )

    splits = {name: constant_split(name) for name in (
        "weight_fit", "calibration", "operating", "holdout"
    )}
    args = {}
    for name, (features, labels, groups) in splits.items():
        args[f"{name}_features"] = features
        args[f"{name}_labels"] = labels
        args[f"{name}_group_ids"] = groups
    with pytest.raises(ValueError, match="no operating threshold satisfies"):
        fit_calibrated_sensor_trust_policy(
            **args,
            max_false_accept_rate=0.0,
            min_trusted_recall=0.8,
        )


@pytest.mark.parametrize(
    ("feature_name", "bad_values"),
    [
        ("freshness", [0.1, float("nan")]),
        ("signal_quality", [0.1, 1.1]),
        ("physical_consistency", [0.1, -0.1]),
    ],
)
def test_prediction_rejects_invalid_component_values(feature_name, bad_values) -> None:
    policy, _ = _fit()
    features = {
        "freshness": np.asarray([0.2, 0.9]),
        "signal_quality": np.asarray([0.2, 0.9]),
        "physical_consistency": np.asarray([0.2, 0.9]),
        "history_reliability": np.asarray([0.2, 0.9]),
        "message_authentic": np.asarray([True, True]),
    }
    features[feature_name] = np.asarray(bad_values, dtype=float)
    with pytest.raises(ValueError, match="finite and in \\[0, 1\\]"):
        predict_sensor_trust_policy(features, policy)


def test_invalid_split_constraints_and_feature_schema_are_rejected() -> None:
    policy, _ = _fit()
    with pytest.raises(ValueError, match="finite number in"):
        _fit(max_false_accept_rate=1.5)
    features = {
        "freshness": np.asarray([0.5]),
        "signal_quality": np.asarray([0.5]),
        "physical_consistency": np.asarray([0.5]),
        "history_reliability": np.asarray([0.5]),
        "message_authentic": np.asarray([True]),
        "unexpected": np.asarray([0]),
    }
    with pytest.raises(ValueError, match="prediction features must contain exactly"):
        predict_sensor_trust_policy(features, policy)

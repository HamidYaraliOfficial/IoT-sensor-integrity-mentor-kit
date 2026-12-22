"""Group-disjoint calibration for the heuristic IoT sensor trust indicator.

The fitted policy is a probability model for an explicitly defined binary
label (trusted observation vs. untrusted observation). It is not a guarantee
of physical correctness. Authentication failure remains a non-overridable
hard veto throughout fitting and prediction.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite, log
from typing import Any

import numpy as np

_FEATURE_NAMES = (
    "freshness",
    "signal_quality",
    "physical_consistency",
    "history_reliability",
)
_REQUIRED_FEATURES = frozenset((*_FEATURE_NAMES, "message_authentic"))
_POLICY_SCHEMA_VERSION = 1
_POLICY_METHOD = "group_disjoint_youden_weights_platt_scaling"
_LABEL_CONTRACT = {
    "1": "trusted observation under the approved labeling protocol",
    "0": "untrusted, compromised, invalid, or out-of-spec observation",
}
_PROBABILITY_SCOPE = (
    "calibrated estimate of the supplied trusted/untrusted label only; "
    "not proof of physical correctness or sensor authenticity"
)
_OPERATING_METRIC_NAMES = frozenset({
    "accuracy", "precision", "trusted_recall", "false_accept_rate",
    "specificity", "balanced_accuracy", "f1",
})
_HOLDOUT_METRIC_NAMES = frozenset({
    "sample_count", "accuracy", "precision", "trusted_recall",
    "false_accept_rate", "specificity", "balanced_accuracy", "f1",
    "brier_score", "log_loss", "expected_calibration_error",
    "maximum_calibration_error", "calibration_prevalence_brier_baseline",
    "mean_predicted_trust_probability", "observed_trusted_rate",
})


def _policy_number(
    value: Any,
    name: str,
    *,
    minimum: float,
    maximum: float,
    minimum_exclusive: bool = False,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite JSON number")
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a finite JSON number") from exc
    if not isfinite(number):
        raise ValueError(f"{name} must be a finite JSON number")
    lower_ok = number > minimum if minimum_exclusive else number >= minimum
    if not lower_ok or number > maximum:
        left = "(" if minimum_exclusive else "["
        raise ValueError(
            f"{name} must lie in {left}{minimum}, {maximum}] and be finite"
        )
    return number


def _policy_count(value: Any, name: str, *, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _policy_metric_map(
    value: Any,
    expected_names: frozenset[str],
    name: str,
    *,
    non_negative: frozenset[str] = frozenset(),
) -> tuple[tuple[str, float], ...]:
    if not isinstance(value, Mapping) or set(value) != expected_names:
        raise ValueError(f"{name} must contain exactly {sorted(expected_names)}")
    normalized: list[tuple[str, float]] = []
    for key in sorted(expected_names):
        if key in non_negative:
            number = _policy_number(
                value[key], f"{name}.{key}", minimum=0.0, maximum=1e12
            )
        else:
            number = _policy_number(
                value[key], f"{name}.{key}", minimum=0.0, maximum=1.0
            )
        normalized.append((key, number))
    return tuple(normalized)


@dataclass(frozen=True)
class CalibratedSensorTrustPolicy:
    """Frozen feature weights, Platt mapping, and acceptance operating point."""

    feature_names: tuple[str, ...]
    feature_weights: tuple[float, ...]
    feature_youden_j: tuple[float, ...]
    feature_thresholds: tuple[float, ...]
    authenticity_weight: float
    platt_intercept: float
    platt_slope: float
    acceptance_threshold: float
    max_false_accept_rate: float
    min_trusted_recall: float
    n_weight_fit: int
    n_calibration: int
    n_operating: int
    n_holdout: int
    n_weight_fit_groups: int
    n_calibration_groups: int
    n_operating_groups: int
    n_holdout_groups: int
    calibration_prevalence: float
    operating_metrics: tuple[tuple[str, float], ...]
    uniform_weight_fallback: bool
    holdout_metrics: tuple[tuple[str, float], ...]
    reliability_bins: tuple[tuple[int, float, float], ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe policy and holdout evaluation summary."""
        return {
            "schema_version": _POLICY_SCHEMA_VERSION,
            "method": _POLICY_METHOD,
            "label_contract": {
                "1": "trusted observation under the approved labeling protocol",
                "0": "untrusted, compromised, invalid, or out-of-spec observation",
            },
            "feature_names": list(self.feature_names),
            "feature_weights": list(self.feature_weights),
            "feature_youden_j": list(self.feature_youden_j),
            "feature_thresholds": list(self.feature_thresholds),
            "authenticity_weight": self.authenticity_weight,
            "platt_intercept": self.platt_intercept,
            "platt_slope": self.platt_slope,
            "acceptance_threshold": self.acceptance_threshold,
            "decision_rule": "calibrated_trust_probability > acceptance_threshold",
            "max_false_accept_rate": self.max_false_accept_rate,
            "min_trusted_recall": self.min_trusted_recall,
            "sample_counts": {
                "weight_fit": self.n_weight_fit,
                "calibration": self.n_calibration,
                "operating": self.n_operating,
                "holdout": self.n_holdout,
            },
            "independent_group_counts": {
                "weight_fit": self.n_weight_fit_groups,
                "calibration": self.n_calibration_groups,
                "operating": self.n_operating_groups,
                "holdout": self.n_holdout_groups,
            },
            "calibration_prevalence": self.calibration_prevalence,
            "operating_metrics": dict(self.operating_metrics),
            "uniform_weight_fallback": self.uniform_weight_fallback,
            "holdout_metrics": dict(self.holdout_metrics),
            "reliability_bins": [
                {
                    "count": count,
                    "mean_predicted_probability": mean_probability,
                    "observed_trusted_rate": observed_rate,
                }
                for count, mean_probability, observed_rate in self.reliability_bins
            ],
            "probability_scope": _PROBABILITY_SCOPE,
        }

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "CalibratedSensorTrustPolicy":
        """Reconstruct a policy only from a complete, supported JSON schema."""
        if not isinstance(payload, Mapping):
            raise TypeError("policy payload must be a mapping")
        version = payload.get("schema_version")
        if (
            isinstance(version, bool)
            or not isinstance(version, int)
            or version != _POLICY_SCHEMA_VERSION
        ):
            raise ValueError("policy schema_version is unsupported")
        expected_fields = {
            "schema_version", "method", "label_contract", "feature_names",
            "feature_weights", "feature_youden_j", "feature_thresholds",
            "authenticity_weight", "platt_intercept", "platt_slope",
            "acceptance_threshold", "decision_rule", "max_false_accept_rate",
            "min_trusted_recall", "sample_counts", "independent_group_counts",
            "calibration_prevalence", "operating_metrics",
            "uniform_weight_fallback", "holdout_metrics", "reliability_bins",
            "probability_scope",
        }
        if set(payload) != expected_fields:
            raise ValueError("policy payload has missing or unsupported fields")
        if payload["method"] != _POLICY_METHOD:
            raise ValueError("policy method is unsupported")
        if payload["label_contract"] != _LABEL_CONTRACT:
            raise ValueError("policy label_contract is unsupported")
        if payload["decision_rule"] != (
            "calibrated_trust_probability > acceptance_threshold"
        ):
            raise ValueError("policy decision_rule is unsupported")
        if payload["probability_scope"] != _PROBABILITY_SCOPE:
            raise ValueError("policy probability_scope is unsupported")

        feature_names = payload["feature_names"]
        if not isinstance(feature_names, list) or tuple(feature_names) != _FEATURE_NAMES:
            raise ValueError("policy feature_names are unsupported")

        def numeric_list(name: str, *, minimum: float, maximum: float) -> tuple[float, ...]:
            values = payload[name]
            if not isinstance(values, list) or len(values) != len(_FEATURE_NAMES):
                raise ValueError(f"policy {name} must contain four numbers")
            return tuple(
                _policy_number(
                    item, f"{name}[{index}]", minimum=minimum, maximum=maximum
                )
                for index, item in enumerate(values)
            )

        weights = numeric_list("feature_weights", minimum=0.0, maximum=1.0)
        if not np.isclose(sum(weights), 1.0, rtol=0.0, atol=1e-9):
            raise ValueError("policy feature_weights must sum to one")
        utilities = numeric_list("feature_youden_j", minimum=0.0, maximum=1.0)
        thresholds = numeric_list("feature_thresholds", minimum=0.0, maximum=1.0)

        authenticity_weight = _policy_number(
            payload["authenticity_weight"],
            "authenticity_weight",
            minimum=0.25,
            maximum=0.25,
        )
        intercept = _policy_number(
            payload["platt_intercept"], "platt_intercept", minimum=-40.0, maximum=40.0
        )
        slope = _policy_number(
            payload["platt_slope"], "platt_slope", minimum=0.0, maximum=100.0
        )
        acceptance_threshold = _policy_number(
            payload["acceptance_threshold"],
            "acceptance_threshold",
            minimum=0.0,
            maximum=1.0,
        )
        maximum_false_accept = _policy_number(
            payload["max_false_accept_rate"],
            "max_false_accept_rate",
            minimum=0.0,
            maximum=1.0,
        )
        minimum_recall = _policy_number(
            payload["min_trusted_recall"],
            "min_trusted_recall",
            minimum=0.0,
            maximum=1.0,
        )
        calibration_prevalence = _policy_number(
            payload["calibration_prevalence"],
            "calibration_prevalence",
            minimum=0.0,
            maximum=1.0,
            minimum_exclusive=True,
        )

        count_names = {"weight_fit", "calibration", "operating", "holdout"}
        raw_counts = payload["sample_counts"]
        raw_groups = payload["independent_group_counts"]
        if not isinstance(raw_counts, Mapping) or set(raw_counts) != count_names:
            raise ValueError("policy sample_counts are incomplete or unsupported")
        if not isinstance(raw_groups, Mapping) or set(raw_groups) != count_names:
            raise ValueError("policy independent_group_counts are incomplete or unsupported")
        counts = {
            name: _policy_count(raw_counts[name], f"sample_counts.{name}", minimum=8)
            for name in sorted(count_names)
        }
        groups = {
            name: _policy_count(
                raw_groups[name], f"independent_group_counts.{name}", minimum=2
            )
            for name in sorted(count_names)
        }
        if any(groups[name] > counts[name] for name in count_names):
            raise ValueError("policy independent group counts exceed sample counts")

        operating_metrics = _policy_metric_map(
            payload["operating_metrics"],
            _OPERATING_METRIC_NAMES,
            "operating_metrics",
        )
        operating = dict(operating_metrics)
        if operating["false_accept_rate"] > maximum_false_accept + 1e-12:
            raise ValueError("policy operating false_accept_rate violates its constraint")
        if operating["trusted_recall"] < minimum_recall - 1e-12:
            raise ValueError("policy operating trusted_recall violates its constraint")

        holdout_metrics = _policy_metric_map(
            payload["holdout_metrics"],
            _HOLDOUT_METRIC_NAMES,
            "holdout_metrics",
            non_negative=frozenset({"sample_count", "log_loss"}),
        )
        holdout = dict(holdout_metrics)
        if holdout["sample_count"] != counts["holdout"]:
            raise ValueError("policy holdout sample_count differs from sample_counts")
        if holdout["log_loss"] > 1e12:
            raise ValueError("policy holdout log_loss is outside the supported range")

        raw_bins = payload["reliability_bins"]
        if not isinstance(raw_bins, list) or not 2 <= len(raw_bins) <= 100:
            raise ValueError("policy reliability_bins must contain between 2 and 100 bins")
        bins: list[tuple[int, float, float]] = []
        for index, item in enumerate(raw_bins):
            if not isinstance(item, Mapping) or set(item) != {
                "count", "mean_predicted_probability", "observed_trusted_rate"
            }:
                raise ValueError(f"policy reliability_bins[{index}] has unsupported fields")
            count = _policy_count(item["count"], f"reliability_bins[{index}].count", minimum=0)
            mean_probability = _policy_number(
                item["mean_predicted_probability"],
                f"reliability_bins[{index}].mean_predicted_probability",
                minimum=0.0,
                maximum=1.0,
            )
            observed_rate = _policy_number(
                item["observed_trusted_rate"],
                f"reliability_bins[{index}].observed_trusted_rate",
                minimum=0.0,
                maximum=1.0,
            )
            if count == 0 and (mean_probability != 0.0 or observed_rate != 0.0):
                raise ValueError("empty reliability bins must have zero means")
            bins.append((count, mean_probability, observed_rate))
        if sum(item[0] for item in bins) != counts["holdout"]:
            raise ValueError("policy reliability bin counts do not match holdout size")

        fallback = payload["uniform_weight_fallback"]
        if not isinstance(fallback, bool):
            raise ValueError("policy uniform_weight_fallback must be boolean")

        return cls(
            feature_names=_FEATURE_NAMES,
            feature_weights=weights,
            feature_youden_j=utilities,
            feature_thresholds=thresholds,
            authenticity_weight=authenticity_weight,
            platt_intercept=intercept,
            platt_slope=slope,
            acceptance_threshold=acceptance_threshold,
            max_false_accept_rate=maximum_false_accept,
            min_trusted_recall=minimum_recall,
            n_weight_fit=counts["weight_fit"],
            n_calibration=counts["calibration"],
            n_operating=counts["operating"],
            n_holdout=counts["holdout"],
            n_weight_fit_groups=groups["weight_fit"],
            n_calibration_groups=groups["calibration"],
            n_operating_groups=groups["operating"],
            n_holdout_groups=groups["holdout"],
            calibration_prevalence=calibration_prevalence,
            operating_metrics=operating_metrics,
            uniform_weight_fallback=fallback,
            holdout_metrics=holdout_metrics,
            reliability_bins=tuple(bins),
        )


def _validate_binary_labels(labels: Any, n_samples: int, name: str) -> np.ndarray:
    values = np.asarray(labels)
    if values.ndim != 1 or values.size != n_samples:
        raise ValueError(f"{name} must be one-dimensional and aligned with features")
    if values.dtype.kind == "b":
        raise ValueError(f"{name} must contain integer labels 0/1, not booleans")
    try:
        integer = values.astype(int)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must contain binary integer labels 0/1") from exc
    if not np.equal(values, integer).all() or not np.isin(integer, [0, 1]).all():
        raise ValueError(f"{name} must contain binary integer labels 0/1")
    if np.unique(integer).size != 2:
        raise ValueError(f"{name} must contain both trusted and untrusted classes")
    return integer.astype(np.int8, copy=False)


def _validate_group_ids(group_ids: Any, n_samples: int, name: str) -> tuple[str, ...]:
    values = np.asarray(group_ids)
    if values.ndim != 1 or values.size != n_samples:
        raise ValueError(f"{name} must be one-dimensional and aligned with features")
    normalized: list[str] = []
    for value in values.tolist():
        if not isinstance(value, (str, int, np.integer)) or isinstance(value, bool):
            raise ValueError(f"{name} must contain non-empty string or integer identifiers")
        text = str(value).strip()
        if not text:
            raise ValueError(f"{name} must contain non-empty identifiers")
        normalized.append(text)
    if len(set(normalized)) < 2:
        raise ValueError(f"{name} must contain at least two independent groups")
    return tuple(normalized)


def _validate_features(
    features: Mapping[str, Any],
    labels: Any,
    group_ids: Any,
    split_name: str,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[str, ...]]:
    if not isinstance(features, Mapping) or set(features) != _REQUIRED_FEATURES:
        missing = sorted(_REQUIRED_FEATURES - set(features)) if isinstance(features, Mapping) else []
        extra = sorted(set(features) - _REQUIRED_FEATURES) if isinstance(features, Mapping) else []
        raise ValueError(
            f"{split_name} features must contain exactly "
            f"{sorted(_REQUIRED_FEATURES)}; missing={missing}, extra={extra}"
        )

    columns: list[np.ndarray] = []
    expected_size: int | None = None
    for name in _FEATURE_NAMES:
        values = np.asarray(features[name], dtype=float)
        if values.ndim != 1 or values.size == 0:
            raise ValueError(f"{split_name} {name} must be a non-empty 1D array")
        if expected_size is None:
            expected_size = int(values.size)
        elif values.size != expected_size:
            raise ValueError(f"{split_name} feature arrays must have equal lengths")
        if not np.isfinite(values).all() or (values < 0.0).any() or (values > 1.0).any():
            raise ValueError(f"{split_name} {name} values must be finite and in [0, 1]")
        columns.append(values)

    authenticity = np.asarray(features["message_authentic"])
    if (
        authenticity.ndim != 1
        or authenticity.size != expected_size
        or authenticity.dtype.kind != "b"
    ):
        raise ValueError(f"{split_name} message_authentic must be an aligned boolean array")

    matrix = np.column_stack(columns)
    y = _validate_binary_labels(labels, int(expected_size), f"{split_name} labels")
    if len(y) < 8 or int(np.sum(y == 0)) < 2 or int(np.sum(y == 1)) < 2:
        raise ValueError(f"{split_name} requires at least eight samples and two per class")
    groups = _validate_group_ids(group_ids, int(expected_size), f"{split_name} group_ids")
    hard_veto = ~authenticity
    if np.any(y[hard_veto] != 0):
        raise ValueError(
            f"{split_name} authentication failures must be labelled untrusted (0)"
        )
    return matrix, authenticity, y, groups


def _validate_rate(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    converted = float(value)
    if not isfinite(converted) or not 0.0 <= converted <= 1.0:
        raise ValueError(f"{name} must be a finite number in [0, 1]")
    return converted


def _binary_rates(labels: np.ndarray, accepted: np.ndarray) -> dict[str, float]:
    positive = labels == 1
    negative = labels == 0
    tp = int(np.sum(positive & accepted))
    fp = int(np.sum(negative & accepted))
    fn = int(np.sum(positive & ~accepted))
    tn = int(np.sum(negative & ~accepted))
    recall = tp / (tp + fn) if tp + fn else 0.0
    false_accept_rate = fp / (fp + tn) if fp + tn else 0.0
    precision = tp / (tp + fp) if tp + fp else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    return {
        "accuracy": float((tp + tn) / len(labels)),
        "precision": float(precision),
        "trusted_recall": float(recall),
        "false_accept_rate": float(false_accept_rate),
        "specificity": float(specificity),
        "balanced_accuracy": float(0.5 * (recall + specificity)),
        "f1": float(
            2.0 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        ),
    }


def _component_operating_point(
    values: np.ndarray, labels: np.ndarray
) -> tuple[float, float]:
    """Return max Youden J and the most conservative tied feature threshold."""
    candidates = np.unique(np.concatenate(([0.0], values, [1.0])))
    best: tuple[float, float] | None = None
    for threshold in candidates:
        accepted = values >= float(threshold)
        rates = _binary_rates(labels, accepted)
        youden_j = rates["trusted_recall"] - rates["false_accept_rate"]
        item = (float(max(0.0, youden_j)), float(threshold))
        if best is None or item > best:
            best = item
    assert best is not None
    return best


def _stable_sigmoid(values: np.ndarray) -> np.ndarray:
    output = np.empty_like(values, dtype=float)
    positive = values >= 0.0
    output[positive] = 1.0 / (1.0 + np.exp(-values[positive]))
    exp_values = np.exp(values[~positive])
    output[~positive] = exp_values / (1.0 + exp_values)
    return output


def _fit_platt(
    scores: np.ndarray,
    labels: np.ndarray,
    *,
    ridge: float,
) -> tuple[float, float]:
    """Fit monotone one-dimensional logistic calibration by damped Newton steps."""
    if np.unique(labels).size != 2:
        raise ValueError("calibration split must contain both trusted and untrusted classes")
    design = np.column_stack((np.ones(len(scores), dtype=float), scores))
    prevalence = float(np.mean(labels))
    intercept = log(prevalence / (1.0 - prevalence))
    beta = np.asarray([intercept, 0.0], dtype=float)

    def loss(parameters: np.ndarray) -> float:
        linear = design @ parameters
        return float(
            np.mean(np.logaddexp(0.0, linear) - labels * linear)
            + 0.5 * ridge * parameters[1] ** 2
        )

    current_loss = loss(beta)
    for _ in range(100):
        probabilities = _stable_sigmoid(design @ beta)
        gradient = design.T @ (probabilities - labels) / len(labels)
        gradient[1] += ridge * beta[1]
        curvature = probabilities * (1.0 - probabilities)
        hessian = (design.T * curvature) @ design / len(labels)
        hessian[1, 1] += ridge
        try:
            step = np.linalg.solve(hessian, gradient)
        except np.linalg.LinAlgError:
            break
        if float(np.linalg.norm(step, ord=2)) <= 1e-9:
            break

        accepted_step = False
        scale = 1.0
        for _ in range(30):
            candidate = beta - scale * step
            candidate[1] = max(0.0, min(float(candidate[1]), 100.0))
            candidate[0] = max(-40.0, min(float(candidate[0]), 40.0))
            candidate_loss = loss(candidate)
            if candidate_loss <= current_loss + 1e-12:
                beta = candidate
                current_loss = candidate_loss
                accepted_step = True
                break
            scale *= 0.5
        if not accepted_step or scale * float(np.linalg.norm(step, ord=2)) <= 1e-9:
            break

    if not np.isfinite(beta).all():
        raise RuntimeError("Platt calibration failed to produce finite parameters")
    return float(beta[0]), float(beta[1])


def _reliability_metrics(
    labels: np.ndarray,
    probabilities: np.ndarray,
    *,
    n_bins: int,
    baseline_probability: float,
) -> tuple[dict[str, float], tuple[tuple[int, float, float], ...]]:
    clipped = np.clip(probabilities, 1e-12, 1.0 - 1e-12)
    brier = float(np.mean((probabilities - labels) ** 2))
    log_loss = float(-np.mean(labels * np.log(clipped) + (1 - labels) * np.log(1.0 - clipped)))
    indices = np.minimum((probabilities * n_bins).astype(int), n_bins - 1)
    bins: list[tuple[int, float, float]] = []
    ece = 0.0
    maximum_error = 0.0
    for bin_index in range(n_bins):
        selected = indices == bin_index
        count = int(np.sum(selected))
        if not count:
            bins.append((0, 0.0, 0.0))
            continue
        mean_probability = float(np.mean(probabilities[selected]))
        observed_rate = float(np.mean(labels[selected]))
        error = abs(mean_probability - observed_rate)
        ece += count / len(labels) * error
        maximum_error = max(maximum_error, error)
        bins.append((count, mean_probability, observed_rate))
    if not isfinite(baseline_probability) or not 0.0 <= baseline_probability <= 1.0:
        raise ValueError("baseline_probability must be finite and in [0, 1]")
    baseline_brier = float(np.mean((baseline_probability - labels) ** 2))
    prevalence = float(np.mean(labels))
    return (
        {
            "brier_score": brier,
            "log_loss": log_loss,
            "expected_calibration_error": float(ece),
            "maximum_calibration_error": float(maximum_error),
            "calibration_prevalence_brier_baseline": baseline_brier,
            "mean_predicted_trust_probability": float(np.mean(probabilities)),
            "observed_trusted_rate": prevalence,
        },
        tuple(bins),
    )


def _scores(matrix: np.ndarray, authenticity: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Combine four non-authentication components; authentication remains a veto."""
    result = 0.25 + 0.75 * (matrix @ weights)
    result = np.where(authenticity, result, 0.0)
    return np.clip(result, 0.0, 1.0)


def _apply_platt(
    scores: np.ndarray,
    authenticity: np.ndarray,
    intercept: float,
    slope: float,
) -> np.ndarray:
    probabilities = _stable_sigmoid(intercept + slope * scores)
    return np.where(authenticity, probabilities, 0.0)


def _check_disjoint_groups(
    split_groups: Sequence[tuple[str, ...]],
    split_names: Sequence[str],
) -> None:
    seen: dict[str, str] = {}
    for split_name, groups in zip(split_names, split_groups, strict=True):
        for group in set(groups):
            previous = seen.get(group)
            if previous is not None:
                raise ValueError(
                    f"group leakage: {group!r} appears in both {previous} and {split_name}"
                )
            seen[group] = split_name


def fit_calibrated_sensor_trust_policy(
    *,
    weight_fit_features: Mapping[str, Any],
    weight_fit_labels: Sequence[int] | np.ndarray,
    weight_fit_group_ids: Sequence[str] | np.ndarray,
    calibration_features: Mapping[str, Any],
    calibration_labels: Sequence[int] | np.ndarray,
    calibration_group_ids: Sequence[str] | np.ndarray,
    operating_features: Mapping[str, Any],
    operating_labels: Sequence[int] | np.ndarray,
    operating_group_ids: Sequence[str] | np.ndarray,
    holdout_features: Mapping[str, Any],
    holdout_labels: Sequence[int] | np.ndarray,
    holdout_group_ids: Sequence[str] | np.ndarray,
    max_false_accept_rate: float = 0.05,
    min_trusted_recall: float = 0.80,
    n_reliability_bins: int = 10,
    platt_ridge: float = 1e-4,
) -> CalibratedSensorTrustPolicy:
    """Fit and evaluate a group-disjoint trust policy without label leakage.

    Split contract:
      * weight_fit: selects component weights and diagnostic thresholds only;
      * calibration: fits the Platt probability mapping only;
      * operating: chooses the acceptance threshold under FPR/recall constraints;
      * holdout: is used once for final reliability/decision metrics only.

    Labels use 1 for a trusted observation under the approved labeling protocol
    and 0 for an untrusted, compromised, invalid, or out-of-spec observation.
    Group identifiers (for example sensor/session IDs) must be disjoint across
    all four splits. Authentication failures are always label 0 and remain
    rejected regardless of the calibrated probability or selected threshold.
    """
    maximum_false_accept = _validate_rate(max_false_accept_rate, "max_false_accept_rate")
    minimum_recall = _validate_rate(min_trusted_recall, "min_trusted_recall")
    if (
        isinstance(n_reliability_bins, bool)
        or not isinstance(n_reliability_bins, int)
        or not 2 <= n_reliability_bins <= 100
    ):
        raise ValueError("n_reliability_bins must be an integer between 2 and 100")
    if (
        isinstance(platt_ridge, bool)
        or not isinstance(platt_ridge, (int, float))
        or not isfinite(platt_ridge)
        or platt_ridge < 0.0
    ):
        raise ValueError("platt_ridge must be finite and non-negative")

    weight_matrix, weight_auth, weight_y, weight_groups = _validate_features(
        weight_fit_features, weight_fit_labels, weight_fit_group_ids, "weight_fit"
    )
    calibration_matrix, calibration_auth, calibration_y, calibration_groups = _validate_features(
        calibration_features, calibration_labels, calibration_group_ids, "calibration"
    )
    operating_matrix, operating_auth, operating_y, operating_groups = _validate_features(
        operating_features, operating_labels, operating_group_ids, "operating"
    )
    holdout_matrix, holdout_auth, holdout_y, holdout_groups = _validate_features(
        holdout_features, holdout_labels, holdout_group_ids, "holdout"
    )
    _check_disjoint_groups(
        (weight_groups, calibration_groups, operating_groups, holdout_groups),
        ("weight_fit", "calibration", "operating", "holdout"),
    )

    eligible_weight = weight_auth
    eligible_calibration = calibration_auth
    if any(
        int(np.sum(labels[mask] == class_id)) < 2
        for labels, mask in (
            (weight_y, eligible_weight),
            (calibration_y, eligible_calibration),
        )
        for class_id in (0, 1)
    ):
        raise ValueError(
            "weight_fit and calibration each require at least two examples of both "
            "classes among authenticated observations"
        )

    feature_utilities: list[float] = []
    feature_thresholds: list[float] = []
    for column in range(len(_FEATURE_NAMES)):
        utility, threshold = _component_operating_point(
            weight_matrix[eligible_weight, column],
            weight_y[eligible_weight],
        )
        feature_utilities.append(utility)
        feature_thresholds.append(threshold)

    total_utility = float(sum(feature_utilities))
    uniform_fallback = total_utility <= 1e-12
    if uniform_fallback:
        feature_weights = np.full(len(_FEATURE_NAMES), 1.0 / len(_FEATURE_NAMES))
    else:
        feature_weights = np.asarray(feature_utilities, dtype=float) / total_utility

    calibration_scores = _scores(calibration_matrix, calibration_auth, feature_weights)
    operating_scores = _scores(operating_matrix, operating_auth, feature_weights)
    holdout_scores = _scores(holdout_matrix, holdout_auth, feature_weights)

    intercept, slope = _fit_platt(
        calibration_scores[eligible_calibration],
        calibration_y[eligible_calibration],
        ridge=float(platt_ridge),
    )
    operating_probabilities = _apply_platt(
        operating_scores, operating_auth, intercept, slope
    )
    holdout_probabilities = _apply_platt(
        holdout_scores, holdout_auth, intercept, slope
    )

    candidates = np.unique(np.concatenate(([0.0, 1.0], operating_probabilities)))
    feasible: list[tuple[tuple[float, ...], float, dict[str, float]]] = []
    for threshold in candidates:
        accepted = operating_probabilities > float(threshold)
        rates = _binary_rates(operating_y, accepted)
        if rates["false_accept_rate"] > maximum_false_accept:
            continue
        if rates["trusted_recall"] < minimum_recall:
            continue
        key = (
            rates["balanced_accuracy"],
            rates["f1"],
            rates["trusted_recall"],
            -rates["false_accept_rate"],
            float(threshold),
        )
        feasible.append((key, float(threshold), rates))
    if not feasible:
        raise ValueError(
            "no operating threshold satisfies max_false_accept_rate and min_trusted_recall"
        )
    _best_key, threshold, selected_operating_metrics = max(
        feasible, key=lambda item: item[0]
    )
    calibration_prevalence = float(np.mean(calibration_y))

    holdout_accepted = (holdout_probabilities > threshold) & holdout_auth
    decision_metrics = _binary_rates(holdout_y, holdout_accepted)
    reliability, bins = _reliability_metrics(
        holdout_y,
        holdout_probabilities,
        n_bins=n_reliability_bins,
        baseline_probability=calibration_prevalence,
    )
    holdout_metrics = {
        "sample_count": float(len(holdout_y)),
        **decision_metrics,
        **reliability,
    }

    return CalibratedSensorTrustPolicy(
        feature_names=_FEATURE_NAMES,
        feature_weights=tuple(float(value) for value in feature_weights),
        feature_youden_j=tuple(float(value) for value in feature_utilities),
        feature_thresholds=tuple(float(value) for value in feature_thresholds),
        authenticity_weight=0.25,
        platt_intercept=intercept,
        platt_slope=slope,
        acceptance_threshold=threshold,
        max_false_accept_rate=maximum_false_accept,
        min_trusted_recall=minimum_recall,
        n_weight_fit=int(len(weight_y)),
        n_calibration=int(len(calibration_y)),
        n_operating=int(len(operating_y)),
        n_holdout=int(len(holdout_y)),
        n_weight_fit_groups=len(set(weight_groups)),
        n_calibration_groups=len(set(calibration_groups)),
        n_operating_groups=len(set(operating_groups)),
        n_holdout_groups=len(set(holdout_groups)),
        calibration_prevalence=calibration_prevalence,
        operating_metrics=tuple(
            (key, float(value))
            for key, value in sorted(selected_operating_metrics.items())
        ),
        uniform_weight_fallback=uniform_fallback,
        holdout_metrics=tuple(
            (key, float(value)) for key, value in sorted(holdout_metrics.items())
        ),
        reliability_bins=bins,
    )


def predict_sensor_trust_policy(
    features: Mapping[str, Any],
    policy: CalibratedSensorTrustPolicy,
) -> dict[str, Any]:
    """Predict calibrated trusted-label probabilities without accepting labels."""
    if not isinstance(policy, CalibratedSensorTrustPolicy):
        raise TypeError("policy must be a CalibratedSensorTrustPolicy")
    matrix, authenticity, _unused_labels, _unused_groups = _validate_prediction_features(features)
    weights = np.asarray(policy.feature_weights, dtype=float)
    if (
        len(policy.feature_names) != len(_FEATURE_NAMES)
        or tuple(policy.feature_names) != _FEATURE_NAMES
        or weights.shape != (len(_FEATURE_NAMES),)
        or not np.isfinite(weights).all()
        or (weights < 0.0).any()
        or not np.isclose(weights.sum(), 1.0)
    ):
        raise ValueError("policy feature weights or names are invalid")
    if (
        not isfinite(policy.platt_intercept)
        or not isfinite(policy.platt_slope)
        or policy.platt_slope < 0.0
        or not isfinite(policy.acceptance_threshold)
        or not 0.0 <= policy.acceptance_threshold <= 1.0
    ):
        raise ValueError("policy Platt parameters or acceptance threshold are invalid")

    heuristic_scores = _scores(matrix, authenticity, weights)
    probabilities = _apply_platt(
        heuristic_scores,
        authenticity,
        policy.platt_intercept,
        policy.platt_slope,
    )
    trusted = (probabilities > policy.acceptance_threshold) & authenticity
    return {
        "heuristic_trust_score": heuristic_scores,
        "calibrated_trust_probability": probabilities,
        "trusted": trusted,
        "hard_veto": ~authenticity,
        "acceptance_threshold": policy.acceptance_threshold,
        "decision_rule": "calibrated_trust_probability > acceptance_threshold",
        "uniform_weight_fallback": policy.uniform_weight_fallback,
    }


def _validate_prediction_features(
    features: Mapping[str, Any],
) -> tuple[np.ndarray, np.ndarray, None, None]:
    if not isinstance(features, Mapping) or set(features) != _REQUIRED_FEATURES:
        raise ValueError(
            f"prediction features must contain exactly {sorted(_REQUIRED_FEATURES)}"
        )
    columns: list[np.ndarray] = []
    expected_size: int | None = None
    for name in _FEATURE_NAMES:
        values = np.asarray(features[name], dtype=float)
        if values.ndim != 1 or values.size == 0:
            raise ValueError(f"prediction {name} must be a non-empty 1D array")
        if expected_size is None:
            expected_size = int(values.size)
        elif values.size != expected_size:
            raise ValueError("prediction feature arrays must have equal lengths")
        if not np.isfinite(values).all() or (values < 0.0).any() or (values > 1.0).any():
            raise ValueError(f"prediction {name} values must be finite and in [0, 1]")
        columns.append(values)
    authenticity = np.asarray(features["message_authentic"])
    if (
        authenticity.ndim != 1
        or authenticity.size != expected_size
        or authenticity.dtype.kind != "b"
    ):
        raise ValueError("prediction message_authentic must be an aligned boolean array")
    return np.column_stack(columns), authenticity, None, None

"""Label-aware drift monitoring for registered calibrated sensor-trust policies.

Online inference remains label-free. This monitor accepts independently
adjudicated labels only in a separate evaluation path and compares each
window's reliability/decision metrics with the policy's frozen Holdout
baseline. Alerts indicate calibration or operating-point degradation; they do
not prove an attack or physical sensor failure.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import isfinite
from typing import Any

import numpy as np

from iot_sensor_integrity.registry.trust_policy import (
    RegisteredSensorTrustPolicy,
    load_registered_sensor_trust_policy,
)
from iot_sensor_integrity.registry.model_registry import ModelArtifactRegistry


@dataclass(frozen=True)
class TrustCalibrationDriftConfig:
    """Conservative alert tolerances relative to the registered Holdout baseline."""

    min_window_samples: int = 30
    min_samples_per_class: int = 2
    n_reliability_bins: int = 10
    max_brier_degradation: float = 0.05
    max_log_loss_degradation: float = 0.10
    max_expected_calibration_error: float = 0.10
    max_false_accept_increase: float = 0.02
    max_trusted_recall_drop: float = 0.10

    def __post_init__(self) -> None:
        if (
            isinstance(self.min_window_samples, bool)
            or not isinstance(self.min_window_samples, int)
            or self.min_window_samples < 8
        ):
            raise ValueError("min_window_samples must be an integer >= 8")
        if (
            isinstance(self.min_samples_per_class, bool)
            or not isinstance(self.min_samples_per_class, int)
            or self.min_samples_per_class < 1
        ):
            raise ValueError("min_samples_per_class must be a positive integer")
        if (
            isinstance(self.n_reliability_bins, bool)
            or not isinstance(self.n_reliability_bins, int)
            or not 2 <= self.n_reliability_bins <= 100
        ):
            raise ValueError("n_reliability_bins must be an integer between 2 and 100")
        for field in (
            "max_brier_degradation",
            "max_log_loss_degradation",
            "max_expected_calibration_error",
            "max_false_accept_increase",
            "max_trusted_recall_drop",
        ):
            value = getattr(self, field)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0.0
                or (field != "max_log_loss_degradation" and value > 1.0)
            ):
                raise ValueError(f"{field} must be finite and within its supported range")


@dataclass(frozen=True)
class TrustCalibrationDriftReport:
    """Auditable calibration/operating metrics for one labelled time window."""

    model_name: str
    model_version: str
    policy_sha256: str
    dataset_fingerprint: str
    label_policy_fingerprint: str
    window_id: str
    observed_at: str
    sample_count: int
    trusted_label_count: int
    untrusted_label_count: int
    status: str
    baseline_metrics: tuple[tuple[str, float], ...]
    window_metrics: tuple[tuple[str, float], ...]
    metric_deltas: tuple[tuple[str, float], ...]
    alerts: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-safe monitoring record."""
        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "policy_sha256": self.policy_sha256,
            "dataset_fingerprint": self.dataset_fingerprint,
            "label_policy_fingerprint": self.label_policy_fingerprint,
            "window_id": self.window_id,
            "observed_at": self.observed_at,
            "sample_count": self.sample_count,
            "trusted_label_count": self.trusted_label_count,
            "untrusted_label_count": self.untrusted_label_count,
            "status": self.status,
            "baseline_metrics": dict(self.baseline_metrics),
            "window_metrics": dict(self.window_metrics),
            "metric_deltas": dict(self.metric_deltas),
            "alerts": list(self.alerts),
        }


class TrustCalibrationDriftMonitor:
    """Evaluate registered trust probabilities against a frozen Holdout baseline.

    Labels are accepted only by evaluate_window(); neither the policy loader nor
    online prediction receives labels. The registry identity is re-verified
    when the monitor is constructed from a registry. Each report carries the
    exact immutable policy and provenance fingerprints used for the evaluation.
    """

    _REQUIRED_BASELINE = frozenset({
        "brier_score",
        "log_loss",
        "expected_calibration_error",
        "false_accept_rate",
        "trusted_recall",
    })

    def __init__(
        self,
        registered_policy: RegisteredSensorTrustPolicy,
        *,
        config: TrustCalibrationDriftConfig | None = None,
    ) -> None:
        if not isinstance(registered_policy, RegisteredSensorTrustPolicy):
            raise TypeError("registered_policy must be a verified RegisteredSensorTrustPolicy")
        self.registered_policy = registered_policy
        self.config = config or TrustCalibrationDriftConfig()
        baseline = dict(registered_policy.policy.holdout_metrics)
        if not self._REQUIRED_BASELINE.issubset(baseline):
            raise ValueError("registered policy is missing required Holdout baseline metrics")
        for name in self._REQUIRED_BASELINE:
            value = baseline[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"registered policy baseline {name} must be numeric")
            if not isfinite(float(value)) or float(value) < 0.0:
                raise ValueError(f"registered policy baseline {name} must be finite and non-negative")
        self._baseline = {name: float(baseline[name]) for name in self._REQUIRED_BASELINE}

    @classmethod
    def from_registry(
        cls,
        registry: ModelArtifactRegistry,
        *,
        model_name: str,
        version: str,
        config: TrustCalibrationDriftConfig | None = None,
    ) -> TrustCalibrationDriftMonitor:
        """Load and byte-verify one immutable policy before monitoring windows."""
        registered = load_registered_sensor_trust_policy(
            registry,
            model_name=model_name,
            version=version,
        )
        return cls(registered, config=config)

    @staticmethod
    def _binary_metrics(labels: np.ndarray, accepted: np.ndarray) -> dict[str, float]:
        positive = labels == 1
        negative = labels == 0
        tp = int(np.sum(positive & accepted))
        fp = int(np.sum(negative & accepted))
        fn = int(np.sum(positive & ~accepted))
        tn = int(np.sum(negative & ~accepted))
        recall = tp / (tp + fn) if tp + fn else 0.0
        false_accept = fp / (fp + tn) if fp + tn else 0.0
        precision = tp / (tp + fp) if tp + fp else 0.0
        specificity = tn / (tn + fp) if tn + fp else 0.0
        f1 = (
            2.0 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        return {
            "accuracy": float((tp + tn) / len(labels)),
            "precision": float(precision),
            "trusted_recall": float(recall),
            "false_accept_rate": float(false_accept),
            "specificity": float(specificity),
            "balanced_accuracy": float(0.5 * (recall + specificity)),
            "f1": float(f1),
        }

    def _reliability_metrics(
        self,
        labels: np.ndarray,
        probabilities: np.ndarray,
    ) -> tuple[dict[str, float], tuple[dict[str, float | int], ...]]:
        bins = self.config.n_reliability_bins
        clipped = np.clip(probabilities, 1e-12, 1.0 - 1e-12)
        brier = float(np.mean((probabilities - labels) ** 2))
        log_loss = float(
            -np.mean(
                labels * np.log(clipped)
                + (1 - labels) * np.log(1.0 - clipped)
            )
        )
        bin_indices = np.minimum((probabilities * bins).astype(int), bins - 1)
        ece = 0.0
        mce = 0.0
        rows: list[dict[str, float | int]] = []
        for index in range(bins):
            selected = bin_indices == index
            count = int(np.sum(selected))
            if count == 0:
                rows.append({
                    "count": 0,
                    "mean_predicted_probability": 0.0,
                    "observed_trusted_rate": 0.0,
                })
                continue
            mean_probability = float(np.mean(probabilities[selected]))
            observed_rate = float(np.mean(labels[selected]))
            error = abs(mean_probability - observed_rate)
            ece += count / len(labels) * error
            mce = max(mce, error)
            rows.append({
                "count": count,
                "mean_predicted_probability": mean_probability,
                "observed_trusted_rate": observed_rate,
            })
        return (
            {
                "brier_score": brier,
                "log_loss": log_loss,
                "expected_calibration_error": float(ece),
                "maximum_calibration_error": float(mce),
                "mean_predicted_trust_probability": float(np.mean(probabilities)),
                "observed_trusted_rate": float(np.mean(labels)),
            },
            tuple(rows),
        )

    def evaluate_window(
        self,
        *,
        window_id: str,
        probabilities: Any,
        labels: Any,
        message_authentic: Any,
        observed_at: datetime | None = None,
    ) -> TrustCalibrationDriftReport:
        """Evaluate labelled probabilities after inference; never used for prediction."""
        if not isinstance(window_id, str) or not window_id.strip() or len(window_id) > 256:
            raise ValueError("window_id must contain 1-256 non-whitespace characters")
        probability_values = np.asarray(probabilities, dtype=float)
        label_values = np.asarray(labels)
        authentic_values = np.asarray(message_authentic)

        if (
            probability_values.ndim != 1
            or probability_values.size == 0
            or not np.isfinite(probability_values).all()
            or (probability_values < 0.0).any()
            or (probability_values > 1.0).any()
        ):
            raise ValueError("probabilities must be a non-empty finite 1D array in [0, 1]")
        if label_values.ndim != 1 or label_values.size != probability_values.size:
            raise ValueError("labels must be one-dimensional and aligned with probabilities")
        if label_values.dtype.kind == "b":
            raise ValueError("labels must be integer values 0/1, not booleans")
        try:
            integer_labels = label_values.astype(int)
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("labels must contain binary integer values 0/1") from exc
        if (
            not np.equal(label_values, integer_labels).all()
            or not np.isin(integer_labels, [0, 1]).all()
        ):
            raise ValueError("labels must contain binary integer values 0/1")
        if (
            authentic_values.ndim != 1
            or authentic_values.size != probability_values.size
            or authentic_values.dtype.kind != "b"
        ):
            raise ValueError("message_authentic must be an aligned boolean array")
        if np.any((~authentic_values) & (integer_labels != 0)):
            raise ValueError("authentication failures must be labelled untrusted (0)")
        if np.any((~authentic_values) & (probability_values != 0.0)):
            raise ValueError("authentication failures must have zero trust probability")

        timestamp = observed_at or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ValueError("observed_at must be a timezone-aware datetime")
        timestamp_text = timestamp.astimezone(timezone.utc).isoformat()

        trusted_count = int(np.sum(integer_labels == 1))
        untrusted_count = int(np.sum(integer_labels == 0))
        alerts: list[str] = []
        enough_samples = (
            len(integer_labels) >= self.config.min_window_samples
            and trusted_count >= self.config.min_samples_per_class
            and untrusted_count >= self.config.min_samples_per_class
        )
        if not enough_samples:
            alerts.append("insufficient_samples_or_class_support")
            return TrustCalibrationDriftReport(
                model_name=self.registered_policy.model_name,
                model_version=self.registered_policy.version,
                policy_sha256=self.registered_policy.sha256,
                dataset_fingerprint=self.registered_policy.dataset_fingerprint,
                label_policy_fingerprint=self.registered_policy.label_policy_fingerprint,
                window_id=window_id.strip(),
                observed_at=timestamp_text,
                sample_count=int(len(integer_labels)),
                trusted_label_count=trusted_count,
                untrusted_label_count=untrusted_count,
                status="insufficient_samples",
                baseline_metrics=tuple(sorted(self._baseline.items())),
                window_metrics=(),
                metric_deltas=(),
                alerts=tuple(alerts),
            )

        accepted = (
            (probability_values > self.registered_policy.policy.acceptance_threshold)
            & authentic_values
        )
        decision_metrics = self._binary_metrics(integer_labels, accepted)
        reliability_metrics, _bins = self._reliability_metrics(
            integer_labels.astype(np.int8, copy=False),
            probability_values,
        )
        window_metrics = {**decision_metrics, **reliability_metrics}
        deltas = {
            name: window_metrics[name] - self._baseline[name]
            for name in self._REQUIRED_BASELINE
        }

        if deltas["brier_score"] > self.config.max_brier_degradation:
            alerts.append("calibration:brier_degradation")
        if deltas["log_loss"] > self.config.max_log_loss_degradation:
            alerts.append("calibration:log_loss_degradation")
        if (
            window_metrics["expected_calibration_error"]
            > self.config.max_expected_calibration_error
        ):
            alerts.append("calibration:expected_calibration_error")
        allowed_false_accept = (
            max(
                self.registered_policy.policy.max_false_accept_rate,
                self._baseline["false_accept_rate"],
            )
            + self.config.max_false_accept_increase
        )
        if window_metrics["false_accept_rate"] > min(1.0, allowed_false_accept):
            alerts.append("decision:false_accept_rate")
        minimum_recall = max(
            0.0,
            min(
                self.registered_policy.policy.min_trusted_recall,
                self._baseline["trusted_recall"],
            ) - self.config.max_trusted_recall_drop,
        )
        if window_metrics["trusted_recall"] < minimum_recall:
            alerts.append("decision:trusted_recall_drop")

        return TrustCalibrationDriftReport(
            model_name=self.registered_policy.model_name,
            model_version=self.registered_policy.version,
            policy_sha256=self.registered_policy.sha256,
            dataset_fingerprint=self.registered_policy.dataset_fingerprint,
            label_policy_fingerprint=self.registered_policy.label_policy_fingerprint,
            window_id=window_id.strip(),
            observed_at=timestamp_text,
            sample_count=int(len(integer_labels)),
            trusted_label_count=trusted_count,
            untrusted_label_count=untrusted_count,
            status="alert" if alerts else "ok",
            baseline_metrics=tuple(sorted(self._baseline.items())),
            window_metrics=tuple(sorted(window_metrics.items())),
            metric_deltas=tuple(sorted(deltas.items())),
            alerts=tuple(alerts),
        )

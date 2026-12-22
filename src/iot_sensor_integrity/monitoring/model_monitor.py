"""Window-based model and data monitoring with frozen reference profiles.

This module emits operational indicators and alerts. It does not claim that a
drift alert is an attack, nor does it provide calibrated confidence estimates.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

import numpy as np
import pandas as pd

from iot_sensor_integrity.evaluation.metrics import point_metrics
from iot_sensor_integrity.registry import ModelArtifactRegistry


@dataclass(frozen=True)
class ModelMonitoringPolicy:
    """Thresholds for a single monitoring window."""

    min_reference_samples: int = 30
    n_bins: int = 10
    psi_threshold: float = 0.20
    max_missing_rate: float = 0.10
    max_anomaly_rate: float = 0.35
    max_latency_p95_ms: float = 100.0
    epsilon: float = 1e-6

    def __post_init__(self) -> None:
        if self.min_reference_samples < 10:
            raise ValueError("min_reference_samples must be at least 10")
        if self.n_bins < 2:
            raise ValueError("n_bins must be at least 2")
        if not np.isfinite(self.psi_threshold) or self.psi_threshold <= 0:
            raise ValueError("psi_threshold must be finite and positive")
        if not 0.0 <= self.max_missing_rate <= 1.0:
            raise ValueError("max_missing_rate must lie in [0, 1]")
        if not 0.0 <= self.max_anomaly_rate <= 1.0:
            raise ValueError("max_anomaly_rate must lie in [0, 1]")
        if not np.isfinite(self.max_latency_p95_ms) or self.max_latency_p95_ms <= 0:
            raise ValueError("max_latency_p95_ms must be finite and positive")
        if not np.isfinite(self.epsilon) or self.epsilon <= 0:
            raise ValueError("epsilon must be finite and positive")


@dataclass(frozen=True)
class ModelMonitoringReport:
    """Immutable summary for one inference batch/window."""

    model_name: str
    model_version: str
    observed_at: str
    sample_count: int
    anomaly_rate: float
    latency_p50_ms: float
    latency_p95_ms: float
    missing_rates: Mapping[str, float]
    psi_by_feature: Mapping[str, float | None]
    alerts: tuple[str, ...]
    labelled_metrics: Mapping[str, float | int] | None = None
    model_artifact_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-compatible report data."""
        record = asdict(self)
        record["alerts"] = list(self.alerts)
        if self.labelled_metrics is not None:
            record["labelled_metrics"] = dict(self.labelled_metrics)
        return record


def _finite_numeric(values: pd.Series, feature: str) -> np.ndarray:
    numeric = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
    return numeric[np.isfinite(numeric)]


def _reference_edges(values: np.ndarray, n_bins: int, epsilon: float) -> np.ndarray:
    """Build frozen quantile bins; expand a constant reference to retain sensitivity."""
    lower = float(np.min(values))
    upper = float(np.max(values))
    if lower == upper:
        span = max(abs(lower) * 1e-6, epsilon)
        edges = np.linspace(lower - span, upper + span, n_bins + 1)
    else:
        quantiles = np.linspace(0.0, 1.0, n_bins + 1)
        edges = np.unique(np.quantile(values, quantiles))
        if edges.size < 3:
            edges = np.linspace(lower, upper, n_bins + 1)
        if edges.size < 3:
            span = max(abs(lower) * 1e-6, epsilon)
            edges = np.linspace(lower - span, upper + span, n_bins + 1)
    edges = np.asarray(edges, dtype=float)
    edges[0] = -np.inf
    edges[-1] = np.inf
    return edges


def _population_stability_index(
    reference_values: np.ndarray,
    current_values: np.ndarray,
    edges: np.ndarray,
    epsilon: float,
) -> float | None:
    if current_values.size == 0 or reference_values.size == 0:
        return None
    reference_counts, _ = np.histogram(reference_values, bins=edges)
    current_counts, _ = np.histogram(current_values, bins=edges)
    reference_share = (reference_counts.astype(float) + epsilon) / (
        reference_counts.sum() + epsilon * len(reference_counts)
    )
    current_share = (current_counts.astype(float) + epsilon) / (
        current_counts.sum() + epsilon * len(current_counts)
    )
    return float(np.sum(
        (current_share - reference_share)
        * np.log(current_share / reference_share)
    ))


class ModelMonitor:
    """Evaluate one model version against a frozen reference feature profile.

    Fit on a clean reference window, then call evaluate for each inference
    batch. A drift alert is a distributional warning, not proof of an attack
    or degradation in predictive quality. Labelled metrics are computed only
    when a separate trusted y_true vector is explicitly supplied.
    """

    def __init__(
        self,
        model_name: str,
        model_version: str,
        *,
        policy: ModelMonitoringPolicy | None = None,
        registry: ModelArtifactRegistry | None = None,
    ) -> None:
        if not model_name.strip() or not model_version.strip():
            raise ValueError("model_name and model_version must be non-empty")
        self.model_name = model_name
        self.model_version = model_version
        self.policy = policy or ModelMonitoringPolicy()
        self.registry = registry
        self._reference: dict[str, np.ndarray] = {}
        self._edges: dict[str, np.ndarray] = {}
        self._fitted = False

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    @property
    def feature_names(self) -> tuple[str, ...]:
        return tuple(self._reference)

    def fit_reference(self, reference_features: pd.DataFrame) -> "ModelMonitor":
        """Fit and freeze numeric reference distributions."""
        if not isinstance(reference_features, pd.DataFrame):
            raise TypeError("reference_features must be a pandas DataFrame")
        if reference_features.empty or not reference_features.columns.is_unique:
            raise ValueError("reference_features must be non-empty with unique columns")
        if not all(isinstance(name, str) and name.strip() for name in reference_features.columns):
            raise ValueError("feature names must be non-empty strings")

        reference: dict[str, np.ndarray] = {}
        edges: dict[str, np.ndarray] = {}
        for feature in reference_features.columns:
            values = _finite_numeric(reference_features[feature], feature)
            if values.size < self.policy.min_reference_samples:
                raise ValueError(
                    f"feature {feature!r} has fewer than "
                    f"{self.policy.min_reference_samples} finite reference samples"
                )
            reference[feature] = values.copy()
            edges[feature] = _reference_edges(
                values,
                self.policy.n_bins,
                self.policy.epsilon,
            )
        if not reference:
            raise ValueError("at least one numeric feature is required")

        self._reference = reference
        self._edges = edges
        self._fitted = True
        return self

    def _verify_registered_artifact(self) -> str | None:
        """Verify the registered bytes and return their immutable SHA-256 digest."""
        if self.registry is None:
            return None
        record = self.registry.get(self.model_name, self.model_version)
        if not self.registry.verify(self.model_name, self.model_version):
            raise RuntimeError(
                f"registered artifact {self.model_name}@{self.model_version} failed verification"
            )
        digest = record.get("sha256")
        if (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
        ):
            raise RuntimeError(
                f"registered artifact {self.model_name}@{self.model_version} has invalid metadata"
            )
        return digest

    def evaluate(
        self,
        features: pd.DataFrame,
        predictions: Any,
        inference_latency_ms: Any,
        *,
        y_true: Any | None = None,
        observed_at: datetime | None = None,
    ) -> ModelMonitoringReport:
        """Evaluate drift, missingness, alert rate, latency and optional labelled quality."""
        if not self._fitted:
            raise RuntimeError("fit_reference(reference_features) must be called first")
        model_artifact_sha256 = self._verify_registered_artifact()
        if not isinstance(features, pd.DataFrame) or features.empty:
            raise ValueError("features must be a non-empty pandas DataFrame")
        if set(features.columns) != set(self._reference):
            raise ValueError("features must contain exactly the fitted reference feature columns")
        if len(features.columns) != len(self._reference):
            raise ValueError("features must contain unique reference feature columns")

        ordered = features.loc[:, list(self._reference)].copy(deep=True)
        predicted = np.asarray(predictions)
        if predicted.ndim != 1 or predicted.shape[0] != len(ordered):
            raise ValueError("predictions must be one-dimensional and aligned with features")
        if not np.isin(predicted, [0, 1, False, True]).all():
            raise ValueError("predictions must be binary values (0 or 1)")
        predicted = predicted.astype(int)

        latency = np.asarray(inference_latency_ms, dtype=float)
        if latency.ndim != 1 or latency.shape[0] != len(ordered):
            raise ValueError("inference_latency_ms must be aligned with features")
        if not np.isfinite(latency).all() or (latency < 0).any():
            raise ValueError("inference latencies must be finite and non-negative")

        missing_rates: dict[str, float] = {}
        psi_by_feature: dict[str, float | None] = {}
        alerts: list[str] = []
        for feature in self._reference:
            raw = pd.to_numeric(ordered[feature], errors="coerce").to_numpy(dtype=float)
            finite_mask = np.isfinite(raw)
            missing_rate = float(1.0 - finite_mask.mean())
            current = raw[finite_mask]
            psi = _population_stability_index(
                self._reference[feature],
                current,
                self._edges[feature],
                self.policy.epsilon,
            )
            missing_rates[feature] = missing_rate
            psi_by_feature[feature] = psi
            if missing_rate > self.policy.max_missing_rate:
                alerts.append(f"missing_rate:{feature}")
            if psi is not None and psi >= self.policy.psi_threshold:
                alerts.append(f"feature_drift:{feature}")

        anomaly_rate = float(predicted.mean())
        latency_p50 = float(np.percentile(latency, 50))
        latency_p95 = float(np.percentile(latency, 95))
        if anomaly_rate > self.policy.max_anomaly_rate:
            alerts.append("anomaly_rate")
        if latency_p95 > self.policy.max_latency_p95_ms:
            alerts.append("inference_latency_p95")

        labelled_metrics: dict[str, float | int] | None = None
        if y_true is not None:
            labels = np.asarray(y_true)
            if labels.ndim != 1 or labels.shape[0] != len(predicted):
                raise ValueError("y_true must be one-dimensional and aligned with predictions")
            if (
                not np.isin(labels, [0, 1, False, True]).all()
                or not np.isfinite(labels.astype(float)).all()
            ):
                raise ValueError("y_true must contain finite binary labels")
            labelled_metrics = point_metrics(labels, predicted)

        timestamp = observed_at or datetime.now(timezone.utc)
        if not isinstance(timestamp, datetime) or timestamp.tzinfo is None:
            raise ValueError("observed_at must be a timezone-aware datetime")
        return ModelMonitoringReport(
            model_name=self.model_name,
            model_version=self.model_version,
            observed_at=timestamp.astimezone(timezone.utc).isoformat(),
            sample_count=len(ordered),
            anomaly_rate=anomaly_rate,
            latency_p50_ms=latency_p50,
            latency_p95_ms=latency_p95,
            missing_rates=missing_rates,
            psi_by_feature=psi_by_feature,
            alerts=tuple(alerts),
            labelled_metrics=labelled_metrics,
            model_artifact_sha256=model_artifact_sha256,
        )

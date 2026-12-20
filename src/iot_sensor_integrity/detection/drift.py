"""Streaming per-sensor mean-shift monitoring using a frozen reference baseline."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

ArrayLike = Sequence[float] | np.ndarray


@dataclass(frozen=True)
class DriftConfig:
    """Configuration for a univariate streaming drift detector."""

    min_reference_samples: int = 30
    delta: float = 0.25
    threshold: float = 8.0
    scale_floor: float = 1e-6

    def __post_init__(self) -> None:
        if self.min_reference_samples < 5:
            raise ValueError("min_reference_samples must be at least 5")
        if self.delta < 0:
            raise ValueError("delta must be non-negative")
        if self.threshold <= 0:
            raise ValueError("threshold must be positive")
        if self.scale_floor <= 0:
            raise ValueError("scale_floor must be positive")


@dataclass(frozen=True)
class DriftResult:
    """Immutable result emitted for one streaming observation."""

    observations_seen: int
    observations_scored: int
    value: float | None
    positive_statistic: float
    negative_statistic: float
    drift_detected: bool
    direction: str | None
    baseline_location: float
    baseline_scale: float


class PageHinkleyDriftDetector:
    """Detect persistent positive or negative shifts against a frozen baseline.

    Call fit with a clean calibration window before update. The baseline is not
    adapted automatically after alarms, preventing a sustained attack from
    being silently learned as normal behavior.
    """

    def __init__(self, config: DriftConfig | None = None) -> None:
        self.config = config or DriftConfig()
        self._fitted = False
        self._baseline_location = 0.0
        self._baseline_scale = 1.0
        self.reset_monitoring()

    @staticmethod
    def _as_reference(values: ArrayLike) -> np.ndarray:
        array = np.asarray(values, dtype=float)
        if array.ndim != 1:
            raise ValueError("reference_values must be one-dimensional")
        return array[np.isfinite(array)]

    def fit(self, reference_values: ArrayLike) -> PageHinkleyDriftDetector:
        """Fit a robust, immutable reference location and scale."""
        finite = self._as_reference(reference_values)
        if finite.size < self.config.min_reference_samples:
            raise ValueError(
                "reference_values must contain at least "
                f"{self.config.min_reference_samples} finite observations"
            )
        location = float(np.median(finite))
        mad = float(np.median(np.abs(finite - location)))
        scale = 1.4826 * mad
        if scale <= self.config.scale_floor:
            q25, q75 = np.quantile(finite, [0.25, 0.75])
            scale = float(q75 - q25) / 1.349
        if scale <= self.config.scale_floor:
            scale = float(np.std(finite, ddof=0))
        self._baseline_location = location
        self._baseline_scale = max(scale, self.config.scale_floor)
        self._fitted = True
        self.reset_monitoring()
        return self

    @property
    def baseline_location(self) -> float:
        self._require_fitted()
        return self._baseline_location

    @property
    def baseline_scale(self) -> float:
        self._require_fitted()
        return self._baseline_scale

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    def _require_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("fit(reference_values) must be called before update")

    def _result(self, value: float | None) -> DriftResult:
        return DriftResult(
            observations_seen=self._observations_seen,
            observations_scored=self._observations_scored,
            value=value,
            positive_statistic=self._positive_statistic,
            negative_statistic=self._negative_statistic,
            drift_detected=self._direction is not None,
            direction=self._direction,
            baseline_location=self._baseline_location,
            baseline_scale=self._baseline_scale,
        )

    def update(self, value: float | int | None) -> DriftResult:
        """Consume one observation. None/NaN/Inf are counted but not scored."""
        self._require_fitted()
        self._observations_seen += 1
        if value is None:
            return self._result(None)
        try:
            numeric = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("value must be numeric, None, or NaN") from exc
        if not np.isfinite(numeric):
            return self._result(None)

        self._observations_scored += 1
        z_value = (numeric - self._baseline_location) / self._baseline_scale
        self._positive_statistic = max(
            0.0, self._positive_statistic + z_value - self.config.delta
        )
        self._negative_statistic = max(
            0.0, self._negative_statistic - z_value - self.config.delta
        )
        if self._direction is None:
            if self._positive_statistic >= self.config.threshold:
                self._direction = "positive"
            elif self._negative_statistic >= self.config.threshold:
                self._direction = "negative"
        return self._result(numeric)

    def update_many(self, values: Sequence[float | int | None]) -> list[DriftResult]:
        """Process observations in their supplied receive order."""
        return [self.update(value) for value in values]

    def reset_monitoring(self) -> None:
        """Clear cumulative evidence while retaining the fitted reference."""
        self._observations_seen = 0
        self._observations_scored = 0
        self._positive_statistic = 0.0
        self._negative_statistic = 0.0
        self._direction: str | None = None


class MultiSensorDriftMonitor:
    """Maintain isolated drift state for sensors with explicit clean baselines."""

    def __init__(self, config: DriftConfig | None = None) -> None:
        self.config = config or DriftConfig()
        self._detectors: dict[str, PageHinkleyDriftDetector] = {}

    @property
    def sensors(self) -> tuple[str, ...]:
        """Return configured sensor identifiers in insertion order."""
        return tuple(self._detectors)

    def fit(self, reference_by_sensor: Mapping[str, ArrayLike]) -> MultiSensorDriftMonitor:
        """Fit one independent detector per sensor from clean reference data."""
        if not reference_by_sensor:
            raise ValueError("reference_by_sensor must not be empty")
        fitted: dict[str, PageHinkleyDriftDetector] = {}
        for sensor_id, reference in reference_by_sensor.items():
            if not isinstance(sensor_id, str) or not sensor_id.strip():
                raise ValueError("sensor identifiers must be non-empty strings")
            fitted[sensor_id] = PageHinkleyDriftDetector(self.config).fit(reference)
        self._detectors = fitted
        return self

    def update(self, sensor_id: str, value: float | int | None) -> DriftResult:
        """Update a known sensor; unknown IDs fail instead of learning a baseline."""
        try:
            detector = self._detectors[sensor_id]
        except KeyError as exc:
            raise KeyError(f"sensor {sensor_id!r} has no fitted reference baseline") from exc
        return detector.update(value)

    def reset_monitoring(self, sensor_id: str | None = None) -> None:
        """Reset one sensor or all sensors without modifying clean baselines."""
        if sensor_id is None:
            for detector in self._detectors.values():
                detector.reset_monitoring()
            return
        try:
            detector = self._detectors[sensor_id]
        except KeyError as exc:
            raise KeyError(f"sensor {sensor_id!r} has no fitted reference baseline") from exc
        detector.reset_monitoring()

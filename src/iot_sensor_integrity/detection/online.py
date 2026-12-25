"""Stateful per-sensor streaming anomaly detection with frozen calibration baselines.

Each sample is scored online by robust Z-score, EWMA and two-sided CUSUM.
Detector state is isolated per sensor; unknown sensors are never auto-enrolled.
"""
from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from math import isfinite
from pathlib import Path
from typing import Any

import numpy as np
from filelock import FileLock, Timeout

from .trust_calibration import (
    CalibratedSensorTrustPolicy,
    predict_sensor_trust_policy,
)


@dataclass(frozen=True)
class OnlineDetectorConfig:
    """Thresholds and bounds for the streaming ensemble."""

    min_reference_samples: int = 30
    zscore_threshold: float = 3.5
    ewma_alpha: float = 0.2
    ewma_threshold: float = 3.0
    cusum_drift: float = 0.5
    cusum_threshold: float = 5.0
    min_votes: int = 2
    max_sensors: int = 10_000
    scale_floor: float = 1e-6

    def __post_init__(self) -> None:
        if isinstance(self.min_reference_samples, bool) or self.min_reference_samples < 5:
            raise ValueError("min_reference_samples must be at least 5")
        if not isfinite(self.zscore_threshold) or self.zscore_threshold <= 0:
            raise ValueError("zscore_threshold must be finite and positive")
        if not isfinite(self.ewma_alpha) or not 0 < self.ewma_alpha <= 1:
            raise ValueError("ewma_alpha must be in (0, 1]")
        if not isfinite(self.ewma_threshold) or self.ewma_threshold <= 0:
            raise ValueError("ewma_threshold must be finite and positive")
        if not isfinite(self.cusum_drift) or self.cusum_drift < 0:
            raise ValueError("cusum_drift must be finite and non-negative")
        if not isfinite(self.cusum_threshold) or self.cusum_threshold <= 0:
            raise ValueError("cusum_threshold must be finite and positive")
        if isinstance(self.min_votes, bool) or not 1 <= self.min_votes <= 3:
            raise ValueError("min_votes must be between 1 and 3")
        if isinstance(self.max_sensors, bool) or self.max_sensors < 1:
            raise ValueError("max_sensors must be positive")
        if not isfinite(self.scale_floor) or self.scale_floor <= 0:
            raise ValueError("scale_floor must be finite and positive")


@dataclass(frozen=True)
class OnlineDetectionResult:
    """Immutable output for one arrival on one sensor stream."""

    sensor_id: str
    observation_index: int
    value: float | None
    scored: bool
    robust_zscore: float | None
    ewma_score: float | None
    cusum_positive: float | None
    cusum_negative: float | None
    votes: tuple[str, ...]
    is_anomaly: bool | None
    direction: str | None
    observations_seen: int
    observations_scored: int
    baseline_location: float
    baseline_scale: float


@dataclass
class _SensorState:
    baseline_location: float
    baseline_scale: float
    ewma_state: float
    observations_seen: int = 0
    observations_scored: int = 0
    cusum_positive: float = 0.0
    cusum_negative: float = 0.0


class OnlineSensorIntegrityMonitor:
    """Bounded online detector with one frozen baseline/state per sensor.

    Call fit() once using clean calibration windows before ingesting streaming
    observations. Baselines never adapt automatically: a persistent attack or
    drift cannot be silently learned as normal. Unknown sensor IDs fail closed.
    """

    def __init__(self, config: OnlineDetectorConfig | None = None) -> None:
        self.config = config or OnlineDetectorConfig()
        self._states: dict[str, _SensorState] = {}
        self._trust_policy: CalibratedSensorTrustPolicy | None = None
        self._trust_policy_reference: dict[str, str] | None = None

    @property
    def trust_policy_reference(self) -> dict[str, str] | None:
        """Return the immutable Registry identity of the attached trust policy."""
        return (
            dict(self._trust_policy_reference)
            if self._trust_policy_reference is not None
            else None
        )

    def load_trust_policy(
        self,
        registry: Any,
        *,
        model_name: str,
        version: str,
    ) -> OnlineSensorIntegrityMonitor:
        """Verify and attach one versioned trust policy from ModelArtifactRegistry.

        The online stream-state snapshot deliberately does not embed policy
        bytes. After a process restart, load the same immutable name/version
        again so the policy identity is explicit and checksum-verified.
        """
        from iot_sensor_integrity.registry.trust_policy import (
            load_registered_sensor_trust_policy,
        )

        registered = load_registered_sensor_trust_policy(
            registry,
            model_name=model_name,
            version=version,
        )
        self._trust_policy = registered.policy
        self._trust_policy_reference = {
            "model_name": registered.model_name,
            "version": registered.version,
            "sha256": registered.sha256,
            "dataset_fingerprint": registered.dataset_fingerprint,
            "label_policy_fingerprint": registered.label_policy_fingerprint,
        }
        return self

    def predict_trust(self, features: Mapping[str, Any]) -> dict[str, Any]:
        """Run calibrated online trust inference without labels.

        A policy must first be loaded from the Registry. Authentication failure
        remains a non-overridable hard veto inside the calibrated policy.
        """
        if self._trust_policy is None or self._trust_policy_reference is None:
            raise RuntimeError("load_trust_policy(registry, model_name, version) must be called first")
        result = predict_sensor_trust_policy(features, self._trust_policy)
        result["trust_policy"] = dict(self._trust_policy_reference)
        return result

    def state_dict(self) -> dict[str, Any]:
        """Return a versioned, JSON-compatible snapshot of baselines and stream state.

        The snapshot contains no model executable or credentials. Store it only
        in trusted, access-controlled persistence; this method does not provide
        encryption, authenticity, shared-worker coordination or durable storage.
        """
        return {
            "schema_version": 1,
            "config": asdict(self.config),
            "sensors": {
                sensor_id: {
                    "baseline_location": float(state.baseline_location),
                    "baseline_scale": float(state.baseline_scale),
                    "ewma_state": float(state.ewma_state),
                    "observations_seen": int(state.observations_seen),
                    "observations_scored": int(state.observations_scored),
                    "cusum_positive": float(state.cusum_positive),
                    "cusum_negative": float(state.cusum_negative),
                }
                for sensor_id, state in self._states.items()
            },
        }

    def load_state_dict(
        self,
        snapshot: Mapping[str, Any],
    ) -> OnlineSensorIntegrityMonitor:
        """Restore a validated snapshot atomically when its config matches.

        All sensors are validated into a temporary mapping before replacing the
        live state, so a malformed snapshot cannot partially mutate monitoring.
        """
        if not isinstance(snapshot, Mapping):
            raise TypeError("snapshot must be a mapping")
        if set(snapshot) != {"schema_version", "config", "sensors"}:
            raise ValueError("snapshot contains missing or unsupported fields")
        version = snapshot.get("schema_version")
        if isinstance(version, bool) or version != 1:
            raise ValueError("snapshot schema_version is unsupported")

        raw_config = snapshot.get("config")
        if not isinstance(raw_config, Mapping) or set(raw_config) != set(asdict(self.config)):
            raise ValueError("snapshot config is incomplete or unsupported")
        try:
            restored_config = OnlineDetectorConfig(**dict(raw_config))
        except (TypeError, ValueError) as exc:
            raise ValueError("snapshot config is invalid") from exc
        if restored_config != self.config:
            raise ValueError("snapshot config does not match this monitor")

        raw_sensors = snapshot.get("sensors")
        if not isinstance(raw_sensors, Mapping):
            raise TypeError("snapshot sensors must be a mapping")
        if len(raw_sensors) > self.config.max_sensors:
            raise ValueError("snapshot sensor count exceeds max_sensors")

        expected_fields = {
            "baseline_location",
            "baseline_scale",
            "ewma_state",
            "observations_seen",
            "observations_scored",
            "cusum_positive",
            "cusum_negative",
        }
        restored_states: dict[str, _SensorState] = {}
        for sensor_id, raw_state in raw_sensors.items():
            if not isinstance(sensor_id, str) or not sensor_id.strip():
                raise ValueError("snapshot sensor identifiers must be non-empty strings")
            if not isinstance(raw_state, Mapping) or set(raw_state) != expected_fields:
                raise ValueError(
                    f"snapshot state for {sensor_id!r} has unsupported fields"
                )

            numeric_fields = (
                "baseline_location",
                "baseline_scale",
                "ewma_state",
                "cusum_positive",
                "cusum_negative",
            )
            numeric: dict[str, float] = {}
            for field in numeric_fields:
                value = raw_state[field]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError(
                        f"snapshot {field} for {sensor_id!r} must be numeric"
                    )
                converted = float(value)
                if not isfinite(converted):
                    raise ValueError(
                        f"snapshot {field} for {sensor_id!r} must be finite"
                    )
                numeric[field] = converted

            counts: dict[str, int] = {}
            for field in ("observations_seen", "observations_scored"):
                value = raw_state[field]
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    raise ValueError(
                        f"snapshot {field} for {sensor_id!r} must be a non-negative integer"
                    )
                counts[field] = value

            if numeric["baseline_scale"] < self.config.scale_floor:
                raise ValueError(
                    f"snapshot baseline_scale for {sensor_id!r} is below scale_floor"
                )
            if numeric["cusum_positive"] < 0 or numeric["cusum_negative"] < 0:
                raise ValueError(
                    f"snapshot CUSUM state for {sensor_id!r} must be non-negative"
                )
            if counts["observations_scored"] > counts["observations_seen"]:
                raise ValueError(
                    f"snapshot counters for {sensor_id!r} are inconsistent"
                )

            restored_states[sensor_id] = _SensorState(
                baseline_location=numeric["baseline_location"],
                baseline_scale=numeric["baseline_scale"],
                ewma_state=numeric["ewma_state"],
                observations_seen=counts["observations_seen"],
                observations_scored=counts["observations_scored"],
                cusum_positive=numeric["cusum_positive"],
                cusum_negative=numeric["cusum_negative"],
            )

        self._states = restored_states
        return self

    @staticmethod
    def _validate_snapshot_lock_timeout(lock_timeout_seconds: float) -> float:
        if (
            isinstance(lock_timeout_seconds, bool)
            or not isinstance(lock_timeout_seconds, (int, float))
            or not isfinite(float(lock_timeout_seconds))
            or lock_timeout_seconds <= 0
        ):
            raise ValueError("lock_timeout_seconds must be finite and positive")
        return float(lock_timeout_seconds)

    def save_state(
        self,
        path: str | Path,
        *,
        lock_timeout_seconds: float = 10.0,
    ) -> Path:
        """Atomically save a single-monitor snapshot to a local JSON file.

        The sibling lock coordinates file readers/writers using this same path.
        It does not merge snapshots from independent workers or make update()
        thread-safe. The temporary file is created with owner-only permissions.
        """
        timeout = self._validate_snapshot_lock_timeout(lock_timeout_seconds)
        target = Path(path).expanduser().resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        lock = FileLock(f"{target}.lock", timeout=timeout)
        temporary_name: str | None = None
        try:
            with lock:
                descriptor, temporary_name = tempfile.mkstemp(
                    prefix=f".{target.name}.",
                    suffix=".tmp",
                    dir=target.parent,
                )
                try:
                    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                        json.dump(
                            self.state_dict(),
                            stream,
                            ensure_ascii=False,
                            allow_nan=False,
                            sort_keys=True,
                        )
                        stream.write("\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                    os.replace(temporary_name, target)
                    temporary_name = None
                finally:
                    if temporary_name is not None:
                        try:
                            os.unlink(temporary_name)
                        except FileNotFoundError:
                            pass
        except Timeout as exc:
            raise TimeoutError("timed out waiting for the online state file lock") from exc
        return target

    def load_state(
        self,
        path: str | Path,
        *,
        lock_timeout_seconds: float = 10.0,
    ) -> OnlineSensorIntegrityMonitor:
        """Load a local JSON snapshot under the same file lock and validate it."""
        timeout = self._validate_snapshot_lock_timeout(lock_timeout_seconds)
        target = Path(path).expanduser().resolve()
        lock = FileLock(f"{target}.lock", timeout=timeout)
        try:
            with lock:
                try:
                    snapshot = json.loads(target.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    raise ValueError("online state snapshot is not valid JSON") from exc
                self.load_state_dict(snapshot)
        except Timeout as exc:
            raise TimeoutError("timed out waiting for the online state file lock") from exc
        return self

    @staticmethod
    def _reference(values: Sequence[float] | np.ndarray) -> np.ndarray:
        array = np.asarray(values, dtype=float)
        if array.ndim != 1:
            raise ValueError("reference values must be one-dimensional")
        return array[np.isfinite(array)]

    @property
    def sensors(self) -> tuple[str, ...]:
        """Configured sensor identifiers in calibration order."""
        return tuple(self._states)

    @property
    def is_fitted(self) -> bool:
        return bool(self._states)

    def fit(
        self,
        reference_by_sensor: Mapping[str, Sequence[float] | np.ndarray],
    ) -> OnlineSensorIntegrityMonitor:
        """Fit isolated, robust baselines from explicit clean sensor windows."""
        if not isinstance(reference_by_sensor, Mapping) or not reference_by_sensor:
            raise ValueError("reference_by_sensor must be a non-empty mapping")
        if len(reference_by_sensor) > self.config.max_sensors:
            raise ValueError("reference sensor count exceeds max_sensors")

        fitted: dict[str, _SensorState] = {}
        for sensor_id, reference_values in reference_by_sensor.items():
            if not isinstance(sensor_id, str) or not sensor_id.strip():
                raise ValueError("sensor identifiers must be non-empty strings")
            reference = self._reference(reference_values)
            if reference.size < self.config.min_reference_samples:
                raise ValueError(
                    f"sensor {sensor_id!r} needs at least "
                    f"{self.config.min_reference_samples} finite calibration samples"
                )

            location = float(np.median(reference))
            mad = float(np.median(np.abs(reference - location)))
            scale = 1.4826 * mad
            if scale <= self.config.scale_floor:
                q25, q75 = np.quantile(reference, [0.25, 0.75])
                scale = float(q75 - q25) / 1.349
            if scale <= self.config.scale_floor:
                scale = float(np.std(reference, ddof=0))
            scale = max(scale, self.config.scale_floor)

            fitted[sensor_id] = _SensorState(
                baseline_location=location,
                baseline_scale=scale,
                ewma_state=location,
            )

        self._states = fitted
        return self

    def _state(self, sensor_id: str) -> _SensorState:
        if not isinstance(sensor_id, str) or not sensor_id:
            raise ValueError("sensor_id must be a non-empty string")
        try:
            return self._states[sensor_id]
        except KeyError as exc:
            raise KeyError(
                f"sensor {sensor_id!r} has no fitted online calibration baseline"
            ) from exc

    def update(
        self,
        sensor_id: str,
        value: float | int | None,
    ) -> OnlineDetectionResult:
        """Score one sample in arrival order; missing values are not normal votes."""
        state = self._state(sensor_id)
        if value is not None and isinstance(value, bool):
            raise ValueError("value must be numeric, None or a non-finite missing marker")
        if value is not None:
            try:
                numeric = float(value)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    "value must be numeric, None or a non-finite missing marker"
                ) from exc
        else:
            numeric = None

        state.observations_seen += 1
        observation_index = state.observations_seen
        if numeric is None or not isfinite(numeric):
            return self._missing_result(sensor_id, state, observation_index)

        state.observations_scored += 1
        z_value = (numeric - state.baseline_location) / state.baseline_scale

        robust_score = abs(z_value)
        robust_alarm = robust_score >= self.config.zscore_threshold

        alpha = self.config.ewma_alpha
        time_index = state.observations_scored
        variance_factor = (alpha / (2.0 - alpha)) * (
            1.0 - (1.0 - alpha) ** (2 * time_index)
        )
        denominator = max(
            state.baseline_scale * np.sqrt(max(variance_factor, 1e-12)),
            self.config.scale_floor,
        )
        ewma_score = abs(numeric - state.ewma_state) / denominator
        ewma_alarm = ewma_score >= self.config.ewma_threshold
        state.ewma_state = alpha * numeric + (1.0 - alpha) * state.ewma_state

        state.cusum_positive = max(
            0.0,
            state.cusum_positive + z_value - self.config.cusum_drift,
        )
        state.cusum_negative = max(
            0.0,
            state.cusum_negative - z_value - self.config.cusum_drift,
        )
        cusum_alarm = (
            state.cusum_positive >= self.config.cusum_threshold
            or state.cusum_negative >= self.config.cusum_threshold
        )

        votes = tuple(
            name
            for name, alarm in (
                ("robust_zscore", robust_alarm),
                ("ewma", ewma_alarm),
                ("cusum", cusum_alarm),
            )
            if alarm
        )
        direction = None
        if state.cusum_positive >= self.config.cusum_threshold:
            direction = "positive"
        elif state.cusum_negative >= self.config.cusum_threshold:
            direction = "negative"
        elif robust_alarm or ewma_alarm:
            direction = "positive" if z_value > 0 else "negative"

        return OnlineDetectionResult(
            sensor_id=sensor_id,
            observation_index=observation_index,
            value=numeric,
            scored=True,
            robust_zscore=float(robust_score),
            ewma_score=float(ewma_score),
            cusum_positive=float(state.cusum_positive),
            cusum_negative=float(state.cusum_negative),
            votes=votes,
            is_anomaly=len(votes) >= self.config.min_votes,
            direction=direction,
            observations_seen=state.observations_seen,
            observations_scored=state.observations_scored,
            baseline_location=state.baseline_location,
            baseline_scale=state.baseline_scale,
        )

    def predict_many(
        self,
        sensor_id: str,
        values: Sequence[float | int | None] | np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Score an ordered block while preserving the scalar update() state.

        This prediction-only path avoids allocating one OnlineDetectionResult
        object per sample. It returns (anomaly_flags, scored_mask), both aligned
        to input order, and leaves the monitor in the same terminal state as
        calling update() for every input value.

        Target labels are not accepted by this method. Missing/non-finite values
        are unscored and do not advance EWMA, CUSUM or scored-observation time.
        """
        state = self._state(sensor_id)
        if isinstance(values, np.ndarray):
            raw = values
            if raw.ndim != 1:
                raise ValueError("values must be one-dimensional")
            if raw.dtype.kind == "b":
                raise ValueError("value must be numeric, None or a non-finite missing marker")
            if raw.dtype.kind == "O" and any(
                isinstance(value, (bool, np.bool_)) for value in raw
            ):
                raise ValueError("value must be numeric, None or a non-finite missing marker")
            try:
                numeric = raw.astype(float, copy=False)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    "value must be numeric, None or a non-finite missing marker"
                ) from exc
        else:
            try:
                raw_values = list(values)
            except TypeError as exc:
                raise ValueError("values must be a one-dimensional sequence") from exc
            if any(isinstance(value, (bool, np.bool_)) for value in raw_values):
                raise ValueError("value must be numeric, None or a non-finite missing marker")
            try:
                numeric = np.asarray(
                    [np.nan if value is None else float(value) for value in raw_values],
                    dtype=float,
                )
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    "value must be numeric, None or a non-finite missing marker"
                ) from exc

        scored_mask = np.isfinite(numeric)
        predictions = np.zeros(numeric.size, dtype=bool)
        scored_count = int(np.count_nonzero(scored_mask))
        state.observations_seen += int(numeric.size)
        if scored_count == 0:
            return predictions, scored_mask

        samples = numeric[scored_mask]
        z_values = (samples - state.baseline_location) / state.baseline_scale
        robust_alarm = np.abs(z_values) >= self.config.zscore_threshold

        alpha = self.config.ewma_alpha
        ewma_previous = np.empty(scored_count, dtype=float)
        ewma_previous[0] = state.ewma_state
        for index in range(1, scored_count):
            ewma_previous[index] = (
                alpha * samples[index - 1] + (1.0 - alpha) * ewma_previous[index - 1]
            )
        time_indices = state.observations_scored + np.arange(1, scored_count + 1)
        variance_factors = (alpha / (2.0 - alpha)) * (
            1.0 - np.power(1.0 - alpha, 2 * time_indices)
        )
        denominators = np.maximum(
            state.baseline_scale * np.sqrt(np.maximum(variance_factors, 1e-12)),
            self.config.scale_floor,
        )
        ewma_scores = np.abs(samples - ewma_previous) / denominators
        ewma_alarm = ewma_scores >= self.config.ewma_threshold

        positive_cumulative = state.cusum_positive + np.cumsum(
            z_values - self.config.cusum_drift
        )
        positive_floor = np.minimum.accumulate(
            np.minimum(positive_cumulative, 0.0)
        )
        positive_values = positive_cumulative - positive_floor
        negative_cumulative = state.cusum_negative + np.cumsum(
            -z_values - self.config.cusum_drift
        )
        negative_floor = np.minimum.accumulate(
            np.minimum(negative_cumulative, 0.0)
        )
        negative_values = negative_cumulative - negative_floor
        cusum_alarm = (
            (positive_values >= self.config.cusum_threshold)
            | (negative_values >= self.config.cusum_threshold)
        )

        vote_counts = (
            robust_alarm.astype(np.int8)
            + ewma_alarm.astype(np.int8)
            + cusum_alarm.astype(np.int8)
        )
        predictions[scored_mask] = vote_counts >= self.config.min_votes

        state.ewma_state = float(
            alpha * samples[-1] + (1.0 - alpha) * ewma_previous[-1]
        )
        state.cusum_positive = float(positive_values[-1])
        state.cusum_negative = float(negative_values[-1])
        state.observations_scored += scored_count
        return predictions, scored_mask

    @staticmethod
    def _missing_result(
        sensor_id: str,
        state: _SensorState,
        observation_index: int,
    ) -> OnlineDetectionResult:
        """Represent missing input as unscored rather than a normal observation."""
        return OnlineDetectionResult(
            sensor_id=sensor_id,
            observation_index=observation_index,
            value=None,
            scored=False,
            robust_zscore=None,
            ewma_score=None,
            cusum_positive=None,
            cusum_negative=None,
            votes=(),
            is_anomaly=None,
            direction=None,
            observations_seen=state.observations_seen,
            observations_scored=state.observations_scored,
            baseline_location=state.baseline_location,
            baseline_scale=state.baseline_scale,
        )

    def update_many(
        self,
        sensor_id: str,
        values: Sequence[float | int | None],
    ) -> list[OnlineDetectionResult]:
        """Process one sensor's samples in receive order."""
        return [self.update(sensor_id, value) for value in values]

    def reset_monitoring(self, sensor_id: str | None = None) -> None:
        """Clear dynamic EWMA/CUSUM counters without changing frozen baselines."""
        if sensor_id is None:
            for configured_sensor in self._states:
                self.reset_monitoring(configured_sensor)
            return
        state = self._state(sensor_id)
        state.ewma_state = state.baseline_location
        state.observations_seen = 0
        state.observations_scored = 0
        state.cusum_positive = 0.0
        state.cusum_negative = 0.0

    def baseline(self, sensor_id: str) -> tuple[float, float]:
        """Return the frozen location and scale for a configured sensor."""
        state = self._state(sensor_id)
        return state.baseline_location, state.baseline_scale

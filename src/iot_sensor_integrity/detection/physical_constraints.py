"""Physics-informed, explicitly configured linear sensor constraints.

Relationships are supplied by a process engineer. The module does not infer
physical laws or dependencies from labels. Signals are robustly standardized
per sensor before applying dimensionless linear relationships.
"""
from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from types import MappingProxyType
from typing import Any

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class LinearSensorConstraint:
    """A verified normalized relationship for one target sensor.

    The expected standardized target is:
        intercept + sum(coefficient[source] * z(source))

    Coefficients are dimensionless because each sensor is robustly standardized
    against a clean calibration window. They must be supplied/approved outside
    this module and must not be inferred from evaluation labels.
    """

    constraint_id: str
    target_sensor: str
    source_coefficients: Mapping[str, float]
    intercept: float = 0.0
    threshold_sigma: float = 4.0

    def __post_init__(self) -> None:
        if not isinstance(self.constraint_id, str) or not self.constraint_id.strip():
            raise ValueError("constraint_id must be a non-empty string")
        if not isinstance(self.target_sensor, str) or not self.target_sensor.strip():
            raise ValueError("target_sensor must be a non-empty string")
        if not isinstance(self.source_coefficients, Mapping) or not self.source_coefficients:
            raise ValueError("source_coefficients must be a non-empty mapping")
        if any(
            not isinstance(source, str)
            or not source.strip()
            or source == self.target_sensor
            for source in self.source_coefficients
        ):
            raise ValueError("source sensors must be non-empty and differ from target_sensor")
        normalized_coefficients: dict[str, float] = {}
        for source, coefficient in self.source_coefficients.items():
            if isinstance(coefficient, bool) or not isinstance(coefficient, (int, float)):
                raise ValueError("constraint coefficients must be finite numbers")
            numeric = float(coefficient)
            if not isfinite(numeric):
                raise ValueError("constraint coefficients must be finite numbers")
            normalized_coefficients[source] = numeric
        if isinstance(self.intercept, bool) or not isfinite(float(self.intercept)):
            raise ValueError("intercept must be finite")
        if (
            isinstance(self.threshold_sigma, bool)
            or not isfinite(float(self.threshold_sigma))
            or float(self.threshold_sigma) <= 0.0
        ):
            raise ValueError("threshold_sigma must be finite and positive")
        object.__setattr__(
            self,
            "source_coefficients",
            MappingProxyType(normalized_coefficients),
        )
        object.__setattr__(self, "intercept", float(self.intercept))
        object.__setattr__(self, "threshold_sigma", float(self.threshold_sigma))


@dataclass(frozen=True)
class ConstraintScore:
    """One result for a configured physical consistency constraint."""

    constraint_id: str
    target_sensor: str
    scored: bool
    target_z: float | None
    expected_target_z: float | None
    residual: float | None
    residual_score: float | None
    alarm: bool | None
    baseline_residual_location: float
    baseline_residual_scale: float
    missing_sensors: tuple[str, ...]


@dataclass(frozen=True)
class _ConstraintState:
    constraint: LinearSensorConstraint
    residual_location: float
    residual_scale: float


def _robust_location_scale(
    values: np.ndarray,
    *,
    scale_floor: float,
) -> tuple[float, float]:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        raise ValueError("at least one finite calibration value is required")
    location = float(np.median(finite))
    mad = float(np.median(np.abs(finite - location)))
    scale = 1.4826 * mad
    if scale <= scale_floor:
        q25, q75 = np.quantile(finite, [0.25, 0.75])
        scale = float(q75 - q25) / 1.349
    if scale <= scale_floor:
        scale = float(np.std(finite, ddof=0))
    return location, max(scale, scale_floor)


def _validate_dag(constraints: Sequence[LinearSensorConstraint]) -> tuple[tuple[str, str], ...]:
    """Reject cyclic dependency graphs and return sorted directed edges."""
    graph: dict[str, set[str]] = defaultdict(set)
    nodes: set[str] = set()
    for item in constraints:
        target = item.target_sensor
        nodes.add(target)
        for source in item.source_coefficients:
            nodes.add(source)
            graph[source].add(target)

    indegree = {node: 0 for node in nodes}
    for _source, targets in graph.items():
        for target in targets:
            indegree[target] += 1
    queue = deque(sorted(node for node, degree in indegree.items() if degree == 0))
    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for target in sorted(graph.get(node, ())):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if visited != len(nodes):
        raise ValueError("sensor constraint graph must be acyclic")
    edges = {
        (source, target)
        for source, targets in graph.items()
        for target in targets
    }
    return tuple(sorted(edges))


class PhysicsConstraintMonitor:
    """Fit residual baselines and score explicit sensor dependency constraints.

    Calibration receives a wide, time-aligned DataFrame whose columns are
    sensor identifiers and whose rows are clean synchronized observations.
    Sensor normalization and residual baselines are frozen after fit().
    """

    def __init__(
        self,
        *,
        min_calibration_samples: int = 30,
        scale_floor: float = 1e-6,
    ) -> None:
        if (
            isinstance(min_calibration_samples, bool)
            or not isinstance(min_calibration_samples, int)
            or min_calibration_samples < 5
        ):
            raise ValueError("min_calibration_samples must be an integer >= 5")
        if (
            isinstance(scale_floor, bool)
            or not isfinite(float(scale_floor))
            or scale_floor <= 0.0
        ):
            raise ValueError("scale_floor must be finite and positive")
        self.min_calibration_samples = min_calibration_samples
        self.scale_floor = float(scale_floor)
        self._sensor_location: dict[str, float] = {}
        self._sensor_scale: dict[str, float] = {}
        self._constraint_states: dict[str, _ConstraintState] = {}
        self._edges: tuple[tuple[str, str], ...] = ()
        self._fitted = False

    @property
    def is_fitted(self) -> bool:
        return self._fitted

    @property
    def constraint_ids(self) -> tuple[str, ...]:
        self._require_fitted()
        return tuple(self._constraint_states)

    @property
    def graph_edges(self) -> tuple[tuple[str, str], ...]:
        """Return directed (source, target) dependency edges."""
        self._require_fitted()
        return self._edges

    @property
    def sensors(self) -> tuple[str, ...]:
        self._require_fitted()
        return tuple(self._sensor_location)

    def _require_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("fit(calibration, constraints) must be called first")

    def fit(
        self,
        calibration: pd.DataFrame,
        constraints: Sequence[LinearSensorConstraint],
    ) -> PhysicsConstraintMonitor:
        """Fit robust per-sensor scaling and constraint residual distributions."""
        if not isinstance(calibration, pd.DataFrame) or calibration.empty:
            raise ValueError("calibration must be a non-empty DataFrame")
        if calibration.columns.has_duplicates:
            raise ValueError("calibration sensor columns must be unique")
        if not constraints:
            raise ValueError("at least one sensor constraint is required")

        items = tuple(constraints)
        if any(not isinstance(item, LinearSensorConstraint) for item in items):
            raise TypeError("constraints must contain LinearSensorConstraint objects")
        ids = [item.constraint_id for item in items]
        if len(set(ids)) != len(ids):
            raise ValueError("constraint_id values must be unique")

        edges = _validate_dag(items)
        required_sensors = {
            sensor
            for item in items
            for sensor in (item.target_sensor, *item.source_coefficients.keys())
        }
        missing_columns = required_sensors - set(calibration.columns)
        if missing_columns:
            raise ValueError(
                "calibration is missing required sensor columns: "
                + ", ".join(sorted(missing_columns))
            )

        numeric = calibration.loc[:, sorted(required_sensors)].apply(
            pd.to_numeric, errors="coerce"
        )
        locations: dict[str, float] = {}
        scales: dict[str, float] = {}
        standardized: dict[str, np.ndarray] = {}
        for sensor in sorted(required_sensors):
            values = numeric[sensor].to_numpy(dtype=float)
            finite = values[np.isfinite(values)]
            if finite.size < self.min_calibration_samples:
                raise ValueError(
                    f"sensor {sensor!r} needs at least "
                    f"{self.min_calibration_samples} finite calibration values"
                )
            location, scale = _robust_location_scale(
                finite,
                scale_floor=self.scale_floor,
            )
            locations[sensor] = location
            scales[sensor] = scale
            standardized[sensor] = (values - location) / scale

        states: dict[str, _ConstraintState] = {}
        for item in items:
            source_names = tuple(item.source_coefficients)
            target_values = standardized[item.target_sensor]
            source_matrix = np.column_stack(
                [standardized[source] for source in source_names]
            )
            coefficients = np.asarray(
                [float(item.source_coefficients[source]) for source in source_names],
                dtype=float,
            )
            expected = float(item.intercept) + source_matrix @ coefficients
            complete = np.isfinite(target_values) & np.isfinite(expected)
            if int(complete.sum()) < self.min_calibration_samples:
                raise ValueError(
                    f"constraint {item.constraint_id!r} needs at least "
                    f"{self.min_calibration_samples} complete calibration rows"
                )
            residuals = target_values[complete] - expected[complete]
            residual_location, residual_scale = _robust_location_scale(
                residuals,
                scale_floor=self.scale_floor,
            )
            states[item.constraint_id] = _ConstraintState(
                constraint=item,
                residual_location=residual_location,
                residual_scale=residual_scale,
            )

        self._sensor_location = locations
        self._sensor_scale = scales
        self._constraint_states = states
        self._edges = edges
        self._fitted = True
        return self

    def score_one(
        self,
        observations: Mapping[str, float | int | None],
    ) -> tuple[ConstraintScore, ...]:
        """Score one synchronized observation without adapting calibration."""
        self._require_fitted()
        if not isinstance(observations, Mapping):
            raise TypeError("observations must map sensor identifiers to values")

        normalized: dict[str, float | None] = {}
        for sensor in self._sensor_location:
            raw = observations.get(sensor)
            if raw is None:
                normalized[sensor] = None
                continue
            if isinstance(raw, bool):
                raise ValueError(f"observation for sensor {sensor!r} must be numeric")
            try:
                value = float(raw)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError(
                    f"observation for sensor {sensor!r} must be numeric"
                ) from exc
            normalized[sensor] = value if isfinite(value) else None

        standardized = {
            sensor: (
                (value - self._sensor_location[sensor]) / self._sensor_scale[sensor]
                if value is not None
                else None
            )
            for sensor, value in normalized.items()
        }

        results: list[ConstraintScore] = []
        for constraint_id, state in self._constraint_states.items():
            item = state.constraint
            required = (item.target_sensor, *item.source_coefficients.keys())
            missing = tuple(sensor for sensor in required if standardized[sensor] is None)
            if missing:
                results.append(
                    ConstraintScore(
                        constraint_id=constraint_id,
                        target_sensor=item.target_sensor,
                        scored=False,
                        target_z=None,
                        expected_target_z=None,
                        residual=None,
                        residual_score=None,
                        alarm=None,
                        baseline_residual_location=state.residual_location,
                        baseline_residual_scale=state.residual_scale,
                        missing_sensors=missing,
                    )
                )
                continue

            target_z = float(standardized[item.target_sensor])
            expected = float(item.intercept) + sum(
                float(coefficient) * float(standardized[source])
                for source, coefficient in item.source_coefficients.items()
            )
            residual = target_z - expected
            score = abs((residual - state.residual_location) / state.residual_scale)
            results.append(
                ConstraintScore(
                    constraint_id=constraint_id,
                    target_sensor=item.target_sensor,
                    scored=True,
                    target_z=target_z,
                    expected_target_z=expected,
                    residual=residual,
                    residual_score=float(score),
                    alarm=bool(score >= item.threshold_sigma),
                    baseline_residual_location=state.residual_location,
                    baseline_residual_scale=state.residual_scale,
                    missing_sensors=(),
                )
            )
        return tuple(results)

    def score_frame(self, observations: pd.DataFrame) -> pd.DataFrame:
        """Score synchronized rows; output one row per input/constraint pair."""
        self._require_fitted()
        if not isinstance(observations, pd.DataFrame):
            raise TypeError("observations must be a pandas DataFrame")
        rows: list[dict[str, Any]] = []
        for row_index, row in observations.iterrows():
            result = self.score_one(row.to_dict())
            for item in result:
                rows.append(
                    {
                        "row_index": row_index,
                        "constraint_id": item.constraint_id,
                        "target_sensor": item.target_sensor,
                        "scored": item.scored,
                        "target_z": item.target_z,
                        "expected_target_z": item.expected_target_z,
                        "residual": item.residual,
                        "residual_score": item.residual_score,
                        "alarm": item.alarm,
                        "missing_sensors": list(item.missing_sensors),
                    }
                )
        return pd.DataFrame(rows)

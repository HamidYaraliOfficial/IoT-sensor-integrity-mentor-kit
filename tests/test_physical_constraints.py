"""Tests for explicitly configured physics-informed sensor constraints."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.detection.physical_constraints import (
    LinearSensorConstraint,
    PhysicsConstraintMonitor,
)


def _calibration_frame(seed: int = 42, samples: int = 500) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    flow = rng.normal(100.0, 10.0, samples)
    temperature = 30.0 + 0.4 * flow + rng.normal(0.0, 0.4, samples)
    pressure = 5.0 + 0.02 * flow + rng.normal(0.0, 0.03, samples)
    return pd.DataFrame(
        {
            "flow": flow,
            "temperature": temperature,
            "pressure": pressure,
        }
    )


def _monitor() -> PhysicsConstraintMonitor:
    constraints = [
        LinearSensorConstraint(
            constraint_id="flow_to_temperature",
            target_sensor="temperature",
            source_coefficients={"flow": 1.0},
            threshold_sigma=4.0,
        ),
        LinearSensorConstraint(
            constraint_id="flow_to_pressure",
            target_sensor="pressure",
            source_coefficients={"flow": 1.0},
            threshold_sigma=4.0,
        ),
    ]
    return PhysicsConstraintMonitor(min_calibration_samples=50).fit(
        _calibration_frame(),
        constraints,
    )


def test_physics_constraint_monitor_builds_directed_sensor_graph() -> None:
    monitor = _monitor()

    assert monitor.is_fitted
    assert monitor.sensors == ("flow", "pressure", "temperature")
    assert monitor.constraint_ids == ("flow_to_temperature", "flow_to_pressure")
    assert monitor.graph_edges == (
        ("flow", "pressure"),
        ("flow", "temperature"),
    )


def test_physics_constraint_detects_inconsistent_target_sensor() -> None:
    monitor = _monitor()
    normal = monitor.score_one(
        {
            "flow": 100.0,
            "temperature": 70.0,
            "pressure": 7.0,
        }
    )
    altered = monitor.score_one(
        {
            "flow": 100.0,
            "temperature": 105.0,
            "pressure": 7.0,
        }
    )

    normal_temperature = next(x for x in normal if x.constraint_id == "flow_to_temperature")
    altered_temperature = next(x for x in altered if x.constraint_id == "flow_to_temperature")
    altered_pressure = next(x for x in altered if x.constraint_id == "flow_to_pressure")

    assert normal_temperature.scored
    assert normal_temperature.alarm is False
    assert altered_temperature.scored
    assert altered_temperature.alarm is True
    assert altered_temperature.residual_score > normal_temperature.residual_score
    assert altered_pressure.alarm is False


def test_missing_dependency_is_unscored_not_a_normal_or_anomaly_vote() -> None:
    monitor = _monitor()
    results = monitor.score_one(
        {
            "flow": 100.0,
            "temperature": None,
            "pressure": 7.0,
        }
    )

    temperature = next(x for x in results if x.constraint_id == "flow_to_temperature")
    pressure = next(x for x in results if x.constraint_id == "flow_to_pressure")
    assert temperature.scored is False
    assert temperature.alarm is None
    assert temperature.residual_score is None
    assert temperature.missing_sensors == ("temperature",)
    assert pressure.scored is True


def test_graph_rejects_cycles() -> None:
    constraints = [
        LinearSensorConstraint("a_from_b", "a", {"b": 1.0}),
        LinearSensorConstraint("b_from_a", "b", {"a": 1.0}),
    ]
    with pytest.raises(ValueError, match="acyclic"):
        PhysicsConstraintMonitor().fit(
            pd.DataFrame({"a": np.arange(100.0), "b": np.arange(100.0)}),
            constraints,
        )


def test_calibration_rejects_missing_columns_or_too_few_complete_rows() -> None:
    constraint = LinearSensorConstraint("temp_from_flow", "temperature", {"flow": 1.0})
    monitor = PhysicsConstraintMonitor(min_calibration_samples=50)

    with pytest.raises(ValueError, match="missing required sensor columns"):
        monitor.fit(pd.DataFrame({"flow": np.arange(100.0)}), [constraint])

    frame = _calibration_frame()
    frame.loc[:470, "temperature"] = np.nan
    with pytest.raises(ValueError, match="at least 50 finite"):
        monitor.fit(frame, [constraint])


def test_invalid_observations_and_unfitted_monitor_fail_closed() -> None:
    monitor = PhysicsConstraintMonitor()
    with pytest.raises(RuntimeError, match="fit"):
        monitor.score_one({"flow": 100.0})

    fitted = _monitor()
    with pytest.raises(ValueError, match="must be numeric"):
        fitted.score_one({"flow": "invalid", "temperature": 70.0})


def test_score_frame_returns_one_row_per_constraint_and_input_observation() -> None:
    monitor = _monitor()
    report = monitor.score_frame(
        pd.DataFrame(
            [
                {"flow": 100.0, "temperature": 70.0, "pressure": 7.0},
                {"flow": 100.0, "temperature": 105.0, "pressure": 7.0},
            ],
            index=["normal", "inconsistent"],
        )
    )

    assert len(report) == 4
    assert set(report["constraint_id"]) == {"flow_to_temperature", "flow_to_pressure"}
    assert report.loc[
        (report["row_index"] == "inconsistent")
        & (report["constraint_id"] == "flow_to_temperature"),
        "alarm",
    ].item()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"constraint_id": ""},
        {"target_sensor": ""},
        {"source_coefficients": {}},
        {"source_coefficients": {"": 1.0}},
        {"source_coefficients": {"temperature": 1.0}},
        {"source_coefficients": {"flow": float("nan")}},
        {"threshold_sigma": 0.0},
    ],
)
def test_invalid_constraint_configuration_is_rejected(kwargs) -> None:
    values = {
        "constraint_id": "valid",
        "target_sensor": "temperature",
        "source_coefficients": {"flow": 1.0},
        "threshold_sigma": 4.0,
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        LinearSensorConstraint(**values)

def test_constraint_configuration_is_copied_and_immutable():
    coefficients = {"flow": 1}
    constraint = LinearSensorConstraint(
        "temperature_from_flow",
        "temperature",
        coefficients,
        threshold_sigma="4.0",
    )
    coefficients["flow"] = 99.0

    assert constraint.source_coefficients["flow"] == 1.0
    assert constraint.threshold_sigma == 4.0
    with pytest.raises(TypeError):
        constraint.source_coefficients["flow"] = 2.0


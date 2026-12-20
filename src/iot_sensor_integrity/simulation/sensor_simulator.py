"""Deterministic, approximate multi-sensor process and environment simulator."""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from .environment import EnvironmentalProfile


SENSOR_SPECS = {
    "temperature": {"unit": "degC", "minimum": -20.0, "maximum": 120.0},
    "pressure": {"unit": "kPa", "minimum": 60.0, "maximum": 180.0},
    "humidity": {"unit": "%RH", "minimum": 0.0, "maximum": 100.0},
    "flow_rate": {"unit": "L/min", "minimum": 0.0, "maximum": 80.0},
    "liquid_level": {"unit": "%", "minimum": 0.0, "maximum": 100.0},
}


def _apply_sensor_fault(
    values: np.ndarray,
    profile: EnvironmentalProfile,
    *,
    sensor_type: str,
) -> np.ndarray:
    """Apply one explicitly configured operational sensor fault."""
    if profile.fault_sensor_type != sensor_type or profile.fault_mode is None:
        return values

    start = profile.fault_start_index
    if start >= len(values):
        raise ValueError("fault_start_index must be smaller than samples")
    stop = len(values) if profile.fault_duration is None else min(
        len(values), start + profile.fault_duration
    )
    if stop <= start:
        raise ValueError("sensor fault window is empty")

    result = values.copy()
    if profile.fault_mode == "dropout":
        result[start:stop] = np.nan
    elif profile.fault_mode == "stuck":
        anchor = result[start - 1] if start > 0 else result[start]
        result[start:stop] = anchor
    elif profile.fault_mode == "bias":
        result[start:stop] += profile.fault_intensity
    elif profile.fault_mode == "drift":
        ramp = np.linspace(
            profile.fault_intensity / max(stop - start, 1),
            profile.fault_intensity,
            stop - start,
        )
        result[start:stop] += ramp
    return result


def generate_sensor_data(
    samples: int = 1_000,
    *,
    seed: int = 42,
    frequency: str = "1min",
    sensors: Iterable[str] | None = None,
    scenario_id: str = "synthetic-baseline",
    start_time: str | pd.Timestamp = "2025-01-01T00:00:00Z",
    environment: EnvironmentalProfile | None = None,
) -> pd.DataFrame:
    """Generate an approximate, deterministic industrial telemetry stream.

    Environmental profiles control ambient offsets, process-load regime,
    measurement noise, and one sensor fault (dropout, stuck-at, bias, or drift).
    Such conditions are not attacks: labels remain zero unless an attack is
    subsequently applied by the attack generator.

    Physical relations are pedagogical approximations, not calibrated models.
    sample_index records stable acquisition order while received_at represents
    gateway ingress order.
    """
    if samples < 20:
        raise ValueError("samples must be at least 20")
    selected = list(sensors) if sensors is not None else list(SENSOR_SPECS)
    unknown = sorted(set(selected) - set(SENSOR_SPECS))
    if unknown:
        raise ValueError(f"Unsupported sensor types: {', '.join(unknown)}")
    if not selected:
        raise ValueError("At least one sensor must be selected")

    profile = environment or EnvironmentalProfile()
    if (
        profile.fault_sensor_type is not None
        and profile.fault_sensor_type not in selected
    ):
        raise ValueError("fault_sensor_type must be included in selected sensors")
    if profile.regime_change_index is not None and profile.regime_change_index >= samples:
        raise ValueError("regime_change_index must be smaller than samples")

    rng = np.random.default_rng(seed)
    start = pd.Timestamp(start_time)
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")
    times = pd.date_range(start=start, periods=samples, freq=frequency)
    sample_index = np.arange(samples, dtype=int)
    t = sample_index.astype(float)

    load = 0.55 + 0.18 * np.sin(2 * np.pi * t / max(samples, 24)) + 0.05 * np.sin(
        2 * np.pi * t / 90
    )
    load = load * profile.process_load_scale
    if profile.regime_change_index is not None:
        load[profile.regime_change_index:] += profile.regime_load_delta
    load = np.clip(load, 0.1, 0.95)

    noise = profile.noise_scale
    signals = {
        "temperature": (
            24.0 + 5.0 * load
            + profile.ambient_temperature_offset_c
            + 1.2 * np.sin(2 * np.pi * t / 1440)
            + rng.normal(0, 0.22 * noise, samples)
        ),
        "pressure": (
            98.0 + 38.0 * load
            + 2.0 * np.sin(2 * np.pi * t / 180)
            + rng.normal(0, 1.0 * noise, samples)
        ),
        "humidity": (
            48.0 + 7.0 * np.sin(2 * np.pi * t / 720)
            - 2.0 * load
            + profile.ambient_humidity_offset_pct
            + rng.normal(0, 0.8 * noise, samples)
        ),
        "flow_rate": 5.0 + 38.0 * load + rng.normal(0, 1.2 * noise, samples),
        "liquid_level": np.clip(
            52.0 + np.cumsum((load - 0.52) * 0.045)
            + rng.normal(0, 0.12 * noise, samples),
            5.0,
            95.0,
        ),
    }

    records: list[pd.DataFrame] = []
    for sensor_index, sensor_type in enumerate(selected):
        spec = SENSOR_SPECS[sensor_type]
        values = _apply_sensor_fault(
            signals[sensor_type],
            profile,
            sensor_type=sensor_type,
        )
        values = np.where(
            np.isfinite(values),
            np.clip(values, spec["minimum"], spec["maximum"]),
            np.nan,
        )
        sensor_id = f"{sensor_type}-01"
        device_id = f"device-{sensor_type}-01"

        operating_mode = np.where(load > 0.72, "high_load", "normal").astype(object)
        if profile.regime_change_index is not None:
            operating_mode[profile.regime_change_index:] = "regime_shift"

        frame = pd.DataFrame({
            "timestamp": times,
            "received_at": times + pd.Timedelta(1 + sensor_index, unit="s"),
            "event_time": times,
            "sample_index": sample_index,
            "sensor_id": sensor_id,
            "device_id": device_id,
            "sensor_type": sensor_type,
            "value": values.astype(float),
            "unit": spec["unit"],
            "label": np.zeros(samples, dtype=int),
            "attack_type": "normal",
            "attack_event_id": None,
            "scenario_id": scenario_id,
            "operating_mode": operating_mode,
            "sequence_number": sample_index.copy(),
            "source_record_id": [f"{sensor_id}:{i}" for i in sample_index],
            "original_value": values.astype(float),
        })
        records.append(frame)

    return (
        pd.concat(records, ignore_index=True)
        .sort_values(["received_at", "sensor_id", "sample_index"], kind="stable")
        .reset_index(drop=True)
    )

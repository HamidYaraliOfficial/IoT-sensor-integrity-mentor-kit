"""Deterministic, approximate multi-sensor process simulator."""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd


SENSOR_SPECS = {
    "temperature": {"unit": "degC", "minimum": -20.0, "maximum": 120.0},
    "pressure": {"unit": "kPa", "minimum": 60.0, "maximum": 180.0},
    "humidity": {"unit": "%RH", "minimum": 0.0, "maximum": 100.0},
    "flow_rate": {"unit": "L/min", "minimum": 0.0, "maximum": 80.0},
    "liquid_level": {"unit": "%", "minimum": 0.0, "maximum": 100.0},
}


def generate_sensor_data(
    samples: int = 1_000,
    *,
    seed: int = 42,
    frequency: str = "1min",
    sensors: Iterable[str] | None = None,
    scenario_id: str = "synthetic-baseline",
    start_time: str | pd.Timestamp = "2025-01-01T00:00:00Z",
) -> pd.DataFrame:
    """Generate an approximate, deterministic industrial telemetry stream.

    Physical relations are pedagogical approximations, not calibrated models.
    sample_index records stable acquisition order while received_at represents
    gateway ingress order. Replay can therefore retain old payload timestamps
    without changing the order in which the gateway received the messages.
    """
    if samples < 20:
        raise ValueError("samples must be at least 20")
    selected = list(sensors) if sensors is not None else list(SENSOR_SPECS)
    unknown = sorted(set(selected) - set(SENSOR_SPECS))
    if unknown:
        raise ValueError(f"Unsupported sensor types: {', '.join(unknown)}")
    if not selected:
        raise ValueError("At least one sensor must be selected")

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
    load = np.clip(load, 0.1, 0.95)

    signals = {
        "temperature": 24.0 + 5.0 * load + 1.2 * np.sin(2 * np.pi * t / 1440)
        + rng.normal(0, 0.22, samples),
        "pressure": 98.0 + 38.0 * load + 2.0 * np.sin(2 * np.pi * t / 180)
        + rng.normal(0, 1.0, samples),
        "humidity": 48.0 + 7.0 * np.sin(2 * np.pi * t / 720)
        - 2.0 * load + rng.normal(0, 0.8, samples),
        "flow_rate": 5.0 + 38.0 * load + rng.normal(0, 1.2, samples),
        "liquid_level": np.clip(
            52.0 + np.cumsum((load - 0.52) * 0.045) + rng.normal(0, 0.12, samples),
            5.0,
            95.0,
        ),
    }

    records: list[pd.DataFrame] = []
    for sensor_index, sensor_type in enumerate(selected):
        spec = SENSOR_SPECS[sensor_type]
        values = np.clip(signals[sensor_type], spec["minimum"], spec["maximum"])
        sensor_id = f"{sensor_type}-01"
        device_id = f"device-{sensor_type}-01"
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
            "operating_mode": np.where(load > 0.72, "high_load", "normal"),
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

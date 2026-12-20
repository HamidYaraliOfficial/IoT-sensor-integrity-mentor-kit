"""Reproducible, offline attack transformations for synthetic data."""
from __future__ import annotations

import math
from uuid import uuid4

import numpy as np
import pandas as pd


ATTACK_TYPES = (
    "false_data_injection",
    "replay",
    "sensor_freezing",
    "gradual_drift",
    "spike_injection",
    "cross_sensor_inconsistency",
)


def _ordered_sensor_indices(frame: pd.DataFrame, sensor_id: str | None) -> pd.Index:
    candidates = frame.index if sensor_id is None else frame.index[frame["sensor_id"] == sensor_id]
    if "sample_index" in frame.columns:
        candidates = frame.loc[candidates].sort_values("sample_index", kind="stable").index
    return pd.Index(candidates)


def _select_window(
    frame: pd.DataFrame, sensor_id: str | None, start: int, duration: int
) -> tuple[pd.DataFrame, pd.Index]:
    if start < 0:
        raise ValueError("start cannot be negative")
    if duration < 1:
        raise ValueError("duration must be positive")
    working = frame.copy(deep=True)
    candidates = _ordered_sensor_indices(working, sensor_id)
    if len(candidates) < start + duration:
        raise ValueError("Selected sensor does not have enough samples for this window")
    return working, candidates[start : start + duration]


def _mark(frame: pd.DataFrame, selected: pd.Index, attack_type: str, event_id: str) -> None:
    frame.loc[selected, "label"] = 1
    frame.loc[selected, "attack_type"] = attack_type
    frame.loc[selected, "attack_event_id"] = event_id


def apply_attack(
    data: pd.DataFrame,
    attack_type: str,
    *,
    sensor_id: str | None = None,
    start: int = 300,
    duration: int = 60,
    intensity: float = 8.0,
    seed: int = 42,
    event_id: str | None = None,
) -> pd.DataFrame:
    """Return a modified copy; never mutate the original dataframe.

    start refers to stable sample_index order when present. Sorting by
    received_at after a replay therefore cannot shift a later attack window.
    """
    if attack_type not in ATTACK_TYPES:
        raise ValueError(f"Unsupported attack type: {attack_type}")
    if not math.isfinite(intensity):
        raise ValueError("intensity must be finite")
    if event_id is not None and (not event_id.strip() or len(event_id) > 128):
        raise ValueError("event_id must contain 1 to 128 characters")
    required = {
        "sensor_id", "sensor_type", "value", "label", "attack_type",
        "attack_event_id", "event_time", "received_at", "sequence_number",
        "source_record_id", "original_value",
    }
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Input dataset is missing columns: {', '.join(sorted(missing))}")
    frame, selected = _select_window(data, sensor_id, start, duration)
    if len(selected) == 0:
        raise ValueError("No samples selected")
    resolved_event_id = event_id or f"evt-{attack_type}-{uuid4().hex[:12]}"
    rng = np.random.default_rng(seed)
    target_sensor = frame.loc[selected[0], "sensor_id"]
    sensor_rows = _ordered_sensor_indices(frame, str(target_sensor))
    position_map = {index: position for position, index in enumerate(sensor_rows)}
    positions = [position_map[index] for index in selected]

    if attack_type == "false_data_injection":
        frame.loc[selected, "value"] = frame.loc[selected, "value"].astype(float) + intensity

    elif attack_type == "replay":
        first_position = positions[0]
        source_end = first_position - duration
        if source_end < 0:
            raise ValueError("Replay needs an earlier source block; increase start")
        source_positions = np.arange(source_end, source_end + duration)
        source_rows = sensor_rows[source_positions]
        target_rows = list(selected)
        for column in (
            "value", "timestamp", "event_time", "sequence_number", "source_record_id"
        ):
            frame.loc[target_rows, column] = frame.loc[source_rows, column].to_numpy()
        # received_at and sample_index intentionally remain the target arrival slot.

    elif attack_type == "sensor_freezing":
        frozen_value = float(frame.loc[selected[0], "value"])
        frame.loc[selected, "value"] = frozen_value

    elif attack_type == "gradual_drift":
        ramp = np.linspace(0.0, intensity, len(selected), dtype=float)
        frame.loc[selected, "value"] = (
            frame.loc[selected, "value"].to_numpy(dtype=float) + ramp
        )

    elif attack_type == "spike_injection":
        spike_count = max(1, min(5, len(selected) // 10))
        offsets = rng.choice(len(selected), size=spike_count, replace=False)
        spike_rows = selected[offsets]
        signs = rng.choice(np.array([-1.0, 1.0]), size=spike_count)
        frame.loc[spike_rows, "value"] = (
            frame.loc[spike_rows, "value"].to_numpy(dtype=float) + signs * intensity
        )
        selected = pd.Index(spike_rows)

    elif attack_type == "cross_sensor_inconsistency":
        frame.loc[selected, "value"] = (
            frame.loc[selected, "value"].to_numpy(dtype=float) + intensity * 1.5
        )

    _mark(frame, selected, attack_type, resolved_event_id)
    frame["attack_event_id"] = frame["attack_event_id"].astype("object")
    sort_columns = ["received_at", "sensor_id"]
    if "sample_index" in frame.columns:
        sort_columns.append("sample_index")
    return frame.sort_values(sort_columns, kind="stable").reset_index(drop=True)

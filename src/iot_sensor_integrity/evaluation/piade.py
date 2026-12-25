"""Deterministic adapter for the public PIADE packaging-machine dataset.

This adapter labels operational loss states, not cyberattacks. The label policy
is explicit and configurable so process-monitoring results cannot be confused
with security-attack ground truth.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

PIADE_DOI = "10.5281/zenodo.7071747"
PIADE_RECORD_URL = "https://zenodo.org/records/7071747"


_REQUIRED_COLUMNS = {
    "interval_start",
    "equipment_ID",
    "alarm",
    "type",
    "start",
    "end",
    "elapsed",
}


def prepare_piade_cross_device_frames(
    raw_data: pd.DataFrame,
    *,
    source_device_id: str,
    target_device_id: str,
    channels: Sequence[str] = ("pi", "po", "speed"),
    healthy_states: Sequence[str] = ("production",),
    impairment_states: Sequence[str] = ("downtime", "performance_loss"),
    min_reference_samples: int = 30,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, str], dict[str, Any]]:
    """Convert PIADE raw intervals into the three Cross-Domain runner inputs.

    A source machine's healthy production intervals define calibration. The
    target machine's operational-loss intervals form binary ground truth:
    downtime and performance_loss are positive; scheduled_downtime and idle
    remain negative. This is an operational anomaly definition, not an attack.
    """
    if not isinstance(raw_data, pd.DataFrame):
        raise TypeError("raw_data must be a pandas DataFrame")
    if raw_data.empty:
        raise ValueError("PIADE raw_data cannot be empty")
    missing = _REQUIRED_COLUMNS - set(raw_data.columns)
    normalized_channels = tuple(str(channel).strip() for channel in channels)
    if missing:
        raise ValueError(f"PIADE raw data is missing columns: {', '.join(sorted(missing))}")
    if not normalized_channels or len(set(normalized_channels)) != len(normalized_channels):
        raise ValueError("channels must be a non-empty sequence of unique column names")
    missing_channels = set(normalized_channels) - set(raw_data.columns)
    if missing_channels:
        raise ValueError(f"PIADE channels are missing: {', '.join(sorted(missing_channels))}")
    if (
        isinstance(min_reference_samples, bool)
        or not isinstance(min_reference_samples, int)
        or min_reference_samples < 5
    ):
        raise ValueError("min_reference_samples must be an integer of at least five")

    source_id = str(source_device_id).strip()
    target_id = str(target_device_id).strip()
    if not source_id or not target_id:
        raise ValueError("source_device_id and target_device_id must be non-empty")
    if source_id == target_id:
        raise ValueError("source and target device IDs must differ")

    healthy = {str(item).strip().casefold() for item in healthy_states}
    impaired = {str(item).strip().casefold() for item in impairment_states}
    if not healthy or not impaired or healthy.intersection(impaired):
        raise ValueError("healthy_states and impairment_states must be non-empty and disjoint")

    frame = raw_data.copy(deep=True).reset_index(drop=True)
    frame["raw_row_id"] = np.arange(len(frame), dtype=np.int64)
    frame["equipment_ID"] = frame["equipment_ID"].astype(str).str.strip()
    frame["state_normalized"] = frame["type"].astype(str).str.strip().str.casefold()
    # PIADE exports can mix equivalent timestamp representations across rows.
    # Explicit mixed-format parsing avoids pandas' first-value format inference
    # rejecting otherwise valid values while preserving strict NaT validation.
    frame["interval_start"] = pd.to_datetime(
        frame["interval_start"], format="mixed", utc=True, errors="coerce"
    )
    frame["start"] = pd.to_datetime(
        frame["start"], format="mixed", utc=True, errors="coerce"
    )
    frame["end"] = pd.to_datetime(
        frame["end"], format="mixed", utc=True, errors="coerce"
    )
    if frame["interval_start"].isna().any():
        raise ValueError("PIADE interval_start must contain valid timestamps")
    if frame[["start", "end"]].isna().any().any():
        raise ValueError("PIADE interval start/end fields must contain valid timestamps")
    if (frame["end"] < frame["start"]).any():
        raise ValueError("PIADE interval end must not precede interval start")
    if frame["equipment_ID"].str.strip().eq("").any():
        raise ValueError("PIADE equipment_ID must be non-empty")

    devices = set(frame["equipment_ID"].unique())
    if source_id not in devices or target_id not in devices:
        raise ValueError(
            f"source and target devices must exist in the data; available={sorted(devices)}"
        )

    for channel in normalized_channels:
        if frame[channel].map(lambda value: isinstance(value, bool)).any():
            raise ValueError(f"PIADE channel {channel!r} contains boolean values")
        frame[channel] = pd.to_numeric(frame[channel], errors="coerce")

    source_rows = frame.loc[
        (frame["equipment_ID"] == source_id) & frame["state_normalized"].isin(healthy)
    ].sort_values(["interval_start", "raw_row_id"], kind="stable")
    target_rows = frame.loc[
        frame["equipment_ID"] == target_id
    ].sort_values(["interval_start", "raw_row_id"], kind="stable")
    if source_rows.empty or target_rows.empty:
        raise ValueError("source and target device selections cannot be empty")

    target_is_impaired = target_rows["state_normalized"].isin(impaired).to_numpy(dtype=bool)
    target_states = target_rows["state_normalized"].to_numpy(dtype=str)
    target_alarms = target_rows["alarm"].fillna("").astype(str).str.strip().to_numpy()
    event_ids: list[str | None] = []
    event_number = 0
    active_event: str | None = None
    previous_positive = False
    previous_state: str | None = None
    previous_interval_end: pd.Timestamp | None = None
    max_event_gap = pd.Timedelta(seconds=60)
    target_starts = target_rows["start"].tolist()
    target_ends = target_rows["end"].tolist()

    for is_positive, state, alarm, interval_start, interval_end in zip(
        target_is_impaired,
        target_states,
        target_alarms,
        target_starts,
        target_ends,
        strict=True,
    ):
        if not is_positive:
            active_event = None
            event_ids.append(None)
            previous_positive = False
            previous_state = state
            previous_interval_end = interval_end
            continue
        is_contiguous = (
            previous_interval_end is not None
            and interval_start <= previous_interval_end + max_event_gap
        )
        # Alarm-code changes can describe a changing stop reason inside one
        # continuous interruption. They do not split an event by themselves.
        # An operational event is one contiguous run of positive intervals
        # with the same impairment state and at most a 60-second gap.
        if (
            not previous_positive
            or state != previous_state
            or not is_contiguous
            or active_event is None
        ):
            event_number += 1
            active_event = f"{target_id}:operational-event-{event_number:06d}"
        event_ids.append(active_event)
        previous_positive = True
        previous_state = state
        previous_interval_end = interval_end

    scenario_ids: list[str] = []
    scenario_number = 0
    previous_scenario_end: pd.Timestamp | None = None
    for interval_start, interval_end in zip(target_starts, target_ends, strict=True):
        if (
            previous_scenario_end is None
            or interval_start > previous_scenario_end + max_event_gap
        ):
            scenario_number += 1
        scenario_ids.append(
            f"{target_id}:continuous-segment-{scenario_number:06d}"
        )
        previous_scenario_end = interval_end

    source_records: list[dict[str, Any]] = []
    target_records: list[dict[str, Any]] = []
    truth_records: list[dict[str, Any]] = []
    sensor_mapping: dict[str, str] = {}

    for channel in normalized_channels:
        source_sensor = f"{source_id}.{channel}"
        target_sensor = f"{target_id}.{channel}"
        sensor_mapping[target_sensor] = source_sensor
        source_values = source_rows[channel].replace([np.inf, -np.inf], np.nan).dropna()
        if len(source_values) < min_reference_samples:
            raise ValueError(
                f"source device {source_id!r} channel {channel!r} has {len(source_values)} "
                f"finite healthy samples; at least {min_reference_samples} are required"
            )
        source_records.extend(
            {"sensor_id": source_sensor, "value": float(value), "label": 0}
            for value in source_values.to_numpy(dtype=float)
        )

        for row, is_positive, event_id, scenario_id in zip(
            target_rows.itertuples(index=False),
            target_is_impaired,
            event_ids,
            scenario_ids,
            strict=True,
        ):
            raw_id = int(row.raw_row_id)
            record_id = f"{target_id}:{raw_id}:{channel}"
            value = getattr(row, channel)
            numeric_value = float(value) if pd.notna(value) and np.isfinite(value) else np.nan
            target_records.append(
                {
                    "record_id": record_id,
                    "sensor_id": target_sensor,
                    "value": numeric_value,
                    "event_time": row.interval_start,
                    "scenario_id": scenario_id,
                }
            )
            truth_records.append(
                {
                    "record_id": record_id,
                    "label": int(is_positive),
                    "attack_event_id": event_id,
                    "attack_type": row.state_normalized,
                }
            )

    source_reference = pd.DataFrame(source_records)
    target_measurements = pd.DataFrame(target_records)
    target_ground_truth = pd.DataFrame(truth_records)
    metadata = {
        "dataset_id": f"piade-doi-{PIADE_DOI}",
        "doi": PIADE_DOI,
        "license": "CC-BY-4.0",
        "record_url": PIADE_RECORD_URL,
        "domain": "industrial packaging process",
        "source_device_id": source_id,
        "target_device_id": target_id,
        "channels": list(normalized_channels),
        "healthy_states": sorted(healthy),
        "impairment_states": sorted(impaired),
        "excluded_operational_states": sorted(
            set(frame["state_normalized"].unique()) - healthy - impaired
        ),
        "label_semantics": (
            "operational impairment: downtime or performance_loss; "
            "not a cybersecurity attack label"
        ),
        "source_raw_rows": int(len(source_rows)),
        "target_raw_rows": int(len(target_rows)),
        "source_reference_rows": int(len(source_reference)),
        "target_measurement_rows": int(len(target_measurements)),
        "target_positive_rows": int(target_ground_truth["label"].sum()),
        "target_event_count": int(target_ground_truth["attack_event_id"].nunique()),
        "continuous_segment_count": int(len(set(scenario_ids))),
        "event_grouping": (
            "one event is a contiguous sequence of positive intervals with the same "
            "operational impairment state and no more than 60 seconds between the "
            "previous interval end and next interval start; non-positive intervals, "
            "state changes, or larger gaps end an event; alarm-code changes alone "
            "do not split the event"
        ),
        "timestamp_basis": "interval_start",
    }
    return (
        source_reference,
        target_measurements,
        target_ground_truth,
        sensor_mapping,
        metadata,
    )

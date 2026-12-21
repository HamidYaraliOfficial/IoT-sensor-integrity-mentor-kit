"""Event-level evaluation on gateway receive time with one-to-one interval matching."""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from .metrics import multiclass_metrics


def _mode_or_none(values: Sequence[Any]) -> Any | None:
    valid = [value for value in values if pd.notna(value)]
    if not valid:
        return None
    counts = Counter(valid)
    return sorted(counts, key=lambda value: (-counts[value], str(value)))[0]


def _matched_multiclass_report(
    matches: list[dict[str, Any]],
    *,
    actual_key: str,
    predicted_key: str,
) -> dict[str, Any]:
    """Summarize class labels only for detected events with both labels available."""
    pairs = [
        (str(item[actual_key]), str(item[predicted_key]))
        for item in matches
        if item.get(actual_key) is not None and item.get(predicted_key) is not None
    ]
    return {
        "scope": "matched_events_with_non_null_ground_truth_and_model_prediction",
        "evaluated_event_count": len(pairs),
        "metrics": (
            multiclass_metrics(
                [actual for actual, _ in pairs],
                [predicted for _, predicted in pairs],
            )
            if pairs else None
        ),
    }


def _merge_intervals(intervals: list[tuple[pd.Timestamp, pd.Timestamp]]) -> float:
    """Return union duration in seconds for possibly overlapping intervals."""
    if not intervals:
        return 0.0
    ordered = sorted(intervals, key=lambda item: item[0])
    start, end = ordered[0]
    duration = 0.0
    for next_start, next_end in ordered[1:]:
        if next_start <= end:
            end = max(end, next_end)
        else:
            duration += max(0.0, (end - start).total_seconds())
            start, end = next_start, next_end
    duration += max(0.0, (end - start).total_seconds())
    return duration


def _prediction_episodes(
    frame: pd.DataFrame,
    *,
    timeline_column: str,
    merge_gap_seconds: float,
    group_columns: list[str],
) -> list[dict[str, Any]]:
    episodes: list[dict[str, Any]] = []
    grouping = group_columns[0] if len(group_columns) == 1 else group_columns
    for group_key, stream in frame.groupby(grouping, sort=True, dropna=False):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        stream = stream.sort_values(timeline_column, kind="stable").reset_index(drop=True)
        alarm_positions = np.flatnonzero(stream["prediction"].to_numpy(dtype=bool))
        if alarm_positions.size == 0:
            continue
        alarm_groups: list[list[int]] = [[int(alarm_positions[0])]]
        times = stream[timeline_column].tolist()
        for raw_position in alarm_positions[1:]:
            position = int(raw_position)
            previous = alarm_groups[-1][-1]
            adjacent_rows = position == previous + 1
            gap = (times[position] - times[previous]).total_seconds()
            if adjacent_rows or 0 <= gap <= merge_gap_seconds:
                alarm_groups[-1].append(position)
            else:
                alarm_groups.append([position])
        for positions in alarm_groups:
            selected = stream.iloc[positions]
            record = {
                column: value for column, value in zip(group_columns, group_key, strict=True)
            }
            record.update({
                "start": selected[timeline_column].min(),
                "end": selected[timeline_column].max(),
                "source_positions": selected["_source_position"].astype(int).tolist(),
            })
            episodes.append(record)
    return sorted(
        episodes,
        key=lambda item: (
            str(item.get("scenario_id", "")),
            str(item["sensor_id"]),
            item["start"],
        ),
    )


def event_metrics(
    data: pd.DataFrame,
    predictions: Sequence[int] | pd.Series | np.ndarray,
    *,
    tolerance_seconds: float = 0.0,
    merge_gap_seconds: float = 0.0,
    predicted_attack_types: Sequence[str] | pd.Series | None = None,
    predicted_sensor_ids: Sequence[str] | pd.Series | None = None,
    timeline_column: str | None = None,
) -> dict[str, Any]:
    """Evaluate point alarms and one-to-one event matches using receive time.

    received_at is the default event clock whenever present; otherwise event_time
    is used. This is deliberate for replay: stale device timestamps remain
    evidence but cannot move a packet back into the past at the gateway.

    Predictions and optional type/sensor outputs must be independent model
    outputs aligned positionally with data. Ground-truth fields are not used
    as predictions.
    """
    required = {"sensor_id", "event_time", "attack_event_id", "label"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if data.empty:
        raise ValueError("data cannot be empty")
    if len(predictions) != len(data):
        raise ValueError("predictions length must match data length")
    if not np.isfinite(tolerance_seconds) or tolerance_seconds < 0:
        raise ValueError("tolerance_seconds must be finite and non-negative")
    if not np.isfinite(merge_gap_seconds) or merge_gap_seconds < 0:
        raise ValueError("merge_gap_seconds must be finite and non-negative")

    clock = timeline_column or ("received_at" if "received_at" in data.columns else "event_time")
    if clock not in data.columns:
        raise ValueError(f"timeline_column '{clock}' is not present in data")
    prediction_array = np.asarray(predictions)
    if prediction_array.ndim != 1 or not np.isin(
        prediction_array, [0, 1, False, True]
    ).all():
        raise ValueError("predictions must be a one-dimensional binary sequence")

    frame = data.copy(deep=True).reset_index(drop=True)
    frame["_source_position"] = np.arange(len(frame), dtype=int)
    frame["prediction"] = prediction_array.astype(bool)
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")
    frame["_timeline"] = pd.to_datetime(frame[clock], utc=True, errors="raise")
    frame["label"] = pd.to_numeric(frame["label"], errors="raise").astype(int)
    if not frame["label"].isin([0, 1]).all():
        raise ValueError("label must contain only 0 or 1")

    if predicted_attack_types is not None:
        if len(predicted_attack_types) != len(frame):
            raise ValueError("predicted_attack_types length must match data")
        frame["_predicted_attack_type"] = list(predicted_attack_types)
    if predicted_sensor_ids is not None:
        if len(predicted_sensor_ids) != len(frame):
            raise ValueError("predicted_sensor_ids length must match data")
        frame["_predicted_sensor_id"] = list(predicted_sensor_ids)

    has_scenario = "scenario_id" in frame.columns
    group_columns = ["sensor_id"] + (["scenario_id"] if has_scenario else [])
    event_group_columns = ["attack_event_id", *group_columns]
    attack_rows = frame.loc[
        frame["label"].eq(1) & frame["attack_event_id"].notna()
    ].copy()
    ground_truth: list[dict[str, Any]] = []
    for key, event in attack_rows.groupby(event_group_columns, sort=True, dropna=False):
        if not isinstance(key, tuple):
            key = (key,)
        event_id = key[0]
        group_values = dict(zip(group_columns, key[1:], strict=True))
        actual_type = (
            _mode_or_none(event["attack_type"].tolist())
            if "attack_type" in event else None
        )
        ground_truth.append({
            "event_id": str(event_id),
            **group_values,
            "start": event["_timeline"].min(),
            "end": event["_timeline"].max(),
            "device_event_start": event["event_time"].min(),
            "device_event_end": event["event_time"].max(),
            "actual_attack_type": actual_type,
        })
    ground_truth.sort(
        key=lambda item: (
            str(item.get("scenario_id", "")),
            str(item["sensor_id"]),
            item["start"],
        )
    )

    predicted_events = _prediction_episodes(
        frame,
        timeline_column="_timeline",
        merge_gap_seconds=float(merge_gap_seconds),
        group_columns=group_columns,
    )
    used_predictions: set[int] = set()
    matches: list[dict[str, Any]] = []
    tolerance = pd.Timedelta(float(tolerance_seconds), unit="s")

    for gt in ground_truth:
        candidates = [
            (index, episode)
            for index, episode in enumerate(predicted_events)
            if index not in used_predictions
            and episode["sensor_id"] == gt["sensor_id"]
            and episode.get("scenario_id") == gt.get("scenario_id")
            and episode["start"] <= gt["end"] + tolerance
            and episode["end"] >= gt["start"] - tolerance
        ]
        if not candidates:
            continue
        pred_index, episode = min(
            candidates,
            key=lambda item: abs((item[1]["start"] - gt["start"]).total_seconds()),
        )
        used_predictions.add(pred_index)
        episode_rows = frame.iloc[episode["source_positions"]]
        in_event = episode_rows.loc[
            episode_rows["_timeline"].between(gt["start"], gt["end"])
        ]
        detection_time = (
            in_event["_timeline"].min() if not in_event.empty else gt["start"]
        )
        delay = max(0.0, (detection_time - gt["start"]).total_seconds())

        predicted_type = None
        type_correct = None
        if predicted_attack_types is not None:
            predicted_type = _mode_or_none(episode_rows["_predicted_attack_type"].tolist())
            type_correct = bool(
                predicted_type is not None
                and gt["actual_attack_type"] is not None
                and predicted_type == gt["actual_attack_type"]
            )

        predicted_sensor = None
        sensor_correct = None
        if predicted_sensor_ids is not None:
            predicted_sensor = _mode_or_none(episode_rows["_predicted_sensor_id"].tolist())
            sensor_correct = bool(
                predicted_sensor is not None and predicted_sensor == gt["sensor_id"]
            )

        start_error = float((episode["start"] - gt["start"]).total_seconds())
        end_error = float((episode["end"] - gt["end"]).total_seconds())
        matches.append({
            "event_id": gt["event_id"],
            "sensor_id": str(gt["sensor_id"]),
            "scenario_id": gt.get("scenario_id"),
            "predicted_sensor_id": predicted_sensor,
            "actual_attack_type": gt["actual_attack_type"],
            "predicted_attack_type": predicted_type,
            "attack_type_correct": type_correct,
            "sensor_id_correct": sensor_correct,
            "detection_delay_seconds": delay,
            "receive_event_start": gt["start"].isoformat(),
            "receive_event_end": gt["end"].isoformat(),
            "device_event_start": gt["device_event_start"].isoformat(),
            "device_event_end": gt["device_event_end"].isoformat(),
            "predicted_event_start": episode["start"].isoformat(),
            "predicted_event_end": episode["end"].isoformat(),
            "start_boundary_error_seconds": start_error,
            "end_boundary_error_seconds": end_error,
        })

    event_count = len(ground_truth)
    predicted_event_count = len(predicted_events)
    detected_events = len(matches)
    false_alarm_events = predicted_event_count - len(used_predictions)
    event_precision = detected_events / predicted_event_count if predicted_event_count else 0.0
    event_recall = detected_events / event_count if event_count else 0.0
    event_f1 = (
        2 * event_precision * event_recall / (event_precision + event_recall)
        if event_precision + event_recall else 0.0
    )
    delays = [float(item["detection_delay_seconds"]) for item in matches]
    normal_points = int(frame["label"].eq(0).sum())
    false_alarm_points = int((frame["prediction"] & frame["label"].eq(0)).sum())

    total_duration_seconds = 0.0
    attack_duration_seconds = 0.0
    grouping = group_columns[0] if len(group_columns) == 1 else group_columns
    for group_key, stream in frame.groupby(grouping, sort=True, dropna=False):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        if len(group_key) == 1:
            sensor_key = group_key[0]
            scenario_key = None
        else:
            sensor_key, scenario_key = group_key
        total_duration_seconds += max(
            0.0,
            (stream["_timeline"].max() - stream["_timeline"].min()).total_seconds(),
        )
        sensor_events = [
            (event["start"], event["end"])
            for event in ground_truth
            if event["sensor_id"] == sensor_key
            and event.get("scenario_id") == scenario_key
        ]
        attack_duration_seconds += _merge_intervals(sensor_events)

    normal_hours = max(0.0, total_duration_seconds - attack_duration_seconds) / 3600.0
    result: dict[str, Any] = {
        "event_clock": clock,
        "event_count": event_count,
        "predicted_event_count": predicted_event_count,
        "detected_events": detected_events,
        "missed_events": event_count - detected_events,
        "false_alarm_events": false_alarm_events,
        "event_precision": event_precision,
        "event_recall": event_recall,
        "event_f1": event_f1,
        "mean_detection_delay_seconds": float(np.mean(delays)) if delays else 0.0,
        "median_detection_delay_seconds": float(np.median(delays)) if delays else 0.0,
        "false_alarm_points": false_alarm_points,
        "false_alarm_rate_per_normal_point": (
            false_alarm_points / normal_points if normal_points else 0.0
        ),
        "normal_observation_sensor_hours": normal_hours,
        "false_alarms_per_sensor_hour": (
            false_alarm_events / normal_hours if normal_hours > 0 else 0.0
        ),
        "exposure_unit": "sensor-hour; summed across sensor/scenario streams",
        # Backward-compatible aliases. These are sensor-hour rates, not wall-clock hours.
        "normal_observation_hours": normal_hours,
        "false_alarms_per_hour": (
            false_alarm_events / normal_hours if normal_hours > 0 else 0.0
        ),
        "event_matches": matches,
    }
    def _boundary_summary(field: str) -> dict[str, float] | None:
        errors = np.asarray([item[field] for item in matches], dtype=float)
        if errors.size == 0:
            return None
        return {
            "mean_signed_seconds": float(np.mean(errors)),
            "mean_absolute_seconds": float(np.mean(np.abs(errors))),
            "median_absolute_seconds": float(np.median(np.abs(errors))),
        }

    result["event_boundary_metrics"] = {
        "time_basis": clock,
        "scope": "matched_events_only",
        "matched_event_count": len(matches),
        "start": _boundary_summary("start_boundary_error_seconds"),
        "end": _boundary_summary("end_boundary_error_seconds"),
    }
    if predicted_attack_types is not None:
        type_results = [item["attack_type_correct"] for item in matches]
        result["attack_type_accuracy"] = (
            float(np.mean(type_results)) if type_results else 0.0
        )
        result["attack_type_classification"] = _matched_multiclass_report(
            matches,
            actual_key="actual_attack_type",
            predicted_key="predicted_attack_type",
        )
    if predicted_sensor_ids is not None:
        sensor_results = [item["sensor_id_correct"] for item in matches]
        result["sensor_id_accuracy"] = (
            float(np.mean(sensor_results)) if sensor_results else 0.0
        )
        result["sensor_id_classification"] = _matched_multiclass_report(
            matches,
            actual_key="sensor_id",
            predicted_key="predicted_sensor_id",
        )
    return result

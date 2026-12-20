"""Event-level evaluation with interval matching and false-alarm exposure.

The evaluator separates point alarms from predicted alarm episodes. It matches
predicted episodes to labelled events one-to-one, per sensor, using a fixed
time tolerance. It does not infer predicted attack types or sensors from
ground-truth metadata.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd


def _mode_or_none(values: Sequence[Any]) -> Any | None:
    valid = [value for value in values if pd.notna(value)]
    if not valid:
        return None
    counts = Counter(valid)
    return sorted(counts, key=lambda value: (-counts[value], str(value)))[0]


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
    merge_gap_seconds: float,
) -> list[dict[str, Any]]:
    episodes: list[dict[str, Any]] = []
    for sensor_id, sensor_frame in frame.groupby("sensor_id", sort=True):
        sensor_frame = sensor_frame.sort_values("event_time").reset_index(drop=True)
        alarm_positions = np.flatnonzero(sensor_frame["prediction"].to_numpy(dtype=bool))
        if alarm_positions.size == 0:
            continue
        groups: list[list[int]] = [[int(alarm_positions[0])]]
        times = sensor_frame["event_time"].tolist()
        for raw_position in alarm_positions[1:]:
            position = int(raw_position)
            previous = groups[-1][-1]
            adjacent_rows = position == previous + 1
            gap = (times[position] - times[previous]).total_seconds()
            if adjacent_rows or gap <= merge_gap_seconds:
                groups[-1].append(position)
            else:
                groups.append([position])
        for positions in groups:
            selected = sensor_frame.iloc[positions]
            episodes.append({
                "sensor_id": sensor_id,
                "start": selected["event_time"].min(),
                "end": selected["event_time"].max(),
                "source_positions": selected["_source_position"].astype(int).tolist(),
            })
    return sorted(episodes, key=lambda item: (str(item["sensor_id"]), item["start"]))


def event_metrics(
    data: pd.DataFrame,
    predictions: Sequence[int] | pd.Series | np.ndarray,
    *,
    tolerance_seconds: float = 0.0,
    merge_gap_seconds: float = 0.0,
    predicted_attack_types: Sequence[str] | pd.Series | None = None,
    predicted_sensor_ids: Sequence[str] | pd.Series | None = None,
) -> dict[str, Any]:
    """Evaluate point alarms and one-to-one event matches.

    Parameters
    ----------
    data:
        Labelled observations with sensor_id, event_time, attack_event_id and
        binary label. attack_type is used only as event ground truth.
    predictions:
        Binary point-level predictions aligned positionally with data.
    tolerance_seconds:
        Symmetric matching tolerance around each labelled event interval.
    merge_gap_seconds:
        Merge alarm runs on the same sensor when the interval between alarms
        is no larger than this value. Adjacent rows are always one run.
    predicted_attack_types:
        Optional model outputs aligned to data. Majority prediction in a matched
        alarm episode is compared with the labelled attack_type.
    predicted_sensor_ids:
        Optional model outputs for affected-sensor identification. This is
        evaluated independently from the source sensor stream.

    Notes
    -----
    A predicted type or sensor is never copied from attack_type or sensor_id.
    False alarms per hour use the observed stream duration after subtracting
    the union of labelled attack intervals. The result is a simple exposure
    rate; irregular sampling and censoring should be reported separately.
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

    prediction_array = np.asarray(predictions)
    if prediction_array.ndim != 1 or not np.isin(prediction_array, [0, 1, False, True]).all():
        raise ValueError("predictions must be a one-dimensional binary sequence")

    frame = data.copy(deep=True).reset_index(drop=True)
    frame["_source_position"] = np.arange(len(frame), dtype=int)
    frame["prediction"] = prediction_array.astype(bool)
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")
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

    attack_rows = frame.loc[
        frame["label"].eq(1) & frame["attack_event_id"].notna()
    ].copy()
    ground_truth: list[dict[str, Any]] = []
    group_columns = ["attack_event_id", "sensor_id"]
    for (event_id, sensor_id), event in attack_rows.groupby(group_columns, sort=True):
        actual_type = _mode_or_none(event["attack_type"].tolist()) if "attack_type" in event else None
        ground_truth.append({
            "event_id": str(event_id),
            "sensor_id": sensor_id,
            "start": event["event_time"].min(),
            "end": event["event_time"].max(),
            "actual_attack_type": actual_type,
        })
    ground_truth.sort(key=lambda item: (str(item["sensor_id"]), item["start"]))

    predicted_events = _prediction_episodes(frame, merge_gap_seconds=merge_gap_seconds)
    used_predictions: set[int] = set()
    matches: list[dict[str, Any]] = []
    tolerance = pd.Timedelta(seconds=float(tolerance_seconds))

    for gt in ground_truth:
        candidates = [
            (index, episode)
            for index, episode in enumerate(predicted_events)
            if index not in used_predictions
            and episode["sensor_id"] == gt["sensor_id"]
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
        source_positions = episode["source_positions"]
        episode_rows = frame.iloc[source_positions]
        in_event = episode_rows.loc[
            episode_rows["event_time"].between(gt["start"], gt["end"])
        ]
        if in_event.empty:
            # A tolerance-only match is detectable, but its delay is zero by convention.
            detection_time = gt["start"]
        else:
            detection_time = in_event["event_time"].min()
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
            sensor_correct = bool(predicted_sensor is not None and predicted_sensor == gt["sensor_id"])

        matches.append({
            "event_id": gt["event_id"],
            "sensor_id": str(gt["sensor_id"]),
            "predicted_sensor_id": predicted_sensor,
            "actual_attack_type": gt["actual_attack_type"],
            "predicted_attack_type": predicted_type,
            "attack_type_correct": type_correct,
            "sensor_id_correct": sensor_correct,
            "detection_delay_seconds": delay,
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
    for sensor_id, stream in frame.groupby("sensor_id", sort=True):
        total_duration_seconds += max(
            0.0, (stream["event_time"].max() - stream["event_time"].min()).total_seconds()
        )
        sensor_events = [
            (event["start"], event["end"])
            for event in ground_truth if event["sensor_id"] == sensor_id
        ]
        attack_duration_seconds += _merge_intervals(sensor_events)
    normal_hours = max(0.0, total_duration_seconds - attack_duration_seconds) / 3600.0

    result: dict[str, Any] = {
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
        "normal_observation_hours": normal_hours,
        "false_alarms_per_hour": false_alarm_events / normal_hours if normal_hours > 0 else 0.0,
        "event_matches": matches,
    }
    if predicted_attack_types is not None:
        type_results = [item["attack_type_correct"] for item in matches]
        result["attack_type_accuracy"] = (
            float(np.mean(type_results)) if type_results else 0.0
        )
    if predicted_sensor_ids is not None:
        sensor_results = [item["sensor_id_correct"] for item in matches]
        result["sensor_id_accuracy"] = (
            float(np.mean(sensor_results)) if sensor_results else 0.0
        )
    return result

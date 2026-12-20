"""Event-level metrics for attacks in labelled sensor time series."""

from __future__ import annotations

import pandas as pd


def event_metrics(
    data: pd.DataFrame,
    predictions: pd.Series,
) -> dict[str, float | int]:
    """Evaluate whether predicted points overlap known attack events.

    Event matching is per sensor and requires at least one predicted point in
    the labelled event interval. Prediction indices must align with data.
    """
    required = {"sensor_id", "event_time", "attack_event_id", "label"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if len(predictions) != len(data):
        raise ValueError("predictions length must match data length")
    predicted = pd.Series(predictions.to_numpy(), index=data.index).astype(bool)
    frame = data.copy(deep=True)
    frame["prediction"] = predicted
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")

    attack_rows = frame.loc[
        frame["label"].astype(int).eq(1) & frame["attack_event_id"].notna()
    ]
    event_groups = list(attack_rows.groupby(["attack_event_id", "sensor_id"], sort=True))
    detected = 0
    delays: list[float] = []
    for (_, sensor_id), event in event_groups:
        start = event["event_time"].min()
        end = event["event_time"].max()
        stream = frame.loc[
            frame["sensor_id"].eq(sensor_id)
            & frame["event_time"].between(start, end)
            & frame["prediction"]
        ]
        if not stream.empty:
            detected += 1
            delays.append(float((stream["event_time"].min() - start).total_seconds()))

    event_count = len(event_groups)
    event_recall = detected / event_count if event_count else 0.0
    false_alarm_points = int((frame["prediction"] & frame["label"].astype(int).eq(0)).sum())
    normal_points = int(frame["label"].astype(int).eq(0).sum())
    return {
        "event_count": event_count,
        "detected_events": detected,
        "missed_events": event_count - detected,
        "event_recall": event_recall,
        "mean_detection_delay_seconds": sum(delays) / len(delays) if delays else 0.0,
        "median_detection_delay_seconds": (
            float(pd.Series(delays).median()) if delays else 0.0
        ),
        "false_alarm_points": false_alarm_points,
        "false_alarm_rate_per_normal_point": (
            false_alarm_points / normal_points if normal_points else 0.0
        ),
    }

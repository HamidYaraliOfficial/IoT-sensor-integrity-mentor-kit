from __future__ import annotations

import pandas as pd

from iot_sensor_integrity.evaluation.event_metrics import event_metrics


def test_event_metrics_default_to_received_at_when_available():
    rows = pd.DataFrame({
        "sensor_id": ["s1"] * 6,
        "scenario_id": ["scenario-a"] * 6,
        "event_time": pd.date_range("2025-01-01T00:00:00Z", periods=6, freq="min"),
        "received_at": pd.date_range("2025-01-01T00:00:01Z", periods=6, freq="min"),
        "attack_event_id": [None, None, "evt-1", "evt-1", None, None],
        "label": [0, 0, 1, 1, 0, 0],
        "attack_type": ["normal", "normal", "replay", "replay", "normal", "normal"],
    })
    report = event_metrics(rows, rows["label"].astype(bool))
    assert report["event_clock"] == "received_at"
    assert report["event_recall"] == 1.0
    assert report["mean_detection_delay_seconds"] == 0.0
    assert report["exposure_unit"].startswith("sensor-hour")
    assert report["normal_observation_sensor_hours"] == report["normal_observation_hours"]
    assert report["false_alarms_per_sensor_hour"] == report["false_alarms_per_hour"]


def test_event_metrics_can_explicitly_use_device_event_time():
    rows = pd.DataFrame({
        "sensor_id": ["s1"] * 4,
        "event_time": pd.date_range("2025-01-01T00:00:00Z", periods=4, freq="min"),
        "received_at": pd.date_range("2025-01-01T00:10:00Z", periods=4, freq="min"),
        "attack_event_id": [None, "evt-1", "evt-1", None],
        "label": [0, 1, 1, 0],
        "attack_type": ["normal", "replay", "replay", "normal"],
    })
    report = event_metrics(
        rows, rows["label"].astype(bool), timeline_column="event_time"
    )
    assert report["event_clock"] == "event_time"

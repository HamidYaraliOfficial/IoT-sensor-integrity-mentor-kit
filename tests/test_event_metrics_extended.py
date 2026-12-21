from __future__ import annotations

import pandas as pd
import pytest

from iot_sensor_integrity.evaluation.event_metrics import event_metrics


def make_data() -> pd.DataFrame:
    times = pd.date_range("2025-01-01T00:00:00Z", periods=12, freq="min")
    return pd.DataFrame({
        "sensor_id": ["s1"] * 12,
        "event_time": times,
        "attack_event_id": [None] * 3 + ["evt-a"] * 3 + [None] * 3 + ["evt-b"] * 3,
        "label": [0] * 3 + [1] * 3 + [0] * 3 + [1] * 3,
        "attack_type": [None] * 3 + ["fdi"] * 3 + [None] * 3 + ["replay"] * 3,
    })


def test_perfect_point_predictions_detect_each_event_once():
    data = make_data()
    result = event_metrics(data, data["label"].astype(bool))
    assert result["event_count"] == 2
    assert result["predicted_event_count"] == 2
    assert result["detected_events"] == 2
    assert result["event_precision"] == 1.0
    assert result["event_recall"] == 1.0
    assert result["event_f1"] == 1.0
    assert result["mean_detection_delay_seconds"] == 0.0


def test_false_alarm_episode_is_counted_separately():
    data = make_data()
    predictions = data["label"].astype(bool).copy()
    predictions.iloc[0:2] = True
    result = event_metrics(data, predictions)
    assert result["false_alarm_events"] == 1
    assert result["event_precision"] < 1.0
    assert result["false_alarms_per_hour"] > 0.0


def test_one_to_one_matching_prevents_one_alarm_from_detecting_two_events():
    data = make_data()
    # Make the two labelled event windows close enough to overlap tolerance.
    data.loc[6:8, "event_time"] = pd.date_range(
        "2025-01-01T00:05:00Z", periods=3, freq="min"
    )
    predictions = [False] * 5 + [True] + [False] * 6
    result = event_metrics(data, predictions, tolerance_seconds=120)
    assert result["detected_events"] == 1
    assert result["missed_events"] == 1


def test_optional_attack_type_and_sensor_identification_are_independent():
    data = make_data()
    predicted_types = ["normal"] * 3 + ["fdi"] * 3 + ["normal"] * 3 + ["replay"] * 3
    predicted_sensors = ["s1"] * len(data)
    result = event_metrics(
        data,
        data["label"].astype(bool),
        predicted_attack_types=predicted_types,
        predicted_sensor_ids=predicted_sensors,
    )
    assert result["attack_type_accuracy"] == 1.0
    assert result["sensor_id_accuracy"] == 1.0
    assert result["attack_type_classification"]["evaluated_event_count"] == 2
    assert result["attack_type_classification"]["metrics"]["macro_f1"] == 1.0
    assert result["sensor_id_classification"]["metrics"]["accuracy"] == 1.0
    assert result["event_boundary_metrics"]["matched_event_count"] == 2


def test_classification_report_exposes_class_level_errors():
    data = make_data()
    predicted_types = ["normal"] * 3 + ["fdi"] * 3 + ["normal"] * 3 + ["fdi"] * 3
    result = event_metrics(
        data,
        data["label"].astype(bool),
        predicted_attack_types=predicted_types,
        predicted_sensor_ids=["s1"] * len(data),
    )
    report = result["attack_type_classification"]["metrics"]
    assert report["accuracy"] == 0.5
    assert report["macro_f1"] == pytest.approx(1 / 3)
    assert report["confusion_matrix"] == [[1, 0], [1, 0]]


def test_event_boundary_errors_are_reported_separately_from_detection_delay():
    data = make_data().iloc[:6].copy()
    predictions = data["label"].astype(bool).tolist()
    predictions[3] = False
    predictions[5] = False
    result = event_metrics(data, predictions, tolerance_seconds=60)
    match = result["event_matches"][0]
    assert match["detection_delay_seconds"] == 60.0
    assert match["start_boundary_error_seconds"] == 60.0
    assert match["end_boundary_error_seconds"] == -60.0
    boundaries = result["event_boundary_metrics"]
    assert boundaries["time_basis"] == "event_time"
    assert boundaries["start"]["mean_absolute_seconds"] == 60.0
    assert boundaries["end"]["mean_absolute_seconds"] == 60.0


def test_invalid_predictions_and_tolerances_are_rejected():
    data = make_data()
    with pytest.raises(ValueError):
        event_metrics(data, [0] * 11)
    with pytest.raises(ValueError):
        event_metrics(data, [0] * 12, tolerance_seconds=-1)
    with pytest.raises(ValueError):
        event_metrics(data, [0, 1, 2] + [0] * 9)

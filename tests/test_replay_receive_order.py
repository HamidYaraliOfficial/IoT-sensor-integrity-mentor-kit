from __future__ import annotations

import pandas as pd

from iot_sensor_integrity.attacks import apply_attack
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.features.temporal import extract_temporal_features
from iot_sensor_integrity.simulation.sensor_simulator import generate_sensor_data


def test_replay_is_kept_in_gateway_receive_order_with_stale_device_time():
    data = generate_sensor_data(samples=120, seed=77, sensors=["temperature"])
    attacked = apply_attack(
        data, "replay", sensor_id="temperature-01",
        start=60, duration=12, event_id="replay-receive-order",
    )
    stream = attacked.loc[attacked["sensor_id"] == "temperature-01"].sort_values(
        "received_at"
    )
    replayed = stream.loc[stream["attack_event_id"] == "replay-receive-order"]
    assert replayed["sample_index"].tolist() == list(range(60, 72))
    assert replayed["received_at"].is_monotonic_increasing
    assert replayed["event_time"].max() < replayed["received_at"].min()
    assert replayed["sequence_number"].tolist() == list(range(48, 60))


def test_attack_windows_remain_stable_after_replay_reorders_device_timestamps():
    data = generate_sensor_data(samples=180, seed=91, sensors=["temperature"])
    replayed = apply_attack(
        data, "replay", sensor_id="temperature-01",
        start=60, duration=12, event_id="replay-first",
    )
    combined = apply_attack(
        replayed, "false_data_injection", sensor_id="temperature-01",
        start=100, duration=8, event_id="fdi-second",
    )
    selected = combined.loc[combined["attack_event_id"] == "fdi-second"]
    assert selected["sample_index"].tolist() == list(range(100, 108))
    assert selected["received_at"].is_monotonic_increasing


def test_replay_features_use_receive_order_and_flag_old_sequence():
    data = generate_sensor_data(samples=100, seed=11, sensors=["temperature"])
    attacked = apply_attack(
        data, "replay", sensor_id="temperature-01",
        start=50, duration=10, event_id="replay-features",
    )
    features = extract_temporal_features(attacked, window=8)
    replayed = features.loc[features["sample_index"].between(50, 59)]
    assert len(replayed) == 10
    assert "attack_event_id" not in features.columns
    assert replayed["received_event_lag_seconds"].gt(0).all()
    assert replayed["sequence_non_increasing"].iloc[0] == 1.0
    assert replayed["sequence_gap"].iloc[0] < 0
    assert replayed["sequence_non_increasing"].iloc[1:].eq(0.0).all()
    assert replayed["source_record_duplicate"].eq(1.0).all()


def test_event_metrics_use_received_at_for_replay_detection_delay():
    data = generate_sensor_data(samples=100, seed=12, sensors=["temperature"])
    attacked = apply_attack(
        data, "replay", sensor_id="temperature-01",
        start=50, duration=10, event_id="replay-evaluation",
    )
    report = event_metrics(attacked, attacked["label"].astype(bool))
    assert report["event_clock"] == "received_at"
    assert report["detected_events"] == 1
    assert report["event_recall"] == 1.0
    assert report["mean_detection_delay_seconds"] == 0.0
    match = report["event_matches"][0]
    assert pd.Timestamp(match["device_event_start"]) < pd.Timestamp(match["receive_event_start"])

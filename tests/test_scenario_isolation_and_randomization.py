from __future__ import annotations

import pandas as pd

from iot_sensor_integrity.features.temporal import extract_temporal_features
from iot_sensor_integrity.simulation.sensor_simulator import generate_sensor_data
from iot_sensor_integrity.simulation.dataset_builder import build_synthetic_dataset


def test_scenario_identifier_is_unique_across_independent_seeds():
    first, first_meta = build_synthetic_dataset(samples_per_sensor=1000, seed=42, level=2)
    second, second_meta = build_synthetic_dataset(samples_per_sensor=1000, seed=43, level=2)
    assert first_meta["scenario_id"] != second_meta["scenario_id"]
    assert first["scenario_id"].nunique() == 1
    assert second["scenario_id"].nunique() == 1


def test_attack_sensor_assignment_and_temporal_slots_vary_by_seed():
    _, first_meta = build_synthetic_dataset(samples_per_sensor=1000, seed=42, level=2)
    _, second_meta = build_synthetic_dataset(samples_per_sensor=1000, seed=43, level=2)
    first = {
        row["attack_type"]: (row["sensor_id"], row["start_index"])
        for row in first_meta["attacks"]
    }
    second = {
        row["attack_type"]: (row["sensor_id"], row["start_index"])
        for row in second_meta["attacks"]
    }
    assert any(first[key][0] != second[key][0] for key in first)
    assert any(first[key][1] != second[key][1] for key in first)


def test_temporal_rolling_state_resets_between_scenarios():
    first = generate_sensor_data(samples=30, seed=1, scenario_id="scenario-A")
    second = generate_sensor_data(samples=30, seed=2, scenario_id="scenario-B")
    data = pd.concat([first, second], ignore_index=True)
    data["_ref"] = range(len(data))
    features = extract_temporal_features(data, window=8)
    for _, group in features.groupby(["sensor_id", "scenario_id"]):
        assert pd.isna(group.iloc[0]["rolling_mean"])
        assert pd.isna(group.iloc[0]["value_diff_1"])


def test_replay_is_ordered_by_received_at_not_stale_event_time():
    from iot_sensor_integrity.attacks import apply_attack
    from iot_sensor_integrity.features.temporal import extract_temporal_features
    from iot_sensor_integrity.simulation.sensor_simulator import generate_sensor_data

    data = generate_sensor_data(samples=100, seed=7, sensors=["temperature"])
    replayed = apply_attack(
        data, "replay", sensor_id="temperature-01",
        start=60, duration=12, intensity=1.0, event_id="replay-test",
    )
    replayed["_row_id"] = range(len(replayed))
    affected_row_ids = set(
        replayed.loc[replayed["attack_event_id"] == "replay-test", "_row_id"]
    )
    features = extract_temporal_features(replayed, window=8)
    affected = features.loc[features["_row_id"].isin(affected_row_ids)]
    assert len(affected) == 12
    assert affected["received_event_lag_seconds"].median() >= 10 * 60
    assert affected["source_record_duplicate"].eq(1.0).all()
    assert affected["sequence_non_increasing"].eq(1.0).all()

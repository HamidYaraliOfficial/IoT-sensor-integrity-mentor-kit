"""Tests and tiny in-memory fixture for the public PIADE research benchmark."""
from __future__ import annotations

import pandas as pd

from iot_sensor_integrity.evaluation.piade import prepare_piade_cross_device_frames

from experiments.scripts.run_piade_public_benchmark import (
    DISABLED_THRESHOLD,
    evaluate_pair,
    method_configs,
    ordered_device_pairs,
    summarize_methods,
)


def _small_raw_piade_fixture() -> pd.DataFrame:
    base = pd.Timestamp("2022-01-01T00:00:00Z")
    rows = []
    for device, count in (("machine-a", 45), ("machine-b", 28)):
        for index in range(count):
            if device == "machine-a":
                state, alarm = "production", ""
            elif 10 <= index < 14:
                state, alarm = "downtime", ("STOP-01" if index % 2 == 0 else "STOP-02")
            elif 14 <= index < 17:
                state, alarm = "performance_loss", "SLOW-02"
            elif index == 17:
                state, alarm = "scheduled_downtime", "PLANNED"
            else:
                state, alarm = "production", ""
            start = base + pd.Timedelta(value=5 * index, unit="min")
            end = start + pd.Timedelta(value=5, unit="min")
            # Deliberately alternate equivalent ISO timestamp representations
            # to protect the official PIADE adapter against mixed-format CSV rows.
            start_value = (
                start.isoformat()
                if index % 2 == 0
                else start.strftime("%Y-%m-%d %H:%M:%S%z")
            )
            end_value = (
                end.isoformat()
                if index % 2 == 0
                else end.strftime("%Y-%m-%d %H:%M:%S%z")
            )
            rows.append({
                "interval_start": start_value,
                "equipment_ID": device,
                "alarm": alarm,
                "type": state,
                "start": start_value,
                "end": end_value,
                "elapsed": 300,
                "pi": 1000.0 + index,
                "po": 990.0 + index,
                "speed": 120.0 + index,
            })
    return pd.DataFrame(rows)


def test_ordered_device_pairs_covers_each_direction_without_self_pairs() -> None:
    pairs = ordered_device_pairs(["machine-c", "machine-a", "machine-b"])
    assert len(pairs) == 6
    assert len(set(pairs)) == 6
    assert all(source != target for source, target in pairs)
    assert ("machine-a", "machine-b") in pairs
    assert ("machine-b", "machine-a") in pairs


def test_predeclared_methods_include_single_method_and_negative_controls() -> None:
    configs = method_configs()
    assert set(configs) == {
        "always_normal",
        "robust_zscore_only",
        "ewma_only",
        "cusum_only",
        "ensemble_2_of_3",
    }
    assert configs["always_normal"].zscore_threshold == DISABLED_THRESHOLD
    assert configs["always_normal"].ewma_threshold == DISABLED_THRESHOLD
    assert configs["always_normal"].cusum_threshold == DISABLED_THRESHOLD
    assert configs["always_normal"].min_votes == 1
    assert configs["robust_zscore_only"].zscore_threshold == 3.5
    assert configs["robust_zscore_only"].ewma_threshold == DISABLED_THRESHOLD
    assert configs["ewma_only"].ewma_threshold == 3.0
    assert configs["cusum_only"].cusum_threshold == 5.0
    assert configs["ensemble_2_of_3"].min_votes == 2


def test_alarm_code_change_does_not_split_contiguous_operational_event() -> None:
    _, _, truth, _, metadata = prepare_piade_cross_device_frames(
        _small_raw_piade_fixture(),
        source_device_id="machine-a",
        target_device_id="machine-b",
        channels=("pi",),
        healthy_states=("production",),
        impairment_states=("downtime", "performance_loss"),
    )
    downtime_ids = truth.loc[
        truth["attack_type"] == "downtime", "attack_event_id"
    ].dropna().unique()
    performance_ids = truth.loc[
        truth["attack_type"] == "performance_loss", "attack_event_id"
    ].dropna().unique()

    # Four consecutive downtime rows alternate alarm codes but represent one
    # uninterrupted downtime episode. The following performance-loss block
    # is a separate operational state and therefore a separate event.
    assert len(downtime_ids) == 1
    assert len(performance_ids) == 1
    assert downtime_ids[0] != performance_ids[0]
    assert metadata["target_event_count"] == 2


def test_time_gap_larger_than_one_minute_splits_operational_event() -> None:
    raw = _small_raw_piade_fixture()
    target_start = raw.index[raw["equipment_ID"] == "machine-b"].min()
    # Shift the last two downtime intervals and all following target rows by
    # ten minutes, leaving a gap after the first two downtime intervals.
    for index in range(12, 28):
        row_index = target_start + index
        shifted = pd.Timestamp(raw.loc[row_index, "interval_start"]) + pd.Timedelta(minutes=10)
        raw.loc[row_index, "interval_start"] = shifted.isoformat()
        raw.loc[row_index, "start"] = shifted.isoformat()
        raw.loc[row_index, "end"] = (shifted + pd.Timedelta(minutes=5)).isoformat()

    _, target_measurements, truth, _, metadata = prepare_piade_cross_device_frames(
        raw,
        source_device_id="machine-a",
        target_device_id="machine-b",
        channels=("pi",),
        healthy_states=("production",),
        impairment_states=("downtime", "performance_loss"),
    )
    downtime_ids = truth.loc[
        truth["attack_type"] == "downtime", "attack_event_id"
    ].dropna().unique()
    performance_ids = truth.loc[
        truth["attack_type"] == "performance_loss", "attack_event_id"
    ].dropna().unique()

    assert len(downtime_ids) == 2
    assert len(performance_ids) == 1
    assert metadata["target_event_count"] == 3
    assert target_measurements["scenario_id"].nunique() == 2
    assert metadata["continuous_segment_count"] == 2


def test_tiny_public_dataset_fixture_runs_all_methods_without_label_leakage() -> None:
    pair_rows, channel_rows, metadata = evaluate_pair(
        _small_raw_piade_fixture(),
        source_device="machine-a",
        target_device="machine-b",
        configs=method_configs(),
    )
    assert len(pair_rows) == 5
    assert len(channel_rows) == 15
    assert metadata["source_reference_rows"] == 45 * 3
    assert metadata["target_measurement_rows"] == 28 * 3
    assert metadata["target_positive_rows"] == 7 * 3
    assert metadata["target_event_count"] == 2
    assert all(row["ground_truth_used_for_fit_or_prediction"] is False for row in pair_rows)
    control = next(row for row in pair_rows if row["method"] == "always_normal")
    assert control["target_predicted_positive_rows"] == 0
    assert control["tp"] == 0
    assert control["fp"] == 0
    assert all(row["label_semantics"] == "operational impairment, not cybersecurity attack" for row in pair_rows)


def test_method_summary_reports_pairwise_descriptive_variability() -> None:
    sample = [
        {"method": "m", "source_device": "a", "target_device": "b", "f1": 0.4, "event_f1": 0.5},
        {"method": "m", "source_device": "b", "target_device": "a", "f1": 0.6, "event_f1": 0.7},
    ]
    summary = summarize_methods(sample)
    assert len(summary) == 1
    assert summary[0]["pair_count"] == 2
    assert summary[0]["f1_mean"] == 0.5
    assert summary[0]["event_f1_mean"] == 0.6
    assert summary[0]["f1_n"] == 2

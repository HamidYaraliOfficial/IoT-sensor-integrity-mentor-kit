from __future__ import annotations

from datetime import timedelta

import pandas as pd
import pytest

from experiments.scripts.run_hai_ics_attack_benchmark import (
    evaluate_hai,
    prepare_hai_frames,
)


def _small_hai_fixture() -> tuple[pd.DataFrame, pd.DataFrame]:
    start = pd.Timestamp("2023-03-01T00:00:00Z")
    processes = {
        "P1": ["P1_B2004", "P1_B2005"],
        "P2": ["P2_B2016", "P2_B2017"],
        "P3": ["P3_C101", "P3_C102"],
        "P4": ["P4_HT_LD", "P4_HT_LD2"],
    }
    train_rows = []
    for index in range(50):
        timestamp = start + timedelta(seconds=int(index))
        row = {
            "time": timestamp.strftime("%Y%m%d %H:%M:%S"),
            "attack": 0,
            "attack_P1": 0,
            "attack_P2": 0,
            "attack_P3": 0,
        }
        for process_index, tags in enumerate(processes.values()):
            for tag_index, tag in enumerate(tags):
                row[tag] = 100.0 + 2.0 * index + 10.0 * process_index + tag_index
        train_rows.append(row)

    test_rows = []
    for index in range(30):
        timestamp = start - pd.Timedelta(hours=2) + timedelta(seconds=int(index))
        p1 = int(3 <= index <= 6)
        p2 = int(12 <= index <= 15)
        p3 = int(22 <= index <= 24)
        global_attack = int(bool(p1 or p2 or p3))
        row = {
            "time": timestamp.strftime("%Y%m%d %H:%M:%S"),
            "attack": global_attack,
            "attack_P1": p1,
            "attack_P2": p2,
            "attack_P3": p3,
        }
        for process_index, tags in enumerate(processes.values()):
            for tag_index, tag in enumerate(tags):
                value = 100.0 + 2.0 * index + 10.0 * process_index + tag_index
                if process_index == 0 and p1:
                    value += 30.0
                if process_index == 1 and p2:
                    value -= 35.0
                if process_index == 2 and p3:
                    value += 40.0
                row[tag] = value
        test_rows.append(row)
    return pd.DataFrame(train_rows), pd.DataFrame(test_rows)


def test_hai_preparation_uses_process_labels_and_keeps_truth_separate() -> None:
    train, test = _small_hai_fixture()
    source, target, truth, mapping, metadata = prepare_hai_frames(
        train, test, max_tags_per_process=2
    )
    assert len(mapping) == 8
    assert len(source) == 50 * 8
    assert len(target) == 30 * 8
    assert len(truth) == len(target)
    assert not {"label", "attack_event_id", "attack_type"} & set(target.columns)
    assert {"label", "attack_event_id", "attack_type"} <= set(truth.columns)
    assert "label" not in source.columns
    assert set(truth.loc[truth["process"] == "P1", "label"]) == {0, 1}
    assert metadata["processes"]["P1"]["test_label_column"] == "attack_P1"
    assert metadata["processes"]["P2"]["test_label_column"] == "attack_P2"
    assert metadata["processes"]["P3"]["test_label_column"] == "attack_P3"
    assert metadata["processes"]["P4"]["test_label_column"] == "attack"
    assert metadata["target_labels_used_for_fit_or_prediction"] is False
    assert metadata["target_attack_event_count_per_tag_stream"] == 6 * 2
    assert metadata["source_capture_id"] == "train1"
    assert metadata["target_capture_id"] == "test1"
    assert metadata["is_forward_temporal_holdout"] is False


def test_hai_forward_holdout_metadata_is_true_when_target_follows_source() -> None:
    train, test = _small_hai_fixture()
    train_end = pd.to_datetime(train["time"], format="%Y%m%d %H:%M:%S", utc=True).max()
    future_start = train_end + pd.Timedelta(minutes=1)
    for index in range(len(test)):
        test.loc[index, "time"] = (future_start + pd.Timedelta(seconds=index)).strftime("%Y%m%d %H:%M:%S")
    _, _, _, _, metadata = prepare_hai_frames(train, test)
    assert metadata["is_forward_temporal_holdout"] is True


def test_hai_event_ids_follow_process_specific_attack_windows() -> None:
    train, test = _small_hai_fixture()
    _, _, truth, _, metadata = prepare_hai_frames(train, test, max_tags_per_process=1)
    for process in ("P1", "P2", "P3", "P4"):
        process_truth = truth.loc[truth["process"] == process]
        assert int(process_truth["label"].sum()) > 0
        assert process_truth.loc[
            process_truth["label"] == 1, "attack_event_id"
        ].notna().all()
        assert process_truth.loc[
            process_truth["label"] == 0, "attack_event_id"
        ].isna().all()
    assert metadata["target_attack_event_count_per_tag_stream"] == 6


def test_hai_evaluator_runs_all_methods_and_checks_negative_control() -> None:
    pytest.importorskip("eTaPR_pkg")
    train, test = _small_hai_fixture()
    source, target, truth, mapping, metadata = prepare_hai_frames(train, test)
    method_rows, sensor_rows, event_rows = evaluate_hai(
        source, target, truth, mapping, metadata
    )
    assert len(method_rows) == 5
    assert len(sensor_rows) == 5 * 8
    assert all(row["ground_truth_used_for_fit_or_prediction"] is False for row in method_rows)
    control = next(row for row in method_rows if row["method"] == "always_normal")
    assert control["predicted_positive_rows"] == 0
    assert control["tp"] == 0
    assert control["fp"] == 0
    assert control["mean_detection_delay_seconds"] is None
    assert all(0.0 <= row["eTaPR_f1_macro"] <= 1.0 for row in method_rows)
    assert all("eTaPR_f1" in row for row in sensor_rows)


def test_hai_preparation_fails_if_train_capture_contains_attacks() -> None:
    train, test = _small_hai_fixture()
    train.loc[0, "attack"] = 1
    with pytest.raises(ValueError, match="normal-only"):
        prepare_hai_frames(train, test)

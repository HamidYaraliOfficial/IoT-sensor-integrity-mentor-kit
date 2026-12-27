from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from experiments.scripts.run_hai_temporal_context_loco import run_experiment


def _build_data() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    rng = np.random.default_rng(20261226)
    start = pd.Timestamp("2020-07-11T00:00:00Z")
    source = []
    for i in range(220):
        row = {"time": (start + pd.Timedelta(i, unit="s")).strftime("%Y%m%d %H:%M:%S")}
        latent_by_p = {p: rng.normal(0, .35) for p in range(1, 5)}
        for p in range(1, 5):
            for k in range(1, 5):
                row[f"P{p}_TAG{k:02d}"] = 20 * p + latent_by_p[p] + rng.normal(0, .12)
        source.append(row)
    targets: dict[str, pd.DataFrame] = {}
    for fold in range(1, 6):
        rows = []
        for i in range(260):
            p1 = int(35 <= i < 50 or 175 <= i < 190)
            p2 = int(80 <= i < 97)
            p3 = int(210 <= i < 223)
            global_attack = int(bool(p1 or p2 or p3))
            row = {
                "time": (start + pd.Timedelta(days=fold, seconds=i)).strftime("%Y%m%d %H:%M:%S"),
                "attack": global_attack,
                "attack_P1": p1,
                "attack_P2": p2,
                "attack_P3": p3,
            }
            for p in range(1, 5):
                for k in range(1, 5):
                    local_attack = {1: p1, 2: p2, 3: p3, 4: global_attack}[p]
                    offset = (3.5 + .2 * k) if local_attack else 0.0
                    row[f"P{p}_TAG{k:02d}"] = 20 * p + rng.normal(0, .35) + offset
            rows.append(row)
        targets[f"test{fold}.csv.gz"] = pd.DataFrame(rows)
    return pd.DataFrame(source), targets


def _write_dataset(tmp_path: Path, source: pd.DataFrame, targets: dict[str, pd.DataFrame]):
    tmp_path.mkdir(parents=True, exist_ok=True)
    source_path = tmp_path / "train1.csv.gz"
    source.to_csv(source_path, index=False, compression="gzip")
    paths = []
    for name, frame in targets.items():
        path = tmp_path / name
        frame.to_csv(path, index=False, compression="gzip")
        paths.append(path)
    return source_path, paths


def test_temporal_context_loco_runs_and_keeps_global_p4_context(tmp_path):
    source, targets = _build_data()
    source_path, target_paths = _write_dataset(tmp_path, source, targets)
    result = run_experiment(
        source_path,
        target_paths,
        tmp_path / "artifacts",
        top_k=16,
        thresholds=(0.5, 0.75),
    )
    assert result["status"] == "completed"
    assert result["protocol"]["global_attack_feature_scope"] == "all available numeric P1-P4 telemetry channels"
    assert len(result["folds"]) == 5
    assert len(result["results"]) == 5 * 7 * 3 * 2
    assert len(result["summary"]) == 7 * 3 * 2
    assert all(not fold["held_out_labels_used_for_fit_or_feature_selection"] for fold in result["folds"])
    assert all(not fold["held_out_labels_used_for_prediction"] for fold in result["folds"])
    assert all(fold["held_out_labels_used_for_scoring_only"] for fold in result["folds"])
    assert result["protocol"]["training_sampling"]["max_samples_per_class_per_capture"] == 12000
    assert result["protocol"]["training_sampling"]["held_out_capture_sampled"] is False
    assert "combined outer-training fold" in result["protocol"]["training_sampling"]["single_class_capture_policy"]
    assert all(row["training_rows"] > 0 for row in result["results"])
    selected_path = tmp_path / "artifacts" / "hai_temporal_context_selected_features.csv"
    selected_frame = pd.read_csv(selected_path)
    selected = selected_path.read_text(encoding="utf-8")
    assert "level::P1_TAG" in selected
    assert "level::P2_TAG" in selected
    assert "level::P3_TAG" in selected
    assert "level::P4_TAG" in selected
    assert {
        "p4_local_level", "p4_local_temporal", "global_level", "global_temporal"
    }.issubset(set(selected_frame["feature_variant"]))
    local_p4 = selected_frame[
        (selected_frame["process"] == "P4")
        & (selected_frame["feature_variant"] == "p4_local_level")
    ]
    assert local_p4["feature"].str.startswith("level::P4_").all()
    global_p4 = selected_frame[
        (selected_frame["process"] == "P4")
        & (selected_frame["feature_variant"] == "global_level")
    ]
    assert global_p4["feature"].str.startswith("level::").all()
    assert global_p4["feature"].str.startswith(("level::P1_", "level::P2_", "level::P3_", "level::P4_")).all()
    for name in (
        "hai_temporal_context_results.csv",
        "hai_temporal_context_summary.csv",
        "hai_temporal_context_selected_features.csv",
        "hai_temporal_context_report.md",
        "hai_temporal_context_manifest.json",
        "hai_temporal_context_summary.json",
    ):
        assert (tmp_path / "artifacts" / name).is_file()

def test_temporal_features_reset_after_sampling_gap():
    from experiments.scripts.run_hai_temporal_context_loco import _causal_matrix

    times = pd.to_datetime(
        [
            "2020-07-11T00:00:00Z",
            "2020-07-11T00:00:01Z",
            "2020-07-11T00:00:02Z",
            "2020-07-11T00:01:40Z",
            "2020-07-11T00:01:41Z",
        ],
        utc=True,
    )
    frame = pd.DataFrame({
        "_timestamp": times,
        "P1_TAG01": [1.0, 3.0, 5.0, 100.0, 102.0],
    })
    matrix, names = _causal_matrix(frame, ["P1_TAG01"])
    row_after_gap = 3
    assert matrix[row_after_gap, names.index("delta1::P1_TAG01")] == 0.0
    assert matrix[row_after_gap, names.index("delta5::P1_TAG01")] == 0.0
    assert matrix[row_after_gap, names.index("roll5_mean::P1_TAG01")] == 100.0
    assert matrix[row_after_gap, names.index("roll5_std::P1_TAG01")] == 0.0
    assert matrix[row_after_gap, names.index("resid5::P1_TAG01")] == 0.0

def test_balanced_sampler_handles_single_class_training_captures():
    from experiments.scripts.run_hai_temporal_context_loco import (
        MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE,
        _balanced_training_indices,
    )

    normal_only = np.zeros(15000, dtype=np.int8)
    positive_only = np.ones(14000, dtype=np.int8)
    mixed = np.concatenate((np.zeros(18000, dtype=np.int8), np.ones(600, dtype=np.int8)))

    normal_idx = _balanced_training_indices(normal_only, seed=7)
    positive_idx = _balanced_training_indices(positive_only, seed=7)
    mixed_idx = _balanced_training_indices(mixed, seed=7)

    assert len(normal_idx) == MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE
    assert np.all(normal_only[normal_idx] == 0)
    assert len(positive_idx) == MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE
    assert np.all(positive_only[positive_idx] == 1)
    assert len(mixed_idx) == 1200
    assert np.bincount(mixed[mixed_idx], minlength=2).tolist() == [600, 600]
    assert np.array_equal(normal_idx, _balanced_training_indices(normal_only, seed=7))
    assert np.array_equal(positive_idx, _balanced_training_indices(positive_only, seed=7))
    assert np.array_equal(mixed_idx, _balanced_training_indices(mixed, seed=7))

def test_etapr_zero_prediction_is_a_zero_score_without_calling_library(monkeypatch):
    import experiments.scripts.run_hai_temporal_context_loco as runner

    class UnexpectedLibraryCall:
        @staticmethod
        def evaluate_w_streams(*args, **kwargs):
            raise AssertionError("eTaPR should not be called for an empty prediction stream")

    monkeypatch.setattr(runner, "etapr", UnexpectedLibraryCall())
    timestamps = pd.Series(pd.date_range("2020-07-11T00:00:00Z", periods=6, freq="s"))
    y_true = np.asarray([0, 1, 1, 0, 0, 0], dtype=np.int8)
    probabilities = np.zeros(len(y_true), dtype=np.float64)

    result = runner._evaluate_stream(
        "capture-test",
        "P4",
        timestamps,
        y_true,
        probabilities,
        threshold=0.5,
        max_gap=2.0,
    )
    assert result["predicted_positive_rows"] == 0
    assert result["event_count"] == 1
    assert result["predicted_event_count"] == 0
    assert result["eTaPR_f1"] == 0.0


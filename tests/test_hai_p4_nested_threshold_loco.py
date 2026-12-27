from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from experiments.scripts.run_hai_p4_nested_threshold_loco import (
    PROBABILITY_THRESHOLDS,
    run_experiment,
)


def _write_nested_fixture(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261226)
    source_time = pd.date_range("2020-07-11T00:00:00Z", periods=180, freq="s")
    source = {"time": source_time.strftime("%Y%m%d %H:%M:%S")}
    for process in range(1, 5):
        for tag in range(1, 5):
            source[f"P{process}_TAG{tag:02d}"] = (
                20 * process + rng.normal(0, 0.25, len(source_time))
            )
    source_path = root / "train1.csv.gz"
    pd.DataFrame(source).to_csv(source_path, index=False, compression="gzip")

    targets = []
    for capture in range(1, 6):
        n = 220
        attack = np.zeros(n, dtype=np.int8)
        attack[35:48] = 1
        attack[105:122] = 1
        attack[175:188] = 1
        frame = {
            "time": pd.date_range(
                f"2020-07-{11 + capture:02d}T00:00:00Z",
                periods=n,
                freq="s",
            ).strftime("%Y%m%d %H:%M:%S"),
            "attack": attack,
            "attack_P1": attack.copy(),
            "attack_P2": np.roll(attack, 8),
            "attack_P3": np.roll(attack, 16),
        }
        for process in range(1, 5):
            for tag in range(1, 5):
                noise = rng.normal(0, 0.25, n)
                local = attack if process == 4 else frame[f"attack_P{process}"]
                frame[f"P{process}_TAG{tag:02d}"] = (
                    20 * process + noise + local * (2.5 + 0.15 * tag)
                )
        path = root / f"test{capture}.csv.gz"
        pd.DataFrame(frame).to_csv(path, index=False, compression="gzip")
        targets.append(path)
    return source_path, targets


def test_nested_threshold_selection_keeps_outer_capture_labels_out(tmp_path):
    source, targets = _write_nested_fixture(tmp_path / "data")
    result = run_experiment(source, targets, tmp_path / "artifacts")

    assert result["status"] == "completed"
    assert result["protocol"]["outer_split"] == "five-fold leave-one-complete-capture-out"
    assert result["protocol"]["inner_validation_labels_used_for_threshold_only"] is True
    assert result["protocol"]["outer_held_out_labels_used_for_fit_or_threshold"] is False
    assert result["protocol"]["outer_held_out_labels_used_for_prediction"] is False
    assert result["protocol"]["outer_held_out_labels_used_for_scoring_only"] is True
    assert len(result["outer_results"]) == 5
    assert len(result["threshold_policy_by_fold"]) == 5
    assert len(result["inner_threshold_sweep"]) == 5 * len(PROBABILITY_THRESHOLDS)
    assert len(result["inner_oof_predictions"]) == 5 * 4 * len(PROBABILITY_THRESHOLDS)
    assert all(
        row["selected_threshold"] in PROBABILITY_THRESHOLDS
        and row["held_out_labels_used_for_threshold"] is False
        for row in result["threshold_policy_by_fold"]
    )
    assert all(
        row["held_out_outer_capture_used_for_threshold"] is False
        for row in result["inner_threshold_sweep"]
    )
    assert all(row["capture"] in {p.name for p in targets} for row in result["outer_results"])
    assert (tmp_path / "artifacts" / "hai_p4_nested_threshold_results.csv").is_file()
    assert (tmp_path / "artifacts" / "hai_p4_nested_threshold_inner_sweep.csv").is_file()
    assert (tmp_path / "artifacts" / "hai_p4_nested_threshold_inner_predictions.csv").is_file()
    assert (tmp_path / "artifacts" / "hai_p4_nested_threshold_summary.json").is_file()
    assert (tmp_path / "artifacts" / "hai_p4_nested_threshold_manifest.json").is_file()

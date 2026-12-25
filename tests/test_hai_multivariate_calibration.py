from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from experiments.scripts.run_hai_multivariate_calibration import (
    calibrate_lower_score_threshold,
    run_experiment,
)


def _small_hai_captures() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(20261225)
    processes = {
        "P1": ["P1_A", "P1_B"],
        "P2": ["P2_A", "P2_B"],
        "P3": ["P3_A", "P3_B"],
        "P4": ["P4_A", "P4_B"],
    }
    train_rows = []
    train_start = pd.Timestamp("2020-07-11T00:00:00Z")
    for index in range(600):
        row = {
            "time": (train_start + pd.Timedelta(int(index), unit="s")).strftime("%Y%m%d %H:%M:%S"),
            "attack": 0,
            "attack_P1": 0,
            "attack_P2": 0,
            "attack_P3": 0,
        }
        for process_index, tags in enumerate(processes.values()):
            common = rng.normal(100.0 + process_index * 10, 0.5)
            row[tags[0]] = common + rng.normal(0.0, 0.25)
            row[tags[1]] = common + rng.normal(0.0, 0.25)
        train_rows.append(row)

    test_rows = []
    test_start = pd.Timestamp("2020-07-07T15:00:00Z")
    for index in range(60):
        p1 = int(10 <= index <= 14)
        p2 = int(25 <= index <= 29)
        p3 = int(40 <= index <= 44)
        global_attack = int(bool(p1 or p2 or p3))
        row = {
            "time": (test_start + pd.Timedelta(int(index), unit="s")).strftime("%Y%m%d %H:%M:%S"),
            "attack": global_attack,
            "attack_P1": p1,
            "attack_P2": p2,
            "attack_P3": p3,
        }
        labels = {"P1": p1, "P2": p2, "P3": p3, "P4": global_attack}
        for process_index, (process, tags) in enumerate(processes.items()):
            common = rng.normal(100.0 + process_index * 10, 0.5)
            shift = 8.0 if labels[process] else 0.0
            row[tags[0]] = common + shift + rng.normal(0.0, 0.25)
            row[tags[1]] = common + shift + rng.normal(0.0, 0.25)
        test_rows.append(row)
    return pd.DataFrame(train_rows), pd.DataFrame(test_rows)


def test_calibration_threshold_uses_only_normal_lower_tail_scores() -> None:
    scores = np.linspace(-1.0, 1.0, 1000)
    threshold, empirical_fpr = calibrate_lower_score_threshold(scores, 0.01)
    assert threshold <= 0.0
    assert 0.009 <= empirical_fpr <= 0.012


def test_calibration_threshold_rejects_invalid_input() -> None:
    with pytest.raises(ValueError):
        calibrate_lower_score_threshold(np.asarray([1.0, 2.0]), 0.01)
    with pytest.raises(ValueError):
        calibrate_lower_score_threshold(np.arange(200, dtype=float), 0.5)


def test_multivariate_hai_benchmark_runs_without_target_label_fit_or_tuning(tmp_path) -> None:
    pytest.importorskip("eTaPR_pkg")
    pytest.importorskip("sklearn")
    train, test = _small_hai_captures()
    train_path = tmp_path / "train1.csv.gz"
    test_path = tmp_path / "test1.csv.gz"
    train.to_csv(train_path, index=False, compression="gzip")
    test.to_csv(test_path, index=False, compression="gzip")

    result = run_experiment(
        train_path,
        test_path,
        tmp_path / "results",
        fit_fraction=0.8,
        n_estimators=20,
        random_state=17,
    )

    assert result["status"] == "completed"
    assert result["dataset"]["selected_tag_count"] == 8
    assert result["protocol"]["target_labels_used_for_fit_or_prediction"] is False
    assert len(result["method_summary"]) == 7
    assert len(result["process_metrics"]) == 7 * 4
    control = next(row for row in result["method_summary"] if row["method"] == "always_normal")
    assert control["predicted_positive_rows"] == 0
    for target_fpr in ("0.5", "1"):
        method = f"isolation_forest_fpr_{target_fpr}pct"
        row = next(item for item in result["method_summary"] if item["method"] == method)
        assert row["ground_truth_used_for_fit_or_prediction"] is False
        for process in ("P1", "P2", "P3", "P4"):
            metadata = result["fit_metadata"][process]["thresholds"][method]
            assert metadata["target_fpr"] in (0.005, 0.01)
            assert 0.0 <= metadata["empirical_calibration_fpr"] <= 1.0
    assert all(
        row["ground_truth_used_for_fit_or_prediction"] is False
        for row in result["process_metrics"]
    )

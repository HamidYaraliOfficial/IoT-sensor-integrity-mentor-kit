from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from experiments.scripts.run_hai_feature_dimension_ablation import (
    _lower_threshold,
    _upper_threshold,
    run_experiment,
)


def _small_hai_captures() -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(20261225)
    processes = {
        f"P{process}": [f"P{process}_TAG{tag:02d}" for tag in range(1, 9)]
        for process in range(1, 5)
    }
    train_rows = []
    train_start = pd.Timestamp("2020-07-11T00:00:00Z")
    for index in range(600):
        row = {
            "time": (train_start + pd.Timedelta(index, unit="s")).strftime("%Y%m%d %H:%M:%S"),
            "attack": 0,
            "attack_P1": 0,
            "attack_P2": 0,
            "attack_P3": 0,
        }
        for process_index, tags in enumerate(processes.values()):
            common = rng.normal(100.0 + 15.0 * process_index, 0.6)
            latent = rng.normal(0.0, 0.4)
            for tag_index, tag in enumerate(tags):
                row[tag] = common + latent * (1.0 + tag_index * 0.1) + rng.normal(0.0, 0.15)
        train_rows.append(row)

    test_rows = []
    test_start = pd.Timestamp("2020-07-07T15:00:00Z")
    for index in range(100):
        p1 = int(10 <= index <= 16)
        p2 = int(32 <= index <= 38)
        p3 = int(62 <= index <= 68)
        global_attack = int(bool(p1 or p2 or p3))
        labels = {"P1": p1, "P2": p2, "P3": p3, "P4": global_attack}
        row = {
            "time": (test_start + pd.Timedelta(seconds=index)).strftime("%Y%m%d %H:%M:%S"),
            "attack": global_attack,
            "attack_P1": p1,
            "attack_P2": p2,
            "attack_P3": p3,
        }
        for process_index, (process, tags) in enumerate(processes.items()):
            common = rng.normal(100.0 + 15.0 * process_index, 0.6)
            latent = rng.normal(0.0, 0.4)
            shift = 6.0 if labels[process] else 0.0
            for tag_index, tag in enumerate(tags):
                row[tag] = (
                    common + latent * (1.0 + tag_index * 0.1)
                    + shift * (1.0 + (tag_index % 3) * 0.05)
                    + rng.normal(0.0, 0.15)
                )
        test_rows.append(row)
    return pd.DataFrame(train_rows), pd.DataFrame(test_rows)


def test_calibration_thresholds_control_lower_and_upper_score_tails() -> None:
    scores = np.linspace(-5.0, 5.0, 10_000)
    lower, lower_fpr = _lower_threshold(scores, 0.01)
    upper, upper_fpr = _upper_threshold(scores, 0.01)
    assert lower < 0.0
    assert upper > 0.0
    assert 0.009 <= lower_fpr <= 0.012
    assert 0.009 <= upper_fpr <= 0.012


def test_ablation_runs_three_feature_dimensions_without_target_label_fit(tmp_path) -> None:
    pytest.importorskip("eTaPR_pkg")
    pytest.importorskip("sklearn")
    train, test = _small_hai_captures()
    # P3's eighth tag is incomplete in the target; the runner must keep P3
    # and report an actual K=7 for the requested K=8 feature budget.
    test.loc[0, "P3_TAG08"] = np.nan
    train_path = tmp_path / "train1.csv.gz"
    test_path = tmp_path / "test1.csv.gz"
    train.to_csv(train_path, index=False, compression="gzip")
    test.to_csv(test_path, index=False, compression="gzip")

    result = run_experiment(
        train_path,
        [test_path],
        tmp_path / "ablation",
        dimensions=(2, 4, 8),
        target_fprs=(0.005, 0.01),
        fit_fraction=0.8,
        n_estimators=20,
        random_state=17,
        require_all_targets=False,
    )

    assert result["status"] == "completed"
    assert result["dataset"]["target_capture_count"] == 1
    assert result["protocol"]["target_labels_used_for_fit_or_threshold"] is False
    assert result["protocol"]["target_labels_used_for_prediction"] is False
    assert len(result["results"]) == 19
    assert len(result["process_metrics"]) == 19 * 4
    assert len(result["calibration"]) == 3 * 3 * 4 * 2
    assert len(result["cross_capture_summary"]) == 19
    assert all(row["ground_truth_used_for_fit_or_prediction"] is False for row in result["results"])
    assert all(row["ground_truth_used_for_fit_or_prediction"] is False for row in result["process_metrics"])
\n    output_root = tmp_path / "ablation"\n    saved_summary = json.loads((output_root / "hai_feature_ablation_summary.json").read_text(encoding="utf-8"))\n    saved_manifest = json.loads((output_root / "hai_feature_ablation_manifest.json").read_text(encoding="utf-8"))\n    assert saved_summary["status"] == "completed"\n    assert len(saved_summary["results"]) == 19\n    for name, metadata in saved_manifest["artifacts"].items():\n        payload = (output_root / name).read_bytes()\n        assert len(payload) == metadata["size_bytes"]\n        import hashlib\n        assert hashlib.sha256(payload).hexdigest() == metadata["sha256"]\n    report = (output_root / "hai_feature_ablation_report.md").read_text(encoding="utf-8")\n    assert len(report.splitlines()) > 20\n    assert "\\\\n" not in report\n
    control = next(row for row in result["results"] if row["method"] == "always_normal")
    assert control["predicted_positive_rows"] == 0
    assert len(result["selected_features"]["P1"]) == 8
    assert len(result["selected_features"]["P2"]) == 8
    assert len(result["selected_features"]["P3"]) == 7
    assert len(result["selected_features"]["P4"]) == 8

    dimensions = {row["feature_dimension"] for row in result["calibration"]}
    assert dimensions == {2, 4, 8}
    assert all(2 <= row["actual_feature_dimension"] <= row["feature_dimension"] for row in result["calibration"])
    p3_k8 = [row for row in result["calibration"] if row["process"] == "P3" and row["feature_dimension"] == 8]
    assert p3_k8 and all(row["actual_feature_dimension"] == 7 for row in p3_k8)
    assert all(0.0 <= row["empirical_calibration_fpr"] <= 1.0 for row in result["calibration"])
    for row in result["results"]:
        if row["method"] == "always_normal":
            assert row["false_positive_rate"] == 0.0
        else:
            assert row["feature_dimension"] in {2, 4, 8}
            assert row["model"] in {
                "isolation_forest", "ledoit_wolf_mahalanobis", "pca_reconstruction"
            }


def test_full_public_protocol_requires_all_five_captures(tmp_path) -> None:
    train, test = _small_hai_captures()
    train_path = tmp_path / "train1.csv.gz"
    test_path = tmp_path / "test1.csv.gz"
    train.to_csv(train_path, index=False, compression="gzip")
    test.to_csv(test_path, index=False, compression="gzip")
    with pytest.raises(ValueError, match="all five"):
        run_experiment(
            train_path,
            [test_path],
            tmp_path / "incomplete",
            dimensions=(2,),
            n_estimators=20,
        )

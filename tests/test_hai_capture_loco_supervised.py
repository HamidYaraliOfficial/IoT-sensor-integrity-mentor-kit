from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from experiments.scripts.run_hai_capture_loco_supervised import run_experiment


def _synthetic_captures() -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    rng = np.random.default_rng(20261225)
    processes = {
        f"P{process}": [
            f"P{process}_TAG{tag:02d}"
            for tag in range(1, (4 if process == 3 else 5))
        ]
        for process in range(1, 5)
    }
    source_rows = []
    source_start = pd.Timestamp("2020-07-11T00:00:00Z")
    for index in range(500):
        row = {
            "time": (source_start + pd.Timedelta(index, unit="s")).strftime("%Y%m%d %H:%M:%S")
        }
        for process_index, tags in enumerate(processes.values()):
            common = rng.normal(100.0 + 20.0 * process_index, 0.5)
            latent = rng.normal(0.0, 0.3)
            for tag_index, tag in enumerate(tags):
                row[tag] = common + latent * (1.0 + 0.1 * tag_index) + rng.normal(0.0, 0.1)
        source_rows.append(row)

    targets: dict[str, pd.DataFrame] = {}
    for capture_index in range(1, 6):
        rows = []
        start = pd.Timestamp("2020-07-07T00:00:00Z") + pd.Timedelta(capture_index, unit="D")
        for index in range(260):
            p1 = int(35 <= index <= 45 or 150 <= index <= 160)
            p2 = int(80 <= index <= 90)
            p3 = int(195 <= index <= 205)
            global_attack = int(bool(p1 or p2 or p3))
            labels = {"P1": p1, "P2": p2, "P3": p3, "P4": global_attack}
            row = {
                "time": (start + pd.Timedelta(index, unit="s")).strftime("%Y%m%d %H:%M:%S"),
                "attack": global_attack,
                "attack_P1": p1,
                "attack_P2": p2,
                "attack_P3": p3,
            }
            for process_index, (process, tags) in enumerate(processes.items()):
                common = rng.normal(100.0 + 20.0 * process_index, 0.5)
                latent = rng.normal(0.0, 0.3)
                shift = 5.0 if labels[process] else 0.0
                for tag_index, tag in enumerate(tags):
                    row[tag] = (
                        common
                        + latent * (1.0 + 0.1 * tag_index)
                        + shift * (1.0 + 0.05 * tag_index)
                        + rng.normal(0.0, 0.1)
                    )
            rows.append(row)
        targets[f"test{capture_index}.csv.gz"] = pd.DataFrame(rows)
    return pd.DataFrame(source_rows), targets


def test_leave_one_capture_out_supervised_protocol_and_artifacts(tmp_path) -> None:
    pytest.importorskip("eTaPR_pkg")
    pytest.importorskip("sklearn")
    source, targets = _synthetic_captures()
    source_path = tmp_path / "train1.csv.gz"
    source.to_csv(source_path, index=False, compression="gzip")
    target_paths = []
    for name, frame in targets.items():
        path = tmp_path / name
        frame.to_csv(path, index=False, compression="gzip")
        target_paths.append(path)

    output = tmp_path / "loco-results"
    result = run_experiment(
        source_path,
        target_paths,
        output,
        feature_budget=4,
        thresholds=(0.25, 0.50, 0.75),
        rf_trees=10,
        hgb_iterations=10,
    )

    assert result["status"] == "completed"
    assert result["dataset"]["target_capture_count"] == 5
    assert len(result["folds"]) == 5
    assert len(result["results"]) == 95
    assert len(result["process_metrics"]) == 380
    assert len(result["cross_capture_summary"]) == 19
    for row in result["process_metrics"]:
        assert row["feature_dimension"] == len(json.loads(row["selected_features"]))
        assert row["feature_dimension"] == (3 if row["process"] == "P3" else 4)
    assert all(fold["training_capture_count"] == 4 for fold in result["folds"])
    assert all(fold["held_out_labels_used_for_fit_or_threshold"] is False for fold in result["folds"])
    assert all(fold["held_out_labels_used_for_prediction"] is False for fold in result["folds"])
    assert all(fold["held_out_labels_used_for_scoring_only"] is True for fold in result["folds"])
    assert all(fold["inner_validation_anomaly_labels_used_for_threshold"] is False for fold in result["folds"])
    assert len(result["inner_calibration"]) == 180
    assert all(
        row["inner_validation_anomaly_labels_used_for_threshold"] is False
        and row["outer_held_out_labels_used_for_threshold"] is False
        for row in result["inner_calibration"]
    )
    assert all(
        row["threshold_policy"] == "inner_leave_one_capture_out_normal_score_quantile"
        for row in result["results"]
        if row["inner_normal_fpr_budget"] is not None
    )

    for capture in (f"test{i}.csv.gz" for i in range(1, 6)):
        rows = [row for row in result["results"] if row["capture"] == capture]
        assert len(rows) == 19
        assert sum(row["method"] == "always_normal" for row in rows) == 1
        assert sum(row["model"] == "logistic_regression" for row in rows) == 6
        assert sum(row["model"] == "random_forest" for row in rows) == 6
        assert sum(row["model"] == "hist_gradient_boosting" for row in rows) == 6
    assert all(row["predicted_positive_rows"] == 0 for row in result["results"] if row["method"] == "always_normal")
    assert all(row["held_out_labels_used_for_fit_or_threshold"] is False for row in result["results"])
    assert all(row["held_out_labels_used_for_prediction"] is False for row in result["results"])

    saved_summary = json.loads(
        (output / "hai_loco_supervised_summary.json").read_text(encoding="utf-8")
    )
    saved_manifest = json.loads(
        (output / "hai_loco_supervised_manifest.json").read_text(encoding="utf-8")
    )
    assert saved_summary["protocol"]["held_out_labels_used_for_scoring_only"] is True
    assert len(saved_summary["results"]) == 95
    assert len(saved_manifest["artifacts"]) == 8
    for name, metadata in saved_manifest["artifacts"].items():
        payload = (output / name).read_bytes()
        assert len(payload) == metadata["size_bytes"]
        assert hashlib.sha256(payload).hexdigest() == metadata["sha256"]
    report = (output / "hai_loco_supervised_report.md").read_text(encoding="utf-8")
    assert len(report.splitlines()) > 20
    assert "\\n" not in report


def test_loco_rejects_missing_or_duplicate_capture_names(tmp_path) -> None:
    source, targets = _synthetic_captures()
    source_path = tmp_path / "train1.csv.gz"
    source.to_csv(source_path, index=False, compression="gzip")
    paths = []
    for name, frame in targets.items():
        path = tmp_path / name
        frame.to_csv(path, index=False, compression="gzip")
        paths.append(path)
    with pytest.raises(ValueError, match="exactly test1"):
        run_experiment(
            source_path,
            paths[:4],
            tmp_path / "incomplete",
            feature_budget=4,
            rf_trees=10,
            hgb_iterations=10,
        )

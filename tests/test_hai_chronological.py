from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from experiments.scripts.run_hai_chronological import run_experiment


def _write_chronological_fixture(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261226)
    source_time = pd.date_range("2020-07-11T00:00:00Z", periods=300, freq="s")
    source = {"time": source_time.strftime("%Y%m%d %H:%M:%S")}
    for p in range(1, 5):
        for k in range(1, 5):
            source[f"P{p}_TAG{k:02d}"] = 20*p + rng.normal(0, .3, len(source_time))
    source_path = root / "train1.csv.gz"
    pd.DataFrame(source).to_csv(source_path, index=False, compression="gzip")

    targets=[]
    for fold in range(1,6):
        n=1000
        y=np.zeros(n,dtype=np.int8)
        y[100:120]=1
        y[400:420]=1
        y[820:850]=1
        frame={
            "time":pd.date_range(
                "2020-07-12T00:00:00Z",periods=n,freq="s"
            ).strftime("%Y%m%d %H:%M:%S"),
            "attack":y,
            "attack_P1":y.copy(),
            "attack_P2":np.roll(y,15),
            "attack_P3":np.roll(y,30),
        }
        for p in range(1,5):
            for k in range(1,5):
                frame[f"P{p}_TAG{k:02d}"]=20*p+rng.normal(0,.2,n)+y*(2.5+.1*k)
        path=root/f"test{fold}.csv.gz"
        pd.DataFrame(frame).to_csv(path,index=False,compression="gzip")
        targets.append(path)
    return source_path,targets


def test_chronological_split_reports_future_segment_and_event_metrics(tmp_path):
    source,targets=_write_chronological_fixture(tmp_path/"data")
    result=run_experiment(
        source,
        targets,
        tmp_path/"artifacts",
        thresholds=(0.5,),
        top_k=16,
        train_fraction=0.8,
    )
    assert result["status"]=="completed"
    assert result["protocol"]["split"].startswith("first 80% chronological train")
    assert len(result["dataset"]["target_captures"])==5
    assert len(result["results"])==5*2*3*1
    assert len(result["summary"])==2*3*1
    assert all(not row["held_out_test_rows_used_for_fit_or_feature_selection"] for row in result["results"])
    assert all(not row["held_out_test_rows_used_for_prediction"] for row in result["results"])
    assert all(not row["held_out_test_labels_used_for_prediction"] for row in result["results"])
    assert all(row["held_out_test_labels_used_for_scoring_only"] for row in result["results"])
    assert all(row["test_rows"]==200 for row in result["results"])
    assert all(row["event_count"]>=1 for row in result["results"])
    assert all((tmp_path/"artifacts"/name).is_file() for name in (
        "hai_chronological_results.csv",
        "hai_chronological_summary.csv",
        "hai_chronological_features.csv",
        "hai_chronological_report.md",
        "hai_chronological_summary.json",
        "hai_chronological_manifest.json",
    ))

def test_chronological_split_handles_attack_free_training_prefix(tmp_path):
    source, targets = _write_chronological_fixture(tmp_path / "data")
    for path in targets:
        frame = pd.read_csv(path, compression="gzip")
        n = len(frame)
        for label in ("attack", "attack_P1", "attack_P2", "attack_P3"):
            frame[label] = np.zeros(n, dtype=np.int8)
        # All positive labels are confined to the final chronological test segment.
        frame.loc[n - 30:n - 10, "attack"] = 1
        frame.loc[n - 30:n - 10, "attack_P1"] = 1
        frame.to_csv(path, index=False, compression="gzip")

    result = run_experiment(
        source,
        targets,
        tmp_path / "artifacts",
        thresholds=(0.5,),
        top_k=16,
        train_fraction=0.8,
    )
    assert result["status"] == "completed"
    assert all(capture["train_attack_rows"] == 0 for capture in result["dataset"]["target_captures"])
    assert all(capture["test_attack_rows"] == 20 for capture in result["dataset"]["target_captures"])
    assert all(row["predicted_positive_rows"] == 0 for row in result["results"])
    assert all(row["event_count"] == 1 for row in result["results"])

def test_chronological_etapr_zero_prediction_is_a_zero_score(monkeypatch):
    import experiments.scripts.run_hai_chronological as runner

    class UnexpectedLibraryCall:
        @staticmethod
        def evaluate_w_streams(*args, **kwargs):
            raise AssertionError("eTaPR should not be called for an empty prediction stream")

    monkeypatch.setattr(runner, "etapr", UnexpectedLibraryCall())
    timestamps = pd.Series(pd.date_range("2020-07-12T00:00:00Z", periods=6, freq="s"))
    y_true = np.asarray([0, 1, 1, 0, 0, 0], dtype=np.int8)
    y_pred = np.zeros(len(y_true), dtype=np.int8)

    result = runner._event_metrics_for_test(
        "test1.csv.gz", timestamps, y_true, y_pred, max_gap=2.0
    )
    assert result["event_count"] == 1
    assert result["predicted_event_count"] == 0
    assert result["eTaPR_f1"] == 0.0


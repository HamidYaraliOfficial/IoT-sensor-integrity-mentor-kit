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

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from experiments.scripts.run_hai_within_capture_random import run_experiment


def _write_data(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261226)
    times = pd.date_range("2020-07-11T00:00:00Z", periods=300, freq="s")
    source = {"time": times.strftime("%Y%m%d %H:%M:%S")}
    for p in range(1, 5):
        for k in range(1, 5):
            source[f"P{p}_TAG{k:02d}"] = 20 * p + rng.normal(0, .3, len(times))
    source_path = root / "train1.csv.gz"
    pd.DataFrame(source).to_csv(source_path, index=False, compression="gzip")

    targets = []
    for fold in range(1, 6):
        y = np.zeros(600, dtype=np.int8)
        y[60:75] = 1
        y[260:280] = 1
        y[450:465] = 1
        frame = {"time": pd.date_range(
            "2020-07-12T00:00:00Z", periods=len(y), freq="s"
        ).strftime("%Y%m%d %H:%M:%S")}
        frame["attack"] = y
        frame["attack_P1"] = y.copy()
        frame["attack_P2"] = np.roll(y, 30)
        frame["attack_P3"] = np.roll(y, 60)
        for p in range(1, 5):
            for k in range(1, 5):
                noise = rng.normal(0, .2, len(y))
                frame[f"P{p}_TAG{k:02d}"] = 20 * p + noise + y * (2.0 + k * .1)
        path = root / f"test{fold}.csv.gz"
        pd.DataFrame(frame).to_csv(path, index=False, compression="gzip")
        targets.append(path)
    return source_path, targets


def test_within_capture_random_split_is_reproducible_and_scored_only(tmp_path):
    source, targets = _write_data(tmp_path / "data")
    result = run_experiment(
        source,
        targets,
        tmp_path / "artifacts",
        seeds=(42,),
        thresholds=(0.5,),
    )
    assert result["status"] == "completed"
    assert result["protocol"]["split"] == "stratified random 80/20 within each capture"
    assert len(result["results"]) == 5 * 2
    assert len(result["summary"]) == 5 * 2
    assert len(result["macro_summary"]) == 2
    assert all(not row["held_out_rows_used_for_fit_or_feature_selection"] for row in result["results"])
    assert all(not row["held_out_labels_used_for_prediction"] for row in result["results"])
    assert all(row["held_out_labels_used_for_scoring_only"] for row in result["results"])
    assert all(row["split"] == "stratified_random_80_20_within_capture" for row in result["results"])
    assert (tmp_path / "artifacts" / "hai_within_capture_random_manifest.json").is_file()

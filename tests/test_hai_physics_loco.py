from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from experiments.scripts.run_hai_physics_loco import physics_feature_matrix, run_experiment


def _frame(rows: int = 360, seed: int = 123) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = pd.date_range("2020-07-11T00:00:00Z", periods=rows, freq="s")
    attack = np.zeros(rows, dtype=np.int8)
    attack[70:90] = 1
    attack[220:250] = 1
    frame = pd.DataFrame({
        "_timestamp": t,
        "P1_B2016": 5.0 + rng.normal(0, .1, rows) + attack * .5,
        "P1_PIT01": 5.0 + rng.normal(0, .12, rows) - attack * .4,
        "P1_PCV01D": 40 + rng.normal(0, 1, rows),
        "P1_PCV01Z": 40 + rng.normal(0, 1, rows) + attack * 12,
        "P1_PCV02D": 20 + rng.normal(0, 1, rows),
        "P1_PCV02Z": 20 + rng.normal(0, 1, rows) + attack * 8,
        "P1_B3004": 400 + rng.normal(0, 2, rows),
        "P1_LIT01": 400 + rng.normal(0, 3, rows) + attack * 20,
        "P1_LCV01D": 30 + rng.normal(0, 1, rows),
        "P1_LCV01Z": 30 + rng.normal(0, 1, rows),
        "P1_B3005": 1000 + rng.normal(0, 5, rows),
        "P1_FT03": 1000 + rng.normal(0, 5, rows) + attack * 90,
        "P1_FCV03D": 35 + rng.normal(0, 1, rows),
        "P1_FCV03Z": 35 + rng.normal(0, 1, rows),
        "P1_B4022": 30 + rng.normal(0, .2, rows),
        "P1_TIT01": 30 + rng.normal(0, .3, rows) + attack * 2,
        "P1_FCV01D": 25 + rng.normal(0, 1, rows),
        "P1_FCV01Z": 25 + rng.normal(0, 1, rows),
        "P1_FCV02D": 25 + rng.normal(0, 1, rows),
        "P1_FCV02Z": 25 + rng.normal(0, 1, rows),
        "P1_FT01": 1500 + rng.normal(0, 5, rows),
        "P2_SIT01": 100 + rng.normal(0, .3, rows),
        "P3_LIT01": 300 + rng.normal(0, .5, rows),
    })
    return frame


def test_physics_features_are_34_and_p2_p3_templates_are_degenerate():
    frame = _frame()
    matrix, names, metadata = physics_feature_matrix(frame)
    assert matrix.shape == (len(frame), 34)
    assert len(names) == 34
    assert len(set(names)) == 34
    assert metadata["feature_count"] == 34
    assert metadata["unavailable_setpoint_loops"] == ["P2-SC", "P3-LC"]
    assert np.isfinite(matrix).all()

    for loop in ("P2-SC", "P3-LC"):
        for suffix in (
            "tracking_error",
            "tracking_error_derivative",
            "valve_mismatch",
            "valve_mismatch_derivative",
        ):
            col = names.index(f"{loop}_{suffix}")
            assert np.all(matrix[:, col] == 0.0)


def test_physics_features_do_not_use_future_rows():
    frame = _frame(rows=100)
    original, names, _ = physics_feature_matrix(frame)
    changed = frame.copy()
    changed.loc[80:, "P1_PIT01"] += 500.0
    changed.loc[80:, "P1_FT03"] -= 300.0
    changed_matrix, _, _ = physics_feature_matrix(changed)
    assert np.allclose(original[:80], changed_matrix[:80], equal_nan=True)
    assert names.index("P1-PC_tracking_error") >= 0


def _write_data(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261226)
    times = pd.date_range("2020-07-11T00:00:00Z", periods=360, freq="s")
    source = {"time": times.strftime("%Y%m%d %H:%M:%S")}
    for p in range(1, 5):
        for k in range(1, 5):
            source[f"P{p}_TAG{k:02d}"] = 20 * p + rng.normal(0, .3, len(times))
    source_path = root / "train1.csv.gz"
    pd.DataFrame(source).to_csv(source_path, index=False, compression="gzip")
    targets = []
    for fold in range(1, 6):
        frame = _frame(rows=420, seed=fold)
        y = np.zeros(len(frame), dtype=np.int8)
        y[60:80] = 1
        y[250:275] = 1
        frame["time"] = frame["_timestamp"].dt.strftime("%Y%m%d %H:%M:%S")
        frame["attack"] = y
        frame["attack_P1"] = y.copy()
        frame["attack_P2"] = np.roll(y, 10)
        frame["attack_P3"] = np.roll(y, 20)
        frame = frame.drop(columns=["_timestamp"])
        for p in range(1, 5):
            for k in range(1, 5):
                if f"P{p}_TAG{k:02d}" not in frame.columns:
                    frame[f"P{p}_TAG{k:02d}"] = 20 * p + rng.normal(0, .3, len(frame))
        path = root / f"test{fold}.csv.gz"
        frame.to_csv(path, index=False, compression="gzip")
        targets.append(path)
    return source_path, targets


def test_physics_loco_end_to_end_has_all_folds_and_variants(tmp_path):
    source, targets = _write_data(tmp_path / "data")
    result = run_experiment(
        source,
        targets,
        tmp_path / "artifacts",
        top_k=16,
        thresholds=(0.5, 0.75),
    )
    assert result["status"] == "completed"
    assert result["protocol"]["etapr_available"] in (True, False)
    assert len(result["folds"]) == 5
    assert len(result["results"]) == 5 * 3 * 3 * 2
    assert len(result["summary"]) == 3 * 3 * 2
    assert result["protocol"]["feature_variants"] == [
        "physics_only", "global_temporal_only", "global_temporal_plus_physics"
    ]
    assert all(not fold["held_out_labels_used_for_fit_or_feature_selection"] for fold in result["folds"])
    assert all(not fold["held_out_labels_used_for_prediction"] for fold in result["folds"])
    assert all(fold["held_out_labels_used_for_scoring_only"] for fold in result["folds"])
    assert result["protocol"]["physics_feature_metadata"]["physics_only"]["feature_count"] == 34
    for name in (
        "hai_physics_loco_results.csv",
        "hai_physics_loco_summary.csv",
        "hai_physics_loco_selected_features.csv",
        "hai_physics_loco_report.md",
        "hai_physics_loco_manifest.json",
        "hai_physics_loco_summary.json",
    ):
        assert (tmp_path / "artifacts" / name).is_file()

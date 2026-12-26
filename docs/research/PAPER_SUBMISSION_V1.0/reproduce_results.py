#!/usr/bin/env python3
"""Validate preserved experiment manifests and rebuild manuscript summary tables.

This utility does NOT retrain detectors or regenerate target predictions. It
checks byte sizes and SHA-256 digests in the preserved workflow manifests, then
recomputes descriptive summaries and exploratory paired-fold tests from the
stored CSV result files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

DEFAULT_ARTIFACTS = Path(__file__).resolve().parent / "source_artifacts"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "data"
MANIFEST_RELATIVE = [
    "temporal/hai_temporal_context_manifest.json",
    "pid/hai_physics_loco_manifest.json",
    "chronological/hai_chronological_manifest.json",
    "supervised/hai_loco_supervised_manifest.json",
    "batadal/batadal_manifest.json",
    "piade/piade_benchmark_manifest.json",
    "normal_only/hai_feature_ablation_manifest.json",
    "random_split/hai_within_capture_random_manifest.json",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_manifests(artifact_root: Path) -> dict[str, Any]:
    checked: list[dict[str, Any]] = []
    errors: list[str] = []
    for relative in MANIFEST_RELATIVE:
        manifest_path = artifact_root / relative
        if not manifest_path.is_file():
            errors.append(f"missing manifest: {manifest_path}")
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        groups: list[dict[str, Any]] = []
        if isinstance(manifest.get("files"), dict):
            groups.append(manifest["files"])
        if isinstance(manifest.get("artifacts"), dict):
            groups.append(manifest["artifacts"])
        if not groups:
            errors.append(f"manifest has no file groups: {manifest_path}")
        for group in groups:
            for name, metadata in group.items():
                output_path = manifest_path.parent / name
                if not output_path.is_file():
                    errors.append(f"missing artifact: {output_path}")
                    continue
                size = output_path.stat().st_size
                expected_size = metadata.get("size_bytes", metadata.get("bytes"))
                digest = sha256(output_path)
                expected_hash = metadata.get("sha256")
                if expected_size is not None and size != int(expected_size):
                    errors.append(
                        f"size mismatch: {output_path}; expected {expected_size}, found {size}"
                    )
                if expected_hash and digest != expected_hash:
                    errors.append(f"SHA-256 mismatch: {output_path}")
                checked.append({
                    "path": str(output_path.relative_to(artifact_root)),
                    "bytes": size,
                    "sha256": digest,
                })
    if errors:
        raise RuntimeError("Manifest verification failed:\n" + "\n".join(errors))
    return {"manifest_files_verified": len(checked), "verified_files": checked, "errors": []}


def paired_stats(a: pd.Series, b: pd.Series) -> dict[str, Any]:
    joined = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    differences = joined["a"] - joined["b"]
    count = len(differences)
    if count > 1:
        interval = stats.t.interval(
            0.95,
            count - 1,
            loc=float(differences.mean()),
            scale=float(stats.sem(differences)),
        )
        t_test = stats.ttest_1samp(differences, 0)
        try:
            wilcoxon_p = float(
                stats.wilcoxon(differences, alternative="two-sided", method="exact").pvalue
            )
        except ValueError:
            wilcoxon_p = 1.0
    else:
        interval = (np.nan, np.nan)
        t_test = type("Test", (), {"pvalue": np.nan})()
        wilcoxon_p = np.nan
    return {
        "n_folds": count,
        "mean_difference": float(differences.mean()) if count else None,
        "sample_sd_difference": float(differences.std(ddof=1)) if count > 1 else None,
        "paired_t_ci95_low": float(interval[0]),
        "paired_t_ci95_high": float(interval[1]),
        "paired_t_p": float(t_test.pvalue),
        "exact_wilcoxon_p": wilcoxon_p,
        "fold_differences": [float(value) for value in differences.tolist()],
    }


def metric_summary(frame: pd.DataFrame, keys: list[str], metrics: list[str]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for values, group in frame.groupby(keys, dropna=False):
        values = values if isinstance(values, tuple) else (values,)
        row: dict[str, Any] = dict(zip(keys, values, strict=True))
        for metric in metrics:
            series = group[metric].dropna()
            row[f"{metric}_mean"] = float(series.mean()) if len(series) else None
            row[f"{metric}_sd"] = float(series.std(ddof=1)) if len(series) > 1 else None
        row["fold_or_capture_n"] = (
            int(group["capture"].nunique()) if "capture" in group else int(len(group))
        )
        rows.append(row)
    return pd.DataFrame(rows)


def json_safe(value: Any) -> Any:
    """Convert pandas/NumPy missing and scalar values to strict JSON types."""
    if value is None or value is pd.NA:
        return None
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if pd.isna(value):
        return None
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts-root", type=Path, default=DEFAULT_ARTIFACTS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    artifact_root = args.artifacts_root.resolve()
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    validation = verify_manifests(artifact_root)
    temporal = pd.read_csv(artifact_root / "temporal/hai_temporal_context_results.csv")
    pid = pd.read_csv(artifact_root / "pid/hai_physics_loco_results.csv")
    chronological = pd.read_csv(artifact_root / "chronological/hai_chronological_results.csv")
    supervised = pd.read_csv(artifact_root / "supervised/hai_loco_supervised_results.csv")
    normal = pd.read_csv(artifact_root / "normal_only/hai_feature_ablation_results.csv")
    random_macro = pd.read_csv(artifact_root / "random_split/hai_within_capture_random_macro.csv")
    batadal = pd.read_csv(artifact_root / "batadal/batadal_results.csv")
    piade = pd.read_csv(artifact_root / "piade/piade_method_summary.csv")

    # HAI global-label Extra Trees temporal representation.
    temporal_main = temporal[
        (temporal.process == "P4")
        & (temporal.model == "extra_trees")
        & (temporal.feature_variant == "global_temporal")
    ].copy()
    temporal_summary = metric_summary(
        temporal_main,
        ["threshold"],
        [
            "precision", "recall", "f1", "false_positive_rate", "event_f1",
            "eTaPR_f1", "false_alarms_per_process_hour", "mean_detection_delay_seconds",
        ],
    )
    temporal_summary.to_csv(output_dir / "HAI_temporal_LOCO_threshold_summary.csv", index=False)
    temporal_main.to_csv(output_dir / "HAI_temporal_LOCO_capture_results.csv", index=False)

    # Matched global-context feature comparisons for the same captures/model/threshold.
    p4_extra = temporal[
        (temporal.process == "P4") & (temporal.model == "extra_trees")
    ].copy()
    paired_temporal_rows: list[dict[str, Any]] = []
    for threshold in (0.75, 0.90):
        selected = p4_extra[p4_extra.threshold == threshold]
        for metric in [
            "f1", "event_f1", "eTaPR_f1", "false_positive_rate",
            "false_alarms_per_process_hour",
        ]:
            global_temporal = selected[
                selected.feature_variant == "global_temporal"
            ].set_index("capture")[metric]
            global_level = selected[
                selected.feature_variant == "global_level"
            ].set_index("capture")[metric]
            paired_temporal_rows.append({
                "threshold": threshold,
                "metric": metric,
                "comparison": "global_temporal - global_level",
                **paired_stats(global_temporal, global_level),
            })
    pd.DataFrame(paired_temporal_rows).to_csv(
        output_dir / "HAI_temporal_paired_tests.csv", index=False
    )

    # Full model-family comparison at each predeclared threshold.
    model_family = temporal[
        (temporal.process == "P4") & (temporal.feature_variant == "global_temporal")
    ].copy()
    model_family_summary = metric_summary(
        model_family,
        ["model", "threshold"],
        [
            "precision", "recall", "f1", "false_positive_rate", "event_f1",
            "eTaPR_f1", "false_alarms_per_process_hour", "mean_detection_delay_seconds",
            "average_precision", "roc_auc",
        ],
    )
    model_family_summary.to_csv(output_dir / "HAI_temporal_model_family_summary.csv", index=False)

    # PID ablation and paired feature increment.
    pid_main = pid[(pid.process == "P4") & (pid.model == "extra_trees")].copy()
    pid_summary = metric_summary(
        pid_main,
        ["feature_variant", "threshold"],
        [
            "precision", "recall", "f1", "false_positive_rate", "event_f1",
            "eTaPR_f1", "false_alarms_per_process_hour", "average_precision", "roc_auc",
        ],
    )
    pid_main.to_csv(output_dir / "HAI_PID_LOCO_capture_results.csv", index=False)
    pid_summary.to_csv(output_dir / "HAI_PID_LOCO_summary.csv", index=False)
    paired_pid_rows: list[dict[str, Any]] = []
    for threshold in (0.75, 0.90):
        selected = pid_main[pid_main.threshold == threshold]
        for metric in [
            "f1", "event_f1", "eTaPR_f1", "false_positive_rate",
            "false_alarms_per_process_hour",
        ]:
            combined = selected[
                selected.feature_variant == "global_temporal_plus_physics"
            ].set_index("capture")[metric]
            temporal_only = selected[
                selected.feature_variant == "global_temporal_only"
            ].set_index("capture")[metric]
            paired_pid_rows.append({
                "threshold": threshold,
                "metric": metric,
                "comparison": "global_temporal_plus_physics - global_temporal_only",
                **paired_stats(combined, temporal_only),
            })
    pd.DataFrame(paired_pid_rows).to_csv(output_dir / "HAI_PID_paired_tests.csv", index=False)

    # Chronological forward-time within-capture results.
    chrono_main = chronological[
        (chronological.model == "extra_trees")
        & (chronological.feature_variant == "global_temporal")
        & (chronological.threshold == 0.50)
    ].copy()
    chrono_main.to_csv(output_dir / "HAI_chronological_capture_results.csv", index=False)
    chrono_summary_rows: list[dict[str, Any]] = []
    for scope, selected in [
        ("all_five_suffixes", chrono_main),
        ("four_attack_positive_suffixes", chrono_main[chrono_main.event_count > 0]),
    ]:
        row: dict[str, Any] = {"scope": scope, "capture_count": int(selected.capture.nunique())}
        for metric in [
            "precision", "recall", "f1", "false_positive_rate", "event_f1",
            "eTaPR_f1", "false_alarms_per_process_hour",
        ]:
            series = selected[metric].dropna()
            row[f"{metric}_mean"] = float(series.mean()) if len(series) else None
            row[f"{metric}_sd"] = float(series.std(ddof=1)) if len(series) > 1 else None
        chrono_summary_rows.append(row)
    pd.DataFrame(chrono_summary_rows).to_csv(
        output_dir / "HAI_chronological_summary.csv", index=False
    )

    # HAI normal-only multi-capture ablation.
    normal_main = normal[normal.model != "negative_control"].copy()
    normal_summary = metric_summary(
        normal_main,
        ["model", "feature_dimension", "nominal_fpr"],
        [
            "precision", "recall", "f1", "false_positive_rate", "event_f1",
            "eTaPR_macro_f1", "false_alarms_per_process_hour",
        ],
    )
    normal_main.to_csv(output_dir / "HAI_normal_only_ablation_capture_results.csv", index=False)
    normal_summary.to_csv(output_dir / "HAI_normal_only_ablation_summary.csv", index=False)
    random_macro.to_csv(output_dir / "HAI_random_split_summary.csv", index=False)

    # Prior supervised baseline, reported separately from the temporal-context experiment.
    supervised_baseline = supervised[
        (supervised.model == "random_forest")
        & (supervised.probability_threshold == 0.75)
    ].copy()
    supervised_baseline.to_csv(output_dir / "HAI_supervised_LOCO_RF075.csv", index=False)

    # BATADAL, PIADE and main paper comparison tables.
    batadal.to_csv(output_dir / "BATADAL_all_operating_points.csv", index=False)
    piade.to_csv(output_dir / "PIADE_method_summary.csv", index=False)

    main_table = temporal_summary[temporal_summary.threshold.isin([0.75, 0.90])].copy()
    main_table.to_csv(output_dir / "PAPER_MAIN_RESULT_TABLE.csv", index=False)

    summary = {
        "validation": validation,
        "dataset_pins": {
            "HAI_21_03_commit": "2a814cebc9a66b06c9e5cd545e2d72e65d383737",
            "BATADAL_mirror_commit": "f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f",
            "PIADE_DOI": "10.5281/zenodo.7071747",
        },
        "HAI_temporal_LOCO_global_temporal_ExtraTrees": temporal_summary.to_dict(orient="records"),
        "HAI_temporal_paired_tests": paired_temporal_rows,
        "HAI_temporal_model_family": model_family_summary.to_dict(orient="records"),
        "HAI_PID_LOCO_ExtraTrees": pid_summary.to_dict(orient="records"),
        "HAI_PID_paired_tests": paired_pid_rows,
        "HAI_chronological_summary": chrono_summary_rows,
        "HAI_normal_only_top_configurations": normal_summary.sort_values(
            "f1_mean", ascending=False
        ).head(8).to_dict(orient="records"),
        "HAI_random_split_summary": random_macro.to_dict(orient="records"),
        "BATADAL_all_results": batadal.to_dict(orient="records"),
        "PIADE_methods": piade.to_dict(orient="records"),
        "retraining_performed": False,
        "interpretation": "Tables are reproduced from preserved result artifacts; this script does not retrain models.",
    }
    (output_dir / "REPRODUCED_RESULTS.json").write_text(
        json.dumps(json_safe(summary), indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    print(json.dumps({
        "status": "PASS",
        "artifact_root": str(artifact_root),
        "manifest_files_verified": validation["manifest_files_verified"],
        "output_tables": len(list(output_dir.glob("*.csv"))),
    }, indent=2))


if __name__ == "__main__":
    main()

"""Within-capture random-split diagnostic for HAI 21.03.

This intentionally answers a different question from leave-one-capture-out:
can a model interpolate among labelled rows from the same capture? Random
row-level splitting can put temporally adjacent observations in both partitions,
so these scores are optimistic and are never presented as capture-transfer or
field-generalization performance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import statistics
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier

from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_temporal_context_loco import (
    DATASET_COMMIT,
    EXPECTED_TESTS,
    _labels,
    _level_matrix,
    _load_capture,
    _select_columns_from_normal_source,
    _sha256,
    _write_csv,
)

MODELS = ("decision_tree", "random_forest")
THRESHOLDS = (0.25, 0.50, 0.75)
DEFAULT_SEEDS = (20261226, 20261227, 20261228)


def _make_model(name: str, seed: int):
    if name == "decision_tree":
        return DecisionTreeClassifier(random_state=seed, min_samples_leaf=2)
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=150,
            max_features="sqrt",
            min_samples_leaf=2,
            n_jobs=2,
            random_state=seed,
        )
    raise ValueError(f"unknown model: {name}")


def run_experiment(
    source_path: Path,
    target_paths: list[Path],
    output_dir: Path,
    *,
    seeds: tuple[int, ...] = DEFAULT_SEEDS,
    thresholds: tuple[float, ...] = THRESHOLDS,
    top_k: int | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    source_path = source_path.expanduser().resolve()
    targets = [p.expanduser().resolve() for p in target_paths]
    if not source_path.is_file() or any(not p.is_file() for p in targets):
        raise FileNotFoundError("pinned HAI train1 and five labelled test captures are required")
    if len(targets) != 5 or sorted(p.name for p in targets) != sorted(EXPECTED_TESTS):
        raise ValueError(f"exactly {EXPECTED_TESTS} are required")
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be non-empty and unique")
    if tuple(sorted(set(thresholds))) != thresholds or any(not 0 < t < 1 for t in thresholds):
        raise ValueError("thresholds must be unique ascending values in (0, 1)")

    selected = _select_columns_from_normal_source(source_path)
    global_columns = selected["GLOBAL"]
    all_rows: list[dict[str, Any]] = []
    capture_metadata = []

    for capture_index, path in enumerate(sorted(targets, key=lambda p: p.name)):
        frame, label_cols = _load_capture(path, selected)
        if label_cols["P4"].casefold() != "attack":
            raise ValueError("P4 global task must use the publisher's global attack label")
        x_raw, feature_names = _level_matrix(frame, global_columns)
        y = _labels(frame[label_cols["P4"]], f"{path.name}.{label_cols['P4']}")
        if np.unique(y).size != 2 or int(y.sum()) < len(seeds) + 1:
            raise ValueError(f"{path.name} does not contain enough examples of both classes")
        capture_metadata.append({
            "capture": path.name,
            "rows": int(len(frame)),
            "attack_rows": int(y.sum()),
            "attack_prevalence": float(y.mean()),
            "sha256": _sha256(path),
            "start": frame["_timestamp"].min().isoformat(),
            "end": frame["_timestamp"].max().isoformat(),
        })

        for seed_index, seed in enumerate(seeds):
            train_idx, test_idx = train_test_split(
                np.arange(len(y)),
                test_size=0.20,
                random_state=int(seed),
                stratify=y,
            )
            y_train = y[train_idx]
            y_test = y[test_idx]
            imputer = SimpleImputer(strategy="median", keep_empty_features=True)
            x_train = imputer.fit_transform(x_raw[train_idx])
            x_test = imputer.transform(x_raw[test_idx])

            if top_k is not None:
                from sklearn.feature_selection import SelectKBest, f_classif

                k = min(int(top_k), x_train.shape[1])
                selector = SelectKBest(score_func=f_classif, k=k)
                x_train = selector.fit_transform(x_train, y_train)
                x_test = selector.transform(x_test)
                selected_names = [
                    name for name, keep in zip(feature_names, selector.get_support(), strict=True)
                    if keep
                ]
            else:
                selected_names = feature_names

            for model_index, model_name in enumerate(MODELS):
                model = _make_model(model_name, int(seed) + capture_index * 100 + model_index)
                model.fit(x_train, y_train)
                probabilities = model.predict_proba(x_test)[:, 1]
                ap = float(average_precision_score(y_test, probabilities))
                auc = float(roc_auc_score(y_test, probabilities))
                for threshold in thresholds:
                    predictions = (probabilities >= threshold).astype(np.int8)
                    metrics = point_metrics(y_test, predictions)
                    all_rows.append({
                        "capture": path.name,
                        "split": "stratified_random_80_20_within_capture",
                        "seed": int(seed),
                        "model": model_name,
                        "threshold": float(threshold),
                        "train_rows": int(len(train_idx)),
                        "test_rows": int(len(test_idx)),
                        "train_attack_rows": int(y_train.sum()),
                        "test_attack_rows": int(y_test.sum()),
                        "test_attack_prevalence": float(y_test.mean()),
                        "candidate_feature_count": int(len(feature_names)),
                        "selected_feature_count": int(len(selected_names)),
                        "selected_features": json.dumps(selected_names, ensure_ascii=False),
                        "predicted_positive_rows": int(predictions.sum()),
                        "average_precision": ap,
                        "roc_auc": auc,
                        "prediction_sha256": hashlib.sha256(predictions.tobytes()).hexdigest(),
                        "held_out_rows_used_for_fit_or_feature_selection": False,
                        "held_out_labels_used_for_prediction": False,
                        "held_out_labels_used_for_scoring_only": True,
                        **metrics,
                    })

    summary_rows: list[dict[str, Any]] = []
    metric_names = (
        "precision", "recall", "f1", "accuracy", "false_positive_rate",
        "average_precision", "roc_auc",
    )
    frame_results = pd.DataFrame(all_rows)
    for capture in sorted(frame_results["capture"].unique()):
        for model in MODELS:
            for threshold in thresholds:
                group = frame_results[
                    (frame_results["capture"] == capture)
                    & (frame_results["model"] == model)
                    & (frame_results["threshold"] == threshold)
                ]
                row: dict[str, Any] = {
                    "capture": capture,
                    "model": model,
                    "threshold": threshold,
                    "seed_count": int(group["seed"].nunique()),
                    "summary_type": "mean and sample SD over repeated within-capture random splits",
                }
                for metric in metric_names:
                    values = group[metric].astype(float).tolist()
                    row[f"{metric}_mean"] = float(statistics.mean(values))
                    row[f"{metric}_sample_sd"] = float(statistics.stdev(values)) if len(values) > 1 else 0.0
                summary_rows.append(row)

    macro_rows = []
    summary_frame = pd.DataFrame(summary_rows)
    for model in MODELS:
        for threshold in thresholds:
            group = summary_frame[
                (summary_frame["model"] == model)
                & (summary_frame["threshold"] == threshold)
            ]
            row = {
                "scope": "macro_mean_across_five_captures",
                "model": model,
                "threshold": threshold,
                "capture_count": int(group["capture"].nunique()),
                "seed_count_per_capture": len(seeds),
                "summary_type": "descriptive macro mean across five files from one HIL testbed; not a confidence interval",
            }
            for metric in metric_names:
                values = group[f"{metric}_mean"].astype(float).tolist()
                row[f"{metric}_mean"] = float(statistics.mean(values))
                row[f"{metric}_capture_sample_sd"] = float(statistics.stdev(values)) if len(values) > 1 else 0.0
            macro_rows.append(row)

    output = output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    results_path = output / "hai_within_capture_random_results.csv"
    summary_path = output / "hai_within_capture_random_summary.csv"
    macro_path = output / "hai_within_capture_random_macro.csv"
    report_path = output / "hai_within_capture_random_report.md"
    _write_csv(results_path, all_rows)
    _write_csv(summary_path, summary_rows)
    _write_csv(macro_path, macro_rows)

    report = [
        "# HAI 21.03 within-capture random-split diagnostic",
        "",
        "**This is not a capture-transfer or deployment-generalization experiment.**",
        "Rows are randomly stratified within each labelled capture. Temporally adjacent observations and samples from the same attack episode can therefore occur in both train and test. Point metrics are reported; event metrics are intentionally omitted for this interleaved evaluation.",
        "",
        f"- Pinned dataset commit: {DATASET_COMMIT}",
        f"- Captures: {len(capture_metadata)}",
        f"- Seeds per capture: {len(seeds)}",
        "- Split: stratified random 80/20 within each capture",
        "- Target: publisher global attack label",
        "- Features: all source-schema-validated numeric P1-P4 telemetry levels",
        "- Imputation is fitted on each random training partition only.",
        "- No held-out rows or labels are used for fitting, feature selection or prediction.",
        "",
        "## Macro results across the five captures",
        "",
        "| Model | Threshold | Point F1 | Precision | Recall | FPR | PR-AUC | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in macro_rows:
        report.append(
            f"| {row['model']} | {row['threshold']:.2f} | {row['f1_mean']:.4f} | "
            f"{row['precision_mean']:.4f} | {row['recall_mean']:.4f} | "
            f"{row['false_positive_rate_mean']:.4f} | {row['average_precision_mean']:.4f} | "
            f"{row['roc_auc_mean']:.4f} |"
        )
    report.extend([
        "",
        "## Interpretation boundary",
        "",
        "- These values answer whether the model interpolates among labelled rows from the same capture.",
        "- They must not be compared as equivalent to leave-one-complete-capture-out scores.",
        "- Random row splitting is optimistic for autocorrelated time series because neighbouring observations can appear in both partitions.",
        "- Event-level metrics are not reported because the test partition is interleaved across the timeline.",
        "- All five captures are from the same HIL testbed; they are not independent plants.",
    ])
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    summary = {
        "status": "completed",
        "experiment_id": "hai-21.03-within-capture-random-diagnostic-v1",
        "dataset": {
            "name": "HAI 21.03",
            "commit": DATASET_COMMIT,
            "target_captures": capture_metadata,
        },
        "protocol": {
            "split": "stratified random 80/20 within each capture",
            "seeds": list(seeds),
            "target": "publisher global attack label",
            "feature_scope": "all source-schema-validated numeric P1-P4 telemetry levels",
            "models": list(MODELS),
            "thresholds": list(thresholds),
            "held_out_rows_used_for_fit_or_feature_selection": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
            "event_metrics_omitted_because_test_rows_are_interleaved": True,
            "generalization_scope": "within-capture interpolation only",
        },
        "results": all_rows,
        "summary": summary_rows,
        "macro_summary": macro_rows,
        "limitations": [
            "Random row-level split can place autocorrelated neighbouring observations and rows from the same attack episode in both partitions.",
            "These results are not comparable to leave-one-complete-capture-out as a generalization test.",
            "No event-level metrics are computed for the interleaved test partition.",
            "All five captures come from one HIL testbed.",
        ],
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
    }
    summary_json = output / "hai_within_capture_random_summary.json"
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    outputs = [results_path, summary_path, macro_path, report_path]
    manifest = {
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "files": {p.name: {"size_bytes": p.stat().st_size, "sha256": _sha256(p)} for p in outputs},
        "raw_dataset_committed": False,
    }
    manifest_path = output / "hai_within_capture_random_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = _sha256(manifest_path)
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-train-csv-gz", type=Path, required=True)
    parser.add_argument("--target-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/hai-within-capture-random"))
    parser.add_argument("--seeds", type=int, nargs="+", default=list(DEFAULT_SEEDS))
    parser.add_argument("--thresholds", type=float, nargs="+", default=list(THRESHOLDS))
    parser.add_argument("--top-k", type=int, default=None)
    args = parser.parse_args()
    summary = run_experiment(
        args.source_train_csv_gz,
        args.target_csv_gz,
        args.output_dir,
        seeds=tuple(args.seeds),
        thresholds=tuple(args.thresholds),
        top_k=args.top_k,
    )
    print(json.dumps({
        "status": summary["status"],
        "experiment_id": summary["experiment_id"],
        "result_rows": len(summary["results"]),
        "summary_rows": len(summary["summary"]),
        "macro_rows": len(summary["macro_summary"]),
        "elapsed_seconds": summary["elapsed_seconds"],
        "manifest_sha256": summary["manifest_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

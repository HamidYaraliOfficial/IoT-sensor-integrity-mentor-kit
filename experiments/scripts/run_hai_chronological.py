"""Chronological within-capture HAI diagnostic.

Train on the first 80% of each capture and evaluate on the final 20%.
This is a forward-time within-capture test, not a held-out-capture test.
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
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.utils.class_weight import compute_sample_weight

try:
    from eTaPR_pkg import etapr
except ImportError:
    etapr = None

from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_temporal_context_loco import (
    DATASET_COMMIT,
    EXPECTED_TESTS,
    _causal_matrix,
    _event_ids,
    _labels,
    _level_matrix,
    _load_capture,
    _max_gap,
    _select_columns_from_normal_source,
    _sha256,
    _write_csv,
)

MODELS = ("random_forest", "extra_trees", "hist_gradient_boosting")
VARIANTS = ("global_level", "global_temporal")
THRESHOLDS = (0.25, 0.50, 0.75)
RANDOM_STATE = 20261226


def _make_model(name: str, seed: int):
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=180,
            max_depth=24,
            min_samples_leaf=4,
            max_features="sqrt",
            n_jobs=2,
            random_state=seed,
        )
    if name == "extra_trees":
        return ExtraTreesClassifier(
            n_estimators=180,
            max_depth=26,
            min_samples_leaf=4,
            max_features="sqrt",
            n_jobs=2,
            random_state=seed,
        )
    if name == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(
            learning_rate=0.06,
            max_iter=160,
            max_leaf_nodes=31,
            min_samples_leaf=50,
            l2_regularization=2.0,
            early_stopping=False,
            random_state=seed,
        )
    raise ValueError(f"unknown model: {name}")


def _fit_preprocessor(
    x_train_raw: np.ndarray,
    x_test_raw: np.ndarray,
    y_train: np.ndarray,
    names: list[str],
    top_k: int,
):
    imputer = SimpleImputer(strategy="median", keep_empty_features=True)
    x_train = imputer.fit_transform(x_train_raw)
    x_test = imputer.transform(x_test_raw)

    # Remove constant dimensions before F-score ranking; all choices use train only.
    variances = np.nanvar(x_train, axis=0)
    varying = np.isfinite(variances) & (variances > 0.0)
    if not varying.any():
        raise ValueError("all chronological training features are constant")
    x_train = x_train[:, varying]
    x_test = x_test[:, varying]
    names = [name for name, keep in zip(names, varying, strict=True) if keep]

    if np.unique(y_train).size == 2:
        selector = SelectKBest(score_func=f_classif, k=min(top_k, x_train.shape[1]))
        x_train = selector.fit_transform(x_train, y_train)
        x_test = selector.transform(x_test)
        selected_names = [
            name for name, keep in zip(names, selector.get_support(), strict=True) if keep
        ]
    else:
        selected_names = names[: min(top_k, len(names))]
        indices = np.arange(len(selected_names))
        x_train = x_train[:, indices]
        x_test = x_test[:, indices]
    return x_train, x_test, selected_names


def _event_metrics_for_test(
    capture: str,
    timestamps: pd.Series,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    max_gap: float,
) -> dict[str, Any]:
    event_frame = pd.DataFrame({
        "sensor_id": ["P4_GLOBAL"] * len(y_true),
        "event_time": timestamps.to_numpy(),
        "attack_event_id": _event_ids(y_true, timestamps, max_gap, f"{capture}-P4"),
        "label": y_true,
    })
    metrics = event_metrics(
        event_frame,
        y_pred,
        tolerance_seconds=0.0,
        merge_gap_seconds=max_gap,
    )
    etapr_f1 = None
    if etapr is not None and y_true.any():
        if not y_pred.any():
            etapr_f1 = 0.0
        else:
            try:
                etapr_f1 = float(etapr.evaluate_w_streams(
                    y_true.tolist(), y_pred.tolist(), theta_p=0.5, theta_r=0.1, delta=0.0
                )["f1"])
            except (ValueError, ZeroDivisionError, IndexError, TypeError, AttributeError):
                # eTaPR returns an internal AttributeError for some degenerate
                # range combinations. Keep such cells as NA, not a fake zero.
                etapr_f1 = None
    return {
        "event_count": int(metrics["event_count"]),
        "predicted_event_count": int(metrics["predicted_event_count"]),
        "detected_events": int(metrics["detected_events"]),
        "missed_events": int(metrics["missed_events"]),
        "false_alarm_events": int(metrics["false_alarm_events"]),
        "event_precision": float(metrics["event_precision"]),
        "event_recall": float(metrics["event_recall"]),
        "event_f1": float(metrics["event_f1"]),
        "mean_detection_delay_seconds": float(metrics["mean_detection_delay_seconds"]),
        "false_alarms_per_process_hour": float(metrics["false_alarms_per_sensor_hour"]),
        "eTaPR_f1": etapr_f1,
    }


def run_experiment(
    source_path: Path,
    target_paths: list[Path],
    output_dir: Path,
    *,
    thresholds: tuple[float, ...] = THRESHOLDS,
    top_k: int = 64,
    train_fraction: float = 0.80,
) -> dict[str, Any]:
    started = time.perf_counter()
    source_path = source_path.expanduser().resolve()
    targets = sorted((p.expanduser().resolve() for p in target_paths), key=lambda p:p.name)
    if not source_path.is_file() or any(not p.is_file() for p in targets):
        raise FileNotFoundError("pinned HAI train1 and five labelled test captures are required")
    if len(targets) != 5 or [p.name for p in targets] != sorted(EXPECTED_TESTS):
        raise ValueError(f"exactly {EXPECTED_TESTS} are required")
    if not 0.5 <= train_fraction < 1:
        raise ValueError("train_fraction must be in [0.5, 1)")
    if tuple(sorted(set(thresholds))) != thresholds or any(not 0 < t < 1 for t in thresholds):
        raise ValueError("thresholds must be unique ascending values in (0, 1)")

    selected = _select_columns_from_normal_source(source_path)
    columns = selected["GLOBAL"]
    result_rows: list[dict[str, Any]] = []
    feature_rows: list[dict[str, Any]] = []
    capture_meta = []

    for capture_idx, path in enumerate(targets):
        frame, label_cols = _load_capture(path, selected)
        y = _labels(frame[label_cols["P4"]], f"{path.name}.{label_cols['P4']}")
        cut = int(len(frame) * train_fraction)
        if cut <= 0 or cut >= len(frame):
            raise ValueError(f"invalid chronological split for {path.name}")
        y_train, y_test = y[:cut], y[cut:]
        timestamps_test = frame["_timestamp"].iloc[cut:].reset_index(drop=True)
        if np.unique(y_train).size == 0:
            raise ValueError(f"empty training label set for {path.name}")

        capture_meta.append({
            "capture": path.name,
            "rows": int(len(frame)),
            "train_rows": int(cut),
            "test_rows": int(len(frame)-cut),
            "train_attack_rows": int(y_train.sum()),
            "test_attack_rows": int(y_test.sum()),
            "train_attack_prevalence": float(y_train.mean()),
            "test_attack_prevalence": float(y_test.mean()),
            "sha256": _sha256(path),
            "start": frame["_timestamp"].min().isoformat(),
            "train_end": frame["_timestamp"].iloc[cut-1].isoformat(),
            "test_start": frame["_timestamp"].iloc[cut].isoformat(),
            "end": frame["_timestamp"].max().isoformat(),
            "held_out_test_labels_used_for_fit_or_prediction": False,
        })

        matrices: dict[str, tuple[np.ndarray,list[str]]] = {
            "global_level": _level_matrix(frame, columns),
            "global_temporal": _causal_matrix(frame, columns),
        }

        for variant in VARIANTS:
            matrix, feature_names = matrices[variant]
            x_train_raw = matrix[:cut]
            x_test_raw = matrix[cut:]
            x_train, x_test, selected_names = _fit_preprocessor(
                x_train_raw, x_test_raw, y_train, feature_names, top_k
            )
            weights = (
                compute_sample_weight(class_weight="balanced", y=y_train)
                if np.unique(y_train).size == 2
                else np.ones(len(y_train), dtype=np.float64)
            )

            for model_idx, model_name in enumerate(MODELS):
                if np.unique(y_train).size == 1:
                    # A forward-time training prefix may contain no attacks.
                    # Fail-safe baseline: emit the sole observed class; never
                    # inspect the held-out labels to synthesize a model.
                    probabilities = np.full(
                        len(y_test), float(y_train[0]), dtype=np.float64
                    )
                else:
                    model = _make_model(model_name, RANDOM_STATE + capture_idx*100 + model_idx)
                    model.fit(x_train, y_train, sample_weight=weights)
                    classes = model.classes_
                    probabilities = model.predict_proba(x_test)[:, list(classes).index(1)]

                ap = float(average_precision_score(y_test, probabilities)) if y_test.any() else None
                auc = float(roc_auc_score(y_test, probabilities)) if np.unique(y_test).size == 2 else None
                max_gap = _max_gap(timestamps_test)
                for threshold in thresholds:
                    predictions = (probabilities >= threshold).astype(np.int8)
                    point = point_metrics(y_test, predictions)
                    event = _event_metrics_for_test(
                        path.name, timestamps_test, y_test, predictions, max_gap
                    )
                    result_rows.append({
                        "capture": path.name,
                        "split": "chronological_first_80pct_train_last_20pct_test",
                        "train_fraction": float(train_fraction),
                        "feature_variant": variant,
                        "feature_scope": "all available P1-P4 numeric telemetry",
                        "model": model_name,
                        "threshold": float(threshold),
                        "train_rows": int(cut),
                        "test_rows": int(len(y_test)),
                        "train_attack_rows": int(y_train.sum()),
                        "test_attack_rows": int(y_test.sum()),
                        "train_attack_prevalence": float(y_train.mean()),
                        "test_attack_prevalence": float(y_test.mean()),
                        "feature_count": int(len(selected_names)),
                        "selected_features": json.dumps(selected_names, ensure_ascii=False),
                        "average_precision": ap,
                        "predicted_positive_rows": int(predictions.sum()),
                        "roc_auc": auc,
                        "prediction_sha256": hashlib.sha256(predictions.tobytes()).hexdigest(),
                        "held_out_test_rows_used_for_fit_or_feature_selection": False,
                        "held_out_test_rows_used_for_prediction": False,
                        "held_out_test_labels_used_for_prediction": False,
                        "held_out_test_labels_used_for_scoring_only": True,
                        "left_censored_attack_at_test_start": bool(y_test.size and y_test[0] == 1),
                        **point,
                        **event,
                    })
                    feature_rows.extend({
                        "capture": path.name,
                        "feature_variant": variant,
                        "feature_rank": rank+1,
                        "feature": name,
                    } for rank,name in enumerate(selected_names))

    summary_rows=[]
    frame_results=pd.DataFrame(result_rows)
    metric_names=(
        "precision","recall","f1","accuracy","false_positive_rate",
        "event_precision","event_recall","event_f1","eTaPR_f1",
        "false_alarms_per_process_hour","average_precision","roc_auc"
    )
    for variant in VARIANTS:
        for model in MODELS:
            for threshold in thresholds:
                group=frame_results[
                    (frame_results["feature_variant"]==variant)
                    &(frame_results["model"]==model)
                    &(frame_results["threshold"]==threshold)
                ]
                row={
                    "feature_variant":variant,
                    "model":model,
                    "threshold":threshold,
                    "capture_count":int(group["capture"].nunique()),
                    "summary_type":"unweighted descriptive mean/sample SD across five HAI files from one testbed",
                }
                for metric in metric_names:
                    vals=[float(v) for v in group[metric] if pd.notna(v)]
                    row[f"{metric}_mean"]=float(statistics.mean(vals)) if vals else None
                    row[f"{metric}_sample_sd"]=float(statistics.stdev(vals)) if len(vals)>1 else (0.0 if vals else None)
                summary_rows.append(row)

    output=output_dir.expanduser().resolve()
    output.mkdir(parents=True,exist_ok=True)
    results_path=output/"hai_chronological_results.csv"
    summary_path=output/"hai_chronological_summary.csv"
    features_path=output/"hai_chronological_features.csv"
    report_path=output/"hai_chronological_report.md"
    _write_csv(results_path,result_rows)
    _write_csv(summary_path,summary_rows)
    _write_csv(features_path,feature_rows)

    report=[
        "# HAI 21.03 chronological within-capture evaluation",
        "",
        "**This is a future-segment within-capture test, not a held-out-capture experiment.**",
        f"Each capture is split by time: first {train_fraction:.0%} for training and final {1-train_fraction:.0%} for testing.",
        "The held-out final segment is contiguous. Features are causal; rolling history at the start of the test segment may use prior training-period sensor values but never test labels.",
        "If an attack is already active at the test boundary, the first test event is left-censored; this is flagged in the row-level results.",
        "",
        "| Feature variant | Model | Threshold | Point F1 | Event F1 | eTaPR F1 | Precision | Recall | FPR | False alarms/process-hour |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        report.append(
            f"| {row['feature_variant']} | {row['model']} | {row['threshold']:.2f} | "
            f"{row['f1_mean'] if row['f1_mean'] is not None else 'NA'} | "
            f"{row['event_f1_mean'] if row['event_f1_mean'] is not None else 'NA'} | "
            f"{row['eTaPR_f1_mean'] if row['eTaPR_f1_mean'] is not None else 'NA'} | "
            f"{row['precision_mean'] if row['precision_mean'] is not None else 'NA'} | "
            f"{row['recall_mean'] if row['recall_mean'] is not None else 'NA'} | "
            f"{row['false_positive_rate_mean'] if row['false_positive_rate_mean'] is not None else 'NA'} | "
            f"{row['false_alarms_per_process_hour_mean'] if row['false_alarms_per_process_hour_mean'] is not None else 'NA'} |"
        )
    report.extend([
        "",
        "## Limitations",
        "",
        "- Labels from the first 80% of a capture are used for supervised training; this is not zero-day or unsupervised detection.",
        "- It tests future-segment performance within a known capture, not transfer to a new capture or plant.",
        "- Five HAI files originate from one HIL testbed and are not independent sites.",
        "- A test segment may contain no positives or a left-censored attack at the boundary; row-level metadata records both conditions.",
    ])
    report_path.write_text("\n".join(report)+"\n",encoding="utf-8")

    summary={
        "status":"completed",
        "experiment_id":"hai-21.03-chronological-within-capture-v1",
        "dataset":{"name":"HAI 21.03","commit":DATASET_COMMIT,"target_captures":capture_meta},
        "protocol":{
            "split":"first 80% chronological train; final 20% chronological test within each capture",
            "train_fraction":train_fraction,
            "target":"publisher global attack label",
            "feature_variants":list(VARIANTS),
            "models":list(MODELS),
            "thresholds":list(thresholds),
            "held_out_test_rows_used_for_fit_or_feature_selection":False,
            "held_out_test_rows_used_for_prediction":False,
            "held_out_test_labels_used_for_prediction":False,
            "held_out_test_labels_used_for_scoring_only":True,
            "etapr_available": etapr is not None,
            "generalization_scope":"future-segment within-capture only",
            "left_censored_attack_flagged":True,
        },
        "results":result_rows,
        "summary":summary_rows,
        "elapsed_seconds":round(time.perf_counter()-started,3),
        "environment":{"python":platform.python_version(),"numpy":np.__version__,"pandas":pd.__version__},
        "limitations":[
            "This is within-capture future-segment evaluation, not held-out-capture transfer.",
            "The training segment is labelled and supervised.",
            "Capture means are descriptive across five files from one HIL testbed, not a confidence interval.",
        ],
    }
    summary_json=output/"hai_chronological_summary.json"
    summary_json.write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    outputs=[results_path,summary_path,features_path,report_path]
    manifest={
        "experiment_id":summary["experiment_id"],
        "dataset_commit":DATASET_COMMIT,
        "files":{p.name:{"size_bytes":p.stat().st_size,"sha256":_sha256(p)} for p in outputs},
        "raw_dataset_committed":False,
    }
    manifest_path=output/"hai_chronological_manifest.json"
    manifest_path.write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    summary["manifest_sha256"]=_sha256(manifest_path)
    summary_json.write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return summary


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-train-csv-gz",type=Path,required=True)
    parser.add_argument("--target-csv-gz",type=Path,action="append",required=True)
    parser.add_argument("--output-dir",type=Path,default=Path("artifacts/hai-chronological"))
    parser.add_argument("--train-fraction",type=float,default=0.80)
    parser.add_argument("--top-k",type=int,default=64)
    parser.add_argument("--thresholds",type=float,nargs="+",default=list(THRESHOLDS))
    args=parser.parse_args()
    summary=run_experiment(
        args.source_train_csv_gz,args.target_csv_gz,args.output_dir,
        train_fraction=args.train_fraction,top_k=args.top_k,thresholds=tuple(args.thresholds)
    )
    print(json.dumps({
        "status":summary["status"],
        "experiment_id":summary["experiment_id"],
        "result_rows":len(summary["results"]),
        "summary_rows":len(summary["summary"]),
        "elapsed_seconds":summary["elapsed_seconds"],
        "manifest_sha256":summary["manifest_sha256"],
    },indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())

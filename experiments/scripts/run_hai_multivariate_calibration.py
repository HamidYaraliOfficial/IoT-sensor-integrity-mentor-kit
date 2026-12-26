"""Normal-only calibrated multivariate HAI 21.03 benchmark."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from eTaPR_pkg import etapr
from iot_sensor_integrity.detection.online import OnlineSensorIntegrityMonitor
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_ics_attack_benchmark import (
    DATASET_CITATION,
    DATASET_COMMIT,
    DATASET_LICENSE,
    DATASET_NAME,
    DATASET_VERSION,
    binary_labels,
    continuous_segments,
    detector_configs,
    estimate_sampling_period,
    parse_times,
    resolve_columns,
    select_process_sensors,
)

FIT_FRACTION = 0.80
TARGET_FPRS = (0.005, 0.01)
N_ESTIMATORS = 200
MAX_SAMPLES = 256
RANDOM_STATE = 20261225


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def calibrate_lower_score_threshold(
    normal_scores: np.ndarray, target_fpr: float
) -> tuple[float, float]:
    scores = np.asarray(normal_scores, dtype=float)
    if scores.ndim != 1 or scores.size < 100 or not np.isfinite(scores).all():
        raise ValueError("normal calibration scores must be a finite vector with >=100 values")
    if not 0.0 < target_fpr < 0.5:
        raise ValueError("target_fpr must be between 0 and 0.5")
    threshold = float(np.quantile(scores, target_fpr, method="higher"))
    actual_fpr = float(np.mean(scores <= threshold))
    return threshold, actual_fpr


def _fit_models(
    train: pd.DataFrame,
    selected: dict[str, list[str]],
    *,
    fit_fraction: float,
    n_estimators: int,
    random_state: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    models: dict[str, Any] = {}
    metadata: dict[str, Any] = {}
    for process, tags in selected.items():
        if len(tags) != 2:
            raise ValueError(f"{process} must have exactly two selected tags, found {tags}")
        values = train[tags].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"{process} source-capture features contain non-finite values")
        split = int(len(values) * fit_fraction)
        fit_values, cal_values = values[:split], values[split:]
        if len(fit_values) < 100 or len(cal_values) < 100:
            raise ValueError(f"{process} has insufficient normal fit/calibration samples")
        model = IsolationForest(
            n_estimators=n_estimators,
            max_samples=min(MAX_SAMPLES, len(fit_values)),
            contamination="auto",
            random_state=random_state,
            n_jobs=1,
        )
        model.fit(fit_values)
        cal_scores = model.score_samples(cal_values)
        thresholds = {}
        for target_fpr in TARGET_FPRS:
            threshold, empirical_fpr = calibrate_lower_score_threshold(cal_scores, target_fpr)
            key = f"isolation_forest_fpr_{target_fpr * 100:g}pct"
            thresholds[key] = {
                "threshold": threshold,
                "target_fpr": target_fpr,
                "empirical_calibration_fpr": empirical_fpr,
            }
        models[process] = {"model": model, "tags": tags, "thresholds": thresholds}
        metadata[process] = {
            "tags": tags,
            "fit_rows": int(len(fit_values)),
            "calibration_rows": int(len(cal_values)),
            "fit_fraction": fit_fraction,
            "thresholds": thresholds,
        }
    return models, metadata


def _baseline_predictions(
    train: pd.DataFrame,
    test: pd.DataFrame,
    selected: dict[str, list[str]],
) -> dict[str, dict[str, np.ndarray]]:
    output = {
        method: {process: np.zeros(len(test), dtype=bool) for process in selected}
        for method in detector_configs()
    }
    for method, config in detector_configs().items():
        for process, tags in selected.items():
            process_flags = np.zeros(len(test), dtype=bool)
            for tag in tags:
                reference = train[tag].to_numpy(dtype=float)
                target = test[tag].to_numpy(dtype=float)
                monitor = OnlineSensorIntegrityMonitor(config).fit({tag: reference})
                flags, scored = monitor.predict_many(tag, target)
                if not scored.all():
                    raise AssertionError(f"{tag} has unscored target rows")
                process_flags |= flags
            output[method][process] = process_flags
    return output


def _point_summary(tp: int, tn: int, fp: int, fn: int) -> dict[str, Any]:
    total = tp + tn + fp + fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "tp": tp, "tn": tn, "fp": fp, "fn": fn,
        "accuracy": (tp + tn) / total if total else 0.0,
        "precision": precision, "recall": recall, "f1": f1,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
    }


def run_experiment(
    train_csv_gz: Path,
    test_csv_gz: Path,
    output_dir: Path,
    *,
    fit_fraction: float = FIT_FRACTION,
    n_estimators: int = N_ESTIMATORS,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    started = time.perf_counter()
    train_path = train_csv_gz.expanduser().resolve()
    test_path = test_csv_gz.expanduser().resolve()
    out = output_dir.expanduser().resolve()
    if not train_path.is_file() or not test_path.is_file():
        raise FileNotFoundError("HAI source and target capture files are required")
    if not 0.5 <= fit_fraction <= 0.95 or n_estimators < 20:
        raise ValueError("fit_fraction must be [0.5, 0.95] and n_estimators >= 20")
    out.mkdir(parents=True, exist_ok=True)

    train_raw = pd.read_csv(train_path, compression="gzip")
    test_raw = pd.read_csv(test_path, compression="gzip")
    train_time, train_attack_col, train_label_columns = resolve_columns(train_raw)
    test_time, _, test_label_columns = resolve_columns(test_raw)
    source_id = train_path.name.removesuffix(".csv.gz")
    target_id = test_path.name.removesuffix(".csv.gz")
    train, test = train_raw.copy(), test_raw.copy()
    train["_timestamp"] = parse_times(train[train_time], f"{source_id}.time")
    test["_timestamp"] = parse_times(test[test_time], f"{target_id}.time")
    train = train.sort_values("_timestamp", kind="stable").reset_index(drop=True)
    test = test.sort_values("_timestamp", kind="stable").reset_index(drop=True)

    if binary_labels(train[train_attack_col], f"{source_id}.attack").sum() != 0:
        raise ValueError(f"{source_id} must be normal-only")
    for _process, column in train_label_columns.items():
        if binary_labels(train[column], f"{source_id}.{column}").sum() != 0:
            raise ValueError(f"{source_id} process label {column} contains positives")

    selected = select_process_sensors(test, time_column=test_time, max_tags_per_process=2)
    if any(len(tags) != 2 for tags in selected.values()):
        raise ValueError(f"each process must have two selected numeric tags: {selected}")
    for process, tags in selected.items():
        for frame_name, frame in ((source_id, train), (target_id, test)):
            values = frame[tags].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
            if not np.isfinite(values).all():
                raise ValueError(f"{frame_name} selected features are not finite for {process}")

    # Fit/calibrate and produce every prediction before loading target label arrays.
    models, fit_metadata = _fit_models(
        train, selected, fit_fraction=fit_fraction,
        n_estimators=n_estimators, random_state=random_state,
    )
    predictions = _baseline_predictions(train, test, selected)
    for target_fpr in TARGET_FPRS:
        method = f"isolation_forest_fpr_{target_fpr * 100:g}pct"
        predictions[method] = {process: np.zeros(len(test), dtype=bool) for process in selected}
    for process, info in models.items():
        tags = info["tags"]
        target_features = test[tags].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
        scores = info["model"].score_samples(target_features)
        for method, settings in info["thresholds"].items():
            predictions[method][process] = scores <= float(settings["threshold"])

    period_seconds, max_gap = estimate_sampling_period(test["_timestamp"])
    segments = continuous_segments(test["_timestamp"], max_gap_seconds=max_gap, capture_id=target_id)
    process_rows: list[dict[str, Any]] = []
    event_matches: list[dict[str, Any]] = []
    prediction_hashes: dict[str, str] = {}
    summary_rows: list[dict[str, Any]] = []

    for method, by_process in predictions.items():
        total_counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
        total_events = {"event_count": 0, "predicted_event_count": 0, "detected_events": 0,
                        "missed_events": 0, "false_alarm_events": 0}
        total_false_alarm_events = 0
        total_normal_process_hours = 0.0
        etapr_values = []
        method_hash_payload = bytearray()

        for process, flags in by_process.items():
            labels = binary_labels(test[test_label_columns[process]], f"{target_id}.{test_label_columns[process]}")
            method_hash_payload.extend(np.asarray(flags, dtype=np.uint8).tobytes())
            event_ids_fn = __import__(
                "experiments.scripts.run_hai_ics_attack_benchmark",
                fromlist=["contiguous_event_ids"],
            ).contiguous_event_ids
            event_ids = event_ids_fn(
                labels, test["_timestamp"].tolist(), prefix=process, max_gap_seconds=max_gap
            )
            event_frame = pd.DataFrame({
                "sensor_id": [process] * len(test),
                "scenario_id": segments,
                "event_time": test["_timestamp"].to_numpy(),
                "attack_event_id": event_ids,
                "label": labels,
                "attack_type": [f"attack_{process}"] * len(test),
            })
            point = point_metrics(labels, np.asarray(flags, dtype=np.int8))
            evt = event_metrics(
                event_frame, np.asarray(flags, dtype=np.int8),
                tolerance_seconds=0.0, merge_gap_seconds=max_gap,
            )
            if labels.sum() > 0 and np.asarray(flags, dtype=bool).any():
                etapr_result = etapr.evaluate_w_streams(
                    labels.tolist(), np.asarray(flags, dtype=np.int8).tolist(),
                    theta_p=0.5, theta_r=0.1, delta=0.0,
                )
                process_etapr = float(etapr_result["f1"])
                etapr_values.append(process_etapr)
            elif labels.sum() > 0:
                process_etapr = 0.0
                etapr_values.append(process_etapr)
            else:
                process_etapr = None

            calibration_info = (
                models[process]["thresholds"].get(method)
                if method.startswith("isolation_forest_") else None
            )
            row = {
                "method": method,
                "process": process,
                "target_rows": int(len(labels)),
                "attack_rows": int(labels.sum()),
                "predicted_positive_rows": int(np.count_nonzero(flags)),
                **point,
                "event_count": int(evt["event_count"]),
                "predicted_event_count": int(evt["predicted_event_count"]),
                "detected_events": int(evt["detected_events"]),
                "missed_events": int(evt["missed_events"]),
                "false_alarm_events": int(evt["false_alarm_events"]),
                "event_precision": float(evt["event_precision"]),
                "event_recall": float(evt["event_recall"]),
                "event_f1": float(evt["event_f1"]),
                "eTaPR_f1": process_etapr,
                "eTaPR_applicable": process_etapr is not None,
                "target_calibration_fpr": (
                    calibration_info["target_fpr"] if calibration_info else None
                ),
                "empirical_calibration_fpr": (
                    calibration_info["empirical_calibration_fpr"] if calibration_info else None
                ),
                "normal_observation_process_hours": float(evt["normal_observation_sensor_hours"]),
                "false_alarms_per_process_hour": float(evt["false_alarms_per_sensor_hour"]),
                "ground_truth_used_for_fit_or_prediction": False,
            }
            process_rows.append(row)
            for key in total_counts:
                total_counts[key] += int(point[key])
            for key in total_events:
                total_events[key] += int(row[key])
            total_false_alarm_events += int(evt["false_alarm_events"])
            total_normal_process_hours += float(evt["normal_observation_sensor_hours"])
            event_matches.extend({"method": method, "process": process, **m} for m in evt["event_matches"])

        prediction_hashes[method] = hashlib.sha256(bytes(method_hash_payload)).hexdigest()
        pooled = _point_summary(**total_counts)
        event_precision = (
            total_events["detected_events"] / total_events["predicted_event_count"]
            if total_events["predicted_event_count"] else 0.0
        )
        event_recall = (
            total_events["detected_events"] / total_events["event_count"]
            if total_events["event_count"] else 0.0
        )
        event_f1 = (
            2 * event_precision * event_recall / (event_precision + event_recall)
            if event_precision + event_recall else 0.0
        )
        summary_rows.append({
            "method": method,
            "process_count": len(by_process),
            "target_rows": sum(int(row["target_rows"]) for row in process_rows if row["method"] == method),
            "attack_rows": sum(int(row["attack_rows"]) for row in process_rows if row["method"] == method),
            **total_counts,
            **pooled,
            **total_events,
            "event_precision": event_precision,
            "event_recall": event_recall,
            "event_f1": event_f1,
            "eTaPR_macro_f1": float(np.mean(etapr_values)) if etapr_values else None,
            "eTaPR_process_count": len(etapr_values),
            "false_alarms_per_process_hour": (
                total_false_alarm_events / total_normal_process_hours
                if total_normal_process_hours > 0 else 0.0
            ),
            "normal_observation_process_hours": total_normal_process_hours,
            "predicted_positive_rows": sum(
                int(row["predicted_positive_rows"])
                for row in process_rows if row["method"] == method
            ),
            "prediction_sha256": prediction_hashes[method],
            "ground_truth_used_for_fit_or_prediction": False,
            "calibration": json.dumps({
                process: models[process]["thresholds"].get(method)
                for process in models if method.startswith("isolation_forest_")
            }, sort_keys=True),
        })

    if any(row["ground_truth_used_for_fit_or_prediction"] for row in process_rows):
        raise AssertionError("target labels leaked into fit or prediction")
    control = next(row for row in summary_rows if row["method"] == "always_normal")
    if control["predicted_positive_rows"] != 0:
        raise AssertionError("always_normal negative control emitted positive predictions")

    elapsed = time.perf_counter() - started
    process_frame = pd.DataFrame(process_rows)
    summary_frame = pd.DataFrame(summary_rows)
    process_frame.to_csv(out / "hai_multivariate_process_metrics.csv", index=False)
    summary_frame.to_csv(out / "hai_multivariate_method_summary.csv", index=False)
    pd.DataFrame(event_matches).to_csv(out / "hai_multivariate_event_matches.csv", index=False)
    figure_name = "hai_multivariate_calibration_comparison.png"
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    labels_plot = [row["method"] for row in summary_rows]
    expected_methods = [
        "always_normal",
        "robust_zscore_only",
        "ewma_only",
        "cusum_only",
        "ensemble_2_of_3",
        "isolation_forest_fpr_0.5pct",
        "isolation_forest_fpr_1pct",
    ]
    if labels_plot != expected_methods:
        raise AssertionError(f"unexpected HAI method order for figures: {labels_plot}")
    plot_labels = [
        "Always\nnormal",
        "Robust\nZ-score",
        "EWMA",
        "CUSUM",
        "2-of-3\nensemble",
        "IF 0.5%\ncalibration",
        "IF 1.0%\ncalibration",
    ]
    x = np.arange(len(labels_plot))
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.2), constrained_layout=True)
    axes[0].bar(x, [row["f1"] for row in summary_rows])
    axes[0].set_xticks(x, plot_labels)
    axes[0].tick_params(axis="x", labelsize=8)
    axes[0].set_ylim(0, 0.02)
    axes[0].set_ylabel("Point F1")
    axes[0].set_title("Process-level point F1 (0–0.02)")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(x, [row["eTaPR_macro_f1"] or 0.0 for row in summary_rows])
    axes[1].set_xticks(x, plot_labels)
    axes[1].tick_params(axis="x", labelsize=8)
    axes[1].set_ylim(0, 0.02)
    axes[1].set_ylabel("eTaPR macro F1")
    axes[1].set_title("Event-aware eTaPR macro F1 (0–0.02)")
    axes[1].grid(axis="y", alpha=0.25)
    axes[2].bar(x, [row["false_positive_rate"] for row in summary_rows])
    axes[2].set_xticks(x, plot_labels)
    axes[2].tick_params(axis="x", labelsize=8)
    axes[2].set_ylim(0, 1)
    axes[2].set_ylabel("FPR")
    axes[2].set_title("Target-capture false-positive rate (0–1)")
    axes[2].grid(axis="y", alpha=0.25)
    fig.savefig(out / figure_name, dpi=300, bbox_inches="tight")
    plt.close(fig)

    report_lines = [
        "# HAI 21.03 Normal-Only Multivariate Calibration Benchmark",
        "",
        f"**Scope:** process-level two-feature anomaly detection. The first {fit_fraction:.0%} of normal-only {source_id} fits each Isolation Forest; the final {1-fit_fraction:.0%} calibrates a fixed 0.5% or 1.0% normal FPR threshold. The labelled {target_id} capture is used only after predictions.",
        "",
        "## Protocol",
        "",
        f"- Dataset: {DATASET_NAME}, version {DATASET_VERSION}.",
        f"- Pinned HAI commit: {DATASET_COMMIT}.",
        "- Feature selection: first two numeric tags per process in CSV column order, before label inspection.",
        f"- Fit/calibration split: {fit_fraction:.0%}/{1-fit_fraction:.0%} chronological split of {source_id}.",
        f"- Isolation Forest: {n_estimators} trees, max_samples={MAX_SAMPLES}, random_state={random_state}.",
        f"- Thresholds use the lower quantile of normal calibration score_samples; no {target_id} label is used for model selection or threshold setting.",
        "- Baseline scalar detectors are OR-aggregated across the same two tags to produce process-level predictions.",
        "",
        "## Aggregate results",
        "",
        "| Method | Point F1 | Precision | Recall | FPR | eTaPR macro F1 | Internal event F1 | False alarms / process-hour |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        etapr_value = row["eTaPR_macro_f1"]
        etapr_text = "N/A" if etapr_value is None else f"{etapr_value:.4f}"
        report_lines.append(
            f"| {row['method']} | {row['f1']:.4f} | {row['precision']:.4f} "
            f"| {row['recall']:.4f} | {row['false_positive_rate']:.4f} "
            f"| {etapr_text} | {row['event_f1']:.4f} | {row['false_alarms_per_process_hour']:.3f} |"
        )
    report_lines.extend([
        "",
        "## Process-level results",
        "",
        "| Method | Process | TP | FP | FN | FPR | F1 | eTaPR F1 | Calibration FPR |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in process_rows:
        etapr_text = "N/A" if row["eTaPR_f1"] is None else f"{row['eTaPR_f1']:.4f}"
        cal_text = "—" if row["empirical_calibration_fpr"] is None else f"{row['empirical_calibration_fpr']:.4f}"
        report_lines.append(
            f"| {row['method']} | {row['process']} | {row['tp']} | {row['fp']} | {row['fn']} "
            f"| {row['false_positive_rate']:.4f} | {row['f1']:.4f} | {etapr_text} | {cal_text} |"
        )
    report_lines.extend([
        "",
        f"- Source capture: {source_id}; target capture: {target_id}.",
        f"- Source timestamp range: {train['_timestamp'].min().isoformat()} to {train['_timestamp'].max().isoformat()}.",
        f"- Target timestamp range: {test['_timestamp'].min().isoformat()} to {test['_timestamp'].max().isoformat()}.",
        f"- Forward chronological holdout: {bool(train['_timestamp'].max() < test['_timestamp'].min())}.",
        "",
        "## Limitations",
        "",
        "- This is one HAI 21.03 source-to-target file/capture split, not a forward-time, cross-version or cross-site validation.",
        "- Only two selected numeric tags per process are used. The multivariate method is two-dimensional, not a full-process model.",
        "- Calibration FPR on the normal source-capture holdout does not guarantee target-capture FPR under distribution shift.",
        "- A process without positive target labels is excluded from eTaPR macro averaging for that capture.",
        "- P4 uses the publisher's global attack label, which can overlap P1/P2 labels; process-stream counts are not unique incidents.",
        "- These results do not establish production readiness or coverage of all ICS attack families.",
        "",
        DATASET_CITATION,
        "",
    ])
    (out / "hai_multivariate_calibration_report.md").write_text("\n".join(report_lines), encoding="utf-8")

    summary = {
        "experiment_id": f"hai-21.03-{source_id}-to-{target_id}-normal-only-multivariate-calibration-v1",
        "status": "completed",
        "dataset": {
            "version": "21.03",
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "source_capture": source_id,
            "target_capture": target_id,
            "source_rows": len(train),
            "target_rows": len(test),
            "source_start": train["_timestamp"].min().isoformat(),
            "source_end": train["_timestamp"].max().isoformat(),
            "target_start": test["_timestamp"].min().isoformat(),
            "target_end": test["_timestamp"].max().isoformat(),
            "is_forward_temporal_holdout": bool(train["_timestamp"].max() < test["_timestamp"].min()),
            "selected_tags": selected,
            "selected_tag_count": sum(len(tags) for tags in selected.values()),
            "source_sha256": sha256_file(train_path),
            "target_sha256": sha256_file(test_path),
            "median_sampling_period_seconds": period_seconds,
        },
        "protocol": {
            "model_unit": "two-feature vector per process timestamp",
            "fit_fraction": fit_fraction,
            "calibration_fraction": 1.0 - fit_fraction,
            "target_fprs": list(TARGET_FPRS),
            "threshold_calibration_data": f"normal-only {source_id} final chronological segment",
            "target_labels_used_for_fit_or_prediction": False,
            "baseline_aggregation": "OR of per-tag detector predictions within each process",
            "etapr": {"theta_p": 0.5, "theta_r": 0.1, "delta": 0.0},
        },
        "model": {
            "name": "sklearn IsolationForest",
            "n_estimators": n_estimators,
            "max_samples": min(MAX_SAMPLES, int(len(train) * fit_fraction)),
            "random_state": random_state,
        },
        "fit_metadata": fit_metadata,
        "method_summary": summary_rows,
        "process_metrics": process_rows,
        "prediction_sha256": prediction_hashes,
        "elapsed_seconds": elapsed,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": __import__("sklearn").__version__,
        },
        "limitations": [
            "Single HAI 21.03 file/capture split; not forward-time, cross-site or cross-version validation.",
            "Only two tags per process; no full process-graph modelling.",
            "Calibration target FPR is estimated on a normal source-capture holdout and can shift on target captures.",
            "Process streams without positive target labels are excluded from the per-capture eTaPR macro average."
        ],
        "outputs": [
            "hai_multivariate_process_metrics.csv",
            "hai_multivariate_method_summary.csv",
            "hai_multivariate_event_matches.csv",
            "hai_multivariate_calibration_comparison.png",
            "hai_multivariate_calibration_report.md",
        ],
    }
    json_path = out / "hai_multivariate_calibration_summary.json"
    json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    outputs = [out / name for name in summary["outputs"]] + [json_path]
    manifest = {
        "manifest_version": 1,
        "experiment_id": summary["experiment_id"],
        "source_sha256": summary["dataset"]["source_sha256"],
        "target_sha256": summary["dataset"]["target_sha256"],
        "artifacts": {
            item.name: {"size_bytes": item.stat().st_size, "sha256": sha256_file(item)}
            for item in outputs
        },
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path = out / "hai_multivariate_calibration_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv-gz", type=Path, required=True)
    parser.add_argument("--test-csv-gz", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--fit-fraction", type=float, default=FIT_FRACTION)
    parser.add_argument("--n-estimators", type=int, default=N_ESTIMATORS)
    parser.add_argument("--random-state", type=int, default=RANDOM_STATE)
    args = parser.parse_args()
    summary = run_experiment(
        args.train_csv_gz,
        args.test_csv_gz,
        args.output_dir,
        fit_fraction=args.fit_fraction,
        n_estimators=args.n_estimators,
        random_state=args.random_state,
    )
    print(json.dumps({
        "status": summary["status"],
        "process_count": len(summary["dataset"]["selected_tags"]),
        "method_count": len(summary["method_summary"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

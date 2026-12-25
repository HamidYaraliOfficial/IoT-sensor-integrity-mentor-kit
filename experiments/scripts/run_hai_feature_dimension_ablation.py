"""Leakage-safe HAI 21.03 multivariate feature-dimension/model ablation.

Models are fitted only on the first chronological fraction of normal-only train1.
Thresholds are calibrated on its final normal-only holdout, then frozen for the
five labelled target captures. Feature selection never consults target labels.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from eTaPR_pkg import etapr
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_ics_attack_benchmark import (
    DATASET_CITATION,
    DATASET_COMMIT,
    DATASET_LICENSE,
    DATASET_NAME,
    DATASET_VERSION,
    binary_labels,
    contiguous_event_ids,
    continuous_segments,
    estimate_sampling_period,
    parse_times,
    resolve_columns,
)

PROCESSES = ("P1", "P2", "P3", "P4")
MODEL_FAMILIES = ("isolation_forest", "ledoit_wolf_mahalanobis", "pca_reconstruction")
DEFAULT_DIMENSIONS = (2, 4, 8)
DEFAULT_TARGET_FPRS = (0.005, 0.01)
EXPECTED_TESTS = tuple(f"test{i}.csv.gz" for i in range(1, 6))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def feature_candidates(columns: list[str], process: str) -> list[str]:
    excluded = {"attack", "attack_p1", "attack_p2", "attack_p3"}
    prefix = process.casefold() + "_"
    return [
        str(column) for column in columns
        if str(column).casefold().startswith(prefix)
        and str(column).casefold() not in excluded
    ]


def _finite_column(frame: pd.DataFrame, column: str) -> bool:
    values = pd.to_numeric(frame[column], errors="coerce").to_numpy(dtype=float)
    return bool(np.isfinite(values).all())


def _select_common_features(
    train: pd.DataFrame,
    targets: dict[str, pd.DataFrame],
    *,
    dimensions: tuple[int, ...],
) -> dict[str, list[str]]:
    """First K source-order tags with complete finite source and all-target coverage."""
    selected: dict[str, list[str]] = {}
    maximum = max(dimensions)
    for process in PROCESSES:
        candidates = feature_candidates(list(train.columns), process)
        common: list[str] = []
        for column in candidates:
            if not _finite_column(train, column):
                continue
            if all(column in frame.columns and _finite_column(frame, column) for frame in targets.values()):
                common.append(column)
        if len(common) < maximum:
            raise ValueError(
                f"{process} has {len(common)} common finite tags; K={maximum} was requested"
            )
        selected[process] = common[:maximum]
    return selected


def _lower_threshold(scores: np.ndarray, target_fpr: float) -> tuple[float, float]:
    values = np.asarray(scores, dtype=float)
    if values.ndim != 1 or values.size < 100 or not np.isfinite(values).all():
        raise ValueError("calibration scores must be a finite vector with at least 100 values")
    threshold = float(np.quantile(values, target_fpr, method="higher"))
    return threshold, float(np.mean(values <= threshold))


def _upper_threshold(scores: np.ndarray, target_fpr: float) -> tuple[float, float]:
    values = np.asarray(scores, dtype=float)
    if values.ndim != 1 or values.size < 100 or not np.isfinite(values).all():
        raise ValueError("calibration scores must be a finite vector with at least 100 values")
    threshold = float(np.quantile(values, 1.0 - target_fpr, method="lower"))
    return threshold, float(np.mean(values > threshold))


def _method_name(family: str, dimension: int, fpr: float) -> str:
    return f"{family}_k{dimension}_fpr_{fpr * 100:g}pct"


def _reconstruction_error(model: PCA, values: np.ndarray) -> np.ndarray:
    reconstructed = model.inverse_transform(model.transform(values))
    return np.mean(np.square(values - reconstructed), axis=1)


def _fit_models(
    train: pd.DataFrame,
    selected: dict[str, list[str]],
    *,
    dimensions: tuple[int, ...],
    target_fprs: tuple[float, ...],
    fit_fraction: float,
    n_estimators: int,
    random_state: int,
) -> tuple[dict[tuple[str, int, str], dict[str, Any]], list[dict[str, Any]]]:
    models: dict[tuple[str, int, str], dict[str, Any]] = {}
    calibration_rows: list[dict[str, Any]] = []
    for process_index, process in enumerate(PROCESSES):
        for dimension in dimensions:
            tags = selected[process][:dimension]
            values = train[tags].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
            actual_dimension = len(tags)
            if (
                values.ndim != 2
                or values.shape[1] != actual_dimension
                or actual_dimension < min(dimensions)
                or not np.isfinite(values).all()
            ):
                raise ValueError(
                    f"{process} source features are invalid for requested K={dimension}; "
                    f"actual K={actual_dimension}"
                )
            split = int(len(values) * fit_fraction)
            fit_values, cal_values = values[:split], values[split:]
            if len(fit_values) < 100 or len(cal_values) < 100:
                raise ValueError(f"{process} has insufficient normal fit/calibration rows")
            scaler = StandardScaler().fit(fit_values)
            fit_scaled = scaler.transform(fit_values)
            cal_scaled = scaler.transform(cal_values)

            isolation = IsolationForest(
                n_estimators=n_estimators,
                max_samples=min(256, len(fit_scaled)),
                contamination="auto",
                random_state=random_state + process_index * 100 + dimension,
                n_jobs=1,
            ).fit(fit_scaled)
            mahalanobis = LedoitWolf().fit(fit_scaled)
            pca = PCA(n_components=0.95, svd_solver="full").fit(fit_scaled)

            estimators = {
                "isolation_forest": (isolation, isolation.score_samples(cal_scaled), "lower"),
                "ledoit_wolf_mahalanobis": (
                    mahalanobis, mahalanobis.mahalanobis(cal_scaled), "upper"
                ),
                "pca_reconstruction": (
                    pca, _reconstruction_error(pca, cal_scaled), "upper"
                ),
            }
            for family, (estimator, scores, direction) in estimators.items():
                thresholds: dict[str, dict[str, float]] = {}
                for target_fpr in target_fprs:
                    if direction == "lower":
                        threshold, actual_fpr = _lower_threshold(scores, target_fpr)
                    else:
                        threshold, actual_fpr = _upper_threshold(scores, target_fpr)
                    method = _method_name(family, dimension, target_fpr)
                    thresholds[method] = {
                        "threshold": threshold,
                        "target_fpr": target_fpr,
                        "empirical_calibration_fpr": actual_fpr,
                    }
                    calibration_rows.append({
                        "process": process,
                        "feature_dimension": dimension,
                        "actual_feature_dimension": actual_dimension,
                        "selected_features": json.dumps(tags, ensure_ascii=False),
                        "model": family,
                        "method": method,
                        "nominal_calibration_fpr": target_fpr,
                        "empirical_calibration_fpr": actual_fpr,
                        "threshold_direction": direction,
                        "threshold": threshold,
                        "fit_rows": int(len(fit_values)),
                        "calibration_rows": int(len(cal_values)),
                        "fit_fraction": fit_fraction,
                        "ground_truth_used_for_fit_or_threshold": False,
                    })
                models[(process, dimension, family)] = {
                    "scaler": scaler,
                    "estimator": estimator,
                    "direction": direction,
                    "actual_feature_dimension": actual_dimension,
                    "thresholds": thresholds,
                }
    return models, calibration_rows


def _score_model(bundle: dict[str, Any], features: np.ndarray) -> np.ndarray:
    scaled = bundle["scaler"].transform(features)
    model = bundle["estimator"]
    if isinstance(model, IsolationForest):
        return model.score_samples(scaled)
    if isinstance(model, LedoitWolf):
        return model.mahalanobis(scaled)
    if isinstance(model, PCA):
        return _reconstruction_error(model, scaled)
    raise TypeError(f"unsupported model type: {type(model).__name__}")


def _catalog(
    dimensions: tuple[int, ...], target_fprs: tuple[float, ...]
) -> dict[str, dict[str, Any]]:
    methods = {
        "always_normal": {
            "model": "negative_control",
            "feature_dimension": 0,
            "nominal_fpr": 0.0,
        }
    }
    for dimension in dimensions:
        for family in MODEL_FAMILIES:
            for fpr in target_fprs:
                methods[_method_name(family, dimension, fpr)] = {
                    "model": family,
                    "feature_dimension": dimension,
                    "nominal_fpr": fpr,
                }
    return methods


def _point_summary(counts: dict[str, int]) -> dict[str, Any]:
    tp, tn, fp, fn = (counts[key] for key in ("tp", "tn", "fp", "fn"))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    total = tp + tn + fp + fn
    return {
        **counts,
        "accuracy": (tp + tn) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_positive_rate": fp / (fp + tn) if fp + tn else 0.0,
    }


def _evaluate_capture(
    capture_name: str,
    target: pd.DataFrame,
    timestamps: pd.Series,
    label_columns: dict[str, str],
    selected: dict[str, list[str]],
    catalog: dict[str, dict[str, Any]],
    predictions: dict[str, dict[str, np.ndarray]],
    *,
    max_gap: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    # This function is called only after every model prediction has been frozen.
    labels_by_process = {
        process: binary_labels(target[label_columns[process]], f"{capture_name}.{label_columns[process]}")
        for process in PROCESSES
    }
    segment_ids = continuous_segments(
        timestamps, max_gap_seconds=max_gap,
        capture_id=Path(capture_name).name.removesuffix(".csv.gz"),
    )
    event_ids = {
        process: contiguous_event_ids(
            labels_by_process[process], timestamps.tolist(),
            prefix=f"{Path(capture_name).stem}-{process}",
            max_gap_seconds=max_gap,
        )
        for process in PROCESSES
    }
    result_rows: list[dict[str, Any]] = []
    process_rows: list[dict[str, Any]] = []
    event_matches: list[dict[str, Any]] = []

    for method, by_process in predictions.items():
        total_counts = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
        total_events = {"event_count": 0, "predicted_event_count": 0, "detected_events": 0, "missed_events": 0, "false_alarm_events": 0}
        normal_hours = 0.0
        etapr_values: list[float] = []
        prediction_hash = bytearray()

        for process in PROCESSES:
            y_true = labels_by_process[process]
            y_pred = np.asarray(by_process[process], dtype=np.int8)
            if y_pred.shape != y_true.shape:
                raise AssertionError(f"{method}/{process}: predictions and labels are misaligned")
            prediction_hash.extend(y_pred.tobytes())
            point = point_metrics(y_true, y_pred)
            counts = {key: int(point[key]) for key in ("tp", "tn", "fp", "fn")}
            for key, value in counts.items():
                total_counts[key] += value
            event_frame = pd.DataFrame({
                "sensor_id": [process] * len(target),
                "scenario_id": segment_ids,
                "event_time": timestamps.to_numpy(),
                "attack_event_id": event_ids[process],
                "label": y_true,
                "attack_type": [f"attack_{process}"] * len(target),
            })
            event = event_metrics(
                event_frame, y_pred,
                tolerance_seconds=0.0, merge_gap_seconds=max_gap,
            )
            for key in total_events:
                total_events[key] += int(event[key])
            normal_hours += float(event["normal_observation_sensor_hours"])
            if y_true.any():
                if y_pred.any():
                    etapr_value = float(etapr.evaluate_w_streams(
                        y_true.tolist(), y_pred.tolist(),
                        theta_p=0.5, theta_r=0.1, delta=0.0,
                    )["f1"])
                else:
                    etapr_value = 0.0
                etapr_values.append(etapr_value)
            else:
                etapr_value = None

            metadata = catalog[method]
            process_rows.append({
                "capture": capture_name,
                "method": method,
                **metadata,
                "process": process,
                "actual_feature_dimension": (
                    len(selected[process][:metadata["feature_dimension"]])
                    if metadata["feature_dimension"] else 0
                ),
                "selected_features": json.dumps(
                    selected[process][:metadata["feature_dimension"]]
                    if metadata["feature_dimension"] else [],
                    ensure_ascii=False,
                ),
                "attack_rows": int(y_true.sum()),
                "predicted_positive_rows": int(y_pred.sum()),
                **counts,
                "precision": float(point["precision"]),
                "recall": float(point["recall"]),
                "f1": float(point["f1"]),
                "false_positive_rate": float(point["false_positive_rate"]),
                "event_count": int(event["event_count"]),
                "predicted_event_count": int(event["predicted_event_count"]),
                "detected_events": int(event["detected_events"]),
                "missed_events": int(event["missed_events"]),
                "false_alarm_events": int(event["false_alarm_events"]),
                "event_f1": float(event["event_f1"]),
                "eTaPR_f1": etapr_value,
                "eTaPR_applicable": etapr_value is not None,
                "false_alarms_per_process_hour": float(event["false_alarms_per_sensor_hour"]),
                "ground_truth_used_for_fit_or_prediction": False,
            })
            event_matches.extend(
                {"capture": capture_name, "method": method, "process": process, **item}
                for item in event["event_matches"]
            )

        point_total = _point_summary(total_counts)
        event_precision = (
            total_events["detected_events"] / total_events["predicted_event_count"]
            if total_events["predicted_event_count"] else 0.0
        )
        event_recall = (
            total_events["detected_events"] / total_events["event_count"]
            if total_events["event_count"] else 0.0
        )
        event_f1_total = (
            2 * event_precision * event_recall / (event_precision + event_recall)
            if event_precision + event_recall else 0.0
        )
        result_rows.append({
            "capture": capture_name,
            "method": method,
            **catalog[method],
            "process_count": len(PROCESSES),
            "predicted_positive_rows": int(sum(
                np.asarray(by_process[process], dtype=np.int8).sum()
                for process in PROCESSES
            )),
            "target_timestamps": int(len(target)),
            "evaluated_process_observations": int(len(target) * len(PROCESSES)),
            "attack_positive_process_observations": int(sum(
                int(labels_by_process[process].sum()) for process in PROCESSES
            )),
            **point_total,
            **total_events,
            "event_f1": event_f1_total,
            "eTaPR_macro_f1": float(np.mean(etapr_values)) if etapr_values else None,
            "eTaPR_process_count": len(etapr_values),
            "false_alarms_per_process_hour": (
                total_events["false_alarm_events"] / normal_hours if normal_hours > 0 else 0.0
            ),
            "normal_observation_process_hours": normal_hours,
            "prediction_sha256": hashlib.sha256(bytes(prediction_hash)).hexdigest(),
            "ground_truth_used_for_fit_or_prediction": False,
        })
    return result_rows, process_rows, event_matches


def _macro_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    metrics = (
        "precision", "recall", "f1", "false_positive_rate",
        "event_f1", "eTaPR_macro_f1", "false_alarms_per_process_hour",
    )
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(row["method"], []).append(row)
    summary: list[dict[str, Any]] = []
    for method, values in sorted(grouped.items()):
        entry = {
            "method": method,
            "model": values[0]["model"],
            "feature_dimension": values[0]["feature_dimension"],
            "nominal_fpr": values[0]["nominal_fpr"],
            "capture_count": len({row["capture"] for row in values}),
            "statistic_type": "unweighted descriptive mean and sample SD across HAI capture files; not a confidence interval",
        }
        for metric in metrics:
            numbers = [float(row[metric]) for row in values if row[metric] is not None]
            entry[f"{metric}_mean"] = statistics.mean(numbers) if numbers else None
            entry[f"{metric}_sample_sd"] = statistics.stdev(numbers) if len(numbers) > 1 else None
            entry[f"{metric}_min"] = min(numbers) if numbers else None
            entry[f"{metric}_max"] = max(numbers) if numbers else None
        summary.append(entry)
    return summary


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    if not rows and fieldnames is None:
        raise ValueError(f"cannot write empty table without a schema: {path.name}")
    columns = fieldnames or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def run_experiment(
    train_csv_gz: Path,
    test_csv_gz: list[Path],
    output_dir: Path,
    *,
    dimensions: tuple[int, ...] = DEFAULT_DIMENSIONS,
    target_fprs: tuple[float, ...] = DEFAULT_TARGET_FPRS,
    fit_fraction: float = 0.80,
    n_estimators: int = 200,
    random_state: int = 20261225,
    require_all_targets: bool = True,
) -> dict[str, Any]:
    started = time.perf_counter()
    train_path = train_csv_gz.expanduser().resolve()
    target_paths = [path.expanduser().resolve() for path in test_csv_gz]
    if not train_path.is_file() or any(not path.is_file() for path in target_paths):
        raise FileNotFoundError("normal-only train1 and HAI target capture files are required")
    if not dimensions or tuple(sorted(set(dimensions))) != dimensions or min(dimensions) < 2:
        raise ValueError("dimensions must be unique, ascending integers >= 2")
    if max(dimensions) > 16:
        raise ValueError("maximum supported feature dimension is 16")
    if not 0.5 <= fit_fraction <= 0.95 or n_estimators < 20:
        raise ValueError("fit_fraction must be [0.5, 0.95] and n_estimators >= 20")
    if not target_fprs or any(not 0.0 < fpr < 0.5 for fpr in target_fprs):
        raise ValueError("target FPRs must be between 0 and 0.5")
    names = [path.name for path in target_paths]
    if len(set(names)) != len(names):
        raise ValueError("duplicate HAI target capture")
    if require_all_targets and sorted(names) != sorted(EXPECTED_TESTS):
        raise ValueError(f"all five HAI targets are required: {EXPECTED_TESTS}")
    if any(name not in EXPECTED_TESTS for name in names):
        raise ValueError(f"unknown HAI target capture: {names}")

    # Header-only inspection determines the label/time columns and source-order feature candidates.
    source_header = list(pd.read_csv(train_path, compression="gzip", nrows=0).columns)
    source_time, source_global_label, source_labels = resolve_columns(pd.DataFrame(columns=source_header))
    candidates = [
        str(column) for process in PROCESSES
        for column in source_header
        if str(column).casefold().startswith(process.casefold() + "_")
        and str(column).casefold() not in {"attack", "attack_p1", "attack_p2", "attack_p3"}
    ]
    source_usecols = list(dict.fromkeys([
        source_time, source_global_label, *source_labels.values(), *candidates
    ]))
    train = pd.read_csv(train_path, compression="gzip", usecols=source_usecols)
    train["_timestamp"] = parse_times(train[source_time], "train1.time")
    train = train.sort_values("_timestamp", kind="stable").reset_index(drop=True)
    for column in source_labels.values():
        if binary_labels(train[column], f"train1.{column}").sum() != 0:
            raise ValueError(f"train1 must be normal-only; positive labels found in {column}")

    target_frames: dict[str, pd.DataFrame] = {}
    target_labels: dict[str, dict[str, str]] = {}
    for path in target_paths:
        header = list(pd.read_csv(path, compression="gzip", nrows=0).columns)
        time_column, _global_label, label_columns = resolve_columns(pd.DataFrame(columns=header))
        available = [column for column in candidates if column in header]
        usecols = list(dict.fromkeys([time_column, *label_columns.values(), *available]))
        frame = pd.read_csv(path, compression="gzip", usecols=usecols)
        frame["_timestamp"] = parse_times(frame[time_column], f"{path.name}.time")
        frame = frame.sort_values("_timestamp", kind="stable").reset_index(drop=True)
        target_frames[path.name] = frame
        target_labels[path.name] = label_columns

    selected: dict[str, list[str]] = {}
    for process in PROCESSES:
        common: list[str] = []
        prefix = process.casefold() + "_"
        for column in candidates:
            if not column.casefold().startswith(prefix) or not _finite_column(train, column):
                continue
            if all(
                column in frame.columns and _finite_column(frame, column)
                for frame in target_frames.values()
            ):
                common.append(column)
        if len(common) < min(dimensions):
            raise ValueError(
                f"{process} has only {len(common)} complete common tags; "
                f"minimum K={min(dimensions)} was requested"
            )
        # K is a per-process feature budget. If a process has fewer common
        # finite tags than the largest requested K, retain all common tags and
        # record the actual dimension instead of silently dropping the process.
        selected[process] = common[:max(dimensions)]

    models, calibration_rows = _fit_models(
        train, selected,
        dimensions=dimensions,
        target_fprs=target_fprs,
        fit_fraction=fit_fraction,
        n_estimators=n_estimators,
        random_state=random_state,
    )
    catalog = _catalog(dimensions, target_fprs)
    all_rows: list[dict[str, Any]] = []
    all_process_rows: list[dict[str, Any]] = []
    all_event_matches: list[dict[str, Any]] = []
    capture_metadata: list[dict[str, Any]] = []

    for path in target_paths:
        capture_name = path.name
        target = target_frames[capture_name]
        timestamps = target["_timestamp"]
        _, max_gap = estimate_sampling_period(timestamps)
        predictions = {
            method: {process: np.zeros(len(target), dtype=np.int8) for process in PROCESSES}
            for method in catalog
        }
        # The target frame is sliced to sensor values only before any predictor call.
        for (process, dimension, _family), bundle in models.items():
            tags = selected[process][:dimension]
            features = target[tags].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
            if not np.isfinite(features).all():
                raise ValueError(f"{capture_name}/{process}/K={dimension} has non-finite target features")
            scores = _score_model(bundle, features)
            for method, settings in bundle["thresholds"].items():
                threshold = float(settings["threshold"])
                flags = scores <= threshold if bundle["direction"] == "lower" else scores > threshold
                predictions[method][process] = flags.astype(np.int8)

        result_rows, process_rows, event_matches = _evaluate_capture(
            capture_name, target, timestamps, target_labels[capture_name],
            selected, catalog, predictions, max_gap=max_gap,
        )
        all_rows.extend(result_rows)
        all_process_rows.extend(process_rows)
        all_event_matches.extend(event_matches)
        capture_metadata.append({
            "capture": capture_name,
            "target_rows": int(len(target)),
            "target_start": timestamps.min().isoformat(),
            "target_end": timestamps.max().isoformat(),
            "source_start": train["_timestamp"].min().isoformat(),
            "source_end": train["_timestamp"].max().isoformat(),
            "is_forward_temporal_holdout": bool(train["_timestamp"].max() < timestamps.min()),
            "attack_positive_process_observations": int(sum(
                binary_labels(target[target_labels[capture_name][process]], f"{capture_name}.{process}").sum()
                for process in PROCESSES
            )),
            "target_sha256": sha256_file(path),
        })

    expected_methods = len(catalog)
    expected_results = expected_methods * len(target_paths)
    expected_process_rows = expected_results * len(PROCESSES)
    if len(all_rows) != expected_results or len(all_process_rows) != expected_process_rows:
        raise AssertionError("incomplete method/capture/process coverage")
    if any(row["ground_truth_used_for_fit_or_prediction"] for row in all_rows):
        raise AssertionError("target labels were used during fit or prediction")
    if any(row["predicted_positive_rows"] for row in all_rows if row["method"] == "always_normal"):
        raise AssertionError("always_normal negative control emitted positive predictions")

    macro_rows = _macro_summary(all_rows)
    root = output_dir.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    _write_csv(root / "hai_feature_ablation_results.csv", all_rows)
    _write_csv(root / "hai_feature_ablation_process_metrics.csv", all_process_rows)
    _write_csv(
        root / "hai_feature_ablation_event_matches.csv",
        all_event_matches,
        fieldnames=[
            "capture", "method", "process", "event_id", "sensor_id",
            "scenario_id", "predicted_sensor_id", "actual_attack_type",
            "predicted_attack_type", "attack_type_correct", "sensor_id_correct",
            "detection_delay_seconds", "receive_event_start", "receive_event_end",
            "device_event_start", "device_event_end", "predicted_event_start",
            "predicted_event_end", "start_boundary_error_seconds",
            "end_boundary_error_seconds",
        ],
    )
    _write_csv(root / "hai_feature_ablation_calibration.csv", calibration_rows)
    _write_csv(root / "hai_feature_ablation_macro_summary.csv", macro_rows)

    report_lines = [
        "# HAI 21.03 — Multivariate Feature-Dimension and Detector Ablation",
        "",
        "**Protocol:** models are fitted using only the first chronological fraction of normal-only train1; thresholds are calibrated using only its final normal-only holdout. The five labelled target captures are evaluated separately. Target labels are joined only after all predictions are frozen.",
        "",
        f"- Dataset: {DATASET_NAME}, version {DATASET_VERSION}, commit {DATASET_COMMIT}.",
        f"- Licence: {DATASET_LICENSE}; attribution and ShareAlike obligations apply.",
        f"- Requested feature budgets: {', '.join(map(str, dimensions))} tags per process; the actual count is capped by the number of complete finite source/target tags available for that process.",
        f"- Models: {', '.join(MODEL_FAMILIES)}.",
        f"- Source calibration FPRs: {', '.join(f'{fpr:.3%}' for fpr in target_fprs)}.",
        f"- Fit/calibration split: {fit_fraction:.0%}/{1-fit_fraction:.0%}; trees={n_estimators}.",
        "",
        "## Feature selection",
        "",
        "For each process, up to K numeric process-prefixed columns in original train1 CSV order are selected. A tag must have complete finite coverage in train1 and every included target capture. If fewer than K tags satisfy that criterion, the model uses all available common tags and records the actual dimension per process. No target label, attack event ID or target metric is used for feature selection.",
        "",
        "| Process | Selected feature order (maximum K) | Actual maximum feature count |",
        "|---|---|",
    ]
    for process, tags in selected.items():
        report_lines.append(f"| {process} | {', '.join(tags)} | {len(tags)} |")
    report_lines.extend([
        "",
        "## Cross-capture descriptive results",
        "",
        "| Model | K | Nominal FPR | Mean Point F1 | SD | Mean Recall | Mean FPR | Mean eTaPR F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in macro_rows:
        f1_sd = row["f1_sample_sd"]
        etapr_mean = row["eTaPR_macro_f1_mean"]
        report_lines.append(
            f"| {row['model']} | {row['feature_dimension']} | "
            f"{row['nominal_fpr'] if row['nominal_fpr'] is not None else '—'} | "
            f"{row['f1_mean']:.4f} | {f1_sd if f1_sd is not None else '—'} | "
            f"{row['recall_mean']:.4f} | {row['false_positive_rate_mean']:.4f} | "
            f"{etapr_mean if etapr_mean is not None else 'N/A'} |"
        )
    report_lines.extend([
        "",
        "The five HAI captures belong to one HIL-based testbed and share one source reference. Means and sample standard deviations are descriptive; they are not confidence intervals and do not establish independent-site generalization.",
        "",
        "## Interpretation limits",
        "",
        "- K denotes a requested feature budget. The actual count can be lower for a process if fewer tags have complete finite coverage across train1 and every target; the per-process actual dimension is reported.",
        "- Only source-order finite sensor tags are evaluated; this is not full-plant or topology-level modelling.",
        "- Ledoit-Wolf Mahalanobis distance and PCA reconstruction error are normal-only novelty scores, not attack-family classifiers.",
        "- Source calibration FPR does not guarantee target FPR under capture/domain shift.",
        "- P4 uses the publisher's global attack label and can overlap P1/P2 labels; process stream counts are not unique physical incidents.",
        "- These experiments do not establish field deployment effectiveness, production readiness, DDoS detection or cross-plant generalization.",
        "",
        "## Dataset citation",
        "",
        DATASET_CITATION,
        "",
    ])
    report_path = root / "hai_feature_ablation_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    measured = [row for row in macro_rows if row["model"] != "negative_control"]
    labels = [
        f"{row['model'].replace('_', ' ')}\nK={row['feature_dimension']}\n"
        f"FPR={row['nominal_fpr']:.1%}"
        for row in measured
    ]
    x = np.arange(len(measured))
    figure, axes = plt.subplots(1, 2, figsize=(18, 5.2), constrained_layout=True)
    axes[0].bar(x, [row["f1_mean"] for row in measured])
    axes[0].set_xticks(x, labels, rotation=60, ha="right", fontsize=7)
    axes[0].set_ylabel("Point F1 (capture-level mean)")
    axes[0].set_title("Multivariate detector feature-dimension ablation")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(x, [row["false_positive_rate_mean"] for row in measured])
    axes[1].set_xticks(x, labels, rotation=60, ha="right", fontsize=7)
    axes[1].set_ylabel("False-positive rate (capture-level mean)")
    axes[1].set_title("False-positive burden after normal-only calibration")
    axes[1].grid(axis="y", alpha=0.25)
    figure_path = root / "hai_feature_ablation_comparison.png"
    figure.savefig(figure_path, dpi=300, bbox_inches="tight")
    plt.close(figure)

    elapsed = time.perf_counter() - started
    summary = {
        "experiment_id": "hai-21.03-normal-only-feature-dimension-ablation-v1",
        "status": "completed",
        "dataset": {
            "version": DATASET_VERSION,
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "source_capture": train_path.name,
            "source_rows": int(len(train)),
            "source_sha256": sha256_file(train_path),
            "source_start": train["_timestamp"].min().isoformat(),
            "source_end": train["_timestamp"].max().isoformat(),
            "target_capture_count": len(capture_metadata),
            "target_captures": capture_metadata,
        },
        "protocol": {
            "fit_fraction": fit_fraction,
            "calibration_fraction": 1.0 - fit_fraction,
            "threshold_calibration_data": "normal-only train1 final chronological holdout",
            "dimensions": list(dimensions),
            "models": list(MODEL_FAMILIES),
            "target_fprs": list(target_fprs),
            "feature_selection": "up to K first source-order numeric process tags with complete finite source and all-target coverage; actual dimension recorded per process",
            "target_labels_used_for_fit_or_threshold": False,
            "target_labels_used_for_prediction": False,
            "cross_capture_statistics": "unweighted descriptive mean and sample SD; not a confidence interval",
        },
        "selected_features": selected,
        "calibration": calibration_rows,
        "results": all_rows,
        "process_metrics": all_process_rows,
        "cross_capture_summary": macro_rows,
        "event_match_count": len(all_event_matches),
        "elapsed_seconds": elapsed,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": __import__("sklearn").__version__,
        },
        "limitations": [
            "One HIL-based testbed and one normal-only train1 source reference.",
            "Target captures are not independent plant/site replicates.",
            "Source calibration FPR may shift on target captures.",
            "No attack-family classification or production-readiness claim.",
        ],
    }
    summary_path = root / "hai_feature_ablation_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output_files = [
        root / "hai_feature_ablation_results.csv",
        root / "hai_feature_ablation_process_metrics.csv",
        root / "hai_feature_ablation_event_matches.csv",
        root / "hai_feature_ablation_calibration.csv",
        root / "hai_feature_ablation_macro_summary.csv",
        report_path,
        figure_path,
        summary_path,
    ]
    manifest = {
        "manifest_version": 1,
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "source_capture": train_path.name,
        "source_sha256": summary["dataset"]["source_sha256"],
        "target_captures": [
            {"name": item["capture"], "sha256": item["target_sha256"], "rows": item["target_rows"]}
            for item in capture_metadata
        ],
        "artifacts": {
            item.name: {"size_bytes": item.stat().st_size, "sha256": sha256_file(item)}
            for item in output_files
        },
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    manifest_path = root / "hai_feature_ablation_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv-gz", type=Path, required=True)
    parser.add_argument("--test-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--dimensions", type=int, nargs="+", default=list(DEFAULT_DIMENSIONS))
    parser.add_argument("--target-fprs", type=float, nargs="+", default=list(DEFAULT_TARGET_FPRS))
    parser.add_argument("--fit-fraction", type=float, default=0.80)
    parser.add_argument("--n-estimators", type=int, default=200)
    parser.add_argument("--random-state", type=int, default=20261225)
    args = parser.parse_args()
    summary = run_experiment(
        args.train_csv_gz, args.test_csv_gz, args.output_dir,
        dimensions=tuple(args.dimensions),
        target_fprs=tuple(args.target_fprs),
        fit_fraction=args.fit_fraction,
        n_estimators=args.n_estimators,
        random_state=args.random_state,
    )
    print(json.dumps({
        "status": summary["status"],
        "capture_count": summary["dataset"]["target_capture_count"],
        "result_rows": len(summary["results"]),
        "process_metric_rows": len(summary["process_metrics"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

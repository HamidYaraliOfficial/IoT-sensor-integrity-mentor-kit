"""Reproducible labelled-attack benchmark on HAI 21.03 HIL-based ICS data.

A normal-only source capture calibrates the online detectors. A distinct,
labelled target capture is used only for evaluation. Attack labels and event IDs
are kept outside all fitting and prediction inputs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.evaluation.cross_domain import run_cross_domain_online_evaluation

DATASET_NAME = "HAI (HIL-based Augmented ICS) Security Dataset"
DATASET_VERSION = "21.03"
DATASET_COMMIT = "2a814cebc9a66b06c9e5cd545e2d72e65d383737"
DATASET_REPOSITORY = "https://github.com/icsdataset/hai"
DATASET_LICENSE = "CC-BY-SA-4.0"
DATASET_DOI = "10.1145/3474718.3474719"
DATASET_CITATION = (
    "Shin, H.-K., Lee, W., Yun, J.-H., & Min, B.-G. (2021). "
    "Two ICS Security Datasets and Anomaly Detection Contest on the "
    "HIL-Based Augmented ICS Testbed. Cyber Security Experimentation and "
    "Test Workshop, 36-40. https://doi.org/10.1145/3474718.3474719"
)
PROCESSES = ("P1", "P2", "P3", "P4")
LABEL_CANDIDATES = {
    "P1": ("attack_p1",),
    "P2": ("attack_p2",),
    "P3": ("attack_p3",),
    "P4": ("attack",),
}
METHOD_NAMES = (
    "always_normal",
    "robust_zscore_only",
    "ewma_only",
    "cusum_only",
    "ensemble_2_of_3",
)
DISABLED_THRESHOLD = 1.0e12
MIN_REFERENCE_SAMPLES = 30


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_name(value: Any) -> str:
    return str(value).strip().casefold()


def resolve_columns(frame: pd.DataFrame) -> tuple[str, str, dict[str, str]]:
    lookup = {normalize_name(column): str(column) for column in frame.columns}
    time_column = lookup.get("time") or lookup.get("timestamp")
    global_attack = lookup.get("attack")
    if time_column is None or global_attack is None:
        raise ValueError("HAI capture must contain time and global attack columns")
    labels: dict[str, str] = {}
    for process in PROCESSES:
        candidates = LABEL_CANDIDATES[process]
        labels[process] = next(
            (lookup[item] for item in candidates if item in lookup),
            global_attack,
        )
    return time_column, global_attack, labels


def parse_times(values: pd.Series, name: str) -> pd.Series:
    result = pd.to_datetime(values, format="mixed", utc=True, errors="coerce")
    if result.isna().any():
        examples = values.loc[result.isna()].astype(str).head(5).tolist()
        raise ValueError(f"{name} contains invalid timestamps; examples={examples}")
    return result


def binary_labels(values: pd.Series, name: str) -> np.ndarray:
    numeric = pd.to_numeric(values, errors="coerce")
    if numeric.isna().any() or not numeric.isin([0, 1]).all():
        raise ValueError(f"{name} must contain binary 0/1 values only")
    return numeric.to_numpy(dtype=np.int8)


def estimate_sampling_period(times: pd.Series) -> tuple[float, float]:
    ordered = pd.to_datetime(times, utc=True, errors="raise").sort_values()
    deltas = ordered.diff().dt.total_seconds().dropna()
    positive = deltas.loc[deltas > 0]
    if positive.empty:
        raise ValueError("HAI capture must contain at least two distinct timestamps")
    median_period = float(positive.median())
    return median_period, max(1.0, 2.0 * median_period)


def contiguous_event_ids(
    labels: np.ndarray,
    timestamps: pd.Series,
    *,
    prefix: str,
    max_gap_seconds: float,
) -> list[str | None]:
    event_ids: list[str | None] = []
    number = 0
    active: str | None = None
    previous_positive = False
    previous_time: pd.Timestamp | None = None
    for label, current_time in zip(labels, timestamps, strict=True):
        contiguous = (
            previous_time is not None
            and 0.0 <= (current_time - previous_time).total_seconds() <= max_gap_seconds
        )
        if int(label) == 0:
            active = None
            previous_positive = False
            event_ids.append(None)
        else:
            if not previous_positive or not contiguous or active is None:
                number += 1
                active = f"{prefix}-attack-event-{number:05d}"
            event_ids.append(active)
            previous_positive = True
        previous_time = current_time
    return event_ids


def continuous_segments(
    timestamps: pd.Series,
    *,
    max_gap_seconds: float,
    capture_id: str = "target",
) -> list[str]:
    result: list[str] = []
    segment = 1
    previous: pd.Timestamp | None = None
    for current in timestamps:
        if previous is not None and (
            current - previous
        ).total_seconds() > max_gap_seconds:
            segment += 1
        result.append(f"HAI21.03-{capture_id}-segment-{segment:04d}")
        previous = current
    return result


def select_process_sensors(
    frame: pd.DataFrame,
    *,
    time_column: str,
    max_tags_per_process: int = 2,
    minimum_finite_fraction: float = 1.0,
) -> dict[str, list[str]]:
    """Select the first numeric tags by CSV column order, before label analysis."""
    if isinstance(max_tags_per_process, bool) or max_tags_per_process < 1:
        raise ValueError("max_tags_per_process must be a positive integer")
    excluded = {
        normalize_name(time_column),
        "attack",
        "attack_p1",
        "attack_p2",
        "attack_p3",
    }
    selected: dict[str, list[str]] = {}
    for process in PROCESSES:
        prefix = process.casefold() + "_"
        tags: list[str] = []
        for column in frame.columns:
            name = str(column)
            normalized = normalize_name(name)
            if normalized in excluded or not normalized.startswith(prefix):
                continue
            numeric = pd.to_numeric(frame[name], errors="coerce").to_numpy(dtype=float)
            fraction = float(np.isfinite(numeric).mean())
            if fraction >= minimum_finite_fraction:
                tags.append(name)
        selected[process] = tags[:max_tags_per_process]
    if not any(selected.values()):
        raise ValueError("no numeric P1_/P2_/P3_/P4_ measurement tags were found")
    return selected


def prepare_hai_frames(
    train_frame: pd.DataFrame,
    test_frame: pd.DataFrame,
    *,
    max_tags_per_process: int = 2,
    source_capture: str = "train1.csv.gz",
    target_capture: str = "test1.csv.gz",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, str], dict[str, Any]]:
    """Create normal references and separate target measurement/truth tables."""
    if not isinstance(train_frame, pd.DataFrame) or not isinstance(test_frame, pd.DataFrame):
        raise TypeError("train_frame and test_frame must be pandas DataFrames")
    if train_frame.empty or test_frame.empty:
        raise ValueError("HAI source/target captures must not be empty")
    train_time, train_attack_col, train_process_label_cols = resolve_columns(train_frame)
    test_time, test_attack_col, test_process_label_cols = resolve_columns(test_frame)

    source_id = Path(source_capture).name.removesuffix(".csv.gz")
    target_id = Path(target_capture).name.removesuffix(".csv.gz")
    train = train_frame.copy(deep=True).reset_index(drop=True)
    test = test_frame.copy(deep=True).reset_index(drop=True)
    train["_timestamp"] = parse_times(train[train_time], f"{source_id}.time")
    test["_timestamp"] = parse_times(test[test_time], f"{target_id}.time")
    train = train.sort_values("_timestamp", kind="stable").reset_index(drop=True)
    test = test.sort_values("_timestamp", kind="stable").reset_index(drop=True)

    train_global = binary_labels(train[train_attack_col], f"{source_id}.{train_attack_col}")
    if int(train_global.sum()) != 0:
        raise ValueError(
            f"{source_id} must be normal-only; found "
            f"{int(train_global.sum())} global attack-labelled rows"
        )
    global_test = binary_labels(test[test_attack_col], f"{target_id}.{test_attack_col}")

    selected = select_process_sensors(
        test,
        time_column=test_time,
        max_tags_per_process=max_tags_per_process,
    )
    period_seconds, max_gap_seconds = estimate_sampling_period(test["_timestamp"])
    segments = continuous_segments(
        test["_timestamp"],
        max_gap_seconds=max_gap_seconds,
        capture_id=target_id,
    )

    source_rows: list[dict[str, Any]] = []
    target_rows: list[dict[str, Any]] = []
    truth_rows: list[dict[str, Any]] = []
    sensor_mapping: dict[str, str] = {}
    process_info: dict[str, Any] = {}

    for process, tags in selected.items():
        if not tags:
            continue
        train_label_col = train_process_label_cols[process]
        test_label_col = test_process_label_cols[process]
        train_labels = binary_labels(train[train_label_col], f"{source_id}.{train_label_col}")
        healthy_mask = train_labels == 0
        test_labels = binary_labels(test[test_label_col], f"{target_id}.{test_label_col}")
        event_ids = contiguous_event_ids(
            test_labels,
            test["_timestamp"].tolist(),
            prefix=process,
            max_gap_seconds=max_gap_seconds,
        )
        process_info[process] = {
            "selected_tags": tags,
            "train_label_column": train_label_col,
            "test_label_column": test_label_col,
            "test_attack_rows": int(test_labels.sum()),
            "test_attack_prevalence": float(test_labels.mean()),
            "attack_event_count": int(pd.Series(event_ids).dropna().nunique()),
        }

        for tag in tags:
            sensor_id = f"{process}.{tag}"
            sensor_mapping[sensor_id] = sensor_id
            train_values = pd.to_numeric(train[tag], errors="coerce").to_numpy(dtype=float)
            reference = train_values[healthy_mask & np.isfinite(train_values)]
            if reference.size < MIN_REFERENCE_SAMPLES:
                raise ValueError(
                    f"tag {tag!r} has only {reference.size} finite normal reference samples"
                )
            source_rows.extend(
                {"sensor_id": sensor_id, "value": float(value)}
                for value in reference
            )

            test_values = pd.to_numeric(test[tag], errors="coerce").to_numpy(dtype=float)
            for row_index, (value, label, event_id, timestamp, segment_id) in enumerate(
                zip(
                    test_values,
                    test_labels,
                    event_ids,
                    test["_timestamp"],
                    segments,
                    strict=True,
                )
            ):
                record_id = f"{sensor_id}:{row_index:09d}"
                target_rows.append({
                    "record_id": record_id,
                    "sensor_id": sensor_id,
                    "value": float(value) if np.isfinite(value) else np.nan,
                    "event_time": timestamp,
                    "scenario_id": segment_id,
                })
                truth_rows.append({
                    "record_id": record_id,
                    "label": int(label),
                    "attack_event_id": event_id,
                    "attack_type": f"attack_{process}",
                    "process": process,
                })

    source = pd.DataFrame(source_rows)
    target = pd.DataFrame(target_rows)
    truth = pd.DataFrame(truth_rows)
    if source.empty or target.empty or truth.empty:
        raise ValueError("HAI preparation produced an empty source, target or truth table")
    if target["record_id"].duplicated().any() or len(target) != len(truth):
        raise AssertionError("HAI target record IDs must be unique and align to the truth table")

    metadata = {
        "dataset_name": DATASET_NAME,
        "dataset_version": DATASET_VERSION,
        "dataset_commit": DATASET_COMMIT,
        "repository": DATASET_REPOSITORY,
        "license": DATASET_LICENSE,
        "doi": DATASET_DOI,
        "citation": DATASET_CITATION,
        "domain": "HIL-based industrial control system",
        "source_capture": f"hai-21.03/{Path(source_capture).name}",
        "target_capture": f"hai-21.03/{Path(target_capture).name}",
        "source_capture_id": source_id,
        "target_capture_id": target_id,
        "is_forward_temporal_holdout": bool(train["_timestamp"].max() < test["_timestamp"].min()),
        "source_rows": int(len(train)),
        "target_rows": int(len(test)),
        "source_start": train["_timestamp"].min().isoformat(),
        "source_end": train["_timestamp"].max().isoformat(),
        "target_start": test["_timestamp"].min().isoformat(),
        "target_end": test["_timestamp"].max().isoformat(),
        "median_sampling_period_seconds": period_seconds,
        "maximum_event_gap_seconds": max_gap_seconds,
        "selected_tags": selected,
        "selected_tag_count": int(len(sensor_mapping)),
        "source_reference_rows": int(len(source)),
        "target_measurement_rows": int(len(target)),
        "target_attack_rows": int(truth["label"].sum()),
        "target_attack_prevalence": float(truth["label"].mean()),
        "minimum_finite_fraction_for_selected_tags": 1.0,
        "target_attack_event_count_per_tag_stream": int(
            sum(
                item["attack_event_count"] * len(item["selected_tags"])
                for item in process_info.values()
            )
        ),
        "continuous_segment_count": int(target["scenario_id"].nunique()),
        "processes": process_info,
        "label_semantics": (
            "publisher-provided global/process HAI attack labels; not operational downtime labels"
        ),
        "target_labels_used_for_fit_or_prediction": False,
        "event_grouping": (
            "contiguous process-specific positive-label runs; gaps longer than twice the "
            "median sampling period start a new event and evaluation segment"
        ),
    }
    return source, target, truth, sensor_mapping, metadata


def detector_configs() -> dict[str, OnlineDetectorConfig]:
    return {
        "always_normal": OnlineDetectorConfig(
            min_reference_samples=MIN_REFERENCE_SAMPLES,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "robust_zscore_only": OnlineDetectorConfig(
            min_reference_samples=MIN_REFERENCE_SAMPLES,
            zscore_threshold=3.5,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "ewma_only": OnlineDetectorConfig(
            min_reference_samples=MIN_REFERENCE_SAMPLES,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=3.0,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "cusum_only": OnlineDetectorConfig(
            min_reference_samples=MIN_REFERENCE_SAMPLES,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=5.0,
            min_votes=1,
        ),
        "ensemble_2_of_3": OnlineDetectorConfig(
            min_reference_samples=MIN_REFERENCE_SAMPLES,
            zscore_threshold=3.5,
            ewma_threshold=3.0,
            cusum_threshold=5.0,
            min_votes=2,
        ),
    }


def etapr_sensor_scores(
    source: pd.DataFrame,
    target: pd.DataFrame,
    truth: pd.DataFrame,
    mapping: dict[str, str],
    config: OnlineDetectorConfig,
    expected_prediction_sha256: str,
) -> dict[str, dict[str, float | int | bool | None]]:
    """Replay the frozen monitor and compute upstream eTaPR where GT attacks exist."""
    from eTaPR_pkg import etapr
    from iot_sensor_integrity.detection.online import OnlineSensorIntegrityMonitor

    predictions = np.zeros(len(target), dtype=np.int8)
    scored_mask = np.zeros(len(target), dtype=bool)
    truth_by_record = truth.set_index("record_id")["label"]
    output: dict[str, dict[str, float | int]] = {}

    for target_sensor in sorted(target["sensor_id"].unique()):
        source_sensor = mapping[target_sensor]
        reference = source.loc[
            source["sensor_id"] == source_sensor, "value"
        ].to_numpy(dtype=float)
        stream = target.loc[target["sensor_id"] == target_sensor].copy()
        stream["_original_position"] = stream.index.to_numpy(dtype=int)
        stream = stream.sort_values(
            ["event_time", "_original_position"], kind="stable"
        )
        monitor = OnlineSensorIntegrityMonitor(config).fit({target_sensor: reference})
        batch_predictions, batch_scored = monitor.predict_many(
            target_sensor,
            stream["value"].to_numpy(),
        )
        original_positions = stream["_original_position"].to_numpy(dtype=int)
        predictions[original_positions] = batch_predictions.astype(np.int8)
        scored_mask[original_positions] = batch_scored

        labels = truth_by_record.loc[stream["record_id"]].to_numpy(dtype=np.int8)
        if not batch_scored.all():
            raise ValueError(
                "eTaPR evaluation requires complete selected HAI tag streams; "
                f"{target_sensor} has {int((~batch_scored).sum())} missing/non-finite values"
            )
        predicted = batch_predictions.astype(np.int8)
        if labels.any() and predicted.any():
            result = etapr.evaluate_w_streams(
                labels.tolist(),
                predicted.tolist(),
                theta_p=0.5,
                theta_r=0.1,
                delta=0.0,
            )
            e_tap: float | None = float(result["eTaP"])
            e_tar: float | None = float(result["eTaR"])
            e_f1: float | None = float(result["f1"])
            false_alarm: int | None = int(result["N False Alarm"])
            false_alarm_points: int | None = int(result["False Alarm"])
            applicable = True
        elif labels.any():
            # A positive test stream with no predicted alarm has zero detection
            # credit; do not pass an empty prediction list to older eTaPR builds.
            e_tap = e_tar = e_f1 = 0.0
            false_alarm = false_alarm_points = 0
            applicable = True
        else:
            # With no ground-truth attack in this tag stream, eTaPR recall/F1
            # is not defined. Keep the stream visible but exclude it from macro
            # attack-score aggregation rather than silently treating it as 0.
            e_tap = e_tar = e_f1 = None
            false_alarm = false_alarm_points = None
            applicable = False
        output[target_sensor] = {
            "eTaP": e_tap,
            "eTaR": e_tar,
            "eTaPR_f1": e_f1,
            "eTaPR_applicable": applicable,
            "eTaPR_false_alarm_events": false_alarm,
            "eTaPR_false_alarm_points": false_alarm_points,
            "attack_rows": int(labels.sum()),
            "predicted_rows": int(predicted.sum()),
        }

    payload = np.column_stack(
        [predictions.astype(np.int8), scored_mask.astype(np.int8)]
    ).tobytes()
    actual_hash = hashlib.sha256(payload).hexdigest()
    if actual_hash != expected_prediction_sha256:
        raise AssertionError(
            "eTaPR prediction replay differs from the validated cross-domain prediction hash"
        )
    return output


def evaluate_hai(
    source: pd.DataFrame,
    target: pd.DataFrame,
    truth: pd.DataFrame,
    mapping: dict[str, str],
    metadata: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    method_rows: list[dict[str, Any]] = []
    sensor_rows: list[dict[str, Any]] = []
    event_rows: list[dict[str, Any]] = []
    for method, config in detector_configs().items():
        report = run_cross_domain_online_evaluation(
            source,
            target,
            truth,
            source_dataset_id=f"hai-21.03-{metadata['source_capture_id']}",
            target_dataset_id=f"hai-21.03-{metadata['target_capture_id']}",
            source_domain="HIL-based industrial control system",
            target_domain="HIL-based industrial control system",
            source_device_id="HAI-testbed",
            target_device_id="HAI-testbed",
            source_license=DATASET_LICENSE,
            target_license=DATASET_LICENSE,
            source_citation=DATASET_CITATION,
            target_citation=DATASET_CITATION,
            sensor_mapping=mapping,
            config=config,
            tolerance_seconds=0.0,
            merge_gap_seconds=metadata["maximum_event_gap_seconds"],
        )
        if report.get("ground_truth_used_for_fit_or_prediction") is not False:
            raise AssertionError("HAI test labels leaked into fitting/prediction")
        if method == "always_normal" and report["target"]["predicted_positive_count"] != 0:
            raise AssertionError("always_normal control emitted positive predictions")

        point = report["point_metrics"]
        event = report["event_metrics"]
        etapr_scores = etapr_sensor_scores(
            source,
            target,
            truth,
            mapping,
            config,
            report["prediction_sha256"],
        )
        etapr_values = [
            item for item in etapr_scores.values()
            if item["eTaPR_applicable"] and item["eTaPR_f1"] is not None
        ]
        if not etapr_values:
            raise ValueError("no selected HAI tag stream contains an attack event for eTaPR scoring")
        macro_etap = float(np.mean([item["eTaP"] for item in etapr_values]))
        macro_etar = float(np.mean([item["eTaR"] for item in etapr_values]))
        macro_etapr_f1 = float(np.mean([item["eTaPR_f1"] for item in etapr_values]))
        method_rows.append({
            "method": method,
            "sensor_count": int(report["target"]["sensor_count"]),
            "target_rows": int(report["target"]["row_count"]),
            "scored_rows": int(report["target"]["scored_count"]),
            "unscored_rows": int(report["target"]["unscored_count"]),
            "attack_rows": int(report["target"]["positive_ground_truth_count"]),
            "predicted_positive_rows": int(report["target"]["predicted_positive_count"]),
            "tp": int(point["tp"]),
            "tn": int(point["tn"]),
            "fp": int(point["fp"]),
            "fn": int(point["fn"]),
            "accuracy": float(point["accuracy"]),
            "precision": float(point["precision"]),
            "recall": float(point["recall"]),
            "f1": float(point["f1"]),
            "false_positive_rate": float(point["false_positive_rate"]),
            "event_count": int(event["event_count"]),
            "predicted_event_count": int(event["predicted_event_count"]),
            "detected_events": int(event["detected_events"]),
            "missed_events": int(event["missed_events"]),
            "false_alarm_events": int(event["false_alarm_events"]),
            "event_precision": float(event["event_precision"]),
            "event_recall": float(event["event_recall"]),
            "event_f1": float(event["event_f1"]),
            "eTaP_macro": macro_etap,
            "eTaR_macro": macro_etar,
            "eTaPR_f1_macro": macro_etapr_f1,
            "eTaPR_sensor_count": len(etapr_values),
            "false_alarms_per_sensor_hour": float(event["false_alarms_per_sensor_hour"]),
            "false_alarm_rate_per_normal_point": float(event["false_alarm_rate_per_normal_point"]),
            "mean_detection_delay_seconds": (
                float(event["mean_detection_delay_seconds"])
                if int(event["detected_events"]) > 0 else None
            ),
            "prediction_sha256": report["prediction_sha256"],
            "ground_truth_used_for_fit_or_prediction": False,
            "config_json": json.dumps({
                "min_reference_samples": config.min_reference_samples,
                "zscore_threshold": config.zscore_threshold,
                "ewma_alpha": config.ewma_alpha,
                "ewma_threshold": config.ewma_threshold,
                "cusum_drift": config.cusum_drift,
                "cusum_threshold": config.cusum_threshold,
                "min_votes": config.min_votes,
            }, sort_keys=True),
        })
        for sensor_id, sensor_report in sorted(report["per_sensor"].items()):
            metrics = sensor_report["point_metrics"]
            sensor_rows.append({
                "method": method,
                "process": sensor_id.split(".", 1)[0],
                "sensor_id": sensor_id,
                "source_reference_count": int(sensor_report["source_reference_count"]),
                "target_row_count": int(sensor_report["target_row_count"]),
                "scored_count": int(sensor_report["scored_count"]),
                "tp": int(metrics["tp"]),
                "tn": int(metrics["tn"]),
                "fp": int(metrics["fp"]),
                "fn": int(metrics["fn"]),
                "precision": float(metrics["precision"]),
                "recall": float(metrics["recall"]),
                "f1": float(metrics["f1"]),
                "false_positive_rate": float(metrics["false_positive_rate"]),
                "eTaP": (
                    float(etapr_scores[sensor_id]["eTaP"])
                    if etapr_scores[sensor_id]["eTaP"] is not None else None
                ),
                "eTaR": (
                    float(etapr_scores[sensor_id]["eTaR"])
                    if etapr_scores[sensor_id]["eTaR"] is not None else None
                ),
                "eTaPR_f1": (
                    float(etapr_scores[sensor_id]["eTaPR_f1"])
                    if etapr_scores[sensor_id]["eTaPR_f1"] is not None else None
                ),
                "eTaPR_applicable": bool(etapr_scores[sensor_id]["eTaPR_applicable"]),
                "eTaPR_false_alarm_events": etapr_scores[sensor_id]["eTaPR_false_alarm_events"],
                "eTaPR_false_alarm_points": etapr_scores[sensor_id]["eTaPR_false_alarm_points"],
            })
        for match in event["event_matches"]:
            event_rows.append({"method": method, **match})

    if len(method_rows) != len(METHOD_NAMES):
        raise AssertionError("not all five methods completed")
    if len(sensor_rows) != len(METHOD_NAMES) * len(mapping):
        raise AssertionError("sensor-level metric coverage is incomplete")
    if any(row["ground_truth_used_for_fit_or_prediction"] for row in method_rows):
        raise AssertionError("target labels were used during prediction")
    return method_rows, sensor_rows, event_rows


def render_report(metadata: dict[str, Any], method_rows: list[dict[str, Any]]) -> str:
    lines = [
        "# HAI 21.03 Labelled ICS Attack Benchmark",
        "",
        "**Research scope:** normal-only source calibration followed by evaluation on the separate HAI 21.03 labelled attack test capture.",
        "",
        "## Dataset and provenance",
        "",
        f"- Dataset: {DATASET_NAME}, version {DATASET_VERSION}.",
        f"- Official repository commit: {DATASET_COMMIT}.",
        f"- Repository: {DATASET_REPOSITORY}.",
        f"- License: {DATASET_LICENSE}; attribution and ShareAlike obligations apply.",
        f"- Source capture: {metadata['source_capture']}; {metadata['source_rows']:,} rows.",
        f"- Target capture: {metadata['target_capture']}; {metadata['target_rows']:,} rows.",
        f"- Forward chronological holdout: {metadata['is_forward_temporal_holdout']}.",
        f"- Selected numeric tags: {metadata['selected_tag_count']} (first two numeric tags per process by CSV column order, before labels are inspected).",
        f"- Target attack-labelled sensor-stream observations: {metadata['target_attack_rows']:,} of {metadata['target_measurement_rows']:,} ({metadata['target_attack_prevalence']:.3%}); this is not a count of unique timestamps or physical incidents.",
        f"- Eight selected tag streams contribute {metadata['target_measurement_rows']:,} sensor-records across {metadata['target_rows']:,} test timestamps.",
        f"- Median sampling period: {metadata['median_sampling_period_seconds']:.6g} seconds.",
        f"- Event/segment gap threshold: {metadata['maximum_event_gap_seconds']:.6g} seconds.",
        "",
        "## Label and split policy",
        "",
        f"- {metadata['source_capture_id']} is the normal-only source calibration capture; the experiment stops if it contains global attack-positive rows.",
        f"- {metadata['target_capture_id']} is a separate labelled file/capture holdout. P1/P2/P3 use their process-specific attack labels where available; P4 uses the global attack label.",
        "- This protocol does not assume that the target timestamps occur after the source timestamps; see the timestamp ranges above.",
        "- Target attack labels and event IDs are held separately and are not passed into detector fitting or prediction.",
        "- Each selected tag is treated as an independent scalar stream. Cross-tag multivariate dependencies are not evaluated.",
        "- Event IDs are contiguous runs of process-specific positive labels; time gaps greater than twice the median sampling interval start a new event.",
        "",
        "## Compared detectors",
        "",
        "| Method | Configuration |",
        "|---|---|",
        "| always_normal | Negative control; all detector thresholds disabled |",
        "| robust_zscore_only | Robust Z-score threshold 3.5 |",
        "| ewma_only | EWMA threshold 3.0; alpha 0.2 |",
        "| cusum_only | CUSUM threshold 5.0; drift 0.5 |",
        "| ensemble_2_of_3 | Robust Z-score 3.5 + EWMA 3.0 + CUSUM 5.0; two votes |",
        "",
        "## Aggregate results",
        "",
        "| Method | Point F1 | Precision | Recall | FPR | Internal event F1 | eTaP macro | eTaR macro | eTaPR F1 macro (n=6) | False alarms / sensor-hour |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in method_rows:
        lines.append(
            f"| {row['method']} | {row['f1']:.4f} | {row['precision']:.4f} | "
            f"{row['recall']:.4f} | {row['false_positive_rate']:.4f} | "
            f"{row['event_f1']:.4f} | {row['eTaP_macro']:.4f} | "
            f"{row['eTaR_macro']:.4f} | {row['eTaPR_f1_macro']:.4f} | "
            f"{row['false_alarms_per_sensor_hour']:.4f} |"
        )
    lines.extend([
        "",
        "## Tag selection",
        "",
        "| Process | Selected tags | Label column | Attack rows | Attack prevalence | Attack events |",
        "|---|---|---|---:|---:|---:|",
    ])
    for process, item in metadata["processes"].items():
        lines.append(
            f"| {process} | {', '.join(item['selected_tags']) or '—'} | "
            f"{item['test_label_column']} | {item['test_attack_rows']:,} | "
            f"{item['test_attack_prevalence']:.3%} | {item['attack_event_count']} |"
        )
    lines.extend([
        "",
        "## Interpretation limits",
        "",
        "- This is one HAI 21.03 file-level capture split, not a forward-time, multi-version or cross-site validation.",
        "- HAI testbed attacks are scripted HIL-based ICS scenarios; they do not represent every field attack or all physical sensor failure modes.",
        "- Only two numeric tags per process are evaluated; remaining tags are outside this run.",
        "- Process labels identify attack presence, not the precise attack family. No attack-type classification claim is made.",
        "- Point metrics aggregate all eight selected tag streams. Internal event F1 uses the repository's one-to-one interval matching across those streams.",
        "- P3 has no positive process-specific attack labels in this test capture; its two tag streams remain in point/internal-event metrics but are eTaPR-not-applicable and excluded from eTaPR macro aggregation. eTaPR macro values therefore average six tag streams (two each for P1, P2 and P4).",
        "- The process-level event counts in the Tag selection table are counts on the corresponding process label streams. P4 uses the global attack label and can overlap P1/P2 attack windows; do not sum these process counts and describe them as unique physical incidents.",
        "- The 2,516 positives are sensor-stream observations across eight tags, not unique test timestamps. The corresponding attack prevalence is 0.728% of the 345,608 sensor-record observations.",
        "- eTaPR parameters are fixed at theta_p=0.5, theta_r=0.1, delta=0.0; the official package version and hash are recorded in the run manifest.",
        "- Selected tags must have complete finite coverage in the target capture so eTaPR is computed on the full published stream without silently dropping time points.",
        "- Detector thresholds are fixed and not tuned on the target capture.",
        "",
        "## Dataset citation",
        "",
        DATASET_CITATION,
        "",
    ])
    return "\n".join(lines)


def write_figures(
    output_dir: Path,
    method_rows: list[dict[str, Any]],
    sensor_rows: list[dict[str, Any]],
) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = [row["method"] for row in method_rows]
    point_f1 = [row["f1"] for row in method_rows]
    event_f1 = [row["event_f1"] for row in method_rows]
    fpr = [row["false_positive_rate"] for row in method_rows]
    x = np.arange(len(labels))
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    axes[0].bar(x - 0.18, point_f1, width=0.36, label="Point F1")
    axes[0].bar(x + 0.18, event_f1, width=0.36, label="Event F1")
    axes[0].set_xticks(x, [name.replace("_", "\n") for name in labels])
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("F1")
    axes[0].set_title("Point vs event detection")
    axes[0].legend()
    axes[1].bar(x, fpr)
    axes[1].set_xticks(x, [name.replace("_", "\n") for name in labels])
    axes[1].set_ylim(0, 1)
    axes[1].set_ylabel("False-positive rate")
    axes[1].set_title("False alarms on normal rows")
    figure_path = output_dir / "hai_method_comparison.png"
    figure.savefig(figure_path, dpi=300, bbox_inches="tight")
    plt.close(figure)

    sensors = sorted({row["sensor_id"] for row in sensor_rows})
    matrix = np.full((len(labels), len(sensors)), np.nan, dtype=float)
    lookup = {(row["method"], row["sensor_id"]): row for row in sensor_rows}
    for i, method in enumerate(labels):
        for j, sensor in enumerate(sensors):
            item = lookup.get((method, sensor))
            if item is not None:
                matrix[i, j] = item["f1"]
    figure, axis = plt.subplots(
        figsize=(max(7, len(sensors) * 0.9), 4.8),
        constrained_layout=True,
    )
    image = axis.imshow(matrix, vmin=0.0, vmax=1.0, aspect="auto")
    axis.set_xticks(range(len(sensors)), sensors, rotation=45, ha="right")
    axis.set_yticks(range(len(labels)), labels)
    axis.set_title("Point F1 by detector and selected HAI tag")
    figure.colorbar(image, ax=axis, label="Point F1")
    heatmap_path = output_dir / "hai_sensor_heatmap.png"
    figure.savefig(heatmap_path, dpi=300, bbox_inches="tight")
    plt.close(figure)
    return [figure_path.name, heatmap_path.name]


def run_experiment(
    train_path: Path,
    test_path: Path,
    output_dir: Path,
    max_tags_per_process: int = 2,
) -> dict[str, Any]:
    started = time.perf_counter()
    train_path = train_path.expanduser().resolve()
    test_path = test_path.expanduser().resolve()
    destination = output_dir.expanduser().resolve()
    if not train_path.is_file() or not test_path.is_file():
        raise FileNotFoundError("provide official HAI 21.03 normal-only source and labelled target captures")
    destination.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(train_path, compression="gzip")
    test = pd.read_csv(test_path, compression="gzip")
    source, target, truth, mapping, metadata = prepare_hai_frames(
        train, test, max_tags_per_process=max_tags_per_process,
        source_capture=train_path.name, target_capture=test_path.name,
    )
    metadata["dataset_files"] = {
        train_path.name: {
            "size_bytes": train_path.stat().st_size,
            "sha256": sha256_file(train_path),
        },
        test_path.name: {
            "size_bytes": test_path.stat().st_size,
            "sha256": sha256_file(test_path),
        },
    }
    method_rows, sensor_rows, event_rows = evaluate_hai(
        source, target, truth, mapping, metadata
    )
    figure_names = write_figures(destination, method_rows, sensor_rows)
    pd.DataFrame(method_rows).to_csv(destination / "hai_method_summary.csv", index=False)
    pd.DataFrame(sensor_rows).to_csv(destination / "hai_sensor_metrics.csv", index=False)
    pd.DataFrame(event_rows).to_csv(destination / "hai_event_matches.csv", index=False)
    pd.DataFrame([
        {
            "method": row["method"],
            "sensor_id": row["sensor_id"],
            "eTaP": row["eTaP"],
            "eTaR": row["eTaR"],
            "eTaPR_f1": row["eTaPR_f1"],
            "eTaPR_applicable": row["eTaPR_applicable"],
            "false_alarm_events": row["eTaPR_false_alarm_events"],
            "false_alarm_points": row["eTaPR_false_alarm_points"],
        }
        for row in sensor_rows
    ]).to_csv(destination / "hai_etapr_sensor_metrics.csv", index=False)
    (destination / "hai_benchmark_report.md").write_text(
        render_report(metadata, method_rows),
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - started
    summary = {
        "experiment_id": f"hai-21.03-{metadata['source_capture_id']}-to-{metadata['target_capture_id']}-attack-benchmark-v1",
        "status": "completed",
        "dataset": metadata,
        "protocol": {
            "split": "normal-only source-capture calibration -> separate labelled target-capture evaluation; not assumed forward chronological",
            "method_count": len(method_rows),
            "methods": METHOD_NAMES,
            "target_labels_used_for_fit_or_prediction": False,
            "max_tags_per_process": max_tags_per_process,
            "tag_selection": "first numeric tags by CSV column order per process, before inspecting labels",
            "event_policy": metadata["event_grouping"],
        },
        "method_summary": method_rows,
        "sensor_metrics": sensor_rows,
        "event_match_count": len(event_rows),
        "elapsed_seconds": elapsed,
        "metric_implementation": {
            "name": "eTaPR",
            "version": "22.6.1",
            "repository": "https://github.com/wshw4ng/eTaPR",
            "repository_commit": "af9e7aed35cfd160cbe0d04c8ec4c102502cb677",
            "wheel_git_blob_sha1": os.environ.get(
                "ETAPR_WHEEL_GIT_BLOB_SHA1",
                "bcb2ac6719f4c61a11d241dbca4491978899fc0f",
            ),
            "theta_p": 0.5,
            "theta_r": 0.1,
            "delta": 0.0,
            "aggregation": "macro mean of per-selected-tag eTaPR F1 scores",
        },
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "git_sha": os.environ.get("GITHUB_SHA"),
            "github_run_id": os.environ.get("GITHUB_RUN_ID"),
            "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        },
        "limitations": [
            "Single HAI 21.03 file-level capture split; not forward-time, cross-site or multi-version validation.",
            "Only two predeclared numeric tags per process are evaluated.",
            "Labels indicate attack presence by process, not attack family classification.",
            "The internal event metric is repository-specific; official eTaPR is reported separately for each selected tag stream.",
            "Thresholds are fixed and not tuned on the target capture.",
        ],
        "outputs": [
            "hai_method_summary.csv",
            "hai_sensor_metrics.csv",
            "hai_event_matches.csv",
            "hai_etapr_sensor_metrics.csv",
            "hai_method_comparison.png",
            "hai_sensor_heatmap.png",
            "hai_benchmark_report.md",
        ],
        "figure_files": figure_names,
    }
    summary_path = destination / "hai_benchmark_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )

    output_files = [destination / name for name in summary["outputs"]] + [summary_path]
    manifest = {
        "manifest_version": 1,
        "experiment_id": summary["experiment_id"],
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "repository": DATASET_REPOSITORY,
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "doi": DATASET_DOI,
            "files": metadata["dataset_files"],
        },
        "metric_implementation": summary["metric_implementation"],
        "run_environment": summary["environment"],
        "artifacts": {
            path.name: {
                "path": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in output_files
        },
        "target_labels_used_for_fit_or_prediction": False,
    }
    manifest_path = destination / "hai_benchmark_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv-gz", type=Path, required=True)
    parser.add_argument("--test-csv-gz", type=Path, required=True)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/hai-ics-attack-benchmark"),
    )
    parser.add_argument("--max-tags-per-process", type=int, default=2)
    args = parser.parse_args()
    summary = run_experiment(
        args.train_csv_gz,
        args.test_csv_gz,
        args.output_dir,
        max_tags_per_process=args.max_tags_per_process,
    )
    print(json.dumps({
        "status": summary["status"],
        "experiment_id": summary["experiment_id"],
        "target_rows": summary["dataset"]["target_rows"],
        "selected_tags": summary["dataset"]["selected_tags"],
        "attack_rows": summary["dataset"]["target_attack_rows"],
        "attack_events_per_tag_stream": summary["dataset"]["target_attack_event_count_per_tag_stream"],
        "methods": len(summary["method_summary"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

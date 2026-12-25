"""Reproducible all-pairs cross-device benchmark on the public PIADE dataset.

This experiment evaluates operational impairment (downtime/performance_loss),
not cyberattack detection. Source machines provide production-only references;
target labels are joined only after predictions.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.evaluation.cross_domain import run_cross_domain_online_evaluation
from iot_sensor_integrity.evaluation.piade import (
    PIADE_DOI,
    PIADE_RECORD_URL,
    prepare_piade_cross_device_frames,
)

DATASET_NAME = "Packaging Industry Anomaly DEtection (PIADE)"
DATASET_VERSION = "1.0.0"
DATASET_LICENSE = "CC-BY-4.0"
DATASET_CITATION = (
    "Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. "
    "(2022). Packaging Industry Anomaly DEtection (PIADE) Dataset "
    "[Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747"
)
DOMAIN = "industrial packaging process"
CHANNELS = ("pi", "po", "speed")
MIN_REFERENCE_SAMPLES = 30
DISABLED_THRESHOLD = 1.0e12
METRIC_FIELDS = (
    "accuracy", "precision", "recall", "f1", "false_positive_rate",
    "event_precision", "event_recall", "event_f1",
    "false_alarms_per_sensor_hour", "false_alarm_rate_per_normal_point",
    "mean_detection_delay_seconds",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def method_configs(min_reference_samples: int = MIN_REFERENCE_SAMPLES) -> dict[str, OnlineDetectorConfig]:
    """Return predeclared detector settings; target-label tuning is not performed."""
    return {
        "always_normal": OnlineDetectorConfig(
            min_reference_samples=min_reference_samples,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "robust_zscore_only": OnlineDetectorConfig(
            min_reference_samples=min_reference_samples,
            zscore_threshold=3.5,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "ewma_only": OnlineDetectorConfig(
            min_reference_samples=min_reference_samples,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=3.0,
            cusum_threshold=DISABLED_THRESHOLD,
            min_votes=1,
        ),
        "cusum_only": OnlineDetectorConfig(
            min_reference_samples=min_reference_samples,
            zscore_threshold=DISABLED_THRESHOLD,
            ewma_threshold=DISABLED_THRESHOLD,
            cusum_threshold=5.0,
            min_votes=1,
        ),
        "ensemble_2_of_3": OnlineDetectorConfig(
            min_reference_samples=min_reference_samples,
            zscore_threshold=3.5,
            ewma_threshold=3.0,
            cusum_threshold=5.0,
            min_votes=2,
        ),
    }


def ordered_device_pairs(devices: list[str]) -> list[tuple[str, str]]:
    normalized = sorted({str(item).strip() for item in devices})
    if len(normalized) < 2 or any(not item for item in normalized):
        raise ValueError("at least two non-empty device identifiers are required")
    return [(source, target) for source in normalized for target in normalized if source != target]


def validate_download_provenance(raw_path: Path) -> dict[str, Any]:
    """Require the downloader's official MD5 check and capture its SHA-256."""
    manifest_path = raw_path.with_name("piade_download_manifest.json")
    if not manifest_path.is_file():
        raise FileNotFoundError(
            "piade_download_manifest.json is required; download through iot-integrity piade-download"
        )
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if payload.get("doi") != PIADE_DOI or payload.get("license") != DATASET_LICENSE:
        raise ValueError("PIADE download manifest DOI/license does not match the pinned dataset")
    matching = [
        item for item in payload.get("files", [])
        if item.get("filename") == raw_path.name
    ]
    if len(matching) != 1 or matching[0].get("official_md5_verified") is not True:
        raise ValueError("the PIADE raw CSV must have a successful official MD5 verification")
    actual_sha256 = sha256_file(raw_path)
    if matching[0].get("sha256") != actual_sha256:
        raise ValueError("download manifest SHA-256 does not match the raw CSV")
    return {
        "manifest_path": str(manifest_path),
        "manifest_sha256": sha256_file(manifest_path),
        "retrieved_at_utc": payload.get("retrieved_at_utc"),
        "official_md5": matching[0].get("md5"),
        "sha256": actual_sha256,
        "size_bytes": raw_path.stat().st_size,
        "official_md5_verified": True,
    }


def device_profile(raw: pd.DataFrame) -> list[dict[str, Any]]:
    required = {
        "interval_start", "equipment_ID", "alarm", "type", "start", "end",
        "elapsed", *CHANNELS,
    }
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"PIADE raw data is missing columns: {sorted(missing)}")
    frame = raw.copy()
    frame["interval_start"] = pd.to_datetime(
        frame["interval_start"], format="mixed", utc=True, errors="coerce"
    )
    invalid_time = frame["interval_start"].isna()
    if invalid_time.any():
        samples = (
            raw.loc[invalid_time, "interval_start"]
            .astype(str)
            .value_counts()
            .head(10)
            .to_dict()
        )
        raise ValueError(
            f"PIADE interval_start contains {int(invalid_time.sum())} invalid timestamps; "
            f"sample values={samples}"
        )
    frame["equipment_ID"] = frame["equipment_ID"].astype(str).str.strip()
    frame["state_normalized"] = frame["type"].astype(str).str.strip().str.casefold()
    frame["alarm_normalized"] = frame["alarm"].fillna("").astype(str).str.strip()
    rows: list[dict[str, Any]] = []
    for device_id, group in frame.groupby("equipment_ID", sort=True):
        states = group["state_normalized"].value_counts().to_dict()
        positive_rows = int(group["state_normalized"].isin(
            ("downtime", "performance_loss")
        ).sum())
        rows.append({
            "device_id": str(device_id),
            "row_count": int(len(group)),
            "start_utc": group["interval_start"].min().isoformat(),
            "end_utc": group["interval_start"].max().isoformat(),
            "production_rows": int(states.get("production", 0)),
            "downtime_rows": int(states.get("downtime", 0)),
            "performance_loss_rows": int(states.get("performance_loss", 0)),
            "idle_rows": int(states.get("idle", 0)),
            "scheduled_downtime_rows": int(states.get("scheduled_downtime", 0)),
            "operational_impairment_rows": positive_rows,
            "operational_impairment_rate": positive_rows / len(group) if len(group) else 0.0,
            "non_empty_alarm_rows": int(group["alarm_normalized"].ne("").sum()),
            "unique_alarm_codes": int(group.loc[
                group["alarm_normalized"].ne(""), "alarm_normalized"
            ].nunique()),
            "missing_pi": int(pd.to_numeric(group["pi"], errors="coerce").isna().sum()),
            "missing_po": int(pd.to_numeric(group["po"], errors="coerce").isna().sum()),
            "missing_speed": int(pd.to_numeric(group["speed"], errors="coerce").isna().sum()),
            "state_distribution_json": json.dumps(states, sort_keys=True),
        })
    return rows


def evaluate_pair(
    raw: pd.DataFrame,
    *,
    source_device: str,
    target_device: str,
    configs: dict[str, OnlineDetectorConfig],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    source, target, truth, mapping, meta = prepare_piade_cross_device_frames(
        raw,
        source_device_id=source_device,
        target_device_id=target_device,
        channels=CHANNELS,
        healthy_states=("production",),
        impairment_states=("downtime", "performance_loss"),
        min_reference_samples=configs["ensemble_2_of_3"].min_reference_samples,
    )
    pair_rows: list[dict[str, Any]] = []
    channel_rows: list[dict[str, Any]] = []
    for method_name, config in configs.items():
        report = run_cross_domain_online_evaluation(
            source,
            target,
            truth,
            source_dataset_id=f"piade-{DATASET_VERSION}",
            target_dataset_id=f"piade-{DATASET_VERSION}",
            source_domain=DOMAIN,
            target_domain=DOMAIN,
            source_device_id=source_device,
            target_device_id=target_device,
            source_license=DATASET_LICENSE,
            target_license=DATASET_LICENSE,
            source_citation=DATASET_CITATION,
            target_citation=DATASET_CITATION,
            sensor_mapping=mapping,
            config=config,
            tolerance_seconds=0.0,
            merge_gap_seconds=0.0,
        )
        if report.get("ground_truth_used_for_fit_or_prediction") is not False:
            raise AssertionError("target labels must never be used for detector fitting or prediction")

        point = report["point_metrics"]
        event = report["event_metrics"]
        detected_events = int(event["detected_events"])
        if method_name == "always_normal" and report["target"]["predicted_positive_count"] != 0:
            raise AssertionError("the always-normal control produced positive predictions")
        pair_rows.append({
            "source_device": source_device,
            "target_device": target_device,
            "method": method_name,
            "source_reference_rows": int(report["source"]["reference_rows"]),
            "target_measurement_rows": int(report["target"]["row_count"]),
            "target_scored_rows": int(report["target"]["scored_count"]),
            "target_unscored_rows": int(report["target"]["unscored_count"]),
            "target_positive_rows": int(report["target"]["positive_ground_truth_count"]),
            "target_predicted_positive_rows": int(report["target"]["predicted_positive_count"]),
            "target_base_interval_rows": int(meta["target_raw_rows"]),
            "target_base_positive_intervals": int(meta["target_positive_rows"]),
            "target_base_operational_events": int(meta["target_event_count"]),
            "target_continuous_segments": int(meta["continuous_segment_count"]),
            "tp": int(point["tp"]),
            "tn": int(point["tn"]),
            "fp": int(point["fp"]),
            "fn": int(point["fn"]),
            "accuracy": float(point["accuracy"]),
            "precision": float(point["precision"]),
            "recall": float(point["recall"]),
            "f1": float(point["f1"]),
            "false_positive_rate": float(point["false_positive_rate"]),
            "event_count_sensor_channel": int(event["event_count"]),
            "predicted_event_count_sensor_channel": int(event["predicted_event_count"]),
            "detected_events_sensor_channel": detected_events,
            "missed_events_sensor_channel": int(event["missed_events"]),
            "false_alarm_events_sensor_channel": int(event["false_alarm_events"]),
            "event_precision": float(event["event_precision"]),
            "event_recall": float(event["event_recall"]),
            "event_f1": float(event["event_f1"]),
            "false_alarms_per_sensor_hour": float(event["false_alarms_per_sensor_hour"]),
            "false_alarm_rate_per_normal_point": float(event["false_alarm_rate_per_normal_point"]),
            "mean_detection_delay_seconds": (
                float(event["mean_detection_delay_seconds"]) if detected_events else None
            ),
            "normal_observation_sensor_hours": float(event["normal_observation_sensor_hours"]),
            "prediction_sha256": report["prediction_sha256"],
            "ground_truth_used_for_fit_or_prediction": False,
            "label_semantics": "operational impairment, not cybersecurity attack",
            "detector_config_json": json.dumps({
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
            channel_point = sensor_report["point_metrics"]
            channel_rows.append({
                "source_device": source_device,
                "target_device": target_device,
                "method": method_name,
                "target_sensor_id": sensor_id,
                "channel": sensor_id.rsplit(".", 1)[-1],
                "source_reference_sensor_id": sensor_report["source_reference_sensor_id"],
                "source_reference_count": int(sensor_report["source_reference_count"]),
                "target_row_count": int(sensor_report["target_row_count"]),
                "target_scored_count": int(sensor_report["scored_count"]),
                "tp": int(channel_point["tp"]),
                "tn": int(channel_point["tn"]),
                "fp": int(channel_point["fp"]),
                "fn": int(channel_point["fn"]),
                "precision": float(channel_point["precision"]),
                "recall": float(channel_point["recall"]),
                "f1": float(channel_point["f1"]),
                "false_positive_rate": float(channel_point["false_positive_rate"]),
            })
    return pair_rows, channel_rows, meta


def _mean_sd(values: list[float]) -> tuple[float | None, float | None]:
    finite = [float(item) for item in values if math.isfinite(float(item))]
    if not finite:
        return None, None
    return statistics.mean(finite), (statistics.stdev(finite) if len(finite) > 1 else 0.0)


def summarize_methods(pair_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for method in sorted({str(row["method"]) for row in pair_rows}):
        rows = [row for row in pair_rows if row["method"] == method]
        summary: dict[str, Any] = {
            "method": method,
            "pair_count": len(rows),
            "target_device_count": len({row["target_device"] for row in rows}),
            "source_device_count": len({row["source_device"] for row in rows}),
        }
        for field in METRIC_FIELDS:
            values = [
                float(row[field]) for row in rows
                if row.get(field) is not None and math.isfinite(float(row[field]))
            ]
            mean, sd = _mean_sd(values)
            summary[f"{field}_mean"] = mean
            summary[f"{field}_sd_across_directed_pairs"] = sd
            summary[f"{field}_median"] = statistics.median(values) if values else None
            summary[f"{field}_min"] = min(values) if values else None
            summary[f"{field}_max"] = max(values) if values else None
            summary[f"{field}_n"] = len(values)
        summaries.append(summary)
    return summaries


def summarize_by_target(pair_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    keys = sorted({(str(row["method"]), str(row["target_device"])) for row in pair_rows})
    for method, target in keys:
        rows = [row for row in pair_rows if row["method"] == method and row["target_device"] == target]
        item: dict[str, Any] = {
            "method": method,
            "target_device": target,
            "source_calibration_devices": len({row["source_device"] for row in rows}),
        }
        for field in METRIC_FIELDS:
            values = [
                float(row[field]) for row in rows
                if row.get(field) is not None and math.isfinite(float(row[field]))
            ]
            mean, sd = _mean_sd(values)
            item[f"{field}_mean"] = mean
            item[f"{field}_sd_across_sources"] = sd
        summaries.append(item)
    return summaries


def summarize_channels(channel_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    keys = sorted({(str(row["method"]), str(row["channel"])) for row in channel_rows})
    for method, channel in keys:
        rows = [row for row in channel_rows if row["method"] == method and row["channel"] == channel]
        item: dict[str, Any] = {"method": method, "channel": channel, "pair_channel_count": len(rows)}
        for field in ("precision", "recall", "f1", "false_positive_rate"):
            values = [float(row[field]) for row in rows]
            mean, sd = _mean_sd(values)
            item[f"{field}_mean"] = mean
            item[f"{field}_sd"] = sd
        summaries.append(item)
    return summaries


def _fmt(mean: Any, sd: Any, digits: int = 3) -> str:
    if mean is None:
        return "—"
    if sd is None:
        return f"{float(mean):.{digits}f}"
    return f"{float(mean):.{digits}f} ± {float(sd):.{digits}f}"


def render_report(
    raw_path: Path,
    raw_sha256: str,
    raw_rows: int,
    device_rows: list[dict[str, Any]],
    method_rows: list[dict[str, Any]],
    pair_count: int,
    elapsed_seconds: float,
) -> str:
    devices = [str(row["device_id"]) for row in device_rows]
    lines = [
        "# PIADE Public Cross-Device Benchmark",
        "",
        "**Research scope:** online detection of operational impairment across unseen industrial packaging machines.",
        "",
        "## Dataset and provenance",
        "",
        f"- Dataset: {DATASET_NAME}, version {DATASET_VERSION}.",
        f"- DOI: https://doi.org/{PIADE_DOI}",
        f"- License: {DATASET_LICENSE} (attribution required).",
        f"- Raw file: {raw_path.name}; rows: {raw_rows:,}; SHA-256: {raw_sha256}.",
        f"- Equipment IDs: {', '.join(devices)} ({len(devices)} machines).",
        f"- Directed source-to-target device pairs: {pair_count}.",
        f"- Sensor streams: {', '.join(CHANNELS)} (evaluated separately).",
        "",
        "## Label policy and protocol",
        "",
        "- Source calibration uses only production intervals from the source machine.",
        "- Target positive labels are downtime and performance_loss.",
        "- idle and scheduled_downtime are excluded from positive labels and remain negative.",
        "- This is an operational impairment task. It is not a cybersecurity attack dataset and does not provide cyberattack ground truth.",
        "- Target labels are withheld from fitting and prediction and are joined only after all predictions are complete.",
        "- Each of the 5 machines is used as target against each of the other 4 source machines (20 ordered transfer pairs).",
        "- Three sensor channels are scored independently; event metrics are reported at sensor-channel event level.",
        "- Thresholds are fixed a priori from repository defaults; no target-label tuning is performed.",
        "- The 20 ordered pairs reuse the same five machines and are not independent replicates. Pairwise mean/SD are descriptive, not inferential confidence intervals.",
        "",
        "## Detector configurations",
        "",
        "| Method | Configuration |",
        "|---|---|",
        "| always_normal | Control; all detector thresholds disabled (1e12) |",
        "| robust_zscore_only | Robust Z-score threshold 3.5 |",
        "| ewma_only | EWMA threshold 3.0; alpha 0.2 |",
        "| cusum_only | CUSUM threshold 5.0; drift 0.5 |",
        "| ensemble_2_of_3 | Robust Z-score 3.5, EWMA 3.0, CUSUM 5.0; at least 2 votes |",
        "",
        "## Aggregate results",
        "",
        "| Method | Point F1 | Event F1 | Event recall | Event precision | False alarms / sensor-hour | FPR |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in method_rows:
        lines.append(
            f"| {row['method']} "
            f"| {_fmt(row.get('f1_mean'), row.get('f1_sd_across_directed_pairs'))} "
            f"| {_fmt(row.get('event_f1_mean'), row.get('event_f1_sd_across_directed_pairs'))} "
            f"| {_fmt(row.get('event_recall_mean'), row.get('event_recall_sd_across_directed_pairs'))} "
            f"| {_fmt(row.get('event_precision_mean'), row.get('event_precision_sd_across_directed_pairs'))} "
            f"| {_fmt(row.get('false_alarms_per_sensor_hour_mean'), row.get('false_alarms_per_sensor_hour_sd_across_directed_pairs'))} "
            f"| {_fmt(row.get('false_positive_rate_mean'), row.get('false_positive_rate_sd_across_directed_pairs'))} |"
        )
    lines.extend([
        "",
        "The table reports mean ± sample standard deviation over directed device pairs. The standard deviation describes pairwise variability and must not be interpreted as a confidence interval because devices are reused across pairs.",
        "",
        "## Device coverage",
        "",
        "| Device | Raw intervals | Production | Downtime | Performance loss | Idle | Scheduled downtime | Impairment rate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in device_rows:
        lines.append(
            f"| {row['device_id']} | {row['row_count']:,} | {row['production_rows']:,} "
            f"| {row['downtime_rows']:,} | {row['performance_loss_rows']:,} "
            f"| {row['idle_rows']:,} | {row['scheduled_downtime_rows']:,} "
            f"| {row['operational_impairment_rate']:.3%} |"
        )
    lines.extend([
        "",
        "## Reproducibility",
        "",
        f"- Runtime: {elapsed_seconds:.2f} seconds.",
        "- The raw PIADE file is downloaded using the repository downloader, which checks the official Zenodo MD5 and records a local SHA-256.",
        "- Pairwise results, device profiles, channel metrics, configuration, and output hashes are included alongside this report.",
        "- The full experiment can be rerun with the command documented in docs/research/PIADE_PUBLIC_BENCHMARK_METHODS.md.",
        "",
        "## Interpretation limits",
        "",
        "- PIADE records packaging-process intervals and operational states. Its labels cannot support claims of malicious sensor tampering, replay, false-data injection, DoS, or other cybersecurity attacks.",
        "- Source calibration uses healthy production records from a different machine; this is cross-device transfer, not a future-time holdout.",
        "- The channels are treated as separate scalar streams; cross-channel joint modelling is not evaluated here.",
        "- The default detector thresholds are not optimized on PIADE; results quantify the transfer behavior of the frozen configuration.",
        "- Operational events are contiguous positive intervals with the same impairment state and no more than 60 seconds between the previous interval end and next interval start. A non-positive interval, impairment-state change, or larger gap ends an event; alarm-code changes alone do not split an episode.",
        "- Event-level observations are counted per sensor channel because the same machine interval is represented in three channel streams.",
        "- Both ground-truth events and predicted alarm episodes are scoped to contiguous capture segments; segments are separated when the next interval starts more than 60 seconds after the previous interval ends.",
        "- These are benchmark results on one public dataset and are not proof of field or production performance.",
        "",
        "## Dataset citation",
        "",
        DATASET_CITATION,
        "",
        "Dataset record: https://zenodo.org/records/7071747",
        "",
    ])
    return "\n".join(lines)


def write_figures(
    output_dir: Path,
    method_rows: list[dict[str, Any]],
    pair_rows: list[dict[str, Any]],
    devices: list[str],
) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    method_order = [
        "always_normal", "robust_zscore_only", "ewma_only", "cusum_only", "ensemble_2_of_3"
    ]
    indexed = {str(row["method"]): row for row in method_rows}
    labels = [name.replace("_", "\n") for name in method_order]
    event_means = [float(indexed[name]["event_f1_mean"] or 0.0) for name in method_order]
    event_sd = [float(indexed[name]["event_f1_sd_across_directed_pairs"] or 0.0) for name in method_order]
    point_means = [float(indexed[name]["f1_mean"] or 0.0) for name in method_order]
    point_sd = [float(indexed[name]["f1_sd_across_directed_pairs"] or 0.0) for name in method_order]

    figure, axes = plt.subplots(1, 2, figsize=(12, 4.8), constrained_layout=True)
    axes[0].bar(range(len(labels)), event_means, yerr=event_sd, capsize=3)
    axes[0].set_xticks(range(len(labels)), labels)
    axes[0].set_ylim(0, 1)
    axes[0].set_ylabel("Event-level F1")
    axes[0].set_title("Operational-event detection")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(range(len(labels)), point_means, yerr=point_sd, capsize=3)
    axes[1].set_xticks(range(len(labels)), labels)
    axes[1].set_ylim(0, 1)
    axes[1].set_ylabel("Point-level F1")
    axes[1].set_title("Interval-level detection")
    axes[1].grid(axis="y", alpha=0.25)
    comparison_path = output_dir / "piade_method_comparison.png"
    figure.savefig(comparison_path, dpi=300, bbox_inches="tight")
    plt.close(figure)

    ensemble = [row for row in pair_rows if row["method"] == "ensemble_2_of_3"]
    matrix = np.full((len(devices), len(devices)), np.nan, dtype=float)
    index = {device: position for position, device in enumerate(devices)}
    for row in ensemble:
        matrix[index[str(row["target_device"])], index[str(row["source_device"])]] = float(row["event_f1"])
    figure, axis = plt.subplots(figsize=(6.8, 5.8), constrained_layout=True)
    image = axis.imshow(matrix, vmin=0.0, vmax=1.0, aspect="auto")
    axis.set_xticks(range(len(devices)), devices)
    axis.set_yticks(range(len(devices)), devices)
    axis.set_xlabel("Source calibration device")
    axis.set_ylabel("Target evaluation device")
    axis.set_title("Ensemble event F1 across directed device transfers")
    for row_index in range(len(devices)):
        for column_index in range(len(devices)):
            if np.isfinite(matrix[row_index, column_index]):
                axis.text(column_index, row_index, f"{matrix[row_index, column_index]:.2f}",
                          ha="center", va="center")
            else:
                axis.text(column_index, row_index, "—", ha="center", va="center")
    figure.colorbar(image, ax=axis, label="Event F1")
    heatmap_path = output_dir / "piade_ensemble_pairwise_heatmap.png"
    figure.savefig(heatmap_path, dpi=300, bbox_inches="tight")
    plt.close(figure)
    return [comparison_path.name, heatmap_path.name]


def run_experiment(raw_csv: Path, output_dir: Path) -> dict[str, Any]:
    started = time.perf_counter()
    raw_path = raw_csv.expanduser().resolve()
    destination = output_dir.expanduser().resolve()
    if not raw_path.is_file() or raw_path.name != "raw_data.csv":
        raise FileNotFoundError("provide the official PIADE raw_data.csv file")
    destination.mkdir(parents=True, exist_ok=True)
    provenance = validate_download_provenance(raw_path)
    raw = pd.read_csv(raw_path)
    if len(raw) < 1:
        raise ValueError("PIADE raw CSV contains no observations")
    devices = sorted(raw["equipment_ID"].astype(str).str.strip().unique().tolist())
    if len(devices) != 5:
        raise ValueError(f"PIADE v1.0 is expected to contain five machines; found {len(devices)}")
    pairs = ordered_device_pairs(devices)
    if len(pairs) != 20:
        raise AssertionError("all-pairs protocol must contain 20 directed transfers")

    profiles = device_profile(raw)
    configs = method_configs()
    pair_rows: list[dict[str, Any]] = []
    channel_rows: list[dict[str, Any]] = []
    pair_metadata: list[dict[str, Any]] = []
    for pair_index, (source_device, target_device) in enumerate(pairs, start=1):
        current_pair_rows, current_channel_rows, metadata = evaluate_pair(
            raw, source_device=source_device, target_device=target_device, configs=configs
        )
        pair_rows.extend(current_pair_rows)
        channel_rows.extend(current_channel_rows)
        pair_metadata.append({
            "source_device": source_device,
            "target_device": target_device,
            "source_raw_rows": int(metadata["source_raw_rows"]),
            "target_raw_rows": int(metadata["target_raw_rows"]),
            "source_reference_rows": int(metadata["source_reference_rows"]),
            "target_measurement_rows": int(metadata["target_measurement_rows"]),
            "target_positive_rows": int(metadata["target_positive_rows"]),
            "target_event_count": int(metadata["target_event_count"]),
            "target_continuous_segment_count": int(metadata["continuous_segment_count"]),
        })
        print(
            f"[{pair_index:02d}/{len(pairs):02d}] {source_device} -> {target_device}: "
            f"{len(current_pair_rows)} detector profiles complete",
            flush=True,
        )

    expected_pair_rows = len(pairs) * len(configs)
    if len(pair_rows) != expected_pair_rows:
        raise AssertionError(f"expected {expected_pair_rows} pair/method rows, got {len(pair_rows)}")
    if len(channel_rows) != expected_pair_rows * len(CHANNELS):
        raise AssertionError("channel-level result coverage is incomplete")
    if any(row["ground_truth_used_for_fit_or_prediction"] for row in pair_rows):
        raise AssertionError("target label leakage was detected")
    method_rows = summarize_methods(pair_rows)
    target_rows = summarize_by_target(pair_rows)
    channel_summaries = summarize_channels(channel_rows)
    raw_sha256 = provenance["sha256"]
    elapsed = time.perf_counter() - started

    pair_frame = pd.DataFrame(pair_rows)
    pair_frame.to_csv(destination / "piade_pairwise_metrics.csv", index=False)
    pd.DataFrame(channel_rows).to_csv(destination / "piade_channel_metrics.csv", index=False)
    pd.DataFrame(method_rows).to_csv(destination / "piade_method_summary.csv", index=False)
    pd.DataFrame(target_rows).to_csv(destination / "piade_target_device_summary.csv", index=False)
    pd.DataFrame(channel_summaries).to_csv(destination / "piade_channel_summary.csv", index=False)
    pd.DataFrame(profiles).to_csv(destination / "piade_device_profile.csv", index=False)

    figure_names = write_figures(destination, method_rows, pair_rows, devices)
    report_text = render_report(
        raw_path, raw_sha256, len(raw), profiles, method_rows, len(pairs), elapsed
    )
    (destination / "piade_benchmark_report.md").write_text(report_text, encoding="utf-8")

    summary = {
        "experiment_id": "piade-all-directed-cross-device-v1.0",
        "status": "completed",
        "dataset": {
            "name": DATASET_NAME,
            "version": DATASET_VERSION,
            "doi": PIADE_DOI,
            "record_url": PIADE_RECORD_URL,
            "license": DATASET_LICENSE,
            "citation": DATASET_CITATION,
            "raw_filename": raw_path.name,
            "raw_rows": int(len(raw)),
            "raw_sha256": raw_sha256,
            "raw_size_bytes": provenance["size_bytes"],
            "official_md5_verified": provenance["official_md5_verified"],
            "official_md5": provenance["official_md5"],
            "retrieved_at_utc": provenance["retrieved_at_utc"],
            "device_ids": devices,
            "device_count": len(devices),
            "state_counts": {
                str(key): int(value)
                for key, value in raw["type"].astype(str).str.strip().str.casefold().value_counts().sort_index().items()
            },
            "distinct_alarm_codes": int(
                raw["alarm"].fillna("").astype(str).str.strip().replace("", np.nan).nunique()
            ),
        },
        "protocol": {
            "type": "all ordered cross-device source-to-target transfers",
            "ordered_pair_count": len(pairs),
            "pairs": [list(pair) for pair in pairs],
            "channels": list(CHANNELS),
            "healthy_reference_states": ["production"],
            "positive_operational_states": ["downtime", "performance_loss"],
            "excluded_states": ["idle", "scheduled_downtime"],
            "label_semantics": "operational impairment, not cybersecurity attack",
            "target_labels_used_for_fit_or_prediction": False,
            "target_threshold_tuning": False,
            "event_unit": "sensor-channel operational event",
            "threshold_selection": "predeclared repository defaults; no PIADE target-label tuning",
        },
        "detectors": {
            name: {
                "min_reference_samples": config.min_reference_samples,
                "zscore_threshold": config.zscore_threshold,
                "ewma_alpha": config.ewma_alpha,
                "ewma_threshold": config.ewma_threshold,
                "cusum_drift": config.cusum_drift,
                "cusum_threshold": config.cusum_threshold,
                "min_votes": config.min_votes,
            }
            for name, config in configs.items()
        },
        "pair_method_evaluations": len(pair_rows),
        "channel_pair_method_evaluations": len(channel_rows),
        "device_profiles": profiles,
        "pair_metadata": pair_metadata,
        "method_summary": method_rows,
        "target_device_summary": target_rows,
        "channel_summary": channel_summaries,
        "elapsed_seconds": elapsed,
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
            "PIADE ground truth describes operational downtime/performance loss, not malicious cyberattacks.",
            "The 20 ordered transfer pairs reuse five devices and are statistically dependent; pair SDs are descriptive only.",
            "Source calibration uses healthy production records from a different machine; this is cross-device transfer, not a future-time holdout.",
            "Each channel is evaluated as an independent scalar stream; cross-channel joint modelling is not evaluated here.",
            "The experiment evaluates one public industrial dataset and cannot establish field or production performance.",
        ],
        "outputs": [
            "piade_pairwise_metrics.csv",
            "piade_channel_metrics.csv",
            "piade_method_summary.csv",
            "piade_target_device_summary.csv",
            "piade_channel_summary.csv",
            "piade_device_profile.csv",
            "piade_method_comparison.png",
            "piade_ensemble_pairwise_heatmap.png",
            "piade_benchmark_report.md",
        ],
        "figure_files": figure_names,
    }
    summary_path = destination / "piade_benchmark_summary.json"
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
            **provenance,
            "doi": PIADE_DOI,
            "license": DATASET_LICENSE,
        },
        "run_environment": summary["environment"],
        "configuration": {
            "pairs": len(pairs),
            "methods": list(configs),
            "channels": list(CHANNELS),
            "min_reference_samples": MIN_REFERENCE_SAMPLES,
        },
        "artifacts": {
            path.name: {
                "path": path.name,
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in output_files
        },
        "ground_truth_policy": "operational labels used only after predictions; no cyberattack labels",
    }
    manifest_path = destination / "piade_benchmark_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-csv", type=Path, required=True)
    parser.add_argument(
        "--output-dir", type=Path, default=Path("artifacts/piade-public-benchmark")
    )
    args = parser.parse_args()
    summary = run_experiment(args.raw_csv, args.output_dir)
    print(json.dumps({
        "status": summary["status"],
        "experiment_id": summary["experiment_id"],
        "raw_rows": summary["dataset"]["raw_rows"],
        "device_count": summary["dataset"]["device_count"],
        "ordered_pair_count": summary["protocol"]["ordered_pair_count"],
        "pair_method_evaluations": summary["pair_method_evaluations"],
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

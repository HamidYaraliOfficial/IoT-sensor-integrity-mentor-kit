"""Normal-only BATADAL anomaly benchmark with official event-window scoring."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

from eTaPR_pkg import etapr
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics

MIRROR_REPOSITORY = "SYChen123/Baseline-outlier-detection-algorithms-on-BATADAL-dataset"
MIRROR_COMMIT = "f3cc2dcd519af5015f4e2bf58091bd26cfeddf6f"
TRAIN_FILENAME = "dataset03.csv"
TEST_FILENAME = "test_dataset.csv"
TRAIN_GIT_BLOB_SHA1 = "7e337dfda4266b34982f39be535a0d58da14724f"
TEST_GIT_BLOB_SHA1 = "29abe5b39d708aa75716c6bef50c67e04ab07ec2"
TRAIN_SIZE_BYTES = 2_931_627
TEST_SIZE_BYTES = 519_311
RANDOM_STATE = 20261225
CALIBRATION_FPRS = (0.0025, 0.005, 0.01, 0.02, 0.05)
EVENT_FAE_BUDGETS = (0.01, 0.025, 0.05, 0.1, 0.2, 0.5)
EVENT_DUTY_CAP = 0.25

ATTACK_WINDOWS = (
    {"attack_id": 8, "start": "2017-01-16 09:00", "end": "2017-01-19 06:00", "duration_hours": 70},
    {"attack_id": 9, "start": "2017-01-30 08:00", "end": "2017-02-02 00:00", "duration_hours": 65},
    {"attack_id": 10, "start": "2017-02-09 03:00", "end": "2017-02-10 09:00", "duration_hours": 31},
    {"attack_id": 11, "start": "2017-02-12 01:00", "end": "2017-02-13 07:00", "duration_hours": 31},
    {"attack_id": 12, "start": "2017-02-24 05:00", "end": "2017-02-28 08:00", "duration_hours": 100},
    {"attack_id": 13, "start": "2017-03-10 14:00", "end": "2017-03-13 21:00", "duration_hours": 80},
    {"attack_id": 14, "start": "2017-03-25 20:00", "end": "2017-03-27 01:00", "duration_hours": 30},
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_blob_sha1(path: Path) -> str:
    payload = path.read_bytes()
    return hashlib.sha1(f"blob {len(payload)}\0".encode("ascii") + payload).hexdigest()


def parse_batadal_timestamps(values: pd.Series, context: str) -> pd.Series:
    parsed = pd.to_datetime(values.astype(str), format="%d/%m/%y %H", errors="raise")
    if parsed.isna().any():
        raise ValueError(f"{context} contains missing timestamps")
    return parsed


def reconstruct_official_attack_labels(
    timestamps: pd.Series,
) -> tuple[np.ndarray, list[str | None]]:
    """Reconstruct labels and event IDs from the official BATADAL event table."""
    times = pd.to_datetime(timestamps)
    labels = np.zeros(len(times), dtype=np.int8)
    event_ids: list[str | None] = [None] * len(times)
    for window in ATTACK_WINDOWS:
        start = pd.Timestamp(window["start"])
        end = pd.Timestamp(window["end"])
        mask = (times >= start) & (times <= end)
        indices = np.flatnonzero(mask.to_numpy())
        expected = int(window["duration_hours"])
        if len(indices) != expected:
            raise ValueError(
                f"attack {window['attack_id']} expected {expected} hourly rows, found {len(indices)}"
            )
        if np.any(labels[indices]):
            raise ValueError("official BATADAL attack windows overlap")
        labels[indices] = 1
        for index in indices:
            event_ids[index] = f"BATADAL-{window['attack_id']:02d}"
    return labels, event_ids


def batadal_official_scores(
    timestamps: pd.Series, labels: np.ndarray, predictions: np.ndarray
) -> dict[str, Any]:
    """Compute published S_TTD, S_CM and equal-weight combined BATADAL score."""
    point = point_metrics(labels, predictions)
    specificity = (
        point["tn"] / (point["tn"] + point["fp"])
        if point["tn"] + point["fp"] else 0.0
    )
    s_cm = (float(point["recall"]) + specificity) / 2.0
    times = pd.to_datetime(timestamps, utc=True)
    delays: list[dict[str, Any]] = []
    normalized: list[float] = []
    for window in ATTACK_WINDOWS:
        start = pd.Timestamp(window["start"], tz="UTC")
        end = pd.Timestamp(window["end"], tz="UTC")
        duration = int(window["duration_hours"])
        indices = np.flatnonzero(((times >= start) & (times <= end)).to_numpy())
        hits = indices[predictions[indices] == 1]
        if hits.size:
            delay = int((times.iloc[int(hits[0])] - start).total_seconds() // 3600)
            detected = True
        else:
            delay = duration
            detected = False
        normalized_delay = min(delay, duration) / duration
        normalized.append(normalized_delay)
        delays.append({
            "attack_id": int(window["attack_id"]),
            "duration_hours": duration,
            "detected": detected,
            "time_to_detection_hours": delay,
            "normalized_delay": normalized_delay,
        })
    s_ttd = 1.0 - float(np.mean(normalized))
    return {
        "s_ttd": s_ttd,
        "s_cm": s_cm,
        "batadal_score": 0.5 * s_ttd + 0.5 * s_cm,
        "specificity": specificity,
        "attack_time_to_detection": delays,
    }


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    if not rows and fieldnames is None:
        raise ValueError(f"cannot write empty table without a schema: {path.name}")
    columns = fieldnames or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _build_scores(
    fit: np.ndarray, calibration: np.ndarray, target: np.ndarray
) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    forest = IsolationForest(
        n_estimators=300,
        max_samples="auto",
        contamination="auto",
        max_features=1.0,
        n_jobs=2,
        random_state=RANDOM_STATE,
    ).fit(fit)
    scores_if = (-forest.score_samples(calibration), -forest.score_samples(target))

    covariance = LedoitWolf(assume_centered=False).fit(fit)
    scores_maha = (covariance.mahalanobis(calibration), covariance.mahalanobis(target))

    pca = PCA(n_components=0.95, svd_solver="full").fit(fit)
    cal_reconstruction = pca.inverse_transform(pca.transform(calibration))
    test_reconstruction = pca.inverse_transform(pca.transform(target))
    cal_error = np.mean(np.square(calibration - cal_reconstruction), axis=1)
    test_error = np.mean(np.square(target - test_reconstruction), axis=1)
    scores_pca = (cal_error, test_error)
    return {
        "isolation_forest": scores_if,
        "mahalanobis": scores_maha,
        "pca_reconstruction": scores_pca,
    }


def _alarm_event_count(predictions: np.ndarray) -> int:
    """Count contiguous positive runs on the hourly BATADAL sampling grid."""
    values = np.asarray(predictions, dtype=np.int8)
    if values.ndim != 1 or not np.isin(values, [0, 1]).all():
        raise ValueError("alarm predictions must be a one-dimensional binary array")
    starts = values.astype(bool) & ~np.r_[False, values[:-1].astype(bool)]
    return int(starts.sum())


def _calibrate_event_fae_threshold(
    calibration_scores: np.ndarray,
    *,
    target_fae_per_hour: float,
    duty_cap: float = EVENT_DUTY_CAP,
) -> dict[str, float | int]:
    """Choose the lowest score threshold satisfying A1 event-rate and duty budgets.

    Each BATADAL sample represents one hour. Consecutive positive samples form
    one alarm event; isolated positives form one-hour events. No attack/test
    labels are accepted by this calibration function.
    """
    scores = np.asarray(calibration_scores, dtype=float)
    if scores.ndim != 1 or scores.size == 0 or not np.isfinite(scores).all():
        raise ValueError("calibration scores must be a non-empty finite vector")
    if not np.isfinite(target_fae_per_hour) or target_fae_per_hour <= 0:
        raise ValueError("target FAE budget must be positive and finite")
    if not np.isfinite(duty_cap) or not 0 < duty_cap <= 1:
        raise ValueError("duty cap must be in (0, 1]")

    # The A1 calibration split is sampled hourly. Its row count is therefore
    # the exposure in hours; the selected threshold uses only score values.
    exposure_hours = float(scores.size)
    for threshold in np.unique(scores):
        alarms = (scores >= threshold).astype(np.int8)
        event_count = _alarm_event_count(alarms)
        fae = event_count / exposure_hours
        duty = float(alarms.mean())
        if fae <= target_fae_per_hour and duty <= duty_cap:
            return {
                "threshold": float(threshold),
                "calibration_alarm_events": event_count,
                "calibration_exposure_hours": int(exposure_hours),
                "calibration_fae_per_hour": float(fae),
                "calibration_duty_fraction": duty,
                "target_fae_budget_per_hour": float(target_fae_per_hour),
                "duty_cap": float(duty_cap),
                "threshold_policy": "lowest_threshold_meeting_A1_FAE_and_duty_cap",
                "threshold_comparison_operator": ">=",
                "eventization": "contiguous_positive_hourly_samples; no dilation; min_length=1h; cooldown=0h",
            }

    # The maximum score yields zero positive alarms; retain an explicit
    # fallback for degenerate numeric implementations.
    threshold = float(np.nextafter(np.max(scores), np.inf))
    return {
        "threshold": threshold,
        "calibration_alarm_events": 0,
        "calibration_exposure_hours": int(exposure_hours),
        "calibration_fae_per_hour": 0.0,
        "calibration_duty_fraction": 0.0,
        "target_fae_budget_per_hour": float(target_fae_per_hour),
        "duty_cap": float(duty_cap),
        "threshold_policy": "zero_alarm_fallback_if_no_candidate_meets_A1_budgets",
        "threshold_comparison_operator": ">=",
        "eventization": "contiguous_positive_hourly_samples; no dilation; min_length=1h; cooldown=0h",
    }


def run_experiment(
    train_path: Path,
    test_path: Path,
    output_dir: Path,
    *,
    calibration_fprs: tuple[float, ...] = CALIBRATION_FPRS,
    event_fae_budgets: tuple[float, ...] = EVENT_FAE_BUDGETS,
    duty_cap: float = EVENT_DUTY_CAP,
) -> dict[str, Any]:
    started = time.perf_counter()
    train_path = train_path.expanduser().resolve()
    test_path = test_path.expanduser().resolve()
    if not train_path.is_file() or not test_path.is_file():
        raise FileNotFoundError("BATADAL source and test CSV files are required")
    if tuple(sorted(set(calibration_fprs))) != calibration_fprs or any(
        not 0.0 < value < 0.2 for value in calibration_fprs
    ):
        raise ValueError("calibration FPRs must be unique, ascending values in (0, 0.2)")
    if tuple(sorted(set(event_fae_budgets))) != event_fae_budgets or any(
        not 0.0 < value < 1.0 for value in event_fae_budgets
    ):
        raise ValueError("event FAE budgets must be unique, ascending values in (0, 1)")
    if not np.isfinite(duty_cap) or not 0.0 < duty_cap <= 1.0:
        raise ValueError("duty_cap must be finite and in (0, 1]")

    train = pd.read_csv(train_path)
    test = pd.read_csv(test_path)
    for frame, filename in ((train, TRAIN_FILENAME), (test, TEST_FILENAME)):
        if "DATETIME" not in frame or "ATT_FLAG" not in frame:
            raise ValueError(f"{filename} must contain DATETIME and ATT_FLAG")
    train["_timestamp"] = parse_batadal_timestamps(train["DATETIME"], TRAIN_FILENAME)
    test["_timestamp"] = parse_batadal_timestamps(test["DATETIME"], TEST_FILENAME)
    train = train.sort_values("_timestamp", kind="stable").reset_index(drop=True)
    test = test.sort_values("_timestamp", kind="stable").reset_index(drop=True)

    source_flags = pd.to_numeric(train["ATT_FLAG"], errors="raise").to_numpy()
    if not np.isin(source_flags, [0, 0.0]).all():
        raise ValueError("BATADAL normal-only source training data contain positive flags")
    feature_columns = [
        col for col in train.columns if col not in {"DATETIME", "ATT_FLAG", "_timestamp"}
    ]
    if len(feature_columns) != 43:
        raise ValueError(f"expected 43 numeric telemetry columns, found {len(feature_columns)}")
    if not set(feature_columns).issubset(test.columns):
        raise ValueError("test data are missing source-selected telemetry columns")

    x_train_raw = train[feature_columns].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    x_test_raw = test[feature_columns].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(x_train_raw).any(axis=0).all():
        raise ValueError("a source telemetry column has no finite observations")

    split = int(len(train) * 0.8)
    if split < 100 or len(train) - split < 100:
        raise ValueError("source normal-only data are too small for chronological calibration")
    imputer = SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)
    fit_imputed = imputer.fit_transform(x_train_raw[:split])
    calibration_imputed = imputer.transform(x_train_raw[split:])
    test_imputed = imputer.transform(x_test_raw)
    scaler = StandardScaler()
    fit = scaler.fit_transform(fit_imputed)
    calibration = scaler.transform(calibration_imputed)
    target = scaler.transform(test_imputed)

    scores = _build_scores(fit, calibration, target)
    prediction_sets: dict[str, np.ndarray] = {
        "always_normal": np.zeros(len(test), dtype=np.int8),
        # Positive-control baseline: deliberately marks every target hour as anomalous.
        # BATADAL's official aggregate score can reward this degenerate strategy;
        # point/event precision and alarm burden expose that behaviour.
        "always_attack": np.ones(len(test), dtype=np.int8),
    }
    calibration_rows: list[dict[str, Any]] = []
    thresholds_by_method: dict[str, float] = {}
    method_metadata: dict[str, dict[str, Any]] = {
        "always_normal": {
            "model": "always_normal",
            "calibration_type": "negative_control",
            "threshold_policy": "always_emit_normal_no_threshold",
        },
        "always_attack": {
            "model": "always_attack",
            "calibration_type": "positive_control",
            "threshold_policy": "always_emit_attack_no_threshold",
        },
    }

    calibration_hours = float(len(calibration))
    for model_name, (cal_scores, test_scores) in scores.items():
        # Pointwise nominal-FPR calibration (existing protocol).
        for target_fpr in calibration_fprs:
            threshold = float(np.quantile(cal_scores, 1.0 - target_fpr, method="higher"))
            method = f"{model_name}_cal_{target_fpr:.4f}"
            calibration_alarms = (cal_scores > threshold).astype(np.int8)
            prediction_sets[method] = (test_scores > threshold).astype(np.int8)
            thresholds_by_method[method] = threshold
            calibration_alarm_events = _alarm_event_count(calibration_alarms)
            calibration_fae = calibration_alarm_events / calibration_hours
            calibration_duty = float(calibration_alarms.mean())
            method_metadata[method] = {
                "model": model_name,
                "calibration_type": "point_fpr",
                "nominal_normal_calibration_fpr": float(target_fpr),
                "nominal_fae_budget_per_hour": None,
                "calibration_fae_per_hour": float(calibration_fae),
                "calibration_duty_fraction": calibration_duty,
                "calibration_alarm_events": calibration_alarm_events,
                "calibration_exposure_hours": int(calibration_hours),
                "duty_cap": None,
                "threshold_policy": "final_20_percent_chronological_normal_only_point_fpr_quantile",
            }
            calibration_rows.append({
                **method_metadata[method],
                "calibration_threshold": threshold,
                "calibration_rows": int(len(cal_scores)),
                "calibration_alerts": int(calibration_alarms.sum()),
                "observed_normal_calibration_fpr": float(calibration_alarms.mean()),
                "target_fae_budget_per_hour": None,
                "threshold_comparison_operator": ">",
                "eventization": "contiguous_positive_hourly_samples",
            })

        # Event-rate calibration (A1-only) with a 25% duty-cycle guardrail.
        for target_fae in event_fae_budgets:
            calibration = _calibrate_event_fae_threshold(
                cal_scores,
                target_fae_per_hour=target_fae,
                duty_cap=duty_cap,
            )
            threshold = float(calibration["threshold"])
            method = f"{model_name}_fae_{target_fae:.4f}"
            prediction_sets[method] = (test_scores >= threshold).astype(np.int8)
            thresholds_by_method[method] = threshold
            metadata = {
                "model": model_name,
                "calibration_type": "event_fae",
                "nominal_normal_calibration_fpr": None,
                "nominal_fae_budget_per_hour": float(target_fae),
                "calibration_fae_per_hour": float(calibration["calibration_fae_per_hour"]),
                "calibration_duty_fraction": float(calibration["calibration_duty_fraction"]),
                "calibration_alarm_events": int(calibration["calibration_alarm_events"]),
                "calibration_exposure_hours": int(calibration["calibration_exposure_hours"]),
                "duty_cap": float(duty_cap),
                "threshold_policy": str(calibration["threshold_policy"]),
            }
            method_metadata[method] = metadata
            calibration_rows.append({
                **metadata,
                "calibration_threshold": threshold,
                "calibration_rows": int(len(cal_scores)),
                "calibration_alerts": int(np.sum(cal_scores >= threshold)) if metadata.get("calibration_type") == "event_fae" else int(np.sum(cal_scores > threshold)),
                "observed_normal_calibration_fpr": float(np.mean(cal_scores >= threshold)),
                "target_fae_budget_per_hour": float(target_fae),
                "threshold_comparison_operator": str(calibration["threshold_comparison_operator"]),
                "eventization": str(calibration["eventization"]),
            })

    # Freeze all predictions before reconstructing or checking target labels.
    frozen = {name: values.copy() for name, values in prediction_sets.items()}
    timestamps = test["_timestamp"]
    labels, event_ids = reconstruct_official_attack_labels(timestamps)
    mirror_flags = pd.to_numeric(test["ATT_FLAG"], errors="raise").to_numpy(dtype=int)
    if not np.isin(mirror_flags, [0, 1]).all() or not np.array_equal(
        mirror_flags.astype(np.int8), labels
    ):
        raise ValueError("pinned mirror ATT_FLAG does not match the official seven-event timetable")
    if int(labels.sum()) != 407 or len(ATTACK_WINDOWS) != 7:
        raise AssertionError("official BATADAL attack-window reconstruction changed")

    event_frame = pd.DataFrame({
        "sensor_id": ["C-Town"] * len(test),
        "event_time": timestamps.to_numpy(),
        "attack_event_id": event_ids,
        "label": labels,
    })
    result_rows: list[dict[str, Any]] = []
    event_delay_rows: list[dict[str, Any]] = []
    event_match_rows: list[dict[str, Any]] = []
    for method, predictions in frozen.items():
        point = point_metrics(labels, predictions)
        event = event_metrics(
            event_frame, predictions, tolerance_seconds=0.0, merge_gap_seconds=3600.0
        )
        official = batadal_official_scores(timestamps, labels, predictions)
        if labels.any() and predictions.any():
            etapr_f1 = float(etapr.evaluate_w_streams(
                labels.tolist(), predictions.tolist(),
                theta_p=0.5, theta_r=0.1, delta=0.0,
            )["f1"])
        elif labels.any():
            etapr_f1 = 0.0
        else:
            etapr_f1 = None
        normal_hours = int(np.sum(labels == 0))
        # Keep the complete A2 timeline and set attack-window positions to zero.
        # Filtering rows first would join alarm segments across removed attack hours.
        off_attack_alarms = (
            np.asarray(predictions, dtype=np.int8) * (labels == 0).astype(np.int8)
        )
        off_attack_alarm_hours = int(off_attack_alarms.sum())
        off_attack_alarm_segments = _alarm_event_count(off_attack_alarms)
        metadata = method_metadata[method]
        result_rows.append({
            "method": method,
            "model": metadata["model"],
            "calibration_type": metadata["calibration_type"],
            "nominal_normal_calibration_fpr": metadata.get("nominal_normal_calibration_fpr"),
            "nominal_fae_budget_per_hour": metadata.get("nominal_fae_budget_per_hour"),
            "calibration_threshold": thresholds_by_method.get(method),
            "calibration_fae_per_hour": metadata.get("calibration_fae_per_hour"),
            "calibration_duty_fraction": metadata.get("calibration_duty_fraction"),
            "calibration_alarm_events": metadata.get("calibration_alarm_events"),
            "calibration_exposure_hours": metadata.get("calibration_exposure_hours"),
            "duty_cap": metadata.get("duty_cap"),
            "threshold_policy": metadata["threshold_policy"],
            "point_observations": int(len(labels)),
            "attack_observations": int(labels.sum()),
            "predicted_positive_observations": int(predictions.sum()),
            **point,
            "event_count": int(event["event_count"]),
            "predicted_event_count": int(event["predicted_event_count"]),
            "detected_events": int(event["detected_events"]),
            "missed_events": int(event["missed_events"]),
            "false_alarm_events": int(event["false_alarm_events"]),
            "event_precision": float(event["event_precision"]),
            "event_recall": float(event["event_recall"]),
            "event_f1": float(event["event_f1"]),
            "mean_detection_delay_hours": float(event["mean_detection_delay_seconds"]) / 3600.0,
            "eTaPR_f1": etapr_f1,
            "false_positive_observations_per_1000_normal_hours": (
                float(point["fp"]) / normal_hours * 1000.0 if normal_hours else 0.0
            ),
            "off_attack_alarm_hours": off_attack_alarm_hours,
            "off_attack_alarm_segments": off_attack_alarm_segments,
            "off_attack_alarm_segments_per_hour": (
                off_attack_alarm_segments / normal_hours if normal_hours else 0.0
            ),
            "off_attack_duty_fraction": (
                off_attack_alarm_hours / normal_hours if normal_hours else 0.0
            ),
            "specificity": official["specificity"],
            "s_ttd": official["s_ttd"],
            "s_cm": official["s_cm"],
            "batadal_score": official["batadal_score"],
        })
        event_delay_rows.extend({"method": method, **item} for item in official["attack_time_to_detection"])
        event_match_rows.extend({"method": method, **item} for item in event["event_matches"])

    root = output_dir.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    _write_csv(root / "batadal_results.csv", result_rows)
    _write_csv(
        root / "batadal_attack_detection_delays.csv",
        event_delay_rows,
        fieldnames=["method", "attack_id", "duration_hours", "detected", "time_to_detection_hours", "normalized_delay"],
    )
    _write_csv(root / "batadal_event_matches.csv", event_match_rows, fieldnames=[
        "method", "event_id", "sensor_id", "scenario_id", "predicted_sensor_id",
        "actual_attack_type", "predicted_attack_type", "attack_type_correct",
        "sensor_id_correct", "detection_delay_seconds", "receive_event_start",
        "receive_event_end", "device_event_start", "device_event_end",
        "predicted_event_start", "predicted_event_end", "start_boundary_error_seconds",
        "end_boundary_error_seconds",
    ])
    _write_csv(root / "batadal_calibration.csv", calibration_rows)

    report = [
        "# BATADAL — Independent Normal-Only Water-SCADA Benchmark",
        "",
        "**Protocol:** normal-only source training, chronological 80/20 source fit/calibration split, frozen thresholds, and independent test-series scoring. No test label enters fitting, preprocessing, threshold selection or prediction.",
        "",
        f"- Pinned public mirror: {MIRROR_REPOSITORY}, commit {MIRROR_COMMIT}.",
        f"- Source: {len(train)} hourly records; {len(feature_columns)} telemetry variables; every source flag is normal.",
        f"- Test: {len(test)} hourly records from {timestamps.min().isoformat()} to {timestamps.max().isoformat()}.",
        "- Labels reconstructed from the official seven published attack windows and cross-checked against the pinned mirror ATT_FLAG after predictions are frozen.",
        "- Models: Isolation Forest, Ledoit-Wolf Mahalanobis distance and PCA reconstruction error.",
        f"- Nominal normal-only calibration FPRs: {', '.join(f'{v:.3%}' for v in calibration_fprs)}.",
        f"- Event-based calibration budgets: {', '.join(f'{v:.3f} events/hour' for v in event_fae_budgets)}; A1 duty cap={duty_cap:.0%}.",
        "- Eventization on the hourly BATADAL grid: contiguous positive runs, no dilation, minimum length 1 hour, cooldown 0 hours.",
        "- A2 alarm workload outside published attack windows is reported as off-window workload; it is not treated as verified false alarms.",
        "- All 43 telemetry channels are used; imputation and standardization are fitted on the source training partition only.",
        "",
        "| Method | Precision | Recall | Point F1 | FPR | Event F1 | eTaPR F1 | S_TTD | S_CM | Official S | False alarms / 1000 normal hours |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in result_rows:
        values = [row["precision"], row["recall"], row["f1"], row["false_positive_rate"],
                  row["event_f1"], row["eTaPR_f1"], row["s_ttd"], row["s_cm"],
                  row["batadal_score"], row["false_positive_observations_per_1000_normal_hours"]]
        report.append(
            f"| {row['method']} | " + " | ".join(
                "N/A" if value is None else f"{value:.4f}" for value in values
            ) + " |"
        )
    event_budget_rows = [
        row for row in result_rows if row["calibration_type"] == "event_fae"
    ]
    report.extend([
        "",
        "## Event-budget calibration comparison",
        "",
        (
            "In addition to point-FPR quantiles, event-rate thresholds are calibrated on the "
            "normal-only A1 calibration segment. BATADAL is hourly, so one contiguous run of "
            "positive hourly samples is one alarm event; no second-level dilation is applied, "
            "minimum event duration is one hour, and cooldown is zero. For each model, the "
            "lowest threshold satisfying both the target A1 false-alarm emission rate (FAE) "
            "and the 25% duty cap is selected. This follows the event-budget principle in "
            "Heydari and Nyarko (2026), adapted to hourly BATADAL resolution; it is not a "
            "literal reproduction of their 1-Hz SWaT/WADI post-processing settings."
        ),
        "",
        "| Method | A1 FAE budget/h | A1 achieved FAE/h | A1 duty | A2 off-window alarm segments/h | A2 off-window duty | Event F1 | Miss rate | Mean TTD (h) | Official S |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in event_budget_rows:
        miss_rate = row["missed_events"] / row["event_count"] if row["event_count"] else 0.0
        values = [
            row["nominal_fae_budget_per_hour"],
            row["calibration_fae_per_hour"],
            row["calibration_duty_fraction"],
            row["off_attack_alarm_segments_per_hour"],
            row["off_attack_duty_fraction"],
            row["event_f1"],
            miss_rate,
            row["mean_detection_delay_hours"],
            row["batadal_score"],
        ]
        report.append("| " + row["method"] + " | " + " | ".join(
            "N/A" if value is None else f"{value:.4f}" for value in values
        ) + " |")
    report.extend([
        "",
        "Off-window A2 alarm segments and duty quantify operator workload outside the seven published attack windows; they are not asserted to be confirmed false alarms because the original test stream has no native row-level labels outside those windows. The separate point FPR and positive-hour burden remain available for the reconstructed binary labels.",
        "",
    ])
    report.extend([
        "",
        "## Protocol and label provenance",
        "",
        "The original BATADAL test data were released without row-level labels. This experiment reconstructs hourly point labels from the BATADAL team's published attack table (IDs 8–14), which states start, end and duration for each event. This yields 407 attack-hour observations in seven non-overlapping events. The pinned public mirror ATT_FLAG column is used only as a post-prediction integrity check; the run fails if any row differs from the official timetable.",
        "",
        "The published BATADAL score is S_TTD = 1 − mean(TTD_i / duration_i), S_CM = (TPR + TNR) / 2, and S = 0.5 × S_TTD + 0.5 × S_CM. An undetected attack is assigned a TTD equal to its full duration, as specified by the competition rules.",
        "",
        "## Limitations",
        "",
        "- BATADAL is a simulated C-Town water-distribution SCADA benchmark, not an operational field site.",
        "- Source and test represent one simulated network and one benchmark scenario; this is a second dataset domain, not an independent physical plant.",
        "- The point labels represent published time windows, not component-level compromised-sensor labels.",
        "- The public mirror is pinned by commit, Git blob SHA-1, file size and SHA-256; official BATADAL pages are the authority for attack times.",
        "- No model weights transfer from HAI to BATADAL; each dataset is independently trained and calibrated.",
        "- No production-readiness or field generalization claim is supported.",
        "",
        "## Citation",
        "",
        "Taormina, R., Galelli, S., Tippenhauer, N. O., Salomons, E., Ostfeld, A., et al. (2018). The Battle Of The Attack Detection Algorithms: Disclosing Cyber Attacks On Water Distribution Networks. Journal of Water Resources Planning and Management, 144(8). https://doi.org/10.1061/(ASCE)WR.1943-5452.0000969",
        "",
        "Official data and event table: https://www.batadal.net/data.html",
        "",
    ])
    report_path = root / "batadal_benchmark_report.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = np.arange(len(result_rows))
    names = [row["method"] for row in result_rows]
    figure, axes = plt.subplots(1, 2, figsize=(15, 5), constrained_layout=True)
    axes[0].bar(x - 0.18, [row["f1"] for row in result_rows], width=0.36, label="Point F1")
    axes[0].bar(x + 0.18, [row["event_f1"] for row in result_rows], width=0.36, label="Event F1")
    axes[0].set_xticks(x, names, rotation=50, ha="right", fontsize=7)
    axes[0].set_ylabel("F1")
    axes[0].set_title("Point-level vs event-level detection")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(x, [row["batadal_score"] for row in result_rows])
    axes[1].set_xticks(x, names, rotation=50, ha="right", fontsize=7)
    axes[1].set_ylabel("Official BATADAL score")
    axes[1].set_title("Published benchmark score")
    axes[1].grid(axis="y", alpha=0.25)
    figure_path = root / "batadal_benchmark_comparison.png"
    figure.savefig(figure_path, dpi=300, bbox_inches="tight")
    plt.close(figure)

    elapsed = time.perf_counter() - started
    summary = {
        "experiment_id": "batadal-ctown-point-fpr-event-fae-hourly-v2",
        "status": "completed",
        "dataset": {
            "official_source": "https://www.batadal.net/data.html",
            "mirror_repository": MIRROR_REPOSITORY,
            "mirror_commit": MIRROR_COMMIT,
            "train_file": {
                "name": TRAIN_FILENAME, "size_bytes": train_path.stat().st_size,
                "git_blob_sha1": git_blob_sha1(train_path), "sha256": sha256_file(train_path),
                "rows": int(len(train)), "start": train["_timestamp"].min().isoformat(),
                "end": train["_timestamp"].max().isoformat(),
            },
            "test_file": {
                "name": TEST_FILENAME, "size_bytes": test_path.stat().st_size,
                "git_blob_sha1": git_blob_sha1(test_path), "sha256": sha256_file(test_path),
                "rows": int(len(test)), "start": timestamps.min().isoformat(),
                "end": timestamps.max().isoformat(),
            },
            "feature_count": len(feature_columns), "attack_rows": int(labels.sum()),
            "attack_event_count": len(ATTACK_WINDOWS), "attack_windows": list(ATTACK_WINDOWS),
        },
        "protocol": {
            "learning_type": "normal-only unsupervised anomaly detection",
            "source_training_fraction": 0.8, "source_calibration_fraction": 0.2,
            "feature_columns": feature_columns,
            "preprocessing": "median imputation and scaling fit on source training partition only",
            "models": ["isolation_forest", "mahalanobis", "pca_reconstruction"],
            "calibration_fprs": list(calibration_fprs),
            "event_fae_budgets_per_hour": list(event_fae_budgets),
            "duty_cap": float(duty_cap),
            "eventization": "hourly contiguous positive runs; no dilation; minimum length 1h; cooldown 0h",
            "a2_off_window_workload_interpretation": "operational workload outside published attack windows, not confirmed false alarms",
            "target_labels_used_for_fit_or_calibration": False,
            "target_labels_used_for_prediction": False,
            "target_labels_used_for_scoring_only": True,
            "official_score": "S=0.5*S_TTD+0.5*S_CM; S_TTD=1-mean(TTD/duration); S_CM=(TPR+TNR)/2",
            "mirror_flag_crosscheck": "exact row-wise match with official seven attack intervals",
        },
        "calibration": calibration_rows, "results": result_rows,
        "event_delays": event_delay_rows, "elapsed_seconds": elapsed,
        "environment": {
            "python": sys.version.split()[0], "platform": platform.platform(),
            "numpy": np.__version__, "pandas": pd.__version__,
            "scikit_learn": __import__("sklearn").__version__,
        },
        "limitations": [
            "Simulated C-Town benchmark, not an operational field site.",
            "One source/test pair from one benchmark scenario.",
            "Event budgets are adapted to hourly BATADAL sampling and are not directly numerically comparable to 1-Hz SWaT/WADI budgets.",
            "A2 off-window workload is not labelled ground-truth false alarm time in the original release.",
            "Attack point labels are reconstructed from published event windows.",
            "No fitted weights transfer between HAI and BATADAL.",
        ],
    }
    summary_path = root / "batadal_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    outputs = [
        root / "batadal_results.csv", root / "batadal_attack_detection_delays.csv",
        root / "batadal_event_matches.csv", root / "batadal_calibration.csv",
        report_path, figure_path, summary_path,
    ]
    manifest = {
        "manifest_version": 1, "experiment_id": summary["experiment_id"],
        "mirror_commit": MIRROR_COMMIT,
        "dataset_files": {
            TRAIN_FILENAME: {"size_bytes": train_path.stat().st_size,
                             "git_blob_sha1": git_blob_sha1(train_path),
                             "sha256": sha256_file(train_path)},
            TEST_FILENAME: {"size_bytes": test_path.stat().st_size,
                            "git_blob_sha1": git_blob_sha1(test_path),
                            "sha256": sha256_file(test_path)},
        },
        "artifacts": {
            path.name: {"size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
            for path in outputs
        },
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    manifest_path = root / "batadal_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv", type=Path, required=True)
    parser.add_argument("--test-csv", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--calibration-fprs", type=float, nargs="+", default=list(CALIBRATION_FPRS))
    args = parser.parse_args()
    summary = run_experiment(
        args.train_csv, args.test_csv, args.output_dir,
        calibration_fprs=tuple(args.calibration_fprs),
    )
    print(json.dumps({
        "status": summary["status"],
        "train_rows": summary["dataset"]["train_file"]["rows"],
        "test_rows": summary["dataset"]["test_file"]["rows"],
        "features": summary["dataset"]["feature_count"],
        "attack_rows": summary["dataset"]["attack_rows"],
        "attack_events": summary["dataset"]["attack_event_count"],
        "result_rows": len(summary["results"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

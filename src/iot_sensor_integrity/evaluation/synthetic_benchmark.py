"""Reproducible multi-seed benchmarks for synthetic IoT sensor scenarios.

Base detectors receive only sensor IDs, sample indices, values, and an
unlabelled pre-attack reference prefix. The leave-one-synthetic-sensor-type-out
weighted ensemble uses labels from source sensors only for supervised
calibration; labels from the held-out sensor are used only after prediction
for metrics and are never passed to fitting or threshold selection.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from time import perf_counter
from typing import Any, Sequence

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.advanced_detectors import (
    cusum_detector,
    ewma_detector,
    fuse_binary_votes,
    iqr_detector,
    stuck_at_detector,
)
from iot_sensor_integrity.detection.statistical import detect_reference_zscore
from iot_sensor_integrity.detection.ensemble import (
    fit_calibrated_weighted_ensemble,
    predict_calibrated_weighted_ensemble,
)
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from iot_sensor_integrity.evaluation.artifacts import write_benchmark_bundle
from iot_sensor_integrity.evaluation.statistical_analysis import (
    bootstrap_mean_confidence_interval,
    holm_adjust_pvalues,
    paired_bootstrap_comparison,
    paired_sign_flip_permutation_test,
)
from iot_sensor_integrity.simulation import build_synthetic_dataset


DETECTOR_NAMES = (
    "robust_zscore",
    "ewma",
    "cusum",
    "iqr",
    "stuck_at",
    "majority_vote",
)

DETECTOR_CONFIG: dict[str, dict[str, float | int]] = {
    "robust_zscore": {"threshold": 3.5},
    "ewma": {"alpha": 0.2, "threshold": 3.0, "warmup": 20},
    "cusum": {"drift": 0.5, "threshold": 5.0, "warmup": 20},
    "iqr": {"multiplier": 1.5},
    "stuck_at": {"window": 10, "min_run": 8, "tolerance": 1e-8},
    "majority_vote": {"min_votes": 3, "voters": 5},
}

_POINT_METRICS = (
    "accuracy",
    "precision",
    "recall",
    "f1",
    "false_positive_rate",
)
_EVENT_METRICS = (
    "event_precision",
    "event_recall",
    "event_f1",
    "false_alarms_per_sensor_hour",
    "false_alarm_rate_per_normal_point",
    "mean_detection_delay_seconds",
)
_AGGREGATE_METRICS = (*_POINT_METRICS, *_EVENT_METRICS, "elapsed_seconds")


def _normalize_values(values: Sequence[int], *, name: str) -> tuple[int, ...]:
    normalized = tuple(values)
    if not normalized:
        raise ValueError(f"{name} must not be empty")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in normalized):
        raise ValueError(f"{name} must contain integers")
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{name} must not contain duplicates")
    return normalized


def predict_detectors_without_ground_truth(
    frame: pd.DataFrame,
    *,
    calibration_samples: int,
) -> tuple[dict[str, np.ndarray], dict[str, float]]:
    """Generate aligned predictions from values and a pre-attack prefix only."""
    predictions = {
        name: np.zeros(len(frame), dtype=np.int8)
        for name in DETECTOR_NAMES
    }
    elapsed = {name: 0.0 for name in DETECTOR_NAMES}

    required = {"sensor_id", "sample_index", "value"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"benchmark frame is missing columns: {', '.join(sorted(missing))}")

    for _sensor_id, stream in frame.groupby("sensor_id", sort=False):
        positions = stream.index.to_numpy(dtype=int)
        values = stream["value"].to_numpy(dtype=float)
        sample_indices = stream["sample_index"].to_numpy(dtype=int)

        # The generator reserves sample_index < 120 as a clean prefix. This
        # selection uses time position, never label/attack metadata.
        reference_mask = sample_indices < calibration_samples
        reference = values[reference_mask]
        reference = reference[np.isfinite(reference)]
        if reference.size < 30:
            raise ValueError(
                "each sensor needs at least 30 finite pre-attack calibration samples"
            )

        started = perf_counter()
        robust_flags = detect_reference_zscore(
            values,
            reference,
            threshold=float(DETECTOR_CONFIG["robust_zscore"]["threshold"]),
        )["is_anomaly"].to_numpy(dtype=bool)
        predictions["robust_zscore"][positions] = robust_flags.astype(np.int8)
        elapsed["robust_zscore"] += perf_counter() - started

        started = perf_counter()
        ewma_result = ewma_detector(
            values,
            alpha=float(DETECTOR_CONFIG["ewma"]["alpha"]),
            threshold=float(DETECTOR_CONFIG["ewma"]["threshold"]),
            warmup=int(DETECTOR_CONFIG["ewma"]["warmup"]),
            reference_values=reference,
        )
        ewma_flags = ewma_result["alarm"]
        predictions["ewma"][positions] = ewma_flags.astype(np.int8)
        elapsed["ewma"] += perf_counter() - started

        started = perf_counter()
        cusum_result = cusum_detector(
            values,
            drift=float(DETECTOR_CONFIG["cusum"]["drift"]),
            threshold=float(DETECTOR_CONFIG["cusum"]["threshold"]),
            warmup=int(DETECTOR_CONFIG["cusum"]["warmup"]),
            reference_values=reference,
        )
        cusum_flags = cusum_result["alarm"]
        predictions["cusum"][positions] = cusum_flags.astype(np.int8)
        elapsed["cusum"] += perf_counter() - started

        started = perf_counter()
        iqr_flags = iqr_detector(
            values,
            multiplier=float(DETECTOR_CONFIG["iqr"]["multiplier"]),
            reference_values=reference,
        )["alarm"]
        predictions["iqr"][positions] = iqr_flags.astype(np.int8)
        elapsed["iqr"] += perf_counter() - started

        started = perf_counter()
        stuck_flags = stuck_at_detector(
            values,
            window=int(DETECTOR_CONFIG["stuck_at"]["window"]),
            min_run=int(DETECTOR_CONFIG["stuck_at"]["min_run"]),
            tolerance=float(DETECTOR_CONFIG["stuck_at"]["tolerance"]),
        )
        predictions["stuck_at"][positions] = stuck_flags.astype(np.int8)
        elapsed["stuck_at"] += perf_counter() - started

        started = perf_counter()
        votes = fuse_binary_votes(
            {
                "robust_zscore": robust_flags,
                "ewma": ewma_flags,
                "cusum": cusum_flags,
                "iqr": iqr_flags,
                "stuck_at": stuck_flags,
            },
            min_votes=int(DETECTOR_CONFIG["majority_vote"]["min_votes"]),
        )["alarm"]
        predictions["majority_vote"][positions] = votes.astype(np.int8)
        elapsed["majority_vote"] += perf_counter() - started

    return predictions, elapsed




def score_detectors_without_ground_truth(
    frame: pd.DataFrame,
    *,
    calibration_samples: int,
) -> dict[str, np.ndarray]:
    """Return continuous/binary detector scores from value-only inputs.

    The output arrays align with the input row order. Labels, attack types,
    event identifiers and original values are neither required nor read.
    Continuous scores are retained for the weighted-ensemble calibration;
    binary IQR/stuck-at indicators are represented as 0/1 scores.
    """
    required = {"sensor_id", "sample_index", "value"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"benchmark frame is missing columns: {', '.join(sorted(missing))}")
    if frame.empty:
        raise ValueError("benchmark frame cannot be empty")
    if not 30 <= calibration_samples < 120:
        raise ValueError("calibration_samples must be between 30 and 119")

    names = ("robust_zscore", "ewma", "cusum", "iqr", "stuck_at")
    scores = {
        name: np.zeros(len(frame), dtype=float)
        for name in names
    }
    for _sensor_id, stream in frame.groupby("sensor_id", sort=False):
        positions = stream.index.to_numpy(dtype=int)
        values = pd.to_numeric(stream["value"], errors="coerce").to_numpy(dtype=float)
        sample_indices = pd.to_numeric(
            stream["sample_index"], errors="raise"
        ).to_numpy(dtype=int)
        if not np.isfinite(values).all():
            raise ValueError("synthetic detector score input must contain finite values")

        reference = values[sample_indices < calibration_samples]
        if reference.size < 30:
            raise ValueError(
                "each sensor needs at least 30 pre-attack calibration samples"
            )

        robust = detect_reference_zscore(
            values,
            reference,
            threshold=float(DETECTOR_CONFIG["robust_zscore"]["threshold"]),
        )
        scores["robust_zscore"][positions] = np.abs(
            robust["anomaly_score"].to_numpy(dtype=float)
        )

        ewma = ewma_detector(
            values,
            alpha=float(DETECTOR_CONFIG["ewma"]["alpha"]),
            threshold=float(DETECTOR_CONFIG["ewma"]["threshold"]),
            warmup=int(DETECTOR_CONFIG["ewma"]["warmup"]),
            reference_values=reference,
        )
        scores["ewma"][positions] = ewma["score"]

        cusum = cusum_detector(
            values,
            drift=float(DETECTOR_CONFIG["cusum"]["drift"]),
            threshold=float(DETECTOR_CONFIG["cusum"]["threshold"]),
            warmup=int(DETECTOR_CONFIG["cusum"]["warmup"]),
            reference_values=reference,
        )
        scores["cusum"][positions] = np.maximum(
            cusum["positive"], np.abs(cusum["negative"])
        )

        iqr = iqr_detector(
            values,
            multiplier=float(DETECTOR_CONFIG["iqr"]["multiplier"]),
            reference_values=reference,
        )
        scores["iqr"][positions] = np.asarray(iqr["alarm"], dtype=float)

        stuck = stuck_at_detector(
            values,
            window=int(DETECTOR_CONFIG["stuck_at"]["window"]),
            min_run=int(DETECTOR_CONFIG["stuck_at"]["min_run"]),
            tolerance=float(DETECTOR_CONFIG["stuck_at"]["tolerance"]),
        )
        scores["stuck_at"][positions] = np.asarray(stuck, dtype=float)

    return {
        name: np.nan_to_num(values, nan=0.0, posinf=1.0e12, neginf=0.0)
        for name, values in scores.items()
    }


def _ecdf_transform(
    reference_scores: np.ndarray,
    values: np.ndarray,
) -> np.ndarray:
    """Map scores to [0, 1] using a reference ECDF fitted on source sensors only."""
    reference = np.asarray(reference_scores, dtype=float)
    observed = np.asarray(values, dtype=float)
    if reference.ndim != 1 or reference.size == 0:
        raise ValueError("ECDF reference scores must be a non-empty one-dimensional array")
    if observed.ndim != 1 or not np.isfinite(reference).all() or not np.isfinite(observed).all():
        raise ValueError("ECDF scores must be finite one-dimensional arrays")
    ordered = np.sort(reference)
    return np.searchsorted(ordered, observed, side="right").astype(float) / ordered.size


def _stratified_calibration_positions(
    train_positions: np.ndarray,
    labels: np.ndarray,
    *,
    seed: int,
    maximum_samples: int = 512,
) -> np.ndarray | None:
    """Select a deterministic, prevalence-preserving source-sensor calibration sample."""
    train_labels = labels[train_positions]
    positives = train_positions[train_labels == 1]
    negatives = train_positions[train_labels == 0]
    if positives.size == 0 or negatives.size == 0:
        return None

    target = min(int(maximum_samples), int(train_positions.size))
    positive_count = max(1, int(round(target * positives.size / train_positions.size)))
    positive_count = min(int(positives.size), positive_count)
    negative_count = target - positive_count
    if negative_count < 1:
        negative_count = 1
        positive_count = target - negative_count
    if negative_count > negatives.size:
        negative_count = int(negatives.size)
        positive_count = target - negative_count
    if positive_count < 1 or negative_count < 1:
        return None

    rng = np.random.default_rng(seed)
    selected = np.concatenate([
        rng.choice(positives, size=positive_count, replace=False),
        rng.choice(negatives, size=negative_count, replace=False),
    ])
    return np.sort(selected.astype(int))


def _cross_sensor_weighted_ensemble_run(
    frame: pd.DataFrame,
    raw_scores: dict[str, np.ndarray],
    majority_predictions: np.ndarray,
    *,
    seed: int,
    level: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Fit on four sensors and predict the fifth, rotating the held-out sensor.

    Each fold fits score ECDFs and the labelled weighted-fusion state only on
    source sensors. The held-out sensor's labels are used only after prediction
    for metrics. Its first clean prefix is used by the base detectors to
    estimate per-sensor signal baselines, without reading labels.
    """
    if len(majority_predictions) != len(frame):
        raise ValueError("majority predictions must align with the benchmark frame")
    sensors = sorted(frame["sensor_id"].astype(str).unique())
    if len(sensors) < 3:
        raise ValueError("cross-sensor ensemble evaluation needs at least three sensors")

    data = frame.reset_index(drop=True)
    labels = data["label"].to_numpy(dtype=int)
    weighted_predictions = np.full(len(data), -1, dtype=np.int8)
    ablation_predictions = {
        name: np.full(len(data), -1, dtype=np.int8)
        for name in sorted(raw_scores)
    }
    valid_test_positions: list[np.ndarray] = []
    fold_rows: list[dict[str, Any]] = []
    ablation_rows: list[dict[str, Any]] = []
    detector_names = tuple(sorted(raw_scores))

    for fold_index, test_sensor in enumerate(sensors):
        test_mask = data["sensor_id"].astype(str).eq(test_sensor).to_numpy()
        train_mask = ~test_mask
        train_positions = np.flatnonzero(train_mask)
        test_positions = np.flatnonzero(test_mask)
        calibration_positions = _stratified_calibration_positions(
            train_positions,
            labels,
            seed=int(np.random.SeedSequence([seed, level, fold_index, 71]).generate_state(1)[0]),
        )
        if calibration_positions is None:
            fold_rows.append({
                "level": int(level),
                "seed": int(seed),
                "fold": int(fold_index),
                "test_sensor_id": test_sensor,
                "calibration_sensor_ids": json.dumps(
                    [item for item in sensors if item != test_sensor],
                    ensure_ascii=False,
                ),
                "fold_status": "skipped_single_class_calibration",
                "skip_reason": "source sensors do not contain both label classes",
                "test_labels_used_for_fit": False,
            })
            for dropped in detector_names:
                ablation_rows.append({
                    "level": int(level),
                    "seed": int(seed),
                    "fold": int(fold_index),
                    "test_sensor_id": test_sensor,
                    "dropped_detector": dropped,
                    "fold_status": "skipped_single_class_calibration",
                    "skip_reason": "source sensors do not contain both label classes",
                    "test_labels_used_for_fit": False,
                })
            continue

        normalized_calibration: dict[str, np.ndarray] = {}
        normalized_test: dict[str, np.ndarray] = {}
        for name in detector_names:
            source_reference = raw_scores[name][train_positions]
            normalized_calibration[name] = _ecdf_transform(
                source_reference,
                raw_scores[name][calibration_positions],
            )
            normalized_test[name] = _ecdf_transform(
                source_reference,
                raw_scores[name][test_positions],
            )

        calibration_state = fit_calibrated_weighted_ensemble(
            normalized_calibration,
            labels[calibration_positions],
        )
        predicted = predict_calibrated_weighted_ensemble(
            normalized_test,
            calibration_state,
        )["predicted_label"].astype(np.int8)
        weighted_predictions[test_positions] = predicted
        valid_test_positions.append(test_positions)

        calibration_weights = np.asarray(calibration_state.weights, dtype=float)
        dropped_status: dict[str, str] = {}
        for drop_index, dropped in enumerate(detector_names):
            keep_names = tuple(name for name in detector_names if name != dropped)
            keep_indices = np.asarray(
                [index for index, name in enumerate(detector_names) if name != dropped],
                dtype=int,
            )
            remaining_weights = calibration_weights[keep_indices]
            remaining_total = float(remaining_weights.sum())
            if not np.isfinite(remaining_total) or remaining_total <= 1e-12:
                dropped_status[dropped] = "skipped_no_remaining_calibrated_weight"
                ablation_rows.append({
                    "level": int(level),
                    "seed": int(seed),
                    "fold": int(fold_index),
                    "test_sensor_id": test_sensor,
                    "dropped_detector": dropped,
                    "fold_status": "skipped_no_remaining_calibrated_weight",
                    "skip_reason": "all remaining detectors have zero calibration weight",
                    "test_labels_used_for_fit": False,
                })
                continue
            normalized_weights = remaining_weights / remaining_total
            fused_scores = np.column_stack(
                [normalized_test[name] for name in keep_names]
            ) @ normalized_weights
            # This is a fixed-threshold ablation: the full model's calibration
            # threshold is retained, so the held-out sensor is never used to
            # re-fit an ablated decision threshold.
            ablation_predictions[dropped][test_positions] = (
                fused_scores >= float(calibration_state.threshold)
            ).astype(np.int8)
            dropped_status[dropped] = "completed"
            ablation_rows.append({
                "level": int(level),
                "seed": int(seed),
                "fold": int(fold_index),
                "test_sensor_id": test_sensor,
                "dropped_detector": dropped,
                "fold_status": "completed",
                "skip_reason": None,
                "test_labels_used_for_fit": False,
                "remaining_detector_weights": json.dumps(
                    dict(zip(keep_names, normalized_weights, strict=True)),
                    sort_keys=True,
                ),
                "frozen_full_model_threshold": float(calibration_state.threshold),
            })

        fold_rows.append({
            "level": int(level),
            "seed": int(seed),
            "fold": int(fold_index),
            "test_sensor_id": test_sensor,
            "calibration_sensor_ids": json.dumps(
                [item for item in sensors if item != test_sensor],
                ensure_ascii=False,
            ),
            "fold_status": "completed",
            "skip_reason": None,
            "source_row_count": int(train_positions.size),
            "calibration_row_count": int(calibration_positions.size),
            "calibration_positive_rows": int(labels[calibration_positions].sum()),
            "test_row_count": int(test_positions.size),
            "test_positive_rows": int(labels[test_positions].sum()),
            "test_labels_used_for_fit": False,
            "detector_weights": json.dumps(
                dict(zip(
                    calibration_state.detector_names,
                    calibration_state.weights,
                    strict=True,
                )),
                sort_keys=True,
            ),
            "detector_youden_j": json.dumps(
                dict(zip(
                    calibration_state.detector_names,
                    calibration_state.detector_youden_j,
                    strict=True,
                )),
                sort_keys=True,
            ),
            "ensemble_threshold": float(calibration_state.threshold),
            "calibration_balanced_accuracy": float(
                calibration_state.calibration_balanced_accuracy
            ),
            "calibration_f1": float(calibration_state.calibration_f1),
            "uniform_weight_fallback": bool(
                calibration_state.uniform_weight_fallback
            ),
            "ablation_fold_status": json.dumps(dropped_status, sort_keys=True),
        })

    if not valid_test_positions:
        return {
            "level": int(level),
            "seed": int(seed),
            "status": "insufficient_valid_sensor_folds",
            "valid_sensor_fold_count": 0,
            "total_sensor_fold_count": len(sensors),
        }, fold_rows, ablation_rows

    test_positions = np.concatenate(valid_test_positions)
    if np.any(weighted_predictions[test_positions] < 0):
        raise RuntimeError("cross-sensor weighted predictions are incomplete")
    test_data = data.iloc[test_positions].reset_index(drop=True)
    weighted = weighted_predictions[test_positions]
    majority = np.asarray(majority_predictions, dtype=np.int8)[test_positions]

    weighted_point = point_metrics(test_data["label"].to_numpy(dtype=int), weighted)
    majority_point = point_metrics(test_data["label"].to_numpy(dtype=int), majority)
    weighted_event = event_metrics(test_data, weighted)
    majority_event = event_metrics(test_data, majority)

    row: dict[str, Any] = {
        "level": int(level),
        "seed": int(seed),
        "status": "completed",
        "total_sensor_fold_count": len(sensors),
        "valid_sensor_fold_count": len(valid_test_positions),
        "excluded_sensor_fold_count": len(sensors) - len(valid_test_positions),
        "test_sensor_ids": json.dumps(
            [sensor for fold, sensor in enumerate(sensors)
             if any(item.get("fold") == fold and item.get("fold_status") == "completed" for item in fold_rows)],
            ensure_ascii=False,
        ),
        "test_row_count": int(len(test_data)),
        "test_positive_rows": int(test_data["label"].sum()),
    }
    for metric in _POINT_METRICS:
        row[f"weighted_{metric}"] = float(weighted_point[metric])
        row[f"majority_vote_{metric}"] = float(majority_point[metric])
    for metric in _EVENT_METRICS:
        row[f"weighted_{metric}"] = float(weighted_event[metric])
        row[f"majority_vote_{metric}"] = float(majority_event[metric])

    for dropped, prediction_array in ablation_predictions.items():
        valid_positions = np.flatnonzero(prediction_array >= 0)
        if valid_positions.size == 0:
            continue
        ablation_data = data.iloc[valid_positions].reset_index(drop=True)
        ablated = prediction_array[valid_positions]
        point = point_metrics(ablation_data["label"].to_numpy(dtype=int), ablated)
        event = event_metrics(ablation_data, ablated)
        ablation_record: dict[str, Any] = {
            "level": int(level),
            "seed": int(seed),
            "dropped_detector": dropped,
            "status": "completed",
            "valid_sensor_fold_count": int(
                len(np.unique(ablation_data["sensor_id"].astype(str)))
            ),
            "test_row_count": int(len(ablation_data)),
            "test_positive_rows": int(ablation_data["label"].sum()),
            "test_labels_used_for_fit": False,
            "threshold_policy": "frozen_full_model_calibration_threshold",
        }
        for metric in _POINT_METRICS:
            ablation_record[metric] = float(point[metric])
        for metric in _EVENT_METRICS:
            ablation_record[metric] = float(event[metric])
        ablation_rows.append(ablation_record)

    return row, fold_rows, ablation_rows


def _cross_sensor_ensemble_comparisons(
    runs: list[dict[str, Any]],
    *,
    seed_count: int,
) -> list[dict[str, Any]]:
    """Compare cross-sensor weighted fusion with Majority Vote across paired seeds."""
    if seed_count < 3 or not runs:
        return []
    metrics = {
        "f1": ("weighted_f1", "majority_vote_f1", "higher_is_better"),
        "event_f1": ("weighted_event_f1", "majority_vote_event_f1", "higher_is_better"),
        "false_alarms_per_sensor_hour": (
            "weighted_false_alarms_per_sensor_hour",
            "majority_vote_false_alarms_per_sensor_hour",
            "lower_is_better",
        ),
        "mean_detection_delay_seconds": (
            "weighted_mean_detection_delay_seconds",
            "majority_vote_mean_detection_delay_seconds",
            "lower_is_better",
        ),
    }
    frame = pd.DataFrame(runs)
    rows: list[dict[str, Any]] = []
    for level in sorted(frame["level"].unique()):
        level_rows = frame.loc[
            frame["level"].eq(level) & frame["status"].eq("completed")
        ].sort_values("seed")
        for metric_index, (metric, fields) in enumerate(metrics.items()):
            weighted_field, reference_field, direction = fields
            reference = level_rows[reference_field].to_numpy(dtype=float)
            candidate = level_rows[weighted_field].to_numpy(dtype=float)
            if candidate.size < 3:
                continue
            bootstrap = paired_bootstrap_comparison(
                reference,
                candidate,
                confidence=0.95,
                n_resamples=5_000,
                seed=50_000_000 + int(level) * 100 + metric_index,
            )
            permutation = paired_sign_flip_permutation_test(
                reference,
                candidate,
                seed=51_000_000 + int(level) * 100 + metric_index,
            )
            rows.append({
                "level": int(level),
                "metric": metric,
                "metric_direction": direction,
                "candidate_detector": "calibrated_weighted_ensemble_cross_sensor",
                "reference_detector": "majority_vote",
                **bootstrap,
                "p_value_raw": float(permutation["p_value_two_sided"]),
                "permutation_method": permutation["method"],
                "permutation_exact": bool(permutation["exact"]),
                "permutation_count": int(permutation["permutations"]),
            })
    if rows:
        adjusted = holm_adjust_pvalues([row["p_value_raw"] for row in rows])
        for row, adjusted_p in zip(rows, adjusted, strict=True):
            row["p_value_holm"] = float(adjusted_p)
            row["significant_after_holm"] = bool(adjusted_p <= 0.05)
    return rows


def _cross_sensor_ensemble_aggregates(
    runs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Aggregate paired cross-sensor runs with bootstrap intervals."""
    if not runs:
        return []
    frame = pd.DataFrame(runs)
    metrics = (
        "f1",
        "event_f1",
        "false_alarms_per_sensor_hour",
        "mean_detection_delay_seconds",
    )
    output: list[dict[str, Any]] = []
    for level, group in frame.loc[frame["status"].eq("completed")].groupby("level", sort=True):
        record: dict[str, Any] = {
            "level": int(level),
            "seed_count": int(group["seed"].nunique()),
            "mean_valid_sensor_folds": float(group["valid_sensor_fold_count"].mean()),
        }
        for metric_index, metric in enumerate(metrics):
            for prefix, field in (
                ("weighted", f"weighted_{metric}"),
                ("majority_vote", f"majority_vote_{metric}"),
            ):
                values = group[field].to_numpy(dtype=float)
                record[f"{prefix}_{metric}_mean"] = float(values.mean())
                record[f"{prefix}_{metric}_std"] = (
                    float(values.std(ddof=1)) if values.size > 1 else 0.0
                )
                if values.size >= 3:
                    interval = bootstrap_mean_confidence_interval(
                        values,
                        confidence=0.95,
                        n_resamples=5_000,
                        seed=60_000_000 + int(level) * 100 + metric_index * 10
                        + (0 if prefix == "weighted" else 1),
                    )
                    record[f"{prefix}_{metric}_ci95_lower"] = interval["ci_lower"]
                    record[f"{prefix}_{metric}_ci95_upper"] = interval["ci_upper"]
                else:
                    record[f"{prefix}_{metric}_ci95_lower"] = None
                    record[f"{prefix}_{metric}_ci95_upper"] = None
            delta = (
                group[f"weighted_{metric}"] - group[f"majority_vote_{metric}"]
            ).to_numpy(dtype=float)
            record[f"{metric}_mean_difference"] = float(delta.mean())
            if delta.size >= 3:
                delta_interval = bootstrap_mean_confidence_interval(
                    delta,
                    confidence=0.95,
                    n_resamples=5_000,
                    seed=61_000_000 + int(level) * 100 + metric_index,
                )
                record[f"{metric}_difference_ci95_lower"] = delta_interval["ci_lower"]
                record[f"{metric}_difference_ci95_upper"] = delta_interval["ci_upper"]
            else:
                record[f"{metric}_difference_ci95_lower"] = None
                record[f"{metric}_difference_ci95_upper"] = None
        output.append(record)
    return output




def _cross_sensor_ablation_aggregates(
    runs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Aggregate seed-level leave-one-detector-out metrics with bootstrap CIs."""
    if not runs:
        return []
    frame = pd.DataFrame(runs)
    metrics = (
        "f1",
        "event_f1",
        "false_alarms_per_sensor_hour",
        "mean_detection_delay_seconds",
    )
    output: list[dict[str, Any]] = []
    completed = frame.loc[frame["status"].eq("completed")]
    for (level, dropped), group in completed.groupby(
        ["level", "dropped_detector"], sort=True
    ):
        record: dict[str, Any] = {
            "level": int(level),
            "dropped_detector": str(dropped),
            "seed_count": int(group["seed"].nunique()),
            "mean_valid_sensor_fold_count": float(
                group["valid_sensor_fold_count"].mean()
            ),
        }
        for metric_index, metric in enumerate(metrics):
            values = group[metric].to_numpy(dtype=float)
            record[f"{metric}_mean"] = float(values.mean())
            record[f"{metric}_std"] = (
                float(values.std(ddof=1)) if values.size > 1 else 0.0
            )
            if values.size >= 3:
                interval = bootstrap_mean_confidence_interval(
                    values,
                    confidence=0.95,
                    n_resamples=5_000,
                    seed=70_000_000 + int(level) * 1_000
                    + tuple(sorted(frame["dropped_detector"].unique())).index(str(dropped)) * 10
                    + metric_index,
                )
                record[f"{metric}_ci95_lower"] = interval["ci_lower"]
                record[f"{metric}_ci95_upper"] = interval["ci_upper"]
            else:
                record[f"{metric}_ci95_lower"] = None
                record[f"{metric}_ci95_upper"] = None
        output.append(record)
    return output


def _cross_sensor_ablation_comparisons(
    weighted_runs: list[dict[str, Any]],
    ablation_runs: list[dict[str, Any]],
    *,
    seed_count: int,
) -> list[dict[str, Any]]:
    """Compare the full weighted model with each fixed-threshold ablation by seed."""
    if seed_count < 3 or not weighted_runs or not ablation_runs:
        return []
    metrics = {
        "f1": "higher_is_better",
        "event_f1": "higher_is_better",
        "false_alarms_per_sensor_hour": "lower_is_better",
        "mean_detection_delay_seconds": "lower_is_better",
    }
    weighted_frame = pd.DataFrame(weighted_runs)
    ablation_frame = pd.DataFrame(ablation_runs)
    rows: list[dict[str, Any]] = []
    dropped_detectors = sorted(ablation_frame["dropped_detector"].astype(str).unique())
    for level in sorted(weighted_frame["level"].unique()):
        full = weighted_frame.loc[
            weighted_frame["level"].eq(level)
            & weighted_frame["status"].eq("completed")
        ].sort_values("seed")
        for drop_index, dropped in enumerate(dropped_detectors):
            ablated = ablation_frame.loc[
                ablation_frame["level"].eq(level)
                & ablation_frame["dropped_detector"].eq(dropped)
                & ablation_frame["status"].eq("completed")
            ].sort_values("seed")
            aligned = full.merge(
                ablated,
                on=["level", "seed"],
                how="inner",
                suffixes=("_full", "_ablation"),
                validate="one_to_one",
            )
            if len(aligned) < 3:
                continue
            for metric_index, (metric, direction) in enumerate(metrics.items()):
                reference = aligned[f"{metric}_ablation"].to_numpy(dtype=float)
                candidate = aligned[f"{metric}_full"].to_numpy(dtype=float)
                bootstrap = paired_bootstrap_comparison(
                    reference,
                    candidate,
                    confidence=0.95,
                    n_resamples=5_000,
                    seed=80_000_000 + int(level) * 10_000
                    + drop_index * 100 + metric_index,
                )
                permutation = paired_sign_flip_permutation_test(
                    reference,
                    candidate,
                    seed=81_000_000 + int(level) * 10_000
                    + drop_index * 100 + metric_index,
                )
                rows.append({
                    "level": int(level),
                    "dropped_detector": dropped,
                    "metric": metric,
                    "metric_direction": direction,
                    "candidate_model": "full_calibrated_weighted_ensemble",
                    "reference_model": f"fixed_threshold_ablation_without_{dropped}",
                    **bootstrap,
                    "p_value_raw": float(permutation["p_value_two_sided"]),
                    "permutation_method": permutation["method"],
                    "permutation_exact": bool(permutation["exact"]),
                    "permutation_count": int(permutation["permutations"]),
                })
    if rows:
        adjusted = holm_adjust_pvalues([row["p_value_raw"] for row in rows])
        for row, adjusted_p in zip(rows, adjusted, strict=True):
            row["p_value_holm"] = float(adjusted_p)
            row["significant_after_holm"] = bool(adjusted_p <= 0.05)
    return rows



def _aggregate_runs(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    frame = pd.DataFrame(rows)
    aggregates: list[dict[str, Any]] = []
    for (level, detector), group in frame.groupby(["level", "detector"], sort=True):
        record: dict[str, Any] = {
            "level": int(level),
            "detector": str(detector),
            "seed_count": int(group["seed"].nunique()),
        }
        for metric_index, metric in enumerate(_AGGREGATE_METRICS):
            values = group[metric].to_numpy(dtype=float)
            record[f"{metric}_mean"] = float(np.mean(values))
            record[f"{metric}_std"] = float(np.std(values, ddof=1)) if values.size > 1 else 0.0
            if values.size >= 3:
                interval = bootstrap_mean_confidence_interval(
                    values,
                    confidence=0.95,
                    n_resamples=5_000,
                    seed=20_261_221 + int(level) * 1_000 + DETECTOR_NAMES.index(str(detector)) * 20 + metric_index,
                )
                record[f"{metric}_ci95_lower"] = interval["ci_lower"]
                record[f"{metric}_ci95_upper"] = interval["ci_upper"]
            else:
                record[f"{metric}_ci95_lower"] = None
                record[f"{metric}_ci95_upper"] = None
        aggregates.append(record)
    return aggregates


def run_synthetic_benchmark(
    output_dir: str | Path,
    *,
    seeds: Sequence[int] = (7, 17, 29),
    levels: Sequence[int] = (1, 2, 3),
    samples_per_sensor: int = 1_000,
    calibration_samples: int = 100,
) -> dict[str, Any]:
    """Run point/event comparisons over multiple seeds and synthetic difficulty levels.

    The first 100 sample positions are reserved by the dataset generator before
    any of its six attack windows. This independent calibration prefix is used
    for reference-based detectors; ground truth is accessed only for metrics.
    """
    seed_values = _normalize_values(seeds, name="seeds")
    level_values = _normalize_values(levels, name="levels")
    if any(level not in {1, 2, 3} for level in level_values):
        raise ValueError("levels must contain only 1, 2, or 3")
    if samples_per_sensor < 1_000:
        raise ValueError("samples_per_sensor must be at least 1000")
    if not 30 <= calibration_samples < 120:
        raise ValueError("calibration_samples must be between 30 and 119")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    run_rows: list[dict[str, Any]] = []
    cross_sensor_run_rows: list[dict[str, Any]] = []
    cross_sensor_fold_rows: list[dict[str, Any]] = []
    cross_sensor_ablation_rows: list[dict[str, Any]] = []
    dataset_hashes: dict[str, str] = {}

    for level in level_values:
        for seed in seed_values:
            data, metadata = build_synthetic_dataset(
                samples_per_sensor=samples_per_sensor,
                seed=seed,
                level=level,
            )
            data = data.reset_index(drop=True)
            dataset_bytes = data.to_csv(index=False, lineterminator="\\n").encode("utf-8")
            dataset_hash = hashlib.sha256(dataset_bytes).hexdigest()
            run_key = f"level-{level}-seed-{seed}"
            dataset_hashes[run_key] = dataset_hash

            detector_inputs = data[["sensor_id", "sample_index", "value"]]
            predictions, elapsed_by_detector = predict_detectors_without_ground_truth(
                detector_inputs,
                calibration_samples=calibration_samples,
            )
            raw_scores = score_detectors_without_ground_truth(
                detector_inputs,
                calibration_samples=calibration_samples,
            )
            cross_sensor_run, cross_sensor_folds, cross_sensor_ablations = (
                _cross_sensor_weighted_ensemble_run(
                    data,
                    raw_scores,
                    predictions["majority_vote"],
                    seed=seed,
                    level=level,
                )
            )
            cross_sensor_run["dataset_sha256"] = dataset_hash
            cross_sensor_run_rows.append(cross_sensor_run)
            for record in cross_sensor_folds:
                record["dataset_sha256"] = dataset_hash
                cross_sensor_fold_rows.append(record)
            for record in cross_sensor_ablations:
                record["dataset_sha256"] = dataset_hash
                cross_sensor_ablation_rows.append(record)

            # No labels, attack types, event IDs, or original values are passed
            # into _predict_without_ground_truth. They are read only below.
            y_true = data["label"].to_numpy(dtype=int)

            for detector in DETECTOR_NAMES:
                predicted = predictions[detector]
                point = point_metrics(y_true, predicted)
                event = event_metrics(
                    data,
                    predicted,
                    tolerance_seconds=0.0,
                    merge_gap_seconds=0.0,
                )
                row: dict[str, Any] = {
                    "run_key": run_key,
                    "seed": seed,
                    "level": level,
                    "detector": detector,
                    "sensor_count": int(data["sensor_id"].nunique()),
                    "dataset_rows": int(len(data)),
                    "dataset_sha256": dataset_hash,
                    "elapsed_seconds": float(elapsed_by_detector[detector]),
                    **point,
                }
                for metric in _EVENT_METRICS:
                    row[metric] = float(event[metric])
                row["event_count"] = int(event["event_count"])
                row["detected_events"] = int(event["detected_events"])
                row["false_alarm_events"] = int(event["false_alarm_events"])
                run_rows.append(row)

    aggregates = _aggregate_runs(run_rows)
    cross_sensor_aggregates = _cross_sensor_ensemble_aggregates(cross_sensor_run_rows)
    cross_sensor_comparisons = _cross_sensor_ensemble_comparisons(
        cross_sensor_run_rows,
        seed_count=len(seed_values),
    )
    cross_sensor_ablation_aggregates = _cross_sensor_ablation_aggregates(
        cross_sensor_ablation_rows
    )
    cross_sensor_ablation_comparisons = _cross_sensor_ablation_comparisons(
        cross_sensor_run_rows,
        cross_sensor_ablation_rows,
        seed_count=len(seed_values),
    )
    run_table = pd.DataFrame(run_rows)
    aggregate_table = pd.DataFrame(aggregates)
    cross_sensor_run_table = pd.DataFrame(cross_sensor_run_rows)
    cross_sensor_fold_table = pd.DataFrame(cross_sensor_fold_rows)
    cross_sensor_ablation_table = pd.DataFrame(cross_sensor_ablation_rows)
    cross_sensor_aggregate_table = pd.DataFrame(cross_sensor_aggregates)
    cross_sensor_comparison_table = pd.DataFrame(cross_sensor_comparisons)
    cross_sensor_ablation_aggregate_table = pd.DataFrame(cross_sensor_ablation_aggregates)
    cross_sensor_ablation_comparison_table = pd.DataFrame(cross_sensor_ablation_comparisons)

    run_path = output / "benchmark_runs.csv"
    aggregate_path = output / "benchmark_aggregates.csv"
    summary_path = output / "benchmark_summary.json"
    comparisons_path = output / "benchmark_pairwise_comparisons.csv"
    cross_sensor_runs_path = output / "cross_sensor_ensemble_runs.csv"
    cross_sensor_folds_path = output / "cross_sensor_ensemble_folds.csv"
    cross_sensor_ablations_path = output / "cross_sensor_ensemble_ablations.csv"
    cross_sensor_aggregates_path = output / "cross_sensor_ensemble_aggregates.csv"
    cross_sensor_comparisons_path = output / "cross_sensor_ensemble_comparisons.csv"
    cross_sensor_ablation_aggregates_path = output / "cross_sensor_ensemble_ablation_aggregates.csv"
    cross_sensor_ablation_comparisons_path = output / "cross_sensor_ensemble_ablation_comparisons.csv"
    run_table.to_csv(run_path, index=False)
    aggregate_table.to_csv(aggregate_path, index=False)
    cross_sensor_run_table.to_csv(cross_sensor_runs_path, index=False)
    cross_sensor_fold_table.to_csv(cross_sensor_folds_path, index=False)
    cross_sensor_ablation_table.to_csv(cross_sensor_ablations_path, index=False)
    cross_sensor_aggregate_table.to_csv(cross_sensor_aggregates_path, index=False)
    cross_sensor_comparison_table.to_csv(cross_sensor_comparisons_path, index=False)
    cross_sensor_ablation_aggregate_table.to_csv(
        cross_sensor_ablation_aggregates_path, index=False
    )
    cross_sensor_ablation_comparison_table.to_csv(
        cross_sensor_ablation_comparisons_path, index=False
    )

    comparison_rows: list[dict[str, Any]] = []
    baseline_detector = "majority_vote"
    comparison_metrics = {
        "f1": "higher_is_better",
        "event_f1": "higher_is_better",
        "false_alarms_per_sensor_hour": "lower_is_better",
        "mean_detection_delay_seconds": "lower_is_better",
    }
    if len(seed_values) >= 3:
        for level in level_values:
            level_rows = run_table.loc[run_table["level"] == level]
            reference_rows = level_rows.loc[
                level_rows["detector"] == baseline_detector
            ].sort_values("seed")
            for detector in DETECTOR_NAMES:
                if detector == baseline_detector:
                    continue
                candidate_rows = level_rows.loc[
                    level_rows["detector"] == detector
                ].sort_values("seed")
                if not np.array_equal(
                    candidate_rows["seed"].to_numpy(),
                    reference_rows["seed"].to_numpy(),
                ):
                    raise ValueError(
                        "paired statistical comparison requires aligned seeds"
                    )
                for metric_index, (metric, direction) in enumerate(
                    comparison_metrics.items()
                ):
                    report = paired_bootstrap_comparison(
                        reference_rows[metric].to_numpy(dtype=float),
                        candidate_rows[metric].to_numpy(dtype=float),
                        confidence=0.95,
                        n_resamples=5_000,
                        seed=30_000_000 + int(level) * 100_000
                        + DETECTOR_NAMES.index(detector) * 100 + metric_index,
                    )
                    permutation = paired_sign_flip_permutation_test(
                        reference_rows[metric].to_numpy(dtype=float),
                        candidate_rows[metric].to_numpy(dtype=float),
                        seed=40_000_000 + int(level) * 100_000
                        + DETECTOR_NAMES.index(detector) * 100 + metric_index,
                    )
                    comparison_rows.append(
                        {
                            "level": int(level),
                            "candidate_detector": detector,
                            "reference_detector": baseline_detector,
                            "metric": metric,
                            "metric_direction": direction,
                            **report,
                            "p_value_raw": permutation["p_value_two_sided"],
                            "permutation_method": permutation["method"],
                            "permutation_exact": permutation["exact"],
                            "permutation_count": permutation["permutations"],
                        }
                    )
    if comparison_rows:
        adjusted = holm_adjust_pvalues(
            [float(row["p_value_raw"]) for row in comparison_rows]
        )
        for row, adjusted_p in zip(comparison_rows, adjusted, strict=True):
            row["p_value_holm"] = float(adjusted_p)
            row["significant_after_holm"] = bool(adjusted_p <= 0.05)
    comparison_table = pd.DataFrame(
        comparison_rows,
        columns=[
            "level",
            "candidate_detector",
            "reference_detector",
            "metric",
            "metric_direction",
            "n_pairs",
            "mean_difference_candidate_minus_reference",
            "sample_std_difference",
            "ci_lower",
            "ci_upper",
            "confidence",
            "cohens_dz",
            "positive_difference_rate",
            "tie_rate",
            "n_resamples",
            "seed",
            "low_repeat_count",
            "p_value_raw",
            "p_value_holm",
            "significant_after_holm",
            "permutation_method",
            "permutation_exact",
            "permutation_count",
        ],
    )
    comparison_table.to_csv(comparisons_path, index=False)

    statistical_analysis = {
        "status": "bootstrap_with_paired_permutation" if len(seed_values) >= 3 else "insufficient_repeats",
        "method": "percentile bootstrap over independent run seeds",
        "confidence": 0.95,
        "minimum_repeats_for_interval": 3,
        "recommended_repeats_for_stronger_inference": 10,
        "repeat_count": len(seed_values),
        "pairwise_reference": baseline_detector,
        "pairwise_metrics": comparison_metrics,
        "pairwise_comparison_count": len(comparison_rows),
        "hypothesis_test": "two-sided paired sign-flip permutation test on seed-aligned deltas",
        "hypothesis_test_exact_max_pairs": 16,
        "multiple_testing_method": "Holm step-down correction across all base-detector pairwise comparisons in this benchmark",
        "multiple_testing_family_size": len(comparison_rows),
        "significance_alpha": 0.05,
        "significant_comparisons_after_holm": sum(
            bool(row.get("significant_after_holm")) for row in comparison_rows
        ),
        "interpretation": (
            "Intervals with only three seeds are coarse and descriptive; "
            "exact sign-flip p-values have limited resolution at small n and "
            "the paired test assumes sign-exchangeable differences."
            if len(seed_values) < 10
            else "Intervals summarize variation across the supplied independent seeds. "
            "Holm-adjusted paired tests control family-wise error for the listed "
            "synthetic comparisons under the sign-flip assumptions; they do not "
            "establish cross-domain generalization."
        ),
    }
    cross_sensor_ensemble = {
        "status": (
            "completed"
            if any(row.get("status") == "completed" for row in cross_sensor_run_rows)
            else "insufficient_valid_sensor_folds"
        ),
        "protocol": "leave_one_synthetic_sensor_type_out",
        "held_out_unit": "synthetic sensor stream/type (not a physical device or plant)",
        "source_sensor_count": max(0, int(metadata["sensor_count"]) - 1),
        "held_out_sensor_count_per_seed": int(metadata["sensor_count"]),
        "score_normalization": "source-sensor empirical CDF fitted without labels",
        "calibration": (
            "labelled, stratified calibration rows selected only from the four source sensors; "
            "Youden-J detector weights and operating threshold are fitted on that source-only calibration sample"
        ),
        "baseline": "majority_vote on the same held-out sensor rows",
        "ablation_policy": (
            "remove one detector from the frozen source-calibrated weight vector, "
            "renormalize remaining weights, and retain the full-model threshold; "
            "no held-out labels are used for fitting or threshold selection"
        ),
        "seed_run_count": len(cross_sensor_run_rows),
        "completed_seed_run_count": sum(
            row.get("status") == "completed" for row in cross_sensor_run_rows
        ),
        "fold_count": len(cross_sensor_fold_rows),
        "completed_fold_count": sum(
            row.get("fold_status") == "completed" for row in cross_sensor_fold_rows
        ),
        "ablation_record_count": len(cross_sensor_ablation_rows),
        "completed_ablation_record_count": sum(
            row.get("status") == "completed" for row in cross_sensor_ablation_rows
        ),
        "comparison_count_vs_majority_vote": len(cross_sensor_comparisons),
        "comparison_count_vs_ablations": len(cross_sensor_ablation_comparisons),
        "multiple_testing_method": "Holm step-down correction applied separately to baseline and ablation comparison families",
        "aggregates": cross_sensor_aggregates,
        "comparisons_vs_majority_vote": cross_sensor_comparisons,
        "ablation_aggregates": cross_sensor_ablation_aggregates,
        "ablation_comparisons": cross_sensor_ablation_comparisons,
        "limitations": [
            "All five sensor streams and their labels are generated synthetically by this repository.",
            "A held-out sensor type is not an independent physical device, site, or plant.",
            "Calibration labels are taken only from source sensors; test-sensor labels are used only after predictions for metrics.",
            "Fixed-threshold ablations retain the full-model calibration threshold and are diagnostic rather than independently re-tuned models.",
            "Seed-level uncertainty does not replace independent device/site/plant holdouts or a preregistered real-data protocol.",
        ],
    }

    summary: dict[str, Any] = {
        "schema_version": 1,
        "status": "completed",
        "benchmark_name": "synthetic-iot-sensor-integrity",
        "data_origin": "synthetic educational data; not a physical plant measurement",
        "seeds": list(seed_values),
        "levels": list(level_values),
        "samples_per_sensor": samples_per_sensor,
        "sensor_count_per_scenario": int(metadata["sensor_count"]),
        "dataset_scenario_count": len(dataset_hashes),
        "detector_names": list(DETECTOR_NAMES),
        "calibration": {
            "selection": f"sample_index < {calibration_samples}",
            "sample_count_per_sensor": calibration_samples,
            "guarantee": (
                "the generator starts attack windows at sample_index >= 120; "
                "calibration selection does not inspect labels"
            ),
        },
        "ground_truth_policy": {
            "base_detector_inputs": ["sensor_id", "sample_index", "value"],
            "base_detector_reference": (
                f"unlabelled per-sensor prefix where sample_index < {calibration_samples}"
            ),
            "base_detector_parameters_use_labels": False,
            "weighted_ensemble_fit_uses_source_sensor_labels": True,
            "weighted_ensemble_source_sensor_count": 4,
            "weighted_ensemble_calibration_is_stratified_source_only": True,
            "held_out_sensor_labels_used_for_fit": False,
            "held_out_sensor_labels_used_for_threshold_selection": False,
            "held_out_sensor_labels_used_only_after_prediction_for_metrics": True,
            "attack_metadata_used_for_base_detector_selection": False,
            "cross_sensor_protocol": "leave_one_synthetic_sensor_type_out_with_unlabelled_target_reference_prefix",
        },
        "event_clock": "received_at when present",
        "detector_configuration": DETECTOR_CONFIG,
        "dataset_sha256": dataset_hashes,
        "run_count": len(run_rows),
        "aggregate_count": len(aggregates),
        "statistical_analysis": statistical_analysis,
        "pairwise_comparisons": comparison_rows,
        "cross_sensor_ensemble": cross_sensor_ensemble,
        "outputs": {
            "runs_csv": run_path.name,
            "aggregates_csv": aggregate_path.name,
            "pairwise_comparisons_csv": comparisons_path.name,
            "cross_sensor_ensemble_runs_csv": cross_sensor_runs_path.name,
            "cross_sensor_ensemble_folds_csv": cross_sensor_folds_path.name,
            "cross_sensor_ensemble_ablations_csv": cross_sensor_ablations_path.name,
            "cross_sensor_ensemble_aggregates_csv": cross_sensor_aggregates_path.name,
            "cross_sensor_ensemble_comparisons_csv": cross_sensor_comparisons_path.name,
            "cross_sensor_ensemble_ablation_aggregates_csv": cross_sensor_ablation_aggregates_path.name,
            "cross_sensor_ensemble_ablation_comparisons_csv": cross_sensor_ablation_comparisons_path.name,
            "summary_json": summary_path.name,
        },
        "aggregates": aggregates,
        "limitations": [
            "All scenarios are synthetic and generated by this repository.",
            "The results are not cross-domain or physical-plant validation.",
            "Thresholds are fixed educational baselines, not tuned production settings.",
            "Point and event metrics are descriptive and must be interpreted with false-alarm rates and detection delay.",
        ],
    }
    return write_benchmark_bundle(
        output,
        summary,
        summary_path,
        {
            "runs_csv": run_path,
            "aggregates_csv": aggregate_path,
            "pairwise_comparisons_csv": comparisons_path,
            "cross_sensor_ensemble_runs_csv": cross_sensor_runs_path,
            "cross_sensor_ensemble_folds_csv": cross_sensor_folds_path,
            "cross_sensor_ensemble_ablations_csv": cross_sensor_ablations_path,
            "cross_sensor_ensemble_aggregates_csv": cross_sensor_aggregates_path,
            "cross_sensor_ensemble_comparisons_csv": cross_sensor_comparisons_path,
            "cross_sensor_ensemble_ablation_aggregates_csv": cross_sensor_ablation_aggregates_path,
            "cross_sensor_ensemble_ablation_comparisons_csv": cross_sensor_ablation_comparisons_path,
        },
        aggregates,
        report_filename="benchmark_report.md",
        manifest_filename="benchmark_manifest.json",
        title="Synthetic IoT Sensor Integrity Benchmark",
        group_columns=("level", "detector", "seed_count"),
        metric_columns=("f1", "event_f1", "false_alarms_per_sensor_hour", "mean_detection_delay_seconds"),
    )

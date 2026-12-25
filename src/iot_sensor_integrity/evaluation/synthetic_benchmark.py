"""Reproducible multi-seed benchmarks for synthetic IoT sensor scenarios.

This module deliberately separates calibration/features from ground-truth
metrics. Detector functions receive values and a pre-attack sample-index
calibration window only; labels and attack metadata are read afterwards by
the evaluation layer.
"""

from __future__ import annotations

import hashlib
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

            predictions, elapsed_by_detector = predict_detectors_without_ground_truth(
                data,
                calibration_samples=calibration_samples,
            )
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
    run_table = pd.DataFrame(run_rows)
    aggregate_table = pd.DataFrame(aggregates)
    run_path = output / "benchmark_runs.csv"
    aggregate_path = output / "benchmark_aggregates.csv"
    summary_path = output / "benchmark_summary.json"
    comparisons_path = output / "benchmark_pairwise_comparisons.csv"
    run_table.to_csv(run_path, index=False)
    aggregate_table.to_csv(aggregate_path, index=False)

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
            "detector_inputs": ["sensor_id", "sample_index", "value"],
            "labels_used_for_detector_selection": False,
            "attack_metadata_used_for_detector_selection": False,
            "ground_truth_used_only_for_metrics": True,
        },
        "event_clock": "received_at when present",
        "detector_configuration": DETECTOR_CONFIG,
        "dataset_sha256": dataset_hashes,
        "run_count": len(run_rows),
        "aggregate_count": len(aggregates),
        "statistical_analysis": statistical_analysis,
        "pairwise_comparisons": comparison_rows,
        "outputs": {
            "runs_csv": run_path.name,
            "aggregates_csv": aggregate_path.name,
            "pairwise_comparisons_csv": comparisons_path.name,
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
        },
        aggregates,
        report_filename="benchmark_report.md",
        manifest_filename="benchmark_manifest.json",
        title="Synthetic IoT Sensor Integrity Benchmark",
        group_columns=("level", "detector", "seed_count"),
        metric_columns=("f1", "event_f1", "false_alarms_per_sensor_hour", "mean_detection_delay_seconds"),
    )

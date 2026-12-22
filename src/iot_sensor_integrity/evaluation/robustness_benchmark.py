"""Reproducible robustness evaluation under controlled sensor perturbations.

Perturbation and detector-selection code only receives sensor identity, sample
position and observed values. Ground-truth labels and attack metadata are used
only after predictions have been produced, for metric calculation.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd

from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from iot_sensor_integrity.evaluation.artifacts import write_benchmark_bundle
from iot_sensor_integrity.evaluation.synthetic_benchmark import (
    DETECTOR_NAMES,
    predict_detectors_without_ground_truth,
)
from iot_sensor_integrity.simulation import build_synthetic_dataset


ROBUSTNESS_SCENARIOS: dict[str, dict[str, float | str]] = {
    "clean": {"kind": "clean"},
    "noise_0_25sigma": {"kind": "gaussian_noise", "scale_sigma": 0.25},
    "noise_0_50sigma": {"kind": "gaussian_noise", "scale_sigma": 0.50},
    "missing_1pct": {"kind": "missing_forward_fill", "missing_rate": 0.01},
    "missing_5pct": {"kind": "missing_forward_fill", "missing_rate": 0.05},
    "gradual_drift_0_50sigma": {"kind": "gradual_drift", "scale_sigma": 0.50},
    "random_spikes_1permille": {
        "kind": "random_spikes",
        "spike_rate": 0.001,
        "spike_amplitude_sigma": 6.0,
    },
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
_METRICS = (*_POINT_METRICS, *_EVENT_METRICS, "elapsed_seconds")


def _normalize_values(values: Sequence[int], *, name: str) -> tuple[int, ...]:
    normalized = tuple(values)
    if not normalized:
        raise ValueError(f"{name} must not be empty")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in normalized):
        raise ValueError(f"{name} must contain integers")
    if len(set(normalized)) != len(normalized):
        raise ValueError(f"{name} must not contain duplicates")
    return normalized


def apply_sensor_perturbation(
    frame: pd.DataFrame,
    *,
    scenario: str,
    seed: int,
    calibration_samples: int,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply one deterministic perturbation without reading ground truth.

    Missing samples are imputed using forward-fill. Noise affects the entire
    stream, gradual drift affects only the post-calibration period, and random
    spikes are placed uniformly in the evaluation period. No attack labels,
    attack types, event IDs, or original-value columns are accessed.
    """
    if scenario not in ROBUSTNESS_SCENARIOS:
        raise ValueError(f"unknown robustness scenario: {scenario}")
    required = {"sensor_id", "sample_index", "value"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"robustness frame is missing columns: {', '.join(sorted(missing))}")
    if frame.empty:
        raise ValueError("robustness frame cannot be empty")
    if calibration_samples < 1:
        raise ValueError("calibration_samples must be positive")

    output = frame.copy(deep=True).reset_index(drop=True)
    if not pd.api.types.is_numeric_dtype(output["sample_index"]):
        raise ValueError("sample_index must be numeric")
    values = pd.to_numeric(output["value"], errors="coerce").to_numpy(dtype=float)
    sample_indices = output["sample_index"].to_numpy(dtype=int)
    if not np.isfinite(values).all():
        raise ValueError("input values must be finite before perturbation")

    config = ROBUSTNESS_SCENARIOS[scenario]
    kind = str(config["kind"])
    rng = np.random.default_rng(seed)
    affected_total = 0
    imputed_total = 0
    per_sensor: dict[str, dict[str, float | int]] = {}

    for sensor_id, stream in output.groupby("sensor_id", sort=True):
        positions = stream.index.to_numpy(dtype=int)
        sensor_values = values[positions].copy()
        sensor_samples = sample_indices[positions]
        reference = sensor_values[sensor_samples < calibration_samples]
        if reference.size < 30:
            raise ValueError(
                f"sensor {sensor_id!r} needs at least 30 pre-calibration samples"
            )
        scale = float(np.std(reference, ddof=1))
        if not np.isfinite(scale) or scale < 1e-9:
            median = float(np.median(reference))
            mad = float(np.median(np.abs(reference - median)))
            scale = max(1.4826 * mad, 1e-6)

        affected = 0
        imputed = 0
        if kind == "gaussian_noise":
            standard_deviation = scale * float(config["scale_sigma"])
            noise = rng.normal(0.0, standard_deviation, size=sensor_values.size)
            sensor_values += noise
            affected = int(sensor_values.size)
        elif kind == "missing_forward_fill":
            rate = float(config["missing_rate"])
            observed = rng.random(sensor_values.size) >= rate
            if sensor_values.size:
                observed[0] = True
            imputed = int((~observed).sum())
            last_value = float(sensor_values[0])
            for index in range(sensor_values.size):
                if observed[index]:
                    last_value = float(sensor_values[index])
                else:
                    sensor_values[index] = last_value
            affected = imputed
        elif kind == "gradual_drift":
            evaluation_positions = np.flatnonzero(sensor_samples >= calibration_samples)
            if evaluation_positions.size:
                progress = np.linspace(0.0, 1.0, evaluation_positions.size)
                sensor_values[evaluation_positions] += (
                    scale * float(config["scale_sigma"]) * progress
                )
                affected = int(evaluation_positions.size)
        elif kind == "random_spikes":
            evaluation_positions = np.flatnonzero(sensor_samples >= calibration_samples)
            spike_rate = float(config["spike_rate"])
            spike_count = min(
                evaluation_positions.size,
                int(np.ceil(evaluation_positions.size * spike_rate)),
            )
            if spike_count:
                selected = rng.choice(evaluation_positions, size=spike_count, replace=False)
                signs = rng.choice(np.array([-1.0, 1.0]), size=spike_count)
                amplitudes = (
                    signs
                    * scale
                    * float(config["spike_amplitude_sigma"])
                )
                sensor_values[selected] += amplitudes
                affected = spike_count

        if not np.isfinite(sensor_values).all():
            raise ValueError(f"perturbation produced non-finite values for sensor {sensor_id!r}")
        values[positions] = sensor_values
        affected_total += affected
        imputed_total += imputed
        per_sensor[str(sensor_id)] = {
            "sample_count": int(sensor_values.size),
            "affected_samples": affected,
            "imputed_samples": imputed,
            "reference_scale": scale,
        }

    output["value"] = values
    return output, {
        "scenario": scenario,
        "kind": kind,
        "seed": int(seed),
        "affected_samples": affected_total,
        "imputed_samples": imputed_total,
        "per_sensor": per_sensor,
        "labels_used_for_perturbation": False,
        "attack_metadata_used_for_perturbation": False,
        "imputation": "forward_fill" if kind == "missing_forward_fill" else None,
    }


def run_robustness_benchmark(
    output_dir: str | Path,
    *,
    seeds: Sequence[int] = (7, 17, 29),
    levels: Sequence[int] = (1, 2, 3),
    scenarios: Sequence[str] = tuple(ROBUSTNESS_SCENARIOS),
    samples_per_sensor: int = 1_000,
    calibration_samples: int = 100,
) -> dict[str, Any]:
    """Evaluate the fixed detector suite under reproducible data-quality stress."""
    seed_values = _normalize_values(seeds, name="seeds")
    level_values = _normalize_values(levels, name="levels")
    scenario_values = tuple(scenarios)
    if not scenario_values or len(set(scenario_values)) != len(scenario_values):
        raise ValueError("scenarios must be non-empty and contain no duplicates")
    unknown = sorted(set(scenario_values) - set(ROBUSTNESS_SCENARIOS))
    if unknown:
        raise ValueError(f"unknown robustness scenarios: {', '.join(unknown)}")
    if any(level not in {1, 2, 3} for level in level_values):
        raise ValueError("levels must contain only 1, 2, or 3")
    if samples_per_sensor < 1_000:
        raise ValueError("samples_per_sensor must be at least 1000")
    if not 30 <= calibration_samples < 120:
        raise ValueError("calibration_samples must be between 30 and 119")

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    dataset_hashes: dict[str, str] = {}
    perturbation_hashes: dict[str, str] = {}
    perturbation_metadata: dict[str, Any] = {}

    for level in level_values:
        for seed in seed_values:
            data, metadata = build_synthetic_dataset(
                samples_per_sensor=samples_per_sensor,
                seed=seed,
                level=level,
            )
            data = data.reset_index(drop=True)
            data_bytes = data.to_csv(index=False, lineterminator="\n").encode("utf-8")
            dataset_hash = hashlib.sha256(data_bytes).hexdigest()
            dataset_key = f"level-{level}-seed-{seed}"
            dataset_hashes[dataset_key] = dataset_hash

            for scenario_index, scenario in enumerate(scenario_values):
                scenario_seed = int(
                    np.random.SeedSequence([seed, level, scenario_index])
                    .generate_state(1)[0]
                )
                perturbed, perturbation = apply_sensor_perturbation(
                    data[["sensor_id", "sample_index", "value"]],
                    scenario=scenario,
                    seed=scenario_seed,
                    calibration_samples=calibration_samples,
                )
                # Only the three declared detector inputs are passed onward.
                detector_inputs = perturbed[["sensor_id", "sample_index", "value"]]
                predictions, elapsed_by_detector = predict_detectors_without_ground_truth(
                    detector_inputs,
                    calibration_samples=calibration_samples,
                )
                perturbation_bytes = perturbed["value"].to_numpy(dtype="<f8").tobytes()
                perturbation_key = f"{dataset_key}-{scenario}"
                perturbation_hashes[perturbation_key] = hashlib.sha256(
                    perturbation_bytes
                ).hexdigest()
                perturbation_metadata[perturbation_key] = perturbation
                labels = data["label"].to_numpy(dtype=int)

                for detector in DETECTOR_NAMES:
                    predicted = predictions[detector]
                    point = point_metrics(labels, predicted)
                    event = event_metrics(
                        data,
                        predicted,
                        tolerance_seconds=0.0,
                        merge_gap_seconds=0.0,
                    )
                    row: dict[str, Any] = {
                        "run_key": dataset_key,
                        "seed": seed,
                        "level": level,
                        "scenario": scenario,
                        "detector": detector,
                        "sensor_count": int(data["sensor_id"].nunique()),
                        "dataset_rows": int(len(data)),
                        "dataset_sha256": dataset_hash,
                        "perturbation_sha256": perturbation_hashes[perturbation_key],
                        "affected_samples": int(perturbation["affected_samples"]),
                        "imputed_samples": int(perturbation["imputed_samples"]),
                        "elapsed_seconds": float(elapsed_by_detector[detector]),
                        **point,
                    }
                    for metric in _EVENT_METRICS:
                        row[metric] = float(event[metric])
                    row["event_count"] = int(event["event_count"])
                    row["detected_events"] = int(event["detected_events"])
                    row["false_alarm_events"] = int(event["false_alarm_events"])
                    rows.append(row)

    run_table = pd.DataFrame(rows)
    aggregate_rows: list[dict[str, Any]] = []
    for (scenario, detector), group in run_table.groupby(
        ["scenario", "detector"], sort=True
    ):
        aggregate: dict[str, Any] = {
            "scenario": str(scenario),
            "detector": str(detector),
            "seed_count": int(group["seed"].nunique()),
            "run_count": int(len(group)),
        }
        for metric in _METRICS:
            metric_values = group[metric].to_numpy(dtype=float)
            aggregate[f"{metric}_mean"] = float(np.mean(metric_values))
            aggregate[f"{metric}_std"] = (
                float(np.std(metric_values, ddof=1))
                if metric_values.size > 1
                else 0.0
            )
        aggregate_rows.append(aggregate)

    aggregates = pd.DataFrame(aggregate_rows)
    run_path = output / "robustness_runs.csv"
    aggregate_path = output / "robustness_aggregates.csv"
    summary_path = output / "robustness_summary.json"
    run_table.to_csv(run_path, index=False)
    aggregates.to_csv(aggregate_path, index=False)

    summary = {
        "schema_version": 1,
        "status": "completed",
        "benchmark_name": "synthetic-iot-sensor-integrity-robustness",
        "data_origin": "synthetic educational data; not a physical plant measurement",
        "seeds": list(seed_values),
        "levels": list(level_values),
        "scenarios": list(scenario_values),
        "samples_per_sensor": samples_per_sensor,
        "calibration_samples": calibration_samples,
        "detector_names": list(DETECTOR_NAMES),
        "ground_truth_policy": {
            "perturbation_inputs": ["sensor_id", "sample_index", "value"],
            "detector_inputs": ["sensor_id", "sample_index", "value"],
            "labels_used_for_perturbation": False,
            "attack_metadata_used_for_perturbation": False,
            "ground_truth_used_only_for_metrics": True,
        },
        "scenario_configurations": {
            name: ROBUSTNESS_SCENARIOS[name] for name in scenario_values
        },
        "dataset_sha256": dataset_hashes,
        "perturbation_sha256": perturbation_hashes,
        "perturbation_metadata": perturbation_metadata,
        "run_count": int(len(run_table)),
        "aggregate_count": int(len(aggregates)),
        "outputs": {
            "runs_csv": run_path.name,
            "aggregates_csv": aggregate_path.name,
            "summary_json": summary_path.name,
        },
        "limitations": [
            "All source data are synthetic and generated by this repository.",
            "Perturbation scenarios are controlled stress cases, not validated sensor failure distributions.",
            "Missingness is forward-filled; alternative imputation policies are not compared.",
            "Results do not establish cross-domain or physical-plant performance.",
            "Thresholds are fixed educational baselines, not production settings.",
        ],
    }
    return write_benchmark_bundle(
        output,
        summary,
        summary_path,
        {
            "runs_csv": run_path,
            "aggregates_csv": aggregate_path,
        },
        aggregate_rows,
        report_filename="robustness_report.md",
        manifest_filename="robustness_manifest.json",
        title="Synthetic IoT Sensor Integrity Robustness Benchmark",
        group_columns=("scenario", "detector", "seed_count", "run_count"),
        metric_columns=("f1", "event_f1", "false_alarms_per_sensor_hour", "mean_detection_delay_seconds"),
    )

"""Reproducible multi-scenario synthetic attack classification experiment.

This is a software/pipeline demonstration on synthetic data, not an industrial
benchmark. Scenarios are held out from each other before model fitting.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.classical_ml import (
    fit_attack_type_classifier,
    predict_attack_types,
)
from iot_sensor_integrity.detection.event_postprocessing import smooth_attack_predictions
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import multiclass_metrics
from iot_sensor_integrity.evaluation.splitting import grouped_train_validation_test_indices
from iot_sensor_integrity.features.temporal import extract_temporal_features
from iot_sensor_integrity.simulation.dataset_builder import build_synthetic_dataset


def _sha256_frame(data: pd.DataFrame) -> str:
    return hashlib.sha256(data.to_csv(index=False).encode("utf-8")).hexdigest()


def _evaluate_events(
    data: pd.DataFrame,
    predicted_types: np.ndarray,
    *,
    merge_gap_seconds: float = 0.0,
) -> dict[str, object]:
    reports: list[dict[str, object]] = []
    observed = data.copy(deep=True).reset_index(drop=True)
    # Keep the device event_time intact. event_metrics selects received_at as
    # the operational clock while preserving the original payload timestamp.
    for _, scenario_rows in observed.groupby("scenario_id", sort=True):
        positions = scenario_rows.index.to_numpy()
        types = predicted_types[positions]
        report = event_metrics(
            scenario_rows.reset_index(drop=True),
            (types != "normal").astype(int),
            merge_gap_seconds=merge_gap_seconds,
            tolerance_seconds=0.0,
            predicted_attack_types=types.tolist(),
        )
        reports.append(report)
    event_count = sum(int(item["event_count"]) for item in reports)
    predicted_count = sum(int(item["predicted_event_count"]) for item in reports)
    detected = sum(int(item["detected_events"]) for item in reports)
    false_events = sum(int(item["false_alarm_events"]) for item in reports)
    normal_hours = sum(float(item["normal_observation_hours"]) for item in reports)
    matches = [match for item in reports for match in item["event_matches"]]
    delays = [float(item["detection_delay_seconds"]) for item in matches]
    type_scores = [
        bool(item["attack_type_correct"])
        for item in matches if item["attack_type_correct"] is not None
    ]
    precision = detected / predicted_count if predicted_count else 0.0
    recall = detected / event_count if event_count else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "event_count": event_count,
        "predicted_event_count": predicted_count,
        "detected_events": detected,
        "missed_events": event_count - detected,
        "false_alarm_events": false_events,
        "event_precision": precision,
        "event_recall": recall,
        "event_f1": f1,
        "mean_detection_delay_seconds": float(np.mean(delays)) if delays else 0.0,
        "median_detection_delay_seconds": float(np.median(delays)) if delays else 0.0,
        "normal_observation_sensor_hours": normal_hours,
        "false_alarms_per_sensor_hour": false_events / normal_hours if normal_hours > 0 else 0.0,
        "exposure_unit": "sensor-hour; summed across sensor/scenario streams",
        "normal_observation_hours": normal_hours,
        "false_alarms_per_hour": false_events / normal_hours if normal_hours > 0 else 0.0,
        "event_attack_type_accuracy": float(np.mean(type_scores)) if type_scores else 0.0,
        "event_matches": matches,
        "aggregation": "per-scenario; inter-scenario time gaps are excluded from exposure",
    }


def _smooth(
    predictions: pd.Series,
    rows: pd.DataFrame,
    *,
    min_run: int,
) -> np.ndarray:
    return smooth_attack_predictions(
        predictions.tolist(),
        rows["sensor_id"].astype(str).tolist(),
        rows["scenario_id"].astype(str).tolist(),
        min_run=min_run,
    )


def run_experiment(
    output_dir: str | Path,
    *,
    seeds: list[int],
    samples_per_sensor: int = 1_000,
    level: int = 2,
    random_state: int = 42,
) -> dict[str, object]:
    """Generate independent scenarios, split by scenario, train, and evaluate."""
    if len(set(seeds)) < 5:
        raise ValueError("at least five distinct scenario seeds are recommended")
    frames: list[pd.DataFrame] = []
    scenario_metadata: list[dict[str, object]] = []
    base_day = pd.Timestamp("2025-01-01T00:00:00Z")
    for offset, seed in enumerate(seeds):
        start_time = (base_day + pd.Timedelta(days=offset)).isoformat()
        data, metadata = build_synthetic_dataset(
            samples_per_sensor=samples_per_sensor,
            seed=seed,
            level=level,
            start_time=start_time,
        )
        frames.append(data)
        scenario_metadata.append(metadata)
    combined = pd.concat(frames, ignore_index=True)
    combined["_sample_ref"] = np.arange(len(combined), dtype=int)
    dataset_hash = _sha256_frame(combined)

    feature_frame = extract_temporal_features(combined, window=12)
    target_lookup = combined.set_index("_sample_ref")
    aligned = target_lookup.loc[feature_frame["_sample_ref"].astype(int)].reset_index()
    labels = aligned["attack_type"].astype(str).reset_index(drop=True)
    groups = aligned["scenario_id"].astype(str).reset_index(drop=True)

    sensor_dummies = pd.get_dummies(
        feature_frame["sensor_type"], prefix="sensor_type", dtype=float
    )
    excluded = {
        "_sample_ref", "sample_index", "scenario_id", "sensor_id", "device_id", "sensor_type",
        "timestamp", "received_at", "event_time", "unit", "operating_mode",
    }
    numeric = feature_frame.drop(columns=list(excluded), errors="ignore").select_dtypes(
        include=[np.number]
    )
    features = pd.concat(
        [numeric.reset_index(drop=True), sensor_dummies.reset_index(drop=True)], axis=1
    )

    splits = grouped_train_validation_test_indices(
        groups, test_size=0.2, validation_size=0.2, random_state=random_state
    )
    train_idx = splits["train"]
    validation_idx = splits["validation"]
    test_idx = splits["test"]

    # Fit imputation statistics on the training partition only.
    train_features = features.iloc[train_idx].replace([np.inf, -np.inf], np.nan)
    medians = train_features.median().fillna(0.0)
    features = features.replace([np.inf, -np.inf], np.nan).fillna(medians)

    model, encoder = fit_attack_type_classifier(
        features.iloc[train_idx], labels.iloc[train_idx],
        seed=random_state, n_estimators=300,
    )
    validation_predictions = predict_attack_types(model, encoder, features.iloc[validation_idx])
    test_predictions = predict_attack_types(model, encoder, features.iloc[test_idx])

    validation_metrics = multiclass_metrics(
        labels.iloc[validation_idx], validation_predictions
    )
    test_metrics = multiclass_metrics(labels.iloc[test_idx], test_predictions)

    validation_rows = aligned.iloc[validation_idx].reset_index(drop=True)
    candidate_results: list[dict[str, object]] = []
    for min_run in (1, 2, 3, 5, 8, 12):
        smoothed_validation = _smooth(
            validation_predictions,
            validation_rows,
            min_run=min_run,
        )
        report = _evaluate_events(validation_rows, smoothed_validation)
        candidate_results.append({
            "min_run": min_run,
            "event_precision": report["event_precision"],
            "event_recall": report["event_recall"],
            "event_f1": report["event_f1"],
            "false_alarm_events": report["false_alarm_events"],
        })
    selected = max(
        candidate_results,
        key=lambda item: (
            float(item["event_f1"]),
            float(item["event_precision"]),
            -int(item["min_run"]),
        ),
    )
    selected_min_run = int(selected["min_run"])

    test_rows = aligned.iloc[test_idx].reset_index(drop=True)
    test_smoothed = _smooth(test_predictions, test_rows, min_run=selected_min_run)
    test_smoothed_metrics = multiclass_metrics(
        labels.iloc[test_idx], test_smoothed
    )
    event_report_raw = _evaluate_events(test_rows, test_predictions.to_numpy())
    event_report = _evaluate_events(test_rows, test_smoothed)

    result: dict[str, object] = {
        "experiment_id": f"synthetic-attack-type-level{level}-seed{random_state}-v0.4",
        "data_origin": "synthetic educational scenarios only; no physical plant or public dataset",
        "generator_version": "0.2.0",
        "feature_pipeline": "receive-order causal past windows, sequence continuity, source replay flags, receive/event lag, peer residuals",
        "event_clock": "received_at; stale device event_time retained for replay evidence",
        "model": "RandomForestClassifier",
        "model_configuration": {
            "n_estimators": 300,
            "class_weight": "balanced_subsample",
            "random_state": random_state,
        },
        "event_postprocessing": {
            "method": "minimum consecutive predicted attack run; majority type per run",
            "candidate_min_runs": [1, 2, 3, 5, 8, 12],
            "validation_selection": candidate_results,
            "selected_min_run": selected_min_run,
        },
        "dataset": {
            "scenario_count": len(scenario_metadata),
            "scenario_ids": [item["scenario_id"] for item in scenario_metadata],
            "seeds": seeds,
            "level": level,
            "samples_per_sensor": samples_per_sensor,
            "row_count": len(combined),
            "sha256_csv_representation": dataset_hash,
            "class_distribution": {
                str(key): int(value)
                for key, value in labels.value_counts().sort_index().items()
            },
        },
        "split": {
            name: {
                "row_count": int(len(indices)),
                "scenario_ids": sorted(groups.iloc[indices].unique().tolist()),
            }
            for name, indices in splits.items()
        },
        "validation_metrics_raw": validation_metrics,
        "test_metrics_raw": test_metrics,
        "test_metrics_after_postprocessing": test_smoothed_metrics,
        "test_event_metrics_raw": event_report_raw,
        "test_event_metrics": event_report,
        "interpretation": [
            "All scores describe only this synthetic generator and configuration.",
            "Scenario groups are mutually exclusive across train, validation and test.",
            "Imputation medians are fitted on train features only.",
            "Post-processing min_run is selected on validation only and frozen on test.",
            "Attack-type predictions are model outputs; attack metadata is used only as ground truth.",
            "Sensor attribution is the source sensor stream and is not an independent multiclass model.",
            "These results are not an industrial benchmark and do not establish field performance.",
        ],
    }

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "synthetic_attack_type_experiment_v0.4.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    prediction_frame = test_rows[[
        "scenario_id", "sensor_id", "received_at", "timestamp",
        "event_time", "attack_event_id", "attack_type"
    ]].copy()
    prediction_frame["predicted_attack_type_raw"] = test_predictions.to_numpy()
    prediction_frame["predicted_attack_type_smoothed"] = test_smoothed
    prediction_frame["predicted_anomaly_smoothed"] = (test_smoothed != "normal").astype(int)
    prediction_frame.to_csv(
        output / "synthetic_attack_type_predictions_v0.4.csv", index=False
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("experiments/results"))
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(42, 52)))
    parser.add_argument("--samples-per-sensor", type=int, default=1_000)
    parser.add_argument("--level", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--random-state", type=int, default=2026)
    args = parser.parse_args()
    result = run_experiment(
        args.output_dir, seeds=args.seeds, samples_per_sensor=args.samples_per_sensor,
        level=args.level, random_state=args.random_state,
    )
    print(json.dumps({
        "experiment_id": result["experiment_id"],
        "test_macro_f1_raw": result["test_metrics_raw"]["macro_f1"],
        "test_macro_f1_smoothed": result["test_metrics_after_postprocessing"]["macro_f1"],
        "raw_event_f1": result["test_event_metrics_raw"]["event_f1"],
        "selected_min_run": result["event_postprocessing"]["selected_min_run"],
        "test_event_recall": result["test_event_metrics"]["event_recall"],
        "test_event_precision": result["test_event_metrics"]["event_precision"],
        "result_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Reproducible multi-scenario synthetic attack-type classification experiment.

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
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import multiclass_metrics
from iot_sensor_integrity.evaluation.splitting import grouped_train_validation_test_indices
from iot_sensor_integrity.features.temporal import extract_temporal_features
from iot_sensor_integrity.simulation.dataset_builder import build_synthetic_dataset


def _sha256_frame(data: pd.DataFrame) -> str:
    return hashlib.sha256(data.to_csv(index=False).encode("utf-8")).hexdigest()


def _aggregate_event_reports(reports: list[dict[str, object]]) -> dict[str, object]:
    """Aggregate per-scenario event reports without counting gaps as exposure."""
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
        "normal_observation_hours": normal_hours,
        "false_alarms_per_hour": false_events / normal_hours if normal_hours > 0 else 0.0,
        "event_attack_type_accuracy": float(np.mean(type_scores)) if type_scores else 0.0,
        "event_matches": matches,
        "aggregation": "per-scenario; inter-scenario time gaps are excluded from exposure",
    }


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
    for offset, seed in enumerate(seeds):
        start_time = f"2025-01-{offset + 1:02d}T00:00:00Z"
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
        "_sample_ref", "scenario_id", "sensor_id", "device_id", "sensor_type",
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
        seed=random_state, n_estimators=200,
    )
    validation_predictions = predict_attack_types(model, encoder, features.iloc[validation_idx])
    test_predictions = predict_attack_types(model, encoder, features.iloc[test_idx])
    validation_metrics = multiclass_metrics(labels.iloc[validation_idx], validation_predictions)
    test_metrics = multiclass_metrics(labels.iloc[test_idx], test_predictions)

    test_data = aligned.iloc[test_idx].reset_index(drop=True)
    test_binary = test_predictions.ne("normal").astype(int).to_numpy()
    per_scenario_events: list[dict[str, object]] = []
    for _, scenario_rows in test_data.groupby("scenario_id", sort=True):
        positions = scenario_rows.index.to_numpy()
        predictions_for_scenario = test_predictions.iloc[positions]
        report = event_metrics(
            scenario_rows.reset_index(drop=True),
            predictions_for_scenario.ne("normal").astype(int).to_numpy(),
            merge_gap_seconds=0.0,
            tolerance_seconds=0.0,
            predicted_attack_types=predictions_for_scenario.tolist(),
        )
        per_scenario_events.append(report)
    event_report = _aggregate_event_reports(per_scenario_events)

    result: dict[str, object] = {
        "experiment_id": f"synthetic-attack-type-level{level}-seed{random_state}",
        "data_origin": "synthetic educational scenarios only; no physical plant or public dataset",
        "generator_version": "0.2.0",
        "model": "RandomForestClassifier",
        "model_configuration": {
            "n_estimators": 200,
            "class_weight": "balanced_subsample",
            "random_state": random_state,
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
        "validation_metrics": validation_metrics,
        "test_metrics": test_metrics,
        "test_event_metrics": event_report,
        "interpretation": [
            "All scores describe only this synthetic generator and configuration.",
            "Scenario groups are mutually exclusive across train, validation and test.",
            "Imputation medians are fitted on train features only.",
            "Attack-type predictions are model outputs; attack metadata is used only as ground truth.",
            "Sensor attribution is the source sensor stream and is not an independent multiclass model.",
            "These results are not an industrial benchmark and do not establish field performance.",
        ],
    }

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "synthetic_attack_type_experiment_v0.2.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    prediction_frame = test_data[[
        "scenario_id", "sensor_id", "event_time", "attack_event_id", "attack_type"
    ]].copy()
    prediction_frame["predicted_attack_type"] = test_predictions.to_numpy()
    prediction_frame["predicted_anomaly"] = test_binary
    prediction_frame.to_csv(
        output / "synthetic_attack_type_predictions_v0.2.csv", index=False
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
        "validation_macro_f1": result["validation_metrics"]["macro_f1"],
        "test_macro_f1": result["test_metrics"]["macro_f1"],
        "test_event_recall": result["test_event_metrics"]["event_recall"],
        "result_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

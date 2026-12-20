"""Implementation of the ten small offline training projects.

All experiments use synthetic data, deterministic seeds, and local output
folders. These examples are educational baselines, not production controls.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.attacks import apply_attack
from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection import detect_reference_zscore
from iot_sensor_integrity.evaluation import event_metrics, point_metrics
from iot_sensor_integrity.features import extract_temporal_features
from iot_sensor_integrity.simulation import generate_sensor_data

from .common import (
    ensure_dir,
    score_against_reference,
    write_frame,
    write_json,
)


def _validate_contract_columns(frame: pd.DataFrame, required: set[str]) -> None:
    """Reject missing fields before values are parsed or transformed."""
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"Dataset contract is missing columns: {missing}")


def project_01_data_contract(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Validate schema, units, timestamps and preserve the original frame."""
    required = {
        "timestamp", "received_at", "event_time", "sensor_id", "device_id",
        "sensor_type", "value", "unit", "sequence_number", "source_record_id",
        "sample_index", "scenario_id",
    }
    original_snapshot = data.copy(deep=True)
    _validate_contract_columns(data, required)
    checked = data.copy(deep=True)
    for column in ("timestamp", "received_at", "event_time"):
        checked[column] = pd.to_datetime(checked[column], utc=True, errors="raise")
    checked["value"] = pd.to_numeric(checked["value"], errors="raise")
    if checked["sensor_id"].isna().any() or checked["unit"].isna().any():
        raise ValueError("sensor_id and unit must be present")
    # Negative test: run the same validator on a genuinely incomplete copy.
    negative_test_rejected = False
    try:
        _validate_contract_columns(checked.drop(columns=["sensor_id"]), required)
    except ValueError:
        negative_test_rejected = True
    target = ensure_dir(output_dir)
    write_frame(target / "validated_dataset.csv", checked)
    report = {
        "project_id": "01",
        "status": "completed",
        "rows": int(len(checked)),
        "sensor_count": int(checked["sensor_id"].nunique()),
        "required_fields": sorted(required),
        "utc_columns": ["timestamp", "received_at", "event_time"],
        "negative_schema_test_rejected": negative_test_rejected,
        "raw_input_preserved": data.equals(original_snapshot),
        "dataset_id": metadata["dataset_id"],
        "limitations": [
            "The schema contract is for the synthetic teaching dataset.",
            "Engineering-unit ranges require a domain-approved sensor specification.",
        ],
    }
    write_json(target / "schema_report.json", report)
    return report


def project_02_message_authentication(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Demonstrate HMAC integrity and an in-memory nonce claim."""
    target = ensure_dir(output_dir)
    row = data.iloc[0]
    message = json.dumps(
        {
            "sensor_id": str(row["sensor_id"]),
            "value": float(row["value"]),
            "event_time": str(row["event_time"]),
            "sequence_number": int(row["sequence_number"]),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    # Deliberately public training-only key; never copy this pattern into production.
    demo_key = b"training-only-demo-key-not-a-production-secret"
    signature = hmac.new(demo_key, message, hashlib.sha256).hexdigest()
    valid_signature = hmac.compare_digest(
        signature, hmac.new(demo_key, message, hashlib.sha256).hexdigest()
    )
    tampered_message = message + b" "
    tampered_rejected = not hmac.compare_digest(
        signature, hmac.new(demo_key, tampered_message, hashlib.sha256).hexdigest()
    )
    nonce = f"project02-{seed}-nonce-001"
    claimed_nonces: set[str] = set()
    first_claim = nonce not in claimed_nonces
    claimed_nonces.add(nonce)
    duplicate_claim_rejected = nonce in claimed_nonces
    report = {
        "project_id": "02",
        "status": "completed",
        "valid_signature_accepted": bool(valid_signature),
        "tampered_body_rejected": bool(tampered_rejected),
        "first_nonce_claim_accepted": bool(first_claim),
        "duplicate_nonce_rejected": bool(duplicate_claim_rejected),
        "signature_algorithm": "HMAC-SHA256",
        "key_material_written": False,
        "limitations": [
            "The key is a public demonstration constant, not a secret.",
            "The nonce set is process-local and not atomic across workers.",
            "Production deployments need managed per-device secrets and a durable replay guard.",
        ],
    }
    write_json(target / "authentication_demo.json", report)
    return report


def project_03_statistical_baseline(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Run a per-sensor reference-window Robust Z-score baseline."""
    target = ensure_dir(output_dir)
    predictions, scores = score_against_reference(data)
    metrics = point_metrics(data["label"].astype(int), predictions.astype(int))
    frame = data[["sensor_id", "sample_index", "event_time", "label"]].copy()
    frame["prediction"] = predictions
    frame["absolute_anomaly_score"] = scores
    write_frame(target / "baseline_predictions.csv", frame)
    report = {
        "project_id": "03",
        "status": "completed",
        "detector": "per-sensor reference-window Robust Z-score",
        "calibration_samples_per_sensor": 150,
        "threshold": 3.5,
        "metrics": metrics,
        "seed": seed,
        "dataset_id": metadata["dataset_id"],
        "limitations": [
            "Point-level univariate baseline; it does not classify attack type.",
            "The reference window is synthetic and assumed clean by construction.",
        ],
    }
    write_json(target / "point_metrics.json", report)
    return report


def project_04_replay_timeline(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Detect replay evidence using duplicate source identity in receive order."""
    target = ensure_dir(output_dir)
    clean = generate_sensor_data(samples=1_000, seed=seed, scenario_id=f"project04-{seed}")
    replayed = apply_attack(
        clean,
        "replay",
        sensor_id="temperature-01",
        start=300,
        duration=60,
        seed=seed,
        event_id=f"project04-replay-{seed}",
    )
    prediction = replayed.duplicated(
        ["sensor_id", "source_record_id"], keep="first"
    ).astype("int8")
    metrics = event_metrics(
        replayed,
        prediction,
        tolerance_seconds=0.0,
        merge_gap_seconds=60.0,
        timeline_column="received_at",
    )
    sample = replayed.loc[
        replayed["attack_event_id"].eq(f"project04-replay-{seed}"),
        [
            "sensor_id", "event_time", "received_at", "sequence_number",
            "source_record_id", "label",
        ],
    ].copy()
    sample["prediction"] = prediction.loc[sample.index]
    write_frame(target / "replay_timeline.csv", sample)
    report = {
        "project_id": "04",
        "status": "completed",
        "replayed_rows": int(sample.shape[0]),
        "predicted_duplicate_rows": int(sample["prediction"].sum()),
        "event_metrics": metrics,
        "limitations": [
            "Duplicate source identity is a teaching signal, not a universal replay detector.",
            "Legitimate retries need an explicit idempotency policy.",
        ],
    }
    write_json(target / "replay_event_metrics.json", report)
    return report


def project_05_sensor_freezing(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Detect a frozen stream with a causal zero-change window feature."""
    target = ensure_dir(output_dir)
    clean = generate_sensor_data(samples=1_000, seed=seed, scenario_id=f"project05-{seed}")
    attacked = apply_attack(
        clean,
        "sensor_freezing",
        sensor_id="temperature-01",
        start=300,
        duration=60,
        seed=seed,
        event_id=f"project05-freeze-{seed}",
    )
    features = extract_temporal_features(attacked, window=12)
    features["prediction"] = (
        features["past_zero_change_fraction"].fillna(0.0).ge(0.75).astype("int8")
    )
    join_keys = ["sensor_id", "sample_index"]
    if "scenario_id" in features.columns and "scenario_id" in attacked.columns:
        join_keys.append("scenario_id")
    prediction_map = features[[*join_keys, "prediction"]]
    aligned = attacked.copy(deep=True)
    aligned["_source_position"] = np.arange(len(aligned), dtype=int)
    aligned = aligned.merge(
        prediction_map,
        on=join_keys,
        how="left",
        validate="one_to_one",
        sort=False,
    ).sort_values("_source_position", kind="stable")
    if aligned["prediction"].isna().any():
        raise ValueError("Freeze predictions could not be aligned to receive-order data")
    prediction = aligned["prediction"].astype("int8")
    metrics = event_metrics(
        aligned.drop(columns=["_source_position"]),
        prediction,
        tolerance_seconds=0.0,
        merge_gap_seconds=60.0,
        timeline_column="received_at",
    )
    # Attach ground truth only after feature construction for review/export.
    label_map = attacked[[*join_keys, "label"]]
    feature_output = features.merge(
        label_map,
        on=join_keys,
        how="left",
        validate="one_to_one",
        sort=False,
    )
    write_frame(target / "freeze_features.csv", feature_output)
    report = {
        "project_id": "05",
        "status": "completed",
        "window": 12,
        "zero_change_threshold": 0.75,
        "event_metrics": metrics,
        "limitations": [
            "A constant signal can be legitimate in a stable operating regime.",
            "Production logic must include operating context and sensor health status.",
        ],
    }
    write_json(target / "freeze_event_metrics.json", report)
    return report


def project_06_gradual_drift(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Demonstrate a one-sided CUSUM baseline on a synthetic drift window."""
    target = ensure_dir(output_dir)
    clean = generate_sensor_data(samples=1_000, seed=seed, scenario_id=f"project06-{seed}")
    attacked = apply_attack(
        clean,
        "gradual_drift",
        sensor_id="pressure-01",
        start=300,
        duration=60,
        intensity=12.0,
        seed=seed,
        event_id=f"project06-drift-{seed}",
    )
    stream = attacked.loc[attacked["sensor_id"].eq("pressure-01")].sort_values(
        "sample_index", kind="stable"
    )
    baseline = stream.loc[stream["sample_index"] < 200, "value"].astype(float)
    baseline_mean = float(baseline.mean())
    baseline_std = max(float(baseline.std(ddof=0)), 1e-6)
    allowance = 0.25 * baseline_std
    threshold = 5.0 * baseline_std
    state = 0.0
    cusum_values: list[float] = []
    predictions: list[int] = []
    for value in stream["value"].astype(float):
        state = max(0.0, state + float(value) - baseline_mean - allowance)
        cusum_values.append(state)
        predictions.append(int(state > threshold))
    output = stream[["sample_index", "event_time", "value", "label"]].copy()
    output["cusum"] = cusum_values
    output["prediction"] = predictions
    metrics = point_metrics(output["label"].astype(int), output["prediction"])
    write_frame(target / "cusum_drift_series.csv", output)
    report = {
        "project_id": "06",
        "status": "completed",
        "baseline_mean": baseline_mean,
        "baseline_std": baseline_std,
        "allowance": allowance,
        "decision_threshold": threshold,
        "metrics": metrics,
        "limitations": [
            "One-sided CUSUM in this example is configured for positive drift.",
            "Control limits are teaching defaults and require validation for each process.",
        ],
    }
    write_json(target / "cusum_report.json", report)
    return report


def project_07_peer_context(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Use peer residual features as statistical context, not physical causality."""
    target = ensure_dir(output_dir)
    # Feature extraction intentionally drops all ground-truth columns.
    features = extract_temporal_features(data, window=12)
    required = {"peer_residual_mean", "peer_residual_std", "deviation_from_peer_median"}
    missing = sorted(required - set(features.columns))
    if missing:
        raise ValueError(f"Peer context features are unavailable: {missing}")
    features["peer_context_flag"] = (
        features["deviation_from_peer_median"].abs().gt(2.5)
        & features["peer_sensor_count"].ge(3)
    ).astype("int8")
    summary = (
        features.groupby("sensor_id", sort=True)["peer_context_flag"]
        .sum()
        .astype(int)
        .to_dict()
    )
    # Reattach labels only after feature generation, for reporting and evaluation.
    join_keys = ["sensor_id", "sample_index"]
    if "scenario_id" in features.columns and "scenario_id" in data.columns:
        join_keys.append("scenario_id")
    label_map = data[[*join_keys, "label"]].copy()
    output = features.merge(
        label_map,
        on=join_keys,
        how="left",
        validate="one_to_one",
        sort=False,
    )
    if output["label"].isna().any():
        raise ValueError("Ground-truth labels could not be aligned to peer features")
    write_frame(
        target / "peer_context_features.csv",
        output[
            [
                "sensor_id", "sample_index", "event_time", "label",
                "peer_residual_mean", "peer_residual_std",
                "deviation_from_peer_median", "peer_context_flag",
            ]
        ],
    )
    report = {
        "project_id": "07",
        "status": "completed",
        "peer_threshold": 2.5,
        "flagged_rows_by_sensor": summary,
        "limitations": [
            "Peer residuals are statistical context, not a validated physical constraint.",
            "Correlation or peer deviation alone does not establish process causality.",
        ],
    }
    write_json(target / "peer_context_report.json", report)
    return report


def project_08_dataset_card(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Write a reproducible dataset card and cryptographic fingerprint."""
    target = ensure_dir(output_dir)
    csv_path = write_frame(target / "dataset.csv", data)
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    card = {
        **metadata,
        "sha256": digest,
        "schema_columns": list(data.columns),
        "units_by_sensor_type": (
            data[["sensor_type", "unit"]].drop_duplicates()
            .sort_values("sensor_type").to_dict(orient="records")
        ),
        "split_policy": (
            "The reference detector calibrates on the first 150 samples per sensor; "
            "evaluation follows that window. Attack labels are excluded from detector input."
        ),
        "license_note": (
            "Synthetic educational data generated by this repository; "
            "not a third-party industrial dataset."
        ),
    }
    write_json(target / "dataset_metadata.json", card)
    markdown = (
        "# Dataset Card\n\n"
        f"- Dataset ID: {metadata['dataset_id']}\n"
        f"- Seed: {seed}\n"
        f"- Rows: {len(data)}\n"
        f"- Sensors: {data['sensor_id'].nunique()}\n"
        f"- SHA-256: {digest}\n"
        "- Origin: synthetic educational data; not a physical plant measurement\n"
        "- Ground truth: label, attack_type, attack_event_id, original_value\n"
        "- Detector policy: ground-truth fields are not model features\n"
    )
    (target / "DATASET_CARD.md").write_text(markdown, encoding="utf-8")
    return {
        "project_id": "08",
        "status": "completed",
        "dataset_id": metadata["dataset_id"],
        "rows": int(len(data)),
        "sha256": digest,
        "artifacts": [str(csv_path), str(target / "dataset_metadata.json"), str(target / "DATASET_CARD.md")],
    }


def project_09_event_evaluation(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Report point and one-to-one event metrics with independent predictions."""
    target = ensure_dir(output_dir)
    predictions, scores = score_against_reference(data)
    points = point_metrics(data["label"].astype(int), predictions.astype(int))
    events = event_metrics(
        data,
        predictions.astype(int),
        tolerance_seconds=0.0,
        merge_gap_seconds=60.0,
        timeline_column="received_at",
    )
    report = {
        "project_id": "09",
        "status": "completed",
        "point_metrics": points,
        "event_metrics": events,
        "dataset_id": metadata["dataset_id"],
        "seed": seed,
        "limitations": [
            "Predictions come from a univariate reference-window baseline.",
            "The event metric implementation performs one-to-one interval matching.",
            "Synthetic event evaluation is not evidence of field performance.",
        ],
    }
    write_json(target / "event_evaluation.json", report)
    output = data[["sensor_id", "sample_index", "received_at", "label"]].copy()
    output["prediction"] = predictions
    output["absolute_score"] = scores
    write_frame(target / "event_predictions.csv", output)
    return report


def project_10_sqlite_evidence(
    output_dir: str | Path,
    *,
    seed: int,
    data: pd.DataFrame,
    metadata: dict[str, Any],
) -> dict[str, Any]:
    """Persist measurements and independent predictions, then verify a backup."""
    target = ensure_dir(output_dir)
    database_path = target / "evidence.sqlite3"
    store = SQLiteStore(database_path)
    store.initialize()
    stored_rows = store.store_dataframe(
        data,
        generator_version=str(metadata["generator_version"]),
        random_seed=seed,
    )
    experiment_id = f"small-project-10-seed-{seed}"
    experiment_config = {
        "dataset_id": metadata["dataset_id"],
        "generator_version": metadata["generator_version"],
        "detector": "reference-window Robust Z-score",
        "calibration_samples_per_sensor": 150,
        "threshold": 3.5,
        "prediction_policy": "ground truth is excluded from detector inputs",
    }
    # The detection_results table has a foreign key to experiments.
    # Register the experiment before inserting any prediction rows.
    with store.connect() as connection:
        connection.execute(
            """INSERT INTO experiments
            (experiment_id, dataset_version_id, model_version_id, split_strategy,
             random_seed, configuration_json, started_at)
            VALUES (?, NULL, NULL, ?, ?, ?, ?)""",
            (
                experiment_id,
                "per-sensor temporal calibration holdout",
                seed,
                json.dumps(experiment_config, ensure_ascii=False, sort_keys=True),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    predictions, scores = score_against_reference(data)
    prediction_rows = store.store_predictions(
        data,
        predictions.astype(int),
        anomaly_scores=scores,
        experiment_id=experiment_id,
    )
    backup_path = store.backup(target / "evidence-backup.sqlite3")
    restored = SQLiteStore(backup_path)
    restored.initialize()
    with store.connect() as connection:
        experiment_rows = int(
            connection.execute(
                "SELECT COUNT(*) FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchone()[0]
        )
    with restored.connect() as connection:
        restored_experiments = int(
            connection.execute(
                "SELECT COUNT(*) FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchone()[0]
        )
    report = {
        "project_id": "10",
        "status": "completed",
        "stored_measurements": store.measurement_count(),
        "stored_measurements_returned": stored_rows,
        "stored_predictions": store.detection_count(),
        "stored_predictions_returned": prediction_rows,
        "experiment_id": experiment_id,
        "experiment_rows": experiment_rows,
        "restored_experiments": restored_experiments,
        "restored_measurements": restored.measurement_count(),
        "restored_predictions": restored.detection_count(),
        "database_health": restored.health_check(),
        "backup_path": str(backup_path),
        "limitations": [
            "This is a local SQLite evidence store.",
            "Encryption, off-host backup, retention, restore drills and disaster recovery are deployment tasks.",
        ],
    }
    if report["restored_measurements"] != report["stored_measurements"]:
        raise RuntimeError("SQLite backup did not preserve measurement count")
    if report["restored_predictions"] != report["stored_predictions"]:
        raise RuntimeError("SQLite backup did not preserve prediction count")
    if report["restored_experiments"] != report["experiment_rows"]:
        raise RuntimeError("SQLite backup did not preserve experiment record")
    write_json(target / "sqlite_evidence_report.json", report)
    return report

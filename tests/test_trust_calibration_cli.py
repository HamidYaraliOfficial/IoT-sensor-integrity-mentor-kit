"""CLI tests for registered trust-calibration drift window evaluation."""
from __future__ import annotations

import csv
import hashlib
import json

import numpy as np
import pytest

from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.detection import (
    fit_calibrated_sensor_trust_policy,
    predict_sensor_trust_policy,
)
from iot_sensor_integrity.monitoring import trust_calibration_cli
from iot_sensor_integrity.registry import ModelArtifactRegistry, register_sensor_trust_policy


_FEATURES = (
    "freshness",
    "signal_quality",
    "physical_consistency",
    "history_reliability",
)
_COLUMNS = (
    "model_name",
    "model_version",
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
    "calibrated_trust_probability",
    "label",
    "message_authentic",
)


def _split(prefix: str):
    labels = np.tile(np.asarray([0, 0, 0, 0, 1, 1, 1, 1], dtype=np.int8), 4)
    indices = np.arange(len(labels))
    jitter = (indices % 4) * 0.006
    negative = labels == 0
    values = {
        "freshness": np.where(negative, 0.18, 0.88) + jitter,
        "signal_quality": np.where(negative, 0.24, 0.92) + jitter,
        "physical_consistency": np.where(negative, 0.20, 0.94) + jitter,
        "history_reliability": np.where(negative, 0.16, 0.86) + jitter,
    }
    authentic = np.ones(len(labels), dtype=bool)
    authentic[np.arange(0, len(labels), 8)] = False
    features = {
        **{key: np.clip(value, 0.0, 1.0) for key, value in values.items()},
        "message_authentic": authentic,
    }
    groups = np.repeat([f"{prefix}-sensor-{index}" for index in range(4)], 8)
    return features, labels, groups


def _registered_policy(tmp_path):
    arguments = {}
    for split_name in ("weight_fit", "calibration", "operating", "holdout"):
        features, labels, groups = _split(split_name)
        arguments[f"{split_name}_features"] = features
        arguments[f"{split_name}_labels"] = labels
        arguments[f"{split_name}_group_ids"] = groups
    policy = fit_calibrated_sensor_trust_policy(
        **arguments,
        max_false_accept_rate=0.0,
        min_trusted_recall=0.80,
    )
    registry_dir = tmp_path / "registry"
    registry = ModelArtifactRegistry(registry_dir)
    record = register_sensor_trust_policy(
        registry,
        policy,
        model_name="sensor-trust",
        version="1.0.0",
        dataset_fingerprint=hashlib.sha256(b"dataset-bundle-v1").hexdigest(),
        label_policy_fingerprint=hashlib.sha256(b"label-policy-v1").hexdigest(),
    )
    features, labels, _groups = _split("holdout")
    prediction = predict_sensor_trust_policy(features, policy)
    return registry_dir, record, features, labels, prediction


def _write_evaluation_csv(
    path,
    *,
    record,
    features,
    labels,
    probabilities,
    override: dict[int, dict[str, str]] | None = None,
    headers=_COLUMNS,
):
    rows = []
    for index, probability in enumerate(probabilities):
        row = {
            "model_name": "sensor-trust",
            "model_version": "1.0.0",
            "policy_sha256": record["sha256"],
            "dataset_fingerprint": record["dataset_fingerprint"],
            "label_policy_fingerprint": record["tags"]["label_policy_fingerprint"],
            "calibrated_trust_probability": repr(float(probability)),
            "label": str(int(labels[index])),
            "message_authentic": str(bool(features["message_authentic"][index])).lower(),
        }
        if override and index in override:
            row.update(override[index])
        rows.append(row)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(headers))
        writer.writeheader()
        writer.writerows(rows)
    return path


def _args(registry_dir, csv_path, db_path, *extra):
    return [
        "--model-name", "sensor-trust",
        "--model-version", "1.0.0",
        "--model-registry-dir", str(registry_dir),
        "--window-id", "plant-a-window-0001",
        "--evaluation-csv", str(csv_path),
        "--sqlite-path", str(db_path),
        "--observed-at", "2026-12-22T12:00:00+00:00",
        *extra,
    ]


def test_trust_monitor_cli_persists_window_bound_to_exact_registered_policy(
    tmp_path, capsys
) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    csv_path = _write_evaluation_csv(
        tmp_path / "window.csv",
        record=record,
        features=features,
        labels=labels,
        probabilities=prediction["calibrated_trust_probability"],
    )
    db_path = tmp_path / "trust-monitor.sqlite3"

    exit_code = trust_calibration_cli.main(_args(registry_dir, csv_path, db_path))
    output = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert output["storage_status"] == "stored"
    report = output["report"]
    assert report["model_name"] == "sensor-trust"
    assert report["policy_sha256"] == record["sha256"]
    assert report["dataset_fingerprint"] == record["dataset_fingerprint"]
    assert report["label_policy_fingerprint"] == record["tags"]["label_policy_fingerprint"]
    assert report["window_id"] == "plant-a-window-0001"
    assert output["monitoring_id"] > 0

    store = SQLiteStore(db_path)
    try:
        history = store.trust_calibration_history()
        assert len(history) == 1
        assert history[0]["policy_sha256"] == record["sha256"]
        assert history[0]["status"] == report["status"]
    finally:
        store.close()


def test_trust_monitor_cli_returns_nonzero_after_persisting_degraded_window(
    tmp_path, capsys
) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    degraded = prediction["calibrated_trust_probability"].copy()
    authenticated = features["message_authentic"]
    degraded[authenticated] = 1.0 - degraded[authenticated]
    csv_path = _write_evaluation_csv(
        tmp_path / "degraded.csv",
        record=record,
        features=features,
        labels=labels,
        probabilities=degraded,
    )
    db_path = tmp_path / "degraded.sqlite3"

    exit_code = trust_calibration_cli.main(
        _args(
            registry_dir,
            csv_path,
            db_path,
            "--max-brier-degradation", "0",
            "--max-log-loss-degradation", "0",
            "--max-expected-calibration-error", "0",
            "--max-false-accept-increase", "0",
            "--max-trusted-recall-drop", "0",
            "--fail-on-non-ok",
        )
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert output["storage_status"] == "stored"
    assert output["report"]["status"] == "alert"

    store = SQLiteStore(db_path)
    try:
        assert store.trust_calibration_count() == 1
    finally:
        store.close()


def test_trust_monitor_cli_records_insufficient_window_as_non_ok(tmp_path, capsys) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    short_features = {
        key: values[:3] for key, values in features.items()
    }
    csv_path = _write_evaluation_csv(
        tmp_path / "short.csv",
        record=record,
        features=short_features,
        labels=labels[:3],
        probabilities=prediction["calibrated_trust_probability"][:3],
    )
    db_path = tmp_path / "short.sqlite3"

    exit_code = trust_calibration_cli.main(
        _args(
            registry_dir,
            csv_path,
            db_path,
            "--min-window-samples", "16",
            "--fail-on-non-ok",
        )
    )
    output = json.loads(capsys.readouterr().out)
    assert exit_code == 2
    assert output["report"]["status"] == "insufficient_samples"


def test_trust_monitor_cli_rejects_csv_with_wrong_policy_identity_before_storage(
    tmp_path, capsys
) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    csv_path = _write_evaluation_csv(
        tmp_path / "wrong-identity.csv",
        record=record,
        features=features,
        labels=labels,
        probabilities=prediction["calibrated_trust_probability"],
        override={0: {"policy_sha256": "0" * 64}},
    )
    db_path = tmp_path / "rejected.sqlite3"

    exit_code = trust_calibration_cli.main(_args(registry_dir, csv_path, db_path))
    error = json.loads(capsys.readouterr().err)
    assert exit_code == 1
    assert error == {"status": "error", "error_type": "ValueError"}
    assert not db_path.exists()


def test_trust_monitor_cli_fails_closed_for_tampered_registered_policy(
    tmp_path, capsys
) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    csv_path = _write_evaluation_csv(
        tmp_path / "tampered.csv",
        record=record,
        features=features,
        labels=labels,
        probabilities=prediction["calibrated_trust_probability"],
    )
    artifact_path = registry_dir / record["artifact_path"]
    artifact_path.write_bytes(b"x" * record["size_bytes"])
    db_path = tmp_path / "tampered.sqlite3"

    exit_code = trust_calibration_cli.main(_args(registry_dir, csv_path, db_path))
    error = json.loads(capsys.readouterr().err)
    assert exit_code == 1
    assert error["status"] == "error"
    assert error["error_type"] in {"ValueError", "RuntimeError"}
    assert not db_path.exists()


def test_trust_monitor_cli_rejects_duplicate_csv_headers_and_row_overflow(
    tmp_path, capsys
) -> None:
    registry_dir, record, features, labels, prediction = _registered_policy(tmp_path)
    csv_path = tmp_path / "duplicate.csv"
    csv_path.write_text(
        "model_name,model_name\n" + "sensor-trust,sensor-trust\n",
        encoding="utf-8",
    )
    result = trust_calibration_cli.main(_args(registry_dir, csv_path, tmp_path / "db.sqlite3"))
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["error_type"] == "ValueError"

    csv_path = _write_evaluation_csv(
        tmp_path / "overflow.csv",
        record=record,
        features=features,
        labels=labels,
        probabilities=prediction["calibrated_trust_probability"],
    )
    result = trust_calibration_cli.main(
        _args(registry_dir, csv_path, tmp_path / "db2.sqlite3", "--max-rows", "10")
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 1
    assert error["error_type"] == "ValueError"

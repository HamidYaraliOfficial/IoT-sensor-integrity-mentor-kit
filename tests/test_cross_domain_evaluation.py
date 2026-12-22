"""Tests for leakage-aware source-to-target online evaluation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.cli.main import main
from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.evaluation.cross_domain import run_cross_domain_online_evaluation


def _frames():
    rng = np.random.default_rng(42)
    source = pd.DataFrame({
        "sensor_id": ["source-pressure"] * 100,
        "value": rng.normal(100.0, 0.8, 100),
        "label": np.zeros(100, dtype=np.int8),
    })
    values = rng.normal(100.0, 0.8, 80)
    values[50:56] += 12.0
    event_time = pd.date_range("2026-01-01", periods=80, freq="min", tz="UTC")
    target = pd.DataFrame({
        "record_id": [f"target-{i:04d}" for i in range(80)],
        "sensor_id": ["target-pressure"] * 80,
        "value": values,
        "event_time": event_time,
        "received_at": event_time + pd.to_timedelta(1, unit="s"),
        "scenario_id": ["target-run-01"] * 80,
    })
    truth = pd.DataFrame({
        "record_id": target["record_id"],
        "label": [1 if 50 <= i < 56 else 0 for i in range(80)],
        "attack_event_id": ["target-event-01" if 50 <= i < 56 else None for i in range(80)],
    })
    return source, target, truth


def _evaluate(source, target, truth):
    return run_cross_domain_online_evaluation(
        source,
        target,
        truth,
        source_dataset_id="iot-source-v1",
        target_dataset_id="process-target-v1",
        source_domain="IoT sensor simulation",
        target_domain="chemical process benchmark",
        source_license="CC0-1.0",
        target_license="CC0-1.0",
        source_citation="Synthetic test fixture (not a research result)",
        target_citation="Synthetic test fixture (not a research result)",
        sensor_mapping={"target-pressure": "source-pressure"},
        config=OnlineDetectorConfig(
            min_reference_samples=30,
            zscore_threshold=3.0,
            ewma_threshold=3.0,
            cusum_threshold=4.0,
            min_votes=1,
        ),
    )


def test_cross_domain_runner_uses_source_reference_and_reports_both_metric_levels():
    source, target, truth = _frames()
    report = _evaluate(source, target, truth)

    assert report["scope"] == "source_healthy_calibration_to_target_holdout"
    assert report["transfer_axes"] == ["cross_domain", "cross_dataset"]
    assert report["ground_truth_used_for_fit_or_prediction"] is False
    assert report["source"]["dataset_id"] != report["target"]["dataset_id"]
    assert report["source"]["canonical_frame_sha256"]
    assert report["target"]["measurements_sha256"]
    assert report["prediction_sha256"]
    assert report["target"]["scored_count"] == len(target)
    assert "f1" in report["point_metrics"]
    assert "event_f1" in report["event_metrics"]
    assert report["per_sensor"]["target-pressure"]["source_reference_sensor_id"] == "source-pressure"


def test_cross_domain_predictions_do_not_change_when_target_labels_change():
    source, target, truth = _frames()
    first = _evaluate(source, target, truth)
    changed_truth = truth.copy()
    changed_truth["label"] = 0
    changed_truth["attack_event_id"] = None
    second = _evaluate(source, target, changed_truth)

    assert first["prediction_sha256"] == second["prediction_sha256"]
    assert first["point_metrics"] != second["point_metrics"]


def test_cross_domain_rejects_non_healthy_source_reference():
    source, target, truth = _frames()
    source.loc[0, "label"] = 1

    with pytest.raises(ValueError, match="healthy labels only"):
        _evaluate(source, target, truth)


def test_cross_domain_rejects_identical_domain_dataset_and_device():
    source, target, truth = _frames()
    with pytest.raises(ValueError, match="must differ by domain, dataset, or explicitly identified device"):
        run_cross_domain_online_evaluation(
            source,
            target,
            truth,
            source_dataset_id="same",
            target_dataset_id="same",
            source_domain="domain-a",
            target_domain="domain-a",
            source_device_id="machine-01",
            target_device_id="machine-01",
            source_license="CC0",
            target_license="CC0",
            source_citation="source",
            target_citation="target",
            sensor_mapping={"target-pressure": "source-pressure"},
        )


def test_cross_device_holdout_can_use_same_dataset_and_domain():
    source, target, truth = _frames()
    report = run_cross_domain_online_evaluation(
        source,
        target,
        truth,
        source_dataset_id="piade-v1",
        target_dataset_id="piade-v1",
        source_domain="industrial packaging process",
        target_domain="industrial packaging process",
        source_device_id="machine-s1",
        target_device_id="machine-s2",
        source_license="CC-BY-4.0",
        target_license="CC-BY-4.0",
        source_citation="PIADE dataset DOI:10.5281/zenodo.7071747",
        target_citation="PIADE dataset DOI:10.5281/zenodo.7071747",
        sensor_mapping={"target-pressure": "source-pressure"},
        config=OnlineDetectorConfig(min_reference_samples=30),
    )
    assert report["transfer_axes"] == ["cross_device"]
    assert report["source"]["dataset_id"] == report["target"]["dataset_id"]


def test_cross_domain_requires_complete_semantic_sensor_mapping():
    source, target, truth = _frames()
    with pytest.raises(ValueError, match="cover target sensors exactly"):
        run_cross_domain_online_evaluation(
            source,
            target,
            truth,
            source_dataset_id="iot-source-v1",
            target_dataset_id="process-target-v1",
            source_domain="IoT",
            target_domain="process control",
            source_license="CC0",
            target_license="CC0",
            source_citation="source",
            target_citation="target",
            sensor_mapping={},
        )


def test_cross_domain_rejects_mismatched_target_truth_records():
    source, target, truth = _frames()
    truth = truth.iloc[:-1].copy()

    with pytest.raises(ValueError, match="same record_id"):
        _evaluate(source, target, truth)


def test_cross_domain_rejects_insufficient_source_reference_samples():
    source, target, truth = _frames()
    source = source.iloc[:10].copy()

    with pytest.raises(ValueError, match="at least 30"):
        _evaluate(source, target, truth)


def test_cross_domain_rejects_ground_truth_fields_in_target_measurements():
    source, target, truth = _frames()
    target["label"] = truth["label"]

    with pytest.raises(ValueError, match="must not contain ground-truth fields"):
        _evaluate(source, target, truth)



def test_cross_domain_cli_writes_hash_manifest_and_metrics(tmp_path):
    source, target, truth = _frames()
    source_path = tmp_path / "source.csv"
    target_path = tmp_path / "target.csv"
    truth_path = tmp_path / "truth.csv"
    mapping_path = tmp_path / "mapping.json"
    output_path = tmp_path / "report.json"
    source.to_csv(source_path, index=False)
    target.to_csv(target_path, index=False)
    truth.to_csv(truth_path, index=False)
    mapping_path.write_text(
        '{"target-pressure": "source-pressure"}',
        encoding="utf-8",
    )

    result = main([
        "cross-domain-evaluate",
        "--source-reference", str(source_path),
        "--target-measurements", str(target_path),
        "--target-ground-truth", str(truth_path),
        "--sensor-mapping-json", str(mapping_path),
        "--source-dataset-id", "iot-source-v1",
        "--target-dataset-id", "process-target-v1",
        "--source-domain", "IoT sensor simulation",
        "--target-domain", "chemical process benchmark",
        "--source-license", "CC0-1.0",
        "--target-license", "CC0-1.0",
        "--source-citation", "source fixture",
        "--target-citation", "target fixture",
        "--min-votes", "1",
        "--output", str(output_path),
    ])

    assert result == 0
    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["input_files"]["source_reference"]["sha256"]
    assert report["input_files"]["target_measurements"]["sha256"]
    assert report["input_files"]["target_ground_truth"]["sha256"]
    assert report["input_files"]["sensor_mapping_json"]["sha256"]
    assert report["ground_truth_used_for_fit_or_prediction"] is False
    assert "event_f1" in report["event_metrics"]
    assert report["outputs"]["report_markdown"] == "report.md"
    assert report["outputs"]["run_manifest"] == "report_manifest.json"

    markdown = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Cross-Domain Evaluation Report" in markdown
    assert "Point-level metrics" in markdown
    assert "Event-level metrics" in markdown
    assert "Per-sensor transfer mapping" in markdown

    manifest = json.loads(
        (tmp_path / "report_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["schema_version"] == 1
    assert manifest["manifest_self_hash"] is None
    assert manifest["prediction_sha256"] == report["prediction_sha256"]
    assert set(manifest["inputs"]) == {
        "source_reference",
        "target_measurements",
        "target_ground_truth",
        "sensor_mapping_json",
    }
    assert set(manifest["artifacts"]) == {"report_json", "report_markdown"}
    for entry in [*manifest["inputs"].values(), *manifest["artifacts"].values()]:
        artifact_path = Path(entry["path"])
        assert artifact_path.is_file()
        assert entry["size_bytes"] == artifact_path.stat().st_size
        assert entry["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()

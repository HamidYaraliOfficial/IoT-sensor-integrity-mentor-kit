"""Tests for preparing PIADE machine-separated data for cross-device validation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from iot_sensor_integrity.cli.main import main
from iot_sensor_integrity.detection.online import OnlineDetectorConfig
from iot_sensor_integrity.evaluation.cross_domain import run_cross_domain_online_evaluation
from iot_sensor_integrity.evaluation.piade import prepare_piade_cross_device_frames


def _piade_fixture():
    base = pd.Timestamp("2022-01-01T00:00:00Z")
    rows = []
    for device, count in (("s_1", 45), ("s_2", 28)):
        for index in range(count):
            if device == "s_1":
                state = "production"
                alarm = ""
            elif 10 <= index < 14:
                state = "downtime"
                alarm = "ALARM-01"
            elif 14 <= index < 17:
                state = "performance_loss"
                alarm = "ALARM-02"
            elif index == 17:
                state = "scheduled_downtime"
                alarm = "PLANNED"
            else:
                state = "production"
                alarm = ""
            start = base + pd.Timedelta(minutes=5 * index)
            rows.append({
                "interval_start": start,
                "equipment_ID": device,
                "alarm": alarm,
                "type": state,
                "start": start,
                "end": start + pd.Timedelta(minutes=5),
                "elapsed": 300,
                "pi": 1000.0 + index,
                "po": 990.0 + index,
                "speed": 120.0 + index,
            })
    return pd.DataFrame(rows)


def test_piade_adapter_emits_separate_source_target_and_operational_truth():
    raw = _piade_fixture()
    source, target, truth, mapping, meta = prepare_piade_cross_device_frames(
        raw, source_device_id="s_1", target_device_id="s_2"
    )

    assert set(source["sensor_id"]) == {"s_1.pi", "s_1.po", "s_1.speed"}
    assert set(target["sensor_id"]) == {"s_2.pi", "s_2.po", "s_2.speed"}
    assert set(mapping.items()) == {
        ("s_2.pi", "s_1.pi"), ("s_2.po", "s_1.po"), ("s_2.speed", "s_1.speed")
    }
    assert len(source) == 45 * 3
    assert len(target) == 28 * 3
    assert len(truth) == len(target)
    assert truth["label"].sum() == 7 * 3
    assert truth.loc[truth["record_id"].str.contains(":17:"), "label"].eq(0).all()
    assert meta["doi"] == "10.5281/zenodo.7071747"
    assert meta["record_url"] == "https://zenodo.org/records/7071747"
    assert meta["label_semantics"].startswith("operational impairment")
    assert meta["target_event_count"] == 2

    report = run_cross_domain_online_evaluation(
        source,
        target,
        truth,
        source_dataset_id=meta["dataset_id"],
        target_dataset_id=meta["dataset_id"],
        source_domain=meta["domain"],
        target_domain=meta["domain"],
        source_device_id=meta["source_device_id"],
        target_device_id=meta["target_device_id"],
        source_license=meta["license"],
        target_license=meta["license"],
        source_citation="Tosato et al. (2022), PIADE, DOI 10.5281/zenodo.7071747",
        target_citation="Tosato et al. (2022), PIADE, DOI 10.5281/zenodo.7071747",
        sensor_mapping=mapping,
        config=OnlineDetectorConfig(min_reference_samples=30),
    )
    assert report["transfer_axes"] == ["cross_device"]
    assert report["source"]["dataset_id"] == report["target"]["dataset_id"]


def test_piade_adapter_requires_distinct_and_present_devices():
    raw = _piade_fixture()
    with pytest.raises(ValueError, match="must differ"):
        prepare_piade_cross_device_frames(raw, source_device_id="s_1", target_device_id="s_1")
    with pytest.raises(ValueError, match="must exist"):
        prepare_piade_cross_device_frames(raw, source_device_id="s_1", target_device_id="s_9")


def test_piade_adapter_rejects_unknown_channel_and_invalid_state_policy():
    raw = _piade_fixture()
    with pytest.raises(ValueError, match="channels are missing"):
        prepare_piade_cross_device_frames(
            raw, source_device_id="s_1", target_device_id="s_2", channels=("temperature",)
        )
    with pytest.raises(ValueError, match="must be non-empty and disjoint"):
        prepare_piade_cross_device_frames(
            raw, source_device_id="s_1", target_device_id="s_2",
            healthy_states=("production",), impairment_states=("production",)
        )


def test_piade_adapter_rejects_insufficient_source_reference_for_channel():
    raw = _piade_fixture()
    with pytest.raises(ValueError, match="at least 50"):
        prepare_piade_cross_device_frames(
            raw, source_device_id="s_1", target_device_id="s_2",
            min_reference_samples=50
        )


def test_piade_prepare_cli_writes_three_inputs_and_hash_manifest(tmp_path):
    raw_path = tmp_path / "piade_raw.csv"
    output_dir = tmp_path / "prepared"
    _piade_fixture().to_csv(raw_path, index=False)

    assert main([
        "piade-prepare",
        "--raw-csv", str(raw_path),
        "--source-device-id", "s_1",
        "--target-device-id", "s_2",
        "--output-dir", str(output_dir),
        "--min-reference-samples", "30",
    ]) == 0

    source_path = output_dir / "source_reference.csv"
    target_path = output_dir / "target_measurements.csv"
    truth_path = output_dir / "target_ground_truth.csv"
    mapping_path = output_dir / "sensor_mapping.json"
    manifest_path = output_dir / "piade_preparation_manifest.json"
    assert source_path.is_file() and target_path.is_file()
    assert truth_path.is_file() and mapping_path.is_file() and manifest_path.is_file()

    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert mapping["s_2.speed"] == "s_1.speed"
    assert manifest["raw_dataset"]["raw_csv_sha256"]
    assert manifest["outputs"]["source_reference"]["sha256"]
    assert manifest["outputs"]["target_measurements"]["rows"] == 28 * 3
    assert manifest["label_policy"]["meaning"] == "operational impairment, not cybersecurity attack"



def test_piade_evaluate_cli_runs_complete_cross_device_protocol(tmp_path):
    raw_path = tmp_path / "piade_raw.csv"
    output_path = tmp_path / "piade_report.json"
    _piade_fixture().to_csv(raw_path, index=False)

    assert main([
        "piade-evaluate",
        "--raw-csv", str(raw_path),
        "--source-device-id", "s_1",
        "--target-device-id", "s_2",
        "--min-reference-samples", "30",
        "--min-votes", "1",
        "--output", str(output_path),
    ]) == 0

    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["dataset"]["doi"] == "10.5281/zenodo.7071747"
    assert report["dataset"]["raw_csv_sha256"]
    assert report["transfer_axes"] == ["cross_device"]
    assert report["ground_truth_used_for_fit_or_prediction"] is False
    assert report["reproducibility"]["target_labels_used_for_fit_or_prediction"] is False
    assert report["label_policy"]["meaning"] == "operational impairment, not cybersecurity attack"
    assert report["derived_inputs"]["target_measurements"]["rows"] == 28 * 3
    assert "event_f1" in report["event_metrics"]
    assert report["outputs"]["report_markdown"] == "piade_report.md"
    assert report["outputs"]["run_manifest"] == "piade_report_manifest.json"

    markdown = (tmp_path / "piade_report.md").read_text(encoding="utf-8")
    assert "PIADE Cross-Device Evaluation Report" in markdown
    assert "operational impairment, not cybersecurity attack" in markdown

    manifest = json.loads(
        (tmp_path / "piade_report_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["manifest_type"] == "iot-sensor-integrity-cross-domain-evaluation"
    assert manifest["dataset"]["raw_csv_sha256"] if "dataset" in manifest else manifest["inputs"]["raw_csv"]["sha256"]
    assert set(manifest["inputs"]) == {"raw_csv"}
    assert set(manifest["artifacts"]) == {"report_json", "report_markdown"}
    for entry in [*manifest["inputs"].values(), *manifest["artifacts"].values()]:
        artifact_path = Path(entry["path"])
        assert artifact_path.is_file()
        assert entry["size_bytes"] == artifact_path.stat().st_size
        assert entry["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()

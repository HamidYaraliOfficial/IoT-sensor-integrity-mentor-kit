"""CLI-level tests for the single-sensor point-evaluation report bundle."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from iot_sensor_integrity.cli.main import main


def test_evaluate_command_writes_json_markdown_and_hash_manifest(tmp_path):
    csv_path = tmp_path / "measurements.csv"
    output_path = tmp_path / "point_report.json"
    values = [10.0 + (index % 3) * 0.1 for index in range(19)] + [80.0]
    rows = [
        {
            "sensor_id": "sensor-a",
            "value": value,
            "label": 1 if index == 19 else 0,
        }
        for index, value in enumerate(values)
    ]
    rows.extend(
        {
            "sensor_id": "sensor-b",
            "value": 20.0 + (index % 4) * 0.1,
            "label": 0,
        }
        for index in range(20)
    )
    pd.DataFrame(rows).to_csv(csv_path, index=False)

    exit_code = main(
        [
            "evaluate",
            str(csv_path),
            "--sensor-id",
            "sensor-a",
            "--threshold",
            "3.5",
            "--output",
            str(output_path),
        ]
    )
    assert exit_code == 0

    markdown_path = output_path.with_suffix(".md")
    manifest_path = output_path.with_name("point_report_manifest.json")
    assert output_path.is_file()
    assert markdown_path.is_file()
    assert manifest_path.is_file()

    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["evaluation_type"] == "single-sensor-point-level"
    assert report["evaluation_configuration"]["sensor_id"] == "sensor-a"
    assert report["evaluation_configuration"]["total_input_rows"] == 40
    assert report["evaluation_configuration"]["sensor_rows"] == 20
    assert report["evaluation_configuration"]["event_metrics_computed"] is False
    assert "f1" in report["point_metrics"]

    markdown = markdown_path.read_text(encoding="utf-8")
    assert "Single-Sensor Point-Level Evaluation" in markdown
    assert "Point-level metrics" in markdown
    assert "Event-level detection" in markdown

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["manifest_type"] == "iot-sensor-integrity-point-evaluation"
    assert manifest["manifest_self_hash"] is None
    assert manifest["input"]["sha256"] == hashlib.sha256(csv_path.read_bytes()).hexdigest()
    assert manifest["input"]["size_bytes"] == csv_path.stat().st_size
    assert set(manifest["artifacts"]) == {"report_json", "report_markdown"}
    for artifact in manifest["artifacts"].values():
        artifact_path = Path(artifact["path"])
        assert artifact_path.is_file()
        assert artifact["size_bytes"] == artifact_path.stat().st_size
        assert artifact["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()


def test_evaluate_command_fails_for_missing_required_columns(tmp_path):
    csv_path = tmp_path / "incomplete.csv"
    pd.DataFrame({"sensor_id": ["sensor-a"], "value": [1.0]}).to_csv(
        csv_path, index=False
    )
    try:
        main(["evaluate", str(csv_path), "--sensor-id", "sensor-a"])
    except SystemExit as exc:
        assert "label" in str(exc)
    else:
        raise AssertionError("an incomplete evaluation CSV must be rejected")


def test_evaluate_command_computes_event_metrics_when_requested(tmp_path):
    csv_path = tmp_path / "events.csv"
    output_path = tmp_path / "event_report.json"
    start = pd.Timestamp("2026-01-01T00:00:00Z")
    values = [10.0 + (index % 3) * 0.1 for index in range(19)]
    values.extend([80.0, 81.0, 82.0])
    values.extend([10.0, 10.1])
    rows = []
    for index, value in enumerate(values):
        is_attack = 19 <= index <= 21
        rows.append({
            "sensor_id": "sensor-a",
            "value": value,
            "label": int(is_attack),
            "event_time": (start + pd.Timedelta(value=index, unit="s")).isoformat(),
            "attack_event_id": "event-001" if is_attack else None,
            "attack_type": "false_data_injection" if is_attack else None,
        })
    pd.DataFrame(rows).to_csv(csv_path, index=False)

    exit_code = main([
        "evaluate",
        str(csv_path),
        "--sensor-id", "sensor-a",
        "--event-level",
        "--event-tolerance-seconds", "1",
        "--event-merge-gap-seconds", "0",
        "--output", str(output_path),
    ])
    assert exit_code == 0

    report = json.loads(output_path.read_text(encoding="utf-8"))
    assert report["evaluation_type"] == "single-sensor-point-and-event-level"
    assert report["evaluation_configuration"]["event_metrics_computed"] is True
    assert report["evaluation_configuration"]["metric_level"] == "point_and_event"
    assert report["event_metrics"]["event_count"] == 1
    assert report["event_metrics"]["detected_events"] == 1
    assert report["event_metrics"]["missed_events"] == 0
    assert report["event_metrics"]["event_f1"] == 1.0

    markdown = output_path.with_suffix(".md").read_text(encoding="utf-8")
    assert "Event-level detection" in markdown
    assert "mean detection delay seconds" in markdown

    manifest_path = output_path.with_name("event_report_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["manifest_type"] == "iot-sensor-integrity-point-event-evaluation"
    assert manifest["evaluation_configuration"]["event_metrics_computed"] is True
    for artifact in manifest["artifacts"].values():
        artifact_path = Path(artifact["path"])
        assert artifact["size_bytes"] == artifact_path.stat().st_size
        assert artifact["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()


def test_evaluate_event_level_requires_event_columns_and_complete_event_ids(tmp_path):
    csv_path = tmp_path / "incomplete_events.csv"
    output_path = tmp_path / "event_report.json"
    pd.DataFrame({
        "sensor_id": ["sensor-a", "sensor-a"],
        "value": [10.0, 80.0],
        "label": [0, 1],
    }).to_csv(csv_path, index=False)

    try:
        main([
            "evaluate", str(csv_path),
            "--sensor-id", "sensor-a",
            "--event-level",
            "--output", str(output_path),
        ])
    except SystemExit as exc:
        assert "event_time" in str(exc)
        assert "attack_event_id" in str(exc)
    else:
        raise AssertionError("event-level evaluation must reject missing event columns")

    pd.DataFrame({
        "sensor_id": ["sensor-a", "sensor-a"],
        "value": [10.0, 80.0],
        "label": [0, 1],
        "event_time": [
            "2026-01-01T00:00:00Z",
            "2026-01-01T00:00:01Z",
        ],
        "attack_event_id": [None, None],
    }).to_csv(csv_path, index=False)
    try:
        main([
            "evaluate", str(csv_path),
            "--sensor-id", "sensor-a",
            "--event-level",
            "--output", str(output_path),
        ])
    except SystemExit as exc:
        assert "every row with label=1" in str(exc)
    else:
        raise AssertionError("event-level evaluation must reject missing positive event IDs")



def test_evaluate_command_uses_separate_reference_csv_and_hashes_it(tmp_path):
    csv_path = tmp_path / "evaluation.csv"
    reference_path = tmp_path / "healthy_reference.csv"
    output_path = tmp_path / "reference_report.json"

    reference_rows = [
        {
            "sensor_id": "calibration-sensor",
            "value": 10.0 + (index % 3) * 0.1,
        }
        for index in range(30)
    ]
    pd.DataFrame(reference_rows).to_csv(reference_path, index=False)

    evaluation_values = [10.0 + (index % 3) * 0.1 for index in range(19)] + [80.0]
    evaluation_rows = [
        {
            "sensor_id": "sensor-a",
            "value": value,
            "label": int(index == 19),
        }
        for index, value in enumerate(evaluation_values)
    ]
    pd.DataFrame(evaluation_rows).to_csv(csv_path, index=False)

    exit_code = main([
        "evaluate",
        str(csv_path),
        "--sensor-id", "sensor-a",
        "--reference-csv", str(reference_path),
        "--reference-sensor-id", "calibration-sensor",
        "--threshold", "3.5",
        "--output", str(output_path),
    ])
    assert exit_code == 0

    report = json.loads(output_path.read_text(encoding="utf-8"))
    config = report["evaluation_configuration"]
    assert config["calibration_source"] == "separate_reference_csv"
    assert config["reference_validation"] == "schema_and_path_checks_only"
    assert config["detector"] == "robust_reference_zscore"
    assert config["reference_sensor_id"] == "calibration-sensor"
    assert report["point_metrics"]["tp"] == 1
    assert report["point_metrics"]["fp"] == 0

    expected_hash = hashlib.sha256(reference_path.read_bytes()).hexdigest()
    assert report["reference_input"]["sha256"] == expected_hash
    assert report["reference_input"]["size_bytes"] == reference_path.stat().st_size

    manifest_path = output_path.with_name("reference_report_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["reference_input"]["sha256"] == expected_hash
    assert manifest["evaluation_configuration"]["calibration_source"] == (
        "separate_reference_csv"
    )
    for artifact in manifest["artifacts"].values():
        artifact_path = Path(artifact["path"])
        assert artifact["size_bytes"] == artifact_path.stat().st_size
        assert artifact["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()


def test_evaluate_reference_csv_must_be_separate_and_have_required_columns(tmp_path):
    csv_path = tmp_path / "evaluation.csv"
    pd.DataFrame({
        "sensor_id": ["sensor-a"],
        "value": [10.0],
        "label": [0],
    }).to_csv(csv_path, index=False)

    try:
        main([
            "evaluate", str(csv_path),
            "--sensor-id", "sensor-a",
            "--reference-csv", str(csv_path),
        ])
    except SystemExit as exc:
        assert "must be separate" in str(exc)
    else:
        raise AssertionError("the evaluation CSV must not be reused as reference")

    reference_path = tmp_path / "invalid_reference.csv"
    pd.DataFrame({"value": [10.0]}).to_csv(reference_path, index=False)
    try:
        main([
            "evaluate", str(csv_path),
            "--sensor-id", "sensor-a",
            "--reference-csv", str(reference_path),
        ])
    except SystemExit as exc:
        assert "sensor_id" in str(exc)
    else:
        raise AssertionError("reference CSV without sensor_id must be rejected")


def test_reference_sensor_id_requires_reference_csv(tmp_path):
    csv_path = tmp_path / "evaluation.csv"
    pd.DataFrame({
        "sensor_id": ["sensor-a"],
        "value": [10.0],
        "label": [0],
    }).to_csv(csv_path, index=False)
    try:
        main([
            "evaluate", str(csv_path),
            "--sensor-id", "sensor-a",
            "--reference-sensor-id", "calibration-sensor",
        ])
    except SystemExit as exc:
        assert "--reference-sensor-id requires --reference-csv" in str(exc)
    else:
        raise AssertionError("reference sensor id without reference CSV must be rejected")

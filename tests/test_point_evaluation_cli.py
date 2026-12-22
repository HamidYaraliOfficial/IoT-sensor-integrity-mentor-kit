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

"""CLI tests for generated dataset metadata, manifests, and reproducibility."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from iot_sensor_integrity.cli.main import main


def _run_generate(output: Path, *arguments: str) -> dict[str, object]:
    from io import StringIO
    import contextlib

    stdout = StringIO()
    with contextlib.redirect_stdout(stdout):
        exit_code = main(["generate", *arguments, "--output", str(output)])
    assert exit_code == 0
    return json.loads(stdout.getvalue())


def test_generate_command_writes_csv_metadata_and_hash_manifest(tmp_path):
    csv_path = tmp_path / "generated.csv"
    result = _run_generate(
        csv_path,
        "--samples",
        "40",
        "--seed",
        "17",
    )

    metadata_path = csv_path.with_suffix(".metadata.json")
    manifest_path = csv_path.with_suffix(".manifest.json")
    assert result["status"] == "generated"
    assert result["dataset_csv"] == str(csv_path.resolve())
    assert result["metadata_json"] == str(metadata_path)
    assert result["manifest_json"] == str(manifest_path)
    assert result["rows"] == 200
    assert result["sensors"] == 5
    assert result["attack"] == "none"
    assert result["seed"] == 17

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert metadata["data_origin"] == "synthetic educational data; not a physical plant measurement"
    assert metadata["run_configuration"]["seed"] == 17
    assert metadata["run_configuration"]["attack"] == "none"
    assert metadata["row_count"] == 200
    assert metadata["attack_records"] == []
    assert manifest["manifest_type"] == "iot-sensor-integrity-cli-generated-dataset"
    assert manifest["dataset_id"] == metadata["dataset_id"]
    assert manifest["manifest_self_hash"] is None
    assert set(manifest["artifacts"]) == {"dataset_csv", "metadata_json"}

    for name, path in (
        ("dataset_csv", csv_path),
        ("metadata_json", metadata_path),
    ):
        entry = manifest["artifacts"][name]
        assert entry["path"] == path.name
        assert entry["size_bytes"] == path.stat().st_size
        assert entry["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()

    dataset = pd.read_csv(csv_path)
    assert len(dataset) == 200
    assert dataset["sensor_id"].nunique() == 5
    assert dataset["label"].eq(0).all()


def test_generate_attack_event_id_and_outputs_are_reproducible(tmp_path):
    first_csv = tmp_path / "first" / "attacked.csv"
    second_csv = tmp_path / "second" / "attacked.csv"
    arguments = (
        "--samples", "100",
        "--seed", "23",
        "--attack", "false_data_injection",
        "--sensor-id", "temperature-01",
        "--start", "20",
        "--duration", "15",
        "--intensity", "7.0",
    )
    first = _run_generate(first_csv, *arguments)
    second = _run_generate(second_csv, *arguments)

    assert first["dataset_id"] == second["dataset_id"]
    assert first["csv_sha256"] == second["csv_sha256"]
    assert hashlib.sha256(first_csv.read_bytes()).hexdigest() == hashlib.sha256(
        second_csv.read_bytes()
    ).hexdigest()

    first_metadata = json.loads(
        first_csv.with_suffix(".metadata.json").read_text(encoding="utf-8")
    )
    second_metadata = json.loads(
        second_csv.with_suffix(".metadata.json").read_text(encoding="utf-8")
    )
    assert first_metadata["attack_records"] == second_metadata["attack_records"]
    assert first_metadata["attack_records"] == [{
        "attack_event_id": "evt-false_data_injection-seed23",
        "attack_type": "false_data_injection",
        "sensor_id": "temperature-01",
        "point_count": 15,
        "start_time": first_metadata["attack_records"][0]["start_time"],
        "end_time": first_metadata["attack_records"][0]["end_time"],
    }]


def test_generate_attack_requires_explicit_sensor_id(tmp_path):
    with pytest.raises(SystemExit, match="--sensor-id is required"):
        main([
            "generate",
            "--samples", "100",
            "--attack", "false_data_injection",
            "--output", str(tmp_path / "invalid.csv"),
        ])

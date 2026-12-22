"""Tests for reproducible synthetic dataset files and their hash manifest."""
from __future__ import annotations

import hashlib
import json

import pandas as pd

from iot_sensor_integrity.simulation import write_dataset


def test_write_dataset_records_csv_and_metadata_hashes(tmp_path):
    csv_path, metadata_path = write_dataset(
        tmp_path,
        samples_per_sensor=1_000,
        seed=73,
        level=2,
    )
    manifest_path = csv_path.with_suffix(".manifest.json")

    assert csv_path.is_file()
    assert metadata_path.is_file()
    assert manifest_path.is_file()

    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["manifest_type"] == "iot-sensor-integrity-synthetic-dataset"
    assert manifest["data_origin"] == "synthetic educational data; not a physical plant measurement"
    assert manifest["dataset_id"] == metadata["dataset_id"]
    assert manifest["manifest_self_hash"] is None
    assert manifest["run_configuration"] == {
        "samples_per_sensor": 1_000,
        "seed": 73,
        "level": 2,
        "generator_version": metadata["generator_version"],
        "timestamp_standard": "UTC",
    }
    assert set(manifest["artifacts"]) == {"dataset_csv", "metadata_json"}

    expected_paths = {
        "dataset_csv": csv_path,
        "metadata_json": metadata_path,
    }
    for name, item in manifest["artifacts"].items():
        artifact_path = expected_paths[name]
        assert item["path"] == artifact_path.name
        assert item["size_bytes"] == artifact_path.stat().st_size
        assert item["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()

    dataset = pd.read_csv(csv_path)
    assert len(dataset) == metadata["row_count"]
    assert metadata["samples_per_sensor"] == 1_000
    assert metadata["level"] == 2


def test_write_dataset_manifest_is_reproducible_for_same_seed(tmp_path):
    first_csv, _ = write_dataset(
        tmp_path / "first",
        samples_per_sensor=1_000,
        seed=19,
        level=1,
    )
    second_csv, _ = write_dataset(
        tmp_path / "second",
        samples_per_sensor=1_000,
        seed=19,
        level=1,
    )
    first_manifest = json.loads(
        first_csv.with_suffix(".manifest.json").read_text(encoding="utf-8")
    )
    second_manifest = json.loads(
        second_csv.with_suffix(".manifest.json").read_text(encoding="utf-8")
    )

    assert first_manifest["dataset_id"] == second_manifest["dataset_id"]
    assert first_manifest["run_configuration"] == second_manifest["run_configuration"]
    assert first_manifest["artifacts"]["dataset_csv"]["sha256"] == (
        second_manifest["artifacts"]["dataset_csv"]["sha256"]
    )
    assert first_manifest["artifacts"]["metadata_json"]["sha256"] == (
        second_manifest["artifacts"]["metadata_json"]["sha256"]
    )

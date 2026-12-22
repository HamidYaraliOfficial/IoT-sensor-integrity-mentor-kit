from __future__ import annotations

import hashlib
import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import pytest

from iot_sensor_integrity.registry import DatasetArtifactRegistry, ModelArtifactRegistry


def _metadata(**overrides):
    value = {
        "data_origin": "external",
        "license": "CC-BY-4.0",
        "usage_rights_verified": True,
        "source_url": "https://example.invalid/dataset.csv",
        "doi": "10.0000/example.dataset",
        "citation": "Example Dataset (2026)",
        "row_count": 12,
        "columns": ["sensor_id", "timestamp", "value"],
        "label_policy": "operational impairment labels only",
    }
    value.update(overrides)
    return value


def _register_dataset_from_process(args: tuple[str, str, int]) -> str:
    root, source_path, index = args
    registry = DatasetArtifactRegistry(root, lock_timeout_seconds=20)
    record = registry.register(
        source_path,
        dataset_id=f"parallel-dataset-{index}",
        version="1.0.0",
        metadata={
            "data_origin": "synthetic",
            "license": "not_applicable",
            "usage_rights_verified": True,
            "seed": index,
        },
    )
    return record["dataset_id"]


def test_register_get_list_verify_and_preserve_provenance(tmp_path):
    source = tmp_path / "measurements.csv"
    source.write_bytes(b"sensor_id,timestamp,value\ns1,2026-01-01T00:00:00Z,1.25\n")
    registry = DatasetArtifactRegistry(tmp_path / "dataset-registry")

    record = registry.register(
        source,
        dataset_id="plant-a-sensors",
        version="1.0.0",
        metadata=_metadata(),
    )

    assert record["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert record["size_bytes"] == source.stat().st_size
    assert record["metadata"]["doi"] == "10.0000/example.dataset"
    assert record["metadata"]["usage_rights_verified"] is True
    assert registry.get("plant-a-sensors", "1.0.0") == record
    assert registry.list_datasets() == [record]
    assert registry.verify("plant-a-sensors", "1.0.0") is True
    assert (tmp_path / "dataset-registry" / record["artifact_path"]).read_bytes() == source.read_bytes()


def test_registration_is_idempotent_for_same_immutable_version(tmp_path):
    source = tmp_path / "synthetic.parquet"
    source.write_bytes(b"parquet-file-placeholder")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    first = registry.register(
        source,
        dataset_id="synthetic-level-1",
        version="seed-42",
        metadata=_metadata(data_origin="synthetic", license="not_applicable"),
    )
    second = registry.register(
        source,
        dataset_id="synthetic-level-1",
        version="seed-42",
        metadata=_metadata(data_origin="synthetic", license="not_applicable"),
    )

    assert first == second
    assert len(registry.list_datasets()) == 1


def test_existing_dataset_version_cannot_be_replaced_with_different_bytes(tmp_path):
    first_source = tmp_path / "first.csv"
    second_source = tmp_path / "second.csv"
    first_source.write_bytes(b"sensor,value\ns1,1\n")
    second_source.write_bytes(b"sensor,value\ns1,2\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    registry.register(
        first_source,
        dataset_id="dataset-a",
        version="v1",
        metadata=_metadata(),
    )

    with pytest.raises(FileExistsError, match="immutable"):
        registry.register(
            second_source,
            dataset_id="dataset-a",
            version="v1",
            metadata=_metadata(),
        )


def test_registered_dataset_metadata_cannot_be_rewritten(tmp_path):
    source = tmp_path / "data.csv"
    source.write_bytes(b"value\n1\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    registry.register(
        source,
        dataset_id="dataset-a",
        version="v1",
        metadata=_metadata(),
    )

    with pytest.raises(FileExistsError, match="immutable metadata"):
        registry.register(
            source,
            dataset_id="dataset-a",
            version="v1",
            metadata=_metadata(license="CC0-1.0"),
        )


def test_tampering_with_registered_dataset_is_detected(tmp_path):
    source = tmp_path / "measurements.csv"
    source.write_bytes(b"value\n1\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    record = registry.register(
        source,
        dataset_id="dataset-a",
        version="v1",
        metadata=_metadata(),
    )
    destination = tmp_path / "registry" / record["artifact_path"]
    destination.write_bytes(b"tampered\n")

    assert registry.verify("dataset-a", "v1") is False


def test_unknown_license_is_explicit_and_does_not_claim_rights_were_verified(tmp_path):
    source = tmp_path / "external.csv"
    source.write_bytes(b"x\n1\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    record = registry.register(
        source,
        dataset_id="unreviewed-data",
        version="v1",
        metadata={"data_origin": "external"},
    )

    assert record["metadata"]["license"] == "unknown"
    assert record["metadata"]["usage_rights_verified"] is False


@pytest.mark.parametrize(
    ("metadata", "error", "message"),
    [
        ({"data_origin": ["external"]}, ValueError, "data_origin"),
        ({"data_origin": "unclassified"}, ValueError, "data_origin"),
        ({"data_origin": "external", "license": ""}, ValueError, "license"),
        ({"data_origin": "external", "usage_rights_verified": "yes"}, ValueError, "boolean"),
        ({"data_origin": "external", "row_count": -1}, ValueError, "row_count"),
        ({"data_origin": "external", "columns": ["sensor", "sensor"]}, ValueError, "columns"),
        ({"data_origin": "external", "columns": ["sensor", 1]}, ValueError, "columns"),
        ({"data_origin": "external", "description": float("nan")}, ValueError, "JSON"),
    ],
)
def test_invalid_dataset_metadata_is_rejected(tmp_path, metadata, error, message):
    source = tmp_path / "data.csv"
    source.write_bytes(b"x\n1\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")

    with pytest.raises(error, match=message):
        registry.register(
            source,
            dataset_id="dataset-a",
            version="v1",
            metadata=metadata,
        )


def test_unsafe_identifiers_missing_files_and_unsupported_index_are_rejected(tmp_path):
    source = tmp_path / "data.csv"
    source.write_bytes(b"x\n1\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    metadata = _metadata()

    with pytest.raises(ValueError, match="safe identifier"):
        registry.register(
            source,
            dataset_id="../escape",
            version="v1",
            metadata=metadata,
        )
    with pytest.raises(ValueError, match="safe identifier"):
        registry.get("dataset-a", "../outside")
    with pytest.raises(FileNotFoundError):
        registry.register(
            tmp_path / "missing.csv",
            dataset_id="dataset-a",
            version="v1",
            metadata=metadata,
        )

    registry.index_path.write_text(
        json.dumps({"schema_version": 99, "datasets": {}}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="unsupported schema"):
        registry.list_datasets()


def test_orphaned_content_addressed_path_is_verified_before_registration(tmp_path):
    source = tmp_path / "dataset.csv"
    source.write_bytes(b"expected-content\n")
    registry = DatasetArtifactRegistry(tmp_path / "registry")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    destination = (
        tmp_path
        / "registry"
        / "artifacts"
        / "datasets"
        / "dataset-a"
        / "v1"
        / f"{digest}.csv"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(b"corrupted-orphan")

    with pytest.raises(ValueError, match="checksum path"):
        registry.register(
            source,
            dataset_id="dataset-a",
            version="v1",
            metadata=_metadata(),
        )


def test_concurrent_process_writers_do_not_lose_dataset_records(tmp_path):
    root = tmp_path / "shared-dataset-registry"
    sources = []
    for index in range(4):
        source = tmp_path / f"worker-{index}.csv"
        source.write_text(f"sensor,value\ns{index},{index}\n", encoding="utf-8")
        sources.append(str(source))

    arguments = [(str(root), source, index) for index, source in enumerate(sources)]
    with ProcessPoolExecutor(
        max_workers=len(arguments),
        mp_context=multiprocessing.get_context("spawn"),
    ) as executor:
        registered_ids = list(executor.map(_register_dataset_from_process, arguments))

    registry = DatasetArtifactRegistry(root)
    records = registry.list_datasets()
    assert sorted(registered_ids) == [f"parallel-dataset-{index}" for index in range(4)]
    assert len(records) == 4
    assert {record["dataset_id"] for record in records} == set(registered_ids)
    assert all(
        registry.verify(record["dataset_id"], record["version"])
        for record in records
    )


def test_dataset_and_model_registries_can_share_one_root_without_collisions(tmp_path):
    root = tmp_path / "shared-artifact-root"
    model_source = tmp_path / "model.bin"
    dataset_source = tmp_path / "dataset.csv"
    model_source.write_bytes(b"model-artifact")
    dataset_source.write_bytes(b"sensor,value\\ns1,2.5\\n")

    model_registry = ModelArtifactRegistry(root)
    dataset_registry = DatasetArtifactRegistry(root)

    model = model_registry.register(
        model_source,
        model_name="sensor-detector",
        version="1.0.0",
        algorithm="isolation-forest",
        framework="scikit-learn",
    )
    dataset = dataset_registry.register(
        dataset_source,
        dataset_id="sensor-reference",
        version="1.0.0",
        metadata=_metadata(data_origin="synthetic", license="not_applicable"),
    )

    assert model_registry.verify("sensor-detector", "1.0.0") is True
    assert dataset_registry.verify("sensor-reference", "1.0.0") is True
    assert len(model_registry.list_models()) == 1
    assert len(dataset_registry.list_datasets()) == 1
    assert model["artifact_path"].startswith("artifacts/sensor-detector/")
    assert dataset["artifact_path"].startswith("artifacts/datasets/sensor-reference/")
    assert model_registry.index_path != dataset_registry.index_path
    assert model_registry.lock_path != dataset_registry.lock_path

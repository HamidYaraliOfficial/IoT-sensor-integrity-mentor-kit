from __future__ import annotations

import hashlib
import json

import pytest

from iot_sensor_integrity.registry import ModelArtifactRegistry


def test_register_get_list_and_verify_artifact(tmp_path):
    source = tmp_path / "weights.bin"
    source.write_bytes(b"synthetic model weights\x00\x01")

    registry = ModelArtifactRegistry(tmp_path / "registry")
    record = registry.register(
        source,
        model_name="iot-detector",
        version="1.0.0",
        algorithm="isolation-forest",
        framework="scikit-learn",
        metrics={"f1": 0.94, "latency_ms": 3.2},
        parameters={"n_estimators": 100},
        dataset_fingerprint=hashlib.sha256(b"dataset-v1").hexdigest(),
        tags={"stage": "research"},
    )

    assert record["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert registry.get("iot-detector", "1.0.0")["algorithm"] == "isolation-forest"
    assert registry.list_models() == [record]
    assert registry.verify("iot-detector", "1.0.0") is True
    assert (tmp_path / "registry" / record["artifact_path"]).read_bytes() == source.read_bytes()


def test_registration_is_idempotent_for_the_same_immutable_version(tmp_path):
    source = tmp_path / "model.bin"
    source.write_bytes(b"same-model")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    first = registry.register(
        source, model_name="detector", version="v1",
        algorithm="lstm", framework="pytorch",
    )
    second = registry.register(
        source, model_name="detector", version="v1",
        algorithm="lstm", framework="pytorch",
    )
    assert first == second
    assert len(registry.list_models()) == 1


def test_existing_model_version_cannot_be_replaced_with_different_bytes(tmp_path):
    first_source = tmp_path / "first.bin"
    second_source = tmp_path / "second.bin"
    first_source.write_bytes(b"first")
    second_source.write_bytes(b"second")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    registry.register(
        first_source, model_name="detector", version="v1",
        algorithm="lstm", framework="pytorch",
    )
    with pytest.raises(FileExistsError, match="immutable"):
        registry.register(
            second_source, model_name="detector", version="v1",
            algorithm="lstm", framework="pytorch",
        )


def test_tampering_is_detected(tmp_path):
    source = tmp_path / "model.bin"
    source.write_bytes(b"valid-artifact")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    record = registry.register(
        source, model_name="detector", version="v1",
        algorithm="random-forest", framework="scikit-learn",
    )
    destination = tmp_path / "registry" / record["artifact_path"]
    destination.write_bytes(b"tampered-artifact")
    assert registry.verify("detector", "v1") is False


def test_invalid_identifiers_and_dataset_fingerprints_are_rejected(tmp_path):
    source = tmp_path / "model.bin"
    source.write_bytes(b"model")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    with pytest.raises(ValueError, match="safe identifier"):
        registry.register(
            source, model_name="../escape", version="v1",
            algorithm="lstm", framework="pytorch",
        )
    with pytest.raises(ValueError, match="SHA-256"):
        registry.register(
            source, model_name="detector", version="v1",
            algorithm="lstm", framework="pytorch",
            dataset_fingerprint="not-a-digest",
        )
    with pytest.raises(ValueError, match="safe identifier"):
        registry.get("../outside", "v1")


@pytest.mark.parametrize(
    "metrics",
    [
        {"nan": float("nan")},
        {"infinity": float("inf")},
        {"text": "high"},
    ],
)
def test_non_numeric_or_nonfinite_metrics_are_rejected(tmp_path, metrics):
    source = tmp_path / "model.bin"
    source.write_bytes(b"model")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    with pytest.raises(ValueError, match="metrics|metric"):
        registry.register(
            source, model_name="detector", version="v1",
            algorithm="lstm", framework="pytorch", metrics=metrics,
        )


def test_registry_refuses_corrupt_or_unsupported_index(tmp_path):
    root = tmp_path / "registry"
    registry = ModelArtifactRegistry(root)
    registry.index_path.write_text(json.dumps({"schema_version": 99, "models": {}}))
    with pytest.raises(ValueError, match="unsupported schema"):
        registry.list_models()



def test_registered_version_metadata_is_immutable(tmp_path):
    source = tmp_path / "model.bin"
    source.write_bytes(b"identical-artifact")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    registry.register(
        source,
        model_name="detector",
        version="v1",
        algorithm="lstm",
        framework="pytorch",
        metrics={"f1": 0.9},
    )

    with pytest.raises(FileExistsError, match="immutable metadata"):
        registry.register(
            source,
            model_name="detector",
            version="v1",
            algorithm="lstm",
            framework="pytorch",
            metrics={"f1": 0.99},
        )


def test_orphaned_content_addressed_path_is_verified_before_registration(tmp_path):
    source = tmp_path / "model.bin"
    source.write_bytes(b"expected-content")
    registry = ModelArtifactRegistry(tmp_path / "registry")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    destination = (
        tmp_path
        / "registry"
        / "artifacts"
        / "detector"
        / "v1"
        / f"{digest}.bin"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(b"corrupted-orphan")

    with pytest.raises(ValueError, match="checksum path"):
        registry.register(
            source,
            model_name="detector",
            version="v1",
            algorithm="lstm",
            framework="pytorch",
        )

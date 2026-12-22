"""Registry persistence and strict loading for calibrated sensor-trust policies."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.detection import (
    CalibratedSensorTrustPolicy,
    fit_calibrated_sensor_trust_policy,
    predict_sensor_trust_policy,
)
from iot_sensor_integrity.detection.online import OnlineSensorIntegrityMonitor
from iot_sensor_integrity.database import SQLiteStore
from iot_sensor_integrity.monitoring import ModelMonitor
from iot_sensor_integrity.registry import (
    ModelArtifactRegistry,
    load_sensor_trust_policy,
    register_sensor_trust_policy,
)


_FEATURES = (
    "freshness",
    "signal_quality",
    "physical_consistency",
    "history_reliability",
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


def _fingerprints() -> dict[str, str]:
    return {
        "dataset_fingerprint": hashlib.sha256(
            b"approved-four-split-calibration-bundle-v1"
        ).hexdigest(),
        "label_policy_fingerprint": hashlib.sha256(
            b"trusted-observation-label-protocol-v1"
        ).hexdigest(),
    }


def _policy() -> CalibratedSensorTrustPolicy:
    arguments = {}
    for split_name in ("weight_fit", "calibration", "operating", "holdout"):
        features, labels, groups = _split(split_name)
        arguments[f"{split_name}_features"] = features
        arguments[f"{split_name}_labels"] = labels
        arguments[f"{split_name}_group_ids"] = groups
    return fit_calibrated_sensor_trust_policy(
        **arguments,
        max_false_accept_rate=0.0,
        min_trusted_recall=0.80,
    )


def test_trust_policy_schema_round_trips_strictly() -> None:
    policy = _policy()
    payload = policy.to_dict()

    assert payload["schema_version"] == 1
    restored = CalibratedSensorTrustPolicy.from_dict(payload)
    assert restored == policy
    assert restored.to_dict() == payload


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda value: value.update(schema_version=99), "schema_version is unsupported"),
        (lambda value: value.update(unexpected_field=True), "missing or unsupported fields"),
        (lambda value: value.update(platt_slope=-1), "platt_slope must lie"),
        (lambda value: value.update(feature_weights=[0.1, 0.1, 0.1, 0.1]), "must sum to one"),
        (lambda value: value.update(probability_scope="physical truth"), "probability_scope"),
        (lambda value: value.update(acceptance_threshold=float("nan")), "finite JSON number"),
    ],
)
def test_trust_policy_schema_rejects_unsupported_or_malformed_fields(mutation, message) -> None:
    payload = _policy().to_dict()
    mutation(payload)
    with pytest.raises(ValueError, match=message):
        CalibratedSensorTrustPolicy.from_dict(payload)


def test_trust_policy_registration_requires_data_and_label_fingerprints(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "fingerprint-registry")
    policy = _policy()
    with pytest.raises(TypeError):
        register_sensor_trust_policy(
            registry,
            policy,
            model_name="sensor-trust",
            version="1.0.0",
        )
    with pytest.raises(ValueError, match="label_policy_fingerprint"):
        register_sensor_trust_policy(
            registry,
            policy,
            model_name="sensor-trust",
            version="1.0.0",
            dataset_fingerprint=_fingerprints()["dataset_fingerprint"],
            label_policy_fingerprint="not-a-digest",
        )
    assert registry.list_models() == []


def test_registry_registration_is_immutable_and_round_trips_policy(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "model-registry")
    policy = _policy()
    record = register_sensor_trust_policy(
        registry,
        policy,
        model_name="sensor-trust",
        version="1.0.0",
        dataset_fingerprint=hashlib.sha256(b"approved-validation-bundle").hexdigest(),
        label_policy_fingerprint=_fingerprints()["label_policy_fingerprint"],
    )

    assert record["algorithm"] == "sensor-trust-calibration"
    assert record["framework"] == "native-json"
    assert record["tags"]["artifact_type"] == "sensor_trust_calibration_policy"
    assert registry.verify("sensor-trust", "1.0.0") is True
    restored = load_sensor_trust_policy(
        registry, model_name="sensor-trust", version="1.0.0"
    )
    assert restored == policy
    assert register_sensor_trust_policy(
        registry,
        policy,
        model_name="sensor-trust",
        version="1.0.0",
        dataset_fingerprint=hashlib.sha256(b"approved-validation-bundle").hexdigest(),
        label_policy_fingerprint=_fingerprints()["label_policy_fingerprint"],
    ) == record
    assert len(registry.list_models()) == 1


def test_registered_policy_drives_online_prediction_without_labels(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "policy-registry")
    policy = _policy()
    record = register_sensor_trust_policy(
        registry,
        policy,
        model_name="sensor-trust",
        version="2.0.0",
        **_fingerprints(),
    )
    restored = load_sensor_trust_policy(
        registry, model_name="sensor-trust", version="2.0.0"
    )

    features = {
        "freshness": np.asarray([0.2, 0.9, 0.7]),
        "signal_quality": np.asarray([0.2, 0.9, 0.7]),
        "physical_consistency": np.asarray([0.2, 0.9, 0.7]),
        "history_reliability": np.asarray([0.2, 0.9, 0.7]),
        "message_authentic": np.asarray([True, True, False]),
    }
    predicted = predict_sensor_trust_policy(features, restored)
    assert predicted["hard_veto"].tolist() == [False, False, True]
    assert predicted["calibrated_trust_probability"][2] == 0.0
    assert record["sha256"] == registry.get("sensor-trust", "2.0.0")["sha256"]


def test_online_monitor_loads_versioned_policy_and_emits_policy_identity(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "online-policy-registry")
    policy = _policy()
    record = register_sensor_trust_policy(
        registry,
        policy,
        model_name="online-trust",
        version="3.1.0",
        **_fingerprints(),
    )
    monitor = OnlineSensorIntegrityMonitor()

    with pytest.raises(RuntimeError, match="load_trust_policy"):
        monitor.predict_trust({
            "freshness": np.asarray([0.9]),
            "signal_quality": np.asarray([0.9]),
            "physical_consistency": np.asarray([0.9]),
            "history_reliability": np.asarray([0.9]),
            "message_authentic": np.asarray([True]),
        })

    monitor.load_trust_policy(
        registry,
        model_name="online-trust",
        version="3.1.0",
    )
    result = monitor.predict_trust({
        "freshness": np.asarray([0.9, 0.1]),
        "signal_quality": np.asarray([0.9, 0.1]),
        "physical_consistency": np.asarray([0.9, 0.1]),
        "history_reliability": np.asarray([0.9, 0.1]),
        "message_authentic": np.asarray([True, False]),
    })
    assert monitor.trust_policy_reference == {
        "model_name": "online-trust",
        "version": "3.1.0",
        "sha256": record["sha256"],
        **_fingerprints(),
    }
    assert result["trust_policy"] == monitor.trust_policy_reference
    assert result["hard_veto"].tolist() == [False, True]
    assert result["calibrated_trust_probability"][1] == 0.0


def test_model_monitoring_persists_registered_trust_policy_identity(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "monitoring-policy-registry")
    record = register_sensor_trust_policy(
        registry,
        _policy(),
        model_name="monitored-trust",
        version="4.0.0",
        **_fingerprints(),
    )
    monitor = ModelMonitor(
        "monitored-trust",
        "4.0.0",
        registry=registry,
    ).fit_reference(
        pd.DataFrame({"trust_feature": np.linspace(0.0, 1.0, 40)})
    )
    report = monitor.evaluate(
        pd.DataFrame({"trust_feature": [0.1, 0.5, 0.9]}),
        predictions=np.asarray([0, 1, 1]),
        inference_latency_ms=np.asarray([2.0, 2.5, 3.0]),
        y_true=np.asarray([0, 1, 1]),
    )

    assert report.model_artifact_sha256 == record["sha256"]
    store = SQLiteStore(tmp_path / "trust-policy-monitoring.sqlite3")
    store.initialize()
    monitoring_id = store.store_monitoring_report(report)
    latest = store.latest_monitoring_reports()
    assert latest[0]["monitoring_id"] == monitoring_id
    assert latest[0]["model_name"] == "monitored-trust"
    assert latest[0]["model_version"] == "4.0.0"
    assert latest[0]["model_artifact_sha256"] == record["sha256"]
    store.close()


def test_online_monitor_requires_policy_reload_after_state_restore(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "restart-policy-registry")
    register_sensor_trust_policy(
        registry,
        _policy(),
        model_name="online-trust",
        version="1.0.0",
        **_fingerprints(),
    )
    monitor = OnlineSensorIntegrityMonitor().load_trust_policy(
        registry,
        model_name="online-trust",
        version="1.0.0",
    )
    snapshot = monitor.state_dict()

    restored = OnlineSensorIntegrityMonitor().load_state_dict(snapshot)
    with pytest.raises(RuntimeError, match="load_trust_policy"):
        restored.predict_trust({
            "freshness": np.asarray([0.9]),
            "signal_quality": np.asarray([0.9]),
            "physical_consistency": np.asarray([0.9]),
            "history_reliability": np.asarray([0.9]),
            "message_authentic": np.asarray([True]),
        })
    restored.load_trust_policy(
        registry,
        model_name="online-trust",
        version="1.0.0",
    )
    assert restored.trust_policy_reference == monitor.trust_policy_reference


def test_registry_loader_fails_closed_after_policy_artifact_tampering(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "tampered-registry")
    record = register_sensor_trust_policy(
        registry,
        _policy(),
        model_name="sensor-trust",
        version="1.0.0",
        **_fingerprints(),
    )
    artifact = registry.root / record["artifact_path"]
    original = artifact.read_bytes()
    tampered = bytes([original[0] ^ 1]) + original[1:]
    artifact.write_bytes(tampered)

    with pytest.raises(ValueError, match="SHA-256 verification"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="1.0.0")


def test_registry_loader_detects_registry_index_provenance_tampering(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "provenance-registry")
    record = register_sensor_trust_policy(
        registry,
        _policy(),
        model_name="sensor-trust",
        version="1.0.0",
        **_fingerprints(),
    )
    index = json.loads(registry.index_path.read_text(encoding="utf-8"))
    index["models"]["sensor-trust@1.0.0"]["tags"]["label_policy_fingerprint"] = (
        hashlib.sha256(b"replacement-label-policy").hexdigest()
    )
    registry.index_path.write_text(
        json.dumps(index, ensure_ascii=False, sort_keys=True),
        encoding="utf-8",
    )
    assert registry.verify("sensor-trust", "1.0.0") is True
    assert record["sha256"] == registry.get("sensor-trust", "1.0.0")["sha256"]

    with pytest.raises(ValueError, match="provenance does not match"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="1.0.0")


def test_registry_loader_rejects_generic_model_artifact(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "wrong-type-registry")
    source = tmp_path / "weights.bin"
    source.write_bytes(b"not-a-trust-policy")
    registry.register(
        source,
        model_name="sensor-trust",
        version="1.0.0",
        algorithm="isolation-forest",
        framework="scikit-learn",
    )

    with pytest.raises(ValueError, match="not a supported sensor-trust policy"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="1.0.0")


@pytest.mark.parametrize(
    ("name", "payload"),
    [
        (
            "future-schema",
            json.dumps({"schema_version": 2}).encode("utf-8"),
        ),
        (
            "duplicate-keys",
            b'{"schema_version":1,"schema_version":1}',
        ),
        (
            "non-standard-number",
            b'{"schema_version":NaN}',
        ),
    ],
)
def test_registry_loader_rejects_invalid_policy_json(tmp_path, name, payload) -> None:
    registry = ModelArtifactRegistry(tmp_path / name)
    source = tmp_path / f"{name}.json"
    source.write_bytes(payload)
    registry.register(
        source,
        model_name="sensor-trust",
        version="1.0.0",
        algorithm="sensor-trust-calibration",
        framework="native-json",
        dataset_fingerprint=_fingerprints()["dataset_fingerprint"],
        tags={
            "artifact_type": "sensor_trust_calibration_policy",
            "policy_schema_version": 1,
            "method": "group_disjoint_youden_weights_platt_scaling",
            "label_policy_fingerprint": _fingerprints()["label_policy_fingerprint"],
        },
    )
    with pytest.raises(ValueError, match="JSON|schema_version|schema|duplicate"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="1.0.0")


def test_registry_loader_requires_the_exact_policy_artifact_tag(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "wrong-tag-registry")
    source = tmp_path / "policy.json"
    source.write_text(json.dumps(_policy().to_dict()), encoding="utf-8")
    registry.register(
        source,
        model_name="sensor-trust",
        version="1.0.0",
        algorithm="sensor-trust-calibration",
        framework="native-json",
        tags={
            "artifact_type": "other-json",
            "policy_schema_version": 1,
            "method": "group_disjoint_youden_weights_platt_scaling",
        },
    )
    with pytest.raises(ValueError, match="not a supported sensor-trust policy"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="1.0.0")


def test_registry_loader_rejects_missing_policy_version(tmp_path) -> None:
    registry = ModelArtifactRegistry(tmp_path / "missing-registry")
    with pytest.raises(KeyError, match="not registered"):
        load_sensor_trust_policy(registry, model_name="sensor-trust", version="missing")

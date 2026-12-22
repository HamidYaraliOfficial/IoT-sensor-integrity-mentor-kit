"""Versioned, checksum-verified storage for calibrated sensor-trust policies.

Policies are stored as strict JSON artifacts in ModelArtifactRegistry. The
registry verifies file bytes; this module validates the policy schema before
returning an executable policy object. It never uses pickle or model loaders.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .model_registry import ModelArtifactRegistry

if TYPE_CHECKING:
    from iot_sensor_integrity.detection.trust_calibration import (
        CalibratedSensorTrustPolicy as _CalibratedSensorTrustPolicy,
    )

_POLICY_ARTIFACT_TYPE = "sensor_trust_calibration_policy"
_POLICY_METHOD = "group_disjoint_youden_weights_platt_scaling"
_POLICY_SCHEMA_VERSION = 1
_ARTIFACT_SCHEMA_VERSION = 1
_POLICY_ALGORITHM = "sensor-trust-calibration"
_POLICY_FRAMEWORK = "native-json"
_MAX_POLICY_BYTES = 1024 * 1024


@dataclass(frozen=True)
class RegisteredSensorTrustPolicy:
    """A policy and the exact immutable Registry identity verified with it."""

    policy: _CalibratedSensorTrustPolicy
    model_name: str
    version: str
    sha256: str
    dataset_fingerprint: str
    label_policy_fingerprint: str


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"policy JSON contains duplicate key {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"policy JSON contains unsupported numeric constant {value}")


def register_sensor_trust_policy(
    registry: ModelArtifactRegistry,
    policy: _CalibratedSensorTrustPolicy,
    *,
    model_name: str,
    version: str,
    dataset_fingerprint: str,
    label_policy_fingerprint: str,
) -> dict[str, Any]:
    """Register a calibrated trust policy as an immutable SHA-256 JSON artifact.

    The registry version is the policy identity. Re-registering the same
    model_name/version with identical bytes and metadata is idempotent; changing
    the policy requires a new version. Holdout metrics are stored as descriptive
    registry metadata, not used to fit or modify the policy.
    """
    if not isinstance(registry, ModelArtifactRegistry):
        raise TypeError("registry must be a ModelArtifactRegistry")
    from iot_sensor_integrity.detection.trust_calibration import (
        CalibratedSensorTrustPolicy,
    )

    if not isinstance(policy, CalibratedSensorTrustPolicy):
        raise TypeError("policy must be a CalibratedSensorTrustPolicy")
    # Validate manually constructed dataclass instances with the same strict
    # contract used by the loader before any artifact is written.
    validated_policy = CalibratedSensorTrustPolicy.from_dict(policy.to_dict())
    digest_pattern = re.compile(r"^[0-9a-f]{64}$")
    if not isinstance(dataset_fingerprint, str) or not digest_pattern.fullmatch(
        dataset_fingerprint
    ):
        raise ValueError("dataset_fingerprint must be a lowercase SHA-256 digest")
    if not isinstance(label_policy_fingerprint, str) or not digest_pattern.fullmatch(
        label_policy_fingerprint
    ):
        raise ValueError("label_policy_fingerprint must be a lowercase SHA-256 digest")

    artifact_payload = {
        "artifact_type": _POLICY_ARTIFACT_TYPE,
        "artifact_schema_version": _ARTIFACT_SCHEMA_VERSION,
        "dataset_fingerprint": dataset_fingerprint,
        "label_policy_fingerprint": label_policy_fingerprint,
        "policy": validated_policy.to_dict(),
    }
    payload = json.dumps(
        artifact_payload,
        ensure_ascii=False,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    if not 0 < len(payload) <= _MAX_POLICY_BYTES:
        raise ValueError("serialized trust policy size is outside the supported range")

    holdout_metrics = dict(policy.holdout_metrics)
    parameters = {
        "acceptance_threshold": policy.acceptance_threshold,
        "max_false_accept_rate": policy.max_false_accept_rate,
        "min_trusted_recall": policy.min_trusted_recall,
        "platt_intercept": policy.platt_intercept,
        "platt_slope": policy.platt_slope,
        "feature_weights": list(policy.feature_weights),
    }
    tags = {
        "artifact_type": _POLICY_ARTIFACT_TYPE,
        "policy_schema_version": _POLICY_SCHEMA_VERSION,
        "method": _POLICY_METHOD,
        "label_contract": "trusted-vs-untrusted-operational-label",
        "label_policy_fingerprint": label_policy_fingerprint,
        "probability_scope": "operational-label-only",
    }

    with tempfile.TemporaryDirectory(prefix="iot-trust-policy-") as directory:
        source = Path(directory) / "sensor-trust-policy.json"
        source.write_bytes(payload)
        return registry.register(
            source,
            model_name=model_name,
            version=version,
            algorithm=_POLICY_ALGORITHM,
            framework=_POLICY_FRAMEWORK,
            metrics=holdout_metrics,
            parameters=parameters,
            dataset_fingerprint=dataset_fingerprint,
            tags=tags,
        )


def load_registered_sensor_trust_policy(
    registry: ModelArtifactRegistry,
    *,
    model_name: str,
    version: str,
) -> RegisteredSensorTrustPolicy:
    """Verify immutable policy bytes, then strictly parse the supported schema.

    Hash/size/path checks are completed before JSON parsing. The bytes are
    re-hashed after reading to close the verify-then-read replacement window.
    Duplicate object keys, NaN/Infinity, unknown fields and unsupported schema
    versions are rejected.
    """
    if not isinstance(registry, ModelArtifactRegistry):
        raise TypeError("registry must be a ModelArtifactRegistry")
    record = registry.get(model_name, version)

    tags = record.get("tags")
    if (
        record.get("algorithm") != _POLICY_ALGORITHM
        or record.get("framework") != _POLICY_FRAMEWORK
        or not isinstance(tags, dict)
        or tags.get("artifact_type") != _POLICY_ARTIFACT_TYPE
        or tags.get("policy_schema_version") != _POLICY_SCHEMA_VERSION
        or tags.get("method") != _POLICY_METHOD
        or not isinstance(tags.get("label_policy_fingerprint"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", tags["label_policy_fingerprint"])
        or not isinstance(record.get("dataset_fingerprint"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", record["dataset_fingerprint"])
    ):
        raise ValueError(
            "registered artifact is not a supported sensor-trust policy with "
            "valid dataset and label-policy fingerprints"
        )

    relative = record.get("artifact_path")
    if not isinstance(relative, str) or not relative:
        raise ValueError("registered trust policy artifact_path is invalid")
    relative_path = Path(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("registered trust policy artifact_path is unsafe")
    registry_root = Path(registry.root).resolve()
    artifact = (registry_root / relative_path).resolve()
    if registry_root not in artifact.parents or not artifact.is_file():
        raise ValueError("registered trust policy artifact escapes the registry root")

    expected_size = record.get("size_bytes")
    expected_digest = record.get("sha256")
    if (
        isinstance(expected_size, bool)
        or not isinstance(expected_size, int)
        or not 0 < expected_size <= _MAX_POLICY_BYTES
        or not isinstance(expected_digest, str)
        or len(expected_digest) != 64
        or any(character not in "0123456789abcdef" for character in expected_digest)
    ):
        raise ValueError("registered trust policy checksum metadata is invalid")
    try:
        actual_size = artifact.stat().st_size
    except OSError as exc:
        raise ValueError("registered trust policy artifact cannot be inspected") from exc
    if actual_size != expected_size:
        raise ValueError("registered trust policy artifact size differs from Registry metadata")
    # Verify the exact immutable record read above against the bytes read below.
    # Avoid a second Registry index read that could observe a different version
    # during a concurrent administrative mutation.
    try:
        with artifact.open("rb") as stream:
            payload = stream.read(_MAX_POLICY_BYTES + 1)
    except OSError as exc:
        raise ValueError("registered trust policy artifact cannot be read") from exc
    if len(payload) > _MAX_POLICY_BYTES:
        raise ValueError("registered trust policy artifact exceeds the size limit")
    if len(payload) != expected_size:
        raise ValueError("registered trust policy artifact size differs from registry metadata")
    actual_digest = hashlib.sha256(payload).hexdigest()
    if actual_digest != expected_digest:
        raise ValueError("registered trust policy SHA-256 verification failed: artifact bytes changed")

    try:
        decoded = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("registered trust policy JSON is invalid") from exc
    expected_artifact_fields = {
        "artifact_type",
        "artifact_schema_version",
        "dataset_fingerprint",
        "label_policy_fingerprint",
        "policy",
    }
    if not isinstance(decoded, dict) or set(decoded) != expected_artifact_fields:
        raise ValueError("registered trust policy artifact schema is invalid")
    artifact_schema = decoded.get("artifact_schema_version")
    if (
        isinstance(artifact_schema, bool)
        or not isinstance(artifact_schema, int)
        or artifact_schema != _ARTIFACT_SCHEMA_VERSION
    ):
        raise ValueError("registered trust policy artifact schema_version is unsupported")
    artifact_dataset_fingerprint = decoded.get("dataset_fingerprint")
    artifact_label_fingerprint = decoded.get("label_policy_fingerprint")
    if (
        decoded.get("artifact_type") != _POLICY_ARTIFACT_TYPE
        or not isinstance(artifact_dataset_fingerprint, str)
        or not re.fullmatch(r"[0-9a-f]{64}", artifact_dataset_fingerprint)
        or not isinstance(artifact_label_fingerprint, str)
        or not re.fullmatch(r"[0-9a-f]{64}", artifact_label_fingerprint)
        or artifact_dataset_fingerprint != record["dataset_fingerprint"]
        or artifact_label_fingerprint != tags["label_policy_fingerprint"]
    ):
        raise ValueError(
            "registered trust policy provenance does not match immutable Registry metadata"
        )

    from iot_sensor_integrity.detection.trust_calibration import (
        CalibratedSensorTrustPolicy,
    )

    policy = CalibratedSensorTrustPolicy.from_dict(decoded["policy"])
    return RegisteredSensorTrustPolicy(
        policy=policy,
        model_name=model_name,
        version=version,
        sha256=expected_digest,
        dataset_fingerprint=artifact_dataset_fingerprint,
        label_policy_fingerprint=artifact_label_fingerprint,
    )


def load_sensor_trust_policy(
    registry: ModelArtifactRegistry,
    *,
    model_name: str,
    version: str,
) -> _CalibratedSensorTrustPolicy:
    """Load and return only the policy from a verified Registry artifact."""
    return load_registered_sensor_trust_policy(
        registry,
        model_name=model_name,
        version=version,
    ).policy

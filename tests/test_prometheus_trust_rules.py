"""Structural and cardinality tests for Prometheus Trust Calibration alert rules."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

_RULES_PATH = (
    Path(__file__).resolve().parents[1]
    / "deploy"
    / "prometheus"
    / "trust_calibration_alerts.yml"
)
_EXPECTED_EXPRESSIONS = {
    "IoTSensorTrustCalibrationDrift": (
        'iot_trust_calibration_latest_window_status{status="alert"} == 1'
    ),
    "IoTSensorTrustCalibrationInsufficientSamples": (
        'iot_trust_calibration_latest_window_status{status="insufficient_samples"} == 1'
    ),
    "IoTSensorTrustCalibrationSnapshotMissing": (
        "iot_trust_calibration_latest_window_present == 0"
    ),
    "IoTSensorTrustCalibrationSnapshotStale": (
        "iot_trust_calibration_latest_window_present == 1 and "
        "iot_trust_calibration_latest_window_age_seconds > 900"
    ),
}
_ALLOWED_LABELS = {
    "severity": "warning",
    "service": "iot-sensor-integrity",
    "component": "trust-calibration",
}
_FORBIDDEN_IDENTITY_TEXT = (
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
    "window_id",
    "sensor_id",
    "feature_name",
)


def _load_rules() -> tuple[dict, str]:
    text = _RULES_PATH.read_text(encoding="utf-8")
    document = yaml.safe_load(text)
    assert isinstance(document, dict)
    return document, text


def test_trust_calibration_alert_rules_are_complete_and_unique() -> None:
    document, _text = _load_rules()
    assert set(document) == {"groups"}
    groups = document["groups"]
    assert isinstance(groups, list)
    assert len(groups) == 1
    group = groups[0]
    assert set(group) == {"name", "interval", "rules"}
    assert group["name"] == "iot-trust-calibration"
    assert group["interval"] == "30s"

    rules = group["rules"]
    assert isinstance(rules, list)
    names = [rule.get("alert") for rule in rules]
    assert len(names) == len(set(names))
    assert set(names) == set(_EXPECTED_EXPRESSIONS)

    for rule in rules:
        assert set(rule).issubset({"alert", "expr", "for", "labels", "annotations"})
        assert set(rule) >= {"alert", "expr", "labels", "annotations"}
        assert rule["expr"] == _EXPECTED_EXPRESSIONS[rule["alert"]]
        assert rule["labels"] == _ALLOWED_LABELS
        assert set(rule["annotations"]) == {"summary", "description"}
        assert all(
            isinstance(value, str) and value.strip()
            for value in rule["annotations"].values()
        )
        if "for" in rule:
            assert re.fullmatch(r"[1-9][0-9]*(s|m|h|d)", rule["for"])


def test_alert_rules_use_only_fixed_cardinality_labels_and_safe_identity_scope() -> None:
    document, source_text = _load_rules()
    for rule in document["groups"][0]["rules"]:
        assert set(rule["labels"]) == set(_ALLOWED_LABELS)
        assert not any(
            forbidden in source_text.lower() for forbidden in _FORBIDDEN_IDENTITY_TEXT
        )
        assert all(
            isinstance(value, str)
            for value in rule["labels"].values()
        )

    assert "not proof of an attack" in source_text
    assert "production" in source_text.lower()
    assert "SLO" in source_text


def test_no_window_and_stale_rules_are_separate_from_calibration_degradation() -> None:
    document, _text = _load_rules()
    rules = {
        rule["alert"]: rule for rule in document["groups"][0]["rules"]
    }

    assert rules["IoTSensorTrustCalibrationDrift"]["expr"].endswith(
        'status="alert"} == 1'
    )
    assert rules["IoTSensorTrustCalibrationInsufficientSamples"]["expr"].endswith(
        'status="insufficient_samples"} == 1'
    )
    assert "window_present == 0" in rules[
        "IoTSensorTrustCalibrationSnapshotMissing"
    ]["expr"]
    assert "window_age_seconds > 900" in rules[
        "IoTSensorTrustCalibrationSnapshotStale"
    ]["expr"]
    assert rules["IoTSensorTrustCalibrationSnapshotMissing"]["for"] == "15m"
    assert rules["IoTSensorTrustCalibrationSnapshotStale"]["for"] == "5m"

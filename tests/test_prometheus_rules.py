"""Structural validation for bounded-cardinality Trust Calibration Prometheus rules."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import yaml


_RULES = (
    Path(__file__).resolve().parents[1]
    / "prometheus"
    / "trust_calibration_rules.yml"
)
_ALLOWED_LABEL_NAMES = {"severity"}
_FORBIDDEN_IDENTIFIERS = {
    "sensor_id",
    "device_id",
    "feature_name",
    "model_name",
    "model_version",
    "window_id",
    "policy_sha256",
    "dataset_fingerprint",
    "label_policy_fingerprint",
}


def _load_rules():
    document = yaml.safe_load(_RULES.read_text(encoding="utf-8"))
    assert isinstance(document, dict)
    assert set(document) == {"groups"}
    groups = document["groups"]
    assert isinstance(groups, list) and groups
    return groups


def test_prometheus_trust_rules_have_unique_names_and_fixed_labels() -> None:
    groups = _load_rules()
    group_names = [group["name"] for group in groups]
    assert len(group_names) == len(set(group_names))

    rule_names: list[str] = []
    for group in groups:
        assert set(group) <= {"name", "interval", "rules"}
        assert isinstance(group.get("rules"), list) and group["rules"]
        for rule in group["rules"]:
            assert isinstance(rule, dict)
            is_recording = "record" in rule
            is_alerting = "alert" in rule
            assert is_recording != is_alerting
            rule_names.append(rule["record"] if is_recording else rule["alert"])
            assert isinstance(rule.get("expr"), str) and rule["expr"].strip()

            labels = rule.get("labels", {})
            assert isinstance(labels, dict)
            assert set(labels) <= _ALLOWED_LABEL_NAMES
            assert all(isinstance(value, str) and value for value in labels.values())

            if is_alerting:
                assert isinstance(rule.get("for"), str)
                assert set(rule.get("annotations", {})) == {"summary", "description"}
            forbidden = {
                name
                for name in _FORBIDDEN_IDENTIFIERS
                if re.search(rf"\b{re.escape(name)}\b", rule["expr"])
            }
            assert not forbidden

    assert len(rule_names) == len(set(rule_names))


def test_prometheus_rules_cover_all_bounded_trust_calibration_categories() -> None:
    groups = _load_rules()
    text = "\n".join(
        rule["expr"]
        for group in groups
        for rule in group["rules"]
    )
    required = (
        "iot_trust_calibration_latest_window_present",
        "iot_trust_calibration_latest_window_status",
        "iot_trust_calibration_latest_window_age_seconds",
        'category="calibration_brier_degradation"',
        'category="calibration_log_loss_degradation"',
        'category="calibration_expected_calibration_error"',
        'category="decision_false_accept_rate"',
        'category="decision_trusted_recall_drop"',
        'category="insufficient_samples_or_class_support"',
        "iot_online_exporter_scrape_success",
    )
    for metric_or_category in required:
        assert metric_or_category in text


def test_prometheus_rule_names_distinguish_missing_insufficient_and_degradation() -> None:
    groups = _load_rules()
    alerts = {
        rule["alert"]: rule
        for group in groups
        for rule in group["rules"]
        if "alert" in rule
    }
    assert {
        "IotTrustCalibrationSnapshotMissing",
        "IotTrustCalibrationWindowStale",
        "IotTrustCalibrationInsufficientSamples",
        "IotTrustCalibrationDriftDetected",
        "IotTrustCalibrationBrierDegradation",
        "IotTrustCalibrationLogLossDegradation",
        "IotTrustCalibrationECEExceeded",
        "IotTrustCalibrationFalseAcceptRate",
        "IotTrustCalibrationTrustedRecallDrop",
        "IotTrustCalibrationExporterUnhealthy",
    }.issubset(alerts)
    insufficient_expr = alerts["IotTrustCalibrationInsufficientSamples"]["expr"]
    drift_expr = alerts["IotTrustCalibrationDriftDetected"]["expr"]
    assert "latest_window_insufficient" in insufficient_expr
    assert "latest_window_alert" in drift_expr


def test_promtool_validates_rules_when_available() -> None:
    promtool = shutil.which("promtool")
    if promtool is None:
        return
    subprocess.run(
        [promtool, "check", "rules", str(_RULES)],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    test_file = _RULES.with_name("trust_calibration_rules.test.yml")
    subprocess.run(
        [promtool, "test", "rules", str(test_file)],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )

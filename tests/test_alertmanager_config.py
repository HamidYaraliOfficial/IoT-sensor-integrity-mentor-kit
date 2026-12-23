"""Security and routing tests for the Trust Calibration Alertmanager template."""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import yaml

_ROOT = Path(__file__).resolve().parents[1]
_CONFIG = _ROOT / "alertmanager" / "alertmanager.yml.example"
_TRUST_ALERT_NAMES = {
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
}
_WEBHOOK_URL_FILE = "/run/secrets/iot_trust_alert_webhook_url"


def _load() -> tuple[dict, str]:
    text = _CONFIG.read_text(encoding="utf-8")
    config = yaml.safe_load(text)
    assert isinstance(config, dict)
    return config, text


def test_alertmanager_routes_only_the_explicit_trust_alerts_to_webhook() -> None:
    config, _text = _load()
    assert set(config) == {"global", "route", "receivers"}
    assert config["global"] == {"resolve_timeout": "5m"}

    route = config["route"]
    assert route["receiver"] == "discard-unmatched"
    assert route["group_by"] == ["alertname", "severity"]
    assert route["group_wait"] == "30s"
    assert route["group_interval"] == "5m"
    assert route["repeat_interval"] == "4h"

    children = route["routes"]
    assert len(children) == 1
    child = children[0]
    assert child["receiver"] == "iot-trust-calibration-webhook"
    assert child["continue"] is False
    assert len(child["matchers"]) == 2
    assert child["matchers"][1] == 'severity="warning"'

    match = re.fullmatch(r'alertname=~"(.+)"', child["matchers"][0])
    assert match is not None
    matcher = re.compile(match.group(1))
    assert {name for name in _TRUST_ALERT_NAMES if matcher.fullmatch(name)} == (
        _TRUST_ALERT_NAMES
    )
    assert matcher.fullmatch("DatabaseDown") is None
    assert matcher.fullmatch("IotTrustCalibrationUnknown") is None


def test_alertmanager_uses_file_secret_and_verified_tls_only() -> None:
    config, source = _load()
    assert "https://" not in source
    assert "http://" not in source
    assert "Bearer " not in source
    assert "insecure_skip_verify: true" not in source

    receivers = {receiver["name"]: receiver for receiver in config["receivers"]}
    assert set(receivers) == {
        "discard-unmatched",
        "iot-trust-calibration-webhook",
    }
    assert set(receivers["discard-unmatched"]) == {"name"}
    webhook = receivers["iot-trust-calibration-webhook"]
    assert set(webhook) == {"name", "webhook_configs"}
    assert len(webhook["webhook_configs"]) == 1

    integration = webhook["webhook_configs"][0]
    assert "url" not in integration
    assert integration["url_file"] == _WEBHOOK_URL_FILE
    assert integration["send_resolved"] is False
    assert integration["max_alerts"] == 20
    assert integration["timeout"] == "10s"

    http_config = integration["http_config"]
    assert http_config["follow_redirects"] is False
    tls = http_config["tls_config"]
    assert tls["insecure_skip_verify"] is False
    assert tls["min_version"] == "TLS12"
    assert "ca_file" not in tls
    assert "cert_file" not in tls
    assert "key_file" not in tls


def test_alertmanager_does_not_silence_independent_trust_categories() -> None:
    config, source = _load()
    assert "inhibit_rules" not in config
    assert "no broad inhibition" in source.lower()
    assert "discard-unmatched" in source


def test_amtool_validates_config_when_installed(tmp_path: Path) -> None:
    amtool = shutil.which("amtool")
    if amtool is None:
        return

    # Supply a disposable, non-routable HTTPS URL through a temporary secret file.
    # No real webhook, credential or network request is used by check-config.
    secret_file = tmp_path / "webhook-url"
    secret_file.write_text("https://alert-receiver.invalid/webhook", encoding="utf-8")
    secret_file.chmod(0o600)
    config_text = _CONFIG.read_text(encoding="utf-8")
    config_text = config_text.replace(_WEBHOOK_URL_FILE, str(secret_file))
    config_path = tmp_path / "alertmanager.yml"
    config_path.write_text(config_text, encoding="utf-8")

    subprocess.run(
        [
            amtool,
            "check-config",
            str(config_path),
            "--enable-feature=utf8-strict-mode",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )

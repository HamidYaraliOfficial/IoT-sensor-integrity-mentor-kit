"""Validation tests for the Redis worker calibration contract."""
from __future__ import annotations

import json

import numpy as np
import pytest

from iot_sensor_integrity.ingestion.redis_worker import (
    detector_config_from_environment,
    load_calibration_reference,
)


def test_detector_config_uses_default_when_environment_is_empty(monkeypatch):
    monkeypatch.delenv("IOT_ONLINE_DETECTOR_CONFIG_JSON", raising=False)
    assert detector_config_from_environment().min_reference_samples == 30


def test_detector_config_rejects_unknown_fields(monkeypatch):
    monkeypatch.setenv("IOT_ONLINE_DETECTOR_CONFIG_JSON", '{"unknown": 1}')
    with pytest.raises(ValueError, match="unknown detector config fields"):
        detector_config_from_environment()


def test_calibration_reference_is_validated_and_hashed(tmp_path):
    path = tmp_path / "calibration.json"
    path.write_text(
        json.dumps({"temperature-01": [20.0, 20.1, 20.2, 20.3, 20.4]}),
        encoding="utf-8",
    )
    reference, digest = load_calibration_reference(path, min_samples=5)
    assert reference["temperature-01"].dtype == np.float64
    assert reference["temperature-01"].tolist() == [20.0, 20.1, 20.2, 20.3, 20.4]
    assert len(digest) == 64


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {"": [1, 2, 3, 4, 5]},
        {"temperature": [1, 2, 3, 4]},
        {"temperature": [1, 2, 3, 4, float("nan")]},
        {"temperature": [1, 2, 3, 4, True]},
    ],
)
def test_calibration_reference_rejects_invalid_payloads(tmp_path, payload):
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(ValueError):
        load_calibration_reference(path, min_samples=5)

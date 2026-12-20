from __future__ import annotations

from io import StringIO

import numpy as np
import pandas as pd
import pytest


pytest.importorskip("streamlit", reason="Streamlit is an optional dashboard dependency")

from dashboard.app import _detector_output, _read_uploaded


@pytest.fixture()
def sensor_values() -> pd.Series:
    baseline = np.sin(np.linspace(0, 8 * np.pi, 80)) * 0.1 + 10.0
    signal = np.concatenate([baseline, np.full(16, 16.0)])
    return pd.Series(signal, dtype="float64")


@pytest.mark.parametrize(
    "method",
    ["Robust Z-score", "EWMA", "CUSUM", "IQR", "Stuck-at"],
)
def test_dashboard_detector_methods_return_aligned_alarm_and_score(method, sensor_values):
    alarms, scores = _detector_output(
        method, sensor_values, threshold=3.5, window=12
    )
    assert alarms.index.equals(sensor_values.index)
    assert scores.index.equals(sensor_values.index)
    assert len(alarms) == len(sensor_values)
    assert len(scores) == len(sensor_values)
    assert alarms.dtype == bool
    assert np.isfinite(scores.to_numpy(dtype=float)).all()


def test_dashboard_csv_loader_uses_receive_order_when_available():
    uploaded = StringIO(
        "sensor_id,received_at,event_time,value\n"
        "s1,2025-01-01T00:02:00Z,2025-01-01T00:01:00Z,2.0\n"
        "s1,2025-01-01T00:01:00Z,2025-01-01T00:00:00Z,1.0\n"
    )
    frame = _read_uploaded(uploaded)
    assert frame["value"].tolist() == [1.0, 2.0]
    assert frame["received_at"].is_monotonic_increasing


def test_dashboard_csv_loader_rejects_missing_required_columns():
    uploaded = StringIO("device_id,value\nd1,3.0\n")
    with pytest.raises(ValueError, match="sensor_id"):
        _read_uploaded(uploaded)

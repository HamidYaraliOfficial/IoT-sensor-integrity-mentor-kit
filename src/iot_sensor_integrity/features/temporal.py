"""Leakage-aware temporal feature extraction."""

from __future__ import annotations

import pandas as pd


EXCLUDED_COLUMNS = {
    "label", "attack_type", "attack_event_id", "original_value",
}


def extract_temporal_features(
    data: pd.DataFrame, *, window: int = 12
) -> pd.DataFrame:
    """Compute causal rolling features per sensor.

    Ground-truth and post-attack annotation columns are intentionally excluded.
    The input is sorted by event time within each sensor before computation.
    """
    if window < 2:
        raise ValueError("window must be at least 2")
    required = {"sensor_id", "event_time", "value"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    frame = data.copy(deep=True)
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")
    frame = frame.sort_values(["sensor_id", "event_time"]).reset_index(drop=True)
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")

    groups = frame.groupby("sensor_id", sort=False)["value"]
    frame["value_diff_1"] = groups.diff()
    frame["rolling_mean"] = groups.transform(
        lambda series: series.rolling(window, min_periods=2).mean()
    )
    frame["rolling_std"] = groups.transform(
        lambda series: series.rolling(window, min_periods=2).std(ddof=0)
    )
    frame["rolling_min"] = groups.transform(
        lambda series: series.rolling(window, min_periods=2).min()
    )
    frame["rolling_max"] = groups.transform(
        lambda series: series.rolling(window, min_periods=2).max()
    )
    frame["rolling_range"] = frame["rolling_max"] - frame["rolling_min"]

    elapsed = frame.groupby("sensor_id", sort=False)["event_time"].diff().dt.total_seconds()
    frame["elapsed_seconds"] = elapsed
    frame["rate_of_change"] = frame["value_diff_1"] / elapsed.where(elapsed > 0)

    frame["hour_sin"] = __import__("numpy").sin(
        2 * __import__("numpy").pi * frame["event_time"].dt.hour / 24
    )
    frame["hour_cos"] = __import__("numpy").cos(
        2 * __import__("numpy").pi * frame["event_time"].dt.hour / 24
    )
    forbidden = EXCLUDED_COLUMNS.intersection(frame.columns)
    return frame.drop(columns=sorted(forbidden), errors="ignore")

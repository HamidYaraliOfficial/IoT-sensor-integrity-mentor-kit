"""Leakage-aware temporal feature extraction."""
from __future__ import annotations

import numpy as np
import pandas as pd


EXCLUDED_COLUMNS = {"label", "attack_type", "attack_event_id", "original_value"}


def extract_temporal_features(
    data: pd.DataFrame, *, window: int = 12
) -> pd.DataFrame:
    """Compute causal rolling features per sensor and independent scenario.

    When scenario_id exists, rolling windows and time differences reset at each
    scenario boundary. This avoids mixing observations from separate seeded
    experiments that happen to share sensor IDs or timestamps.
    Ground-truth and post-attack annotation columns are excluded.
    """
    if window < 2:
        raise ValueError("window must be at least 2")
    required = {"sensor_id", "event_time", "value"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    frame = data.copy(deep=True)
    frame["event_time"] = pd.to_datetime(frame["event_time"], utc=True, errors="raise")
    group_columns = ["sensor_id"]
    if "scenario_id" in frame.columns:
        if frame["scenario_id"].isna().any():
            raise ValueError("scenario_id cannot contain null values when present")
        group_columns.append("scenario_id")
    sort_columns = [*group_columns, "event_time"]
    frame = frame.sort_values(sort_columns).reset_index(drop=True)
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")

    grouping: str | list[str] = group_columns[0] if len(group_columns) == 1 else group_columns
    grouped_values = frame.groupby(grouping, sort=False, dropna=False)["value"]
    frame["value_diff_1"] = grouped_values.diff()
    frame["rolling_mean"] = grouped_values.transform(
        lambda series: series.rolling(window, min_periods=2).mean()
    )
    frame["rolling_std"] = grouped_values.transform(
        lambda series: series.rolling(window, min_periods=2).std(ddof=0)
    )
    frame["rolling_min"] = grouped_values.transform(
        lambda series: series.rolling(window, min_periods=2).min()
    )
    frame["rolling_max"] = grouped_values.transform(
        lambda series: series.rolling(window, min_periods=2).max()
    )
    frame["rolling_range"] = frame["rolling_max"] - frame["rolling_min"]

    elapsed = frame.groupby(grouping, sort=False, dropna=False)["event_time"].diff().dt.total_seconds()
    frame["elapsed_seconds"] = elapsed
    frame["rate_of_change"] = frame["value_diff_1"] / elapsed.where(elapsed > 0)

    frame["hour_sin"] = np.sin(2 * np.pi * frame["event_time"].dt.hour / 24)
    frame["hour_cos"] = np.cos(2 * np.pi * frame["event_time"].dt.hour / 24)
    return frame.drop(columns=sorted(EXCLUDED_COLUMNS), errors="ignore")

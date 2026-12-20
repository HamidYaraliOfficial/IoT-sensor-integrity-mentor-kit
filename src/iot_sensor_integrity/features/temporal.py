"""Leakage-aware temporal and peer-residual feature extraction."""
from __future__ import annotations

import numpy as np
import pandas as pd


EXCLUDED_COLUMNS = {"label", "attack_type", "attack_event_id", "original_value"}


def _rolling_mad(values: np.ndarray) -> float:
    median = float(np.median(values))
    return float(np.median(np.abs(values - median)))


def extract_temporal_features(
    data: pd.DataFrame, *, window: int = 12
) -> pd.DataFrame:
    """Compute causal per-sensor and contemporaneous peer-residual features.

    Windows reset at scenario boundaries. Past baselines use shift(1), so the
    current sample does not influence its own reference. Peer residuals compare
    standardized deviations at the same event time; they are statistical
    context features, not physical equations or proof of causality.
    """
    if window < 3:
        raise ValueError("window must be at least 3")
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
    frame = frame.sort_values([*group_columns, "event_time"]).reset_index(drop=True)
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    grouping: str | list[str] = group_columns[0] if len(group_columns) == 1 else group_columns
    grouped_values = frame.groupby(grouping, sort=False, dropna=False)["value"]

    frame["value_diff_1"] = grouped_values.diff()
    frame["value_diff_2"] = grouped_values.diff().groupby(
        [frame[column] for column in group_columns], sort=False
    ).diff() if len(group_columns) > 1 else frame["value_diff_1"].diff()
    frame["abs_value_diff_1"] = frame["value_diff_1"].abs()

    past = grouped_values.shift(1)
    frame["past_mean"] = past.groupby(
        [frame[column] for column in group_columns], sort=False
    ).transform(lambda series: series.rolling(window, min_periods=3).mean()) if len(group_columns) > 1 else past.rolling(window, min_periods=3).mean()
    frame["past_std"] = past.groupby(
        [frame[column] for column in group_columns], sort=False
    ).transform(lambda series: series.rolling(window, min_periods=3).std(ddof=0)) if len(group_columns) > 1 else past.rolling(window, min_periods=3).std(ddof=0)
    frame["past_median"] = past.groupby(
        [frame[column] for column in group_columns], sort=False
    ).transform(lambda series: series.rolling(window, min_periods=3).median()) if len(group_columns) > 1 else past.rolling(window, min_periods=3).median()
    frame["past_mad"] = past.groupby(
        [frame[column] for column in group_columns], sort=False
    ).transform(
        lambda series: series.rolling(window, min_periods=3).apply(_rolling_mad, raw=True)
    ) if len(group_columns) > 1 else past.rolling(window, min_periods=3).apply(_rolling_mad, raw=True)
    frame["deviation_from_past_mean"] = frame["value"] - frame["past_mean"]
    frame["deviation_from_past_median"] = frame["value"] - frame["past_median"]
    robust_scale = (1.4826 * frame["past_mad"]).where(frame["past_mad"] > 1e-9)
    frame["robust_zscore_past"] = frame["deviation_from_past_median"] / robust_scale
    frame["past_zscore"] = (frame["value"] - frame["past_mean"]) / frame["past_std"].where(
        frame["past_std"] > 1e-9
    )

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

    if "sequence_number" in frame.columns:
        frame["sequence_gap"] = frame.groupby(grouping, sort=False, dropna=False)[
            "sequence_number"
        ].diff()
    if "received_at" in frame.columns:
        received = pd.to_datetime(frame["received_at"], utc=True, errors="coerce")
        frame["received_event_lag_seconds"] = (
            received - frame["event_time"]
        ).dt.total_seconds()
    if "source_record_id" in frame.columns:
        duplicate_groups = [*group_columns, "source_record_id"]
        frame["source_record_duplicate"] = frame.duplicated(
            duplicate_groups, keep=False
        ).astype(float)

    # Same-time peer residuals compare each sensor's own historical scale.
    peer_groups = ["event_time"]
    if "scenario_id" in frame.columns:
        peer_groups.insert(0, "scenario_id")
    peer = frame.groupby(peer_groups, sort=False, dropna=False)["robust_zscore_past"]
    frame["peer_residual_mean"] = peer.transform("mean")
    frame["peer_residual_median"] = peer.transform("median")
    frame["peer_residual_std"] = peer.transform("std")
    frame["peer_sensor_count"] = peer.transform("count")
    frame["deviation_from_peer_median"] = (
        frame["robust_zscore_past"] - frame["peer_residual_median"]
    )

    frame["hour_sin"] = np.sin(2 * np.pi * frame["event_time"].dt.hour / 24)
    frame["hour_cos"] = np.cos(2 * np.pi * frame["event_time"].dt.hour / 24)
    return frame.drop(columns=sorted(EXCLUDED_COLUMNS), errors="ignore")

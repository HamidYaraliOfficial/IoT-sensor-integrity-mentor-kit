"""Causal time-series features using actual message receive order.

The device event timestamp is retained as a feature, but observations are
ordered by received_at whenever available. This is essential for replay
detection: replayed packets carry an old event_time but arrive now.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

EXCLUDED_COLUMNS = {"label", "attack_type", "attack_event_id", "original_value"}


def _rolling_mad(values: np.ndarray) -> float:
    median = float(np.median(values))
    return float(np.median(np.abs(values - median)))


def _grouped_transform(
    values: pd.Series,
    frame: pd.DataFrame,
    group_columns: list[str],
    function,
) -> pd.Series:
    grouped = values.groupby(
        [frame[column] for column in group_columns],
        sort=False,
        dropna=False,
    )
    return grouped.transform(function)


def extract_temporal_features(
    data: pd.DataFrame, *, window: int = 12
) -> pd.DataFrame:
    """Compute causal per-sensor, receive-order and peer-context features.

    Past-window baselines use shift(1), so a current observation cannot alter
    its own reference. Duplicate-source features are causal in receive order:
    only repeated messages after the first observed copy are marked. Peer
    residuals are statistical context at the same device timestamp; they are
    not a physical process model or a claim of causality.
    """
    if window < 3:
        raise ValueError("window must be at least 3")
    required = {"sensor_id", "event_time", "value"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")

    frame = data.copy(deep=True)
    frame["event_time"] = pd.to_datetime(
        frame["event_time"], utc=True, errors="raise"
    )
    if "received_at" in frame.columns:
        frame["received_at"] = pd.to_datetime(
            frame["received_at"], utc=True, errors="raise"
        )
        frame["_observation_time"] = frame["received_at"]
    else:
        frame["_observation_time"] = frame["event_time"]
    if "timestamp" in frame.columns:
        frame["timestamp"] = pd.to_datetime(
            frame["timestamp"], utc=True, errors="raise"
        )

    group_columns = ["sensor_id"]
    if "scenario_id" in frame.columns:
        if frame["scenario_id"].isna().any():
            raise ValueError("scenario_id cannot contain null values when present")
        group_columns.append("scenario_id")

    frame = frame.sort_values(
        [*group_columns, "_observation_time"], kind="stable"
    ).reset_index(drop=True)
    frame["value"] = pd.to_numeric(frame["value"], errors="raise")
    grouping: str | list[str] = (
        group_columns[0] if len(group_columns) == 1 else group_columns
    )
    grouped = frame.groupby(grouping, sort=False, dropna=False)
    grouped_values = grouped["value"]

    frame["value_diff_1"] = grouped_values.diff()
    frame["value_diff_2"] = _grouped_transform(
        frame["value_diff_1"], frame, group_columns, lambda series: series.diff()
    )
    frame["abs_value_diff_1"] = frame["value_diff_1"].abs()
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

    past = grouped_values.shift(1)
    frame["past_mean"] = _grouped_transform(
        past, frame, group_columns,
        lambda series: series.rolling(window, min_periods=3).mean(),
    )
    frame["past_std"] = _grouped_transform(
        past, frame, group_columns,
        lambda series: series.rolling(window, min_periods=3).std(ddof=0),
    )
    frame["past_median"] = _grouped_transform(
        past, frame, group_columns,
        lambda series: series.rolling(window, min_periods=3).median(),
    )
    frame["past_mad"] = _grouped_transform(
        past, frame, group_columns,
        lambda series: series.rolling(window, min_periods=3).apply(
            _rolling_mad, raw=True
        ),
    )
    frame["deviation_from_past_mean"] = frame["value"] - frame["past_mean"]
    frame["deviation_from_past_median"] = frame["value"] - frame["past_median"]
    robust_scale = (1.4826 * frame["past_mad"]).where(frame["past_mad"] > 1e-9)
    frame["robust_zscore_past"] = (
        frame["deviation_from_past_median"] / robust_scale
    )
    frame["past_zscore"] = (
        frame["value"] - frame["past_mean"]
    ) / frame["past_std"].where(frame["past_std"] > 1e-9)
    frame["past_slope"] = _grouped_transform(
        past, frame, group_columns,
        lambda series: series.rolling(window, min_periods=4).apply(
            lambda values: float(
                np.polyfit(np.arange(len(values)), values, 1)[0]
            ),
            raw=True,
        ),
    )

    absolute_difference = frame["value_diff_1"].abs()
    frame["past_abs_diff_mean"] = _grouped_transform(
        absolute_difference, frame, group_columns,
        lambda series: series.shift(1).rolling(window, min_periods=3).mean(),
    )
    frame["past_zero_change_fraction"] = _grouped_transform(
        absolute_difference.le(1e-9).astype(float),
        frame, group_columns,
        lambda series: series.shift(1).rolling(window, min_periods=3).mean(),
    )

    elapsed_observation = frame.groupby(
        grouping, sort=False, dropna=False
    )["_observation_time"].diff().dt.total_seconds()
    frame["elapsed_observation_seconds"] = elapsed_observation
    frame["rate_of_change"] = frame["value_diff_1"] / elapsed_observation.where(
        elapsed_observation > 0
    )
    if "timestamp" in frame.columns:
        frame["device_timestamp_age_seconds"] = (
            frame["_observation_time"] - frame["timestamp"]
        ).dt.total_seconds()
    frame["received_event_lag_seconds"] = (
        frame["_observation_time"] - frame["event_time"]
    ).dt.total_seconds()
    frame["event_time_gap_seconds"] = frame.groupby(
        grouping, sort=False, dropna=False
    )["event_time"].diff().dt.total_seconds()

    if "sequence_number" in frame.columns:
        frame["sequence_gap"] = frame.groupby(
            grouping, sort=False, dropna=False
        )["sequence_number"].diff()
        frame["sequence_non_increasing"] = (
            frame["sequence_gap"].le(0).fillna(False).astype(float)
        )
    if "source_record_id" in frame.columns:
        duplicate_groups = [*group_columns, "source_record_id"]
        frame["source_record_duplicate"] = frame.duplicated(
            duplicate_groups, keep="first"
        ).astype(float)

    if "timestamp" in frame.columns:
        peer_groups = ["timestamp"]
        if "scenario_id" in frame.columns:
            peer_groups.insert(0, "scenario_id")
        peer = frame.groupby(peer_groups, sort=False, dropna=False)[
            "robust_zscore_past"
        ]
        frame["peer_residual_mean"] = peer.transform("mean")
        frame["peer_residual_median"] = peer.transform("median")
        frame["peer_residual_std"] = peer.transform("std")
        frame["peer_sensor_count"] = peer.transform("count")
        frame["deviation_from_peer_median"] = (
            frame["robust_zscore_past"] - frame["peer_residual_median"]
        )

    frame["hour_sin"] = np.sin(
        2 * np.pi * frame["_observation_time"].dt.hour / 24
    )
    frame["hour_cos"] = np.cos(
        2 * np.pi * frame["_observation_time"].dt.hour / 24
    )
    return frame.drop(
        columns=[*sorted(EXCLUDED_COLUMNS), "_observation_time"],
        errors="ignore",
    )

"""Simple statistical anomaly scores for offline sensor data."""

from __future__ import annotations

import numpy as np
import pandas as pd


def detect_robust_zscore(
    values: pd.Series | np.ndarray,
    *,
    threshold: float = 3.5,
) -> pd.DataFrame:
    """Return robust z-scores based on median and median absolute deviation.

    The method is a global univariate baseline. It is not a universal attack
    detector; changing operating modes may require segmentation or adaptive
    baselines.
    """
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    series = pd.Series(values, dtype="float64")
    if series.empty:
        raise ValueError("values cannot be empty")
    if not np.isfinite(series.to_numpy()).all():
        raise ValueError("values must be finite")

    median = float(series.median())
    mad = float((series - median).abs().median())
    if mad == 0:
        score = pd.Series(np.where(series == median, 0.0, np.inf), index=series.index)
    else:
        score = 0.67448975 * (series - median) / mad
    return pd.DataFrame(
        {"anomaly_score": score, "is_anomaly": score.abs() >= threshold},
        index=series.index,
    )


def detect_rate_of_change(
    values: pd.Series | np.ndarray,
    *,
    max_absolute_change: float,
) -> pd.Series:
    """Flag one-step changes above a domain-specific physical threshold."""
    if max_absolute_change <= 0:
        raise ValueError("max_absolute_change must be positive")
    series = pd.Series(values, dtype="float64")
    if series.empty or not np.isfinite(series.to_numpy()).all():
        raise ValueError("values must be a non-empty finite sequence")
    return series.diff().abs().gt(max_absolute_change).fillna(False)



def detect_reference_zscore(
    values: pd.Series | np.ndarray,
    reference_values: pd.Series | np.ndarray,
    *,
    threshold: float = 3.5,
) -> pd.DataFrame:
    """Score observations against a separate, trusted calibration window.

    The reference window must be selected without using attack labels. This
    keeps evaluation observations out of the baseline statistics and makes
    the calibration/test boundary explicit.
    """
    if not np.isfinite(threshold) or threshold <= 0:
        raise ValueError("threshold must be finite and positive")
    observed = pd.Series(values, dtype="float64")
    reference = pd.Series(reference_values, dtype="float64")
    if observed.empty:
        raise ValueError("values cannot be empty")
    if reference.empty:
        raise ValueError("reference_values cannot be empty")
    if not np.isfinite(observed.to_numpy()).all():
        raise ValueError("values must be finite")
    if not np.isfinite(reference.to_numpy()).all():
        raise ValueError("reference_values must be finite")

    median = float(reference.median())
    mad = float((reference - median).abs().median())
    if mad == 0:
        score = pd.Series(
            np.where(observed.to_numpy() == median, 0.0, np.inf),
            index=observed.index,
            dtype="float64",
        )
    else:
        score = 0.67448975 * (observed - median) / mad
    return pd.DataFrame(
        {"anomaly_score": score, "is_anomaly": score.abs() >= threshold},
        index=observed.index,
    )

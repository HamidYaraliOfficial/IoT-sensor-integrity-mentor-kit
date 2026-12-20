"""Dashboard detector adapters with stable output contracts."""
from __future__ import annotations

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.advanced_detectors import (
    cusum_detector,
    ewma_detector,
    iqr_detector,
    stuck_at_detector,
)
from iot_sensor_integrity.detection.statistical import detect_robust_zscore


METHODS=("Robust Z-score","EWMA","CUSUM","IQR","Stuck-at")


def run_detector(
    method: str,
    values: pd.Series | np.ndarray,
    *,
    threshold: float = 3.5,
    window: int = 12,
) -> pd.DataFrame:
    """Return aligned alarm and score columns for each dashboard detector."""
    series=pd.Series(values,dtype="float64")
    if series.empty or not np.isfinite(series.to_numpy()).all():
        raise ValueError("values must be non-empty and finite")
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    if window < 3:
        raise ValueError("window must be at least 3")

    if method=="Robust Z-score":
        raw=detect_robust_zscore(series,threshold=threshold)
        alarms=raw["is_anomaly"].astype(bool)
        scores=raw["anomaly_score"].abs().replace([np.inf,-np.inf],np.nan).fillna(0.0)
    elif method=="EWMA":
        raw=ewma_detector(series,alpha=0.2,threshold=threshold,warmup=max(5,window))
        alarms=pd.Series(raw["alarm"],index=series.index,dtype=bool)
        scores=pd.Series(raw["score"],index=series.index,dtype="float64").fillna(0.0)
    elif method=="CUSUM":
        raw=cusum_detector(series,threshold=threshold,drift=0.5)
        alarms=pd.Series(raw["alarm"],index=series.index,dtype=bool)
        scores=pd.Series(
            np.maximum(raw["positive"],np.abs(raw["negative"])),
            index=series.index,dtype="float64",
        )
    elif method=="IQR":
        raw=iqr_detector(series,multiplier=threshold)
        alarms=pd.Series(raw["alarm"],index=series.index,dtype=bool)
        values_array=series.to_numpy(dtype=float)
        lower=float(raw["lower_bound"])
        upper=float(raw["upper_bound"])
        distance=np.where(values_array<lower,lower-values_array,
                          np.where(values_array>upper,values_array-upper,0.0))
        scores=pd.Series(distance,index=series.index,dtype="float64")
    elif method=="Stuck-at":
        alarms=pd.Series(
            stuck_at_detector(series,window=max(3,window),min_run=max(3,window//2)),
            index=series.index,dtype=bool,
        )
        scores=alarms.astype(float)
    else:
        raise ValueError(f"Unknown detector method: {method}")
    return pd.DataFrame({"anomaly_score":scores,"predicted_alarm":alarms},index=series.index)

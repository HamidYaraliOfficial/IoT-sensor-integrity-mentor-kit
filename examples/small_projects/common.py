"""Shared helpers for the ten offline training projects."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from iot_sensor_integrity.simulation import build_synthetic_dataset


def build_context(seed: int = 42) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Build the deterministic, synthetic teaching dataset once per run."""
    data, metadata = build_synthetic_dataset(
        samples_per_sensor=1_000,
        seed=seed,
        level=1,
    )
    return data, metadata


def ensure_dir(path: str | Path) -> Path:
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def write_json(path: str | Path, payload: dict[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str, allow_nan=False),
        encoding="utf-8",
    )
    return target


def write_frame(path: str | Path, frame: pd.DataFrame) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(target, index=False)
    return target


def score_against_reference(
    data: pd.DataFrame,
    *,
    calibration_samples: int = 150,
    threshold: float = 3.5,
) -> tuple[pd.Series, pd.Series]:
    """Score each sensor against its initial, pre-attack calibration window.

    Ground-truth columns are not passed to the detector. The synthetic dataset
    builder places all attack windows after the first 150 samples per sensor.
    """
    import numpy as np

    from iot_sensor_integrity.detection import detect_reference_zscore

    predictions = pd.Series(0, index=data.index, dtype="int8")
    scores = pd.Series(0.0, index=data.index, dtype="float64")
    for sensor_id in sorted(data["sensor_id"].astype(str).unique()):
        stream = data.loc[data["sensor_id"].astype(str).eq(sensor_id)].sort_values(
            "sample_index", kind="stable"
        )
        calibration = stream.loc[stream["sample_index"] < calibration_samples]
        evaluation = stream.loc[stream["sample_index"] >= calibration_samples]
        result = detect_reference_zscore(
            evaluation["value"],
            calibration["value"],
            threshold=threshold,
        )
        predictions.loc[evaluation.index] = result["is_anomaly"].astype("int8")
        raw_scores = result["anomaly_score"].to_numpy(dtype="float64")
        scores.loc[evaluation.index] = np.nan_to_num(
            np.abs(raw_scores), nan=0.0, posinf=1_000_000.0, neginf=1_000_000.0
        )
    return predictions, scores

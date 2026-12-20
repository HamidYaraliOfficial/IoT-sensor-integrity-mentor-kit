"""Additional statistical detectors for time-series sensor integrity.

These methods are transparent baselines, not a substitute for process-aware
validation. Freeze and cross-sensor alarms require operational context.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

ArrayLike = Sequence[float] | np.ndarray


def _as_1d(values: ArrayLike) -> np.ndarray:
    """Convert values to a one-dimensional float array; preserve NaNs."""
    array = np.asarray(values, dtype=float)
    if array.ndim != 1:
        raise ValueError("values must be a one-dimensional sequence")
    if array.size == 0:
        raise ValueError("values must not be empty")
    if not np.isfinite(array).any():
        raise ValueError("values must contain at least one finite observation")
    return array


def _robust_location_scale(values: np.ndarray, eps: float = 1e-9) -> tuple[float, float]:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        raise ValueError("at least one finite observation is required")
    location = float(np.median(finite))
    mad = float(np.median(np.abs(finite - location)))
    scale = 1.4826 * mad
    if scale <= eps:
        scale = float(np.std(finite))
    return location, max(scale, eps)


def ewma_detector(
    values: ArrayLike,
    *,
    alpha: float = 0.2,
    threshold: float = 3.0,
    warmup: int = 20,
    reference_values: ArrayLike | None = None,
) -> dict[str, np.ndarray]:
    """Return EWMA standardized residual scores and alarm flags.

    Baseline center/scale are estimated from the first warmup finite values in
    the reference sequence. Each score uses the state before updating with the
    current sample. Missing values remain unscored and do not update state.
    """
    array = _as_1d(values)
    if not 0.0 < alpha <= 1.0:
        raise ValueError("alpha must be in (0, 1]")
    if threshold <= 0.0:
        raise ValueError("threshold must be positive")
    if warmup < 2:
        raise ValueError("warmup must be at least 2")
    reference = array if reference_values is None else _as_1d(reference_values)
    finite = reference[np.isfinite(reference)]
    baseline = finite[: min(warmup, finite.size)]
    center, scale = _robust_location_scale(baseline)
    state = center
    scores = np.full(array.shape, np.nan, dtype=float)
    alarms = np.zeros(array.shape, dtype=bool)
    for index, value in enumerate(array):
        if not np.isfinite(value):
            continue
        time_index = max(index + 1, 1)
        variance_factor = (alpha / (2.0 - alpha)) * (
            1.0 - (1.0 - alpha) ** (2 * time_index)
        )
        denominator = max(scale * np.sqrt(variance_factor), 1e-9)
        score = abs(float(value) - state) / denominator
        scores[index] = score
        alarms[index] = score >= threshold
        state = alpha * float(value) + (1.0 - alpha) * state
    return {"score": scores, "alarm": alarms}


def cusum_detector(
    values: ArrayLike,
    *,
    drift: float = 0.5,
    threshold: float = 5.0,
    reference: float | None = None,
    scale: float | None = None,
    warmup: int = 20,
    reference_values: ArrayLike | None = None,
) -> dict[str, np.ndarray]:
    """Two-sided standardized CUSUM for persistent mean shifts."""
    array = _as_1d(values)
    if drift < 0.0:
        raise ValueError("drift must be non-negative")
    if threshold <= 0.0:
        raise ValueError("threshold must be positive")
    if warmup < 2:
        raise ValueError("warmup must be at least 2")
    reference_data = array if reference_values is None else _as_1d(reference_values)
    finite = reference_data[np.isfinite(reference_data)]
    baseline = finite[: min(warmup, finite.size)]
    estimated_center, estimated_scale = _robust_location_scale(baseline)
    center = estimated_center if reference is None else float(reference)
    spread = estimated_scale if scale is None else float(scale)
    if not np.isfinite(center) or not np.isfinite(spread) or spread <= 0.0:
        raise ValueError("reference must be finite and scale must be positive")
    positive = np.zeros(array.shape, dtype=float)
    negative = np.zeros(array.shape, dtype=float)
    alarms = np.zeros(array.shape, dtype=bool)
    pos_sum = 0.0
    neg_sum = 0.0
    for index, value in enumerate(array):
        if not np.isfinite(value):
            continue
        z_value = (float(value) - center) / spread
        pos_sum = max(0.0, pos_sum + z_value - drift)
        neg_sum = min(0.0, neg_sum + z_value + drift)
        positive[index] = pos_sum
        negative[index] = neg_sum
        alarms[index] = pos_sum >= threshold or -neg_sum >= threshold
    return {"positive": positive, "negative": negative, "alarm": alarms}


def iqr_detector(
    values: ArrayLike,
    *,
    multiplier: float = 1.5,
    reference_values: ArrayLike | None = None,
) -> dict[str, Any]:
    """Flag global IQR outliers; reference_values should be clean calibration data."""
    array = _as_1d(values)
    if multiplier <= 0.0:
        raise ValueError("multiplier must be positive")
    reference = array if reference_values is None else _as_1d(reference_values)
    finite = reference[np.isfinite(reference)]
    q1, q3 = np.quantile(finite, [0.25, 0.75])
    spread = float(q3 - q1)
    lower = float(q1 - multiplier * spread)
    upper = float(q3 + multiplier * spread)
    alarms = np.isfinite(array) & ((array < lower) | (array > upper))
    return {"alarm": alarms, "lower_bound": lower, "upper_bound": upper}


def stuck_at_detector(
    values: ArrayLike,
    *,
    window: int = 10,
    min_run: int = 8,
    tolerance: float = 1e-8,
) -> np.ndarray:
    """Detect near-constant runs over a trailing window.

    This is a signal-level indicator only. A truly stable process can also
    produce a constant signal; check process state and redundant sensors.
    """
    array = _as_1d(values)
    if window < 2:
        raise ValueError("window must be at least 2")
    if min_run < 2 or min_run > window:
        raise ValueError("min_run must be between 2 and window")
    if tolerance < 0.0:
        raise ValueError("tolerance must be non-negative")
    flags = np.zeros(array.shape, dtype=bool)
    for index in range(array.size):
        start = max(0, index - window + 1)
        segment = array[start : index + 1]
        finite = segment[np.isfinite(segment)]
        if finite.size < min_run:
            continue
        if float(np.max(finite) - np.min(finite)) <= tolerance:
            flags[index] = True
    return flags


def fuse_binary_votes(
    detector_outputs: Mapping[str, ArrayLike],
    *,
    min_votes: int = 2,
) -> dict[str, np.ndarray]:
    """Combine same-length detector flags using an explicit vote threshold."""
    if not detector_outputs:
        raise ValueError("detector_outputs must not be empty")
    if min_votes < 1 or min_votes > len(detector_outputs):
        raise ValueError("min_votes must be between 1 and detector count")
    arrays = {name: np.asarray(flags, dtype=bool) for name, flags in detector_outputs.items()}
    if any(array.ndim != 1 for array in arrays.values()):
        raise ValueError("all detector outputs must be one-dimensional")
    lengths = {array.size for array in arrays.values()}
    if len(lengths) != 1:
        raise ValueError("all detector outputs must have the same length")
    votes = np.sum(np.vstack(list(arrays.values())), axis=0)
    return {"votes": votes, "alarm": votes >= min_votes}

"""Deterministic bootstrap uncertainty and paired detector comparisons."""
from __future__ import annotations

from collections.abc import Sequence
from math import isfinite

import numpy as np


def _validated_values(
    values: Sequence[float] | np.ndarray,
    *,
    name: str,
    minimum: int = 3,
) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size < minimum:
        raise ValueError(f"{name} must be a one-dimensional array with at least {minimum} values")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must contain only finite values")
    return array


def _bootstrap_means(
    values: np.ndarray,
    *,
    n_resamples: int,
    seed: int,
) -> np.ndarray:
    rng = np.random.default_rng(seed)
    estimates = np.empty(n_resamples, dtype=float)
    batch_size = max(1, min(2048, n_resamples))
    start = 0
    while start < n_resamples:
        count = min(batch_size, n_resamples - start)
        indices = rng.integers(0, values.size, size=(count, values.size))
        estimates[start : start + count] = values[indices].mean(axis=1)
        start += count
    return estimates


def _validate_bootstrap_options(confidence: float, n_resamples: int, seed: int) -> None:
    if isinstance(confidence, bool) or not isfinite(float(confidence)):
        raise ValueError("confidence must be finite and between 0.5 and 0.999")
    if not 0.5 < float(confidence) < 0.999:
        raise ValueError("confidence must be between 0.5 and 0.999")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int):
        raise ValueError("n_resamples must be an integer")
    if not 1_000 <= n_resamples <= 1_000_000:
        raise ValueError("n_resamples must be between 1000 and 1000000")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")


def bootstrap_mean_confidence_interval(
    values: Sequence[float] | np.ndarray,
    *,
    confidence: float = 0.95,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> dict[str, float | int | bool]:
    """Estimate a percentile-bootstrap CI for the mean of repeated runs.

    This is a descriptive non-parametric interval. It does not repair
    dependence between seeds, domain shift, or small-sample limitations.
    """
    _validate_bootstrap_options(confidence, n_resamples, seed)
    array = _validated_values(values, name="values")
    samples = _bootstrap_means(array, n_resamples=n_resamples, seed=seed)
    tail = (1.0 - float(confidence)) / 2.0
    lower, upper = np.quantile(samples, [tail, 1.0 - tail])
    return {
        "n_repeats": int(array.size),
        "mean": float(array.mean()),
        "sample_std": float(array.std(ddof=1)),
        "confidence": float(confidence),
        "ci_lower": float(lower),
        "ci_upper": float(upper),
        "n_resamples": int(n_resamples),
        "seed": int(seed),
        "low_repeat_count": bool(array.size < 10),
    }


def paired_bootstrap_comparison(
    reference_values: Sequence[float] | np.ndarray,
    candidate_values: Sequence[float] | np.ndarray,
    *,
    confidence: float = 0.95,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> dict[str, float | int | bool | None]:
    """Compare paired runs using candidate-minus-reference bootstrap deltas.

    Cohen's dz is computed from paired differences. It is None when the
    difference standard deviation is zero because the statistic is undefined.
    A positive mean delta favours the candidate only for metrics where larger
    values are better; the caller must interpret metric direction.
    """
    _validate_bootstrap_options(confidence, n_resamples, seed)
    reference = _validated_values(reference_values, name="reference_values", minimum=1)
    candidate = _validated_values(candidate_values, name="candidate_values", minimum=1)
    if reference.shape != candidate.shape:
        raise ValueError("reference_values and candidate_values must be paired and equal length")
    if reference.size < 3:
        raise ValueError("paired arrays must contain at least 3 aligned values")
    differences = candidate - reference
    samples = _bootstrap_means(
        differences,
        n_resamples=n_resamples,
        seed=seed,
    )
    tail = (1.0 - float(confidence)) / 2.0
    lower, upper = np.quantile(samples, [tail, 1.0 - tail])
    std = float(differences.std(ddof=1))
    mean_delta = float(differences.mean())
    effect_size = (
        mean_delta / std
        if std > 1e-12 * max(1.0, abs(mean_delta))
        else None
    )
    return {
        "n_pairs": int(differences.size),
        "mean_difference_candidate_minus_reference": mean_delta,
        "sample_std_difference": std,
        "ci_lower": float(lower),
        "ci_upper": float(upper),
        "confidence": float(confidence),
        "cohens_dz": float(effect_size) if effect_size is not None else None,
        "positive_difference_rate": float(np.mean(differences > 0)),
        "tie_rate": float(np.mean(differences == 0)),
        "n_resamples": int(n_resamples),
        "seed": int(seed),
        "low_repeat_count": bool(differences.size < 10),
    }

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


def paired_sign_flip_permutation_test(
    reference_values: Sequence[float] | np.ndarray,
    candidate_values: Sequence[float] | np.ndarray,
    *,
    seed: int = 42,
    n_resamples: int = 20_000,
    exact_max_pairs: int = 16,
) -> dict[str, float | int | bool | str]:
    """Run a two-sided paired sign-flip test on candidate-minus-reference deltas.

    For at most exact_max_pairs pairs, all 2**n sign assignments are
    enumerated exactly. Larger samples use a reproducible Monte Carlo test with
    the plus-one correction. The test assumes paired differences are
    exchangeable under sign changes (a symmetric null); it is not a
    distribution-free substitute for an independent dataset/device holdout.
    """
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if isinstance(exact_max_pairs, bool) or not isinstance(exact_max_pairs, int):
        raise ValueError("exact_max_pairs must be an integer")
    if not 3 <= exact_max_pairs <= 20:
        raise ValueError("exact_max_pairs must be between 3 and 20")
    if isinstance(n_resamples, bool) or not isinstance(n_resamples, int):
        raise ValueError("n_resamples must be an integer")
    if not 1_000 <= n_resamples <= 1_000_000:
        raise ValueError("n_resamples must be between 1000 and 1000000")

    reference = _validated_values(reference_values, name="reference_values", minimum=1)
    candidate = _validated_values(candidate_values, name="candidate_values", minimum=1)
    if reference.shape != candidate.shape:
        raise ValueError("reference_values and candidate_values must be paired and equal length")
    if reference.size < 3:
        raise ValueError("paired arrays must contain at least 3 aligned values")

    differences = candidate - reference
    observed = float(np.mean(differences))
    threshold = abs(observed) - 1e-12 * max(1.0, abs(observed))
    if differences.size <= exact_max_pairs:
        assignment_count = 1 << int(differences.size)
        indices = np.arange(assignment_count, dtype=np.uint64)[:, None]
        bit_positions = np.arange(differences.size, dtype=np.uint64)[None, :]
        bits = ((indices >> bit_positions) & 1).astype(np.int8)
        signs = (2 * bits - 1).astype(float)
        null_statistics = np.mean(signs * differences[None, :], axis=1)
        extreme = int(np.count_nonzero(np.abs(null_statistics) >= threshold))
        p_value = extreme / assignment_count
        method = "exact_two_sided_paired_sign_flip"
        exact = True
        permutations = assignment_count
    else:
        rng = np.random.default_rng(seed)
        extreme = 0
        completed = 0
        batch_size = max(1, min(2_048, n_resamples))
        while completed < n_resamples:
            count = min(batch_size, n_resamples - completed)
            signs = rng.choice(np.array([-1.0, 1.0]), size=(count, differences.size))
            null_statistics = np.mean(signs * differences[None, :], axis=1)
            extreme += int(np.count_nonzero(np.abs(null_statistics) >= threshold))
            completed += count
        p_value = (extreme + 1) / (n_resamples + 1)
        method = "monte_carlo_two_sided_paired_sign_flip"
        exact = False
        permutations = n_resamples

    return {
        "n_pairs": int(differences.size),
        "mean_difference_candidate_minus_reference": observed,
        "p_value_two_sided": float(min(1.0, max(0.0, p_value))),
        "method": method,
        "exact": exact,
        "permutations": int(permutations),
        "seed": int(seed),
    }


def holm_adjust_pvalues(p_values: Sequence[float] | np.ndarray) -> np.ndarray:
    """Return Holm step-down adjusted p-values in the original input order."""
    values = np.asarray(p_values, dtype=float)
    if values.ndim != 1:
        raise ValueError("p_values must be one-dimensional")
    if values.size == 0:
        return np.asarray([], dtype=float)
    if not np.isfinite(values).all() or (values < 0.0).any() or (values > 1.0).any():
        raise ValueError("p_values must be finite values in [0, 1]")

    order = np.argsort(values, kind="stable")
    ranked = values[order]
    family_size = ranked.size
    multipliers = family_size - np.arange(family_size, dtype=float)
    adjusted_ranked = np.maximum.accumulate(multipliers * ranked)
    adjusted_ranked = np.minimum(adjusted_ranked, 1.0)
    adjusted = np.empty_like(adjusted_ranked)
    adjusted[order] = adjusted_ranked
    return adjusted

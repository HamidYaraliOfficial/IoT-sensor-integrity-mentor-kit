"""Tests for bootstrap uncertainty and paired detector comparisons."""
from __future__ import annotations

import numpy as np
import pytest

from iot_sensor_integrity.evaluation.statistical_analysis import (
    bootstrap_mean_confidence_interval,
    paired_bootstrap_comparison,
    paired_sign_flip_permutation_test,
    holm_adjust_pvalues,
)


def test_bootstrap_mean_interval_is_reproducible_and_contains_sample_mean() -> None:
    values = np.asarray([0.72, 0.75, 0.78, 0.74, 0.81, 0.77, 0.76, 0.79, 0.73, 0.8])
    first = bootstrap_mean_confidence_interval(
        values,
        confidence=0.95,
        n_resamples=5000,
        seed=17,
    )
    second = bootstrap_mean_confidence_interval(
        values,
        confidence=0.95,
        n_resamples=5000,
        seed=17,
    )

    assert first == second
    assert first["ci_lower"] <= first["mean"] <= first["ci_upper"]
    assert first["n_repeats"] == 10
    assert first["low_repeat_count"] is False


def test_paired_bootstrap_reports_candidate_minus_reference_and_effect_size() -> None:
    reference = np.asarray([0.6, 0.62, 0.58, 0.64, 0.61, 0.59, 0.63, 0.60, 0.62, 0.61])
    candidate = reference + np.asarray([0.08, 0.06, 0.09, 0.07, 0.05, 0.08, 0.06, 0.09, 0.07, 0.08])
    report = paired_bootstrap_comparison(
        reference,
        candidate,
        n_resamples=5000,
        seed=23,
    )

    assert report["n_pairs"] == 10
    assert report["mean_difference_candidate_minus_reference"] == pytest.approx(0.073)
    assert report["ci_lower"] > 0.0
    assert report["cohens_dz"] > 0.0
    assert report["positive_difference_rate"] == 1.0
    assert report["low_repeat_count"] is False


def test_paired_effect_size_is_none_when_all_differences_are_constant() -> None:
    report = paired_bootstrap_comparison(
        [0.1, 0.2, 0.3],
        [0.2, 0.3, 0.4],
        n_resamples=1000,
    )
    assert report["mean_difference_candidate_minus_reference"] == pytest.approx(0.1)
    assert report["cohens_dz"] is None
    assert report["low_repeat_count"] is True


@pytest.mark.parametrize(
    "values",
    [
        [],
        [[0.1, 0.2], [0.3, 0.4]],
        [0.1, float("nan"), 0.3],
        [0.1, float("inf"), 0.3],
        [0.1, 0.2],
    ],
)
def test_bootstrap_rejects_invalid_or_too_small_samples(values) -> None:
    with pytest.raises(ValueError):
        bootstrap_mean_confidence_interval(values, n_resamples=1000)


def test_exact_paired_sign_flip_permutation_test_is_reproducible() -> None:
    report = paired_sign_flip_permutation_test(
        [0.0, 0.0, 0.0],
        [1.0, 1.0, 1.0],
    )

    assert report["n_pairs"] == 3
    assert report["mean_difference_candidate_minus_reference"] == pytest.approx(1.0)
    assert report["p_value_two_sided"] == pytest.approx(0.25)
    assert report["exact"] is True
    assert report["permutations"] == 8
    assert report["method"] == "exact_two_sided_paired_sign_flip"


def test_monte_carlo_paired_sign_flip_is_seeded_and_plus_one_corrected() -> None:
    reference = np.zeros(17)
    candidate = np.linspace(0.1, 0.9, 17)
    first = paired_sign_flip_permutation_test(
        reference,
        candidate,
        seed=17,
        n_resamples=2_000,
    )
    second = paired_sign_flip_permutation_test(
        reference,
        candidate,
        seed=17,
        n_resamples=2_000,
    )

    assert first == second
    assert first["exact"] is False
    assert first["permutations"] == 2_000
    assert 0.0 < first["p_value_two_sided"] <= 1.0


def test_holm_adjustment_is_monotone_and_restores_input_order() -> None:
    adjusted = holm_adjust_pvalues([0.01, 0.04, 0.03])

    assert adjusted.tolist() == pytest.approx([0.03, 0.06, 0.06])
    assert np.all(adjusted >= np.asarray([0.01, 0.04, 0.03]))
    assert np.all((adjusted >= 0.0) & (adjusted <= 1.0))


@pytest.mark.parametrize(
    "values",
    [
        [0.1, float("nan")],
        [-0.01, 0.2],
        [0.2, 1.01],
        [[0.1, 0.2]],
    ],
)
def test_holm_rejects_invalid_p_values(values) -> None:
    with pytest.raises(ValueError):
        holm_adjust_pvalues(values)


def test_sign_flip_rejects_unpaired_or_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="equal length"):
        paired_sign_flip_permutation_test([0.1, 0.2, 0.3], [0.2, 0.3])
    with pytest.raises(ValueError, match="finite"):
        paired_sign_flip_permutation_test(
            [0.1, 0.2, 0.3],
            [0.2, float("nan"), 0.4],
        )


def test_paired_comparison_rejects_unpaired_or_nonfinite_inputs() -> None:
    with pytest.raises(ValueError, match="equal length"):
        paired_bootstrap_comparison([0.1, 0.2, 0.3], [0.2, 0.3])
    with pytest.raises(ValueError, match="finite"):
        paired_bootstrap_comparison(
            [0.1, 0.2, 0.3],
            [0.2, float("nan"), 0.4],
        )


@pytest.mark.parametrize(
    "kwargs",
    [
        {"confidence": 0.5},
        {"confidence": 0.999},
        {"n_resamples": 999},
        {"n_resamples": 1_000_001},
        {"seed": True},
    ],
)
def test_invalid_bootstrap_options_are_rejected(kwargs) -> None:
    with pytest.raises(ValueError):
        bootstrap_mean_confidence_interval([0.1, 0.2, 0.3], **kwargs)

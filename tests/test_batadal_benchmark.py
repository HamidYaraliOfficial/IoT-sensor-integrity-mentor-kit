from __future__ import annotations

import numpy as np
import pandas as pd

from experiments.scripts.run_batadal_benchmark import (
    ATTACK_WINDOWS,
    CALIBRATION_FPRS,
    EVENT_FAE_BUDGETS,
    EVENT_DUTY_CAP,
    _alarm_event_count,
    _calibrate_event_fae_threshold,
    batadal_official_scores,
    reconstruct_official_attack_labels,
)


def test_official_batadal_attack_windows_reconstruct_407_hourly_rows() -> None:
    timestamps = pd.Series(
        pd.date_range("2017-01-04 00:00:00", "2017-04-01 00:00:00", freq="h")
    )
    labels, event_ids = reconstruct_official_attack_labels(timestamps)
    assert len(labels) == 2089
    assert int(labels.sum()) == 407
    assert len(ATTACK_WINDOWS) == 7
    assert len({value for value in event_ids if value is not None}) == 7
    counts = [
        sum(value == f"BATADAL-{attack['attack_id']:02d}" for value in event_ids)
        for attack in ATTACK_WINDOWS
    ]
    assert counts == [70, 65, 31, 31, 100, 80, 30]


def test_batadal_official_score_matches_perfect_and_always_normal_controls() -> None:
    timestamps = pd.Series(
        pd.date_range("2017-01-04 00:00:00", "2017-04-01 00:00:00", freq="h")
    )
    labels, _ = reconstruct_official_attack_labels(timestamps)

    perfect = batadal_official_scores(timestamps, labels, labels.copy())
    assert perfect["s_ttd"] == 1.0
    assert perfect["s_cm"] == 1.0
    assert perfect["batadal_score"] == 1.0
    assert all(item["time_to_detection_hours"] == 0 for item in perfect["attack_time_to_detection"])

    no_alerts = batadal_official_scores(
        timestamps, labels, np.zeros(len(labels), dtype=np.int8)
    )
    assert no_alerts["s_ttd"] == 0.0
    assert no_alerts["specificity"] == 1.0
    assert no_alerts["s_cm"] == 0.5
    assert no_alerts["batadal_score"] == 0.25
    assert all(not item["detected"] for item in no_alerts["attack_time_to_detection"])

    always_attack = batadal_official_scores(
        timestamps, labels, np.ones(len(labels), dtype=np.int8)
    )
    assert always_attack["s_ttd"] == 1.0
    assert always_attack["specificity"] == 0.0
    assert always_attack["s_cm"] == 0.5
    assert always_attack["batadal_score"] == 0.75
    assert all(item["time_to_detection_hours"] == 0 for item in always_attack["attack_time_to_detection"])


def test_normal_only_calibration_grid_is_predeclared() -> None:
    assert CALIBRATION_FPRS == (0.0025, 0.005, 0.01, 0.02, 0.05)
    assert tuple(sorted(CALIBRATION_FPRS)) == CALIBRATION_FPRS
    assert len(set(CALIBRATION_FPRS)) == len(CALIBRATION_FPRS)


def test_event_fae_threshold_respects_alarm_rate_and_duty_cap() -> None:
    scores = np.asarray([
        0.1, 0.9, 0.1, 0.1, 0.8, 0.1, 0.7, 0.1,
        0.6, 0.1, 0.1, 0.5, 0.1, 0.4, 0.1, 0.3,
    ])
    selected = _calibrate_event_fae_threshold(
        scores,
        target_fae_per_hour=0.2,
        duty_cap=0.25,
    )
    predictions = (scores >= selected["threshold"]).astype(np.int8)
    achieved_fae = _alarm_event_count(predictions) / len(scores)
    duty = float(predictions.mean())
    assert achieved_fae <= 0.2
    assert duty <= 0.25
    assert selected["calibration_fae_per_hour"] == achieved_fae
    assert selected["calibration_duty_fraction"] == duty
    assert selected["threshold_comparison_operator"] == ">="


def test_event_fae_budgets_are_predeclared_and_hourly() -> None:
    assert EVENT_FAE_BUDGETS == (0.01, 0.025, 0.05, 0.1, 0.2, 0.5)
    assert EVENT_DUTY_CAP == 0.25
    assert _alarm_event_count(np.asarray([0, 1, 1, 0, 1, 0, 1, 1])) == 3


def test_event_fae_zero_alarm_fallback_uses_strictly_higher_threshold() -> None:
    scores = np.full(16, 0.5, dtype=float)
    selected = _calibrate_event_fae_threshold(
        scores,
        target_fae_per_hour=0.01,
        duty_cap=0.25,
    )
    predictions = (scores >= selected["threshold"]).astype(np.int8)
    assert selected["threshold_policy"] == "zero_alarm_fallback_if_no_candidate_meets_A1_budgets"
    assert selected["threshold_comparison_operator"] == ">="
    assert not predictions.any()
    assert selected["calibration_fae_per_hour"] == 0.0
    assert selected["calibration_duty_fraction"] == 0.0

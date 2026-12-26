from __future__ import annotations

import numpy as np
import pandas as pd

from experiments.scripts.run_batadal_benchmark import (
    ATTACK_WINDOWS,
    CALIBRATION_FPRS,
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

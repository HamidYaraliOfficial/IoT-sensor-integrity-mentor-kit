from __future__ import annotations

import numpy as np
import pytest


def test_smoothing_removes_isolated_alarms_and_keeps_sustained_runs():
    from iot_sensor_integrity.detection.event_postprocessing import smooth_attack_predictions

    predictions = ["fdi", "normal", "fdi", "fdi", "fdi", "normal"]
    output = smooth_attack_predictions(
        predictions,
        ["s1"] * 6,
        ["scenario-a"] * 6,
        min_run=3,
    )
    assert output.tolist() == ["normal", "normal", "fdi", "fdi", "fdi", "normal"]


def test_smoothing_isolates_sensor_and_scenario_streams():
    from iot_sensor_integrity.detection.event_postprocessing import smooth_attack_predictions

    output = smooth_attack_predictions(
        ["fdi", "fdi", "fdi", "fdi"],
        ["s1", "s1", "s1", "s1"],
        ["a", "a", "b", "b"],
        min_run=3,
    )
    assert output.tolist() == ["normal"] * 4


def test_smoothing_uses_majority_label_for_a_sustained_run():
    from iot_sensor_integrity.detection.event_postprocessing import smooth_attack_predictions

    output = smooth_attack_predictions(
        ["fdi", "fdi", "replay", "fdi"],
        ["s1"] * 4,
        ["a"] * 4,
        min_run=3,
    )
    assert output.tolist() == ["fdi"] * 4


@pytest.mark.parametrize("min_run", [0, -1])
def test_smoothing_rejects_invalid_min_run(min_run):
    from iot_sensor_integrity.detection.event_postprocessing import smooth_attack_predictions

    with pytest.raises(ValueError):
        smooth_attack_predictions(["normal"], ["s1"], ["a"], min_run=min_run)

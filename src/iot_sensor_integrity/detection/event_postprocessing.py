"""Temporal post-processing for point-level attack-type predictions."""
from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

import numpy as np


def smooth_attack_predictions(
    predictions: Sequence[str],
    sensor_ids: Sequence[str],
    scenario_ids: Sequence[str],
    *,
    min_run: int = 3,
    normal_label: str = "normal",
) -> np.ndarray:
    """Suppress isolated alarms and majority-label sustained predicted runs.

    Runs are formed independently for each (sensor_id, scenario_id) stream.
    Consecutive non-normal point predictions shorter than min_run are changed
    to normal. Longer runs receive the deterministic majority attack label.
    This is temporal post-processing, not a learned detector; min_run must be
    selected on validation data and then frozen before test evaluation.
    """
    labels = np.asarray(predictions, dtype=object)
    sensors = np.asarray(sensor_ids, dtype=str)
    scenarios = np.asarray(scenario_ids, dtype=str)
    if labels.ndim != 1 or sensors.ndim != 1 or scenarios.ndim != 1:
        raise ValueError("predictions, sensor_ids and scenario_ids must be one-dimensional")
    if not (labels.size == sensors.size == scenarios.size):
        raise ValueError("predictions, sensor_ids and scenario_ids must have equal lengths")
    if labels.size == 0:
        raise ValueError("at least one prediction is required")
    if min_run < 1:
        raise ValueError("min_run must be positive")
    if np.any(labels == ""):
        raise ValueError("predicted labels must not be empty")

    output = labels.copy()
    groups: dict[tuple[str, str], list[int]] = {}
    for index, key in enumerate(zip(sensors, scenarios, strict=True)):
        groups.setdefault((str(key[0]), str(key[1])), []).append(index)

    for indices in groups.values():
        positions = np.asarray(indices, dtype=int)
        active = output[positions] != normal_label
        cursor = 0
        while cursor < positions.size:
            if not active[cursor]:
                cursor += 1
                continue
            end = cursor + 1
            while end < positions.size and active[end]:
                end += 1
            run_positions = positions[cursor:end]
            if run_positions.size < min_run:
                output[run_positions] = normal_label
            else:
                counts = Counter(output[run_positions].tolist())
                majority = sorted(counts, key=lambda value: (-counts[value], value))[0]
                output[run_positions] = majority
            cursor = end
    return output

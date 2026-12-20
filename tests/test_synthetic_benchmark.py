from __future__ import annotations

import json

import pandas as pd
import pytest

from iot_sensor_integrity.evaluation.synthetic_benchmark import (
    DETECTOR_NAMES,
    run_synthetic_benchmark,
)


def test_multi_seed_benchmark_writes_point_event_and_reproducibility_evidence(
    tmp_path,
) -> None:
    first = run_synthetic_benchmark(
        tmp_path / "first",
        seeds=(7, 17),
        levels=(1,),
        samples_per_sensor=1_000,
        calibration_samples=100,
    )
    second = run_synthetic_benchmark(
        tmp_path / "second",
        seeds=(7, 17),
        levels=(1,),
        samples_per_sensor=1_000,
        calibration_samples=100,
    )

    assert first["status"] == "completed"
    assert first["dataset_scenario_count"] == 2
    assert first["run_count"] == 2 * len(DETECTOR_NAMES)
    assert first["ground_truth_policy"]["labels_used_for_detector_selection"] is False
    assert first["ground_truth_policy"]["ground_truth_used_only_for_metrics"] is True
    assert first["dataset_sha256"] == second["dataset_sha256"]

    runs = pd.read_csv(tmp_path / "first" / "benchmark_runs.csv")
    aggregates = pd.read_csv(tmp_path / "first" / "benchmark_aggregates.csv")
    assert set(runs["detector"]) == set(DETECTOR_NAMES)
    assert runs["dataset_sha256"].nunique() == 2
    assert runs["event_count"].eq(6).all()
    assert runs["f1"].between(0.0, 1.0).all()
    assert runs["event_f1"].between(0.0, 1.0).all()
    assert runs["false_alarms_per_sensor_hour"].ge(0.0).all()
    assert len(aggregates) == len(DETECTOR_NAMES)
    assert aggregates["f1_mean"].between(0.0, 1.0).all()
    assert aggregates["f1_std"].ge(0.0).all()

    saved = json.loads(
        (tmp_path / "first" / "benchmark_summary.json").read_text(encoding="utf-8")
    )
    assert saved["calibration"]["selection"] == "sample_index < 100"
    assert saved["dataset_sha256"] == first["dataset_sha256"]
    assert saved["detector_configuration"]["majority_vote"]["min_votes"] == 3


@pytest.mark.parametrize(
    "kwargs",
    [
        {"seeds": ()},
        {"seeds": (7, 7)},
        {"levels": (4,)},
        {"samples_per_sensor": 999},
        {"calibration_samples": 120},
        {"calibration_samples": 10},
    ],
)
def test_benchmark_rejects_invalid_scenario_configuration(tmp_path, kwargs) -> None:
    with pytest.raises(ValueError):
        run_synthetic_benchmark(tmp_path, **kwargs)

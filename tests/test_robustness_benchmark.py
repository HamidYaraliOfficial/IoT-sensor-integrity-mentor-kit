"""Tests for deterministic and leakage-safe synthetic robustness evaluation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.evaluation.robustness_benchmark import (
    ROBUSTNESS_SCENARIOS,
    apply_sensor_perturbation,
    run_robustness_benchmark,
)


def _small_frame() -> pd.DataFrame:
    rows = []
    rng = np.random.default_rng(42)
    for sensor_index, sensor_id in enumerate(("temperature", "pressure")):
        values = rng.normal(10.0 + sensor_index * 100.0, 0.5, 200)
        for sample_index, value in enumerate(values):
            rows.append(
                {
                    "sensor_id": sensor_id,
                    "sample_index": sample_index,
                    "value": float(value),
                    "label": int(sample_index >= 150),
                    "attack_type": "FDI" if sample_index >= 150 else None,
                    "attack_event_id": "event-1" if sample_index >= 150 else None,
                }
            )
    return pd.DataFrame(rows)


@pytest.mark.parametrize("scenario", tuple(ROBUSTNESS_SCENARIOS))
def test_perturbations_are_finite_deterministic_and_do_not_mutate_input(scenario) -> None:
    original = _small_frame()
    before = original.copy(deep=True)

    first, first_meta = apply_sensor_perturbation(
        original,
        scenario=scenario,
        seed=17,
        calibration_samples=100,
    )
    second, second_meta = apply_sensor_perturbation(
        original,
        scenario=scenario,
        seed=17,
        calibration_samples=100,
    )

    pd.testing.assert_frame_equal(original, before)
    pd.testing.assert_frame_equal(first, second)
    assert first_meta == second_meta
    assert np.isfinite(first["value"].to_numpy(dtype=float)).all()
    assert first["label"].equals(original["label"])
    assert first["attack_type"].equals(original["attack_type"])
    assert first["attack_event_id"].equals(original["attack_event_id"])


def test_perturbation_is_independent_of_ground_truth_columns() -> None:
    frame = _small_frame()
    input_columns = ["sensor_id", "sample_index", "value"]
    with_labels, _ = apply_sensor_perturbation(
        frame,
        scenario="noise_0_25sigma",
        seed=91,
        calibration_samples=100,
    )
    without_labels, _ = apply_sensor_perturbation(
        frame[input_columns],
        scenario="noise_0_25sigma",
        seed=91,
        calibration_samples=100,
    )

    np.testing.assert_array_equal(
        with_labels["value"].to_numpy(),
        without_labels["value"].to_numpy(),
    )


def test_missingness_uses_forward_fill_and_reports_imputed_samples() -> None:
    frame = _small_frame()
    perturbed, metadata = apply_sensor_perturbation(
        frame,
        scenario="missing_5pct",
        seed=13,
        calibration_samples=100,
    )

    assert metadata["imputed_samples"] > 0
    assert metadata["affected_samples"] == metadata["imputed_samples"]
    for _sensor_id, sensor in perturbed.groupby("sensor_id"):
        assert np.isfinite(sensor["value"].to_numpy(dtype=float)).all()


def test_clean_scenario_preserves_values_exactly() -> None:
    frame = _small_frame()
    perturbed, metadata = apply_sensor_perturbation(
        frame,
        scenario="clean",
        seed=7,
        calibration_samples=100,
    )

    np.testing.assert_array_equal(frame["value"].to_numpy(), perturbed["value"].to_numpy())
    assert metadata["affected_samples"] == 0
    assert metadata["imputed_samples"] == 0


def test_robustness_benchmark_writes_deterministic_point_and_event_reports(
    tmp_path,
) -> None:
    scenarios = (
        "clean",
        "noise_0_25sigma",
        "missing_1pct",
        "gradual_drift_0_50sigma",
        "random_spikes_1permille",
    )
    first = run_robustness_benchmark(
        tmp_path / "first",
        seeds=(7,),
        levels=(1,),
        scenarios=scenarios,
        samples_per_sensor=1_000,
        calibration_samples=100,
    )
    second = run_robustness_benchmark(
        tmp_path / "second",
        seeds=(7,),
        levels=(1,),
        scenarios=scenarios,
        samples_per_sensor=1_000,
        calibration_samples=100,
    )

    assert first["status"] == "completed"
    assert first["run_count"] == len(scenarios) * 6
    assert first["ground_truth_policy"]["labels_used_for_perturbation"] is False
    assert first["ground_truth_policy"]["attack_metadata_used_for_perturbation"] is False
    assert first["ground_truth_policy"]["ground_truth_used_only_for_metrics"] is True
    assert first["dataset_sha256"] == second["dataset_sha256"]
    assert first["perturbation_sha256"] == second["perturbation_sha256"]

    runs = pd.read_csv(tmp_path / "first" / "robustness_runs.csv")
    aggregates = pd.read_csv(tmp_path / "first" / "robustness_aggregates.csv")
    assert set(runs["scenario"]) == set(scenarios)
    assert runs["detector"].nunique() == 6
    assert len(aggregates) == len(scenarios) * 6
    assert runs["f1"].between(0.0, 1.0).all()
    assert runs["event_f1"].between(0.0, 1.0).all()
    assert runs["false_alarms_per_sensor_hour"].ge(0.0).all()

    saved = json.loads(
        (tmp_path / "first" / "robustness_summary.json").read_text(encoding="utf-8")
    )
    assert saved["perturbation_sha256"] == first["perturbation_sha256"]
    assert saved["outputs"]["runs_csv"] == "robustness_runs.csv"
    assert saved["outputs"]["report_markdown"] == "robustness_report.md"
    assert saved["outputs"]["run_manifest"] == "robustness_manifest.json"

    report_markdown = (tmp_path / "first" / "robustness_report.md").read_text(
        encoding="utf-8"
    )
    assert "Synthetic educational evaluation" in report_markdown
    assert "Ground-truth isolation" in report_markdown
    assert "Aggregate results" in report_markdown
    assert "Perturbation fingerprints" in report_markdown
    assert "Perturbation scenario configuration" in report_markdown

    manifest = json.loads(
        (tmp_path / "first" / "robustness_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["schema_version"] == 1
    assert manifest["manifest_self_hash"] is None
    assert manifest["dataset_sha256"] == first["dataset_sha256"]
    assert manifest["perturbation_sha256"] == first["perturbation_sha256"]
    assert manifest["run_configuration"]["scenario_configurations"] == first["scenario_configurations"]
    assert set(manifest["artifacts"]) == {
        "runs_csv",
        "aggregates_csv",
        "summary_json",
        "report_markdown",
    }
    for artifact in manifest["artifacts"].values():
        artifact_path = Path(artifact["path"])
        assert artifact_path.is_file()
        assert artifact["size_bytes"] == artifact_path.stat().st_size
        assert artifact["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"scenarios": ()},
        {"scenarios": ("clean", "clean")},
        {"scenarios": ("unknown",)},
        {"seeds": ()},
        {"levels": (4,)},
        {"samples_per_sensor": 999},
        {"calibration_samples": 120},
    ],
)
def test_robustness_benchmark_rejects_invalid_configuration(tmp_path, kwargs) -> None:
    with pytest.raises(ValueError):
        run_robustness_benchmark(tmp_path, **kwargs)

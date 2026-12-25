from __future__ import annotations

import hashlib
import json
from pathlib import Path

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
    assert first["ground_truth_policy"]["base_detector_parameters_use_labels"] is False
    assert first["ground_truth_policy"]["weighted_ensemble_fit_uses_source_sensor_labels"] is True
    assert first["ground_truth_policy"]["held_out_sensor_labels_used_for_fit"] is False
    assert first["ground_truth_policy"]["held_out_sensor_labels_used_for_threshold_selection"] is False
    assert first["ground_truth_policy"]["held_out_sensor_labels_used_only_after_prediction_for_metrics"] is True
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
    assert saved["outputs"]["report_markdown"] == "benchmark_report.md"
    assert saved["outputs"]["run_manifest"] == "benchmark_manifest.json"

    report_markdown = (tmp_path / "first" / "benchmark_report.md").read_text(
        encoding="utf-8"
    )
    assert "Synthetic educational evaluation" in report_markdown
    assert "Ground-truth isolation" in report_markdown
    assert "Aggregate results" in report_markdown
    assert "Detector configuration" in report_markdown
    assert "Leave-one-synthetic-sensor-type-out weighted ensemble" in report_markdown
    assert "Fixed-threshold detector ablation" in report_markdown

    cross_summary = saved["cross_sensor_ensemble"]
    assert cross_summary["status"] == "completed"
    assert cross_summary["protocol"] == "leave_one_synthetic_sensor_type_out"
    assert cross_summary["source_sensor_count"] == 4
    assert cross_summary["held_out_sensor_count_per_seed"] == 5
    assert cross_summary["seed_run_count"] == 2
    assert cross_summary["completed_seed_run_count"] == 2
    assert cross_summary["fold_count"] == 10
    assert cross_summary["completed_fold_count"] == 10

    cross_runs = pd.read_csv(tmp_path / "first" / "cross_sensor_ensemble_runs.csv")
    cross_folds = pd.read_csv(tmp_path / "first" / "cross_sensor_ensemble_folds.csv")
    cross_ablations = pd.read_csv(tmp_path / "first" / "cross_sensor_ensemble_ablations.csv")
    assert len(cross_runs) == 2
    assert cross_runs["status"].eq("completed").all()
    assert cross_runs["valid_sensor_fold_count"].eq(5).all()
    assert len(cross_folds) == 10
    assert cross_folds["fold_status"].eq("completed").all()
    assert (~cross_folds["test_labels_used_for_fit"]).all()
    for _, fold in cross_folds.iterrows():
        source_sensors = json.loads(fold["calibration_sensor_ids"])
        assert fold["test_sensor_id"] not in source_sensors
        weights = json.loads(fold["detector_weights"])
        assert len(weights) == 5
        assert sum(weights.values()) == pytest.approx(1.0)
    ablation_runs = cross_ablations.loc[cross_ablations["status"].eq("completed")]
    assert not ablation_runs.empty
    assert (~ablation_runs["test_labels_used_for_fit"]).all()
    assert ablation_runs["threshold_policy"].eq(
        "frozen_full_model_calibration_threshold"
    ).all()

    manifest = json.loads(
        (tmp_path / "first" / "benchmark_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["schema_version"] == 1
    assert manifest["manifest_self_hash"] is None
    assert manifest["dataset_sha256"] == first["dataset_sha256"]
    assert manifest["run_configuration"]["detector_configuration"] == first["detector_configuration"]
    assert set(manifest["artifacts"]) == {
        "runs_csv",
        "aggregates_csv",
        "pairwise_comparisons_csv",
        "cross_sensor_ensemble_runs_csv",
        "cross_sensor_ensemble_folds_csv",
        "cross_sensor_ensemble_ablations_csv",
        "cross_sensor_ensemble_aggregates_csv",
        "cross_sensor_ensemble_comparisons_csv",
        "cross_sensor_ensemble_ablation_aggregates_csv",
        "cross_sensor_ensemble_ablation_comparisons_csv",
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

def test_three_seed_benchmark_writes_bootstrap_intervals_and_paired_comparisons(
    tmp_path,
) -> None:
    report = run_synthetic_benchmark(
        tmp_path,
        seeds=(7, 17, 29),
        levels=(1,),
        samples_per_sensor=1_000,
        calibration_samples=100,
    )

    assert report["statistical_analysis"]["status"] == "bootstrap_with_paired_permutation"
    assert report["statistical_analysis"]["repeat_count"] == 3
    assert report["statistical_analysis"]["recommended_repeats_for_stronger_inference"] == 10
    assert report["statistical_analysis"]["pairwise_reference"] == "majority_vote"
    assert report["statistical_analysis"]["pairwise_comparison_count"] == 5 * 4

    aggregates = pd.read_csv(tmp_path / "benchmark_aggregates.csv")
    assert aggregates["f1_ci95_lower"].notna().all()
    assert aggregates["f1_ci95_upper"].notna().all()
    assert (aggregates["f1_ci95_lower"] <= aggregates["f1_ci95_upper"]).all()

    comparisons = pd.read_csv(tmp_path / "benchmark_pairwise_comparisons.csv")
    assert len(comparisons) == 20
    assert set(comparisons["candidate_detector"]) == set(DETECTOR_NAMES) - {"majority_vote"}
    assert comparisons["n_pairs"].eq(3).all()
    assert comparisons["low_repeat_count"].all()
    assert comparisons["metric"].nunique() == 4
    assert comparisons["p_value_raw"].between(0.0, 1.0).all()
    assert comparisons["p_value_holm"].between(0.0, 1.0).all()
    assert (comparisons["p_value_holm"] >= comparisons["p_value_raw"]).all()
    assert comparisons["significant_after_holm"].dtype == bool
    assert comparisons["permutation_exact"].all()
    assert comparisons["permutation_count"].eq(8).all()

    saved = json.loads(
        (tmp_path / "benchmark_summary.json").read_text(encoding="utf-8")
    )
    assert saved["outputs"]["pairwise_comparisons_csv"] == "benchmark_pairwise_comparisons.csv"
    assert len(saved["pairwise_comparisons"]) == 20
    assert saved["statistical_analysis"]["hypothesis_test"] == (
        "two-sided paired sign-flip permutation test on seed-aligned deltas"
    )
    assert saved["statistical_analysis"]["multiple_testing_method"] == (
        "Holm step-down correction across all base-detector pairwise comparisons in this benchmark"
    )
    assert saved["statistical_analysis"]["multiple_testing_family_size"] == 20
    assert saved["statistical_analysis"]["significant_comparisons_after_holm"] == int(
        comparisons["significant_after_holm"].sum()
    )

    cross_runs = pd.read_csv(tmp_path / "cross_sensor_ensemble_runs.csv")
    cross_folds = pd.read_csv(tmp_path / "cross_sensor_ensemble_folds.csv")
    cross_ablations = pd.read_csv(tmp_path / "cross_sensor_ensemble_ablations.csv")
    cross_comparisons = pd.read_csv(tmp_path / "cross_sensor_ensemble_comparisons.csv")
    ablation_comparisons = pd.read_csv(
        tmp_path / "cross_sensor_ensemble_ablation_comparisons.csv"
    )
    assert len(cross_runs) == 3
    assert cross_runs["status"].eq("completed").all()
    assert len(cross_folds) == 15
    assert cross_folds["fold_status"].eq("completed").all()
    assert (~cross_folds["test_labels_used_for_fit"]).all()
    assert (~cross_ablations.loc[
        cross_ablations["status"].eq("completed"), "test_labels_used_for_fit"
    ]).all()
    assert len(cross_comparisons) == 4
    assert cross_comparisons["p_value_holm"].between(0.0, 1.0).all()
    assert len(ablation_comparisons) > 0
    assert ablation_comparisons["p_value_holm"].between(0.0, 1.0).all()
    cross_summary = saved["cross_sensor_ensemble"]
    assert cross_summary["comparison_count_vs_majority_vote"] == len(cross_comparisons)
    assert cross_summary["comparison_count_vs_ablations"] == len(ablation_comparisons)
    assert cross_summary["multiple_testing_method"].startswith("Holm step-down")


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
    assert saved["outputs"]["report_markdown"] == "benchmark_report.md"
    assert saved["outputs"]["run_manifest"] == "benchmark_manifest.json"

    report_markdown = (tmp_path / "first" / "benchmark_report.md").read_text(
        encoding="utf-8"
    )
    assert "Synthetic educational evaluation" in report_markdown
    assert "Ground-truth isolation" in report_markdown
    assert "Aggregate results" in report_markdown
    assert "Detector configuration" in report_markdown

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

    assert report["statistical_analysis"]["status"] == "bootstrap_descriptive"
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


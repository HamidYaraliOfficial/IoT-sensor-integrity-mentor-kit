"""End-to-end smoke tests for the ten runnable teaching projects."""

from __future__ import annotations

import json

from examples.small_projects.run_all import run_all, run_project


def test_all_ten_small_projects_run_and_emit_evidence(tmp_path) -> None:
    summary = run_all(tmp_path / "all", seed=42)

    assert summary["status"] == "completed"
    assert summary["projects_completed"] == 10
    for project_id in [f"{number:02d}" for number in range(1, 11)]:
        assert summary["results"][project_id]["status"] == "completed"
        assert (tmp_path / "all" / f"project_{project_id}").is_dir()

    required_outputs = [
        "project_01/schema_report.json",
        "project_02/authentication_demo.json",
        "project_03/point_metrics.json",
        "project_04/replay_event_metrics.json",
        "project_05/freeze_event_metrics.json",
        "project_06/cusum_report.json",
        "project_07/peer_context_report.json",
        "project_08/DATASET_CARD.md",
        "project_09/event_evaluation.json",
        "project_10/sqlite_evidence_report.json",
        "summary.json",
    ]
    for relative_path in required_outputs:
        assert (tmp_path / "all" / relative_path).is_file()

    contract_report = json.loads(
        (tmp_path / "all" / "project_01" / "schema_report.json").read_text()
    )
    assert contract_report["negative_schema_test_rejected"] is True
    assert contract_report["raw_input_preserved"] is True

    sqlite_report = json.loads(
        (tmp_path / "all" / "project_10" / "sqlite_evidence_report.json").read_text()
    )
    assert sqlite_report["stored_measurements"] == sqlite_report["restored_measurements"]
    assert sqlite_report["stored_predictions"] == sqlite_report["restored_predictions"]
    assert sqlite_report["experiment_rows"] == 1
    assert sqlite_report["restored_experiments"] == 1


def test_single_small_project_is_selectable_and_reproducible(tmp_path) -> None:
    first = run_project("08", tmp_path / "single-a", seed=17)
    second = run_project("08", tmp_path / "single-b", seed=17)

    assert first["dataset_id"] == second["dataset_id"]
    assert first["sha256"] == second["sha256"]
    metadata = json.loads(
        (tmp_path / "single-a" / "project_08" / "dataset_metadata.json").read_text()
    )
    assert metadata["seed"] == 17
    assert metadata["sha256"] == first["sha256"]

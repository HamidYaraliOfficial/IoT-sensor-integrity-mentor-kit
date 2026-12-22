"""Integration tests for the reproducible reference project workflow."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from iot_sensor_integrity.detection import detect_reference_zscore
from iot_sensor_integrity.reference_project import run_reference_project


def test_reference_zscore_uses_only_the_supplied_calibration_window() -> None:
    reference = pd.Series([10.0, 10.1, 9.9, 10.0, 10.2, 9.8])
    observed = pd.Series([10.0, 25.0])
    result = detect_reference_zscore(observed, reference, threshold=3.5)

    assert result.loc[0, "is_anomaly"] == 0
    assert result.loc[1, "is_anomaly"] == 1
    assert result.loc[1, "anomaly_score"] > 3.5


@pytest.mark.parametrize(
    ("values", "reference", "threshold"),
    [
        ([], [1.0], 3.5),
        ([1.0], [], 3.5),
        ([float("nan")], [1.0], 3.5),
        ([1.0], [1.0], 0.0),
    ],
)
def test_reference_zscore_rejects_invalid_input(values, reference, threshold) -> None:
    with pytest.raises(ValueError):
        detect_reference_zscore(values, reference, threshold=threshold)


def test_reference_project_runs_from_generation_to_evaluation_and_sqlite(
    tmp_path,
) -> None:
    report = run_reference_project(
        tmp_path,
        samples_per_sensor=1_000,
        calibration_samples=150,
        seed=42,
        level=1,
        threshold=3.5,
    )

    assert report["status"] == "completed"
    assert report["data_origin"].startswith("synthetic")
    assert report["sensor_count"] == 5
    assert report["dataset_rows"] == 5_000
    assert report["database"]["stored_rows_returned"] == 5_000
    assert report["database"]["stored_measurements"] == 5_000
    assert report["database"]["health"]["status"] == "ok"

    expected = {
        "synthetic_sensor_dataset.csv",
        "dataset_metadata.json",
        "detector_predictions.csv",
        "evaluation_report.json",
        "evaluation_report.md",
        "run_manifest.json",
        "reference_project.sqlite3",
    }
    assert expected.issubset({path.name for path in tmp_path.iterdir()})

    metadata = json.loads((tmp_path / "dataset_metadata.json").read_text())
    assert metadata["dataset_sha256"] == report["dataset_sha256"]
    assert metadata["label_usage"].startswith("ground truth used only")

    predictions = pd.read_csv(tmp_path / "detector_predictions.csv")
    assert len(predictions) == 5 * (1_000 - 150)
    assert "anomaly_score" in predictions
    assert "is_anomaly" in predictions

    report_markdown = (tmp_path / "evaluation_report.md").read_text(encoding="utf-8")
    assert "Synthetic educational experiment" in report_markdown
    assert "Point-level results" in report_markdown
    assert "Event-level results" in report_markdown
    assert "not be presented as field or industrial performance" in report_markdown

    manifest = json.loads((tmp_path / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["manifest_self_hash"] is None
    assert manifest["run_configuration"]["parameters"] == {
        "samples_per_sensor": 1_000,
        "calibration_samples": 150,
        "seed": 42,
        "level": 1,
        "threshold": 3.5,
    }
    assert manifest["run_configuration"]["ground_truth_used_for_fit_or_prediction"] is False
    assert set(manifest["artifacts"]) == {
        "dataset_csv",
        "metadata_json",
        "predictions_csv",
        "report_json",
        "report_markdown",
        "sqlite_database",
    }
    for artifact in manifest["artifacts"].values():
        artifact_path = tmp_path / Path(artifact["path"]).name
        assert artifact_path.is_file()
        assert artifact["size_bytes"] == artifact_path.stat().st_size
        assert artifact["sha256"] == hashlib.sha256(artifact_path.read_bytes()).hexdigest()

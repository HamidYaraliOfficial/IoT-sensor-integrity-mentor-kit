"""Portable reports and hash manifests for reproducible benchmark runs."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 digest without loading the complete file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display(value: Any) -> str:
    """Render JSON-compatible values predictably in Markdown tables."""
    if value is None:
        return "N/A"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.4f}" if math.isfinite(value) else "N/A"
    if isinstance(value, (int, str)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def write_benchmark_bundle(
    output_dir: Path,
    summary: dict[str, Any],
    summary_path: Path,
    artifact_paths: Mapping[str, Path],
    aggregate_rows: Sequence[Mapping[str, Any]],
    *,
    report_filename: str,
    manifest_filename: str,
    title: str,
    group_columns: Sequence[str],
    metric_columns: Sequence[str],
) -> dict[str, Any]:
    """Write JSON/Markdown reports and a SHA-256 manifest for benchmark outputs.

    The manifest covers every supplied artifact plus the JSON and Markdown
    reports. It deliberately does not hash itself, avoiding a circular digest.
    """
    report_path = output_dir / report_filename
    manifest_path = output_dir / manifest_filename

    summary.setdefault("outputs", {})
    summary["outputs"]["report_markdown"] = report_path.name
    summary["outputs"]["run_manifest"] = manifest_path.name
    _write_json(summary_path, summary)

    lines = [
        f"# {title}",
        "",
        "> Synthetic educational evaluation. These results are not physical-plant",
        "> measurements and do not establish field or industrial performance.",
        "",
        "## Run configuration",
        "",
        f"- Status: {_display(summary.get('status'))}",
        f"- Benchmark: {_display(summary.get('benchmark_name'))}",
        f"- Data origin: {_display(summary.get('data_origin'))}",
        f"- Seeds: {_display(summary.get('seeds'))}",
        f"- Levels: {_display(summary.get('levels'))}",
    ]
    if "scenarios" in summary:
        lines.append(f"- Scenarios: {_display(summary['scenarios'])}")
    for key in ("samples_per_sensor", "calibration_samples", "run_count", "aggregate_count"):
        if key in summary:
            lines.append(f"- {key.replace('_', ' ').title()}: {_display(summary[key])}")

    if summary.get("detector_configuration"):
        lines.extend(["", "## Detector configuration", "", "| Detector | Configuration |", "|---|---|"])
        for detector, configuration in summary["detector_configuration"].items():
            lines.append(f"| {detector} | {_display(configuration)} |")
    if summary.get("scenario_configurations"):
        lines.extend(["", "## Perturbation scenario configuration", "", "| Scenario | Configuration |", "|---|---|"])
        for scenario, configuration in summary["scenario_configurations"].items():
            lines.append(f"| {scenario} | {_display(configuration)} |")

    lines.extend(["", "## Ground-truth isolation", "", "| Policy | Value |", "|---|---|"])
    ground_truth_policy = summary.get("ground_truth_policy", {})
    if ground_truth_policy:
        for key, value in ground_truth_policy.items():
            lines.append(f"| {key.replace('_', ' ')} | {_display(value)} |")
    else:
        lines.append("| Policy | Not recorded |")

    if "statistical_analysis" in summary:
        analysis = summary["statistical_analysis"]
        lines.extend(["", "## Statistical analysis", "", "| Field | Value |", "|---|---|"])
        for key in (
            "status",
            "method",
            "confidence",
            "repeat_count",
            "recommended_repeats_for_stronger_inference",
            "pairwise_comparison_count",
            "interpretation",
        ):
            if key in analysis:
                lines.append(f"| {key.replace('_', ' ')} | {_display(analysis[key])} |")

    lines.extend(["", "## Aggregate results", ""])
    available_columns: list[str] = []
    for column in group_columns:
        if aggregate_rows and all(column in row for row in aggregate_rows):
            available_columns.append(column)
    for metric in metric_columns:
        for suffix in ("_mean", "_std", "_ci95_lower", "_ci95_upper"):
            column = f"{metric}{suffix}"
            if aggregate_rows and all(column in row for row in aggregate_rows):
                available_columns.append(column)
    available_columns = available_columns[:10]
    if aggregate_rows and available_columns:
        lines.append("| " + " | ".join(available_columns) + " |")
        lines.append("| " + " | ".join("---" for _ in available_columns) + " |")
        for row in aggregate_rows:
            lines.append("| " + " | ".join(_display(row.get(key)) for key in available_columns) + " |")
    else:
        lines.append("No aggregate rows were produced.")

    lines.extend([
        "",
        "## Reproducibility fingerprints",
        "",
        f"- Dataset fingerprints: {len(summary.get('dataset_sha256', {}))}",
    ])
    if "perturbation_sha256" in summary:
        lines.append(f"- Perturbation fingerprints: {len(summary['perturbation_sha256'])}")
    lines.extend(["", "## Limitations", ""])
    for limitation in summary.get("limitations", []):
        lines.append(f"- {limitation}")
    lines.extend([
        "",
        "## Output files",
        "",
        "The adjacent manifest records the byte size and SHA-256 of every output",
        "file listed below, including this report and the JSON summary. The manifest",
        "does not hash itself.",
        "",
    ])
    for key, filename in sorted(summary.get("outputs", {}).items()):
        lines.append(f"- {key}: `{filename}`")
    lines.append("")
    report_path.write_text("\n".join(lines), encoding="utf-8")

    manifest_artifacts = dict(artifact_paths)
    manifest_artifacts["summary_json"] = summary_path
    manifest_artifacts["report_markdown"] = report_path
    manifest = {
        "schema_version": 1,
        "manifest_type": "iot-sensor-integrity-benchmark",
        "benchmark_name": summary.get("benchmark_name"),
        "data_origin": summary.get("data_origin"),
        "run_configuration": {
            key: summary[key]
            for key in (
                "seeds",
                "levels",
                "scenarios",
                "samples_per_sensor",
                "calibration_samples",
                "sensor_count_per_scenario",
                "dataset_scenario_count",
                "detector_names",
                "detector_configuration",
                "scenario_configurations",
                "event_clock",
                "run_count",
                "aggregate_count",
                "ground_truth_policy",
                "statistical_analysis",
            )
            if key in summary
        },
        "dataset_sha256": summary.get("dataset_sha256", {}),
        "perturbation_sha256": summary.get("perturbation_sha256", {}),
        "artifacts": {
            name: {
                "path": str(path),
                "sha256": sha256_file(path),
                "size_bytes": path.stat().st_size,
            }
            for name, path in manifest_artifacts.items()
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    _write_json(manifest_path, manifest)
    return summary

"""Portable reports and hash manifests for reproducible benchmark runs."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import pandas as pd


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


def write_generated_dataset_bundle(
    data: Any,
    output_csv_path: Path,
    *,
    run_configuration: Mapping[str, Any],
    generator_version: str = "0.2.0",
) -> dict[str, Any]:
    """Write synthetic CLI data, metadata, and a hash manifest.

    The output CSV path remains the caller's primary artifact. Sibling
    .metadata.json and .manifest.json files describe its provenance,
    generation configuration, attack events, byte size, and SHA-256.
    """
    output_csv_path = output_csv_path.expanduser().resolve()
    output_csv_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = output_csv_path.with_suffix(".metadata.json")
    manifest_path = output_csv_path.with_suffix(".manifest.json")

    data.to_csv(output_csv_path, index=False)
    dataset_sha256 = sha256_file(output_csv_path)

    attack_records: list[dict[str, Any]] = []
    if {"label", "attack_event_id", "attack_type", "sensor_id"}.issubset(data.columns):
        labeled = data.loc[
            data["label"].astype(int).eq(1),
            ["attack_event_id", "attack_type", "sensor_id"],
        ].drop_duplicates()
        for row in labeled.sort_values(
            ["attack_event_id", "sensor_id"], kind="stable"
        ).itertuples(index=False):
            event_id = str(row.attack_event_id)
            event_rows = data.loc[data["attack_event_id"].astype(str) == event_id]
            event_times = (
                pd.to_datetime(event_rows["event_time"], utc=True, errors="coerce")
                if "event_time" in event_rows.columns
                else pd.Series(dtype="datetime64[ns, UTC]")
            )
            attack_records.append({
                "attack_event_id": event_id,
                "attack_type": str(row.attack_type),
                "sensor_id": str(row.sensor_id),
                "point_count": int(len(event_rows)),
                "start_time": event_times.min().isoformat() if not event_times.empty else None,
                "end_time": event_times.max().isoformat() if not event_times.empty else None,
            })

    metadata = {
        "schema_version": 1,
        "dataset_id": f"iot-sensor-integrity-generated-{dataset_sha256[:16]}",
        "generator_version": generator_version,
        "data_origin": "synthetic educational data; not a physical plant measurement",
        "timestamp_standard": "UTC",
        "run_configuration": dict(run_configuration),
        "row_count": int(len(data)),
        "sensor_count": int(data["sensor_id"].nunique()) if "sensor_id" in data.columns else None,
        "sensor_ids": sorted(str(value) for value in data["sensor_id"].dropna().unique())
        if "sensor_id" in data.columns else [],
        "sensor_types": sorted(str(value) for value in data["sensor_type"].dropna().unique())
        if "sensor_type" in data.columns else [],
        "label_distribution": {
            str(key): int(value)
            for key, value in data["label"].value_counts(dropna=False).items()
        } if "label" in data.columns else {},
        "attack_records": attack_records,
        "csv_sha256": dataset_sha256,
        "csv_size_bytes": output_csv_path.stat().st_size,
    }
    _write_json(metadata_path, metadata)

    manifest = {
        "schema_version": 1,
        "manifest_type": "iot-sensor-integrity-cli-generated-dataset",
        "dataset_id": metadata["dataset_id"],
        "data_origin": metadata["data_origin"],
        "generator_version": generator_version,
        "run_configuration": dict(run_configuration),
        "artifacts": {
            "dataset_csv": {
                "path": output_csv_path.name,
                "sha256": sha256_file(output_csv_path),
                "size_bytes": output_csv_path.stat().st_size,
            },
            "metadata_json": {
                "path": metadata_path.name,
                "sha256": sha256_file(metadata_path),
                "size_bytes": metadata_path.stat().st_size,
            },
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    _write_json(manifest_path, manifest)
    return {
        "dataset_csv": str(output_csv_path),
        "metadata_json": str(metadata_path),
        "manifest_json": str(manifest_path),
        "dataset_id": metadata["dataset_id"],
        "rows": metadata["row_count"],
        "sensors": metadata["sensor_count"],
        "csv_sha256": dataset_sha256,
    }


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
            "hypothesis_test",
            "multiple_testing_method",
            "multiple_testing_family_size",
            "significance_alpha",
            "significant_comparisons_after_holm",
            "interpretation",
        ):
            if key in analysis:
                lines.append(f"| {key.replace('_', ' ')} | {_display(analysis[key])} |")

    cross_sensor = summary.get("cross_sensor_ensemble")
    if cross_sensor:
        lines.extend([
            "",
            "## Leave-one-synthetic-sensor-type-out weighted ensemble",
            "",
            f"- Status: {_display(cross_sensor.get('status'))}",
            f"- Protocol: {_display(cross_sensor.get('protocol'))}",
            f"- Held-out unit: {_display(cross_sensor.get('held_out_unit'))}",
            f"- Score normalization: {_display(cross_sensor.get('score_normalization'))}",
            f"- Calibration: {_display(cross_sensor.get('calibration'))}",
            f"- Ablation: {_display(cross_sensor.get('ablation_policy'))}",
            f"- Completed folds: {_display(cross_sensor.get('completed_fold_count'))} / {_display(cross_sensor.get('fold_count'))}",
            f"- Comparison count vs Majority Vote: {_display(cross_sensor.get('comparison_count_vs_majority_vote'))}",
            f"- Comparison count vs ablations: {_display(cross_sensor.get('comparison_count_vs_ablations'))}",
            "",
            "### Cross-sensor aggregate metrics",
            "",
        ])
        cross_rows = cross_sensor.get("aggregates", [])
        cross_columns = [
            "level",
            "seed_count",
            "mean_valid_sensor_folds",
            "weighted_f1_mean",
            "majority_vote_f1_mean",
            "f1_mean_difference",
            "weighted_event_f1_mean",
            "majority_vote_event_f1_mean",
            "event_f1_mean_difference",
        ]
        cross_columns = [
            key for key in cross_columns
            if cross_rows and all(key in row for row in cross_rows)
        ]
        if cross_columns:
            lines.append("| " + " | ".join(cross_columns) + " |")
            lines.append("| " + " | ".join("---" for _ in cross_columns) + " |")
            for row in cross_rows:
                lines.append("| " + " | ".join(_display(row.get(key)) for key in cross_columns) + " |")
        else:
            lines.append("No completed cross-sensor aggregate rows were produced.")
        lines.extend(["", "### Fixed-threshold detector ablation", ""])
        ablation_rows = cross_sensor.get("ablation_aggregates", [])
        ablation_columns = [
            "level",
            "dropped_detector",
            "seed_count",
            "f1_mean",
            "event_f1_mean",
            "false_alarms_per_sensor_hour_mean",
            "mean_detection_delay_seconds_mean",
        ]
        ablation_columns = [
            key for key in ablation_columns
            if ablation_rows and all(key in row for row in ablation_rows)
        ]
        if ablation_columns:
            lines.append("| " + " | ".join(ablation_columns) + " |")
            lines.append("| " + " | ".join("---" for _ in ablation_columns) + " |")
            for row in ablation_rows:
                lines.append("| " + " | ".join(_display(row.get(key)) for key in ablation_columns) + " |")
        else:
            lines.append("No completed ablation aggregates were produced.")
        for section_name, key in (
            ("Comparisons vs Majority Vote", "comparisons_vs_majority_vote"),
            ("Comparisons vs Fixed-threshold Ablations", "ablation_comparisons"),
        ):
            comparisons = cross_sensor.get(key, [])
            lines.extend(["", f"### {section_name}", ""])
            lines.append(
                f"- Comparisons: {len(comparisons)}; significant after Holm: "
                f"{sum(bool(row.get('significant_after_holm')) for row in comparisons)}."
            )
            if comparisons:
                lines.append(
                    "| Level | Metric | Candidate | Reference | Mean delta | Raw p | Holm p | Significant |"
                )
                lines.append("|---|---|---|---|---:|---:|---:|---|")
                for row in comparisons:
                    lines.append(
                        "| " + " | ".join(
                            _display(row.get(key))
                            for key in (
                                "level",
                                "metric",
                                "candidate_detector",
                                "reference_detector",
                                "mean_difference_candidate_minus_reference",
                                "p_value_raw",
                                "p_value_holm",
                                "significant_after_holm",
                            )
                        ) + " |"
                    )
        lines.extend(["", "### Cross-sensor protocol limitations", ""])
        for limitation in cross_sensor.get("limitations", []):
            lines.append(f"- {limitation}")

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
                "cross_sensor_ensemble",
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

def write_cross_domain_report_bundle(
    report: dict[str, Any],
    report_json_path: Path,
    input_paths: Mapping[str, Path],
    *,
    report_markdown_path: Path,
    manifest_path: Path,
    title: str = "Cross-Domain Evaluation Report",
) -> dict[str, Any]:
    """Write a provenance-aware JSON/Markdown report and input/output manifest.

    Input files are hashed from disk at report time. The manifest covers every
    input plus the JSON and Markdown outputs, but intentionally excludes itself.
    """
    report_json_path.parent.mkdir(parents=True, exist_ok=True)
    report_markdown_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    input_metadata: dict[str, dict[str, Any]] = {}
    for name, path in input_paths.items():
        if not path.is_file():
            raise FileNotFoundError(f"Cross-domain input file does not exist: {path}")
        input_metadata[name] = {
            "path": str(path),
            "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size,
        }

    report["input_files"] = input_metadata
    report["outputs"] = {
        "report_json": report_json_path.name,
        "report_markdown": report_markdown_path.name,
        "run_manifest": manifest_path.name,
    }
    _write_json(report_json_path, report)

    lines = [
        f"# {title}",
        "",
        "> This report describes one configured source-to-target evaluation. Its",
        "> validity depends on the source/target data provenance, license, semantic",
        "> sensor mapping, units, split policy, and the limitations stated below.",
        "",
        "## Evaluation scope",
        "",
        f"- Protocol: {_display(report.get('protocol_version'))}",
        f"- Scope: {_display(report.get('scope'))}",
        f"- Transfer axes: {_display(report.get('transfer_axes'))}",
        f"- Prediction time basis: {_display(report.get('time_basis'))}",
        f"- Ground Truth used for fit/prediction: {_display(report.get('ground_truth_used_for_fit_or_prediction'))}",
        f"- Prediction SHA-256: {_display(report.get('prediction_sha256'))}",
        "",
        "## Source and target provenance",
        "",
        "| Field | Source | Target |",
        "|---|---|---|",
    ]
    source = report.get("source", {})
    target = report.get("target", {})
    for key in ("dataset_id", "domain", "device_id", "license", "citation"):
        lines.append(
            f"| {key.replace('_', ' ')} | {_display(source.get(key))} | {_display(target.get(key))} |"
        )

    lines.extend(["", "## Point-level metrics", "", "| Metric | Value |", "|---|---:|"])
    for key, value in report.get("point_metrics", {}).items():
        lines.append(f"| {key.replace('_', ' ')} | {_display(value)} |")
    lines.extend(["", "## Event-level metrics", "", "| Metric | Value |", "|---|---:|"])
    for key, value in report.get("event_metrics", {}).items():
        if isinstance(value, (str, int, float, bool)) or value is None:
            lines.append(f"| {key.replace('_', ' ')} | {_display(value)} |")

    per_sensor = report.get("per_sensor", {})
    lines.extend([
        "",
        "## Per-sensor transfer mapping and coverage",
        "",
        "| Target sensor | Source reference sensor | Reference rows | Target rows | Scored | Unscored | Point F1 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ])
    for sensor_id, details in sorted(per_sensor.items()):
        metrics = details.get("point_metrics", {})
        lines.append(
            "| "
            + " | ".join(
                _display(value)
                for value in (
                    sensor_id,
                    details.get("source_reference_sensor_id"),
                    details.get("source_reference_count"),
                    details.get("target_row_count"),
                    details.get("scored_count"),
                    details.get("unscored_count"),
                    metrics.get("f1"),
                )
            )
            + " |"
        )

    lines.extend([
        "",
        "## Sensor mapping",
        "",
        "| Target sensor | Source sensor |",
        "|---|---|",
    ])
    for target_sensor, source_sensor in sorted(report.get("sensor_mapping", {}).items()):
        lines.append(f"| {target_sensor} | {source_sensor} |")

    if report.get("dataset"):
        dataset = report["dataset"]
        lines.extend(["", "## Dataset metadata", "", "| Field | Value |", "|---|---|"])
        for key in ("name", "version", "doi", "license", "record_url", "raw_csv_rows", "raw_csv_sha256"):
            if key in dataset:
                lines.append(f"| {key.replace('_', ' ')} | {_display(dataset[key])} |")

    if report.get("label_policy"):
        lines.extend(["", "## Label semantics", "", "| Field | Value |", "|---|---|"])
        for key, value in report["label_policy"].items():
            lines.append(f"| {key.replace('_', ' ')} | {_display(value)} |")

    lines.extend([
        "",
        "## Input-file integrity",
        "",
        "| Input | Path | Size (bytes) | SHA-256 |",
        "|---|---|---:|---|",
    ])
    for name, metadata in input_metadata.items():
        lines.append(
            f"| {name} | {metadata['path']} | {metadata['size_bytes']} | {metadata['sha256']} |"
        )

    lines.extend(["", "## Limitations", ""])
    for limitation in report.get("limitations", []):
        lines.append(f"- {limitation}")
    if report.get("reproducibility"):
        lines.extend(["", "## Reproducibility configuration", "", "| Field | Value |", "|---|---|"])
        for key, value in report["reproducibility"].items():
            lines.append(f"| {key.replace('_', ' ')} | {_display(value)} |")
    lines.extend([
        "",
        "## Output files",
        "",
        f"- JSON report: {report_json_path.name}",
        f"- Markdown report: {report_markdown_path.name}",
        f"- Run manifest: {manifest_path.name}",
        "",
        "The manifest stores hashes and byte sizes for all input files and both",
        "report outputs. It intentionally does not hash itself.",
        "",
    ])
    report_markdown_path.write_text("\n".join(lines), encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "manifest_type": "iot-sensor-integrity-cross-domain-evaluation",
        "protocol_version": report.get("protocol_version"),
        "scope": report.get("scope"),
        "transfer_axes": report.get("transfer_axes", []),
        "source": source,
        "target": target,
        "dataset": report.get("dataset", {}),
        "sensor_mapping": report.get("sensor_mapping", {}),
        "time_basis": report.get("time_basis"),
        "ground_truth_used_for_fit_or_prediction": report.get(
            "ground_truth_used_for_fit_or_prediction"
        ),
        "prediction_sha256": report.get("prediction_sha256"),
        "derived_inputs": report.get("derived_inputs", {}),
        "reproducibility": report.get("reproducibility", {}),
        "label_policy": report.get("label_policy", {}),
        "inputs": input_metadata,
        "artifacts": {
            "report_json": {
                "path": str(report_json_path),
                "sha256": sha256_file(report_json_path),
                "size_bytes": report_json_path.stat().st_size,
            },
            "report_markdown": {
                "path": str(report_markdown_path),
                "sha256": sha256_file(report_markdown_path),
                "size_bytes": report_markdown_path.stat().st_size,
            },
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    _write_json(manifest_path, manifest)
    return report

def write_point_evaluation_bundle(
    metrics: dict[str, Any],
    input_csv_path: Path,
    report_json_path: Path,
    *,
    sensor_id: str,
    threshold: float,
    total_rows: int,
    sensor_rows: int,
    event_metrics_result: dict[str, Any] | None = None,
    event_tolerance_seconds: float = 0.0,
    event_merge_gap_seconds: float = 0.0,
    reference_csv_path: Path | None = None,
    reference_sensor_id: str | None = None,
) -> dict[str, Any]:
    """Write a provenance-aware point-level and optional event-level report bundle."""
    if not input_csv_path.is_file():
        raise FileNotFoundError(f"Evaluation CSV does not exist: {input_csv_path}")
    report_json_path.parent.mkdir(parents=True, exist_ok=True)
    report_markdown_path = report_json_path.with_suffix(".md")
    manifest_path = report_json_path.with_name(
        f"{report_json_path.stem}_manifest.json"
    )

    input_metadata = {
        "path": str(input_csv_path),
        "sha256": sha256_file(input_csv_path),
        "size_bytes": input_csv_path.stat().st_size,
    }
    reference_metadata = None
    if reference_csv_path is not None:
        if not reference_csv_path.is_file():
            raise FileNotFoundError(f"Reference CSV does not exist: {reference_csv_path}")
        reference_metadata = {
            "path": str(reference_csv_path),
            "sha256": sha256_file(reference_csv_path),
            "size_bytes": reference_csv_path.stat().st_size,
            "sensor_id": reference_sensor_id,
        }
    has_reference = reference_metadata is not None
    has_event_metrics = event_metrics_result is not None
    limitations = [
        "This is a Robust Z-score statistical baseline, not a trained classifier.",
        "The command does not infer dataset provenance, units, label semantics, or usage rights.",
        "A valid label column does not by itself establish that labels represent sensor tampering.",
    ]
    if has_reference:
        limitations.append(
            "The CLI checks reference schema, selected sensor, and path separation only; "
            "it does not verify that the reference period is healthy or non-overlapping."
        )
    else:
        limitations.append(
            "Without --reference-csv, median and MAD are estimated from the evaluation "
            "values themselves; contamination can shift this exploratory baseline."
        )
    if has_event_metrics:
        limitations.append(
            "Event matching uses the supplied attack_event_id and timestamps; "
            "review event boundaries and label semantics before interpreting results."
        )
    else:
        limitations.append(
            "Event-level detection and detection-delay metrics are not computed unless "
            "--event-level is explicitly selected."
        )
    report = {
        "evaluation_type": (
            "single-sensor-point-and-event-level"
            if has_event_metrics else "single-sensor-point-level"
        ),
        "data_origin": "not_inferred_from_csv; verify dataset provenance separately",
        "input_file": input_metadata,
        "evaluation_configuration": {
            "sensor_id": sensor_id,
            "threshold": threshold,
            "detector": (
                "robust_reference_zscore" if has_reference else "robust_zscore"
            ),
            "calibration_source": (
                "separate_reference_csv"
                if has_reference else "evaluation_csv_global_baseline"
            ),
            "reference_sensor_id": reference_sensor_id,
            "reference_validation": (
                "schema_and_path_checks_only" if has_reference else "not_used"
            ),
            "metric_level": "point_and_event" if has_event_metrics else "point",
            "total_input_rows": total_rows,
            "sensor_rows": sensor_rows,
            "event_metrics_computed": has_event_metrics,
            "event_tolerance_seconds": event_tolerance_seconds,
            "event_merge_gap_seconds": event_merge_gap_seconds,
        },
        "point_metrics": metrics,
        "outputs": {
            "report_json": report_json_path.name,
            "report_markdown": report_markdown_path.name,
            "run_manifest": manifest_path.name,
        },
        "limitations": limitations,
    }
    if has_reference:
        report["reference_input"] = reference_metadata
    if has_event_metrics:
        report["event_metrics"] = event_metrics_result
    _write_json(report_json_path, report)

    lines = [
        (
            "# Single-Sensor Point-Level and Event-Level Evaluation"
            if has_event_metrics else "# Single-Sensor Point-Level Evaluation"
        ),
        "",
        "> This report summarizes a point-level statistical baseline on the supplied CSV.",
        "> Dataset origin, label meaning, units, and usage rights are not inferred.",
        "",
        "## Input and evaluation configuration",
        "",
        f"- Input CSV: {input_csv_path}",
        f"- Input SHA-256: {input_metadata['sha256']}",
        f"- Input size (bytes): {input_metadata['size_bytes']}",
        f"- Sensor ID: {sensor_id}",
        (
            "- Calibration source: separate reference CSV"
            if has_reference else "- Calibration source: evaluation CSV global baseline"
        ),
        (
            "- Detector: robust_reference_zscore"
            if has_reference else "- Detector: robust_zscore"
        ),
        f"- Threshold: {_display(threshold)}",
        f"- Total CSV rows: {total_rows}",
        f"- Rows selected for sensor: {sensor_rows}",
        "",
    ]
    if has_reference:
        lines.extend([
            f"- Reference CSV: {reference_metadata['path']}",
            f"- Reference SHA-256: {reference_metadata['sha256']}",
            f"- Reference sensor ID: {reference_sensor_id}",
            "- Reference validation: schema and path checks only; healthy status and no overlap are not verified by the CLI.",
            "",
        ])
    lines.extend([
        "## Point-level metrics",
        "",
        "| Metric | Value |",
        "|---|---:|",
    ])
    for key in ("tp", "tn", "fp", "fn", "accuracy", "precision", "recall", "f1", "false_positive_rate"):
        if key in metrics:
            lines.append(f"| {key.replace('_', ' ')} | {_display(metrics[key])} |")
    if has_event_metrics:
        lines.extend([
            "",
            "## Event-level detection",
            "",
            "| Metric | Value |",
            "|---|---:|",
        ])
        for key in (
            "event_count",
            "predicted_event_count",
            "detected_events",
            "missed_events",
            "false_alarm_events",
            "event_precision",
            "event_recall",
            "event_f1",
            "mean_detection_delay_seconds",
            "median_detection_delay_seconds",
            "false_alarms_per_sensor_hour",
        ):
            if key in event_metrics_result:
                lines.append(
                    f"| {key.replace('_', ' ')} | {_display(event_metrics_result[key])} |"
                )
        lines.extend([
            "",
            f"- Matching tolerance (seconds): {_display(event_tolerance_seconds)}",
            f"- Prediction merge gap (seconds): {_display(event_merge_gap_seconds)}",
            f"- Event clock: {event_metrics_result.get('event_clock', 'unknown')}",
        ])
    lines.extend(["", "## Limitations", ""])
    for limitation in report["limitations"]:
        lines.append(f"- {limitation}")
    lines.extend([
        "",
        "## Output files",
        "",
        f"- JSON report: {report_json_path.name}",
        f"- Markdown report: {report_markdown_path.name}",
        f"- Manifest: {manifest_path.name}",
        "",
        "The manifest stores SHA-256 and byte size for the input CSV and both reports.",
        "It intentionally does not hash itself.",
        "",
    ])
    report_markdown_path.write_text("\n".join(lines), encoding="utf-8")

    manifest = {
        "schema_version": 1,
        "manifest_type": (
            "iot-sensor-integrity-point-event-evaluation"
            if has_event_metrics else "iot-sensor-integrity-point-evaluation"
        ),
        "data_origin": report["data_origin"],
        "evaluation_configuration": report["evaluation_configuration"],
        "input": input_metadata,
        "artifacts": {
            "report_json": {
                "path": str(report_json_path),
                "sha256": sha256_file(report_json_path),
                "size_bytes": report_json_path.stat().st_size,
            },
            "report_markdown": {
                "path": str(report_markdown_path),
                "sha256": sha256_file(report_markdown_path),
                "size_bytes": report_markdown_path.stat().st_size,
            },
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    if has_reference:
        manifest["reference_input"] = reference_metadata
    _write_json(manifest_path, manifest)
    return report


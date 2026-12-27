"""Run reproducible HAI 21.03 baselines on all five labelled test captures.

Each target capture is scored independently against the same normal-only train1
source. Sensor-record and process-timestamp metrics remain separate because
they use different aggregation units. Cross-capture means are descriptive only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any

from experiments.scripts.run_hai_ics_attack_benchmark import (
    DATASET_CITATION,
    DATASET_COMMIT,
    DATASET_LICENSE,
    run_experiment as run_scalar_experiment,
)
from experiments.scripts.run_hai_multivariate_calibration import (
    run_experiment as run_multivariate_experiment,
)

EXPECTED_TEST_FILES = tuple(f"test{index}.csv.gz" for index in range(1, 6))
METRICS = (
    "precision",
    "recall",
    "f1",
    "false_positive_rate",
    "event_f1",
    "eTaPR_f1",
    "false_alarms_per_unit_hour",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_capture_set(paths: list[Path]) -> list[Path]:
    """Require the complete, non-duplicated official HAI 21.03 test1..test5 set."""
    by_name: dict[str, Path] = {}
    for path in paths:
        resolved = path.expanduser().resolve()
        if resolved.name in by_name:
            raise ValueError(f"duplicate target capture: {resolved.name}")
        if resolved.name not in EXPECTED_TEST_FILES:
            raise ValueError(
                f"unexpected target capture {resolved.name!r}; expected {EXPECTED_TEST_FILES}"
            )
        if not resolved.is_file():
            raise FileNotFoundError(resolved)
        by_name[resolved.name] = resolved
    missing = [name for name in EXPECTED_TEST_FILES if name not in by_name]
    if missing:
        raise ValueError(f"the full HAI 21.03 test set is required; missing {missing}")
    return [by_name[name] for name in EXPECTED_TEST_FILES]


def verify_inner_manifest(root: Path, manifest_name: str) -> dict[str, Any]:
    manifest_path = root / manifest_name
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict) or not artifacts:
        raise ValueError(f"{manifest_name} has no artifact records")
    for name, metadata in artifacts.items():
        artifact = root / name
        if not artifact.is_file():
            raise FileNotFoundError(artifact)
        if artifact.stat().st_size != int(metadata["size_bytes"]):
            raise AssertionError(f"size mismatch for {artifact}")
        if sha256_file(artifact) != metadata["sha256"]:
            raise AssertionError(f"SHA-256 mismatch for {artifact}")
    return manifest


def _result_row(
    capture_name: str,
    family: str,
    method_row: dict[str, Any],
    *,
    target_timestamps: int,
    attack_positive_observations: int,
) -> dict[str, Any]:
    if family == "scalar_tag_stream":
        units = int(method_row["sensor_count"])
        evaluated = int(method_row["scored_rows"])
        etapr = method_row["eTaPR_f1_macro"]
        false_alarms = method_row["false_alarms_per_sensor_hour"]
        false_alarm_unit = "sensor-hour"
    elif family == "process_multivariate":
        units = int(method_row["process_count"])
        evaluated = int(method_row["target_rows"])
        etapr = method_row["eTaPR_macro_f1"]
        false_alarms = method_row["false_alarms_per_process_hour"]
        false_alarm_unit = "process-hour"
    else:
        raise ValueError(f"unknown evaluation family: {family}")
    return {
        "capture": capture_name,
        "evaluation_family": family,
        "method": str(method_row["method"]),
        "unit_count": units,
        "target_timestamps": target_timestamps,
        "evaluated_observations": evaluated,
        "attack_positive_observations": attack_positive_observations,
        "precision": float(method_row["precision"]),
        "recall": float(method_row["recall"]),
        "f1": float(method_row["f1"]),
        "false_positive_rate": float(method_row["false_positive_rate"]),
        "event_f1": float(method_row["event_f1"]),
        "eTaPR_f1": float(etapr) if etapr is not None else None,
        "false_alarms_per_unit_hour": float(false_alarms),
        "false_alarm_time_unit": false_alarm_unit,
        "ground_truth_used_for_fit_or_prediction": False,
    }


def build_result_rows(
    capture_name: str,
    scalar_summary: dict[str, Any],
    multivariate_summary: dict[str, Any],
) -> list[dict[str, Any]]:
    """Create result rows without conflating tag-level and process-level units."""
    scalar_dataset = scalar_summary["dataset"]
    multi_dataset = multivariate_summary["dataset"]
    if scalar_dataset["dataset_commit"] != DATASET_COMMIT:
        raise AssertionError("scalar benchmark dataset commit mismatch")
    if multi_dataset["commit"] != DATASET_COMMIT:
        raise AssertionError("multivariate benchmark dataset commit mismatch")
    if scalar_dataset["target_capture"].split("/")[-1] != capture_name:
        raise AssertionError("scalar benchmark target-capture metadata mismatch")
    if multi_dataset["target_capture"] != capture_name.removesuffix(".csv.gz"):
        raise AssertionError("multivariate benchmark target-capture metadata mismatch")
    if scalar_summary["protocol"]["target_labels_used_for_fit_or_prediction"] is not False:
        raise AssertionError("scalar benchmark reports target-label leakage")
    if multivariate_summary["protocol"]["target_labels_used_for_fit_or_prediction"] is not False:
        raise AssertionError("multivariate benchmark reports target-label leakage")

    timestamps = int(scalar_dataset["target_rows"])
    scalar_positive = int(scalar_dataset["target_attack_rows"])
    multi_positive = int(sum(
        row["attack_rows"] for row in multivariate_summary["process_metrics"]
        if row["method"] == "always_normal"
    ))
    rows = [
        _result_row(
            capture_name, "scalar_tag_stream", method,
            target_timestamps=timestamps,
            attack_positive_observations=scalar_positive,
        )
        for method in scalar_summary["method_summary"]
    ]
    rows.extend(
        _result_row(
            capture_name, "process_multivariate", method,
            target_timestamps=timestamps,
            attack_positive_observations=multi_positive,
        )
        for method in multivariate_summary["method_summary"]
    )
    if any(row["ground_truth_used_for_fit_or_prediction"] for row in rows):
        raise AssertionError("target labels were used during fitting or prediction")
    scalar_control = next(row for row in scalar_summary["method_summary"] if row["method"] == "always_normal")
    multi_control = next(row for row in multivariate_summary["method_summary"] if row["method"] == "always_normal")
    if scalar_control["predicted_positive_rows"] != 0 or multi_control["predicted_positive_rows"] != 0:
        raise AssertionError("an always-normal negative control emitted positive predictions")
    return rows


def macro_summary(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute unweighted capture-level descriptive means and sample SDs, not CIs."""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault((row["evaluation_family"], row["method"]), []).append(row)
    summary: list[dict[str, Any]] = []
    for (family, method), items in sorted(groups.items()):
        output: dict[str, Any] = {
            "evaluation_family": family,
            "method": method,
            "capture_count": len({item["capture"] for item in items}),
            "statistic_type": "unweighted descriptive mean and sample SD across capture files; not a confidence interval",
        }
        for metric in METRICS:
            values = [float(item[metric]) for item in items if item[metric] is not None]
            output[f"{metric}_mean"] = statistics.mean(values) if values else None
            output[f"{metric}_sample_sd"] = statistics.stdev(values) if len(values) > 1 else None
            output[f"{metric}_min"] = min(values) if values else None
            output[f"{metric}_max"] = max(values) if values else None
        summary.append(output)
    return summary


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty table: {path.name}")
    fieldnames = list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def render_report(
    captures: list[dict[str, Any]],
    rows: list[dict[str, Any]],
    macro_rows: list[dict[str, Any]],
) -> str:
    lines = [
        "# HAI 21.03 — Five-Capture Public Attack Benchmark",
        "",
        "**Evidence scope:** official HAI 21.03 train1 normal-only reference evaluated independently on each of the five labelled test captures (test1–test5). Each capture is scored separately; no test labels are used for fitting, calibration, threshold selection or prediction.",
        "",
        "## Dataset provenance",
        "",
        f"- Repository: https://github.com/icsdataset/hai (commit `{DATASET_COMMIT}`).",
        f"- Dataset licence stated by the publisher: {DATASET_LICENSE}.",
        "- Attribution and ShareAlike obligations must be respected; raw data are downloaded at run time and are not committed.",
        f"- Citation: {DATASET_CITATION}",
        "",
        "## Capture coverage and timestamp audit",
        "",
        "| Target capture | Rows | Attack-labelled observations (tag-stream) | Start UTC | End UTC | Source-to-target forward-time? |",
        "|---|---:|---:|---|---|---|",
    ]
    for item in captures:
        lines.append(
            f"| {item['capture']} | {item['target_rows']:,} | {item['attack_positive_observations']:,} "
            f"| {item['target_start']} | {item['target_end']} | {item['is_forward_temporal_holdout']} |"
        )
    lines.extend([
        "",
        "The benchmark is a file/capture holdout, **not automatically a forward chronological split**. The report records the actual source and target time ranges; a target capture whose timestamps precede train1 must not be described as a future-time holdout. The five captures come from one HAI HIL testbed and do not establish cross-plant generalization.",
        "",
        "## Evaluation families",
        "",
        "- **scalar_tag_stream:** five frozen online statistical methods evaluated on two predeclared scalar tags per process. Metrics aggregate sensor-stream records and eTaPR is macro-averaged over attack-positive selected tag streams.",
        "- **process_multivariate:** the same scalar baselines are OR-aggregated to process-time predictions and compared with two normal-only calibrated Isolation Forest thresholds. Metrics aggregate process timestamps; false alarms are normalized per process-hour.",
        "- These families use different aggregation units and are reported separately. Their F1 values must not be compared as if they shared the same denominator.",
        "",
        "## Per-capture results",
        "",
        "| Capture | Evaluation family | Method | Precision | Recall | Point F1 | FPR | Event F1 | eTaPR F1 | False alarms / unit-hour |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        etapr = "N/A" if row["eTaPR_f1"] is None else f"{row['eTaPR_f1']:.4f}"
        lines.append(
            f"| {row['capture']} | {row['evaluation_family']} | {row['method']} "
            f"| {row['precision']:.4f} | {row['recall']:.4f} | {row['f1']:.4f} "
            f"| {row['false_positive_rate']:.4f} | {row['event_f1']:.4f} "
            f"| {etapr} | {row['false_alarms_per_unit_hour']:.3f} |"
        )
    lines.extend([
        "",
        "## Across-capture descriptive summary",
        "",
        "| Family | Method | Captures | Mean Point F1 | SD | Mean eTaPR F1 | Mean FPR | Mean Event F1 |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in macro_rows:
        etapr = row["eTaPR_f1_mean"]
        etapr_text = "N/A" if etapr is None else f"{etapr:.4f}"
        f1_sd = row["f1_sample_sd"]
        sd_text = "N/A" if f1_sd is None else f"{f1_sd:.4f}"
        fpr_mean = row["false_positive_rate_mean"]
        event_mean = row["event_f1_mean"]
        lines.append(
            f"| {row['evaluation_family']} | {row['method']} | {row['capture_count']} "
            f"| {row['f1_mean']:.4f} | {sd_text} | {etapr_text} "
            f"| {fpr_mean:.4f} | {event_mean:.4f} |"
        )
    lines.extend([
        "",
        "These are unweighted descriptive means and sample standard deviations across files. The five captures are not independent experimental replicates: they share one physical testbed, source reference and dataset release. The standard deviations are **not confidence intervals**, and no population-level significance claim is made.",
        "",
        "## Scientific safeguards and limitations",
        "",
        "- Target attack labels and event IDs are held outside all model fitting, threshold calibration, score generation and predictions; they are joined only for scoring.",
        "- An always-normal negative control is required to produce zero positive predictions in both evaluation families.",
        "- P1/P2/P3 use publisher process labels when present; P4 uses the publisher's global attack label. P4 windows can overlap P1/P2 labels; process-stream counts are not unique physical incidents.",
        "- The process-level Isolation Forest uses two predeclared numeric tags per process, not all HAI tags or a full process graph.",
        "- Calibration FPR on the normal-only source capture is not guaranteed to hold on shifted target captures.",
        "- HAI provides binary attack-presence labels for these captures; this experiment does not claim attack-family classification.",
        "- Results apply to HAI 21.03 and one HIL-based testbed. They do not prove field deployment effectiveness, production readiness, DDoS detection or cross-plant generalization.",
        "",
        "## Reproducibility",
        "",
        "- Exact source commit, Git blob SHA-1, byte size and GZip validity are checked for every downloaded capture.",
        "- Per-capture reports, predictions, event matches and manifests are retained below the workflow artifact.",
        "- Dataset source: https://github.com/icsdataset/hai",
        "",
        DATASET_CITATION,
        "",
    ])
    return "\n".join(lines)


def run_experiment(
    train_csv_gz: Path,
    test_csv_gz: list[Path],
    output_dir: Path,
    *,
    fit_fraction: float = 0.80,
    n_estimators: int = 200,
    max_tags_per_process: int = 2,
) -> dict[str, Any]:
    started = time.perf_counter()
    train_path = train_csv_gz.expanduser().resolve()
    if not train_path.is_file():
        raise FileNotFoundError(train_path)
    captures = validate_capture_set(test_csv_gz)
    root = output_dir.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)

    capture_metadata: list[dict[str, Any]] = []
    all_rows: list[dict[str, Any]] = []
    source_rows: int | None = None
    source_sha256: str | None = None
    capture_artifacts: dict[str, Any] = {}
    for target_path in captures:
        capture_name = target_path.name
        capture_dir = root / capture_name.removesuffix(".csv.gz")
        scalar_dir = capture_dir / "scalar-tag-stream"
        multi_dir = capture_dir / "process-multivariate"
        scalar = run_scalar_experiment(
            train_path, target_path, scalar_dir,
            max_tags_per_process=max_tags_per_process,
        )
        multivariate = run_multivariate_experiment(
            train_path, target_path, multi_dir,
            fit_fraction=fit_fraction,
            n_estimators=n_estimators,
        )
        scalar_manifest = verify_inner_manifest(scalar_dir, "hai_benchmark_manifest.json")
        multi_manifest = verify_inner_manifest(multi_dir, "hai_multivariate_calibration_manifest.json")
        capture_rows = build_result_rows(capture_name, scalar, multivariate)
        all_rows.extend(capture_rows)
        dataset = scalar["dataset"]
        source_file_metadata = dataset["dataset_files"][train_path.name]
        if source_rows is None:
            source_rows = int(dataset["source_rows"])
            source_sha256 = str(source_file_metadata["sha256"])
        elif source_rows != int(dataset["source_rows"]) or source_sha256 != source_file_metadata["sha256"]:
            raise AssertionError("normal-only source capture changed across target evaluations")
        target_file_metadata = dataset["dataset_files"][target_path.name]
        capture_metadata.append({
            "capture": capture_name,
            "target_rows": int(dataset["target_rows"]),
            "target_size_bytes": int(target_file_metadata["size_bytes"]),
            "target_sha256": str(target_file_metadata["sha256"]),
            "source_rows": int(dataset["source_rows"]),
            "source_sha256": str(source_file_metadata["sha256"]),
            "attack_positive_observations": int(dataset["target_attack_rows"]),
            "attack_prevalence_sensor_stream": float(dataset["target_attack_prevalence"]),
            "target_start": dataset["target_start"],
            "target_end": dataset["target_end"],
            "is_forward_temporal_holdout": bool(dataset["is_forward_temporal_holdout"]),
            "selected_tags": dataset["selected_tags"],
            "process_attack_metadata": dataset["processes"],
            "scalar_manifest_sha256": sha256_file(scalar_dir / "hai_benchmark_manifest.json"),
            "multivariate_manifest_sha256": sha256_file(multi_dir / "hai_multivariate_calibration_manifest.json"),
            "scalar_artifact_count": len(scalar_manifest["artifacts"]),
            "multivariate_artifact_count": len(multi_manifest["artifacts"]),
        })
        capture_artifacts[capture_name] = {
            "scalar": scalar_manifest["artifacts"],
            "multivariate": multi_manifest["artifacts"],
        }

    if len(all_rows) != 60:
        raise AssertionError(f"expected 60 method/capture rows, got {len(all_rows)}")
    if len({item["capture"] for item in capture_metadata}) != 5:
        raise AssertionError("all five unique HAI test captures must be evaluated")
    macro_rows = macro_summary(all_rows)
    if len(macro_rows) != 12:
        raise AssertionError(f"expected 12 family/method macro rows, got {len(macro_rows)}")

    results_path = root / "hai_multi_capture_results.csv"
    macro_path = root / "hai_multi_capture_macro_summary.csv"
    report_path = root / "hai_multi_capture_report.md"
    summary_path = root / "hai_multi_capture_summary.json"
    _write_csv(results_path, all_rows)
    _write_csv(macro_path, macro_rows)
    report_path.write_text(render_report(capture_metadata, all_rows, macro_rows), encoding="utf-8")

    elapsed = time.perf_counter() - started
    summary = {
        "experiment_id": "hai-21.03-train1-to-test1-test5-multi-capture-v1",
        "status": "completed",
        "dataset": {
            "version": "21.03",
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "citation": DATASET_CITATION,
            "source_capture": train_path.name,
            "source_rows": source_rows,
            "source_sha256": sha256_file(train_path),
            "source_forward_time_relation": "assessed independently for each target capture; not assumed",
            "target_capture_count": len(capture_metadata),
            "target_captures": capture_metadata,
        },
        "protocol": {
            "capture_split": "normal-only train1 source reference -> five independent labelled test capture evaluations",
            "evaluation_families": {
                "scalar_tag_stream": ["always_normal", "robust_zscore_only", "ewma_only", "cusum_only", "ensemble_2_of_3"],
                "process_multivariate": ["five scalar baseline methods", "isolation_forest_fpr_0.5pct", "isolation_forest_fpr_1pct"],
            },
            "target_labels_used_for_fit_or_prediction": False,
            "all_five_test_captures_required": True,
            "cross_capture_statistics": "unweighted descriptive means and sample standard deviations; not confidence intervals",
            "sensor_and_process_metrics_kept_separate": True,
        },
        "results": all_rows,
        "cross_capture_summary": macro_rows,
        "capture_artifacts": capture_artifacts,
        "elapsed_seconds": elapsed,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
        },
        "outputs": [
            "hai_multi_capture_results.csv",
            "hai_multi_capture_macro_summary.csv",
            "hai_multi_capture_report.md",
            "hai_multi_capture_summary.json",
        ],
        "limitations": [
            "The five test captures belong to one HIL testbed, not five independent plants.",
            "Cross-capture summary statistics are descriptive and must not be interpreted as confidence intervals.",
            "Scalar sensor-stream and process multivariate results use different aggregation units and must remain separate.",
            "Each target capture is evaluated independently against the same normal-only train1 reference.",
            "Forward-time ordering is measured for each capture and is not assumed.",
        ],
    }
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output_files = [root / name for name in summary["outputs"]]
    manifest = {
        "manifest_version": 1,
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "source_capture": train_path.name,
        "source_rows": source_rows,
        "source_sha256": summary["dataset"]["source_sha256"],
        "target_captures": [
            {"name": item["capture"], "size_bytes": item["target_size_bytes"], "sha256": item["target_sha256"]}
            for item in capture_metadata
        ],
        "artifacts": {
            item.name: {"size_bytes": item.stat().st_size, "sha256": sha256_file(item)}
            for item in output_files
        },
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    manifest_path = root / "hai_multi_capture_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-csv-gz", type=Path, required=True)
    parser.add_argument("--test-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--fit-fraction", type=float, default=0.80)
    parser.add_argument("--n-estimators", type=int, default=200)
    parser.add_argument("--max-tags-per-process", type=int, default=2)
    args = parser.parse_args()
    summary = run_experiment(
        args.train_csv_gz,
        args.test_csv_gz,
        args.output_dir,
        fit_fraction=args.fit_fraction,
        n_estimators=args.n_estimators,
        max_tags_per_process=args.max_tags_per_process,
    )
    print(json.dumps({
        "status": summary["status"],
        "capture_count": summary["dataset"]["target_capture_count"],
        "result_rows": len(summary["results"]),
        "cross_capture_summary_rows": len(summary["cross_capture_summary"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

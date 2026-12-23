"""Command-line interface for synthetic sensor integrity experiments."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from iot_sensor_integrity.attacks import ATTACK_TYPES, apply_attack
from iot_sensor_integrity.detection import (
    OnlineDetectorConfig,
    detect_reference_zscore,
    detect_robust_zscore,
)
from iot_sensor_integrity.reference_project import run_reference_project
from iot_sensor_integrity.evaluation import (
    download_piade_dataset,
    event_metrics,
    point_metrics,
    prepare_piade_cross_device_frames,
    run_cross_domain_online_evaluation,
)
from iot_sensor_integrity.evaluation.synthetic_benchmark import run_synthetic_benchmark
from iot_sensor_integrity.evaluation.robustness_benchmark import (
    ROBUSTNESS_SCENARIOS,
    run_robustness_benchmark,
)
from iot_sensor_integrity.evaluation.artifacts import write_cross_domain_report_bundle
from iot_sensor_integrity.evaluation.artifacts import write_point_evaluation_bundle
from iot_sensor_integrity.evaluation.artifacts import write_generated_dataset_bundle
from iot_sensor_integrity.simulation import generate_sensor_data, write_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-integrity",
        description="آزمایشگاه آفلاین یکپارچگی داده حسگرهای IoT",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate", help="تولید داده مصنوعی چندحسگری")
    generate.add_argument("--samples", type=int, default=1_000)
    generate.add_argument("--seed", type=int, default=42)
    generate.add_argument("--attack", choices=("none", *ATTACK_TYPES), default="none")
    generate.add_argument("--sensor-id", default=None)
    generate.add_argument("--start", type=int, default=300)
    generate.add_argument("--duration", type=int, default=60)
    generate.add_argument("--intensity", type=float, default=8.0)
    generate.add_argument("--output", type=Path, default=Path("data/generated/sensor_data.csv"))

    dataset = subparsers.add_parser(
        "dataset", help="ساخت دیتاست چندحسگری با هر شش خانواده حمله"
    )
    dataset.add_argument("--samples-per-sensor", type=int, default=1_000)
    dataset.add_argument("--seed", type=int, default=42)
    dataset.add_argument("--level", type=int, choices=(1, 2, 3), default=1)
    dataset.add_argument("--output-dir", type=Path, default=Path("data/generated"))

    piade_download = subparsers.add_parser(
        "piade-download",
        help="دریافت فایل‌های رسمی PIADE با بررسی MD5 و تولید Manifest",
    )
    piade_download.add_argument(
        "--output-dir", type=Path, default=Path("data/external/piade")
    )
    piade_download.add_argument(
        "--files",
        nargs="+",
        choices=("raw_data.csv", "sequences_1h_data.csv"),
        default=("raw_data.csv", "sequences_1h_data.csv"),
    )
    piade_download.add_argument("--overwrite", action="store_true")
    piade_download.add_argument("--timeout", type=float, default=60.0)

    piade_prepare = subparsers.add_parser(
        "piade-prepare",
        help="تبدیل CSV خام PIADE به سه ورودی Cross-Device با Manifest و Hash",
    )
    piade_prepare.add_argument("--raw-csv", type=Path, required=True)
    piade_prepare.add_argument("--source-device-id", required=True)
    piade_prepare.add_argument("--target-device-id", required=True)
    piade_prepare.add_argument(
        "--channels", nargs="+", choices=("pi", "po", "speed"),
        default=("pi", "po", "speed"),
    )
    piade_prepare.add_argument("--healthy-states", nargs="+", default=("production",))
    piade_prepare.add_argument(
        "--impairment-states", nargs="+",
        default=("downtime", "performance_loss"),
    )
    piade_prepare.add_argument("--min-reference-samples", type=int, default=30)
    piade_prepare.add_argument("--output-dir", type=Path, default=Path("data/derived/piade"))

    piade_evaluate = subparsers.add_parser(
        "piade-evaluate",
        help="اجرای مستقیم ارزیابی Cross-Device روی CSV خام رسمی PIADE",
    )
    piade_evaluate.add_argument("--raw-csv", type=Path, required=True)
    piade_evaluate.add_argument("--source-device-id", required=True)
    piade_evaluate.add_argument("--target-device-id", required=True)
    piade_evaluate.add_argument(
        "--channels", nargs="+", choices=("pi", "po", "speed"),
        default=("pi", "po", "speed"),
    )
    piade_evaluate.add_argument("--healthy-states", nargs="+", default=("production",))
    piade_evaluate.add_argument(
        "--impairment-states", nargs="+",
        default=("downtime", "performance_loss"),
    )
    piade_evaluate.add_argument("--min-reference-samples", type=int, default=30)
    piade_evaluate.add_argument("--zscore-threshold", type=float, default=3.5)
    piade_evaluate.add_argument("--ewma-threshold", type=float, default=3.0)
    piade_evaluate.add_argument("--cusum-threshold", type=float, default=5.0)
    piade_evaluate.add_argument("--min-votes", type=int, default=2)
    piade_evaluate.add_argument("--tolerance-seconds", type=float, default=0.0)
    piade_evaluate.add_argument("--merge-gap-seconds", type=float, default=0.0)
    piade_evaluate.add_argument(
        "--output", type=Path, default=Path("reports/piade_cross_device_report.json")
    )

    cross_domain = subparsers.add_parser(
        "cross-domain-evaluate",
        help="ارزیابی Online با کالیبراسیون سالم از دامنه مبدأ و آزمون دامنه مقصد",
    )
    cross_domain.add_argument("--source-reference", type=Path, required=True)
    cross_domain.add_argument("--target-measurements", type=Path, required=True)
    cross_domain.add_argument("--target-ground-truth", type=Path, required=True)
    cross_domain.add_argument("--sensor-mapping-json", type=Path, required=True)
    cross_domain.add_argument("--source-dataset-id", required=True)
    cross_domain.add_argument("--target-dataset-id", required=True)
    cross_domain.add_argument("--source-domain", required=True)
    cross_domain.add_argument("--target-domain", required=True)
    cross_domain.add_argument("--source-device-id", default=None)
    cross_domain.add_argument("--target-device-id", default=None)
    cross_domain.add_argument("--source-license", required=True)
    cross_domain.add_argument("--target-license", required=True)
    cross_domain.add_argument("--source-citation", required=True)
    cross_domain.add_argument("--target-citation", required=True)
    cross_domain.add_argument("--min-reference-samples", type=int, default=30)
    cross_domain.add_argument("--zscore-threshold", type=float, default=3.5)
    cross_domain.add_argument("--ewma-threshold", type=float, default=3.0)
    cross_domain.add_argument("--cusum-threshold", type=float, default=5.0)
    cross_domain.add_argument("--min-votes", type=int, default=2)
    cross_domain.add_argument("--tolerance-seconds", type=float, default=0.0)
    cross_domain.add_argument("--merge-gap-seconds", type=float, default=0.0)
    cross_domain.add_argument(
        "--output", type=Path, default=Path("reports/cross_domain_report.json")
    )

    evaluate = subparsers.add_parser("evaluate", help="اجرای Baseline آماری روی CSV")
    evaluate.add_argument("csv_path", type=Path)
    evaluate.add_argument("--sensor-id", required=True)
    evaluate.add_argument("--threshold", type=float, default=3.5)
    evaluate.add_argument(
        "--reference-csv",
        type=Path,
        default=None,
        help="CSV جداگانه برای کالیبراسیون (ستون‌های sensor_id و value؛ سلامت و عدم هم‌پوشانی باید جداگانه تأیید شوند)",
    )
    evaluate.add_argument(
        "--reference-sensor-id",
        default=None,
        help="شناسه حسگر در Reference؛ به‌صورت پیش‌فرض برابر --sensor-id است",
    )
    evaluate.add_argument(
        "--event-level",
        action="store_true",
        help="محاسبه Event-Level؛ نیازمند event_time و attack_event_id معتبر برای تمام نقاط حمله",
    )
    evaluate.add_argument("--event-tolerance-seconds", type=float, default=0.0)
    evaluate.add_argument("--event-merge-gap-seconds", type=float, default=0.0)
    evaluate.add_argument("--output", type=Path, default=Path("reports/point_metrics.json"))

    reference = subparsers.add_parser(
        "reference-project",
        help="اجرای نمونه پروژه از تولید داده تا ارزیابی و ذخیره‌سازی",
    )
    reference.add_argument("--samples-per-sensor", type=int, default=1_000)
    reference.add_argument("--calibration-samples", type=int, default=150)
    reference.add_argument("--seed", type=int, default=42)
    reference.add_argument("--level", type=int, choices=(1, 2, 3), default=1)
    reference.add_argument("--threshold", type=float, default=3.5)
    reference.add_argument("--output-dir", type=Path, default=Path("artifacts/reference_project"))

    benchmark = subparsers.add_parser(
        "benchmark",
        help="مقایسه چندSeed و چندسطحی Detectorها با Point/Event metrics",
    )
    benchmark.add_argument("--seeds", nargs="+", type=int, default=[7, 17, 29])
    benchmark.add_argument("--levels", nargs="+", type=int, choices=(1, 2, 3), default=[1, 2, 3])
    benchmark.add_argument("--samples-per-sensor", type=int, default=1_000)
    benchmark.add_argument("--calibration-samples", type=int, default=100)
    benchmark.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/synthetic_benchmark"),
    )

    robustness = subparsers.add_parser(
        "robustness-benchmark",
        help="آزمون استحکام Detectorها در برابر نویز، Missingness، Drift و Spike",
    )
    robustness.add_argument("--seeds", nargs="+", type=int, default=[7, 17, 29])
    robustness.add_argument(
        "--levels", nargs="+", type=int, choices=(1, 2, 3), default=[1, 2, 3]
    )
    robustness.add_argument(
        "--scenarios",
        nargs="+",
        choices=tuple(ROBUSTNESS_SCENARIOS),
        default=list(ROBUSTNESS_SCENARIOS),
    )
    robustness.add_argument("--samples-per-sensor", type=int, default=1_000)
    robustness.add_argument("--calibration-samples", type=int, default=100)
    robustness.add_argument(
        "--output-dir",
        type=Path,
        default=Path("artifacts/robustness_benchmark"),
    )

    return parser


def _configure_console_encoding() -> None:
    """Keep Persian CLI help and diagnostics printable on Windows consoles."""
    if sys.platform != "win32":
        return
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="backslashreplace")
            except (OSError, ValueError):
                # Redirected streams may not support reconfiguration; keep
                # output safe rather than preventing the CLI from starting.
                continue


def _sha256_file(path: Path) -> str:
    """Hash an input artifact without loading the complete file into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main(argv: list[str] | None = None) -> int:
    _configure_console_encoding()
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        if args.attack != "none" and not args.sensor_id:
            raise SystemExit("--sensor-id is required when --attack is not 'none'")
        data = generate_sensor_data(samples=args.samples, seed=args.seed)
        event_id = None
        if args.attack != "none":
            event_id = f"evt-{args.attack}-seed{args.seed}"
            data = apply_attack(
                data,
                args.attack,
                sensor_id=args.sensor_id,
                start=args.start,
                duration=args.duration,
                intensity=args.intensity,
                seed=args.seed,
                event_id=event_id,
            )
        result = write_generated_dataset_bundle(
            data,
            args.output,
            run_configuration={
                "command": "iot-integrity generate",
                "samples_per_sensor": args.samples,
                "seed": args.seed,
                "attack": args.attack,
                "sensor_id": args.sensor_id,
                "start": args.start if args.attack != "none" else None,
                "duration": args.duration if args.attack != "none" else None,
                "intensity": args.intensity if args.attack != "none" else None,
                "event_id": event_id,
            },
        )
        print(json.dumps({
            "status": "generated",
            **result,
            "attack": args.attack,
            "seed": args.seed,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.command == "dataset":
        csv_path, metadata_path = write_dataset(
            args.output_dir,
            samples_per_sensor=args.samples_per_sensor,
            seed=args.seed,
            level=args.level,
        )
        manifest_path = csv_path.with_suffix(".manifest.json")
        print(json.dumps({
            "status": "generated",
            "csv": str(csv_path),
            "metadata": str(metadata_path),
            "manifest": str(manifest_path),
        }, ensure_ascii=False, indent=2))
        return 0

    if args.command == "reference-project":
        report = run_reference_project(
            args.output_dir,
            samples_per_sensor=args.samples_per_sensor,
            calibration_samples=args.calibration_samples,
            seed=args.seed,
            level=args.level,
            threshold=args.threshold,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "benchmark":
        report = run_synthetic_benchmark(
            args.output_dir,
            seeds=args.seeds,
            levels=args.levels,
            samples_per_sensor=args.samples_per_sensor,
            calibration_samples=args.calibration_samples,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "robustness-benchmark":
        report = run_robustness_benchmark(
            args.output_dir,
            seeds=args.seeds,
            levels=args.levels,
            scenarios=args.scenarios,
            samples_per_sensor=args.samples_per_sensor,
            calibration_samples=args.calibration_samples,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "piade-download":
        report = download_piade_dataset(
            args.output_dir,
            files=args.files,
            overwrite=args.overwrite,
            timeout=args.timeout,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if args.command == "piade-prepare":
        raw_path = args.raw_csv.expanduser().resolve()
        if not raw_path.is_file():
            raise SystemExit(f"PIADE raw CSV does not exist: {raw_path}")
        raw_frame = pd.read_csv(raw_path)
        source, target, truth, mapping, metadata = prepare_piade_cross_device_frames(
            raw_frame,
            source_device_id=args.source_device_id,
            target_device_id=args.target_device_id,
            channels=args.channels,
            healthy_states=args.healthy_states,
            impairment_states=args.impairment_states,
            min_reference_samples=args.min_reference_samples,
        )
        output_dir = args.output_dir.expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        outputs = {
            "source_reference": output_dir / "source_reference.csv",
            "target_measurements": output_dir / "target_measurements.csv",
            "target_ground_truth": output_dir / "target_ground_truth.csv",
            "sensor_mapping": output_dir / "sensor_mapping.json",
        }
        source.to_csv(outputs["source_reference"], index=False)
        target.to_csv(outputs["target_measurements"], index=False)
        truth.to_csv(outputs["target_ground_truth"], index=False)
        outputs["sensor_mapping"].write_text(
            json.dumps(mapping, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        manifest = {
            "adapter_version": "piade-cross-device-v1",
            "raw_dataset": {
                **metadata,
                "raw_csv_path": str(raw_path),
                "raw_csv_sha256": _sha256_file(raw_path),
            },
            "label_policy": {
                "positive_states": list(args.impairment_states),
                "healthy_reference_states": list(args.healthy_states),
                "meaning": "operational impairment, not cybersecurity attack",
            },
            "outputs": {
                key: {
                    "path": str(path),
                    "sha256": _sha256_file(path),
                    "rows": (
                        len(source) if key == "source_reference"
                        else len(target) if key == "target_measurements"
                        else len(truth) if key == "target_ground_truth"
                        else len(mapping)
                    ),
                }
                for key, path in outputs.items()
            },
            "next_command": (
                "iot-integrity cross-domain-evaluate --source-reference "
                f"{outputs['source_reference']} --target-measurements "
                f"{outputs['target_measurements']} --target-ground-truth "
                f"{outputs['target_ground_truth']} --sensor-mapping-json "
                f"{outputs['sensor_mapping']} --source-dataset-id {metadata['dataset_id']} "
                f"--target-dataset-id {metadata['dataset_id']} --source-domain "
                f"'{metadata['domain']}' --target-domain '{metadata['domain']}' "
                f"--source-device-id {metadata['source_device_id']} "
                f"--target-device-id {metadata['target_device_id']} "
                f"--source-license {metadata['license']} --target-license {metadata['license']} "
                "--source-citation 'Tosato et al. (2022), PIADE, DOI 10.5281/zenodo.7071747' "
                "--target-citation 'Tosato et al. (2022), PIADE, DOI 10.5281/zenodo.7071747'"
            ),
        }
        manifest_path = output_dir / "piade_preparation_manifest.json"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0

    if args.command == "piade-evaluate":
        raw_path = args.raw_csv.expanduser().resolve()
        if not raw_path.is_file():
            raise SystemExit(f"PIADE raw CSV does not exist: {raw_path}")
        raw_frame = pd.read_csv(raw_path)
        source, target, truth, mapping, metadata = prepare_piade_cross_device_frames(
            raw_frame,
            source_device_id=args.source_device_id,
            target_device_id=args.target_device_id,
            channels=args.channels,
            healthy_states=args.healthy_states,
            impairment_states=args.impairment_states,
            min_reference_samples=args.min_reference_samples,
        )
        config = OnlineDetectorConfig(
            min_reference_samples=args.min_reference_samples,
            zscore_threshold=args.zscore_threshold,
            ewma_threshold=args.ewma_threshold,
            cusum_threshold=args.cusum_threshold,
            min_votes=args.min_votes,
        )
        citation = f"Tosato et al. (2022), PIADE, DOI {metadata['doi']}"
        report = run_cross_domain_online_evaluation(
            source,
            target,
            truth,
            source_dataset_id=metadata["dataset_id"],
            target_dataset_id=metadata["dataset_id"],
            source_domain=metadata["domain"],
            target_domain=metadata["domain"],
            source_device_id=metadata["source_device_id"],
            target_device_id=metadata["target_device_id"],
            source_license=metadata["license"],
            target_license=metadata["license"],
            source_citation=citation,
            target_citation=citation,
            sensor_mapping=mapping,
            config=config,
            tolerance_seconds=args.tolerance_seconds,
            merge_gap_seconds=args.merge_gap_seconds,
        )
        report["dataset"] = {
            **metadata,
            "name": "Packaging Industry Anomaly DEtection (PIADE)",
            "version": "1.0.0",
            "record_url": "https://zenodo.org/records/7071747",
            "raw_csv_path": str(raw_path),
            "raw_csv_sha256": _sha256_file(raw_path),
            "raw_csv_rows": int(len(raw_frame)),
        }
        report["label_policy"] = {
            "healthy_reference_states": list(args.healthy_states),
            "positive_operational_states": list(args.impairment_states),
            "excluded_states": metadata["excluded_operational_states"],
            "meaning": "operational impairment, not cybersecurity attack",
        }
        report["derived_inputs"] = {
            "source_reference": {
                "sha256": hashlib.sha256(
                    source.to_json(orient="records", date_format="iso").encode("utf-8")
                ).hexdigest(),
                "rows": int(len(source)),
            },
            "target_measurements": {
                "sha256": hashlib.sha256(
                    target.to_json(orient="records", date_format="iso").encode("utf-8")
                ).hexdigest(),
                "rows": int(len(target)),
            },
            "target_ground_truth": {
                "sha256": hashlib.sha256(
                    truth.to_json(orient="records", date_format="iso").encode("utf-8")
                ).hexdigest(),
                "rows": int(len(truth)),
            },
        }
        report["reproducibility"] = {
            "command": "iot-integrity piade-evaluate",
            "source_device_id": args.source_device_id,
            "target_device_id": args.target_device_id,
            "channels": list(args.channels),
            "min_reference_samples": args.min_reference_samples,
            "detector_config": {
                "zscore_threshold": args.zscore_threshold,
                "ewma_threshold": args.ewma_threshold,
                "cusum_threshold": args.cusum_threshold,
                "min_votes": args.min_votes,
            },
            "target_labels_used_for_fit_or_prediction": False,
        }
        report_markdown_path = args.output.with_suffix(".md")
        manifest_path = args.output.with_name(f"{args.output.stem}_manifest.json")
        write_cross_domain_report_bundle(
            report,
            args.output,
            {"raw_csv": raw_path},
            report_markdown_path=report_markdown_path,
            manifest_path=manifest_path,
            title="PIADE Cross-Device Evaluation Report",
        )
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return 0

    if args.command == "cross-domain-evaluate":
        source_path = args.source_reference.expanduser().resolve()
        target_path = args.target_measurements.expanduser().resolve()
        truth_path = args.target_ground_truth.expanduser().resolve()
        mapping_path = args.sensor_mapping_json.expanduser().resolve()
        for input_path in (source_path, target_path, truth_path, mapping_path):
            if not input_path.is_file():
                raise SystemExit(f"Input file does not exist: {input_path}")

        mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
        if not isinstance(mapping, dict):
            raise SystemExit("sensor mapping JSON must be an object: target_sensor -> source_sensor")

        source_reference = pd.read_csv(source_path)
        target_measurements = pd.read_csv(target_path)
        target_ground_truth = pd.read_csv(truth_path)
        config = OnlineDetectorConfig(
            min_reference_samples=args.min_reference_samples,
            zscore_threshold=args.zscore_threshold,
            ewma_threshold=args.ewma_threshold,
            cusum_threshold=args.cusum_threshold,
            min_votes=args.min_votes,
        )
        report = run_cross_domain_online_evaluation(
            source_reference,
            target_measurements,
            target_ground_truth,
            source_dataset_id=args.source_dataset_id,
            target_dataset_id=args.target_dataset_id,
            source_domain=args.source_domain,
            target_domain=args.target_domain,
            source_device_id=args.source_device_id,
            target_device_id=args.target_device_id,
            source_license=args.source_license,
            target_license=args.target_license,
            source_citation=args.source_citation,
            target_citation=args.target_citation,
            sensor_mapping=mapping,
            config=config,
            tolerance_seconds=args.tolerance_seconds,
            merge_gap_seconds=args.merge_gap_seconds,
        )
        report["reproducibility"] = {
            "command": "iot-integrity cross-domain-evaluate",
            "min_reference_samples": args.min_reference_samples,
            "detector_config": {
                "zscore_threshold": args.zscore_threshold,
                "ewma_threshold": args.ewma_threshold,
                "cusum_threshold": args.cusum_threshold,
                "min_votes": args.min_votes,
            },
            "tolerance_seconds": args.tolerance_seconds,
            "merge_gap_seconds": args.merge_gap_seconds,
            "sensor_mapping": dict(sorted(mapping.items())),
            "target_ground_truth_used_for_fit_or_prediction": False,
        }
        report_markdown_path = args.output.with_suffix(".md")
        manifest_path = args.output.with_name(f"{args.output.stem}_manifest.json")
        write_cross_domain_report_bundle(
            report,
            args.output,
            {
                "source_reference": source_path,
                "target_measurements": target_path,
                "target_ground_truth": truth_path,
                "sensor_mapping_json": mapping_path,
            },
            report_markdown_path=report_markdown_path,
            manifest_path=manifest_path,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        return 0

    if args.command == "evaluate":
        input_path = args.csv_path.expanduser().resolve()
        if not input_path.is_file():
            raise SystemExit(f"Evaluation CSV does not exist: {input_path}")
        data = pd.read_csv(input_path)
        required = {"sensor_id", "value", "label"}
        missing = sorted(required.difference(data.columns))
        if missing:
            raise SystemExit(f"Evaluation CSV is missing required columns: {missing}")
        sensor = data.loc[data["sensor_id"] == args.sensor_id].copy()
        if sensor.empty:
            raise SystemExit(f"Sensor {args.sensor_id!r} was not found")
        reference_path = None
        reference_sensor_id = None
        if args.reference_sensor_id and args.reference_csv is None:
            raise SystemExit("--reference-sensor-id requires --reference-csv")
        if args.reference_csv is not None:
            reference_path = args.reference_csv.expanduser().resolve()
            if not reference_path.is_file():
                raise SystemExit(f"Reference CSV does not exist: {reference_path}")
            if reference_path == input_path:
                raise SystemExit("Reference CSV must be separate from the evaluation CSV")
            reference_data = pd.read_csv(reference_path)
            reference_required = {"sensor_id", "value"}
            missing_reference = sorted(reference_required.difference(reference_data.columns))
            if missing_reference:
                raise SystemExit(
                    f"Reference CSV is missing required columns: {missing_reference}"
                )
            reference_sensor_id = args.reference_sensor_id or args.sensor_id
            reference_sensor = reference_data.loc[
                reference_data["sensor_id"] == reference_sensor_id
            ].copy()
            if reference_sensor.empty:
                raise SystemExit(
                    f"Reference sensor {reference_sensor_id!r} was not found"
                )
            scores = detect_reference_zscore(
                sensor["value"],
                reference_sensor["value"],
                threshold=args.threshold,
            )
        else:
            scores = detect_robust_zscore(sensor["value"], threshold=args.threshold)
        predicted = scores["is_anomaly"].astype(int).to_numpy()
        metrics = point_metrics(sensor["label"].astype(int).to_numpy(), predicted)
        event_report = None
        if args.event_level:
            required_event_columns = {"event_time", "attack_event_id"}
            missing_event_columns = sorted(required_event_columns.difference(sensor.columns))
            if missing_event_columns:
                raise SystemExit(
                    "Event-level evaluation requires columns: "
                    f"{missing_event_columns}"
                )
            attack_rows = sensor.loc[sensor["label"].astype(int).eq(1)]
            missing_event_ids = attack_rows["attack_event_id"].isna() | (
                attack_rows["attack_event_id"].astype(str).str.strip().eq("")
            )
            if missing_event_ids.any():
                raise SystemExit(
                    "Event-level evaluation requires a non-empty attack_event_id "
                    "for every row with label=1"
                )
            try:
                event_report = event_metrics(
                    sensor,
                    predicted,
                    tolerance_seconds=args.event_tolerance_seconds,
                    merge_gap_seconds=args.event_merge_gap_seconds,
                )
            except (TypeError, ValueError) as exc:
                raise SystemExit(f"Event-level evaluation failed: {exc}") from exc
        report = write_point_evaluation_bundle(
            metrics,
            input_path,
            args.output,
            sensor_id=args.sensor_id,
            threshold=args.threshold,
            total_rows=len(data),
            sensor_rows=len(sensor),
            event_metrics_result=event_report,
            event_tolerance_seconds=args.event_tolerance_seconds,
            event_merge_gap_seconds=args.event_merge_gap_seconds,
            reference_csv_path=reference_path,
            reference_sensor_id=reference_sensor_id,
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

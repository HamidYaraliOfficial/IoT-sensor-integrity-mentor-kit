"""Command-line interface for synthetic sensor integrity experiments."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

from iot_sensor_integrity.attacks import ATTACK_TYPES, apply_attack
from iot_sensor_integrity.detection import detect_robust_zscore
from iot_sensor_integrity.reference_project import run_reference_project
from iot_sensor_integrity.evaluation import point_metrics
from iot_sensor_integrity.evaluation.synthetic_benchmark import run_synthetic_benchmark
from iot_sensor_integrity.evaluation.robustness_benchmark import (
    ROBUSTNESS_SCENARIOS,
    run_robustness_benchmark,
)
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

    evaluate = subparsers.add_parser("evaluate", help="اجرای Baseline آماری روی CSV")
    evaluate.add_argument("csv_path", type=Path)
    evaluate.add_argument("--sensor-id", required=True)
    evaluate.add_argument("--threshold", type=float, default=3.5)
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


def main(argv: list[str] | None = None) -> int:
    _configure_console_encoding()
    args = build_parser().parse_args(argv)
    if args.command == "generate":
        data = generate_sensor_data(samples=args.samples, seed=args.seed)
        if args.attack != "none":
            data = apply_attack(
                data,
                args.attack,
                sensor_id=args.sensor_id,
                start=args.start,
                duration=args.duration,
                intensity=args.intensity,
                seed=args.seed,
            )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        data.to_csv(args.output, index=False)
        print(
            json.dumps(
                {
                    "status": "generated",
                    "output": str(args.output),
                    "rows": int(len(data)),
                    "sensors": int(data["sensor_id"].nunique()),
                    "attack": args.attack,
                    "seed": args.seed,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if args.command == "dataset":
        csv_path, metadata_path = write_dataset(
            args.output_dir,
            samples_per_sensor=args.samples_per_sensor,
            seed=args.seed,
            level=args.level,
        )
        print(json.dumps({
            "status": "generated",
            "csv": str(csv_path),
            "metadata": str(metadata_path),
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

    if args.command == "evaluate":
        data = pd.read_csv(args.csv_path)
        sensor = data.loc[data["sensor_id"] == args.sensor_id].copy()
        if sensor.empty:
            raise SystemExit(f"Sensor {args.sensor_id!r} was not found")
        scores = detect_robust_zscore(sensor["value"], threshold=args.threshold)
        predicted = scores["is_anomaly"].astype(int).to_numpy()
        report = point_metrics(sensor["label"].astype(int).to_numpy(), predicted)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())

"""Command-line interface for the immutable dataset artifact registry."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from iot_sensor_integrity.registry.dataset_card import render_dataset_card
from iot_sensor_integrity.registry.dataset_quality import profile_csv_dataset
from iot_sensor_integrity.registry.dataset_registry import DatasetArtifactRegistry


def build_parser() -> argparse.ArgumentParser:
    """Build the dataset registry CLI parser."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-datasets",
        description="Register, inspect, and verify immutable IoT dataset artifacts.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    register = commands.add_parser("register", help="register one immutable dataset version")
    register.add_argument("--registry", type=Path, required=True, help="registry root directory")
    register.add_argument("--file", type=Path, required=True, help="source dataset file")
    register.add_argument("--dataset-id", required=True)
    register.add_argument("--version", required=True)
    register.add_argument(
        "--metadata-json",
        type=Path,
        required=True,
        help="UTF-8 JSON object with data_origin, license, labels and provenance metadata",
    )

    listing = commands.add_parser("list", help="list registered dataset versions")
    listing.add_argument("--registry", type=Path, required=True)

    show = commands.add_parser("show", help="show one dataset version and its metadata")
    show.add_argument("--registry", type=Path, required=True)
    show.add_argument("--dataset-id", required=True)
    show.add_argument("--version", required=True)

    verify = commands.add_parser("verify", help="verify one registered file against SHA-256")
    verify.add_argument("--registry", type=Path, required=True)
    verify.add_argument("--dataset-id", required=True)
    verify.add_argument("--version", required=True)

    card = commands.add_parser(
        "card",
        help="export a draft Dataset Card from registered metadata",
    )
    card.add_argument("--registry", type=Path, required=True)
    card.add_argument("--dataset-id", required=True)
    card.add_argument("--version", required=True)
    card.add_argument(
        "--output",
        type=Path,
        required=True,
        help="new Markdown output path; existing files are never overwritten",
    )
    card.add_argument(
        "--quality-report",
        type=Path,
        help=(
            "optional JSON report from the profile command; dataset/version and both "
            "artifact SHA-256 values must match"
        ),
    )

    profile = commands.add_parser(
        "profile",
        help="profile the structure and basic value quality of a registered CSV",
    )
    profile.add_argument("--registry", type=Path, required=True)
    profile.add_argument("--dataset-id", required=True)
    profile.add_argument("--version", required=True)
    profile.add_argument(
        "--output",
        type=Path,
        required=True,
        help="new JSON report path; existing files are never overwritten",
    )
    profile.add_argument(
        "--max-rows",
        type=int,
        help="optional row cap; a truncated scan is reported as partial",
    )
    profile.add_argument(
        "--check-duplicates",
        action="store_true",
        help="track exact duplicate rows (requires --max-rows to bound memory)",
    )

    return parser


def _emit(payload: dict[str, Any], *, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    print(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
        file=stream,
    )


def main(argv: list[str] | None = None) -> int:
    """Run one dataset registry operation and emit a machine-readable JSON result."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        registry = DatasetArtifactRegistry(args.registry)
        if args.command == "register":
            metadata_path = args.metadata_json.expanduser().resolve()
            if not metadata_path.is_file():
                raise FileNotFoundError(f"metadata file does not exist: {metadata_path}")
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError("metadata file must be valid UTF-8 JSON") from exc
            if not isinstance(metadata, dict):
                raise ValueError("metadata JSON must contain an object")
            record = registry.register(
                args.file,
                dataset_id=args.dataset_id,
                version=args.version,
                metadata=metadata,
            )
            _emit({"status": "registered", "dataset": record})
            return 0

        if args.command == "list":
            _emit({"status": "ok", "datasets": registry.list_datasets()})
            return 0

        record = registry.get(args.dataset_id, args.version)
        if args.command == "show":
            _emit({"status": "ok", "dataset": record})
            return 0

        if args.command == "card":
            if not registry.verify(args.dataset_id, args.version):
                raise ValueError("registered dataset failed checksum verification")
            quality_report = None
            quality_report_sha256 = None
            if args.quality_report is not None:
                quality_path = args.quality_report.expanduser().resolve()
                if not quality_path.is_file():
                    raise FileNotFoundError("quality report file does not exist")
                quality_bytes = quality_path.read_bytes()
                try:
                    quality_report = json.loads(quality_bytes.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValueError("quality report must be valid UTF-8 JSON") from exc
                if not isinstance(quality_report, dict):
                    raise ValueError("quality report JSON must contain an object")
                quality_report_sha256 = hashlib.sha256(quality_bytes).hexdigest()
            markdown = render_dataset_card(
                record,
                quality_report=quality_report,
                quality_report_sha256=quality_report_sha256,
            )
            if not registry.verify(args.dataset_id, args.version):
                raise ValueError("registered dataset changed during card generation")
            output = args.output.expanduser().resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x", encoding="utf-8") as stream:
                stream.write(markdown)
            written_bytes = output.read_bytes()
            _emit(
                {
                    "status": "card_exported",
                    "output": str(output),
                    "sha256": hashlib.sha256(written_bytes).hexdigest(),
                    "size_bytes": len(written_bytes),
                    "dataset_id": args.dataset_id,
                    "version": args.version,
                    "quality_report_sha256": quality_report_sha256,
                }
            )
            return 0

        if args.command == "profile":
            if not registry.verify(args.dataset_id, args.version):
                raise ValueError("registered dataset failed checksum verification")
            relative_path = Path(record["artifact_path"])
            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError("registered dataset artifact path is unsafe")
            artifact = (registry.root / relative_path).resolve()
            if registry.root not in artifact.parents or not artifact.is_file():
                raise ValueError("registered dataset artifact path is invalid")
            metadata = record["metadata"]
            report = profile_csv_dataset(
                artifact,
                expected_columns=metadata.get("columns"),
                expected_row_count=metadata.get("row_count"),
                required_columns=metadata.get("required_columns"),
                numeric_columns=metadata.get("numeric_columns"),
                timestamp_columns=metadata.get("timestamp_columns"),
                missing_tokens=metadata.get("missing_tokens"),
                quality_thresholds=metadata.get("quality_thresholds"),
                max_rows=args.max_rows,
                check_duplicates=args.check_duplicates,
            )
            if not registry.verify(args.dataset_id, args.version):
                raise ValueError("registered dataset changed during quality profiling")
            report["dataset_id"] = args.dataset_id
            report["version"] = args.version
            report["registry_sha256"] = record["sha256"]
            output = args.output.expanduser().resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            report_bytes = json.dumps(
                report, ensure_ascii=False, indent=2, allow_nan=False
            ).encode("utf-8")
            with output.open("xb") as stream:
                stream.write(report_bytes)
            _emit(
                {
                    "status": "profiled",
                    "profile_status": report["status"],
                    "output": str(output),
                    "sha256": hashlib.sha256(report_bytes).hexdigest(),
                    "size_bytes": len(report_bytes),
                    "dataset_id": args.dataset_id,
                    "version": args.version,
                    "rows_scanned": report["rows_scanned"],
                    "scan_complete": report["scan_complete"],
                }
            )
            return 2 if report["status"] in {"fail", "partial"} else 0

        verified = registry.verify(args.dataset_id, args.version)
        _emit(
            {
                "status": "verified" if verified else "integrity_error",
                "dataset_id": args.dataset_id,
                "version": args.version,
                "sha256": record["sha256"],
                "verified": verified,
            }
        )
        return 0 if verified else 2
    except (OSError, TypeError, ValueError, KeyError, TimeoutError) as exc:
        _emit(
            {
                "status": "error",
                "error_type": type(exc).__name__,
                "message": str(exc),
            },
            error=True,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

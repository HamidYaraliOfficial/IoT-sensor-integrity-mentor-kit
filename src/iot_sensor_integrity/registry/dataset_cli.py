"""Command-line interface for the immutable dataset artifact registry."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from iot_sensor_integrity.registry.dataset_card import render_dataset_card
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
            markdown = render_dataset_card(record)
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
                }
            )
            return 0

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

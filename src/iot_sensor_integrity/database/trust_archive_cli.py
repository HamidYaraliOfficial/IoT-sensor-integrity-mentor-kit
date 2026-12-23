"""CLI for integrity-checked export, verification and additive restore of Trust history."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from .postgres_store import PostgresStore
from .store import SQLiteStore
from .trust_calibration_archive import (
    export_trust_calibration_archive,
    restore_trust_calibration_archive,
    verify_trust_calibration_archive,
)


def _add_database_selector(parser: argparse.ArgumentParser, *, export: bool) -> None:
    selector = parser.add_mutually_exclusive_group(required=True)
    selector.add_argument("--sqlite-path", type=Path)
    selector.add_argument(
        "--postgres",
        action="store_true",
        help="use IOT_POSTGRES_URL and the already-migrated database",
    )
    if export:
        parser.add_argument("--page-size", type=int, default=500)


def _open_store(args: argparse.Namespace, *, exporting: bool) -> Any:
    if args.postgres:
        url = os.getenv("IOT_POSTGRES_URL", "").strip()
        if not url:
            raise RuntimeError("IOT_POSTGRES_URL must be configured for --postgres")
        store = PostgresStore(url)
        store.health_check()
        return store

    path = args.sqlite_path.expanduser()
    if exporting and not path.is_file():
        raise FileNotFoundError("source SQLite database file does not exist")
    store = SQLiteStore(path)
    store.initialize()
    return store


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-integrity-trust-archive",
        description=(
            "Export/verify/restore append-only Trust Calibration history. "
            "This command never deletes records."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)

    export_parser = commands.add_parser(
        "export",
        help="create a new immutable JSONL archive directory",
    )
    export_parser.add_argument("--archive-dir", type=Path, required=True)
    _add_database_selector(export_parser, export=True)
    export_parser.add_argument(
        "--signing-private-key",
        type=Path,
        help="optional unencrypted PEM Ed25519 private key; protect it with filesystem permissions",
    )
    export_parser.add_argument(
        "--signing-key-id",
        help="trusted identifier to embed in the signature sidecar (required with the private key)",
    )

    verify_parser = commands.add_parser(
        "verify",
        help="verify archive layout, SHA-256, timestamps and record identities",
    )
    verify_parser.add_argument("--archive-dir", type=Path, required=True)
    verify_parser.add_argument("--verification-public-key", type=Path)
    verify_parser.add_argument("--trusted-key-id")
    verify_parser.add_argument("--require-signature", action="store_true")

    restore_parser = commands.add_parser(
        "restore",
        help="add archived windows without overwriting conflicting rows",
    )
    restore_parser.add_argument("--archive-dir", type=Path, required=True)
    _add_database_selector(restore_parser, export=False)
    restore_parser.add_argument("--verification-public-key", type=Path)
    restore_parser.add_argument("--trusted-key-id")
    restore_parser.add_argument("--require-signature", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one archive operation and emit JSON without leaking connection secrets."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    store: Any | None = None
    try:
        if args.command == "verify":
            result = verify_trust_calibration_archive(
                args.archive_dir,
                verification_public_key=args.verification_public_key,
                trusted_key_id=args.trusted_key_id,
                require_signature=args.require_signature,
            )
        else:
            exporting = args.command == "export"
            store = _open_store(args, exporting=exporting)
            if exporting:
                result = export_trust_calibration_archive(
                    store,
                    args.archive_dir,
                    page_size=args.page_size,
                    signing_private_key=args.signing_private_key,
                    signing_key_id=args.signing_key_id,
                )
            else:
                result = restore_trust_calibration_archive(
                    store,
                    args.archive_dir,
                    verification_public_key=args.verification_public_key,
                    trusted_key_id=args.trusted_key_id,
                    require_signature=args.require_signature,
                )
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except Exception as exc:  # noqa: BLE001 - never disclose DSNs or connection details
        print(
            json.dumps(
                {"status": "error", "error_type": type(exc).__name__},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    finally:
        if store is not None:
            store.close()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

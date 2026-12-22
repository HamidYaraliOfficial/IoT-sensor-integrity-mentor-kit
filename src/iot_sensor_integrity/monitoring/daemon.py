"""Single-host polling daemon for persisted model-monitoring CSV windows.

Incoming files are staged and hashed before use. Successful windows are moved
into an archive and recorded in an atomic manifest. Delivery is intentionally
at-least-once across a process crash between database commit and manifest write.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import shutil
import signal
import sys
import tempfile
import threading
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from filelock import FileLock, Timeout

from iot_sensor_integrity.monitoring import cli as monitor_cli

LOGGER = logging.getLogger(__name__)
_MANIFEST_NAME = ".processed-windows.json"
_MANIFEST_VERSION = 1
_CHUNK_SIZE = 1024 * 1024


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": _MANIFEST_VERSION, "processed": {}}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("processed-window manifest is unreadable") from exc
    if (
        not isinstance(payload, dict)
        or payload.get("version") != _MANIFEST_VERSION
        or not isinstance(payload.get("processed"), dict)
    ):
        raise RuntimeError("processed-window manifest has an unsupported schema")
    for digest, record in payload["processed"].items():
        if (
            not isinstance(digest, str)
            or len(digest) != 64
            or any(character not in "0123456789abcdef" for character in digest)
            or not isinstance(record, dict)
        ):
            raise RuntimeError("processed-window manifest contains an invalid entry")
    return payload


def _save_manifest(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f"{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _stage_window(source: Path, staging_dir: Path, *, max_bytes: int) -> tuple[Path, str]:
    if source.is_symlink() or not source.is_file():
        raise ValueError("incoming window must be a regular non-symlink file")
    initial_size = source.stat().st_size
    if initial_size > max_bytes:
        raise ValueError(f"incoming window exceeds the {max_bytes}-byte limit")

    staged = staging_dir / "window.csv"
    digest = hashlib.sha256()
    written = 0
    with source.open("rb") as reader, staged.open("xb") as writer:
        while chunk := reader.read(_CHUNK_SIZE):
            written += len(chunk)
            if written > max_bytes:
                raise ValueError(f"incoming window exceeds the {max_bytes}-byte limit")
            digest.update(chunk)
            writer.write(chunk)
        writer.flush()
        os.fsync(writer.fileno())

    expected = digest.hexdigest()
    if written != initial_size or _sha256_file(source) != expected:
        raise RuntimeError("incoming window changed while being staged")
    return staged, expected


def _archive_path(archive_dir: Path, digest: str, original_name: str) -> Path:
    base = archive_dir / f"{digest[:16]}_{Path(original_name).name}"
    candidate = base
    suffix = 1
    while candidate.exists():
        candidate = base.with_name(f"{base.stem}_{suffix}{base.suffix}")
        suffix += 1
    return candidate


def _move_and_verify(source: Path, archive_dir: Path, digest: str) -> Path:
    """Archive a source only when the moved bytes still match the processed SHA-256."""
    destination = _archive_path(archive_dir, digest, source.name)
    shutil.move(str(source), str(destination))
    if _sha256_file(destination) != digest:
        try:
            shutil.move(str(destination), str(source))
        except OSError:
            LOGGER.error(
                "Changed monitoring input could not be returned to inbox file=%s",
                source.name,
            )
        raise RuntimeError("incoming window changed while being archived")
    return destination


def _monitor_arguments(
    *,
    model_name: str,
    model_version: str,
    reference_csv: Path,
    window_csv: Path,
    policy_json: Path | None,
    model_registry_dir: Path | None,
    max_rows: int,
    sqlite_path: Path | None,
    postgres: bool,
) -> list[str]:
    arguments = [
        "--model-name",
        model_name,
        "--model-version",
        model_version,
        "--reference-csv",
        str(reference_csv),
        "--window-csv",
        str(window_csv),
        "--max-rows",
        str(max_rows),
    ]
    if policy_json is not None:
        arguments.extend(["--policy-json", str(policy_json)])
    if model_registry_dir is not None:
        arguments.extend(["--model-registry-dir", str(model_registry_dir)])
    if postgres:
        arguments.append("--postgres")
    else:
        assert sqlite_path is not None
        arguments.extend(["--sqlite-path", str(sqlite_path)])
    return arguments


def _run_monitor(
    staged_window: Path,
    *,
    model_name: str,
    model_version: str,
    reference_csv: Path,
    policy_json: Path | None,
    model_registry_dir: Path | None,
    max_rows: int,
    sqlite_path: Path | None,
    postgres: bool,
) -> tuple[int, dict[str, Any]]:
    stdout = tempfile.SpooledTemporaryFile(mode="w+t", encoding="utf-8", max_size=64 * 1024)
    stderr = tempfile.SpooledTemporaryFile(mode="w+t", encoding="utf-8", max_size=64 * 1024)
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            exit_code = monitor_cli.main(
                _monitor_arguments(
                    model_name=model_name,
                    model_version=model_version,
                    reference_csv=reference_csv,
                    window_csv=staged_window,
                    policy_json=policy_json,
                    model_registry_dir=model_registry_dir,
                    max_rows=max_rows,
                    sqlite_path=sqlite_path,
                    postgres=postgres,
                )
            )
        stdout.seek(0)
        stderr.seek(0)
        try:
            result = json.load(stdout)
        except (json.JSONDecodeError, ValueError):
            result = {}
        if exit_code not in (0, 2) or result.get("status") != "stored":
            error_record: dict[str, Any] = {}
            try:
                error_record = json.load(stderr)
            except (json.JSONDecodeError, ValueError):
                pass
            return 1, {
                "error_type": error_record.get("error_type", "MonitoringFailed"),
            }
        return exit_code, result
    finally:
        stdout.close()
        stderr.close()


def process_inbox_once(
    *,
    inbox_dir: Path,
    archive_dir: Path,
    model_name: str,
    model_version: str,
    reference_csv: Path,
    policy_json: Path | None = None,
    model_registry_dir: Path | None = None,
    max_rows: int = 100_000,
    max_window_bytes: int = 100 * 1024 * 1024,
    max_files: int = 100,
    sqlite_path: Path | None = None,
    postgres: bool = False,
) -> dict[str, Any]:
    """Process a bounded set of immutable CSV windows from one inbox."""
    inbox = inbox_dir.expanduser().resolve()
    archive = archive_dir.expanduser().resolve()
    reference = reference_csv.expanduser().resolve()
    policy = policy_json.expanduser().resolve() if policy_json is not None else None
    registry_root = (
        model_registry_dir.expanduser().resolve()
        if model_registry_dir is not None
        else None
    )
    database = sqlite_path.expanduser().resolve() if sqlite_path is not None else None

    if not inbox.is_dir():
        raise ValueError("inbox directory must already exist")
    if inbox == archive:
        raise ValueError("archive directory must differ from inbox directory")
    if not reference.is_file():
        raise FileNotFoundError("reference CSV does not exist")
    if reference == inbox or inbox in reference.parents:
        raise ValueError("reference CSV must be outside the incoming inbox")
    if policy is not None and not policy.is_file():
        raise FileNotFoundError("policy JSON does not exist")
    if registry_root is not None and (
        registry_root == inbox
        or inbox in registry_root.parents
        or registry_root == archive
        or archive in registry_root.parents
    ):
        raise ValueError("model registry directory must be outside inbox and archive")
    if postgres == (database is not None):
        raise ValueError("select exactly one monitoring storage backend")
    if isinstance(max_rows, bool) or not 1 <= max_rows <= 1_000_000:
        raise ValueError("max_rows must be between 1 and 1000000")
    if (
        isinstance(max_window_bytes, bool)
        or not isinstance(max_window_bytes, int)
        or max_window_bytes < 1
    ):
        raise ValueError("max_window_bytes must be a positive integer")
    if isinstance(max_files, bool) or max_files < 1:
        raise ValueError("max_files must be positive")
    if not model_name.strip() or not model_version.strip():
        raise ValueError("model name and version must be non-empty")

    archive.mkdir(parents=True, exist_ok=True)
    manifest_path = archive / _MANIFEST_NAME
    manifest = _load_manifest(manifest_path)
    candidates = sorted(
        (
            path
            for path in inbox.iterdir()
            if path.suffix.casefold() == ".csv" and not path.name.startswith(".")
        ),
        key=lambda item: item.name.casefold(),
    )[:max_files]

    report: dict[str, Any] = {
        "scanned": len(candidates),
        "processed": 0,
        "duplicates": 0,
        "failed": 0,
        "alerts": 0,
        "archived": [],
    }
    for source in candidates:
        try:
            if source.is_symlink() or not source.is_file():
                raise ValueError("incoming window must be a regular non-symlink file")
            source_digest = _sha256_file(source)
            if source_digest in manifest["processed"]:
                destination = _move_and_verify(source, archive, source_digest)
                report["duplicates"] += 1
                report["archived"].append(destination.name)
                continue

            with tempfile.TemporaryDirectory(prefix=".monitor-stage-", dir=archive) as temp:
                staged, staged_digest = _stage_window(
                    source,
                    Path(temp),
                    max_bytes=max_window_bytes,
                )
                if staged_digest != source_digest:
                    raise RuntimeError("incoming window changed before monitoring")

                exit_code, result = _run_monitor(
                    staged,
                    model_name=model_name.strip(),
                    model_version=model_version.strip(),
                    reference_csv=reference,
                    policy_json=policy,
                    model_registry_dir=registry_root,
                    max_rows=max_rows,
                    sqlite_path=database,
                    postgres=postgres,
                )
                if exit_code not in (0, 2):
                    raise RuntimeError(str(result.get("error_type", "MonitoringFailed")))
                if _sha256_file(source) != staged_digest:
                    raise RuntimeError("incoming window changed during monitoring")

                record = {
                    "source_name": source.name,
                    "monitoring_id": result.get("monitoring_id"),
                    "model_name": model_name.strip(),
                    "model_version": model_version.strip(),
                    "model_artifact_sha256": result.get("model_artifact_sha256"),
                    "processed_at": datetime.now(timezone.utc).isoformat(),
                    "alerts": len(result.get("alerts", [])),
                }
                # Persist the hash ledger before moving the source. If archiving
                # fails, the next cycle can safely archive without re-inserting.
                manifest["processed"][staged_digest] = record
                _save_manifest(manifest_path, manifest)

            destination = _move_and_verify(source, archive, staged_digest)
            report["processed"] += 1
            report["alerts"] += int(record["alerts"])
            report["archived"].append(destination.name)
        except Exception as exc:  # noqa: BLE001 - keep failed input for operator review/retry
            report["failed"] += 1
            LOGGER.warning(
                "Model monitoring window was not archived file=%s error_type=%s",
                source.name,
                type(exc).__name__,
            )
    return report


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iot-integrity-model-monitor-daemon",
        description=(
            "Poll an inbox of window CSV files, persist monitoring snapshots, and archive "
            "successfully processed windows. Use --once for Cron/Task Scheduler."
        ),
    )
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument(
        "--model-registry-dir",
        type=Path,
        help="optional immutable model registry; when set, every window requires a verified model version",
    )
    parser.add_argument("--reference-csv", type=Path, required=True)
    parser.add_argument("--inbox-dir", type=Path, required=True)
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--policy-json", type=Path)
    parser.add_argument("--max-rows", type=int, default=100_000)
    parser.add_argument("--max-window-bytes", type=int, default=100 * 1024 * 1024)
    parser.add_argument("--max-files-per-cycle", type=int, default=100)
    parser.add_argument("--poll-seconds", type=int, default=30)
    parser.add_argument("--lock-path", type=Path)
    storage = parser.add_mutually_exclusive_group(required=True)
    storage.add_argument("--sqlite-path", type=Path)
    storage.add_argument("--postgres", action="store_true")
    parser.add_argument("--once", action="store_true")
    parser.add_argument(
        "--fail-on-alert",
        action="store_true",
        help="return exit code 2 after a cycle if one or more processed windows alert",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one inbox cycle or poll continuously until SIGINT/SIGTERM."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=os.getenv("IOT_MODEL_MONITOR_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    if args.poll_seconds < 1:
        parser.error("--poll-seconds must be positive")
    if args.max_files_per_cycle < 1:
        parser.error("--max-files-per-cycle must be positive")
    if not 1 <= args.max_rows <= 1_000_000:
        parser.error("--max-rows must be between 1 and 1000000")
    if args.max_window_bytes < 1:
        parser.error("--max-window-bytes must be positive")

    inbox = args.inbox_dir.expanduser().resolve()
    archive = args.archive_dir.expanduser().resolve()
    lock_path = (
        args.lock_path.expanduser().resolve()
        if args.lock_path is not None
        else inbox.parent / f".{inbox.name}.model-monitor.lock"
    )
    lock_path.parent.mkdir(parents=True, exist_ok=True)

    def cycle() -> dict[str, Any]:
        return process_inbox_once(
            inbox_dir=inbox,
            archive_dir=archive,
            model_name=args.model_name,
            model_version=args.model_version,
            reference_csv=args.reference_csv,
            policy_json=args.policy_json,
            model_registry_dir=args.model_registry_dir,
            max_rows=args.max_rows,
            max_window_bytes=args.max_window_bytes,
            max_files=args.max_files_per_cycle,
            sqlite_path=args.sqlite_path,
            postgres=args.postgres,
        )

    stop_event = threading.Event()
    previous_handlers: dict[int, Any] = {}

    def request_stop(signum: int, _frame: Any) -> None:
        LOGGER.info("Model monitoring daemon received signal=%s", signum)
        stop_event.set()

    try:
        with FileLock(str(lock_path)).acquire(timeout=0):
            if args.once:
                try:
                    report = cycle()
                except Exception as exc:  # noqa: BLE001 - avoid exposing paths or connection details
                    print(
                        json.dumps(
                            {"status": "error", "error_type": type(exc).__name__},
                            ensure_ascii=False,
                        ),
                        file=sys.stderr,
                    )
                    return 1
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
                if report["failed"]:
                    return 1
                if args.fail_on_alert and report["alerts"]:
                    return 2
                return 0

            for signum in (signal.SIGINT, signal.SIGTERM):
                previous_handlers[signum] = signal.getsignal(signum)
                signal.signal(signum, request_stop)
            LOGGER.info(
                "Model monitoring daemon started inbox=%s archive=%s poll_seconds=%s",
                inbox,
                archive,
                args.poll_seconds,
            )
            while not stop_event.is_set():
                try:
                    report = cycle()
                except Exception as exc:  # noqa: BLE001 - keep daemon alive for operator repair
                    LOGGER.error(
                        "Model monitoring cycle failed error_type=%s",
                        type(exc).__name__,
                    )
                    stop_event.wait(args.poll_seconds)
                    continue
                LOGGER.info(
                    "Model monitoring cycle scanned=%s processed=%s duplicates=%s failed=%s alerts=%s",
                    report["scanned"],
                    report["processed"],
                    report["duplicates"],
                    report["failed"],
                    report["alerts"],
                )
                stop_event.wait(args.poll_seconds)
            LOGGER.info("Model monitoring daemon stopped")
            return 0
    except Timeout:
        message = "Another model monitoring daemon holds the lock"
        LOGGER.error(message)
        print(
            json.dumps(
                {"status": "error", "error_type": "LockUnavailable", "message": message},
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)


if __name__ == "__main__":  # pragma: no cover - installed script entry point
    raise SystemExit(main())

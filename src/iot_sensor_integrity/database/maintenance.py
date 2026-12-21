"""Safe PostgreSQL custom-format backup, verification, and empty-target restore."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

_MANIFEST_SUFFIX = ".manifest.json"
_RESERVED_DATABASES = {"postgres", "template0", "template1"}


class PostgresMaintenanceError(RuntimeError):
    """Raised when a PostgreSQL backup or restore cannot be completed safely."""


def _url_details(database_url: str):
    try:
        from sqlalchemy.engine import make_url
    except ImportError as exc:  # pragma: no cover - optional database dependency
        raise PostgresMaintenanceError(
            "Install the 'database' extra to use PostgreSQL maintenance tools"
        ) from exc
    try:
        parsed = make_url(database_url)
    except Exception as exc:
        raise PostgresMaintenanceError("The PostgreSQL database URL is invalid") from exc
    if not parsed.drivername.startswith("postgresql"):
        raise PostgresMaintenanceError("Only PostgreSQL database URLs are supported")
    if not parsed.database:
        raise PostgresMaintenanceError("The PostgreSQL URL must include a database name")
    safe_url = parsed.set(drivername="postgresql", password=None).render_as_string(
        hide_password=False
    )
    return parsed, safe_url


def _escape_pgpass(value: str) -> str:
    return value.replace("\\", "\\\\").replace(":", "\\:")


@contextmanager
def _libpq_environment(parsed: Any) -> Iterator[dict[str, str]]:
    """Provide password authentication through a short-lived mode-0600 pgpass file."""
    environment = os.environ.copy()
    password = parsed.password
    if password is None:
        yield environment
        return

    with tempfile.TemporaryDirectory(prefix="iot-pgpass-") as directory:
        passfile = Path(directory) / "pgpass"
        host = parsed.host or "*"
        port = str(parsed.port or 5432)
        database = parsed.database or "*"
        username = parsed.username or "*"
        line = ":".join(
            _escape_pgpass(str(value))
            for value in (host, port, database, username, str(password))
        )
        descriptor = os.open(passfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(line + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except Exception:
            passfile.unlink(missing_ok=True)
            raise
        os.chmod(passfile, stat.S_IRUSR | stat.S_IWUSR)
        environment["PGPASSFILE"] = str(passfile)
        environment.setdefault("PGCONNECT_TIMEOUT", "10")
        yield environment


def _run_tool(
    name: str,
    arguments: list[str],
    environment: dict[str, str] | None = None,
) -> None:
    executable = shutil.which(name)
    if executable is None:
        raise PostgresMaintenanceError(
            f"{name} is not installed; install the PostgreSQL client utilities"
        )
    try:
        result = subprocess.run(
            [executable, *arguments],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=environment,
        )
    except OSError as exc:
        raise PostgresMaintenanceError(f"Unable to start {name}") from exc
    if result.returncode != 0:
        # Do not echo stderr or command arguments: connection strings and server
        # messages can contain deployment-specific or credential-bearing data.
        raise PostgresMaintenanceError(
            f"{name} failed with exit code {result.returncode}; inspect PostgreSQL logs"
        )


def _postgresql_tool_major_version(name: str) -> int:
    executable = shutil.which(name)
    if executable is None:
        raise PostgresMaintenanceError(
            f"{name} is not installed; install PostgreSQL client utilities"
        )
    try:
        result = subprocess.run(
            [executable, "--version"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise PostgresMaintenanceError(f"Unable to inspect {name} version") from exc
    match = re.search(r"\(PostgreSQL\)\s+(\d+)\.", result.stdout)
    if result.returncode != 0 or match is None:
        raise PostgresMaintenanceError(f"Unable to determine {name} major version")
    return int(match.group(1))


def _require_matching_client_version(database_url: str) -> int:
    """Require pg_dump and pg_restore major versions to match the server.

    This avoids client-generated SQL unsupported by an older PostgreSQL server
    and prevents starting a restore that would fail after partially applying DDL.
    """
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:  # pragma: no cover - optional database dependency
        raise PostgresMaintenanceError(
            "Install the 'database' extra to inspect the PostgreSQL server version"
        ) from exc

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            server_version_num = int(
                connection.execute(
                    text("SELECT current_setting('server_version_num')::integer")
                ).scalar_one()
            )
    except Exception as exc:  # noqa: BLE001 - don't leak server/URL details
        raise PostgresMaintenanceError(
            "Unable to determine PostgreSQL server version"
        ) from exc
    finally:
        engine.dispose()

    server_major = server_version_num // 10_000
    for tool in ("pg_dump", "pg_restore"):
        tool_major = _postgresql_tool_major_version(tool)
        if tool_major != server_major:
            raise PostgresMaintenanceError(
                f"{tool} major version {tool_major} must match PostgreSQL server "
                f"major version {server_major}; install postgresql-client-{server_major}"
            )
    return server_major


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_path(artifact: Path) -> Path:
    return Path(str(artifact) + _MANIFEST_SUFFIX)


def backup_postgres_database(
    database_url: str,
    destination: str | Path,
) -> Path:
    """Create and verify a non-overwriting PostgreSQL custom-format backup.

    The dump and JSON manifest are published atomically in the destination
    directory. Both files are created with owner-only permissions.
    """
    parsed, safe_url = _url_details(database_url)
    _require_matching_client_version(database_url)
    target = Path(destination).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    manifest = _manifest_path(target)
    if target.exists() or manifest.exists():
        raise PostgresMaintenanceError(
            "Backup destination or its manifest already exists; choose a new path"
        )

    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.",
        suffix=".partial",
        dir=target.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    os.chmod(temporary, stat.S_IRUSR | stat.S_IWUSR)
    manifest_temporary: Path | None = None
    published_backup = False
    try:
        with _libpq_environment(parsed) as environment:
            _run_tool(
                "pg_dump",
                [
                    "--format=custom",
                    "--no-owner",
                    "--no-acl",
                    "--file",
                    str(temporary),
                    "--dbname",
                    safe_url,
                ],
                environment,
            )
            if not temporary.is_file() or temporary.stat().st_size == 0:
                raise PostgresMaintenanceError("pg_dump produced an empty artifact")
            _run_tool("pg_restore", ["--list", str(temporary)], environment)

        size = temporary.stat().st_size
        checksum = _sha256(temporary)
        manifest_payload = {
            "format": "postgresql-custom",
            "artifact": target.name,
            "size_bytes": size,
            "sha256": checksum,
            "database_name": parsed.database,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        }
        descriptor, manifest_name = tempfile.mkstemp(
            prefix=f".{manifest.name}.",
            suffix=".partial",
            dir=target.parent,
        )
        manifest_temporary = Path(manifest_name)
        os.fchmod(descriptor, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(manifest_payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())

        # Hard-link publication is atomic and refuses to overwrite an existing
        # backup or manifest even if another process races this function.
        os.link(temporary, target)
        published_backup = True
        os.link(manifest_temporary, manifest)
        return manifest
    except FileExistsError as exc:
        if published_backup:
            target.unlink(missing_ok=True)
        raise PostgresMaintenanceError(
            "Backup destination was created by another process; no overwrite was made"
        ) from exc
    except Exception:
        if published_backup and not manifest.exists():
            target.unlink(missing_ok=True)
        raise
    finally:
        temporary.unlink(missing_ok=True)
        if manifest_temporary is not None:
            manifest_temporary.unlink(missing_ok=True)


def verify_postgres_backup(artifact: str | Path) -> dict[str, Any]:
    """Verify the manifest, exact size, SHA-256, and PostgreSQL archive index."""
    path = Path(artifact).expanduser().resolve()
    manifest = _manifest_path(path)
    if not path.is_file() or not manifest.is_file():
        raise PostgresMaintenanceError("Backup artifact or manifest is missing")
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise PostgresMaintenanceError("Backup manifest is unreadable or invalid") from exc
    if (
        not isinstance(payload, dict)
        or payload.get("format") != "postgresql-custom"
        or payload.get("artifact") != path.name
    ):
        raise PostgresMaintenanceError("Backup manifest does not describe this artifact")
    if payload.get("size_bytes") != path.stat().st_size:
        raise PostgresMaintenanceError("Backup size does not match the manifest")
    checksum = _sha256(path)
    if payload.get("sha256") != checksum:
        raise PostgresMaintenanceError("Backup SHA-256 does not match the manifest")
    _run_tool("pg_restore", ["--list", str(path)])
    return payload


def _assert_empty_target(database_url: str, expected_database: str) -> None:
    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:  # pragma: no cover - optional database dependency
        raise PostgresMaintenanceError(
            "Install the 'database' extra to restore PostgreSQL backups"
        ) from exc

    parsed, _safe_url = _url_details(database_url)
    if parsed.database != expected_database:
        raise PostgresMaintenanceError("Target database name does not match confirmation")
    if parsed.database.lower() in _RESERVED_DATABASES:
        raise PostgresMaintenanceError("Refusing to restore into a reserved PostgreSQL database")

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            current_database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()
            if current_database != expected_database:
                raise PostgresMaintenanceError(
                    "Connected database does not match the confirmed target"
                )
            has_user_objects = connection.execute(
                text(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_catalog.pg_class AS class
                        JOIN pg_catalog.pg_namespace AS namespace
                          ON namespace.oid = class.relnamespace
                        WHERE namespace.nspname NOT IN ('pg_catalog', 'information_schema')
                          AND left(namespace.nspname, 3) <> 'pg_'
                          AND class.relkind IN ('r', 'p', 'v', 'm', 'S', 'f')
                    )
                    """
                )
            ).scalar_one()
            has_extra_schema = connection.execute(
                text(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM pg_catalog.pg_namespace
                        WHERE nspname NOT IN ('pg_catalog', 'information_schema', 'public')
                          AND left(nspname, 3) <> 'pg_'
                    )
                    """
                )
            ).scalar_one()
            if has_user_objects or has_extra_schema:
                raise PostgresMaintenanceError(
                    "Restore target is not empty; create a fresh database and retry"
                )
    finally:
        engine.dispose()


def restore_postgres_database(
    artifact: str | Path,
    database_url: str,
    *,
    confirm_database: str,
) -> dict[str, Any]:
    """Restore a verified backup into an explicitly confirmed empty database.

    No --clean or --create flags are used. Existing tables are never dropped.
    If pg_restore fails mid-stream, the target may be partially populated and
    must be dropped/recreated by the operator before retrying.
    """
    if not confirm_database or not confirm_database.strip():
        raise PostgresMaintenanceError("confirm_database is required")
    parsed, safe_url = _url_details(database_url)
    _require_matching_client_version(database_url)
    metadata = verify_postgres_backup(artifact)
    if parsed.database != confirm_database:
        raise PostgresMaintenanceError(
            "confirm_database must exactly match the target database name"
        )
    _assert_empty_target(database_url, confirm_database)
    with _libpq_environment(parsed) as environment:
        try:
            _run_tool(
                "pg_restore",
                [
                    "--exit-on-error",
                    "--no-owner",
                    "--no-acl",
                    "--dbname",
                    safe_url,
                    str(Path(artifact).expanduser().resolve()),
                ],
                environment,
            )
        except PostgresMaintenanceError as exc:
            raise PostgresMaintenanceError(
                "pg_restore failed; the target may be partially restored. "
                "Drop and recreate the empty target before retrying."
            ) from exc
    return metadata


def _database_url_from_environment(variable: str) -> str:
    value = os.getenv(variable)
    if not value:
        raise PostgresMaintenanceError(
            f"Set {variable} in the environment; credentials are not accepted as CLI arguments"
        )
    return value


def main(argv: list[str] | None = None) -> int:
    """CLI entry point: backup, verify, or restore a PostgreSQL database."""
    parser = argparse.ArgumentParser(
        prog="iot-integrity-db",
        description="Safe PostgreSQL backup, verification and empty-target restore",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    backup = commands.add_parser("backup", help="create a custom-format backup")
    backup.add_argument("--destination", required=True)
    backup.add_argument("--database-url-env", default="IOT_POSTGRES_URL")

    verify = commands.add_parser("verify", help="verify backup manifest and archive")
    verify.add_argument("--artifact", required=True)

    restore = commands.add_parser("restore", help="restore only into a fresh empty database")
    restore.add_argument("--artifact", required=True)
    restore.add_argument("--database-url-env", default="IOT_POSTGRES_URL")
    restore.add_argument("--confirm-database", required=True)

    timescale = commands.add_parser(
        "enable-timescale",
        help="convert sensor measurements into a TimescaleDB hypertable (requires a verified backup)",
    )
    timescale.add_argument("--verified-backup", required=True)
    timescale.add_argument("--confirm-database", required=True)
    timescale.add_argument(
        "--database-url-env", default="IOT_POSTGRES_MIGRATION_URL"
    )
    timescale.add_argument("--chunk-interval", default="7 days")

    args = parser.parse_args(argv)
    try:
        if args.command == "backup":
            result = backup_postgres_database(
                _database_url_from_environment(args.database_url_env),
                args.destination,
            )
            print(str(result))
        elif args.command == "verify":
            result = verify_postgres_backup(args.artifact)
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        elif args.command == "restore":
            result = restore_postgres_database(
                args.artifact,
                _database_url_from_environment(args.database_url_env),
                confirm_database=args.confirm_database,
            )
            print(
                json.dumps(
                    {
                        "status": "restored",
                        "database_name": args.confirm_database,
                        "artifact_sha256": result["sha256"],
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            from .timescale import enable_sensor_measurements_hypertable

            result = enable_sensor_measurements_hypertable(
                _database_url_from_environment(args.database_url_env),
                confirm_database=args.confirm_database,
                verified_backup=args.verified_backup,
                chunk_interval=args.chunk_interval,
            )
            print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    except PostgresMaintenanceError as exc:
        print(f"PostgreSQL maintenance failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI invocation
    raise SystemExit(main())

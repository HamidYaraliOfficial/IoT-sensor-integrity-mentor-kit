"""PostgreSQL custom backup and restore integration tests (real pg_dump/pg_restore)."""
from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from iot_sensor_integrity.database import PostgresStore  # noqa: E402
from iot_sensor_integrity.database.maintenance import (  # noqa: E402
    PostgresMaintenanceError,
    backup_postgres_database,
    restore_postgres_database,
    verify_postgres_backup,
)


def _create_database(admin_url: str, name: str) -> None:
    engine = create_engine(admin_url)
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
    finally:
        engine.dispose()


def _drop_database(admin_url: str, name: str) -> None:
    engine = create_engine(admin_url)
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
            connection.execute(
                text(
                    """
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = :database_name AND pid <> pg_backend_pid()
                    """
                ),
                {"database_name": name},
            )
            connection.exec_driver_sql(f'DROP DATABASE IF EXISTS "{name}"')
    finally:
        engine.dispose()


def test_postgres_backup_verify_restore_is_non_destructive_and_checksummed(
    tmp_path: Path,
) -> None:
    database_url = os.environ.get("IOT_POSTGRES_URL")
    if not database_url:
        pytest.skip("IOT_POSTGRES_URL is not configured")

    source_name = f"iot_backup_source_{uuid.uuid4().hex[:16]}"
    target_name = f"iot_backup_restore_{uuid.uuid4().hex[:16]}"
    parsed = make_url(database_url)
    admin_url = parsed.set(database="postgres").render_as_string(hide_password=False)
    source_url = parsed.set(database=source_name).render_as_string(hide_password=False)
    target_url = parsed.set(database=target_name).render_as_string(hide_password=False)
    table_name = f"backup_probe_{uuid.uuid4().hex[:12]}"
    artifact = tmp_path / "postgres-backup.dump"

    _create_database(admin_url, source_name)
    _create_database(admin_url, target_name)
    source_engine = create_engine(source_url)
    target_engine = create_engine(target_url)
    source_store = PostgresStore(source_url)
    target_store = PostgresStore(target_url)
    try:
        source_store.initialize()
        assert source_store.health_check()["status"] == "ok"
        with pytest.raises(RuntimeError, match="schema is incomplete"):
            target_store.health_check()

        with source_engine.begin() as connection:
            connection.exec_driver_sql(
                f'CREATE TABLE "{table_name}" '
                "(id INTEGER PRIMARY KEY, evidence TEXT NOT NULL)"
            )
            connection.execute(
                text(f'INSERT INTO "{table_name}" (id, evidence) VALUES (:id, :evidence)'),
                [{"id": 1, "evidence": "original-row"}, {"id": 2, "evidence": "second-row"}],
            )

        manifest_path = backup_postgres_database(source_url, artifact)
        assert manifest_path.exists()
        assert artifact.exists()
        assert artifact.stat().st_size > 0
        assert artifact.stat().st_mode & 0o077 == 0
        assert manifest_path.stat().st_mode & 0o077 == 0

        manifest = verify_postgres_backup(artifact)
        assert manifest["database_name"] == source_name
        assert manifest["size_bytes"] == artifact.stat().st_size
        assert len(manifest["sha256"]) == 64

        # Backup must never overwrite an existing artifact or manifest.
        with pytest.raises(PostgresMaintenanceError, match="already exists"):
            backup_postgres_database(source_url, artifact)

        # Refuse a non-empty source database even when confirmation matches.
        with pytest.raises(PostgresMaintenanceError, match="not empty"):
            restore_postgres_database(
                artifact,
                source_url,
                confirm_database=source_name,
            )

        # A misspelled confirmation must not initiate any restore.
        with pytest.raises(PostgresMaintenanceError, match="exactly match"):
            restore_postgres_database(
                artifact,
                target_url,
                confirm_database=target_name + "_wrong",
            )

        restored_manifest = restore_postgres_database(
            artifact,
            target_url,
            confirm_database=target_name,
        )
        assert restored_manifest["sha256"] == manifest["sha256"]

        assert target_store.health_check()["status"] == "ok"
        with target_engine.connect() as connection:
            rows = connection.execute(
                text(f'SELECT id, evidence FROM "{table_name}" ORDER BY id')
            ).all()
        assert rows == [(1, "original-row"), (2, "second-row")]

        # A tampered artifact must fail verification before a future restore.
        with artifact.open("ab") as handle:
            handle.write(b"tamper")
        with pytest.raises(PostgresMaintenanceError, match="size does not match"):
            verify_postgres_backup(artifact)
    finally:
        source_store.close()
        target_store.close()
        source_engine.dispose()
        target_engine.dispose()
        _drop_database(admin_url, target_name)
        _drop_database(admin_url, source_name)

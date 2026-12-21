"""PostgreSQL 16 integration test for repeatable Alembic schema upgrades."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest

pytest.importorskip("alembic")
pytest.importorskip("psycopg")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect, make_url, text  # noqa: E402


def test_postgres_alembic_baseline_is_repeatable_in_an_isolated_schema() -> None:
    database_url = os.environ.get("IOT_POSTGRES_URL")
    if not database_url:
        pytest.skip("IOT_POSTGRES_URL is not configured")

    schema_name = f"alembic_test_{uuid.uuid4().hex}"
    base_engine = create_engine(database_url, pool_pre_ping=True)
    migration_engine = None
    try:
        with base_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema_name}"')

        scoped_url = make_url(database_url).update_query_dict(
            {"options": f"-csearch_path={schema_name}"}
        )
        migration_engine = create_engine(scoped_url, pool_pre_ping=True)
        repository_root = Path(__file__).resolve().parents[2]
        config = Config(str(repository_root / "alembic.ini"))
        # The test injects a connection with a schema-specific search_path;
        # env.py does not need to interpolate a password-bearing URL.
        with migration_engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
            command.upgrade(config, "head")
            config.attributes.pop("connection", None)

            tables = set(inspect(connection).get_table_names())
            assert "alembic_version" in tables
            assert "sensor_measurements" in tables
            assert "detection_results" in tables
            assert "model_monitoring_snapshots" in tables
            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            assert revision == "0001_schema_baseline"
    finally:
        if migration_engine is not None:
            migration_engine.dispose()
        with base_engine.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
        base_engine.dispose()

def test_postgres_alembic_uses_dedicated_migration_owner_url(monkeypatch) -> None:
    database_url = os.environ.get("IOT_POSTGRES_URL")
    if not database_url:
        pytest.skip("IOT_POSTGRES_URL is not configured")

    schema_name = f"alembic_owner_{uuid.uuid4().hex}"
    base_engine = create_engine(database_url, pool_pre_ping=True)
    migration_engine = None
    try:
        with base_engine.begin() as connection:
            connection.exec_driver_sql(f'CREATE SCHEMA "{schema_name}"')

        scoped_url = make_url(database_url).update_query_dict(
            {"options": f"-csearch_path={schema_name}"}
        )
        monkeypatch.setenv(
            "IOT_POSTGRES_MIGRATION_URL",
            scoped_url.render_as_string(hide_password=False),
        )
        repository_root = Path(__file__).resolve().parents[2]
        config = Config(str(repository_root / "alembic.ini"))

        # No injected connection: env.py must use the dedicated migration URL,
        # not alembic.ini's local SQLite fallback.
        command.upgrade(config, "head")

        migration_engine = create_engine(scoped_url, pool_pre_ping=True)
        with migration_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert "alembic_version" in tables
            assert "sensor_measurements" in tables
            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        assert revision == "0001_schema_baseline"
    finally:
        if migration_engine is not None:
            migration_engine.dispose()
        with base_engine.begin() as connection:
            connection.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
        base_engine.dispose()


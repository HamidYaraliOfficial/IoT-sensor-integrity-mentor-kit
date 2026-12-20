"""SQLite smoke tests for the versioned database schema baseline."""

from __future__ import annotations

import sqlite3

import pytest

pytest.importorskip("alembic")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect  # noqa: E402


def test_sqlite_alembic_baseline_is_repeatable_and_preserves_existing_data(tmp_path):
    repository_root = __import__("pathlib").Path(__file__).resolve().parents[1]
    database_path = tmp_path / "existing.sqlite3"
    database_url = f"sqlite:///{database_path.as_posix()}"

    # Simulate a database initialized by the pre-Alembic Store API.
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE preserved_user_data (id INTEGER PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.exec_driver_sql(
            "INSERT INTO preserved_user_data(id, value) VALUES (1, 'keep-me')"
        )
    engine.dispose()

    config = Config(str(repository_root / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(config, "head")
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert "alembic_version" in tables
        assert "sensor_measurements" in tables
        assert "model_monitoring_snapshots" in tables
        assert "preserved_user_data" in tables

        with engine.connect() as connection:
            preserved = connection.exec_driver_sql(
                "SELECT value FROM preserved_user_data WHERE id = 1"
            ).scalar_one()
            revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()
        assert preserved == "keep-me"
        assert revision == "0001_schema_baseline"
    finally:
        engine.dispose()

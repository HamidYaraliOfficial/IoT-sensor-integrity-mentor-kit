"""SQLite smoke tests for the versioned database schema baseline."""

from __future__ import annotations

import pytest

pytest.importorskip("alembic")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from sqlalchemy import create_engine, inspect  # noqa: E402


def test_sqlite_incremental_audit_index_migration_supports_upgrade_downgrade(tmp_path):
    repository_root = __import__("pathlib").Path(__file__).resolve().parents[1]
    database_path = tmp_path / "incremental.sqlite3"
    database_url = f"sqlite:///{database_path.as_posix()}"
    config = Config(str(repository_root / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(config, "0001_schema_baseline")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql("DROP INDEX IF EXISTS idx_system_logs_event_time")
        assert "idx_system_logs_event_time" not in {
            index["name"] for index in inspect(engine).get_indexes("system_logs")
        }

        command.upgrade(config, "head")
        indexes_after_upgrade = {
            index["name"] for index in inspect(engine).get_indexes("system_logs")
        }
        assert "idx_system_logs_event_time" in indexes_after_upgrade

        command.downgrade(config, "0002_audit_event_time_idx")
        indexes_after_downgrade = {
            index["name"] for index in inspect(engine).get_indexes("system_logs")
        }
        assert "idx_system_logs_event_time" in indexes_after_downgrade
        assert "online_monitor_states" not in inspect(engine).get_table_names()
        assert "online_stream_states" not in inspect(engine).get_table_names()
        assert "online_stream_events" not in inspect(engine).get_table_names()
        assert "online_event_outbox" not in inspect(engine).get_table_names()
        assert "trust_calibration_monitoring_snapshots" not in inspect(engine).get_table_names()

        command.upgrade(config, "head")
        indexes_after_reupgrade = {
            index["name"] for index in inspect(engine).get_indexes("system_logs")
        }
        assert "idx_system_logs_event_time" in indexes_after_reupgrade
        assert "online_monitor_states" in inspect(engine).get_table_names()
        assert "online_stream_states" in inspect(engine).get_table_names()
        assert "online_stream_events" in inspect(engine).get_table_names()
        assert "online_event_outbox" in inspect(engine).get_table_names()
        assert "trust_calibration_monitoring_snapshots" in inspect(engine).get_table_names()
    finally:
        engine.dispose()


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
        connection.exec_driver_sql(
            """
            CREATE TABLE model_monitoring_snapshots (
                monitoring_id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_name TEXT NOT NULL,
                model_version TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                sample_count INTEGER NOT NULL,
                anomaly_rate REAL NOT NULL,
                latency_p50_ms REAL NOT NULL,
                latency_p95_ms REAL NOT NULL,
                missing_rates_json TEXT NOT NULL,
                psi_by_feature_json TEXT NOT NULL,
                alerts_json TEXT NOT NULL,
                labelled_metrics_json TEXT,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO model_monitoring_snapshots
            (model_name, model_version, observed_at, sample_count, anomaly_rate,
             latency_p50_ms, latency_p95_ms, missing_rates_json, psi_by_feature_json,
             alerts_json, labelled_metrics_json, created_at)
            VALUES ('legacy-model', 'v1', '2026-12-22T10:00:00+00:00', 10, 0.1,
                    2.0, 3.0, '{}', '{}', '[]', NULL, '2026-12-22T10:01:00+00:00')
            """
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
        monitoring_columns = {
            column["name"] for column in inspector.get_columns("model_monitoring_snapshots")
        }
        assert "model_artifact_sha256" in monitoring_columns
        assert "online_monitor_states" in tables
        assert "trust_calibration_monitoring_snapshots" in tables
        assert "idx_system_logs_event_time" in {
            index["name"] for index in inspector.get_indexes("system_logs")
        }
        assert "preserved_user_data" in tables

        with engine.connect() as connection:
            preserved = connection.exec_driver_sql(
                "SELECT value FROM preserved_user_data WHERE id = 1"
            ).scalar_one()
            revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()
            legacy_digest = connection.exec_driver_sql(
                "SELECT model_artifact_sha256 FROM model_monitoring_snapshots "
                "WHERE model_name = 'legacy-model' AND model_version = 'v1'"
            ).scalar_one()
        assert preserved == "keep-me"
        assert legacy_digest is None
        assert revision == "0007_trust_calibration_monitoring"

        command.downgrade(config, "0005_online_event_outbox")
        assert "trust_calibration_monitoring_snapshots" not in inspect(engine).get_table_names()
        assert "model_artifact_sha256" not in {
            column["name"] for column in inspect(engine).get_columns("model_monitoring_snapshots")
        }
        command.upgrade(config, "head")
        assert "model_artifact_sha256" in {
            column["name"] for column in inspect(engine).get_columns("model_monitoring_snapshots")
        }
        assert "trust_calibration_monitoring_snapshots" in inspect(engine).get_table_names()
    finally:
        engine.dispose()

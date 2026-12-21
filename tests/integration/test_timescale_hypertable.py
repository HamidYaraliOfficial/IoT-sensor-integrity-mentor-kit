"""Real TimescaleDB 2.32.1 / PostgreSQL 16 hypertable acceptance tests."""
from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from iot_sensor_integrity.database import PostgresStore  # noqa: E402
from iot_sensor_integrity.database.maintenance import (  # noqa: E402
    PostgresMaintenanceError,
    backup_postgres_database,
)
from iot_sensor_integrity.database.timescale import (  # noqa: E402
    enable_sensor_measurements_hypertable,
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
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = :db AND pid <> pg_backend_pid()"
                ),
                {"db": name},
            )
            connection.exec_driver_sql(f'DROP DATABASE IF EXISTS "{name}"')
    finally:
        engine.dispose()


def _measurement_frame(sensor_id: str, device_id: str, base: datetime) -> pd.DataFrame:
    rows = []
    for index in range(2):
        event_time = base + timedelta(days=index * 2)
        rows.append(
            {
                "timestamp": event_time,
                "received_at": event_time + timedelta(seconds=1),
                "event_time": event_time,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "unit": "degC",
                "value": 20.0 + index,
                "sequence_number": index + 1,
                "source_record_id": f"{sensor_id}:{index + 1}",
                "scenario_id": f"scenario-{device_id}",
                "label": 0,
            }
        )
    return pd.DataFrame(rows)


def test_timescale_conversion_preserves_data_and_accepts_future_store_inserts(
    tmp_path: Path,
) -> None:
    database_url = os.environ.get("IOT_TIMESCALE_URL")
    if not database_url:
        pytest.skip("IOT_TIMESCALE_URL is not configured")

    database_name = f"iot_timescale_{uuid.uuid4().hex[:16]}"
    parsed = make_url(database_url)
    admin_url = parsed.set(database="postgres").render_as_string(hide_password=False)
    test_url = parsed.set(database=database_name).render_as_string(hide_password=False)
    artifact = tmp_path / "timescale-before-conversion.dump"
    store = None
    engine = None

    _create_database(admin_url, database_name)
    try:
        engine = create_engine(test_url, pool_pre_ping=True)
        with engine.begin() as connection:
            connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS timescaledb")

        store = PostgresStore(test_url)
        store.initialize()
        first_batch = _measurement_frame(
            f"sensor-{uuid.uuid4().hex}",
            f"device-{uuid.uuid4().hex}",
            datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        assert store.store_dataframe(first_batch) == 2
        assert store.measurement_count() == 2

        backup_manifest = backup_postgres_database(test_url, artifact)
        assert backup_manifest.is_file()

        with pytest.raises(PostgresMaintenanceError, match="exactly match"):
            enable_sensor_measurements_hypertable(
                test_url,
                confirm_database=f"{database_name}-wrong",
                verified_backup=artifact,
            )

        result = enable_sensor_measurements_hypertable(
            test_url,
            confirm_database=database_name,
            verified_backup=artifact,
            chunk_interval="1 day",
        )
        assert result["status"] == "enabled"
        assert result["timescale_version"] >= "2.32.1"
        assert result["primary_key"] == ["measurement_id", "event_time"]
        assert result["chunk_interval"] == "1 day"
        repeated = enable_sensor_measurements_hypertable(
            test_url,
            confirm_database=database_name,
            verified_backup=artifact,
            chunk_interval="1 day",
        )
        assert repeated["status"] == "already_enabled"

        with engine.connect() as connection:
            hypertable = connection.execute(
                text(
                    """
                    SELECT hypertable_name
                    FROM timescaledb_information.hypertables
                    WHERE hypertable_schema = 'public'
                      AND hypertable_name = 'sensor_measurements'
                    """
                )
            ).scalar_one()
            pk_columns = connection.execute(
                text(
                    """
                    SELECT array_agg(att.attname ORDER BY key.ordinality)
                    FROM pg_catalog.pg_constraint AS con
                    JOIN unnest(con.conkey) WITH ORDINALITY
                      AS key(attnum, ordinality) ON TRUE
                    JOIN pg_catalog.pg_attribute AS att
                      ON att.attrelid = con.conrelid AND att.attnum = key.attnum
                    WHERE con.conrelid = 'public.sensor_measurements'::regclass
                      AND con.contype = 'p'
                    GROUP BY con.conname
                    """
                )
            ).scalar_one()
            preserved_rows = connection.execute(
                text("SELECT COUNT(*) FROM public.sensor_measurements")
            ).scalar_one()
        assert hypertable == "sensor_measurements"
        assert list(pk_columns) == ["measurement_id", "event_time"]
        assert preserved_rows == 2

        # The existing PostgresStore contract must continue to work after conversion.
        second_batch = _measurement_frame(
            str(first_batch["sensor_id"].iloc[0]),
            str(first_batch["device_id"].iloc[0]),
            datetime(2026, 1, 10, tzinfo=timezone.utc),
        )
        second_batch["sequence_number"] += 10
        second_batch["source_record_id"] = [
            f"{value}:after" for value in second_batch["source_record_id"]
        ]
        assert store.store_dataframe(second_batch) == 2
        assert store.measurement_count() == 4

        with engine.connect() as connection:
            chunks = connection.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM timescaledb_information.chunks
                    WHERE hypertable_schema = 'public'
                      AND hypertable_name = 'sensor_measurements'
                    """
                )
            ).scalar_one()
        assert chunks >= 2
    finally:
        if store is not None:
            store.close()
        if engine is not None:
            engine.dispose()
        _drop_database(admin_url, database_name)


def test_timescale_conversion_refuses_inbound_foreign_keys(tmp_path: Path) -> None:
    database_url = os.environ.get("IOT_TIMESCALE_URL")
    if not database_url:
        pytest.skip("IOT_TIMESCALE_URL is not configured")

    database_name = f"iot_timescale_fk_{uuid.uuid4().hex[:16]}"
    parsed = make_url(database_url)
    admin_url = parsed.set(database="postgres").render_as_string(hide_password=False)
    test_url = parsed.set(database=database_name).render_as_string(hide_password=False)
    artifact = tmp_path / "timescale-fk.dump"
    engine = None

    _create_database(admin_url, database_name)
    try:
        engine = create_engine(test_url, pool_pre_ping=True)
        with engine.begin() as connection:
            connection.exec_driver_sql("CREATE EXTENSION IF NOT EXISTS timescaledb")
        store = PostgresStore(test_url)
        try:
            store.initialize()
        finally:
            store.close()

        with engine.begin() as connection:
            connection.exec_driver_sql(
                """
                CREATE TABLE measurement_reference (
                    reference_id BIGSERIAL PRIMARY KEY,
                    measurement_id BIGINT NOT NULL
                        REFERENCES public.sensor_measurements(measurement_id)
                )
                """
            )

        backup_postgres_database(test_url, artifact)
        with pytest.raises(PostgresMaintenanceError, match="Inbound foreign keys"):
            enable_sensor_measurements_hypertable(
                test_url,
                confirm_database=database_name,
                verified_backup=artifact,
            )

        with engine.connect() as connection:
            pk = connection.execute(
                text(
                    """
                    SELECT array_agg(att.attname ORDER BY key.ordinality)
                    FROM pg_catalog.pg_constraint AS con
                    JOIN unnest(con.conkey) WITH ORDINALITY
                      AS key(attnum, ordinality) ON TRUE
                    JOIN pg_catalog.pg_attribute AS att
                      ON att.attrelid = con.conrelid AND att.attnum = key.attnum
                    WHERE con.conrelid = 'public.sensor_measurements'::regclass
                      AND con.contype = 'p'
                    GROUP BY con.conname
                    """
                )
            ).scalar_one()
            assert list(pk) == ["measurement_id"]
    finally:
        if engine is not None:
            engine.dispose()
        _drop_database(admin_url, database_name)

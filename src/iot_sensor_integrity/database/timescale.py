"""Opt-in TimescaleDB conversion for PostgreSQL sensor measurements."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .maintenance import (
    PostgresMaintenanceError,
    _url_details,
    verify_postgres_backup,
)

_MIN_TIMESCALE_VERSION = (2, 32, 1)
_DEFAULT_CHUNK_INTERVAL = "7 days"


def _version_tuple(value: str) -> tuple[int, int, int]:
    match = re.match(r"^\s*(\d+)\.(\d+)\.(\d+)", value)
    if match is None:
        raise PostgresMaintenanceError("Unable to parse TimescaleDB extension version")
    return tuple(int(part) for part in match.groups())


def _normalize_chunk_interval(value: str) -> str:
    """Accept a bounded, simple time interval suitable for a chunk duration."""
    match = re.fullmatch(r"\s*(\d{1,3})\s+(hour|hours|day|days)\s*", value or "")
    if match is None:
        raise PostgresMaintenanceError(
            "chunk_interval must be a positive number of hours or days"
        )
    amount = int(match.group(1))
    unit = match.group(2)
    if amount < 1:
        raise PostgresMaintenanceError("chunk_interval must be positive")
    max_amount = 24 * 30 if unit.startswith("hour") else 365
    if amount > max_amount:
        raise PostgresMaintenanceError(
            f"chunk_interval exceeds the supported maximum ({max_amount} {unit})"
        )
    singular = unit.rstrip("s")
    return f"{amount} {singular if amount == 1 else singular + 's'}"


def enable_sensor_measurements_hypertable(
    database_url: str,
    *,
    confirm_database: str,
    verified_backup: str | Path,
    chunk_interval: str = _DEFAULT_CHUNK_INTERVAL,
) -> dict[str, Any]:
    """Convert sensor_measurements into a TimescaleDB hypertable safely.

    This operation is deliberately separate from Alembic's portable migration
    chain and from API startup. It requires a verified PostgreSQL custom backup
    for this exact database, a pre-installed TimescaleDB extension >= 2.32.1,
    an explicit database-name confirmation, and no inbound foreign keys to
    sensor_measurements.

    The existing BIGSERIAL measurement_id sequence is retained. The primary
    key becomes (measurement_id, event_time), which is required because
    event_time is the hypertable partitioning column. There are currently no
    inbound foreign keys referencing measurement_id in this repository.
    """
    if not isinstance(confirm_database, str) or not confirm_database.strip():
        raise PostgresMaintenanceError("confirm_database is required")

    parsed, _safe_url = _url_details(database_url)
    if parsed.database != confirm_database:
        raise PostgresMaintenanceError(
            "confirm_database must exactly match the target database name"
        )
    if parsed.database.lower() in {"postgres", "template0", "template1"}:
        raise PostgresMaintenanceError(
            "Refusing to convert a reserved PostgreSQL database"
        )

    normalized_interval = _normalize_chunk_interval(chunk_interval)
    backup_metadata = verify_postgres_backup(verified_backup)
    if backup_metadata.get("database_name") != parsed.database:
        raise PostgresMaintenanceError(
            "Verified backup must belong to the exact target database"
        )

    try:
        from sqlalchemy import create_engine, text
    except ImportError as exc:  # pragma: no cover - optional database dependency
        raise PostgresMaintenanceError(
            "Install the 'database' extra to use TimescaleDB maintenance"
        ) from exc

    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            server_version_num = int(
                connection.execute(
                    text("SELECT current_setting('server_version_num')::integer")
                ).scalar_one()
            )
            extension_version = connection.execute(
                text(
                    "SELECT extversion FROM pg_catalog.pg_extension "
                    "WHERE extname = 'timescaledb'"
                )
            ).scalar_one_or_none()
            if extension_version is None:
                raise PostgresMaintenanceError(
                    "TimescaleDB extension is not installed in this database; "
                    "a DBA must install and preload a compatible extension first"
                )
            if _version_tuple(str(extension_version)) < _MIN_TIMESCALE_VERSION:
                raise PostgresMaintenanceError(
                    "TimescaleDB 2.32.1 or newer is required for supported "
                    "PostgreSQL 16.16 deployments"
                )

            server_major = server_version_num // 10_000
            if server_major < 16:
                raise PostgresMaintenanceError(
                    "TimescaleDB hypertable conversion in this project requires PostgreSQL 16+"
                )

            hypertable = connection.execute(
                text(
                    """
                    SELECT hypertable_name
                    FROM timescaledb_information.hypertables
                    WHERE hypertable_schema = 'public'
                      AND hypertable_name = 'sensor_measurements'
                    """
                )
            ).scalar_one_or_none()
            if hypertable is not None:
                return {
                    "status": "already_enabled",
                    "database_name": parsed.database,
                    "postgres_major": server_major,
                    "timescale_version": str(extension_version),
                    "hypertable": "public.sensor_measurements",
                    "chunk_interval": normalized_interval,
                    "backup_sha256": backup_metadata["sha256"],
                }

            relation_exists = connection.execute(
                text("SELECT to_regclass('public.sensor_measurements') IS NOT NULL")
            ).scalar_one()
            if not relation_exists:
                raise PostgresMaintenanceError(
                    "public.sensor_measurements does not exist; run Alembic migrations first"
                )

            inbound_foreign_keys = connection.execute(
                text(
                    """
                    SELECT con.conname, con.conrelid::regclass::text AS referencing_table
                    FROM pg_catalog.pg_constraint AS con
                    WHERE con.contype = 'f'
                      AND con.confrelid = 'public.sensor_measurements'::regclass
                    ORDER BY con.conname
                    """
                )
            ).mappings().all()
            if inbound_foreign_keys:
                names = ", ".join(
                    f"{row['referencing_table']}.{row['conname']}"
                    for row in inbound_foreign_keys
                )
                raise PostgresMaintenanceError(
                    "Inbound foreign keys reference sensor_measurements; "
                    f"conversion is refused: {names}"
                )

            primary_key = connection.execute(
                text(
                    """
                    SELECT
                        con.conname,
                        array_agg(att.attname ORDER BY key.ordinality) AS columns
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
            ).mappings().one_or_none()
            if primary_key is None:
                raise PostgresMaintenanceError(
                    "sensor_measurements must have a primary key before conversion"
                )

            pk_columns = list(primary_key["columns"])
            if pk_columns == ["measurement_id", "event_time"]:
                pass
            elif pk_columns != ["measurement_id"]:
                raise PostgresMaintenanceError(
                    "Unexpected sensor_measurements primary key; expected "
                    "measurement_id or (measurement_id, event_time)"
                )

            # Lock referenced tables before changing a table with outbound FKs.
            # Keep the operation inside one transaction so a failed conversion
            # restores the original primary key.
            connection.exec_driver_sql(
                "LOCK TABLE public.sensors, public.scenarios "
                "IN SHARE ROW EXCLUSIVE MODE"
            )

            preparer = connection.dialect.identifier_preparer
            constraint_name = preparer.quote(str(primary_key["conname"]))
            if pk_columns == ["measurement_id"]:
                connection.exec_driver_sql(
                    "ALTER TABLE public.sensor_measurements "
                    f"DROP CONSTRAINT {constraint_name}"
                )
                connection.exec_driver_sql(
                    "ALTER TABLE public.sensor_measurements "
                    "ADD CONSTRAINT sensor_measurements_pkey "
                    "PRIMARY KEY (measurement_id, event_time)"
                )

            connection.execute(
                text(
                    """
                    SELECT create_hypertable(
                        'public.sensor_measurements',
                        by_range('event_time', CAST(:chunk_interval AS INTERVAL)),
                        migrate_data => TRUE,
                        if_not_exists => TRUE
                    )
                    """
                ),
                {"chunk_interval": normalized_interval},
            )

            verified = connection.execute(
                text(
                    """
                    SELECT hypertable_name
                    FROM timescaledb_information.hypertables
                    WHERE hypertable_schema = 'public'
                      AND hypertable_name = 'sensor_measurements'
                    """
                )
            ).scalar_one_or_none()
            if verified != "sensor_measurements":
                raise PostgresMaintenanceError(
                    "TimescaleDB did not register sensor_measurements as a hypertable"
                )

            resulting_pk = connection.execute(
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
            ).scalar_one_or_none()
            if list(resulting_pk or []) != ["measurement_id", "event_time"]:
                raise PostgresMaintenanceError(
                    "Hypertable primary key does not include the partitioning column"
                )

        return {
            "status": "enabled",
            "database_name": parsed.database,
            "postgres_major": server_major,
            "timescale_version": str(extension_version),
            "hypertable": "public.sensor_measurements",
            "partition_column": "event_time",
            "primary_key": ["measurement_id", "event_time"],
            "chunk_interval": normalized_interval,
            "backup_sha256": backup_metadata["sha256"],
        }
    except PostgresMaintenanceError:
        raise
    except Exception as exc:  # noqa: BLE001 - prevent leaking connection/SQL details
        raise PostgresMaintenanceError(
            "TimescaleDB conversion failed; the transaction was rolled back. "
            "Inspect PostgreSQL logs before retrying."
        ) from exc
    finally:
        engine.dispose()

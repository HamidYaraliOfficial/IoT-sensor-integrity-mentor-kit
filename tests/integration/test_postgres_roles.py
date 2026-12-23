"""Real PostgreSQL least-privilege acceptance for the owner/runtime roles."""
from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.exc import ProgrammingError  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from iot_sensor_integrity.database import PostgresStore  # noqa: E402
from iot_sensor_integrity.security.audit import SecurityAuditEvent  # noqa: E402


def _run_role_bootstrap(database_url: str, script_path: Path) -> None:
    executable = shutil.which("psql")
    if executable is None:
        pytest.fail("psql is required for PostgreSQL role bootstrap integration tests")

    parsed = make_url(database_url)
    arguments = [
        executable,
        "--no-psqlrc",
        "--set",
        "ON_ERROR_STOP=1",
        "--host",
        parsed.host or "localhost",
        "--port",
        str(parsed.port or 5432),
        "--username",
        parsed.username or "postgres",
        "--dbname",
        parsed.database or "postgres",
        "--file",
        str(script_path),
    ]
    environment = os.environ.copy()
    if parsed.password is not None:
        # The CI value is test-only. It is not placed in process arguments.
        environment["PGPASSWORD"] = str(parsed.password)
    result = subprocess.run(
        arguments,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
        env=environment,
    )
    assert result.returncode == 0, (
        "PostgreSQL role bootstrap SQL failed; inspect PostgreSQL client output"
    )


def test_postgres_runtime_role_has_dml_only_permissions(monkeypatch) -> None:
    database_url = os.environ.get("IOT_POSTGRES_URL")
    if not database_url:
        pytest.skip("IOT_POSTGRES_URL is not configured")

    admin_engine = create_engine(database_url, pool_pre_ping=True)
    schema_store = PostgresStore(database_url)
    runtime_store = None
    runtime_engine = None
    probe_table = f"runtime_default_privilege_{uuid.uuid4().hex[:12]}"
    device_id = f"role-device-{uuid.uuid4().hex}"
    sensor_id = f"role-sensor-{uuid.uuid4().hex}"
    try:
        # Prepare the versioned schema using the CI administrator account.
        schema_store.initialize()
        script_path = (
            Path(__file__).resolve().parents[2]
            / "src"
            / "iot_sensor_integrity"
            / "database"
            / "postgresql_roles.sql"
        )
        _run_role_bootstrap(database_url, script_path)

        runtime_password = "runtime-role-test-password"
        with admin_engine.begin() as connection:
            connection.exec_driver_sql(
                "ALTER ROLE iot_integrity_app PASSWORD 'runtime-role-test-password'"
            )
            connection.exec_driver_sql(
                "ALTER ROLE iot_integrity_owner PASSWORD 'owner-role-test-password'"
            )
            owner = connection.execute(
                text(
                    "SELECT tableowner FROM pg_catalog.pg_tables "
                    "WHERE schemaname = 'public' AND tablename = 'sensors'"
                )
            ).scalar_one()
            privileges = connection.execute(
                text(
                    """
                    SELECT
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.sensor_measurements',
                            'INSERT'
                        ) AS can_insert_measurement,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.sensor_measurements',
                            'SELECT'
                        ) AS can_read_measurement,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.sensor_measurements',
                            'UPDATE'
                        ) AS can_update_measurement,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.sensor_measurements',
                            'DELETE'
                        ) AS can_delete_measurement,
                        has_schema_privilege(
                            'iot_integrity_app',
                            'public',
                            'CREATE'
                        ) AS can_create_objects,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.devices',
                            'device_id',
                            'SELECT'
                        ) AS can_read_device_key,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.scenarios',
                            'scenario_id',
                            'SELECT'
                        ) AS can_read_scenario_key,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.attack_events',
                            'attack_event_id',
                            'SELECT'
                        ) AS can_read_event_key,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.system_logs',
                            'log_id',
                            'SELECT'
                        ) AS can_read_audit_id,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_monitor_states',
                            'SELECT'
                        ) AS can_read_online_state,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_monitor_states',
                            'INSERT'
                        ) AS can_insert_online_state,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_monitor_states',
                            'revision',
                            'UPDATE'
                        ) AS can_update_online_revision,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_monitor_states',
                            'monitor_id',
                            'UPDATE'
                        ) AS can_update_online_identity,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_stream_states',
                            'SELECT'
                        ) AS can_read_online_stream_state,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_stream_states',
                            'INSERT'
                        ) AS can_insert_online_stream_state,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_stream_states',
                            'revision',
                            'UPDATE'
                        ) AS can_update_online_stream_revision,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_stream_states',
                            'stream_id',
                            'UPDATE'
                        ) AS can_update_online_stream_identity,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_stream_events',
                            'SELECT'
                        ) AS can_read_online_stream_events,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_stream_events',
                            'INSERT'
                        ) AS can_insert_online_stream_events,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_stream_events',
                            'UPDATE'
                        ) AS can_update_online_stream_events,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_event_outbox',
                            'SELECT'
                        ) AS can_read_outbox,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_event_outbox',
                            'INSERT'
                        ) AS can_insert_outbox,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_event_outbox',
                            'status',
                            'UPDATE'
                        ) AS can_update_outbox_status,
                        has_column_privilege(
                            'iot_integrity_app',
                            'public.online_event_outbox',
                            'event_json',
                            'UPDATE'
                        ) AS can_update_outbox_payload,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.online_event_outbox',
                            'DELETE'
                        ) AS can_delete_outbox,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.trust_calibration_monitoring_snapshots',
                            'SELECT'
                        ) AS can_read_trust_calibration,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.trust_calibration_monitoring_snapshots',
                            'INSERT'
                        ) AS can_insert_trust_calibration,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.trust_calibration_monitoring_snapshots',
                            'UPDATE'
                        ) AS can_update_trust_calibration,
                        has_table_privilege(
                            'iot_integrity_app',
                            'public.trust_calibration_monitoring_snapshots',
                            'DELETE'
                        ) AS can_delete_trust_calibration
                    """
                )
            ).mappings().one()
            assert owner == "iot_integrity_owner"
            assert privileges["can_insert_measurement"] is True
            assert privileges["can_read_measurement"] is True
            assert privileges["can_update_measurement"] is False
            assert privileges["can_delete_measurement"] is False
            assert privileges["can_create_objects"] is False
            assert privileges["can_read_device_key"] is True
            assert privileges["can_read_scenario_key"] is True
            assert privileges["can_read_event_key"] is True
            assert privileges["can_read_audit_id"] is True
            assert privileges["can_read_online_state"] is True
            assert privileges["can_insert_online_state"] is True
            assert privileges["can_update_online_revision"] is True
            assert privileges["can_update_online_identity"] is False
            assert privileges["can_read_online_stream_state"] is True
            assert privileges["can_insert_online_stream_state"] is True
            assert privileges["can_update_online_stream_revision"] is True
            assert privileges["can_update_online_stream_identity"] is False
            assert privileges["can_read_online_stream_events"] is True
            assert privileges["can_insert_online_stream_events"] is True
            assert privileges["can_update_online_stream_events"] is False
            assert privileges["can_read_outbox"] is True
            assert privileges["can_insert_outbox"] is True
            assert privileges["can_update_outbox_status"] is True
            assert privileges["can_update_outbox_payload"] is False
            assert privileges["can_delete_outbox"] is False
            assert privileges["can_read_trust_calibration"] is True
            assert privileges["can_insert_trust_calibration"] is True
            assert privileges["can_update_trust_calibration"] is False
            assert privileges["can_delete_trust_calibration"] is False
            assert privileges["can_read_measurement"] is True

            # Objects created later by the owner inherit runtime SELECT/INSERT.
            connection.exec_driver_sql("SET ROLE iot_integrity_owner")
            connection.exec_driver_sql(
                f'CREATE TABLE public."{probe_table}" '
                "(id BIGSERIAL PRIMARY KEY, evidence TEXT NOT NULL)"
            )
            connection.exec_driver_sql("RESET ROLE")
            sequence_name = f"{probe_table}_id_seq"
            default_privileges = connection.execute(
                text(
                    """
                    SELECT
                        has_table_privilege(
                            'iot_integrity_app',
                            :table_name,
                            'INSERT'
                        ) AS can_insert,
                        has_table_privilege(
                            'iot_integrity_app',
                            :table_name,
                            'SELECT'
                        ) AS can_select,
                        has_sequence_privilege(
                            'iot_integrity_app',
                            :sequence_name,
                            'USAGE'
                        ) AS can_use_sequence
                    """
                ),
                {
                    "table_name": f"public.{probe_table}",
                    "sequence_name": f"public.{sequence_name}",
                },
            ).mappings().one()
            assert default_privileges["can_insert"] is True
            assert default_privileges["can_select"] is False
            assert default_privileges["can_use_sequence"] is True

        # Run Alembic in a fresh database through the dedicated owner URL.
        parsed_admin = make_url(database_url)
        admin_database_url = parsed_admin.set(database="postgres").render_as_string(
            hide_password=False
        )
        migration_database = f"owner_migration_{uuid.uuid4().hex[:16]}"
        migration_admin_engine = create_engine(admin_database_url)
        migration_owner_engine = None
        try:
            with migration_admin_engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                connection.exec_driver_sql(
                    f'CREATE DATABASE "{migration_database}"'
                )

            migration_database_url = parsed_admin.set(
                database=migration_database
            ).render_as_string(hide_password=False)
            migration_database_admin = create_engine(migration_database_url)
            try:
                with migration_database_admin.begin() as connection:
                    connection.exec_driver_sql(
                        "GRANT USAGE, CREATE ON SCHEMA public TO iot_integrity_owner"
                    )
            finally:
                migration_database_admin.dispose()

            owner_url = parsed_admin.set(
                database=migration_database,
                username="iot_integrity_owner",
                password="owner-role-test-password",
            ).render_as_string(hide_password=False)
            monkeypatch.setenv("IOT_POSTGRES_MIGRATION_URL", owner_url)

            from alembic import command
            from alembic.config import Config

            repository_root = Path(__file__).resolve().parents[2]
            migration_config = Config(str(repository_root / "alembic.ini"))
            # No injected connection: env.py must use IOT_POSTGRES_MIGRATION_URL.
            command.upgrade(migration_config, "head")

            migration_owner_engine = create_engine(owner_url, pool_pre_ping=True)
            with migration_owner_engine.connect() as connection:
                migration_revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                migrated_table_owner = connection.execute(
                    text(
                        "SELECT tableowner FROM pg_catalog.pg_tables "
                        "WHERE schemaname = 'public' AND tablename = 'sensors'"
                    )
                ).scalar_one()
            assert migration_revision == "0007_trust_cal_drift"
            assert migrated_table_owner == "iot_integrity_owner"
        finally:
            if migration_owner_engine is not None:
                migration_owner_engine.dispose()
            with migration_admin_engine.connect().execution_options(
                isolation_level="AUTOCOMMIT"
            ) as connection:
                connection.exec_driver_sql(
                    f'DROP DATABASE IF EXISTS "{migration_database}"'
                )
            migration_admin_engine.dispose()

        parsed = make_url(database_url)
        runtime_url = parsed.set(
            username="iot_integrity_app",
            password=runtime_password,
        ).render_as_string(hide_password=False)
        runtime_store = PostgresStore(runtime_url)
        assert runtime_store.health_check()["status"] == "ok"

        now = datetime.now(timezone.utc)
        measurements = pd.DataFrame(
            [
                {
                    "timestamp": now,
                    "received_at": now,
                    "event_time": now,
                    "sensor_id": sensor_id,
                    "device_id": device_id,
                    "sensor_type": "temperature",
                    "value": 21.5,
                    "unit": "degC",
                    "sequence_number": 1,
                    "source_record_id": f"{sensor_id}:1",
                    "scenario_id": f"role-scenario-{uuid.uuid4().hex}",
                    "label": 1,
                    "attack_type": "FDI",
                    "attack_event_id": f"role-event-{uuid.uuid4().hex}",
                }
            ]
        )
        audit = SecurityAuditEvent(
            request_id=uuid.uuid4().hex,
            occurred_at=now,
            outcome="allowed",
            reason="measurement_batch_accepted",
            action="ingest",
            resource="measurements",
            actor_device_id=device_id,
            http_status=201,
            records_received=1,
            records_accepted=1,
        )
        outbox_id = f"role-outbox-{uuid.uuid4().hex}"
        outbox_event = {
            "outbox_id": outbox_id,
            "event": {
                "device_id": device_id,
                "sensor_id": sensor_id,
                "sequence_number": 1,
                "source_record_id": f"{sensor_id}:1",
                "value": 21.5,
            },
        }
        assert (
            runtime_store.store_dataframe(
                measurements,
                security_event=audit,
                outbox_events=[outbox_event],
            ) == 1
        )
        runtime_worker_id = f"runtime-worker-{uuid.uuid4().hex}"
        claimed_outbox = runtime_store.claim_online_event_outbox(
            runtime_worker_id, limit=10, lease_seconds=60
        )
        leased = next(row for row in claimed_outbox if row["outbox_id"] == outbox_id)
        assert leased["event"]["sensor_id"] == sensor_id
        assert runtime_store.mark_online_event_outbox_published(
            outbox_id, runtime_worker_id
        ) is True
        assert runtime_store.measurement_count(sensor_id) == 1
        assert runtime_store.store_predictions(
            measurements,
            [1],
            anomaly_scores=[0.99],
        ) == 1
        assert runtime_store.detection_count(sensor_id) == 1

        from iot_sensor_integrity.detection.online import (
            OnlineDetectorConfig,
            OnlineSensorIntegrityMonitor,
        )
        monitor = OnlineSensorIntegrityMonitor(
            OnlineDetectorConfig(min_reference_samples=5)
        ).fit({"temperature": np.linspace(18.0, 22.0, 20)})
        monitor.update("temperature", 24.0)
        monitor_id = f"role-online-monitor-{uuid.uuid4().hex}"
        assert runtime_store.save_online_monitor_state(
            monitor_id, monitor.state_dict(), expected_revision=0
        ) == 1
        persisted_state = runtime_store.load_online_monitor_state(monitor_id)
        assert persisted_state is not None
        assert persisted_state["revision"] == 1
        assert persisted_state["state"] == monitor.state_dict()

        stream_id = f"role-stream-{uuid.uuid4().hex}"
        assert runtime_store.create_online_stream_state(
            stream_id, device_id, monitor.state_dict(), initial_sequence=0
        ) == 1
        resumed = OnlineSensorIntegrityMonitor(
            OnlineDetectorConfig(min_reference_samples=5)
        ).load_state_dict(
            runtime_store.load_online_stream_state(stream_id)["state"]
        )
        detection = resumed.update("temperature", 25.0)
        detection_payload = {
            "sensor_id": detection.sensor_id,
            "is_anomaly": detection.is_anomaly,
            "votes": list(detection.votes),
        }
        assert runtime_store.commit_online_stream_event(
            stream_id,
            device_id,
            1,
            "role-event-1",
            resumed.state_dict(),
            {"detection": detection_payload},
            expected_revision=1,
        ) == 2
        checkpoint = runtime_store.load_online_stream_state(stream_id)
        ledger = runtime_store.find_online_stream_events(
            stream_id, 1, "role-event-1"
        )
        assert checkpoint["revision"] == 2
        assert checkpoint["last_sequence"] == 1
        assert ledger["by_sequence"]["source_record_id"] == "role-event-1"
        assert ledger["by_source_record_id"]["result"]["detection"] == detection_payload

        # The runtime account can insert/select and perform narrow CAS updates,
        # but cannot mutate identities, unrelated tables, delete or run DDL.
        runtime_engine = create_engine(runtime_url, pool_pre_ping=True)
        with runtime_engine.begin() as connection:
            connection.execute(
                text(
                    f'INSERT INTO public."{probe_table}" (evidence) '
                    "VALUES (:evidence)"
                ),
                {"evidence": "runtime-insert-only"},
            )

        with pytest.raises(ProgrammingError):
            with runtime_engine.begin() as connection:
                connection.execute(
                    text(f'SELECT evidence FROM public."{probe_table}"')
                )
        with pytest.raises(ProgrammingError):
            with runtime_engine.begin() as connection:
                connection.exec_driver_sql(
                    f'UPDATE public."{probe_table}" SET evidence = \'blocked\''
                )
        with pytest.raises(ProgrammingError):
            with runtime_engine.begin() as connection:
                connection.exec_driver_sql(
                    f'CREATE TABLE public."{probe_table}_forbidden" (id INTEGER)'
                )

        with pytest.raises(ProgrammingError):
            with runtime_engine.begin() as connection:
                connection.execute(
                    text(
                        "DELETE FROM public.online_event_outbox WHERE outbox_id = :outbox_id"
                    ),
                    {"outbox_id": outbox_id},
                )

    finally:
        if runtime_store is not None:
            runtime_store.close()
        if runtime_engine is not None:
            runtime_engine.dispose()
        with admin_engine.begin() as connection:
            connection.exec_driver_sql(f'DROP TABLE IF EXISTS public."{probe_table}"')
            connection.exec_driver_sql(
                f'DROP TABLE IF EXISTS public."{probe_table}_forbidden"'
            )
        schema_store.close()
        admin_engine.dispose()

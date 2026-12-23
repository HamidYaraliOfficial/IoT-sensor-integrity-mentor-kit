-- PostgreSQL least-privilege role bootstrap for IoT Sensor Integrity.
--
-- Run this file as a PostgreSQL administrator with CREATEROLE and the ability
-- to transfer ownership. It is intentionally safe before OR after Alembic:
-- existing objects are transferred, and default privileges cover new objects.
--
-- Creates:
--   iot_integrity_owner: schema owner used only by Alembic migrations.
--   iot_integrity_app: runtime DML role used by the API.
--
-- No passwords are embedded. Set them interactively with psql:
--   \password iot_integrity_owner
--   \password iot_integrity_app
--
-- Then:
--   IOT_POSTGRES_MIGRATION_URL = owner login (alembic upgrade head only)
--   IOT_POSTGRES_URL = runtime login (API only)

DO $roles$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'iot_integrity_owner') THEN
        EXECUTE 'CREATE ROLE iot_integrity_owner LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'iot_integrity_app') THEN
        EXECUTE 'CREATE ROLE iot_integrity_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT';
    END IF;
END
$roles$;

ALTER ROLE iot_integrity_owner
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
ALTER ROLE iot_integrity_app
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;

DO $database_connect$
BEGIN
    EXECUTE format(
        'GRANT CONNECT ON DATABASE %I TO iot_integrity_owner',
        current_database()
    );
    EXECUTE format(
        'GRANT CONNECT ON DATABASE %I TO iot_integrity_app',
        current_database()
    );
END
$database_connect$;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO iot_integrity_owner;
GRANT USAGE ON SCHEMA public TO iot_integrity_app;

-- Transfer objects already present to the owner account.
DO $ownership$
DECLARE
    object_name text;
BEGIN
    FOR object_name IN
        SELECT tablename
        FROM pg_catalog.pg_tables
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format(
            'ALTER TABLE public.%I OWNER TO iot_integrity_owner',
            object_name
        );
    END LOOP;

    FOR object_name IN
        SELECT sequencename
        FROM pg_catalog.pg_sequences
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format(
            'ALTER SEQUENCE public.%I OWNER TO iot_integrity_owner',
            object_name
        );
    END LOOP;
END
$ownership$;

-- Runtime access is limited to the operations used by PostgresStore.
-- The loop makes this file usable both before and after the first migration.
DO $runtime_grants$
DECLARE
    object_name text;
BEGIN
    -- ON CONFLICT DO NOTHING needs SELECT on the unique key columns.
    IF to_regclass('public.devices') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT (device_id) ON TABLE public.devices TO iot_integrity_app';
    END IF;
    IF to_regclass('public.scenarios') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT (scenario_id) ON TABLE public.scenarios TO iot_integrity_app';
    END IF;
    IF to_regclass('public.attack_events') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT (attack_event_id) ON TABLE public.attack_events TO iot_integrity_app';
    END IF;
    IF to_regclass('public.attack_event_sensors') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT (attack_event_id, sensor_id) ON TABLE public.attack_event_sensors TO iot_integrity_app';
    END IF;

    FOREACH object_name IN ARRAY ARRAY[
        'sensors',
        'sensor_measurements',
        'detection_results',
        'model_monitoring_snapshots',
        'trust_calibration_monitoring_snapshots',
        'online_monitor_states',
        'online_stream_states',
        'online_stream_events'
    ]
    LOOP
        IF to_regclass(format('public.%I', object_name)) IS NOT NULL THEN
            EXECUTE format(
                'GRANT SELECT ON TABLE public.%I TO iot_integrity_app',
                object_name
            );
        END IF;
    END LOOP;

    IF to_regclass('public.system_logs') IS NOT NULL THEN
        -- PostgresStore uses INSERT ... RETURNING log_id for append-only audit.
        EXECUTE 'GRANT SELECT (log_id) ON TABLE public.system_logs TO iot_integrity_app';
    END IF;

    FOREACH object_name IN ARRAY ARRAY[
        'devices',
        'sensors',
        'scenarios',
        'attack_events',
        'attack_event_sensors',
        'sensor_measurements',
        'detection_results',
        'system_logs',
        'model_monitoring_snapshots',
        'trust_calibration_monitoring_snapshots',
        'online_monitor_states'
    ]
    LOOP
        IF to_regclass(format('public.%I', object_name)) IS NOT NULL THEN
            EXECUTE format(
                'GRANT INSERT ON TABLE public.%I TO iot_integrity_app',
                object_name
            );
        END IF;
    END LOOP;
END
$runtime_grants$;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO iot_integrity_app;

-- Future tables receive INSERT only by default. SELECT is granted explicitly
-- above only on the tables/columns read by the current PostgresStore contract.
ALTER DEFAULT PRIVILEGES FOR ROLE iot_integrity_owner IN SCHEMA public
    GRANT INSERT ON TABLES TO iot_integrity_app;
ALTER DEFAULT PRIVILEGES FOR ROLE iot_integrity_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO iot_integrity_app;

-- Remove non-required mutation and schema-creation permissions if the script
-- is rerun after manual grants. SELECT/INSERT above remain intact.
REVOKE CREATE ON SCHEMA public FROM iot_integrity_app;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
    ON ALL TABLES IN SCHEMA public FROM iot_integrity_app;


-- Allow compare-and-swap updates only on versioned online-monitor state fields.
-- Run this role script after migrations so the table and these column grants exist.
DO $online_state_grants$
BEGIN
    IF to_regclass('public.online_monitor_states') IS NOT NULL THEN
        EXECUTE 'GRANT UPDATE (schema_version, revision, state_json, state_sha256, updated_at) ON TABLE public.online_monitor_states TO iot_integrity_app';
    END IF;
END
$online_state_grants$;


-- Online stream runtime grants: append-only event ledger plus CAS cursor updates.
DO $online_stream_grants$
BEGIN
    IF to_regclass('public.online_stream_states') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT ON TABLE public.online_stream_states TO iot_integrity_app';
        EXECUTE 'GRANT INSERT ON TABLE public.online_stream_states TO iot_integrity_app';
        EXECUTE 'GRANT UPDATE (schema_version, revision, last_sequence, last_event_id, state_json, state_sha256, updated_at) ON TABLE public.online_stream_states TO iot_integrity_app';
    END IF;
    IF to_regclass('public.online_stream_events') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT ON TABLE public.online_stream_events TO iot_integrity_app';
        EXECUTE 'GRANT INSERT ON TABLE public.online_stream_events TO iot_integrity_app';
    END IF;
END
$online_stream_grants$;


-- Transactional outbox access: immutable payload/identity, leased metadata updates.
DO $online_outbox_grants$
BEGIN
    IF to_regclass('public.online_event_outbox') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT ON TABLE public.online_event_outbox TO iot_integrity_app';
        EXECUTE 'GRANT INSERT ON TABLE public.online_event_outbox TO iot_integrity_app';
        EXECUTE 'GRANT UPDATE (status, attempt_count, lease_owner, lease_expires_at, published_at, last_error) ON TABLE public.online_event_outbox TO iot_integrity_app';
    END IF;
END
$online_outbox_grants$;

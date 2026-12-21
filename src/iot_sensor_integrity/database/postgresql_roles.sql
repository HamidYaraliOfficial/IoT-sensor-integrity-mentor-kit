-- PostgreSQL least-privilege role bootstrap for IoT Sensor Integrity.
--
-- Run this file as a database administrator (or the current database owner
-- with CREATEROLE rights). It creates two separate login roles:
--   iot_integrity_owner: schema owner used only by Alembic migrations.
--   iot_integrity_app: runtime DML role used by the API.
--
-- No passwords are embedded in this file. Set them interactively with:
--   \password iot_integrity_owner
--   \password iot_integrity_app
--
-- After provisioning, set:
--   IOT_POSTGRES_MIGRATION_URL=.../database (owner login; Alembic only)
--   IOT_POSTGRES_URL=.../database (runtime login; API only)

DO $roles$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'iot_integrity_owner') THEN
        CREATE ROLE iot_integrity_owner
            LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname = 'iot_integrity_app') THEN
        CREATE ROLE iot_integrity_app
            LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
END
$roles$;

ALTER ROLE iot_integrity_owner
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
ALTER ROLE iot_integrity_app
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;

GRANT CONNECT ON DATABASE CURRENT_DATABASE() TO iot_integrity_owner;
GRANT CONNECT ON DATABASE CURRENT_DATABASE() TO iot_integrity_app;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO iot_integrity_owner;
GRANT USAGE ON SCHEMA public TO iot_integrity_app;

-- Existing tables become owned by the migration role. Future tables and
-- sequences created by this role inherit the application DML grants below.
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

-- Runtime permissions required by PostgresStore:
-- * sensor metadata is read to enforce immutable device/sensor ownership.
-- * measurement, prediction, monitoring and audit records are inserted/read
--   only where the Store exposes count/health operations.
GRANT SELECT ON TABLE
    public.sensors,
    public.sensor_measurements,
    public.detection_results,
    public.model_monitoring_snapshots
TO iot_integrity_app;

GRANT INSERT ON TABLE
    public.devices,
    public.sensors,
    public.scenarios,
    public.attack_events,
    public.attack_event_sensors,
    public.sensor_measurements,
    public.detection_results,
    public.system_logs,
    public.model_monitoring_snapshots
TO iot_integrity_app;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO iot_integrity_app;

ALTER DEFAULT PRIVILEGES FOR ROLE iot_integrity_owner IN SCHEMA public
    GRANT SELECT ON TABLES TO iot_integrity_app;
ALTER DEFAULT PRIVILEGES FOR ROLE iot_integrity_owner IN SCHEMA public
    GRANT INSERT ON TABLES TO iot_integrity_app;
ALTER DEFAULT PRIVILEGES FOR ROLE iot_integrity_owner IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO iot_integrity_app;

-- Explicitly remove mutation/DDL permissions from the runtime role.
REVOKE CREATE ON SCHEMA public FROM iot_integrity_app;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
    ON ALL TABLES IN SCHEMA public FROM iot_integrity_app;

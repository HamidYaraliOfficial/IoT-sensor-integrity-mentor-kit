"""SQLite and optional PostgreSQL persistence adapters."""

from .store import SQLiteStore
from .postgres_store import PostgresStore
from .maintenance import (
    PostgresMaintenanceError,
    backup_postgres_database,
    restore_postgres_database,
    verify_postgres_backup,
)
from .timescale import enable_sensor_measurements_hypertable
from .online_state_records import (
    OnlineMonitorStateConflictError,
    OnlineMonitorStateCorruptError,
)
from .online_stream_records import (
    OnlineStreamStateConflictError,
    OnlineStreamStateCorruptError,
    OnlineStreamSequenceConflictError,
)

__all__ = [
    "SQLiteStore",
    "PostgresStore",
    "PostgresMaintenanceError",
    "backup_postgres_database",
    "restore_postgres_database",
    "verify_postgres_backup",
    "enable_sensor_measurements_hypertable",
    "OnlineMonitorStateConflictError",
    "OnlineMonitorStateCorruptError",
    "OnlineStreamStateConflictError",
    "OnlineStreamStateCorruptError",
    "OnlineStreamSequenceConflictError",
]

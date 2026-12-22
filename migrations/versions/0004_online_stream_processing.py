"""Add durable per-device stream cursors and idempotent event ledger.

Revision ID: 0004_online_stream_processing
Revises: 0003_online_monitor_state
Create Date: 2026-12-21
"""
from __future__ import annotations

from alembic import op

revision = "0004_online_stream_processing"
down_revision = "0003_online_monitor_state"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create stream checkpoint and bounded-by-operations replay ledger tables."""
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_stream_states (
                stream_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL CHECK(schema_version > 0),
                revision BIGINT NOT NULL CHECK(revision > 0),
                last_sequence BIGINT NOT NULL CHECK(last_sequence >= 0),
                last_event_id TEXT NOT NULL,
                state_json TEXT NOT NULL,
                state_sha256 CHAR(64) NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_stream_events (
                stream_id TEXT NOT NULL REFERENCES online_stream_states(stream_id) ON DELETE CASCADE,
                sequence_number BIGINT NOT NULL CHECK(sequence_number > 0),
                source_record_id TEXT NOT NULL,
                result_json TEXT NOT NULL,
                result_sha256 CHAR(64) NOT NULL,
                processed_at TIMESTAMPTZ NOT NULL,
                PRIMARY KEY (stream_id, sequence_number),
                UNIQUE (stream_id, source_record_id)
            )
            """
        )
    else:
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_stream_states (
                stream_id TEXT PRIMARY KEY,
                device_id TEXT NOT NULL,
                schema_version INTEGER NOT NULL CHECK(schema_version > 0),
                revision INTEGER NOT NULL CHECK(revision > 0),
                last_sequence INTEGER NOT NULL CHECK(last_sequence >= 0),
                last_event_id TEXT NOT NULL,
                state_json TEXT NOT NULL,
                state_sha256 TEXT NOT NULL CHECK(length(state_sha256) = 64),
                updated_at TEXT NOT NULL
            )
            """
        )
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_stream_events (
                stream_id TEXT NOT NULL REFERENCES online_stream_states(stream_id) ON DELETE CASCADE,
                sequence_number INTEGER NOT NULL CHECK(sequence_number > 0),
                source_record_id TEXT NOT NULL,
                result_json TEXT NOT NULL,
                result_sha256 TEXT NOT NULL CHECK(length(result_sha256) = 64),
                processed_at TEXT NOT NULL,
                PRIMARY KEY (stream_id, sequence_number),
                UNIQUE (stream_id, source_record_id)
            )
            """
        )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_online_stream_states_updated_at "
        "ON online_stream_states(updated_at DESC)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_online_stream_events_processed_at "
        "ON online_stream_events(stream_id, processed_at DESC)"
    )


def downgrade() -> None:
    """Drop the stream ledger before its referenced cursor table."""
    op.execute("DROP INDEX IF EXISTS idx_online_stream_events_processed_at")
    op.execute("DROP INDEX IF EXISTS idx_online_stream_states_updated_at")
    op.execute("DROP TABLE IF EXISTS online_stream_events")
    op.execute("DROP TABLE IF EXISTS online_stream_states")

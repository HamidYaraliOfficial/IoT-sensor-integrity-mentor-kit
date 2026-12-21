"""Add versioned, compare-and-swap persistence for online detector state.

Revision ID: 0003_online_monitor_state
Revises: 0002_audit_event_time_idx
Create Date: 2026-12-21
"""
from __future__ import annotations

from alembic import op

revision = "0003_online_monitor_state"
down_revision = "0002_audit_event_time_idx"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create shared online-monitor state storage on SQLite or PostgreSQL."""
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_monitor_states (
                monitor_id TEXT PRIMARY KEY,
                schema_version INTEGER NOT NULL CHECK(schema_version > 0),
                revision BIGINT NOT NULL CHECK(revision > 0),
                state_json TEXT NOT NULL,
                state_sha256 CHAR(64) NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
    else:
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS online_monitor_states (
                monitor_id TEXT PRIMARY KEY,
                schema_version INTEGER NOT NULL CHECK(schema_version > 0),
                revision INTEGER NOT NULL CHECK(revision > 0),
                state_json TEXT NOT NULL,
                state_sha256 TEXT NOT NULL CHECK(length(state_sha256) = 64),
                updated_at TEXT NOT NULL
            )
            """
        )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_online_monitor_states_updated_at "
        "ON online_monitor_states(updated_at DESC)"
    )


def downgrade() -> None:
    """Drop only the state table and index introduced by this revision."""
    op.execute("DROP INDEX IF EXISTS idx_online_monitor_states_updated_at")
    op.execute("DROP TABLE IF EXISTS online_monitor_states")

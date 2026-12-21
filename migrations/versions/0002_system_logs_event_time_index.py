"""Add a time-oriented index for structured security audit queries.

Revision ID: 0002_system_logs_event_time_index
Revises: 0001_schema_baseline
Create Date: 2026-12-21
"""
from __future__ import annotations

from alembic import op

revision = "0002_system_logs_event_time_index"
down_revision = "0001_schema_baseline"
branch_labels = None
depends_on = None

_INDEX_NAME = "idx_system_logs_event_time"


def upgrade() -> None:
    """Add an index for filtering audit events by type and occurrence time."""
    op.execute(
        f"CREATE INDEX IF NOT EXISTS {_INDEX_NAME} "
        "ON system_logs (event_type, occurred_at DESC)"
    )


def downgrade() -> None:
    """Remove only the index introduced by this revision."""
    op.execute(f"DROP INDEX IF EXISTS {_INDEX_NAME}")

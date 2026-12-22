"""Add a transactional outbox for durable Redis publication.

Revision ID: 0005_online_event_outbox
Revises: 0004_online_stream_processing
Create Date: 2026-12-22
"""
from __future__ import annotations

from alembic import op

revision = "0005_online_event_outbox"
down_revision = "0004_online_stream_processing"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the outbox table and claim index for SQLite/PostgreSQL workers."""
    dialect = op.get_bind().dialect.name
    if dialect == "postgresql":
        op.execute("""
            CREATE TABLE IF NOT EXISTS online_event_outbox (
                outbox_id TEXT PRIMARY KEY,
                event_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'leased', 'published')),
                attempt_count BIGINT NOT NULL DEFAULT 0 CHECK(attempt_count >= 0),
                lease_owner TEXT,
                lease_expires_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL,
                published_at TIMESTAMPTZ,
                last_error TEXT
            )
        """)
    else:
        op.execute("""
            CREATE TABLE IF NOT EXISTS online_event_outbox (
                outbox_id TEXT PRIMARY KEY,
                event_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'leased', 'published')),
                attempt_count INTEGER NOT NULL DEFAULT 0 CHECK(attempt_count >= 0),
                lease_owner TEXT,
                lease_expires_at TEXT,
                created_at TEXT NOT NULL,
                published_at TEXT,
                last_error TEXT
            )
        """)
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_online_event_outbox_delivery "
        "ON online_event_outbox(status, lease_expires_at, created_at)"
    )


def downgrade() -> None:
    """Drop the delivery index and outbox table."""
    op.execute("DROP INDEX IF EXISTS idx_online_event_outbox_delivery")
    op.execute("DROP TABLE IF EXISTS online_event_outbox")

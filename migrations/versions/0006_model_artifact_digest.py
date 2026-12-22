"""Persist the verified model-artifact digest with each monitoring snapshot.

Revision ID: 0006_model_artifact_digest
Revises: 0005_online_event_outbox
Create Date: 2026-12-22
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_model_artifact_digest"
down_revision = "0005_online_event_outbox"
branch_labels = None
depends_on = None

_TABLE = "model_monitoring_snapshots"
_COLUMN = "model_artifact_sha256"


def upgrade() -> None:
    """Add the optional model-file digest without rebuilding existing history."""
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns(_TABLE)}
    if _COLUMN not in columns:
        op.add_column(
            _TABLE,
            sa.Column(_COLUMN, sa.String(length=64), nullable=True),
        )


def downgrade() -> None:
    """Remove only the added nullable digest column."""
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns(_TABLE)}
    if _COLUMN in columns:
        op.drop_column(_TABLE, _COLUMN)

"""Persist labelled trust-calibration drift windows with immutable policy identity.

Revision ID: 0007_trust_calibration_monitoring
Revises: 0006_model_artifact_digest
Create Date: 2026-12-22
"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_trust_calibration_monitoring"
down_revision = "0006_model_artifact_digest"
branch_labels = None
depends_on = None

_TABLE = "trust_calibration_monitoring_snapshots"
_INDEX = "idx_trust_calibration_monitoring_policy_time"


def upgrade() -> None:
    """Create the append-only calibration monitoring history table."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if _TABLE not in inspector.get_table_names():
        dialect = bind.dialect.name
        identity = (
            sa.BigInteger().with_variant(sa.Integer(), "sqlite")
            if dialect == "sqlite"
            else sa.BigInteger()
        )
        op.create_table(
            _TABLE,
            sa.Column("monitoring_id", identity, primary_key=True, autoincrement=True),
            sa.Column("model_name", sa.String(length=128), nullable=False),
            sa.Column("model_version", sa.String(length=128), nullable=False),
            sa.Column("policy_sha256", sa.String(length=64), nullable=False),
            sa.Column("dataset_fingerprint", sa.String(length=64), nullable=False),
            sa.Column("label_policy_fingerprint", sa.String(length=64), nullable=False),
            sa.Column("window_id", sa.String(length=256), nullable=False),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sample_count", sa.BigInteger(), nullable=False),
            sa.Column("trusted_label_count", sa.BigInteger(), nullable=False),
            sa.Column("untrusted_label_count", sa.BigInteger(), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("report_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.CheckConstraint("sample_count > 0", name="ck_trust_calibration_sample_count"),
            sa.CheckConstraint(
                "trusted_label_count >= 0 AND untrusted_label_count >= 0",
                name="ck_trust_calibration_label_counts",
            ),
            sa.CheckConstraint(
                "trusted_label_count + untrusted_label_count = sample_count",
                name="ck_trust_calibration_label_total",
            ),
            sa.CheckConstraint(
                "status IN ('ok', 'alert', 'insufficient_samples')",
                name="ck_trust_calibration_status",
            ),
            sa.UniqueConstraint(
                "model_name",
                "model_version",
                "window_id",
                name="uq_trust_calibration_model_window",
            ),
        )
    indexes = {index["name"] for index in sa.inspect(bind).get_indexes(_TABLE)}
    if _INDEX not in indexes:
        op.create_index(
            _INDEX,
            _TABLE,
            ["model_name", "model_version", "observed_at"],
        )


def downgrade() -> None:
    """Remove only the trust-calibration monitoring table introduced here."""
    bind = op.get_bind()
    if _TABLE in sa.inspect(bind).get_table_names():
        indexes = {index["name"] for index in sa.inspect(bind).get_indexes(_TABLE)}
        if _INDEX in indexes:
            op.drop_index(_INDEX, table_name=_TABLE)
        op.drop_table(_TABLE)

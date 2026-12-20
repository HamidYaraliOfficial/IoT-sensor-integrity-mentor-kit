"""Idempotent baseline for the version-controlled SQLite/PostgreSQL schemas.

Revision ID: 0001_schema_baseline
Revises:
Create Date: 2026-12-20
"""
from __future__ import annotations

from pathlib import Path

from alembic import op

revision = "0001_schema_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create missing tables/indexes without dropping existing training data.

    The repository's schema scripts use CREATE TABLE/INDEX IF NOT EXISTS.
    This makes the baseline safe for a new database and for an existing
    installation that was initialized by SQLiteStore/PostgresStore before
    Alembic tracking was introduced.
    """
    bind = op.get_bind()
    repository_root = Path(__file__).resolve().parents[2]
    schema_dir = repository_root / "src" / "iot_sensor_integrity" / "database"
    schema_name = (
        "schema_postgres.sql"
        if bind.dialect.name == "postgresql"
        else "schema.sql"
    )
    schema_path = schema_dir / schema_name
    if not schema_path.is_file():
        raise FileNotFoundError(f"database schema file is missing: {schema_path}")

    sql_text = schema_path.read_text(encoding="utf-8")
    statements = [item.strip() for item in sql_text.split(";") if item.strip()]
    for statement in statements:
        bind.exec_driver_sql(statement)


def downgrade() -> None:
    """Do not destructively drop a baseline that may represent existing data."""
    raise RuntimeError(
        "The initial schema baseline is intentionally non-destructive. "
        "Create a new database to test a clean rollback; use forward migrations "
        "for subsequent schema changes."
    )

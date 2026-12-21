"""Alembic environment with injectable SQLAlchemy connections for tests."""
from __future__ import annotations

import os

from alembic import context
from sqlalchemy import engine_from_config, pool

config = context.config
target_metadata = None


def _configured_migration_url() -> str:
    """Prefer a dedicated schema-owner URL for production migrations."""
    migration_url = os.getenv("IOT_POSTGRES_MIGRATION_URL")
    if migration_url:
        # ConfigParser interpolates percent signs; preserve URL-encoded credentials.
        config.set_main_option("sqlalchemy.url", migration_url.replace("%", "%%"))
    return config.get_main_option("sqlalchemy.url")


def run_migrations_offline() -> None:
    url = _configured_migration_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _run_with_connection(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    injected = config.attributes.get("connection")
    if injected is not None:
        _run_with_connection(injected)
        return

    _configured_migration_url()
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        _run_with_connection(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

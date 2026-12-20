"""Small SQLite persistence adapter for the training reference system."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class SQLiteStore:
    """Manage a local SQLite database using parameterized SQL statements."""

    def __init__(self, path: str | Path = "data/iot_integrity.sqlite3") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self) -> None:
        """Create tables and indexes from the version-controlled schema."""
        schema_path = Path(__file__).with_name("schema.sql")
        sql = schema_path.read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.executescript(sql)

    def health_check(self) -> dict[str, Any]:
        with self.connect() as connection:
            row = connection.execute("SELECT sqlite_version() AS version").fetchone()
        return {"status": "ok", "sqlite_version": str(row["version"])}

    def backup(self, destination: str | Path) -> Path:
        """Create a consistent SQLite backup using the online backup API."""
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as source, sqlite3.connect(target) as backup:
            source.backup(backup)
        return target

    def close(self) -> None:
        """Included for API symmetry; connections are context-managed."""
        return None


def utc_now_iso() -> str:
    """Return an aware UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()

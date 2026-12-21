"""Unit tests for opt-in TimescaleDB configuration validation."""
from __future__ import annotations

import pytest

from iot_sensor_integrity.database.timescale import (
    _normalize_chunk_interval,
    _version_tuple,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1 day", "1 day"),
        ("7 days", "7 days"),
        ("12 hours", "12 hours"),
        ("24 hours", "24 hours"),
        (" 2 days ", "2 days"),
    ],
)
def test_timescale_chunk_interval_is_normalized(value: str, expected: str) -> None:
    assert _normalize_chunk_interval(value) == expected


@pytest.mark.parametrize(
    "value",
    ["0 days", "-1 day", "2 weeks", "999 days", "1; DROP TABLE sensors", ""],
)
def test_timescale_chunk_interval_rejects_unsafe_values(value: str) -> None:
    from iot_sensor_integrity.database.maintenance import PostgresMaintenanceError

    with pytest.raises(PostgresMaintenanceError):
        _normalize_chunk_interval(value)


def test_timescale_version_tuple_parses_patch_versions() -> None:
    assert _version_tuple("2.32.1") == (2, 32, 1)
    assert _version_tuple("2.32.2-dev") == (2, 32, 2)


def test_timescale_version_tuple_rejects_unexpected_version() -> None:
    from iot_sensor_integrity.database.maintenance import PostgresMaintenanceError

    with pytest.raises(PostgresMaintenanceError):
        _version_tuple("development-build")

"""Integration tests requiring a real PostgreSQL service."""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("psycopg")

from iot_sensor_integrity.database import PostgresStore  # noqa: E402


@pytest.fixture
def postgres_store() -> PostgresStore:
    url = os.environ.get("IOT_POSTGRES_URL")
    if not url:
        pytest.skip("IOT_POSTGRES_URL is not configured")
    store = PostgresStore(url)
    store.initialize()
    yield store
    store.close()


def test_postgres_store_initializes_and_commits_measurements_atomically(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    device_id = f"pg-device-{suffix}"
    sensor_id = f"pg-sensor-{suffix}"
    scenario_id = f"pg-scenario-{suffix}"
    event_id = f"pg-event-{suffix}"
    now = datetime.now(timezone.utc).replace(microsecond=0)
    later = now + timedelta(seconds=1)

    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "value": 21.4,
                "unit": "C",
                "sequence_number": 10,
                "source_record_id": "same-source-id",
                "scenario_id": scenario_id,
                "label": 0,
                "attack_type": None,
                "attack_event_id": None,
            },
            {
                "timestamp": later,
                "received_at": later,
                "event_time": later,
                "sensor_id": sensor_id,
                "device_id": device_id,
                "sensor_type": "temperature",
                "value": 95.0,
                "unit": "C",
                "sequence_number": 10,
                "source_record_id": "same-source-id",
                "scenario_id": scenario_id,
                "label": 1,
                "attack_type": "false_data_injection",
                "attack_event_id": event_id,
            },
        ]
    )
    before = postgres_store.measurement_count(sensor_id)
    assert postgres_store.store_dataframe(
        frame,
        generator_version="integration-test",
        random_seed=2026,
    ) == 2
    assert postgres_store.measurement_count(sensor_id) == before + 2
    assert postgres_store.health_check()["status"] == "ok"

    # Duplicate source identity and sequence values are retained as replay
    # evidence rather than silently discarded by a uniqueness constraint.
    assert postgres_store.store_dataframe(
        frame.iloc[[1]].copy(),
        generator_version="integration-test",
        random_seed=2026,
    ) == 1
    assert postgres_store.measurement_count(sensor_id) == before + 3


def test_postgres_store_rejects_bad_data_before_writing(
    postgres_store: PostgresStore,
) -> None:
    suffix = uuid.uuid4().hex
    now = datetime.now(timezone.utc)
    frame = pd.DataFrame(
        [
            {
                "timestamp": now,
                "received_at": now,
                "event_time": now,
                "sensor_id": f"pg-invalid-sensor-{suffix}",
                "device_id": f"pg-invalid-device-{suffix}",
                "sensor_type": "temperature",
                "value": float("nan"),
                "unit": "C",
                "sequence_number": 1,
                "scenario_id": f"pg-invalid-scenario-{suffix}",
            }
        ]
    )
    before = postgres_store.measurement_count()
    with pytest.raises(ValueError, match="non-finite"):
        postgres_store.store_dataframe(frame)
    assert postgres_store.measurement_count() == before

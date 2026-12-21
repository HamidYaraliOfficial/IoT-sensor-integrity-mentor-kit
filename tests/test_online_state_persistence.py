"""SQLite and PostgreSQL-independent contract tests for shared online state."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import numpy as np
import pytest

from iot_sensor_integrity.database import (
    OnlineMonitorStateConflictError,
    OnlineMonitorStateCorruptError,
    SQLiteStore,
)
from iot_sensor_integrity.detection.online import (
    OnlineDetectorConfig,
    OnlineSensorIntegrityMonitor,
)


def _snapshot():
    config = OnlineDetectorConfig(min_reference_samples=5)
    monitor = OnlineSensorIntegrityMonitor(config).fit(
        {"temperature": np.linspace(18.0, 22.0, 20)}
    )
    monitor.update("temperature", 24.0)
    return config, monitor.state_dict()


def test_sqlite_online_monitor_state_cas_round_trip_and_restore(tmp_path):
    store = SQLiteStore(tmp_path / "online-state.sqlite3")
    store.initialize()
    config, snapshot = _snapshot()
    monitor_id = "gateway-01.temperature"

    assert store.load_online_monitor_state(monitor_id) is None
    assert store.save_online_monitor_state(
        monitor_id, snapshot, expected_revision=0
    ) == 1
    record = store.load_online_monitor_state(monitor_id)

    assert record is not None
    assert record["monitor_id"] == monitor_id
    assert record["schema_version"] == 1
    assert record["revision"] == 1
    assert record["state"] == snapshot
    assert len(record["state_sha256"]) == 64

    restored = OnlineSensorIntegrityMonitor(config).load_state_dict(record["state"])
    assert restored.state_dict() == snapshot


def test_sqlite_online_monitor_state_rejects_stale_and_duplicate_writers(tmp_path):
    store = SQLiteStore(tmp_path / "online-state-cas.sqlite3")
    store.initialize()
    _, snapshot = _snapshot()
    monitor_id = "gateway-02.temperature"

    assert store.save_online_monitor_state(
        monitor_id, snapshot, expected_revision=0
    ) == 1
    with pytest.raises(OnlineMonitorStateConflictError, match="already exists"):
        store.save_online_monitor_state(monitor_id, snapshot, expected_revision=0)

    changed = dict(snapshot)
    changed["sensors"] = dict(snapshot["sensors"])
    changed["sensors"]["temperature"] = dict(snapshot["sensors"]["temperature"])
    changed["sensors"]["temperature"]["observations_seen"] += 1
    assert store.save_online_monitor_state(
        monitor_id, changed, expected_revision=1
    ) == 2

    with pytest.raises(OnlineMonitorStateConflictError, match="expected 1, found 2"):
        store.save_online_monitor_state(monitor_id, snapshot, expected_revision=1)
    assert store.load_online_monitor_state(monitor_id)["revision"] == 2
    assert store.load_online_monitor_state(monitor_id)["state"] == changed


def test_sqlite_online_monitor_state_detects_payload_tampering(tmp_path):
    store = SQLiteStore(tmp_path / "online-state-integrity.sqlite3")
    store.initialize()
    _, snapshot = _snapshot()
    store.save_online_monitor_state(
        "gateway-03.temperature", snapshot, expected_revision=0
    )
    with store.connect() as connection:
        connection.execute(
            "UPDATE online_monitor_states SET state_json = '{}' "
            "WHERE monitor_id = 'gateway-03.temperature'"
        )

    with pytest.raises(OnlineMonitorStateCorruptError, match="SHA-256 mismatch"):
        store.load_online_monitor_state("gateway-03.temperature")


@pytest.mark.parametrize(
    ("monitor_id", "expected_revision", "message"),
    [
        ("", 0, "monitor_id"),
        ("not/a/path", 0, "monitor_id"),
        ("gateway", -1, "expected_revision"),
        ("gateway", True, "expected_revision"),
    ],
)
def test_sqlite_online_monitor_state_rejects_invalid_identifiers_and_revisions(
    tmp_path, monitor_id, expected_revision, message
):
    store = SQLiteStore(tmp_path / "online-state-invalid.sqlite3")
    store.initialize()
    _, snapshot = _snapshot()
    with pytest.raises(ValueError, match=message):
        store.save_online_monitor_state(
            monitor_id, snapshot, expected_revision=expected_revision
        )


def test_sqlite_online_monitor_state_rejects_nonfinite_json_values(tmp_path):
    store = SQLiteStore(tmp_path / "online-state-nan.sqlite3")
    store.initialize()
    _, snapshot = _snapshot()
    invalid = dict(snapshot)
    invalid["sensors"] = dict(snapshot["sensors"])
    invalid["sensors"]["temperature"] = dict(snapshot["sensors"]["temperature"])
    invalid["sensors"]["temperature"]["ewma_state"] = float("nan")

    with pytest.raises(ValueError, match="finite JSON-compatible"):
        store.save_online_monitor_state(
            "gateway-04.temperature", invalid, expected_revision=0
        )
    assert store.load_online_monitor_state("gateway-04.temperature") is None



def test_sqlite_online_monitor_state_allows_only_one_concurrent_cas_writer(tmp_path):
    database_path = tmp_path / "online-state-concurrent.sqlite3"
    setup_store = SQLiteStore(database_path)
    setup_store.initialize()
    _, snapshot = _snapshot()
    monitor_id = "gateway-concurrent.temperature"
    assert setup_store.save_online_monitor_state(
        monitor_id, snapshot, expected_revision=0
    ) == 1

    changed_a = json.loads(json.dumps(snapshot))
    changed_a["sensors"]["temperature"]["observations_seen"] += 1
    changed_b = json.loads(json.dumps(snapshot))
    changed_b["sensors"]["temperature"]["observations_seen"] += 2
    barrier = Barrier(2)

    def write(candidate):
        worker_store = SQLiteStore(database_path)
        barrier.wait(timeout=10)
        try:
            return ("saved", worker_store.save_online_monitor_state(
                monitor_id, candidate, expected_revision=1
            ))
        except OnlineMonitorStateConflictError:
            return ("conflict", None)

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(write, (changed_a, changed_b)))

    assert sorted(result for result, _ in outcomes) == ["conflict", "saved"]
    final = setup_store.load_online_monitor_state(monitor_id)
    assert final is not None
    assert final["revision"] == 2
    assert final["state"] in (changed_a, changed_b)

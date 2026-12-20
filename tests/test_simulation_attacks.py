from __future__ import annotations

import pandas as pd
import pytest

from iot_sensor_integrity.attacks import ATTACK_TYPES, apply_attack
from iot_sensor_integrity.simulation import generate_sensor_data


@pytest.fixture()
def dataset() -> pd.DataFrame:
    return generate_sensor_data(samples=500, seed=7)


def test_simulator_is_reproducible() -> None:
    first = generate_sensor_data(samples=100, seed=99)
    second = generate_sensor_data(samples=100, seed=99)
    pd.testing.assert_frame_equal(first, second)


def test_simulator_generates_five_sensor_types(dataset: pd.DataFrame) -> None:
    assert dataset["sensor_type"].nunique() == 5
    assert len(dataset) == 2_500
    assert dataset["label"].eq(0).all()


@pytest.mark.parametrize("attack_type", ATTACK_TYPES)
def test_attack_returns_copy_and_marks_samples(
    dataset: pd.DataFrame, attack_type: str
) -> None:
    original = dataset.copy(deep=True)
    attacked = apply_attack(
        dataset, attack_type, sensor_id="temperature-01",
        start=300, duration=60, intensity=7.0, seed=123,
    )
    pd.testing.assert_frame_equal(dataset, original)
    assert attacked["label"].sum() > 0
    assert set(attacked.loc[attacked["label"] == 1, "attack_type"]) == {attack_type}
    assert attacked.loc[attacked["label"] == 1, "attack_event_id"].nunique() == 1


def test_replay_preserves_receive_time_but_moves_event_time(dataset: pd.DataFrame) -> None:
    original = dataset.loc[dataset["sensor_id"] == "temperature-01"].reset_index(drop=True)
    attacked = apply_attack(
        dataset, "replay", sensor_id="temperature-01",
        start=300, duration=30,
    )
    replayed = attacked.loc[attacked["label"] == 1]
    assert replayed["event_time"].min() < original.loc[300, "event_time"]
    assert replayed["received_at"].notna().all()


def test_unknown_attack_is_rejected(dataset: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        apply_attack(dataset, "unknown")

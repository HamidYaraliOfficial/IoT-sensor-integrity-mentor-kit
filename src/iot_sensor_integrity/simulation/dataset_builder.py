"""Build reproducible synthetic datasets with six labelled attack families."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from iot_sensor_integrity.attacks import ATTACK_TYPES, apply_attack
from iot_sensor_integrity.simulation.environment import EnvironmentalProfile
from iot_sensor_integrity.simulation.sensor_simulator import generate_sensor_data


def _sha256_file(path: Path) -> str:
    """Hash a generated dataset artifact in bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


LEVELS = {
    1: {"duration": 40, "intensity": 14.0, "description": "حملات آشکار برای آموزش پایه"},
    2: {"duration": 60, "intensity": 6.0, "description": "تغییرات ظریف همراه نویز طبیعی"},
    3: {"duration": 80, "intensity": 3.0, "description": "تغییرات کم‌شدت و دامنه دشوارتر"},
}


def build_synthetic_dataset(
    *,
    samples_per_sensor: int = 1_000,
    seed: int = 42,
    level: int = 1,
    start_time: str = "2025-01-01T00:00:00Z",
    environment: EnvironmentalProfile | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Create one deterministic scenario with six attacks at randomized locations.

    Attack-to-sensor assignment and temporal slots are randomized from the
    scenario seed. This prevents attack type from being deterministically tied
    to one sensor or one fixed sequence position across independent scenarios.
    """
    if level not in LEVELS:
        raise ValueError("level must be 1, 2, or 3")
    settings = LEVELS[level]
    rng = np.random.default_rng(seed)
    scenario_id = f"level-{level}-seed{seed}"
    data = generate_sensor_data(
        samples=samples_per_sensor,
        seed=seed,
        scenario_id=scenario_id,
        start_time=start_time,
        environment=environment,
    )
    sensor_ids = sorted(data["sensor_id"].unique())
    start_base = max(120, samples_per_sensor // 5)
    stride = max(settings["duration"] + 20, samples_per_sensor // 8)
    slot_order = rng.permutation(len(ATTACK_TYPES))
    sensor_assignment = rng.choice(sensor_ids, size=len(ATTACK_TYPES), replace=True)

    attack_records = []
    for index, attack_type in enumerate(ATTACK_TYPES):
        sensor_id = str(sensor_assignment[index])
        start = start_base + int(slot_order[index]) * stride
        if start + settings["duration"] >= samples_per_sensor:
            raise ValueError(
                "samples_per_sensor is too small for six separated scenarios; use at least 1000"
            )
        event_id = f"evt-{attack_type}-L{level}-seed{seed}"
        data = apply_attack(
            data,
            attack_type,
            sensor_id=sensor_id,
            start=start,
            duration=settings["duration"],
            intensity=settings["intensity"],
            seed=seed + index,
            event_id=event_id,
        )
        affected = data.loc[data["attack_event_id"] == event_id]
        attack_records.append({
            "attack_event_id": event_id,
            "attack_type": attack_type,
            "sensor_id": sensor_id,
            "start_index": start,
            "start_time": pd.to_datetime(affected["event_time"], utc=True).min().isoformat(),
            "end_time": pd.to_datetime(affected["event_time"], utc=True).max().isoformat(),
            "point_count": int(len(affected)),
        })

    metadata: dict[str, object] = {
        "dataset_id": f"iot-sensor-integrity-synthetic-L{level}-seed{seed}",
        "scenario_id": scenario_id,
        "dataset_version": "0.2.0",
        "generator_version": "0.2.0",
        "seed": seed,
        "start_time": start_time,
        "level": level,
        "level_description": settings["description"],
        "environment_profile": (environment or EnvironmentalProfile()).to_dict(),
        "samples_per_sensor": samples_per_sensor,
        "sensor_count": int(data["sensor_id"].nunique()),
        "row_count": int(len(data)),
        "class_distribution": {
            str(key): int(value)
            for key, value in data["attack_type"].value_counts(dropna=False).items()
        },
        "point_label_distribution": {
            str(key): int(value)
            for key, value in data["label"].value_counts(dropna=False).items()
        },
        "attacks": attack_records,
        "ground_truth_columns": ["label", "attack_type", "attack_event_id", "original_value"],
        "timestamp_standard": "UTC",
        "data_origin": "synthetic educational data; not a physical plant measurement",
    }
    return data, metadata


def write_dataset(
    output_dir: str | Path,
    *,
    samples_per_sensor: int = 1_000,
    seed: int = 42,
    level: int = 1,
    environment: EnvironmentalProfile | None = None,
) -> tuple[Path, Path]:
    """Write CSV and JSON metadata to the chosen local output directory."""
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    data, metadata = build_synthetic_dataset(
        samples_per_sensor=samples_per_sensor, seed=seed, level=level,
        environment=environment,
    )
    csv_path = target / f"iot_sensor_integrity_L{level}_seed{seed}.csv"
    metadata_path = target / f"iot_sensor_integrity_L{level}_seed{seed}.metadata.json"
    data.to_csv(csv_path, index=False)
    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    manifest_path = target / f"iot_sensor_integrity_L{level}_seed{seed}.manifest.json"
    manifest = {
        "schema_version": 1,
        "manifest_type": "iot-sensor-integrity-synthetic-dataset",
        "data_origin": metadata["data_origin"],
        "dataset_id": metadata["dataset_id"],
        "run_configuration": {
            "samples_per_sensor": samples_per_sensor,
            "seed": seed,
            "level": level,
            "generator_version": metadata["generator_version"],
            "timestamp_standard": metadata["timestamp_standard"],
        },
        "artifacts": {
            "dataset_csv": {
                "path": csv_path.name,
                "sha256": _sha256_file(csv_path),
                "size_bytes": csv_path.stat().st_size,
            },
            "metadata_json": {
                "path": metadata_path.name,
                "sha256": _sha256_file(metadata_path),
                "size_bytes": metadata_path.stat().st_size,
            },
        },
        "manifest_self_hash": None,
        "manifest_note": "The manifest intentionally excludes its own hash.",
    }
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    return csv_path, metadata_path

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_sensor_integrity.simulation import (
    EnvironmentalProfile,
    build_synthetic_dataset,
    generate_sensor_data,
)


def sensor_values(frame: pd.DataFrame, sensor_type: str) -> np.ndarray:
    return (
        frame.loc[frame["sensor_type"] == sensor_type]
        .sort_values("sample_index")["value"]
        .to_numpy(dtype=float)
    )


def test_default_profile_is_reproducible_and_preserves_normal_labels():
    first = generate_sensor_data(samples=100, seed=7)
    second = generate_sensor_data(samples=100, seed=7)
    pd.testing.assert_frame_equal(first, second)
    assert first["label"].eq(0).all()
    assert first["attack_type"].eq("normal").all()


def test_ambient_offsets_apply_to_the_expected_sensor_channels():
    base = generate_sensor_data(samples=200, seed=11)
    shifted = generate_sensor_data(
        samples=200,
        seed=11,
        environment=EnvironmentalProfile(
            ambient_temperature_offset_c=8.0,
            ambient_humidity_offset_pct=12.0,
        ),
    )
    temperature_delta = (
        sensor_values(shifted, "temperature") - sensor_values(base, "temperature")
    )
    humidity_delta = (
        sensor_values(shifted, "humidity") - sensor_values(base, "humidity")
    )
    assert np.allclose(temperature_delta, 8.0)
    assert np.allclose(humidity_delta, 12.0)
    assert shifted["label"].eq(0).all()


def test_regime_change_is_explicit_in_operating_mode_and_changes_process_load():
    base = generate_sensor_data(samples=200, seed=12)
    shifted = generate_sensor_data(
        samples=200,
        seed=12,
        environment=EnvironmentalProfile(
            regime_change_index=100,
            regime_load_delta=0.25,
        ),
    )
    base_flow = sensor_values(base, "flow_rate")
    shifted_flow = sensor_values(shifted, "flow_rate")
    assert np.mean(shifted_flow[110:]) > np.mean(base_flow[110:]) + 5.0
    assert shifted.loc[shifted["sample_index"] >= 100, "operating_mode"].eq(
        "regime_shift"
    ).all()
    assert shifted.loc[shifted["sample_index"] < 100, "operating_mode"].ne(
        "regime_shift"
    ).all()


def test_noise_scale_is_reproducible_and_changes_variability():
    low_noise = generate_sensor_data(
        samples=400,
        seed=13,
        environment=EnvironmentalProfile(noise_scale=0.2),
    )
    high_noise = generate_sensor_data(
        samples=400,
        seed=13,
        environment=EnvironmentalProfile(noise_scale=3.0),
    )
    low = sensor_values(low_noise, "pressure")
    high = sensor_values(high_noise, "pressure")
    assert np.std(high - low) > 1.0


@pytest.mark.parametrize(
    "fault_mode",
    ["dropout", "stuck", "bias", "drift"],
)
def test_sensor_fault_modes_are_windowed_and_not_attack_labels(fault_mode):
    profile = EnvironmentalProfile(
        fault_sensor_type="temperature",
        fault_mode=fault_mode,
        fault_start_index=50,
        fault_duration=25,
        fault_intensity=6.0,
        noise_scale=0.0,
    )
    frame = generate_sensor_data(
        samples=150,
        seed=14,
        environment=profile,
    )
    temperature = sensor_values(frame, "temperature")
    outside = np.r_[temperature[:50], temperature[75:]]
    window = temperature[50:75]

    assert frame["label"].eq(0).all()
    assert frame["attack_type"].eq("normal").all()
    assert np.isfinite(outside).all()
    if fault_mode == "dropout":
        assert np.isnan(window).all()
    elif fault_mode == "stuck":
        assert np.allclose(window, window[0])
    elif fault_mode == "bias":
        baseline = sensor_values(
            generate_sensor_data(samples=150, seed=14, environment=EnvironmentalProfile(noise_scale=0.0)),
            "temperature",
        )
        assert np.allclose(window - baseline[50:75], 6.0)
    elif fault_mode == "drift":
        baseline = sensor_values(
            generate_sensor_data(samples=150, seed=14, environment=EnvironmentalProfile(noise_scale=0.0)),
            "temperature",
        )
        delta = window - baseline[50:75]
        assert np.all(np.diff(delta) > 0)
        assert delta[-1] == pytest.approx(6.0)


def test_environmental_profile_is_written_to_dataset_metadata():
    profile = EnvironmentalProfile(
        ambient_temperature_offset_c=4.5,
        regime_change_index=200,
        regime_load_delta=0.1,
        fault_sensor_type="humidity",
        fault_mode="dropout",
        fault_start_index=600,
        fault_duration=20,
    )
    _, metadata = build_synthetic_dataset(
        samples_per_sensor=1_000,
        seed=15,
        level=1,
        environment=profile,
    )
    assert metadata["environment_profile"]["ambient_temperature_offset_c"] == 4.5
    assert metadata["environment_profile"]["fault_mode"] == "dropout"
    assert metadata["environment_profile"]["regime_change_index"] == 200


@pytest.mark.parametrize(
    "kwargs",
    [
        {"process_load_scale": 0.0},
        {"noise_scale": -1.0},
        {"regime_change_index": 0},
        {"fault_sensor_type": "temperature"},
        {"fault_mode": "unknown", "fault_sensor_type": "temperature"},
        {"fault_sensor_type": "temperature", "fault_mode": "bias", "fault_start_index": -1},
        {"fault_sensor_type": "temperature", "fault_mode": "bias", "fault_duration": 0},
        {"fault_intensity": float("nan")},
    ],
)
def test_invalid_environment_profiles_are_rejected(kwargs):
    with pytest.raises(ValueError):
        EnvironmentalProfile(**kwargs)


def test_fault_sensor_must_be_included_in_selected_sensors():
    with pytest.raises(ValueError, match="selected sensors"):
        generate_sensor_data(
            samples=100,
            sensors=["temperature"],
            environment=EnvironmentalProfile(
                fault_sensor_type="humidity",
                fault_mode="dropout",
            ),
        )


def test_regime_index_must_fit_requested_sample_count():
    with pytest.raises(ValueError, match="smaller than samples"):
        generate_sensor_data(
            samples=100,
            environment=EnvironmentalProfile(regime_change_index=100),
        )

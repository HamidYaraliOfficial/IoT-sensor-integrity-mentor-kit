import pytest

from iot_sensor_integrity.detection.trust_score import (
    TrustScoreWeights, compute_sensor_trust_score,
)


def test_trust_score_is_high_for_fresh_consistent_authenticated_sample():
    result = compute_sensor_trust_score(
        message_authentic=True, age_seconds=0, max_age_seconds=30,
        signal_quality=1.0, physical_consistency=1.0, history_reliability=1.0,
    )
    assert result["trust_score"] == 1.0
    assert result["risk_band"] == "low"
    assert not result["hard_veto"]
    assert result["reasons"] == []


def test_authentication_failure_is_a_hard_veto():
    result = compute_sensor_trust_score(
        message_authentic=False, age_seconds=0, max_age_seconds=30,
        signal_quality=1, physical_consistency=1, history_reliability=1,
    )
    assert result["trust_score"] == 0.0
    assert result["risk_band"] == "high"
    assert result["hard_veto"]
    assert "authentication_failed" in result["reasons"]


def test_stale_and_inconsistent_sample_is_low_trust():
    result = compute_sensor_trust_score(
        message_authentic=True, age_seconds=30, max_age_seconds=30,
        signal_quality=0.2, physical_consistency=0.1, history_reliability=0.4,
    )
    assert result["risk_band"] == "high"
    assert {"stale_observation", "poor_signal_quality", "physical_inconsistency"}.issubset(
        set(result["reasons"])
    )


def test_custom_weights_are_normalized():
    weights = TrustScoreWeights(
        authenticity=2, freshness=0, signal_quality=0, physical_consistency=0,
        history_reliability=0,
    )
    result = compute_sensor_trust_score(
        message_authentic=True, age_seconds=100, max_age_seconds=30,
        signal_quality=0, physical_consistency=0, history_reliability=0, weights=weights,
    )
    assert result["trust_score"] == 1.0


@pytest.mark.parametrize("kwargs", [
    {"message_authentic": True, "age_seconds": -1},
    {"message_authentic": True, "age_seconds": 1, "max_age_seconds": 0},
    {"message_authentic": True, "age_seconds": 1, "signal_quality": 1.2},
])
def test_invalid_inputs_raise_value_error(kwargs):
    base = {
        "message_authentic": True, "age_seconds": 1, "max_age_seconds": 30,
        "signal_quality": 0.9, "physical_consistency": 0.9, "history_reliability": 0.9,
    }
    base.update(kwargs)
    with pytest.raises(ValueError):
        compute_sensor_trust_score(**base)

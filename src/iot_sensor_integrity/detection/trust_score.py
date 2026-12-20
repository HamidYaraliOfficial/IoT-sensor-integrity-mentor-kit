"""Transparent heuristic trust score for IoT sensor observations.

This score is an explainable policy indicator, not a calibrated probability
or proof that a physical measurement is correct.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Any


@dataclass(frozen=True)
class TrustScoreWeights:
    authenticity: float = 0.25
    freshness: float = 0.20
    signal_quality: float = 0.15
    physical_consistency: float = 0.25
    history_reliability: float = 0.15

    def validate(self) -> None:
        values = (
            self.authenticity,
            self.freshness,
            self.signal_quality,
            self.physical_consistency,
            self.history_reliability,
        )
        if any(not isfinite(value) or value < 0.0 for value in values):
            raise ValueError("trust-score weights must be finite and non-negative")
        if sum(values) <= 0.0:
            raise ValueError("at least one trust-score weight must be positive")


def _unit_interval(value: float, name: str) -> float:
    number = float(value)
    if not isfinite(number) or not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be finite and in [0, 1]")
    return number


def compute_sensor_trust_score(
    *,
    message_authentic: bool,
    age_seconds: float,
    max_age_seconds: float,
    signal_quality: float,
    physical_consistency: float,
    history_reliability: float,
    weights: TrustScoreWeights | None = None,
) -> dict[str, Any]:
    """Compute an explainable 0..1 trust indicator for one sensor observation.

    Authentication failure is a hard veto and returns score zero. Other
    components are normalized to [0, 1] and combined by configured weights.
    Freshness decays linearly from 1 at age zero to 0 at max_age_seconds.
    """
    if not isinstance(message_authentic, bool):
        raise ValueError("message_authentic must be bool")
    age = float(age_seconds)
    max_age = float(max_age_seconds)
    if not isfinite(age) or age < 0.0:
        raise ValueError("age_seconds must be finite and non-negative")
    if not isfinite(max_age) or max_age <= 0.0:
        raise ValueError("max_age_seconds must be finite and positive")
    quality = _unit_interval(signal_quality, "signal_quality")
    consistency = _unit_interval(physical_consistency, "physical_consistency")
    history = _unit_interval(history_reliability, "history_reliability")
    selected_weights = weights or TrustScoreWeights()
    selected_weights.validate()
    freshness = max(0.0, 1.0 - age / max_age)
    components = {
        "authenticity": 1.0 if message_authentic else 0.0,
        "freshness": freshness,
        "signal_quality": quality,
        "physical_consistency": consistency,
        "history_reliability": history,
    }
    reasons: list[str] = []
    if not message_authentic:
        reasons.append("authentication_failed")
        return {
            "trust_score": 0.0,
            "risk_band": "high",
            "components": components,
            "reasons": reasons,
            "hard_veto": True,
        }
    weighted_sum = (
        selected_weights.authenticity * components["authenticity"]
        + selected_weights.freshness * freshness
        + selected_weights.signal_quality * quality
        + selected_weights.physical_consistency * consistency
        + selected_weights.history_reliability * history
    )
    total_weight = sum((
        selected_weights.authenticity,
        selected_weights.freshness,
        selected_weights.signal_quality,
        selected_weights.physical_consistency,
        selected_weights.history_reliability,
    ))
    score = weighted_sum / total_weight
    if freshness < 0.5:
        reasons.append("stale_observation")
    if quality < 0.5:
        reasons.append("poor_signal_quality")
    if consistency < 0.5:
        reasons.append("physical_inconsistency")
    if history < 0.5:
        reasons.append("low_historical_reliability")
    risk_band = "low" if score >= 0.8 else "medium" if score >= 0.5 else "high"
    return {
        "trust_score": float(min(max(score, 0.0), 1.0)),
        "risk_band": risk_band,
        "components": components,
        "reasons": reasons,
        "hard_veto": False,
    }

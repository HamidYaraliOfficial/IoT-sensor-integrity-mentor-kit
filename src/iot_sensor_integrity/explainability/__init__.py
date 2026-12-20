"""Model-agnostic explainability utilities for sensor-integrity models."""

from .permutation import permutation_feature_importance

__all__ = ["permutation_feature_importance"]

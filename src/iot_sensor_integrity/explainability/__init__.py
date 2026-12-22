"""Model-agnostic explainability utilities for sensor-integrity models."""

from .local import local_feature_ablation
from .fidelity import explanation_fidelity_benchmark
from .permutation import permutation_feature_importance
from .shapley import shapley_feature_attribution

__all__ = [
    "local_feature_ablation",
    "explanation_fidelity_benchmark",
    "permutation_feature_importance",
    "shapley_feature_attribution",
]

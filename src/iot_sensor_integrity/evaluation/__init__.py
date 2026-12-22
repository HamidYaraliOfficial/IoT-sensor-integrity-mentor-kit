"""Model and event-level evaluation with lazy public exports.

Importing a lightweight evaluation utility (for example the PIADE downloader)
must not eagerly load NumPy, pandas, or model-specific dependencies. Public
symbols remain available from this package and are imported on first access.
"""
from __future__ import annotations

from importlib import import_module
from typing import Any

_EXPORTS: dict[str, tuple[str, str]] = {
    "SplitConformalThreshold": ("conformal", "SplitConformalThreshold"),
    "conformal_classification_metrics": ("conformal", "conformal_classification_metrics"),
    "conformal_abstention_decisions": ("conformal", "conformal_abstention_decisions"),
    "selective_classification_metrics": ("conformal", "selective_classification_metrics"),
    "fit_split_conformal_classifier": ("conformal", "fit_split_conformal_classifier"),
    "predict_conformal_sets": ("conformal", "predict_conformal_sets"),
    "event_metrics": ("event_metrics", "event_metrics"),
    "run_cross_domain_online_evaluation": ("cross_domain", "run_cross_domain_online_evaluation"),
    "prepare_piade_cross_device_frames": ("piade", "prepare_piade_cross_device_frames"),
    "PIADE_FILES": ("piade_download", "PIADE_FILES"),
    "download_piade_dataset": ("piade_download", "download_piade_dataset"),
    "multiclass_metrics": ("metrics", "multiclass_metrics"),
    "point_metrics": ("metrics", "point_metrics"),
    "apply_sensor_perturbation": ("robustness_benchmark", "apply_sensor_perturbation"),
    "run_robustness_benchmark": ("robustness_benchmark", "run_robustness_benchmark"),
    "bootstrap_mean_confidence_interval": (
        "statistical_analysis",
        "bootstrap_mean_confidence_interval",
    ),
    "paired_bootstrap_comparison": (
        "statistical_analysis",
        "paired_bootstrap_comparison",
    ),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    """Load a public evaluation symbol only when it is requested."""
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute_name = target
    module = import_module(f".{module_name}", package=__name__)
    value = getattr(module, attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """Expose lazy public exports to interactive discovery tools."""
    return sorted(set(globals()) | set(__all__))

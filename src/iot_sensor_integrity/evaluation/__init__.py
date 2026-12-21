"""Model and event-level evaluation."""
from .conformal import (
    SplitConformalThreshold,
    conformal_classification_metrics,
    conformal_abstention_decisions,
    selective_classification_metrics,
    fit_split_conformal_classifier,
    predict_conformal_sets,
)
from .event_metrics import event_metrics
from .metrics import point_metrics
from .robustness_benchmark import apply_sensor_perturbation, run_robustness_benchmark

__all__ = [
    "SplitConformalThreshold",
    "conformal_classification_metrics",
    "conformal_abstention_decisions",
    "selective_classification_metrics",
    "event_metrics",
    "fit_split_conformal_classifier",
    "point_metrics",
    "apply_sensor_perturbation",
    "run_robustness_benchmark",
    "predict_conformal_sets",
]

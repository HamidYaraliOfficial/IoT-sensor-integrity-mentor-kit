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
from .cross_domain import run_cross_domain_online_evaluation
from .piade import prepare_piade_cross_device_frames
from .piade_download import PIADE_FILES, download_piade_dataset
from .metrics import multiclass_metrics, point_metrics
from .robustness_benchmark import apply_sensor_perturbation, run_robustness_benchmark
from .statistical_analysis import (
    bootstrap_mean_confidence_interval,
    paired_bootstrap_comparison,
)

__all__ = [
    "SplitConformalThreshold",
    "conformal_classification_metrics",
    "conformal_abstention_decisions",
    "selective_classification_metrics",
    "event_metrics",
    "run_cross_domain_online_evaluation",
    "prepare_piade_cross_device_frames",
    "PIADE_FILES",
    "download_piade_dataset",
    "fit_split_conformal_classifier",
    "point_metrics",
    "multiclass_metrics",
    "apply_sensor_perturbation",
    "run_robustness_benchmark",
    "bootstrap_mean_confidence_interval",
    "paired_bootstrap_comparison",
    "predict_conformal_sets",
]

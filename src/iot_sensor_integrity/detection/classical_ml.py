"""Classical ML baselines for sensor anomaly detection.

Install the optional dependency group with: pip install -e ".[ml]".
"""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from sklearn.ensemble import IsolationForest, RandomForestClassifier
except ImportError as exc:  # pragma: no cover - depends on optional environment
    raise ImportError(
        "Classical ML models require scikit-learn. Install the optional extra: pip install -e '.[ml]'"
    ) from exc


GROUND_TRUTH_COLUMNS = {
    "label", "attack_type", "attack_event_id", "original_value",
}


def _validate_features(features: pd.DataFrame) -> pd.DataFrame:
    if features.empty:
        raise ValueError("features cannot be empty")
    leaked = GROUND_TRUTH_COLUMNS.intersection(features.columns)
    if leaked:
        raise ValueError(
            f"Ground-truth columns cannot be model features: {', '.join(sorted(leaked))}"
        )
    numeric = features.select_dtypes(include=[np.number])
    if numeric.empty or not np.isfinite(numeric.to_numpy(dtype=float)).all():
        raise ValueError("features must contain finite numeric columns")
    return numeric


def fit_isolation_forest(
    features: pd.DataFrame,
    *,
    contamination: float = 0.05,
    seed: int = 42,
) -> tuple[IsolationForest, pd.DataFrame]:
    """Fit an unsupervised anomaly detector; -1 is converted to anomaly=1."""
    if not 0.0 < contamination <= 0.5:
        raise ValueError("contamination must be in the interval (0, 0.5]")
    numeric = _validate_features(features)
    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=seed,
        n_jobs=-1,
    )
    model.fit(numeric)
    predictions = model.predict(numeric)
    result = pd.DataFrame({
        "predicted_label": (predictions == -1).astype(int),
        "anomaly_score": -model.score_samples(numeric),
    }, index=numeric.index)
    return model, result


def fit_random_forest(
    features: pd.DataFrame,
    labels: pd.Series,
    *,
    seed: int = 42,
) -> tuple[RandomForestClassifier, pd.Series]:
    """Fit a supervised binary baseline after validating target labels."""
    numeric = _validate_features(features)
    y = pd.Series(labels, index=features.index).astype(int)
    if not y.isin([0, 1]).all() or len(y) != len(numeric):
        raise ValueError("labels must be aligned binary values (0 or 1)")
    if y.nunique() != 2:
        raise ValueError("training requires both normal and anomalous classes")
    model = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=seed,
        n_jobs=-1,
    )
    model.fit(numeric, y)
    predictions = pd.Series(model.predict(numeric), index=numeric.index, name="predicted_label")
    return model, predictions

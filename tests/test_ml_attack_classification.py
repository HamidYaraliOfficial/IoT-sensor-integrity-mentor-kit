from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


pytest.importorskip("sklearn", reason="scikit-learn is an optional dependency")


def test_attack_type_classifier_trains_and_predicts_without_ground_truth_features():
    from iot_sensor_integrity.detection.classical_ml import (
        fit_attack_type_classifier,
        predict_attack_types,
    )

    rng = np.random.default_rng(42)
    features = pd.DataFrame({
        "mean": np.r_[rng.normal(0, 0.1, 30), rng.normal(3, 0.1, 30)],
        "variance": np.r_[rng.normal(0.2, 0.02, 30), rng.normal(1.0, 0.05, 30)],
    })
    labels = pd.Series(["normal"] * 30 + ["fdi"] * 30)
    model, encoder = fit_attack_type_classifier(
        features.iloc[:48], labels.iloc[:48], n_estimators=25
    )
    prediction = predict_attack_types(model, encoder, features.iloc[48:])
    assert len(prediction) == 12
    assert set(prediction).issubset({"normal", "fdi"})


def test_attack_type_classifier_rejects_ground_truth_feature():
    from iot_sensor_integrity.detection.classical_ml import fit_attack_type_classifier

    with pytest.raises(ValueError):
        fit_attack_type_classifier(
            pd.DataFrame({"value": [1.0, 2.0], "attack_type": ["normal", "fdi"]}),
            pd.Series(["normal", "fdi"]),
        )


def test_multiclass_metrics_report_macro_and_per_class_results():
    from iot_sensor_integrity.evaluation.metrics import multiclass_metrics

    result = multiclass_metrics(
        ["normal", "fdi", "replay", "fdi"],
        ["normal", "fdi", "fdi", "fdi"],
    )
    assert result["accuracy"] == 0.75
    assert result["macro_f1"] < result["weighted_f1"]
    assert result["confusion_matrix"] == [[2, 0, 0], [0, 1, 0], [1, 0, 0]]
    assert result["per_class"]["replay"]["recall"] == 0.0


def test_multiclass_metrics_reject_misaligned_inputs():
    from iot_sensor_integrity.evaluation.metrics import multiclass_metrics

    with pytest.raises(ValueError):
        multiclass_metrics(["normal"], ["normal", "fdi"])

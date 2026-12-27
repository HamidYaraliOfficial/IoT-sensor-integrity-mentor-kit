"""Leakage-aware leave-one-capture-out supervised HAI 21.03 benchmark.

Each outer fold withholds one complete labelled capture. Three supervised
classifiers are fitted on the other four captures. Held-out labels are accessed
only after every prediction for that fold has been frozen.

Feature selection uses only the normal-only train1 schema and source coverage.
Feature transforms, including imputation and scaling, are fitted on the four
training captures only. No target-capture label or score is used for tuning.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from eTaPR_pkg import etapr
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_ics_attack_benchmark import (
    DATASET_CITATION,
    DATASET_COMMIT,
    DATASET_LICENSE,
    DATASET_NAME,
    DATASET_VERSION,
    binary_labels,
    estimate_sampling_period,
    parse_times,
    resolve_columns,
)

PROCESSES = ("P1", "P2", "P3", "P4")
EXPECTED_TESTS = tuple(f"test{i}.csv.gz" for i in range(1, 6))
MODEL_NAMES = (
    "always_normal",
    "logistic_regression",
    "random_forest",
    "hist_gradient_boosting",
)
DEFAULT_THRESHOLDS = (0.25, 0.50, 0.75)
DEFAULT_INNER_FPR_BUDGETS = (0.005, 0.01, 0.02)
DEFAULT_FEATURE_BUDGET = 8
RANDOM_STATE = 20261225


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _feature_candidates(columns: list[str], process: str) -> list[str]:
    prefix = process.casefold() + "_"
    excluded = {"attack", "attack_p1", "attack_p2", "attack_p3"}
    return [
        str(column)
        for column in columns
        if str(column).casefold().startswith(prefix)
        and str(column).casefold() not in excluded
    ]


def _select_source_features(source_path: Path, feature_budget: int) -> dict[str, list[str]]:
    """Select source-order process tags using only normal-only train1."""
    header = list(pd.read_csv(source_path, compression="gzip", nrows=0).columns)
    candidates = {
        process: _feature_candidates(header, process)
        for process in PROCESSES
    }
    flat = list(dict.fromkeys(
        column for columns in candidates.values() for column in columns
    ))
    if not flat:
        raise ValueError("train1 contains no process-prefixed sensor columns")
    source = pd.read_csv(source_path, compression="gzip", usecols=flat)
    selected: dict[str, list[str]] = {}
    for process, columns in candidates.items():
        valid: list[str] = []
        for column in columns:
            values = pd.to_numeric(source[column], errors="coerce").to_numpy(dtype=float)
            finite_fraction = float(np.isfinite(values).mean()) if values.size else 0.0
            if finite_fraction >= 0.99 and np.isfinite(values).any():
                valid.append(column)
        selected[process] = valid[:feature_budget]
        if len(selected[process]) < 2:
            raise ValueError(
                f"{process} has only {len(selected[process])} usable train1 features"
            )
    return selected


def _load_capture(
    path: Path, selected: dict[str, list[str]]
) -> tuple[pd.DataFrame, dict[str, str]]:
    header = list(pd.read_csv(path, compression="gzip", nrows=0).columns)
    time_column, _global_label, label_columns = resolve_columns(
        pd.DataFrame(columns=header)
    )
    feature_columns = list(dict.fromkeys(
        column for columns in selected.values() for column in columns
    ))
    available = [column for column in feature_columns if column in header]
    usecols = list(dict.fromkeys([time_column, *label_columns.values(), *available]))
    frame = pd.read_csv(path, compression="gzip", usecols=usecols)
    for column in feature_columns:
        if column not in frame.columns:
            frame[column] = np.nan
    frame["_timestamp"] = parse_times(
        frame[time_column], f"{path.name}.{time_column}"
    )
    frame = frame.sort_values("_timestamp", kind="stable").reset_index(drop=True)
    return frame, label_columns


def _causal_features(
    frame: pd.DataFrame,
    columns: list[str],
    *,
    max_gap_seconds: float,
) -> np.ndarray:
    """Current values plus within-capture first differences; no future rows."""
    values = frame[columns].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=float)
    differences = np.full_like(values, np.nan, dtype=float)
    if len(values):
        differences[0] = 0.0
        if len(values) > 1:
            differences[1:] = values[1:] - values[:-1]
            gaps = frame["_timestamp"].diff().dt.total_seconds().to_numpy(dtype=float)
            reset = np.flatnonzero(
                np.isfinite(gaps) & (gaps > max_gap_seconds)
            )
            if reset.size:
                differences[reset] = 0.0
    return np.concatenate([values, differences], axis=1)


def _event_ids(
    labels: np.ndarray,
    timestamps: pd.Series,
    *,
    prefix: str,
    max_gap_seconds: float,
) -> list[str | None]:
    ids: list[str | None] = [None] * len(labels)
    current_id: str | None = None
    counter = 0
    for index, positive in enumerate(labels):
        if not positive:
            current_id = None
            continue
        new_event = current_id is None
        if index > 0 and labels[index - 1]:
            gap = (
                timestamps.iloc[index] - timestamps.iloc[index - 1]
            ).total_seconds()
            new_event = not (0.0 <= gap <= max_gap_seconds)
        if new_event:
            counter += 1
            current_id = f"{prefix}-{counter:05d}"
        ids[index] = current_id
    return ids


def _new_estimator(
    name: str,
    *,
    rf_trees: int,
    hgb_iterations: int,
    seed: int,
) -> Any:
    if name == "logistic_regression":
        return LogisticRegression(
            C=1.0,
            class_weight="balanced",
            max_iter=500,
            solver="lbfgs",
        )
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=rf_trees,
            max_depth=18,
            min_samples_leaf=10,
            max_features="sqrt",
            class_weight="balanced_subsample",
            n_jobs=2,
            random_state=seed,
        )
    if name == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(
            learning_rate=0.08,
            max_iter=hgb_iterations,
            max_leaf_nodes=31,
            min_samples_leaf=40,
            l2_regularization=1.0,
            class_weight="balanced",
            early_stopping=False,
            random_state=seed,
        )
    raise ValueError(f"unknown supervised estimator: {name}")


def _inner_oof_normal_thresholds(
    model_name: str,
    process: str,
    training_captures: list[str],
    loaded: dict[str, tuple[pd.DataFrame, dict[str, str], Path]],
    feature_columns: list[str],
    *,
    rf_trees: int,
    hgb_iterations: int,
    seed: int,
    fpr_budgets: tuple[float, ...],
) -> tuple[dict[float, float], dict[str, Any]]:
    """Cross-fit model scores on normal rows from inner held-out captures only.

    Each capture in the outer training set is held out once for inner validation.
    Its positive labels are not used in threshold selection; its normal labels
    only identify which out-of-fold scores form the calibration distribution.
    """
    normal_score_parts: list[np.ndarray] = []
    per_capture_counts: dict[str, int] = {}
    for inner_index, validation_name in enumerate(training_captures):
        inner_training = [
            name for name in training_captures if name != validation_name
        ]
        train_feature_parts: list[np.ndarray] = []
        train_label_parts: list[np.ndarray] = []
        for capture_name in inner_training:
            frame, label_columns, _path = loaded[capture_name]
            _sampling, max_gap = estimate_sampling_period(frame["_timestamp"])
            train_feature_parts.append(_causal_features(
                frame,
                feature_columns,
                max_gap_seconds=max_gap,
            ))
            train_label_parts.append(binary_labels(
                frame[label_columns[process]],
                f"{capture_name}.{label_columns[process]}",
            ))
        x_train_raw = np.vstack(train_feature_parts)
        y_train = np.concatenate(train_label_parts)
        if np.unique(y_train).size != 2:
            raise ValueError(
                f"{process} inner training split must contain both classes; "
                f"validation_capture={validation_name}, "
                f"positives={int(y_train.sum())}"
            )

        validation_frame, validation_labels, _path = loaded[validation_name]
        _sampling, validation_gap = estimate_sampling_period(
            validation_frame["_timestamp"]
        )
        x_validation_raw = _causal_features(
            validation_frame,
            feature_columns,
            max_gap_seconds=validation_gap,
        )
        imputer = SimpleImputer(
            strategy="median",
            add_indicator=True,
            keep_empty_features=True,
        )
        x_train = imputer.fit_transform(x_train_raw)
        x_validation = imputer.transform(x_validation_raw)
        if model_name == "logistic_regression":
            scaler = StandardScaler()
            x_train = scaler.fit_transform(x_train)
            x_validation = scaler.transform(x_validation)
        estimator = _new_estimator(
            model_name,
            rf_trees=rf_trees,
            hgb_iterations=hgb_iterations,
            seed=seed + inner_index + 1,
        )
        estimator.fit(x_train, y_train)
        probabilities = estimator.predict_proba(x_validation)[:, 1]
        validation_y = binary_labels(
            validation_frame[validation_labels[process]],
            f"{validation_name}.{validation_labels[process]}",
        )
        normal_scores = probabilities[validation_y == 0]
        if normal_scores.size == 0:
            raise ValueError(
                f"{validation_name}.{process} has no normal rows for inner calibration"
            )
        normal_score_parts.append(normal_scores.astype(float, copy=False))
        per_capture_counts[validation_name] = int(normal_scores.size)

    pooled_normal_scores = np.concatenate(normal_score_parts)
    if pooled_normal_scores.size == 0 or not np.isfinite(pooled_normal_scores).all():
        raise ValueError("inner out-of-fold normal score pool is empty or non-finite")

    thresholds: dict[float, float] = {}
    diagnostics: dict[str, Any] = {}
    for budget in fpr_budgets:
        threshold = float(np.quantile(
            pooled_normal_scores,
            1.0 - budget,
            method="higher",
        ))
        observed = float(np.mean(pooled_normal_scores > threshold))
        thresholds[budget] = threshold
        diagnostics[f"{budget:.4f}"] = {
            "threshold": threshold,
            "normal_score_count": int(pooled_normal_scores.size),
            "observed_inner_normal_fpr": observed,
            "validation_normal_rows_by_capture": per_capture_counts,
            "quantile_method": "higher",
            "comparison_operator": ">",
        }
    return thresholds, {
        "normal_score_count": int(pooled_normal_scores.size),
        "validation_normal_rows_by_capture": per_capture_counts,
        "budgets": diagnostics,
        "inner_validation_anomaly_labels_used_for_threshold": False,
    }


def _inner_method_name(model_name: str, budget: float) -> str:
    budget_code = int(round(budget * 10000))
    return f"{model_name}_inner_normal_fpr_{budget_code:04d}"


def _method_metadata(
    method: str,
    *,
    fixed_method_info: dict[str, dict[str, Any]],
    nested_method_info: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    if method == "always_normal":
        return {
            "model": "always_normal",
            "probability_threshold": None,
            "threshold_policy": "not_applicable_negative_control",
            "inner_normal_fpr_budget": None,
        }
    if method in fixed_method_info:
        return fixed_method_info[method]
    if method in nested_method_info:
        return nested_method_info[method]
    raise KeyError(f"unknown HAI supervised method: {method}")


def _write_csv(
    path: Path,
    rows: list[dict[str, Any]],
    fieldnames: list[str] | None = None,
) -> None:
    if not rows and fieldnames is None:
        raise ValueError(f"cannot write empty table without a schema: {path.name}")
    columns = fieldnames or list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def run_experiment(
    source_train_path: Path,
    target_paths: list[Path],
    output_dir: Path,
    *,
    feature_budget: int = DEFAULT_FEATURE_BUDGET,
    thresholds: tuple[float, ...] = DEFAULT_THRESHOLDS,
    inner_fpr_budgets: tuple[float, ...] = DEFAULT_INNER_FPR_BUDGETS,
    rf_trees: int = 120,
    hgb_iterations: int = 100,
) -> dict[str, Any]:
    started = time.perf_counter()
    source_path = source_train_path.expanduser().resolve()
    targets = [path.expanduser().resolve() for path in target_paths]
    if not source_path.is_file() or any(not path.is_file() for path in targets):
        raise FileNotFoundError(
            "official normal-only train1 and five labelled HAI captures are required"
        )
    if not 2 <= feature_budget <= 16:
        raise ValueError("feature_budget must be between 2 and 16")
    if rf_trees < 10 or hgb_iterations < 10:
        raise ValueError("rf_trees and hgb_iterations must each be at least 10")
    if (
        not thresholds
        or tuple(sorted(set(thresholds))) != thresholds
        or any(not 0.0 < value < 1.0 for value in thresholds)
    ):
        raise ValueError("thresholds must be unique, ascending probabilities in (0, 1)")
    if (
        not inner_fpr_budgets
        or tuple(sorted(set(inner_fpr_budgets))) != inner_fpr_budgets
        or any(not 0.0 < value < 0.25 for value in inner_fpr_budgets)
    ):
        raise ValueError(
            "inner_fpr_budgets must be unique, ascending values in (0, 0.25)"
        )
    names = [path.name for path in targets]
    if len(set(names)) != len(names) or sorted(names) != sorted(EXPECTED_TESTS):
        raise ValueError(f"exactly test1.csv.gz through test5.csv.gz are required: {EXPECTED_TESTS}")

    # Feature selection is based on the normal-only source schema and values only.
    selected = _select_source_features(source_path, feature_budget)
    loaded: dict[str, tuple[pd.DataFrame, dict[str, str], Path]] = {}
    capture_metadata: list[dict[str, Any]] = []
    for path in targets:
        frame, label_columns = _load_capture(path, selected)
        loaded[path.name] = (frame, label_columns, path)
        capture_metadata.append({
            "capture": path.name,
            "rows": int(len(frame)),
            "start": frame["_timestamp"].min().isoformat(),
            "end": frame["_timestamp"].max().isoformat(),
            "sha256": sha256_file(path),
        })

    result_rows: list[dict[str, Any]] = []
    process_rows: list[dict[str, Any]] = []
    event_match_rows: list[dict[str, Any]] = []
    inner_calibration_rows: list[dict[str, Any]] = []
    fold_rows: list[dict[str, Any]] = []
    learned_names = MODEL_NAMES[1:]
    fixed_method_info: dict[str, dict[str, Any]] = {}
    for model_name in learned_names:
        for threshold in thresholds:
            method = f"{model_name}_p{int(round(threshold * 100)):02d}"
            fixed_method_info[method] = {
                "model": model_name,
                "probability_threshold": float(threshold),
                "inner_normal_fpr_budget": None,
                "threshold_policy": "fixed_predeclared_probability_threshold",
                "threshold_comparison_operator": ">=",
            }
    nested_method_info: dict[str, dict[str, Any]] = {}
    for model_name in learned_names:
        for budget in inner_fpr_budgets:
            method = _inner_method_name(model_name, budget)
            nested_method_info[method] = {
                "model": model_name,
                "probability_threshold": None,
                "inner_normal_fpr_budget": float(budget),
                "threshold_policy": "inner_leave_one_capture_out_normal_score_quantile",
                "threshold_comparison_operator": ">",
            }
    method_names = [*fixed_method_info, *nested_method_info]

    for held_out in EXPECTED_TESTS:
        training_captures = [name for name in EXPECTED_TESTS if name != held_out]
        test_frame, test_label_columns, _test_path = loaded[held_out]
        timestamps = test_frame["_timestamp"]
        _sampling_period, max_gap = estimate_sampling_period(timestamps)

        # Build every outer-fold prediction before reading the held-out labels.
        prediction_by_method: dict[str, dict[str, np.ndarray]] = {
            method: {} for method in method_names
        }
        score_by_model: dict[str, dict[str, np.ndarray]] = {
            model: {} for model in learned_names
        }
        nested_thresholds_by_method: dict[str, dict[str, float]] = {
            method: {} for method in nested_method_info
        }
        nested_calibration_diagnostics: dict[str, dict[str, Any]] = {}

        for process_index, process in enumerate(PROCESSES):
            feature_columns = selected[process]
            train_features: list[np.ndarray] = []
            train_labels: list[np.ndarray] = []
            for capture_name in training_captures:
                frame, label_columns, _path = loaded[capture_name]
                _sampling, train_max_gap = estimate_sampling_period(frame["_timestamp"])
                train_features.append(_causal_features(
                    frame,
                    feature_columns,
                    max_gap_seconds=train_max_gap,
                ))
                train_labels.append(binary_labels(
                    frame[label_columns[process]],
                    f"{capture_name}.{label_columns[process]}",
                ))
            x_train_raw = np.vstack(train_features)
            y_train = np.concatenate(train_labels)
            if np.unique(y_train).size != 2:
                raise ValueError(
                    f"{process} training folds must contain both classes; "
                    f"held_out={held_out}, positives={int(y_train.sum())}"
                )
            x_test_raw = _causal_features(
                test_frame,
                feature_columns,
                max_gap_seconds=max_gap,
            )

            # Inner OOF calibration uses only normal-labelled validation rows.
            # The outer held-out capture is not passed to this calibration routine.
            nested_calibration_diagnostics[process] = {}
            thresholds_by_model: dict[str, dict[float, float]] = {}
            for model_index, model_name in enumerate(learned_names):
                selected_thresholds, diagnostics = _inner_oof_normal_thresholds(
                    model_name,
                    process,
                    training_captures,
                    loaded,
                    feature_columns,
                    rf_trees=rf_trees,
                    hgb_iterations=hgb_iterations,
                    seed=RANDOM_STATE + process_index * 1000 + model_index * 100,
                    fpr_budgets=inner_fpr_budgets,
                )
                thresholds_by_model[model_name] = selected_thresholds
                nested_calibration_diagnostics[process][model_name] = diagnostics
                for budget, threshold in selected_thresholds.items():
                    budget_key = f"{budget:.4f}"
                    detail = diagnostics["budgets"][budget_key]
                    inner_calibration_rows.append({
                        "outer_held_out_capture": held_out,
                        "process": process,
                        "model": model_name,
                        "nominal_inner_normal_fpr_budget": float(budget),
                        "calibrated_probability_threshold": float(threshold),
                        "inner_normal_score_count": int(detail["normal_score_count"]),
                        "observed_inner_normal_fpr": float(detail["observed_inner_normal_fpr"]),
                        "validation_normal_rows_by_capture": json.dumps(
                            detail["validation_normal_rows_by_capture"], sort_keys=True
                        ),
                        "quantile_method": detail["quantile_method"],
                        "comparison_operator": detail["comparison_operator"],
                        "inner_validation_anomaly_labels_used_for_threshold": False,
                        "outer_held_out_labels_used_for_threshold": False,
                    })

            imputer = SimpleImputer(
                strategy="median",
                add_indicator=True,
                keep_empty_features=True,
            )
            x_train_imputed = imputer.fit_transform(x_train_raw)
            x_test_imputed = imputer.transform(x_test_raw)

            for model_index, model_name in enumerate(learned_names):
                if model_name == "logistic_regression":
                    scaler = StandardScaler()
                    model_x_train = scaler.fit_transform(x_train_imputed)
                    model_x_test = scaler.transform(x_test_imputed)
                else:
                    model_x_train = x_train_imputed
                    model_x_test = x_test_imputed
                estimator = _new_estimator(
                    model_name,
                    rf_trees=rf_trees,
                    hgb_iterations=hgb_iterations,
                    seed=RANDOM_STATE + process_index * 100 + model_index,
                )
                estimator.fit(model_x_train, y_train)
                probabilities = estimator.predict_proba(model_x_test)[:, 1]
                score_by_model[model_name][process] = probabilities
                for threshold in thresholds:
                    method = f"{model_name}_p{int(round(threshold * 100)):02d}"
                    prediction_by_method[method][process] = (
                        probabilities >= threshold
                    ).astype(np.int8)
                for budget, threshold in thresholds_by_model[model_name].items():
                    method = _inner_method_name(model_name, budget)
                    nested_thresholds_by_method[method][process] = threshold
                    prediction_by_method[method][process] = (
                        probabilities > threshold
                    ).astype(np.int8)

        prediction_by_method["always_normal"] = {
            process: np.zeros(len(test_frame), dtype=np.int8)
            for process in PROCESSES
        }
        # Held-out labels are accessed only after all model predictions are frozen.
        labels_by_process = {
            process: binary_labels(
                test_frame[test_label_columns[process]],
                f"{held_out}.{test_label_columns[process]}",
            )
            for process in PROCESSES
        }
        fold_rows.append({
            "held_out_capture": held_out,
            "training_captures": training_captures,
            "training_capture_count": len(training_captures),
            "inner_normal_calibration": nested_calibration_diagnostics,
            "inner_validation_anomaly_labels_used_for_threshold": False,
            "held_out_labels_used_for_fit_or_threshold": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
        })

        fold_methods = ["always_normal", *method_names]
        for method in fold_methods:
            method_info = _method_metadata(
                method,
                fixed_method_info=fixed_method_info,
                nested_method_info=nested_method_info,
            )
            y_true_parts: list[np.ndarray] = []
            y_pred_parts: list[np.ndarray] = []
            score_parts: list[np.ndarray] = []
            total_event_count = 0
            total_predicted_events = 0
            total_detected_events = 0
            total_missed_events = 0
            total_false_alarm_events = 0
            total_normal_hours = 0.0
            etapr_scores: list[float] = []

            for process in PROCESSES:
                y_true = labels_by_process[process]
                y_pred = prediction_by_method[method][process]
                y_true_parts.append(y_true)
                y_pred_parts.append(y_pred)
                if method == "always_normal":
                    probabilities = np.zeros(len(test_frame), dtype=float)
                else:
                    probabilities = score_by_model[method_info["model"]][process]
                score_parts.append(probabilities)

                event_frame = pd.DataFrame({
                    "sensor_id": [process] * len(test_frame),
                    "event_time": timestamps.to_numpy(),
                    "attack_event_id": _event_ids(
                        y_true,
                        timestamps,
                        prefix=f"{held_out.removesuffix('.csv.gz')}-{process}",
                        max_gap_seconds=max_gap,
                    ),
                    "label": y_true,
                })
                event = event_metrics(
                    event_frame,
                    y_pred,
                    tolerance_seconds=0.0,
                    merge_gap_seconds=max_gap,
                )
                total_event_count += int(event["event_count"])
                total_predicted_events += int(event["predicted_event_count"])
                total_detected_events += int(event["detected_events"])
                total_missed_events += int(event["missed_events"])
                total_false_alarm_events += int(event["false_alarm_events"])
                total_normal_hours += float(
                    event["normal_observation_sensor_hours"]
                )

                if y_true.any() and y_pred.any():
                    etapr_score = float(etapr.evaluate_w_streams(
                        y_true.tolist(),
                        y_pred.tolist(),
                        theta_p=0.5,
                        theta_r=0.1,
                        delta=0.0,
                    )["f1"])
                    etapr_scores.append(etapr_score)
                elif y_true.any():
                    # eTaPR 22.6.1 does not accept an empty predicted-range set.
                    etapr_score = 0.0
                    etapr_scores.append(etapr_score)
                else:
                    etapr_score = None

                point = point_metrics(y_true, y_pred)
                process_threshold = (
                    None
                    if method == "always_normal"
                    else (
                        nested_thresholds_by_method[method][process]
                        if method in nested_method_info
                        else float(method_info["probability_threshold"])
                    )
                )
                process_rows.append({
                    "capture": held_out,
                    "method": method,
                    "model": method_info["model"],
                    "probability_threshold": process_threshold,
                    "inner_normal_fpr_budget": method_info["inner_normal_fpr_budget"],
                    "threshold_policy": method_info["threshold_policy"],
                    "threshold_comparison_operator": method_info.get("threshold_comparison_operator"),
                    "process": process,
                    "feature_dimension": len(selected[process]),
                    "selected_features": json.dumps(selected[process], ensure_ascii=False),
                    "attack_rows": int(y_true.sum()),
                    "predicted_positive_rows": int(y_pred.sum()),
                    **point,
                    "event_count": int(event["event_count"]),
                    "predicted_event_count": int(event["predicted_event_count"]),
                    "detected_events": int(event["detected_events"]),
                    "missed_events": int(event["missed_events"]),
                    "false_alarm_events": int(event["false_alarm_events"]),
                    "event_precision": float(event["event_precision"]),
                    "event_recall": float(event["event_recall"]),
                    "event_f1": float(event["event_f1"]),
                    "mean_detection_delay_seconds": float(event["mean_detection_delay_seconds"]),
                    "eTaPR_f1": etapr_score,
                    "false_alarms_per_process_hour": float(event["false_alarms_per_sensor_hour"]),
                    "held_out_labels_used_for_fit_or_prediction": False,
                })
                event_match_rows.extend(
                    {"capture": held_out, "method": method, "process": process, **item}
                    for item in event["event_matches"]
                )

            all_true = np.concatenate(y_true_parts)
            all_pred = np.concatenate(y_pred_parts)
            all_scores = np.concatenate(score_parts)
            point = point_metrics(all_true, all_pred)
            event_precision = (
                total_detected_events / total_predicted_events
                if total_predicted_events else 0.0
            )
            event_recall = (
                total_detected_events / total_event_count
                if total_event_count else 0.0
            )
            event_f1 = (
                2 * event_precision * event_recall / (event_precision + event_recall)
                if event_precision + event_recall else 0.0
            )
            model_name = method_info["model"]
            threshold = method_info["probability_threshold"]
            per_process_thresholds = {
                process: (
                    None if method == "always_normal"
                    else (
                        nested_thresholds_by_method[method][process]
                        if method in nested_method_info
                        else float(method_info["probability_threshold"])
                    )
                )
                for process in PROCESSES
            }
            result_rows.append({
                "capture": held_out,
                "method": method,
                "model": model_name,
                "feature_budget": feature_budget,
                "feature_dimensions": json.dumps({
                    process: len(selected[process]) for process in PROCESSES
                }, sort_keys=True),
                "training_capture_count": len(training_captures),
                "training_capture_names": json.dumps(training_captures),
                "probability_threshold": threshold,
                "probability_thresholds_by_process": json.dumps(per_process_thresholds, sort_keys=True),
                "inner_normal_fpr_budget": method_info["inner_normal_fpr_budget"],
                "predicted_positive_rows": int(all_pred.sum()),
                "threshold_policy": method_info["threshold_policy"],
                "threshold_comparison_operator": method_info.get("threshold_comparison_operator"),
                **point,
                "event_count": total_event_count,
                "predicted_event_count": total_predicted_events,
                "detected_events": total_detected_events,
                "missed_events": total_missed_events,
                "false_alarm_events": total_false_alarm_events,
                "event_precision": event_precision,
                "event_recall": event_recall,
                "event_f1": event_f1,
                "eTaPR_macro_f1": float(np.mean(etapr_scores)) if etapr_scores else None,
                "eTaPR_process_count": len(etapr_scores),
                "false_alarms_per_process_hour": (
                    total_false_alarm_events / total_normal_hours
                    if total_normal_hours else 0.0
                ),
                "normal_observation_process_hours": total_normal_hours,
                "average_precision": (
                    float(average_precision_score(all_true, all_scores))
                    if np.unique(all_true).size == 2 else None
                ),
                "roc_auc": (
                    float(roc_auc_score(all_true, all_scores))
                    if np.unique(all_true).size == 2 else None
                ),
                "attack_prevalence": float(np.mean(all_true)),
                "held_out_labels_used_for_fit_or_threshold": False,
                "held_out_labels_used_for_prediction": False,
                "held_out_labels_used_for_scoring_only": True,
            })

    # Fixed operating points, inner OOF-calibrated operating points and one negative control.
    expected_results = (
        len(fixed_method_info) + len(nested_method_info) + 1
    ) * len(EXPECTED_TESTS)
    if len(result_rows) != expected_results:
        raise AssertionError("incomplete model/threshold/capture coverage")
    if len(process_rows) != expected_results * len(PROCESSES):
        raise AssertionError("incomplete process/capture/model coverage")
    if any(row["held_out_labels_used_for_fit_or_threshold"] for row in result_rows):
        raise AssertionError("held-out labels were used for fitting or threshold selection")
    if any(row["held_out_labels_used_for_prediction"] for row in result_rows):
        raise AssertionError("held-out labels were used to produce predictions")
    if any(fold["inner_validation_anomaly_labels_used_for_threshold"] for fold in fold_rows):
        raise AssertionError("inner validation anomaly labels were used for threshold selection")
    if any(row["predicted_positive_rows"] for row in result_rows if row["method"] == "always_normal"):
        raise AssertionError("always-normal negative control emitted positive predictions")

    metric_names = (
        "precision",
        "recall",
        "f1",
        "false_positive_rate",
        "event_precision",
        "event_recall",
        "event_f1",
        "eTaPR_macro_f1",
        "false_alarms_per_process_hour",
        "average_precision",
        "roc_auc",
    )
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in result_rows:
        grouped.setdefault(row["method"], []).append(row)
    cross_capture_summary: list[dict[str, Any]] = []
    for method, rows in sorted(grouped.items()):
        entry: dict[str, Any] = {
            "method": method,
            "model": rows[0]["model"],
            "probability_threshold": rows[0]["probability_threshold"],
            "probability_thresholds_by_capture": json.dumps({
                row["capture"]: json.loads(row["probability_thresholds_by_process"])
                for row in rows
            }, sort_keys=True),
            "inner_normal_fpr_budget": rows[0]["inner_normal_fpr_budget"],
            "threshold_policy": rows[0]["threshold_policy"],
            "capture_count": len(rows),
            "statistic_type": "unweighted descriptive mean and sample SD across five held-out captures; not a confidence interval",
        }
        for metric in metric_names:
            values = [
                float(row[metric]) for row in rows if row[metric] is not None
            ]
            entry[f"{metric}_mean"] = statistics.mean(values) if values else None
            entry[f"{metric}_sample_sd"] = (
                statistics.stdev(values) if len(values) > 1 else None
            )
        cross_capture_summary.append(entry)

    root = output_dir.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    _write_csv(root / "hai_loco_supervised_results.csv", result_rows)
    _write_csv(root / "hai_loco_supervised_process_metrics.csv", process_rows)
    _write_csv(
        root / "hai_loco_supervised_inner_calibration.csv",
        inner_calibration_rows,
    )
    _write_csv(
        root / "hai_loco_supervised_event_matches.csv",
        event_match_rows,
        fieldnames=[
            "capture",
            "method",
            "process",
            "event_id",
            "sensor_id",
            "scenario_id",
            "predicted_sensor_id",
            "actual_attack_type",
            "predicted_attack_type",
            "attack_type_correct",
            "sensor_id_correct",
            "detection_delay_seconds",
            "receive_event_start",
            "receive_event_end",
            "device_event_start",
            "device_event_end",
            "predicted_event_start",
            "predicted_event_end",
            "start_boundary_error_seconds",
            "end_boundary_error_seconds",
        ],
    )
    _write_csv(
        root / "hai_loco_supervised_cross_capture_summary.csv",
        cross_capture_summary,
    )

    report_lines = [
        "# HAI 21.03 — Leave-One-Capture-Out Supervised Evaluation",
        "",
        "**Protocol:** five-fold outer capture holdout. In each fold, the four non-held-out labelled captures train the models. The complete held-out capture is used for scoring only after all predictions are frozen. No held-out row or label enters fitting, imputation, scaling or threshold selection.",
        "",
        f"- Dataset: {DATASET_NAME}, version {DATASET_VERSION}, pinned commit {DATASET_COMMIT}.",
        f"- Licence: {DATASET_LICENSE}; attribution and ShareAlike obligations apply.",
        f"- Source-only feature rule: first {feature_budget} numeric process-prefixed tags in original normal-only train1 column order with at least 99% finite source coverage.",
        "- Features: current sensor values and causal first differences; gap boundaries reset the first difference.",
        "- Imputation: median values and missingness indicators fitted on the four training captures only.",
        "- Models: class-weighted Logistic Regression, Random Forest and HistGradientBoosting; always-normal negative control.",
        f"- Fixed probability thresholds: {', '.join(f'{value:.2f}' for value in thresholds)}.",
        f"- Additional nested operating points: inner leave-one-training-capture-out calibration on normal-labelled validation rows only, with nominal FPR budgets {', '.join(f'{value:.3%}' for value in inner_fpr_budgets)}; strict greater-than score comparison.",
        "- Inner validation attack labels are not used to select the thresholds; the outer held-out capture is not passed into the calibration routine.",
        "- Training labels: publisher-provided labels from the four non-held-out captures only.",
        "",
        "## Cross-capture descriptive results",
        "",
        "| Method | Threshold | Point F1 | Recall | FPR | Event F1 | eTaPR F1 | PR-AUC | ROC-AUC | False alarms/process-hour |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in cross_capture_summary:
        values = [
            row["f1_mean"],
            row["recall_mean"],
            row["false_positive_rate_mean"],
            row["event_f1_mean"],
            row["eTaPR_macro_f1_mean"],
            row["average_precision_mean"],
            row["roc_auc_mean"],
            row["false_alarms_per_process_hour_mean"],
        ]
        threshold_text = (
            f"inner OOF FPR {row['inner_normal_fpr_budget']:.1%}"
            if row["inner_normal_fpr_budget"] is not None
            else ("—" if row["probability_threshold"] is None else f"{row['probability_threshold']:.2f}")
        )
        report_lines.append(
            f"| {row['method']} | {threshold_text} | "
            + " | ".join(
                "N/A" if value is None else f"{value:.4f}"
                for value in values
            )
            + " |"
        )
    report_lines.extend([
        "",
        "All five outer folds reuse the same five HAI files from one HIL-based testbed. Cross-capture means and sample SDs are descriptive; they are not confidence intervals and do not imply independent-site generalization.",
        "",
        "## Scientific boundaries",
        "",
        "- This is a supervised classification experiment and must be reported separately from the normal-only novelty-detection experiment.",
        "- Four target-capture label sets are available to each outer-fold model; the fifth capture is fully withheld and used only for scoring.",
        "- Feature selection is based on the normal-only train1 schema and numeric coverage; missing target columns are imputed from training-fold medians.",
        "- Fixed thresholds are predeclared; inner OOF thresholds are derived from normal-labelled validation rows within the four training captures only. No outer held-out labels enter either threshold policy.",
        "- P1/P2/P3 use publisher process labels; P4 uses the publisher global attack label. P4 may overlap process-specific streams.",
        "- The five captures share one HIL-based testbed. This does not establish cross-plant, cross-vendor or field deployment effectiveness.",
        "- The benchmark does not classify attack families and does not support a production-readiness claim.",
        "",
        "## Dataset citation",
        "",
        DATASET_CITATION,
        "",
    ])
    report_path = root / "hai_loco_supervised_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    learned_rows = [row for row in result_rows if row["model"] != "always_normal"]
    labels = [
        (
            f"{row['model'].replace('_', ' ')}\ninner {row['inner_normal_fpr_budget']:.1%}\n{row['capture']}"
            if row["inner_normal_fpr_budget"] is not None
            else f"{row['model'].replace('_', ' ')}\n{row['probability_threshold']:.2f}\n{row['capture']}"
        )
        for row in learned_rows
    ]
    positions = np.arange(len(learned_rows))
    figure, axes = plt.subplots(1, 2, figsize=(18, 5.5), constrained_layout=True)
    axes[0].bar(positions, [row["f1"] for row in learned_rows])
    axes[0].set_xticks(positions, labels, rotation=70, ha="right", fontsize=6)
    axes[0].set_ylabel("Point F1")
    axes[0].set_title("Leave-one-capture-out point-level F1")
    axes[0].grid(axis="y", alpha=0.25)
    axes[1].bar(positions, [row["event_f1"] for row in learned_rows])
    axes[1].set_xticks(positions, labels, rotation=70, ha="right", fontsize=6)
    axes[1].set_ylabel("Event F1")
    axes[1].set_title("Leave-one-capture-out event-level F1")
    axes[1].grid(axis="y", alpha=0.25)
    figure_path = root / "hai_loco_supervised_comparison.png"
    figure.savefig(figure_path, dpi=300, bbox_inches="tight")
    plt.close(figure)

    elapsed = time.perf_counter() - started
    summary = {
        "experiment_id": "hai-21.03-leave-one-capture-out-supervised-v1",
        "status": "completed",
        "dataset": {
            "version": DATASET_VERSION,
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "source_capture": source_path.name,
            "source_sha256": sha256_file(source_path),
            "target_captures": capture_metadata,
            "target_capture_count": len(capture_metadata),
        },
        "protocol": {
            "outer_validation": "leave-one-complete-target-capture-out; five folds",
            "training_captures_per_fold": 4,
            "features": "source-order normal-only train1 features plus causal first differences",
            "imputation": "median and missingness indicators fitted on the four training captures only",
            "feature_budget": feature_budget,
            "selected_features": selected,
            "models": list(MODEL_NAMES),
            "probability_thresholds": list(thresholds),
            "inner_normal_fpr_budgets": list(inner_fpr_budgets),
            "threshold_selection": (
                "fixed predeclared probability thresholds plus cross-fitted normal-score quantiles; "
                "inner validation anomaly labels are not used; outer held-out labels are scoring-only"
            ),
            "inner_calibration": {
                "validation": "leave-one-training-capture-out over the four outer training captures",
                "score_pool": "only inner-validation rows labelled normal",
                "quantile_method": "higher",
                "comparison_operator": ">",
                "inner_validation_anomaly_labels_used_for_threshold": False,
            },
            "held_out_labels_used_for_fit_or_threshold": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
            "cross_capture_statistics": "unweighted descriptive mean and sample SD; not a confidence interval",
        },
        "folds": fold_rows,
        "results": result_rows,
        "process_metrics": process_rows,
        "inner_calibration": inner_calibration_rows,
        "cross_capture_summary": cross_capture_summary,
        "event_match_count": len(event_match_rows),
        "elapsed_seconds": elapsed,
        "environment": {
            "python": sys.version.split()[0],
            "platform": platform.platform(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": __import__("sklearn").__version__,
        },
        "limitations": [
            "Five HAI captures from one HIL-based testbed; no independent plant/site replication.",
            "Supervised training uses labels from four captures in each outer fold.",
            "Outer folds reuse the same five captures and are not independent replicates.",
            "Fixed probability thresholds are predeclared; nested thresholds use only inner-validation normal scores from the four outer training captures.",
            "Inner validation attack labels are not used for threshold selection; the outer held-out capture is not used for fitting, calibration or prediction.",
            "No attack-family classification or production-readiness claim.",
        ],
    }
    summary_path = root / "hai_loco_supervised_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    output_files = [
        root / "hai_loco_supervised_results.csv",
        root / "hai_loco_supervised_process_metrics.csv",
        root / "hai_loco_supervised_inner_calibration.csv",
        root / "hai_loco_supervised_event_matches.csv",
        root / "hai_loco_supervised_cross_capture_summary.csv",
        report_path,
        figure_path,
        summary_path,
    ]
    manifest = {
        "manifest_version": 1,
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "source_capture": {
            "name": source_path.name,
            "sha256": sha256_file(source_path),
        },
        "target_captures": [
            {
                "name": item["capture"],
                "sha256": item["sha256"],
                "rows": item["rows"],
            }
            for item in capture_metadata
        ],
        "artifacts": {
            path.name: {
                "size_bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in output_files
        },
        "created_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    manifest_path = root / "hai_loco_supervised_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    summary["manifest_sha256"] = sha256_file(manifest_path)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-train-csv-gz", type=Path, required=True)
    parser.add_argument("--target-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--feature-budget", type=int, default=DEFAULT_FEATURE_BUDGET)
    parser.add_argument("--thresholds", type=float, nargs="+", default=list(DEFAULT_THRESHOLDS))
    parser.add_argument(
        "--inner-fpr-budgets",
        type=float,
        nargs="+",
        default=list(DEFAULT_INNER_FPR_BUDGETS),
    )
    parser.add_argument("--rf-trees", type=int, default=120)
    parser.add_argument("--hgb-iterations", type=int, default=100)
    args = parser.parse_args()
    summary = run_experiment(
        args.source_train_csv_gz,
        args.target_csv_gz,
        args.output_dir,
        feature_budget=args.feature_budget,
        thresholds=tuple(args.thresholds),
        inner_fpr_budgets=tuple(args.inner_fpr_budgets),
        rf_trees=args.rf_trees,
        hgb_iterations=args.hgb_iterations,
    )
    print(json.dumps({
        "status": summary["status"],
        "capture_count": summary["dataset"]["target_capture_count"],
        "result_rows": len(summary["results"]),
        "process_metric_rows": len(summary["process_metrics"]),
        "elapsed_seconds": round(summary["elapsed_seconds"], 2),
        "manifest_sha256": summary["manifest_sha256"],
        "output_dir": str(args.output_dir),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

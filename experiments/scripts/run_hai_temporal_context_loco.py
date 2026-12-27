"""Leakage-controlled HAI 21.03 supervised capture-transfer benchmark.

P1-P3 use process-local telemetry. P4 uses the complete telemetry context because
its label is the publisher's global attack label. Features are causal: current
values, backward differences and trailing rolling statistics only. Feature
selection, imputation and model fitting use outer-training captures only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import statistics
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score

try:
    from eTaPR_pkg import etapr
except ImportError:  # unit tests may exercise all non-eTaPR metrics without the optional wheel
    etapr = None

from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics

DATASET_COMMIT = "2a814cebc9a66b06c9e5cd545e2d72e65d383737"
DATASET_LICENSE = "CC-BY-SA-4.0"
EXPECTED_TESTS = tuple(f"test{i}.csv.gz" for i in range(1, 6))
PROCESSES = ("P1", "P2", "P3", "P4")
MODELS = ("random_forest", "extra_trees", "hist_gradient_boosting")
THRESHOLDS = (0.25, 0.50, 0.75, 0.90)
RANDOM_STATE = 20261226
MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE = 12000


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"refusing to write an empty result table: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _resolve_columns(header: list[str]) -> tuple[str, str, dict[str, str]]:
    folded = {str(c).casefold(): str(c) for c in header}
    time_col = next((folded[x] for x in ("time", "timestamp", "datetime") if x in folded), None)
    global_label = folded.get("attack")
    labels = {p: folded.get(f"attack_{p.casefold()}") for p in PROCESSES[:3]}
    labels["P4"] = global_label
    missing = [p for p, c in labels.items() if c is None]
    if time_col is None or missing:
        raise ValueError(f"HAI header lacks time/global/process labels; missing={missing}")
    return time_col, global_label, labels


def _numeric_candidates(header: list[str]) -> list[str]:
    excluded = {"time", "timestamp", "datetime", "attack", "attack_p1", "attack_p2", "attack_p3"}
    return [
        str(c) for c in header
        if str(c).casefold() not in excluded
        and str(c).casefold().startswith(("p1_", "p2_", "p3_", "p4_"))
    ]


def _select_columns_from_normal_source(source_path: Path) -> dict[str, list[str]]:
    header = list(pd.read_csv(source_path, compression="gzip", nrows=0).columns)
    candidates = _numeric_candidates(header)
    source = pd.read_csv(source_path, compression="gzip", usecols=candidates)
    valid: list[str] = []
    for col in candidates:
        values = pd.to_numeric(source[col], errors="coerce").to_numpy(dtype=np.float32)
        if values.size and float(np.isfinite(values).mean()) >= 0.99:
            valid.append(col)
    selected = {
        process: [c for c in valid if c.casefold().startswith(process.casefold() + "_")]
        for process in PROCESSES[:3]
    }
    selected["P4_LOCAL"] = [c for c in valid if c.casefold().startswith("p4_")]
    # The publisher's global attack label is evaluated with the whole coupled telemetry context.
    selected["GLOBAL"] = valid
    for scope, cols in selected.items():
        if len(cols) < 2:
            raise ValueError(f"only {len(cols)} usable telemetry columns for {scope}")
    return selected


def _parse_timestamp(series: pd.Series, name: str) -> pd.Series:
    parsed = pd.to_datetime(series, utc=True, errors="coerce", format="mixed")
    if parsed.isna().any():
        raise ValueError(f"unparseable timestamps in {name}: {int(parsed.isna().sum())}")
    return parsed


def _load_capture(path: Path, selected: dict[str, list[str]]) -> tuple[pd.DataFrame, dict[str, str]]:
    header = list(pd.read_csv(path, compression="gzip", nrows=0).columns)
    time_col, _global, label_cols = _resolve_columns(header)
    all_features = list(dict.fromkeys(c for cols in selected.values() for c in cols))
    wanted = list(dict.fromkeys([time_col, *label_cols.values(), *all_features]))
    available = [c for c in wanted if c in header]
    frame = pd.read_csv(path, compression="gzip", usecols=available)
    for col in all_features:
        if col not in frame.columns:
            frame[col] = np.nan
    frame["_timestamp"] = _parse_timestamp(frame[time_col], f"{path.name}.{time_col}")
    return frame.sort_values("_timestamp", kind="stable").reset_index(drop=True), label_cols


def _labels(series: pd.Series, name: str) -> np.ndarray:
    y = pd.to_numeric(series, errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(y).all() or not np.isin(y, [0.0, 1.0]).all():
        raise ValueError(f"{name} must contain finite binary labels")
    return y.astype(np.int8)


def _max_gap(timestamps: pd.Series) -> float:
    gaps = timestamps.diff().dt.total_seconds().to_numpy(dtype=float)
    positive = gaps[np.isfinite(gaps) & (gaps > 0)]
    if positive.size == 0:
        return 1.0
    period = float(np.median(positive))
    return max(3.0 * period, period + 1.0)


def _causal_matrix(frame: pd.DataFrame, columns: list[str]) -> tuple[np.ndarray, list[str]]:
    """Build causal features and reset history at timestamp discontinuities."""
    base = frame[columns].apply(pd.to_numeric, errors="coerce").astype(np.float32)
    gaps = frame["_timestamp"].diff().dt.total_seconds().to_numpy(dtype=float)
    positive = gaps[np.isfinite(gaps) & (gaps > 0)]
    nominal = float(np.median(positive)) if positive.size else 1.0
    gap_limit = max(3.0 * nominal, nominal + 1.0)
    segment_ids = np.cumsum(np.isfinite(gaps) & (gaps > gap_limit))

    grouped = base.groupby(segment_ids, sort=False)
    features: list[pd.DataFrame] = [base]
    names = [f"level::{c}" for c in columns]

    delta1 = grouped.diff(1).fillna(0.0).astype(np.float32)
    features.append(delta1)
    names.extend(f"delta1::{c}" for c in columns)

    delta5 = grouped.diff(5).fillna(0.0).astype(np.float32)
    features.append(delta5)
    names.extend(f"delta5::{c}" for c in columns)

    for window in (5, 30):
        rolling = base.groupby(segment_ids, sort=False).rolling(
            window=window, min_periods=1
        )
        mean = rolling.mean().reset_index(level=0, drop=True).reindex(base.index)
        std = rolling.std(ddof=0).reset_index(level=0, drop=True).reindex(base.index)
        mean = mean.fillna(0.0).astype(np.float32)
        std = std.fillna(0.0).astype(np.float32)
        residual = (base - mean).astype(np.float32)
        features.extend((mean, std, residual))
        names.extend(f"roll{window}_mean::{c}" for c in columns)
        names.extend(f"roll{window}_std::{c}" for c in columns)
        names.extend(f"resid{window}::{c}" for c in columns)

    joined = pd.concat(features, axis=1)
    matrix = joined.to_numpy(dtype=np.float32, copy=True)
    if matrix.shape[1] != len(names):
        raise AssertionError("temporal feature names and matrix columns are misaligned")
    return matrix, names

def _level_matrix(frame: pd.DataFrame, columns: list[str]) -> tuple[np.ndarray, list[str]]:
    values = frame[columns].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float32)
    return values, [f"level::{column}" for column in columns]


def _variant_matrix(
    frame: pd.DataFrame,
    process: str,
    variant: str,
    selected: dict[str, list[str]],
) -> tuple[np.ndarray, list[str], str]:
    if process != "P4":
        columns = selected[process]
        return (*_causal_matrix(frame, columns), "process-local temporal")
    if variant in ("p4_local_level", "p4_local_temporal"):
        columns = selected["P4_LOCAL"]
        scope = "P4 HIL telemetry only"
    elif variant in ("global_level", "global_temporal"):
        columns = selected["GLOBAL"]
        scope = "all P1-P4 telemetry"
    else:
        raise ValueError(f"unknown P4 feature variant: {variant}")
    if variant.endswith("_level"):
        matrix, names = _level_matrix(frame, columns)
    else:
        matrix, names = _causal_matrix(frame, columns)
    return matrix, names, scope


def _make_model(name: str, seed: int):
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=220,
            max_depth=22,
            min_samples_leaf=5,
            max_features="sqrt",
            class_weight=None,
            n_jobs=2,
            random_state=seed,
        )
    if name == "extra_trees":
        return ExtraTreesClassifier(
            n_estimators=220,
            max_depth=24,
            min_samples_leaf=5,
            max_features="sqrt",
            class_weight=None,
            n_jobs=2,
            random_state=seed,
        )
    if name == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(
            learning_rate=0.06,
            max_iter=160,
            max_leaf_nodes=31,
            min_samples_leaf=60,
            l2_regularization=2.0,
            early_stopping=False,
            random_state=seed,
        )
    raise ValueError(f"unknown model: {name}")


def _balanced_training_indices(labels: np.ndarray, seed: int) -> np.ndarray:
    """Deterministic bounded sampling; a capture may contain only one class."""
    normal = np.flatnonzero(labels == 0)
    attack = np.flatnonzero(labels == 1)
    if len(normal) == 0 and len(attack) == 0:
        raise ValueError("an outer-training capture cannot be empty")
    rng = np.random.default_rng(seed)
    limit = MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE
    if len(normal) == 0:
        selected = rng.choice(attack, size=min(len(attack), limit), replace=False)
    elif len(attack) == 0:
        selected = rng.choice(normal, size=min(len(normal), limit), replace=False)
    else:
        per_class = min(len(normal), len(attack), limit)
        selected = np.concatenate((
            rng.choice(normal, size=per_class, replace=False),
            rng.choice(attack, size=per_class, replace=False),
        ))
    return np.sort(selected)


def _balanced_capture_weights(capture_names: list[str], y_parts: list[np.ndarray]) -> np.ndarray:
    weights = []
    for _name, labels in zip(capture_names, y_parts, strict=True):
        # Equal total weight per training capture before global class balancing.
        weights.append(np.full(labels.size, 1.0 / max(labels.size, 1), dtype=np.float64))
    base = np.concatenate(weights)
    y_all = np.concatenate(y_parts)
    class_mass = np.bincount(y_all, weights=base, minlength=2)
    if np.any(class_mass <= 0):
        raise ValueError("each outer-training process must contain both label classes")
    class_weights = np.where(y_all == 1, 0.5 / class_mass[1], 0.5 / class_mass[0])
    combined = base * class_weights
    return (combined / combined.mean()).astype(np.float32)


def _event_ids(labels: np.ndarray, timestamps: pd.Series, max_gap_seconds: float, prefix: str) -> list[str | None]:
    ids: list[str | None] = [None] * len(labels)
    current = None
    counter = 0
    for i, positive in enumerate(labels):
        if not positive:
            current = None
            continue
        start = i == 0 or not labels[i - 1]
        if i > 0 and labels[i - 1]:
            gap = (timestamps.iloc[i] - timestamps.iloc[i - 1]).total_seconds()
            start = not (0 <= gap <= max_gap_seconds)
        if start:
            counter += 1
            current = f"{prefix}-{counter:05d}"
        ids[i] = current
    return ids


def _evaluate_stream(
    capture: str,
    process: str,
    timestamps: pd.Series,
    y_true: np.ndarray,
    probabilities: np.ndarray,
    threshold: float,
    max_gap: float,
) -> dict[str, Any]:
    y_pred = (probabilities >= threshold).astype(np.int8)
    point = point_metrics(y_true, y_pred)
    frame = pd.DataFrame({
        "sensor_id": [process] * len(y_true),
        "event_time": timestamps.to_numpy(),
        "attack_event_id": _event_ids(y_true, timestamps, max_gap, f"{capture}-{process}"),
        "label": y_true,
    })
    event = event_metrics(frame, y_pred, tolerance_seconds=0.0, merge_gap_seconds=max_gap)
    etapr_score = None
    if etapr is not None and y_true.any():
        if not y_pred.any():
            # A true event exists but the detector emits no positive samples.
            etapr_score = 0.0
        else:
            try:
                etapr_score = float(etapr.evaluate_w_streams(
                    y_true.tolist(), y_pred.tolist(), theta_p=0.5, theta_r=0.1, delta=0.0
                )["f1"])
            except (ValueError, ZeroDivisionError, IndexError, TypeError, AttributeError):
                # The upstream package has edge cases for empty/degenerate ranges.
                # Preserve NA rather than fabricating a zero score.
                etapr_score = None
    ap = float(average_precision_score(y_true, probabilities)) if y_true.any() else None
    auc = float(roc_auc_score(y_true, probabilities)) if np.unique(y_true).size == 2 else None
    digest = hashlib.sha256(y_pred.tobytes()).hexdigest()
    return {
        "capture": capture,
        "task": "global_attack" if process == "P4" else "process_attack",
        "process": process,
        "threshold": float(threshold),
        "predicted_positive_rows": int(y_pred.sum()),
        "prediction_sha256": digest,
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
        "average_precision": ap,
        "roc_auc": auc,
        "held_out_labels_used_for_fit_or_prediction": False,
    }


def run_experiment(
    source_path: Path,
    target_paths: list[Path],
    output_dir: Path,
    *,
    top_k: int = 64,
    thresholds: tuple[float, ...] = THRESHOLDS,
) -> dict[str, Any]:
    started = time.perf_counter()
    source_path = source_path.expanduser().resolve()
    targets = [p.expanduser().resolve() for p in target_paths]
    if not source_path.is_file() or any(not p.is_file() for p in targets):
        raise FileNotFoundError("pinned HAI train1 and five labelled test captures are required")
    names = [p.name for p in targets]
    if len(set(names)) != 5 or sorted(names) != sorted(EXPECTED_TESTS):
        raise ValueError(f"exactly {EXPECTED_TESTS} are required")
    if top_k < 8:
        raise ValueError("top_k must be at least 8")
    if not thresholds or tuple(sorted(set(thresholds))) != thresholds or any(not 0 < t < 1 for t in thresholds):
        raise ValueError("thresholds must be unique ascending values in (0, 1)")

    selected_columns = _select_columns_from_normal_source(source_path)
    loaded: dict[str, tuple[pd.DataFrame, dict[str, str], Path]] = {}
    capture_meta = []
    for path in targets:
        frame, label_cols = _load_capture(path, selected_columns)
        loaded[path.name] = (frame, label_cols, path)
        capture_meta.append({
            "capture": path.name,
            "rows": int(len(frame)),
            "start": frame["_timestamp"].min().isoformat(),
            "end": frame["_timestamp"].max().isoformat(),
            "sha256": _sha256(path),
        })

    result_rows: list[dict[str, Any]] = []
    feature_rows: list[dict[str, Any]] = []
    fold_rows: list[dict[str, Any]] = []
    prediction_hashes: dict[str, dict[str, str]] = {}

    feature_variants = {
        "P1": ("process_local_temporal",),
        "P2": ("process_local_temporal",),
        "P3": ("process_local_temporal",),
        "P4": ("p4_local_level", "p4_local_temporal", "global_level", "global_temporal"),
    }

    for fold_idx, held_out in enumerate(EXPECTED_TESTS):
        train_names = [name for name in EXPECTED_TESTS if name != held_out]
        test_frame, test_labels, _ = loaded[held_out]
        timestamps = test_frame["_timestamp"]
        max_gap = _max_gap(timestamps)
        prediction_hashes[held_out] = {}

        for process_idx, process in enumerate(PROCESSES):
            labels_by_capture = {
                name: _labels(
                    loaded[name][0][loaded[name][1][process]],
                    f"{name}.{loaded[name][1][process]}",
                )
                for name in train_names
            }
            sampled_rows_by_capture: dict[str, np.ndarray] = {}
            sampled_labels_by_capture: dict[str, np.ndarray] = {}
            for capture_idx, name in enumerate(train_names):
                sampled = _balanced_training_indices(
                    labels_by_capture[name],
                    RANDOM_STATE + fold_idx * 10000 + process_idx * 100 + capture_idx,
                )
                sampled_rows_by_capture[name] = sampled
                sampled_labels_by_capture[name] = labels_by_capture[name][sampled]
            y_parts = [sampled_labels_by_capture[name] for name in train_names]
            y_train = np.concatenate(y_parts)
            if np.unique(y_train).size != 2:
                raise ValueError(f"{process} has only one class in training fold {held_out}")
            sample_weight = _balanced_capture_weights(train_names, y_parts)

            for variant_idx, variant in enumerate(feature_variants[process]):
                x_parts: list[np.ndarray] = []
                names_for_features: list[str] | None = None
                feature_scope: str | None = None
                for name in train_names:
                    frame, _label_cols, _ = loaded[name]
                    x_full, feature_names, scope = _variant_matrix(
                        frame, process, variant, selected_columns
                    )
                    if names_for_features is None:
                        names_for_features = feature_names
                        feature_scope = scope
                    elif names_for_features != feature_names or feature_scope != scope:
                        raise AssertionError("training feature schemas differ across captures")
                    # Build causal history on the full capture, then retain only
                    # deterministic, class-balanced training rows.
                    x_parts.append(x_full[sampled_rows_by_capture[name]])
                    del x_full
                x_train_raw = np.concatenate(x_parts, axis=0)
                x_test_raw, test_feature_names, test_scope = _variant_matrix(
                    test_frame, process, variant, selected_columns
                )
                if names_for_features != test_feature_names or feature_scope != test_scope:
                    raise AssertionError("train/test feature schemas differ")

                imputer = SimpleImputer(strategy="median", keep_empty_features=True)
                x_train = imputer.fit_transform(x_train_raw)
                x_test = imputer.transform(x_test_raw)
                del x_train_raw, x_test_raw, x_parts
                selector_k = min(top_k, x_train.shape[1])
                selector = SelectKBest(score_func=f_classif, k=selector_k)
                x_train = selector.fit_transform(x_train, y_train)
                x_test = selector.transform(x_test)
                mask = selector.get_support()
                scores = np.asarray(selector.scores_, dtype=float)
                selected_indices = np.flatnonzero(mask)
                selected_indices = sorted(
                    selected_indices,
                    key=lambda index: (
                        -float(scores[index]) if np.isfinite(scores[index]) else float("inf"),
                        names_for_features[index],
                    ),
                )
                selected_feature_names = [names_for_features[index] for index in selected_indices]
                feature_rows.extend({
                    "outer_held_out_capture": held_out,
                    "task": "global_attack" if process == "P4" else "process_attack",
                    "process": process,
                    "feature_variant": variant,
                    "feature_scope": feature_scope,
                    "feature_rank": rank + 1,
                    "feature": names_for_features[index],
                    "f_score": float(scores[index]) if np.isfinite(scores[index]) else None,
                } for rank, index in enumerate(selected_indices))

                for model_idx, model_name in enumerate(MODELS):
                    model = _make_model(
                        model_name,
                        RANDOM_STATE
                        + fold_idx * 10000
                        + process_idx * 1000
                        + variant_idx * 100
                        + model_idx,
                    )
                    model.fit(x_train, y_train, sample_weight=sample_weight)
                    probabilities = model.predict_proba(x_test)[:, 1]
                    for threshold in thresholds:
                        y_true = _labels(
                            test_frame[test_labels[process]],
                            f"{held_out}.{test_labels[process]}",
                        )
                        row = _evaluate_stream(
                            held_out, process, timestamps,
                            y_true, probabilities, threshold, max_gap,
                        )
                        row.update({
                            "model": model_name,
                            "feature_variant": variant,
                            "feature_scope": feature_scope,
                            "feature_count": int(selector_k),
                            "candidate_feature_count": int(len(names_for_features)),
                            "selected_features": json.dumps(selected_feature_names, ensure_ascii=False),
                            "training_captures": json.dumps(train_names),
                            "training_capture_count": 4,
                            "training_rows": int(len(y_train)),
                            "training_samples_per_capture": json.dumps({
                                name: int(len(sampled_rows_by_capture[name]))
                                for name in train_names
                            }),
                            "training_sampling": "deterministic class-balanced subsample; maximum 12000 per class per capture; temporal features built before row selection",
                            "threshold_policy": "fixed_predeclared_probability_threshold",
                            "feature_selection_scope": "outer_training_captures_only; ANOVA F-score",
                            "temporal_features": (
                                "level, delta1, delta5, trailing_mean5, trailing_std5, residual5, "
                                "trailing_mean30, trailing_std30, residual30"
                                if "temporal" in variant else "level only"
                            ),
                        })
                        result_rows.append(row)
                        prediction_hashes[held_out][
                            f"{process}:{variant}:{model_name}:{threshold:.2f}"
                        ] = row["prediction_sha256"]

        fold_rows.append({
            "held_out_capture": held_out,
            "training_captures": train_names,
            "training_capture_count": len(train_names),
            "held_out_labels_used_for_fit_or_feature_selection": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
            "P4_feature_variants": list(feature_variants["P4"]),
            "P4_global_scope": "all available P1-P4 numeric telemetry channels",
        })

    # Aggregate capture-level results; P4 is reported separately as the primary
    # global attack task, not pooled with overlapping P1/P2/P3 process labels.
    summary_rows = []
    for process in PROCESSES:
        scoped = [r for r in result_rows if r["process"] == process]
        for variant in feature_variants[process]:
            for model in MODELS:
                for threshold in thresholds:
                    rows = [
                        r for r in scoped
                        if r["feature_variant"] == variant
                        and r["model"] == model
                        and r["threshold"] == threshold
                    ]

                    def mean_sd(
                        key: str,
                        rows_for_summary: list[dict[str, Any]] = rows,
                    ) -> tuple[float | None, float | None]:
                        vals = [
                            float(r[key])
                            for r in rows_for_summary
                            if r.get(key) is not None and np.isfinite(float(r[key]))
                        ]
                        if not vals:
                            return None, None
                        return (
                            float(statistics.mean(vals)),
                            float(statistics.stdev(vals)) if len(vals) > 1 else 0.0,
                        )

                    summary_rows.append({
                        "task": "global_attack" if process == "P4" else "process_attack",
                        "process": process,
                        "feature_variant": variant,
                        "model": model,
                        "threshold": threshold,
                        "capture_count": len(rows),
                        "precision_mean": mean_sd("precision")[0],
                        "recall_mean": mean_sd("recall")[0],
                        "point_f1_mean": mean_sd("f1")[0],
                        "point_f1_sample_sd": mean_sd("f1")[1],
                        "fpr_mean": mean_sd("false_positive_rate")[0],
                        "event_precision_mean": mean_sd("event_precision")[0],
                        "event_recall_mean": mean_sd("event_recall")[0],
                        "event_f1_mean": mean_sd("event_f1")[0],
                        "event_f1_sample_sd": mean_sd("event_f1")[1],
                        "etapr_f1_mean": mean_sd("eTaPR_f1")[0],
                        "false_alarms_per_process_hour_mean": mean_sd("false_alarms_per_process_hour")[0],
                        "average_precision_mean": mean_sd("average_precision")[0],
                        "roc_auc_mean": mean_sd("roc_auc")[0],
                        "summary_type": "unweighted descriptive mean and sample SD across five held-out captures; not a confidence interval",
                    })

    output = output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "hai_temporal_context_results.csv", result_rows)
    _write_csv(output / "hai_temporal_context_summary.csv", summary_rows)
    _write_csv(output / "hai_temporal_context_selected_features.csv", feature_rows)
    summary = {
        "status": "completed",
        "experiment_id": "hai-21.03-temporal-context-loco-v1",
        "dataset": {
            "name": "HAI 21.03",
            "commit": DATASET_COMMIT,
            "license": DATASET_LICENSE,
            "source_capture": "train1.csv.gz (normal-only; schema and numeric coverage selection only)",
            "target_capture_count": 5,
            "target_captures": capture_meta,
        },
        "protocol": {
            "outer_validation": "leave-one-complete-target-capture-out; five folds",
            "training_captures_per_fold": 4,
            "process_tasks": "P1-P3 process labels; publisher global attack label evaluated as a separate P4/global task",
            "feature_variants": {
                "P1_P2_P3": ["process_local_temporal"],
                "global_attack": ["p4_local_level", "p4_local_temporal", "global_level", "global_temporal"],
            },
            "global_attack_feature_scope": "all available numeric P1-P4 telemetry channels",
            "temporal_features": ["level", "delta1", "delta5", "trailing_mean5", "trailing_std5", "residual5", "trailing_mean30", "trailing_std30", "residual30"],
            "feature_selection": "SelectKBest(f_classif) fitted on four outer-training captures only",
            "top_k": int(top_k),
            "models": list(MODELS),
            "thresholds": list(thresholds),
            "threshold_policy": "fixed predeclared probability thresholds; no outer-label tuning",
            "capture_weighting": "equal total weight per training capture, followed by class-mass balancing",
            "training_sampling": {
                "policy": "deterministic class-balanced row subsampling within each outer-training capture",
                "max_samples_per_class_per_capture": MAX_TRAIN_SAMPLES_PER_CLASS_PER_CAPTURE,
                "single_class_capture_policy": "sample the available class only; require both classes across the combined outer-training fold",
                "temporal_features_computed_before_row_sampling": True,
                "held_out_capture_sampled": False,
            },
            "held_out_labels_used_for_fit_or_feature_selection": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
            "cross_capture_statistics": "unweighted descriptive mean and sample SD; not a confidence interval",
            "etapr_available": etapr is not None,
        },
        "folds": fold_rows,
        "results": result_rows,
        "summary": summary_rows,
        "prediction_hashes_by_capture": prediction_hashes,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "limitations": [
            "The P4/global factorial variants compare local versus global telemetry context and level-only versus temporal features; the same five outer capture folds are used for every variant.",
            "All five captures come from one HIL-based testbed; this is not cross-plant validation.",
            "P1/P2/P3 process labels and P4 global attack labels overlap and are reported separately.",
            "Fixed thresholds are shown as operating-point sweeps; no threshold is selected from outer test labels.",
            "Rolling features are causal trailing-window statistics and do not use future rows.",
            "ANOVA feature selection is supervised and uses only the four outer-training captures.",
        ],
    }
    report_lines = [
        "# HAI 21.03 Temporal-Context LOCO Benchmark",
        "",
        "This experiment is a supervised five-fold leave-one-complete-capture-out evaluation.",
        "P1-P3 use process-local telemetry. The publisher's global attack label is evaluated in four P4/global feature variants: local/global telemetry, each with level-only or temporal features.",
        "Features are causal trailing-window statistics and residuals. Imputation and ANOVA feature selection are fitted only on the four outer-training captures.",
        "",
        "## Primary results: P4 global attack detection",
        "",
        "| Feature variant | Model | Threshold | Point F1 | Event F1 | eTaPR F1 | Recall | FPR | False alarms/process-hour |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        if row["process"] == "P4":
            report_lines.append(
                f"| {row['feature_variant']} | {row['model']} | {row['threshold']:.2f} | {row['point_f1_mean']:.4f} | "
                f"{row['event_f1_mean']:.4f} | {row['etapr_f1_mean'] if row['etapr_f1_mean'] is not None else 'NA'} | "
                f"{row['recall_mean']:.4f} | {row['fpr_mean']:.4f} | {row['false_alarms_per_process_hour_mean']:.3f} |"
            )
    report_lines.extend([
        "",
        "## Interpretation constraints",
        "",
        "- Capture-level means and standard deviations are descriptive, not confidence intervals.",
        "- P1/P2/P3 are process-specific tasks; P4 is a global task and must not be added to them as if the streams were disjoint.",
        "- The five captures share one HIL testbed. Results do not establish external-site or production generalization.",
        "- The threshold sweep is predeclared. Select an operating point using a separate validation policy, never by maximizing the outer held-out score.",
    ])
    report_path = output / "hai_temporal_context_report.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    summary_path = output / "hai_temporal_context_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    outputs = [
        output / "hai_temporal_context_results.csv",
        output / "hai_temporal_context_summary.csv",
        output / "hai_temporal_context_selected_features.csv",
        report_path,
    ]
    manifest = {
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "files": {p.name: {"size_bytes": p.stat().st_size, "sha256": _sha256(p)} for p in outputs},
        "raw_dataset_committed": False,
    }
    manifest_path = output / "hai_temporal_context_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = _sha256(manifest_path)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-train-csv-gz", type=Path, required=True)
    parser.add_argument("--target-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/hai-temporal-context-loco"))
    parser.add_argument("--top-k", type=int, default=64)
    parser.add_argument("--thresholds", type=float, nargs="+", default=list(THRESHOLDS))
    args = parser.parse_args()
    summary = run_experiment(args.source_train_csv_gz, args.target_csv_gz, args.output_dir, top_k=args.top_k, thresholds=tuple(args.thresholds))
    print(json.dumps({
        "status": summary["status"],
        "experiment_id": summary["experiment_id"],
        "capture_count": len(summary["folds"]),
        "result_rows": len(summary["results"]),
        "summary_rows": len(summary["summary"]),
        "elapsed_seconds": summary["elapsed_seconds"],
        "manifest_sha256": summary["manifest_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

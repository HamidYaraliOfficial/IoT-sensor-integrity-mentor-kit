"""Physics-informed feature ablation under five-fold HAI capture-holdout.

The feature set encodes directly observable control-loop relationships:
setpoint tracking error, its derivative, valve-command/feedback mismatch,
its derivative, sensor liveness, three cross-loop relationships, and a
global freeze count. Signals absent from HAI 21.03 are not fabricated:
unavailable loop templates are marked degenerate and represented as zeros,
as described by the HAI 21.03 physics-informed literature.

This is a supervised LOCO ablation: labels from four complete captures train
the classifier; the fifth complete capture is scored only after fitting.
"""
from __future__ import annotations

import argparse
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

from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics
from experiments.scripts.run_hai_temporal_context_loco import (
    DATASET_COMMIT,
    EXPECTED_TESTS,
    PROCESSES,
    RANDOM_STATE,
    _balanced_capture_weights,
    _evaluate_stream,
    _labels,
    _load_capture,
    _max_gap,
    _numeric_candidates,
    _parse_timestamp,
    _safe_etapr_f1,
    _select_columns_from_normal_source,
    _sha256,
    _write_csv,
)

MODELS = ("random_forest", "extra_trees", "hist_gradient_boosting")
VARIANTS = ("physics_only", "global_temporal_plus_physics")
THRESHOLDS = (0.25, 0.50, 0.75, 0.90)
RANDOM_SEED = 20261226

# Available HAI 21.03 I/O tags are mapped to their actual control-loop roles.
# P2-SC and P3-LC are intentionally left without SP/valve templates for v21.03.
LOOPS = (
    {
        "name": "P1-PC",
        "sp": "P1_B2016",
        "pv": "P1_PIT01",
        "valves": (("P1_PCV01D", "P1_PCV01Z"), ("P1_PCV02D", "P1_PCV02Z")),
    },
    {
        "name": "P1-LC",
        "sp": "P1_B3004",
        "pv": "P1_LIT01",
        "valves": (("P1_LCV01D", "P1_LCV01Z"),),
    },
    {
        "name": "P1-FC",
        "sp": "P1_B3005",
        "pv": "P1_FT03",
        "valves": (("P1_FCV03D", "P1_FCV03Z"),),
    },
    {
        "name": "P1-TC",
        "sp": "P1_B4022",
        "pv": "P1_TIT01",
        "valves": (("P1_FCV01D", "P1_FCV01Z"), ("P1_FCV02D", "P1_FCV02Z")),
    },
    {
        "name": "P2-SC",
        "sp": None,
        "pv": "P2_SIT01",
        "valves": (),
    },
    {
        "name": "P3-LC",
        "sp": None,
        "pv": "P3_LIT01",
        "valves": (),
    },
)

CROSS_PAIRS = (
    ("P1_PIT01", "P1_FT03", "cross_corr_pressure_flow"),
    ("P1_PIT01", "P1_LIT01", "cross_corr_pressure_level"),
    ("P1_FT01", "P1_FT03", "cross_corr_inflow_outflow"),
)


def _segments(frame: pd.DataFrame) -> np.ndarray:
    gaps = frame["_timestamp"].diff().dt.total_seconds().to_numpy(dtype=float)
    positive = gaps[np.isfinite(gaps) & (gaps > 0)]
    nominal = float(np.median(positive)) if positive.size else 1.0
    reset = np.isfinite(gaps) & (gaps > max(3.0 * nominal, nominal + 1.0))
    return np.cumsum(reset).astype(np.int32)


def _group_rolling(series: pd.Series, segment_ids: np.ndarray, window: int, stat: str) -> pd.Series:
    grouped = series.groupby(segment_ids, sort=False).rolling(window=window, min_periods=1)
    if stat == "std":
        result = grouped.std(ddof=0)
    elif stat == "mean":
        result = grouped.mean()
    else:
        raise ValueError(f"unsupported rolling statistic: {stat}")
    return result.reset_index(level=0, drop=True).reindex(series.index).fillna(0.0)


def _group_difference(series: pd.Series, segment_ids: np.ndarray, periods: int = 1) -> pd.Series:
    return series.groupby(segment_ids, sort=False).diff(periods).fillna(0.0)


def _rolling_corr(
    left: pd.Series, right: pd.Series, segment_ids: np.ndarray, window: int = 60
) -> pd.Series:
    left_groups = left.groupby(segment_ids, sort=False)
    right_groups = right.groupby(segment_ids, sort=False)
    frames = []
    # Iterate per continuous segment so the correlation is causal and cannot cross gaps.
    for segment_id, left_segment in left_groups:
        right_segment = right_groups.get_group(segment_id)
        corr = left_segment.rolling(window=window, min_periods=15).corr(right_segment)
        frames.append(corr)
    if not frames:
        return pd.Series(np.zeros(len(left)), index=left.index, dtype=np.float32)
    result = pd.concat(frames).sort_index().reindex(left.index).fillna(0.0)
    return result.clip(-1.0, 1.0)


def physics_feature_matrix(frame: pd.DataFrame) -> tuple[np.ndarray, list[str], dict[str, Any]]:
    """Construct 34 causal, physically interpretable HAI21 features."""
    segment_ids = _segments(frame)
    features: list[pd.Series] = []
    names: list[str] = []
    degenerate: list[str] = []
    loop_pvs: list[pd.Series] = []

    for loop in LOOPS:
        loop_name = loop["name"]
        pv_name = loop["pv"]
        if pv_name not in frame.columns:
            pv = pd.Series(np.zeros(len(frame), dtype=np.float32), index=frame.index)
            degenerate.append(f"{loop_name}:missing_pv:{pv_name}")
        else:
            pv = pd.to_numeric(frame[pv_name], errors="coerce").astype(np.float32)
        loop_pvs.append(pv)

        if loop["sp"] and loop["sp"] in frame.columns:
            sp = pd.to_numeric(frame[loop["sp"]], errors="coerce").astype(np.float32)
            tracking_error = (sp - pv).abs().astype(np.float32)
            tracking_derivative = _group_difference(tracking_error, segment_ids).astype(np.float32)
        else:
            tracking_error = pd.Series(np.zeros(len(frame), dtype=np.float32), index=frame.index)
            tracking_derivative = tracking_error.copy()
            degenerate.append(f"{loop_name}:tracking_unavailable")

        valve_errors = []
        available_valve_pairs = []
        for command_name, feedback_name in loop["valves"]:
            if command_name in frame.columns and feedback_name in frame.columns:
                command = pd.to_numeric(frame[command_name], errors="coerce").astype(np.float32)
                feedback = pd.to_numeric(frame[feedback_name], errors="coerce").astype(np.float32)
                valve_errors.append((command - feedback).abs())
                available_valve_pairs.append((command_name, feedback_name))
            else:
                degenerate.append(f"{loop_name}:valve_unavailable:{command_name}/{feedback_name}")
        if valve_errors:
            valve_mismatch = pd.concat(valve_errors, axis=1).mean(axis=1).astype(np.float32)
            valve_derivative = _group_difference(valve_mismatch, segment_ids).astype(np.float32)
        else:
            valve_mismatch = pd.Series(np.zeros(len(frame), dtype=np.float32), index=frame.index)
            valve_derivative = valve_mismatch.copy()
            degenerate.append(f"{loop_name}:valve_template_unavailable")

        sensor_liveness = _group_rolling(pv, segment_ids, window=15, stat="std").astype(np.float32)

        loop_features = (
            (f"{loop_name}_tracking_error", tracking_error),
            (f"{loop_name}_tracking_error_derivative", tracking_derivative),
            (f"{loop_name}_valve_mismatch", valve_mismatch),
            (f"{loop_name}_valve_mismatch_derivative", valve_derivative),
            (f"{loop_name}_sensor_liveness_15s", sensor_liveness),
        )
        for feature_name, feature in loop_features:
            features.append(feature.astype(np.float32))
            names.append(feature_name)

    for left_name, right_name, feature_name in CROSS_PAIRS:
        if left_name in frame.columns and right_name in frame.columns:
            left = pd.to_numeric(frame[left_name], errors="coerce").astype(np.float32)
            right = pd.to_numeric(frame[right_name], errors="coerce").astype(np.float32)
            corr = _rolling_corr(left, right, segment_ids, window=60).astype(np.float32)
        else:
            corr = pd.Series(np.zeros(len(frame), dtype=np.float32), index=frame.index)
            degenerate.append(f"{feature_name}:source_unavailable")
        features.append(corr)
        names.append(feature_name)

    freeze_components = []
    for loop, pv in zip(LOOPS, loop_pvs, strict=True):
        live_std = _group_rolling(pv, segment_ids, window=15, stat="std")
        freeze_components.append((live_std <= 1e-6).astype(np.float32))
    freeze_count = pd.concat(freeze_components, axis=1).sum(axis=1).astype(np.float32)
    features.append(freeze_count)
    names.append("global_freeze_count_15s")

    matrix = pd.concat(features, axis=1).to_numpy(dtype=np.float32, copy=True)
    if matrix.shape != (len(frame), 34) or len(names) != 34:
        raise AssertionError(f"expected exactly 34 physics features, got {matrix.shape} / {len(names)}")
    if not np.isfinite(matrix).all():
        matrix[~np.isfinite(matrix)] = np.nan

    metadata = {
        "feature_count": 34,
        "loop_count": 6,
        "cross_loop_feature_count": 3,
        "global_feature_count": 1,
        "window_seconds": {"sensor_liveness": 15, "cross_loop_correlation": 60},
        "unavailable_templates": sorted(set(degenerate)),
        "unavailable_setpoint_loops": ["P2-SC", "P3-LC"],
        "strict_source_tag_mapping": True,
    }
    return matrix, names, metadata


def _variant_matrix(
    frame: pd.DataFrame,
    variant: str,
    raw_columns: list[str],
) -> tuple[np.ndarray, list[str], dict[str, Any]]:
    physics, physics_names, metadata = physics_feature_matrix(frame)
    if variant == "physics_only":
        return physics, physics_names, metadata
    if variant == "global_temporal_plus_physics":
        from experiments.scripts.run_hai_temporal_context_loco import _causal_matrix

        raw, raw_names = _causal_matrix(frame, raw_columns)
        joined = np.concatenate((raw, physics), axis=1)
        return joined, raw_names + physics_names, metadata
    raise ValueError(f"unknown feature variant: {variant}")


def _make_model(name: str, seed: int):
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=220,
            max_depth=22,
            min_samples_leaf=5,
            max_features="sqrt",
            n_jobs=2,
            random_state=seed,
        )
    if name == "extra_trees":
        return ExtraTreesClassifier(
            n_estimators=220,
            max_depth=24,
            min_samples_leaf=5,
            max_features="sqrt",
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


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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
    if len(targets) != 5 or sorted(p.name for p in targets) != sorted(EXPECTED_TESTS):
        raise ValueError(f"exactly {EXPECTED_TESTS} are required")
    if top_k < 8:
        raise ValueError("top_k must be at least 8")
    if tuple(sorted(set(thresholds))) != thresholds or any(not 0 < t < 1 for t in thresholds):
        raise ValueError("thresholds must be unique ascending values in (0, 1)")

    raw_columns = _select_columns_from_normal_source(source_path)["GLOBAL"]
    loaded: dict[str, tuple[pd.DataFrame, dict[str, str], Path]] = {}
    capture_meta = []
    for path in targets:
        frame, label_cols = _load_capture(path, {"P1": raw_columns, "P2": raw_columns, "P3": raw_columns, "P4_LOCAL": raw_columns, "GLOBAL": raw_columns})
        loaded[path.name] = (frame, label_cols, path)
        capture_meta.append({
            "capture": path.name,
            "rows": int(len(frame)),
            "start": frame["_timestamp"].min().isoformat(),
            "end": frame["_timestamp"].max().isoformat(),
            "sha256": _sha256(path),
        })

    result_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    feature_rows: list[dict[str, Any]] = []
    fold_rows: list[dict[str, Any]] = []
    prediction_hashes: dict[str, dict[str, str]] = {}
    feature_metadata: dict[str, Any] = {}

    for fold_idx, held_out in enumerate(EXPECTED_TESTS):
        train_names = [name for name in EXPECTED_TESTS if name != held_out]
        test_frame, test_labels, _ = loaded[held_out]
        timestamps = test_frame["_timestamp"]
        max_gap = _max_gap(timestamps)
        prediction_hashes[held_out] = {}

        labels_by_capture = {
            name: _labels(
                loaded[name][0][loaded[name][1]["P4"]],
                f"{name}.{loaded[name][1]['P4']}",
            )
            for name in train_names
        }
        y_train = np.concatenate([labels_by_capture[name] for name in train_names])
        if np.unique(y_train).size != 2:
            raise ValueError(f"P4 has only one class in training fold {held_out}")
        sample_weight = _balanced_capture_weights(
            train_names, [labels_by_capture[name] for name in train_names]
        )

        for variant_idx, variant in enumerate(VARIANTS):
            x_parts: list[np.ndarray] = []
            feature_names: list[str] | None = None
            metadata_for_variant: dict[str, Any] | None = None
            for name in train_names:
                frame, _label_cols, _ = loaded[name]
                x, names, metadata = _variant_matrix(frame, variant, raw_columns)
                if feature_names is None:
                    feature_names = names
                    metadata_for_variant = metadata
                elif feature_names != names:
                    raise AssertionError("training feature schemas differ across captures")
                x_parts.append(x)
            x_train_raw = np.concatenate(x_parts, axis=0)

            x_test_raw, test_feature_names, test_meta = _variant_matrix(
                test_frame, variant, raw_columns
            )
            if feature_names != test_feature_names:
                raise AssertionError("train/test physics feature schemas differ")
            if metadata_for_variant != test_meta:
                raise AssertionError("train/test physics metadata differs")
            feature_metadata[variant] = metadata_for_variant

            imputer = SimpleImputer(strategy="median", keep_empty_features=True)
            x_train = imputer.fit_transform(x_train_raw)
            x_test = imputer.transform(x_test_raw)
            del x_train_raw, x_parts
            selector_k = min(top_k, x_train.shape[1])
            selector = SelectKBest(score_func=f_classif, k=selector_k)
            x_train = selector.fit_transform(x_train, y_train)
            x_test = selector.transform(x_test)
            mask = selector.get_support()
            scores = np.asarray(selector.scores_, dtype=float)
            selected_indices = np.flatnonzero(mask)
            selected_indices = sorted(
                selected_indices,
                key=lambda idx: (
                    -float(scores[idx]) if np.isfinite(scores[idx]) else float("inf"),
                    feature_names[idx],
                ),
            )
            selected_names = [feature_names[idx] for idx in selected_indices]
            feature_rows.extend({
                "outer_held_out_capture": held_out,
                "feature_variant": variant,
                "feature_rank": rank + 1,
                "feature": feature_names[idx],
                "f_score": float(scores[idx]) if np.isfinite(scores[idx]) else None,
            } for rank, idx in enumerate(selected_indices))

            for model_idx, model_name in enumerate(MODELS):
                model = _make_model(
                    model_name,
                    RANDOM_SEED + fold_idx * 1000 + variant_idx * 100 + model_idx,
                )
                model.fit(x_train, y_train, sample_weight=sample_weight)
                probabilities = model.predict_proba(x_test)[:, 1]
                y_true = _labels(test_frame[test_labels["P4"]], f"{held_out}.{test_labels['P4']}")
                for threshold in thresholds:
                    row = _evaluate_stream(
                        held_out, "P4", timestamps, y_true, probabilities, threshold, max_gap
                    )
                    row.update({
                        "model": model_name,
                        "feature_variant": variant,
                        "feature_count": int(selector_k),
                        "candidate_feature_count": int(len(feature_names)),
                        "selected_features": json.dumps(selected_names, ensure_ascii=False),
                        "training_captures": json.dumps(train_names),
                        "training_capture_count": 4,
                        "threshold_policy": "fixed_predeclared_probability_threshold",
                        "feature_selection_scope": "outer_training_captures_only; ANOVA F-score",
                        "held_out_labels_used_for_fit_or_feature_selection": False,
                        "held_out_labels_used_for_prediction": False,
                        "held_out_labels_used_for_scoring_only": True,
                    })
                    result_rows.append(row)
                    prediction_hashes[held_out][
                        f"{variant}:{model_name}:{threshold:.2f}"
                    ] = row["prediction_sha256"]

        fold_rows.append({
            "held_out_capture": held_out,
            "training_captures": train_names,
            "training_capture_count": len(train_names),
            "held_out_labels_used_for_fit_or_feature_selection": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
        })

    for variant in VARIANTS:
        for model in MODELS:
            for threshold in thresholds:
                rows = [
                    r for r in result_rows
                    if r["feature_variant"] == variant
                    and r["model"] == model
                    and r["threshold"] == threshold
                ]

                def mean_sd(
                    key: str,
                    rows_for_summary: list[dict[str, Any]] = rows,
                ) -> tuple[float | None, float | None]:
                    values = [
                        float(row[key])
                        for row in rows_for_summary
                        if row.get(key) is not None and np.isfinite(float(row[key]))
                    ]
                    if not values:
                        return None, None
                    return (
                        float(statistics.mean(values)),
                        float(statistics.stdev(values)) if len(values) > 1 else 0.0,
                    )

                summary_rows.append({
                    "task": "global_attack",
                    "process": "P4",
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
                    "summary_type": "unweighted descriptive mean/sample SD across five held-out complete captures; not a confidence interval",
                })

    output = output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "hai_physics_loco_results.csv", result_rows)
    _write_csv(output / "hai_physics_loco_summary.csv", summary_rows)
    _write_csv(output / "hai_physics_loco_selected_features.csv", feature_rows)

    report = [
        "# HAI 21.03 physics-informed feature LOCO ablation",
        "",
        "Five-fold leave-one-complete-capture-out supervised evaluation using the publisher's global attack label.",
        "The feature representation encodes available PID tracking errors, derivatives, valve mismatch, valve-mismatch derivatives, 15-s sensor liveness, three 60-s cross-loop correlations, and global freeze count.",
        "HAI21 loops without setpoint and valve feedback signals retain only sensor-liveness; unavailable features are explicitly recorded as degenerate, not synthesized.",
        "",
        "| Feature variant | Model | Threshold | Point F1 | Event F1 | eTaPR F1 | Recall | FPR | PR-AUC | ROC-AUC |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        report.append(
            f"| {row['feature_variant']} | {row['model']} | {row['threshold']:.2f} | "
            f"{row['point_f1_mean']:.4f} | {row['event_f1_mean']:.4f} | "
            f"{row['etapr_f1_mean'] if row['etapr_f1_mean'] is not None else 'NA'} | "
            f"{row['recall_mean']:.4f} | {row['fpr_mean']:.4f} | "
            f"{row['average_precision_mean']:.4f} | {row['roc_auc_mean']:.4f} |"
        )
    report.extend([
        "",
        "## Protocol boundaries",
        "",
        "- Four complete target captures train; the fifth is held out in each fold.",
        "- Imputation and ANOVA feature selection are fitted only on outer-training captures.",
        "- The test capture is used for prediction and final scoring only.",
        "- The experiment is supervised and within one HIL-based testbed; it is not cross-plant validation.",
        "- The published 2026 PID-feature paper reports PA-F1 on a different protocol. Its PA-F1 must not be compared numerically with the Point-F1/Event-F1/eTaPR metrics here.",
    ])
    report_path = output / "hai_physics_loco_report.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")

    summary = {
        "status": "completed",
        "experiment_id": "hai-21.03-physics-informed-lo-co-v1",
        "dataset": {
            "name": "HAI 21.03",
            "commit": DATASET_COMMIT,
            "source_capture": "train1.csv.gz (normal-only; schema and numeric-coverage check)",
            "target_captures": capture_meta,
        },
        "protocol": {
            "outer_validation": "five-fold leave-one-complete-capture-out",
            "training_captures_per_fold": 4,
            "target": "publisher global attack label",
            "feature_variants": list(VARIANTS),
            "models": list(MODELS),
            "thresholds": list(thresholds),
            "top_k": int(top_k),
            "feature_selection": "SelectKBest(f_classif) fitted only on four outer-training captures",
            "imputation": "median fitted only on four outer-training captures",
            "capture_weighting": "equal total weight per training capture followed by class-mass balancing",
            "held_out_labels_used_for_fit_or_feature_selection": False,
            "held_out_labels_used_for_prediction": False,
            "held_out_labels_used_for_scoring_only": True,
            "etapr_available": etapr is not None,
            "physics_feature_definition": "34 causal features from available HAI21 tags; P2-SC/P3-LC tracking/valve templates degenerate where SP/feedback unavailable",
            "physics_feature_metadata": feature_metadata,
            "summary_type": "unweighted descriptive mean/sample SD across five held-out complete captures; not a confidence interval",
        },
        "folds": fold_rows,
        "results": result_rows,
        "summary": summary_rows,
        "prediction_hashes_by_capture": prediction_hashes,
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "limitations": [
            "All five captures come from one HIL-based testbed; not cross-plant validation.",
            "The supervised LOCO result is distinct from the 2026 paper's unsupervised PA-F1 protocol.",
            "P2-SC and P3-LC lack the setpoint/valve signals required for tracking/valve templates in HAI 21.03; those features are degenerate.",
            "The third cross-loop feature is an inflow/outflow correlation proxy, not the energy-balance feature in the cited paper.",
            "Means/sample standard deviations across five captures are descriptive and not confidence intervals.",
        ],
    }
    summary_json = output / "hai_physics_loco_summary.json"
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    outputs = [
        output / "hai_physics_loco_results.csv",
        output / "hai_physics_loco_summary.csv",
        output / "hai_physics_loco_selected_features.csv",
        report_path,
    ]
    manifest = {
        "experiment_id": summary["experiment_id"],
        "dataset_commit": DATASET_COMMIT,
        "files": {p.name: {"size_bytes": p.stat().st_size, "sha256": _sha256(p)} for p in outputs},
        "raw_dataset_committed": False,
    }
    manifest_path = output / "hai_physics_loco_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    summary["manifest_sha256"] = _sha256(manifest_path)
    summary_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-train-csv-gz", type=Path, required=True)
    parser.add_argument("--target-csv-gz", type=Path, action="append", required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/hai-physics-loco"))
    parser.add_argument("--top-k", type=int, default=64)
    parser.add_argument("--thresholds", type=float, nargs="+", default=list(THRESHOLDS))
    args = parser.parse_args()
    summary = run_experiment(
        args.source_train_csv_gz,
        args.target_csv_gz,
        args.output_dir,
        top_k=args.top_k,
        thresholds=tuple(args.thresholds),
    )
    print(json.dumps({
        "status": summary["status"],
        "experiment_id": summary["experiment_id"],
        "folds": len(summary["folds"]),
        "result_rows": len(summary["results"]),
        "summary_rows": len(summary["summary"]),
        "elapsed_seconds": summary["elapsed_seconds"],
        "manifest_sha256": summary["manifest_sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

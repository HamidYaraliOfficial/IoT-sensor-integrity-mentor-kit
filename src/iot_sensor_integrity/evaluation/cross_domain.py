"""Leakage-aware source-to-target domain evaluation for online IoT detectors.

Training/calibration values and target measurements are passed separately from
target labels. The detector is fitted only on source-domain healthy reference
values; target labels are joined only after target predictions are complete.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

import numpy as np
import pandas as pd

from iot_sensor_integrity.detection.online import OnlineDetectorConfig, OnlineSensorIntegrityMonitor
from iot_sensor_integrity.evaluation.event_metrics import event_metrics
from iot_sensor_integrity.evaluation.metrics import point_metrics

_REQUIRED_SOURCE = {"sensor_id", "value"}
_REQUIRED_TARGET = {"record_id", "sensor_id", "value", "event_time"}
_REQUIRED_TRUTH = {"record_id", "label", "attack_event_id"}


def _required_text(value: str, *, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value.strip()


def _frame_sha256(frame: pd.DataFrame) -> str:
    """Hash a canonical serialization of a normalized input table."""
    serialized = frame.to_json(
        orient="records", date_format="iso", double_precision=15, force_ascii=False
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _binary_labels(values: pd.Series) -> np.ndarray:
    numeric = pd.to_numeric(values, errors="coerce")
    if numeric.isna().any() or not numeric.isin([0, 1]).all():
        raise ValueError("target labels must contain only binary 0/1 values")
    return numeric.to_numpy(dtype=np.int8)


def run_cross_domain_online_evaluation(
    source_reference: pd.DataFrame,
    target_measurements: pd.DataFrame,
    target_ground_truth: pd.DataFrame,
    *,
    source_dataset_id: str,
    target_dataset_id: str,
    source_domain: str,
    target_domain: str,
    source_device_id: str | None = None,
    target_device_id: str | None = None,
    source_license: str,
    target_license: str,
    source_citation: str,
    target_citation: str,
    sensor_mapping: Mapping[str, str],
    config: OnlineDetectorConfig | None = None,
    tolerance_seconds: float = 0.0,
    merge_gap_seconds: float = 0.0,
) -> dict[str, Any]:
    """Evaluate frozen source-domain calibration on a separately labelled target.

    sensor_mapping maps each target sensor/channel ID to a semantically
    compatible source reference sensor ID. Units and preprocessing must be
    harmonized by the caller and recorded with the dataset citation.

    The target ground-truth table is intentionally not passed to the prediction
    loop. It is joined only after every target measurement has been scored.
    Unscored/missing target values are excluded from metrics and reported.
    """
    source_id = _required_text(source_dataset_id, name="source_dataset_id")
    target_id = _required_text(target_dataset_id, name="target_dataset_id")
    source_domain_name = _required_text(source_domain, name="source_domain")
    target_domain_name = _required_text(target_domain, name="target_domain")
    source_device = (
        _required_text(source_device_id, name="source_device_id")
        if source_device_id is not None else None
    )
    target_device = (
        _required_text(target_device_id, name="target_device_id")
        if target_device_id is not None else None
    )
    if (source_device is None) != (target_device is None):
        raise ValueError("source_device_id and target_device_id must be provided together")

    transfer_axes: list[str] = []
    if source_domain_name.casefold() != target_domain_name.casefold():
        transfer_axes.append("cross_domain")
    if source_id != target_id:
        transfer_axes.append("cross_dataset")
    if source_device is not None and target_device is not None and source_device != target_device:
        transfer_axes.append("cross_device")
    if not transfer_axes:
        raise ValueError(
            "source and target must differ by domain, dataset, or explicitly identified device"
        )
    license_source = _required_text(source_license, name="source_license")
    license_target = _required_text(target_license, name="target_license")
    citation_source = _required_text(source_citation, name="source_citation")
    citation_target = _required_text(target_citation, name="target_citation")

    frames = (source_reference, target_measurements, target_ground_truth)
    if any(not isinstance(frame, pd.DataFrame) for frame in frames):
        raise TypeError("source, target measurements, and target truth must be pandas DataFrames")
    if any(frame.empty for frame in frames):
        raise ValueError("source reference, target measurements, and target truth cannot be empty")

    missing_source = _REQUIRED_SOURCE - set(source_reference.columns)
    missing_target = _REQUIRED_TARGET - set(target_measurements.columns)
    missing_truth = _REQUIRED_TRUTH - set(target_ground_truth.columns)
    if missing_source:
        raise ValueError(f"source reference is missing columns: {', '.join(sorted(missing_source))}")
    if missing_target:
        raise ValueError(f"target measurements are missing columns: {', '.join(sorted(missing_target))}")
    if missing_truth:
        raise ValueError(f"target ground truth is missing columns: {', '.join(sorted(missing_truth))}")

    source = source_reference.copy(deep=True).reset_index(drop=True)
    target = target_measurements.copy(deep=True).reset_index(drop=True)
    truth = target_ground_truth.copy(deep=True).reset_index(drop=True)
    forbidden_target_fields = {
        "label", "attack_event_id", "attack_type", "original_value", "ground_truth"
    }
    leaked_fields = forbidden_target_fields.intersection(target.columns)
    if leaked_fields:
        raise ValueError(
            "target_measurements must not contain ground-truth fields; "
            f"pass them only in target_ground_truth: {sorted(leaked_fields)}"
        )
    if source["sensor_id"].isna().any() or target["sensor_id"].isna().any():
        raise ValueError("sensor identifiers must be present")
    source["sensor_id"] = source["sensor_id"].astype(str)
    target["sensor_id"] = target["sensor_id"].astype(str)
    if source["sensor_id"].str.strip().eq("").any() or target["sensor_id"].str.strip().eq("").any():
        raise ValueError("sensor identifiers must be non-empty")

    if "label" in source.columns:
        source_labels = _binary_labels(source["label"])
        if np.any(source_labels != 0):
            raise ValueError("source calibration reference must contain healthy labels only (label=0)")
    if source["value"].map(lambda value: isinstance(value, bool)).any():
        raise ValueError("source reference values must be numeric, not boolean")
    source["value"] = pd.to_numeric(source["value"], errors="coerce")
    if not np.isfinite(source["value"].to_numpy(dtype=float)).all():
        raise ValueError("source reference must contain finite numeric values only")

    if target["record_id"].isna().any() or target["record_id"].duplicated().any():
        raise ValueError("target record_id values must be present and unique")
    if truth["record_id"].isna().any() or truth["record_id"].duplicated().any():
        raise ValueError("ground-truth record_id values must be present and unique")
    if set(target["record_id"]) != set(truth["record_id"]):
        raise ValueError("target measurements and ground truth must contain the same record_id values")

    target["event_time"] = pd.to_datetime(target["event_time"], utc=True, errors="coerce")
    if target["event_time"].isna().any():
        raise ValueError("target event_time must contain valid timestamps")
    if "received_at" in target.columns:
        target["received_at"] = pd.to_datetime(target["received_at"], utc=True, errors="coerce")
        if target["received_at"].isna().any():
            raise ValueError("target received_at must contain valid timestamps")
        target_clock = "received_at"
    else:
        target_clock = "event_time"

    source_sensors = set(source["sensor_id"].unique())
    target_sensors = set(target["sensor_id"].unique())
    if not isinstance(sensor_mapping, Mapping):
        raise TypeError("sensor_mapping must map target sensor IDs to source sensor IDs")
    normalized_mapping = {
        str(target_sensor): str(source_sensor)
        for target_sensor, source_sensor in sensor_mapping.items()
    }
    if set(normalized_mapping) != target_sensors:
        missing = sorted(target_sensors - set(normalized_mapping))
        extra = sorted(set(normalized_mapping) - target_sensors)
        raise ValueError(
            f"sensor_mapping must cover target sensors exactly; missing={missing}, extra={extra}"
        )
    unknown_source = sorted(set(normalized_mapping.values()) - source_sensors)
    if unknown_source:
        raise ValueError(f"sensor_mapping references unknown source sensors: {unknown_source}")

    detector_config = config or OnlineDetectorConfig()
    predictions = np.zeros(len(target), dtype=np.int8)
    scored_mask = np.zeros(len(target), dtype=bool)
    per_sensor: dict[str, dict[str, Any]] = {}

    # Prediction phase: target labels and event metadata are not passed here.
    for target_sensor in sorted(target_sensors):
        source_sensor = normalized_mapping[target_sensor]
        reference = source.loc[source["sensor_id"] == source_sensor, "value"].to_numpy(dtype=float)
        if reference.size < detector_config.min_reference_samples:
            raise ValueError(
                f"source sensor {source_sensor!r} has {reference.size} reference samples; "
                f"at least {detector_config.min_reference_samples} are required"
            )

        stream = target.loc[target["sensor_id"] == target_sensor].copy()
        stream["_original_position"] = stream.index.to_numpy(dtype=int)
        stream = stream.sort_values([target_clock, "_original_position"], kind="stable")
        monitor = OnlineSensorIntegrityMonitor(detector_config).fit({target_sensor: reference})

        for original_position, row in zip(
            stream["_original_position"].to_numpy(dtype=int),
            stream.itertuples(index=False),
            strict=True,
        ):
            raw_value = row.value
            value = None if pd.isna(raw_value) else raw_value
            result = monitor.update(target_sensor, value)
            if result.scored:
                predictions[original_position] = int(bool(result.is_anomaly))
                scored_mask[original_position] = True

        per_sensor[target_sensor] = {
            "source_reference_sensor_id": source_sensor,
            "source_reference_count": int(reference.size),
            "target_row_count": int(len(stream)),
            "scored_count": int(
                np.sum(scored_mask[stream["_original_position"].to_numpy(dtype=int)])
            ),
        }
        per_sensor[target_sensor]["unscored_count"] = (
            per_sensor[target_sensor]["target_row_count"] -
            per_sensor[target_sensor]["scored_count"]
        )

    # Evaluation phase starts only after all predictions are finalized.
    target_truth = target[["record_id", "sensor_id", "event_time"]].copy()
    if "received_at" in target.columns:
        target_truth["received_at"] = target["received_at"].to_numpy()
    if "scenario_id" in target.columns:
        target_truth["scenario_id"] = target["scenario_id"].to_numpy()
    target_truth = target_truth.merge(
        truth, on="record_id", how="left", validate="one_to_one", sort=False
    )
    labels = _binary_labels(target_truth["label"])
    scored_indices = np.flatnonzero(scored_mask)
    if scored_indices.size == 0:
        raise ValueError("target domain has no scorable finite measurements")

    point_report = point_metrics(labels[scored_indices], predictions[scored_indices])
    event_frame = target_truth.iloc[scored_indices].reset_index(drop=True)
    event_report = event_metrics(
        event_frame,
        predictions[scored_indices],
        tolerance_seconds=tolerance_seconds,
        merge_gap_seconds=merge_gap_seconds,
        timeline_column=target_clock,
    )
    for sensor_id in sorted(target_sensors):
        selected = np.flatnonzero((target["sensor_id"].to_numpy() == sensor_id) & scored_mask)
        per_sensor[sensor_id]["point_metrics"] = point_metrics(
            labels[selected], predictions[selected]
        )

    prediction_payload = np.column_stack(
        [predictions.astype(np.int8), scored_mask.astype(np.int8)]
    ).tobytes()
    return {
        "protocol_version": "cross-domain-online-v1",
        "scope": "source_healthy_calibration_to_target_holdout",
        "transfer_axes": transfer_axes,
        "source": {
            "dataset_id": source_id,
            "domain": source_domain_name,
            "device_id": source_device,
            "license": license_source,
            "citation": citation_source,
            "canonical_frame_sha256": _frame_sha256(source),
            "reference_rows": int(len(source)),
            "reference_sensor_count": int(source["sensor_id"].nunique()),
        },
        "target": {
            "dataset_id": target_id,
            "domain": target_domain_name,
            "device_id": target_device,
            "license": license_target,
            "citation": citation_target,
            "measurements_sha256": _frame_sha256(target),
            "ground_truth_sha256": _frame_sha256(truth),
            "row_count": int(len(target)),
            "sensor_count": int(len(target_sensors)),
            "scored_count": int(scored_mask.sum()),
            "unscored_count": int((~scored_mask).sum()),
            "positive_ground_truth_count": int(labels.sum()),
            "predicted_positive_count": int(predictions[scored_mask].sum()),
        },
        "sensor_mapping": dict(sorted(normalized_mapping.items())),
        "time_basis": target_clock,
        "ground_truth_used_for_fit_or_prediction": False,
        "prediction_sha256": hashlib.sha256(prediction_payload).hexdigest(),
        "point_metrics": point_report,
        "event_metrics": json.loads(json.dumps(event_report, default=str)),
        "per_sensor": per_sensor,
        "limitations": [
            "The caller must provide semantically compatible sensor mappings and harmonized units.",
            "Only source-domain healthy reference values are used to fit detector baselines.",
            "Target labels are joined after prediction and are not used to fit or tune thresholds.",
            "Event stream ordering is sorted within each target sensor by the selected timestamp column.",
            "A public dataset's license/citation must be checked before using or redistributing it.",
        ],
    }

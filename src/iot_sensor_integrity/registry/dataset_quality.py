"""Read-only, streaming CSV quality profiling for registered datasets.

The profiler reports structural and value-quality metrics. It does not infer
physical units, validate a legal license, interpret attack labels, or decide
whether a dataset is scientifically suitable for sensor-integrity research.
"""
from __future__ import annotations

import csv
import hashlib
import math
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

_THRESHOLD_KEYS = {
    "max_missing_rate",
    "max_malformed_row_rate",
    "max_duplicate_row_rate",
    "max_invalid_numeric_rate",
    "max_invalid_timestamp_rate",
}
_DEFAULT_MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}


def _string_list(value: Any, field: str) -> list[str]:
    if value is None:
        return []
    if (
        not isinstance(value, list)
        or any(not isinstance(item, str) or not item.strip() for item in value)
    ):
        raise ValueError(f"{field} must be a list of unique non-empty strings")
    normalized = [item.strip() for item in value]
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"{field} must be a list of unique non-empty strings")
    return normalized


def _normalize_columns(value: Sequence[str] | None, field: str) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{field} must be a sequence of unique non-empty strings")
    return _string_list(list(value), field)


def _thresholds(value: Mapping[str, Any] | None) -> dict[str, float]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise TypeError("quality_thresholds must be a mapping")
    unknown = set(value) - _THRESHOLD_KEYS
    if unknown:
        raise ValueError(f"unknown quality threshold keys: {sorted(unknown)}")
    output: dict[str, float] = {}
    for key, raw in value.items():
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise ValueError(f"quality threshold {key} must be a finite number in [0, 1]")
        number = float(raw)
        if not math.isfinite(number) or not 0.0 <= number <= 1.0:
            raise ValueError(f"quality threshold {key} must be a finite number in [0, 1]")
        output[key] = number
    return output


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_missing(value: str, tokens: set[str]) -> bool:
    return value.strip().casefold() in tokens


def _is_number(value: str) -> bool:
    try:
        number = float(value.strip())
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(number)


def _parse_timestamp(value: str) -> tuple[bool, bool]:
    normalized = value.strip()
    if not normalized:
        return False, False
    try:
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
    except ValueError:
        return False, False
    return True, parsed.tzinfo is None or parsed.utcoffset() is None


def profile_csv_dataset(
    path: str | Path,
    *,
    expected_columns: Sequence[str] | None = None,
    expected_row_count: int | None = None,
    required_columns: Sequence[str] | None = None,
    numeric_columns: Sequence[str] | None = None,
    timestamp_columns: Sequence[str] | None = None,
    missing_tokens: Sequence[str] | None = None,
    quality_thresholds: Mapping[str, Any] | None = None,
    max_rows: int | None = None,
    check_duplicates: bool = False,
) -> dict[str, Any]:
    """Profile one UTF-8 CSV without loading the complete dataset into memory.

    Duplicate-row tracking uses memory proportional to unique rows and is
    therefore opt-in. The caller must pass a finite max_rows whenever
    duplicate checking is enabled.
    """
    source = Path(path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    if source.suffix.lower() != ".csv":
        raise ValueError("dataset quality profiling currently supports CSV files only")
    if max_rows is not None and (
        isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows < 1
    ):
        raise ValueError("max_rows must be a positive integer when supplied")
    if not isinstance(check_duplicates, bool):
        raise TypeError("check_duplicates must be boolean")
    if check_duplicates and max_rows is None:
        raise ValueError("check_duplicates requires max_rows to bound memory use")
    if check_duplicates and max_rows is not None and max_rows > 1_000_000:
        raise ValueError("check_duplicates supports max_rows up to 1000000")
    if expected_row_count is not None and (
        isinstance(expected_row_count, bool)
        or not isinstance(expected_row_count, int)
        or expected_row_count < 0
    ):
        raise ValueError("expected_row_count must be a non-negative integer")

    expected = _normalize_columns(expected_columns, "expected_columns")
    required = _normalize_columns(required_columns, "required_columns")
    numeric = _normalize_columns(numeric_columns, "numeric_columns")
    timestamps = _normalize_columns(timestamp_columns, "timestamp_columns")
    if missing_tokens is not None and (
        not isinstance(missing_tokens, Sequence)
        or isinstance(missing_tokens, (str, bytes))
        or any(not isinstance(item, str) for item in missing_tokens)
    ):
        raise ValueError("missing_tokens must be a sequence of strings")
    tokens = (
        {""} | {item.strip().casefold() for item in missing_tokens}
        if missing_tokens is not None
        else set(_DEFAULT_MISSING_TOKENS)
    )
    thresholds = _thresholds(quality_thresholds)

    digest = _sha256_file(source)
    size_bytes = source.stat().st_size
    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            header = next(reader)
        except StopIteration:
            raise ValueError("CSV file is empty and has no header") from None
        except csv.Error as exc:
            raise ValueError(f"CSV header is malformed: {exc}") from exc

        columns = [item.strip() for item in header]
        duplicate_headers = sorted(
            {name for name in columns if name and columns.count(name) > 1}
        )
        empty_headers = [index for index, name in enumerate(columns) if not name]
        header_valid = bool(columns) and not duplicate_headers and not empty_headers
        expected_missing = [name for name in expected if name not in columns]
        expected_unexpected = [name for name in columns if expected and name not in expected]
        expected_order_matches = not expected or columns == expected
        schema_valid = (
            header_valid
            and not expected_missing
            and not expected_unexpected
            and expected_order_matches
        )
        configured_columns = set(required + numeric + timestamps)
        missing_config_columns = sorted(configured_columns - set(columns))

        missing_counts = {name: 0 for name in columns}
        invalid_numeric = {name: 0 for name in numeric}
        numeric_values = {name: 0 for name in numeric}
        invalid_timestamps = {name: 0 for name in timestamps}
        naive_timestamps = {name: 0 for name in timestamps}
        timestamp_values = {name: 0 for name in timestamps}
        required_missing = {name: 0 for name in required}
        seen_rows: set[tuple[str, ...]] | None = set() if check_duplicates else None
        duplicate_rows = 0
        malformed_rows = 0
        rows_scanned = 0
        try:
            for row in reader:
                if max_rows is not None and rows_scanned >= max_rows:
                    break
                rows_scanned += 1
                if len(row) != len(columns):
                    malformed_rows += 1
                # Duplicate identity includes every CSV cell, even when
                # a malformed row contains columns beyond the declared header.
                normalized = tuple(value.strip() for value in row)
                if seen_rows is not None:
                    if normalized in seen_rows:
                        duplicate_rows += 1
                    else:
                        seen_rows.add(normalized)

                values = dict(zip(columns, normalized, strict=False))
                for name in columns:
                    value = values.get(name, "")
                    if _is_missing(value, tokens):
                        missing_counts[name] += 1
                for name in required:
                    if name in values and _is_missing(values[name], tokens):
                        required_missing[name] += 1
                for name in numeric:
                    if name in values:
                        value = values[name]
                        if not _is_missing(value, tokens):
                            numeric_values[name] += 1
                            if not _is_number(value):
                                invalid_numeric[name] += 1
                for name in timestamps:
                    if name in values:
                        value = values[name]
                        if not _is_missing(value, tokens):
                            timestamp_values[name] += 1
                            valid, naive = _parse_timestamp(value)
                            if not valid:
                                invalid_timestamps[name] += 1
                            elif naive:
                                naive_timestamps[name] += 1
        except csv.Error as exc:
            raise ValueError(
                f"CSV contains malformed quoting near physical line {reader.line_num}: {exc}"
            ) from exc

        complete_scan = max_rows is None or rows_scanned < max_rows or rows_scanned == 0
        if max_rows is not None and rows_scanned == max_rows:
            complete_scan = False
            with source.open("r", encoding="utf-8-sig", newline="") as probe_stream:
                probe = csv.reader(probe_stream, strict=True)
                next(probe, None)
                for _ in range(max_rows):
                    next(probe, None)
                complete_scan = next(probe, None) is None

    per_column = {
        name: {
            "missing_count": missing_counts[name],
            "missing_rate": (missing_counts[name] / rows_scanned) if rows_scanned else 0.0,
        }
        for name in columns
    }
    missing_rate = max(
        (item["missing_rate"] for item in per_column.values()),
        default=0.0,
    )
    malformed_rate = malformed_rows / rows_scanned if rows_scanned else 0.0
    numeric_quality = {
        name: {
            "values_checked": numeric_values[name],
            "invalid_count": invalid_numeric[name],
            "invalid_rate": (
                invalid_numeric[name] / numeric_values[name]
                if numeric_values[name]
                else 0.0
            ),
        }
        for name in numeric
    }
    timestamp_quality = {
        name: {
            "values_checked": timestamp_values[name],
            "invalid_count": invalid_timestamps[name],
            "invalid_rate": (
                invalid_timestamps[name] / timestamp_values[name]
                if timestamp_values[name]
                else 0.0
            ),
            "naive_timestamp_count": naive_timestamps[name],
        }
        for name in timestamps
    }
    # Use the worst configured column, not a pooled average that can hide
    # a completely invalid sensor field behind a large healthy field.
    numeric_invalid_rate = max(
        (item["invalid_rate"] for item in numeric_quality.values()),
        default=0.0,
    )
    timestamp_invalid_rate = max(
        (item["invalid_rate"] for item in timestamp_quality.values()),
        default=0.0,
    )
    duplicate_rate = duplicate_rows / rows_scanned if rows_scanned else 0.0

    metrics = {
        "max_missing_rate": missing_rate,
        "max_malformed_row_rate": malformed_rate,
        "max_duplicate_row_rate": duplicate_rate,
        "max_invalid_numeric_rate": numeric_invalid_rate,
        "max_invalid_timestamp_rate": timestamp_invalid_rate,
    }
    violations: list[dict[str, Any]] = []
    if complete_scan and rows_scanned == 0:
        violations.append(
            {
                "metric": "non_empty_dataset",
                "actual": 0,
                "minimum": 1,
                "detail": "CSV contains a header but no data rows",
            }
        )
    if not header_valid:
        violations.append(
            {
                "metric": "header_valid",
                "actual": False,
                "expected": True,
                "detail": {
                    "duplicate_headers": duplicate_headers,
                    "empty_header_positions": empty_headers,
                },
            }
        )
    if expected and not schema_valid:
        violations.append(
            {
                "metric": "schema_valid",
                "actual": False,
                "expected": True,
                "detail": {
                    "expected_columns": expected,
                    "actual_columns": columns,
                    "missing_columns": expected_missing,
                    "unexpected_columns": expected_unexpected,
                    "order_matches": expected_order_matches,
                },
            }
        )
    if missing_config_columns:
        violations.append(
            {
                "metric": "configured_columns_present",
                "actual": False,
                "expected": True,
                "detail": {"missing_columns": missing_config_columns},
            }
        )
    if complete_scan and expected_row_count is not None and rows_scanned != expected_row_count:
        violations.append(
            {
                "metric": "expected_row_count",
                "actual": rows_scanned,
                "expected": expected_row_count,
            }
        )
    if "max_duplicate_row_rate" in thresholds and not check_duplicates:
        violations.append(
            {
                "metric": "max_duplicate_row_rate",
                "actual": None,
                "maximum": thresholds["max_duplicate_row_rate"],
                "detail": "duplicate checking is not enabled",
            }
        )
    if "max_invalid_numeric_rate" in thresholds and not numeric:
        violations.append(
            {
                "metric": "max_invalid_numeric_rate",
                "actual": None,
                "maximum": thresholds["max_invalid_numeric_rate"],
                "detail": "numeric_columns are not configured",
            }
        )
    if "max_invalid_timestamp_rate" in thresholds and not timestamps:
        violations.append(
            {
                "metric": "max_invalid_timestamp_rate",
                "actual": None,
                "maximum": thresholds["max_invalid_timestamp_rate"],
                "detail": "timestamp_columns are not configured",
            }
        )
    for key, maximum in thresholds.items():
        if key == "max_duplicate_row_rate" and not check_duplicates:
            continue
        if key == "max_invalid_numeric_rate" and not numeric:
            continue
        if key == "max_invalid_timestamp_rate" and not timestamps:
            continue
        actual = metrics[key]
        if actual > maximum:
            violations.append({"metric": key, "actual": actual, "maximum": maximum})

    if violations:
        status = "fail"
    elif not complete_scan:
        status = "partial"
    elif thresholds:
        status = "pass"
    else:
        status = "profiled_review_required"

    return {
        "status": status,
        "format": "csv",
        "source_name": source.name,
        "source_sha256": digest,
        "size_bytes": size_bytes,
        "scan_complete": complete_scan,
        "rows_scanned": rows_scanned,
        "expected_row_count": expected_row_count,
        "row_count_matches": (
            rows_scanned == expected_row_count
            if complete_scan and expected_row_count is not None
            else None
        ),
        "columns": columns,
        "header_valid": header_valid,
        "schema_valid": schema_valid if expected else None,
        "schema": {
            "expected_columns": expected,
            "actual_columns": columns,
            "missing_columns": expected_missing,
            "unexpected_columns": expected_unexpected,
            "order_matches": expected_order_matches,
            "duplicate_headers": duplicate_headers,
            "empty_header_positions": empty_headers,
            "configured_columns_missing": missing_config_columns,
        },
        "missing_values": per_column,
        "required_missing_counts": required_missing,
        "numeric_quality": numeric_quality,
        "timestamp_quality": timestamp_quality,
        "malformed_rows": malformed_rows,
        "duplicate_rows": duplicate_rows if check_duplicates else None,
        "metrics": metrics,
        "thresholds": thresholds,
        "violations": violations,
        "interpretation_note": (
            "This report profiles CSV structure and basic value quality. "
            "It does not validate physical units, license terms, label semantics, "
            "sensor-fault ground truth, or scientific suitability."
        ),
    }

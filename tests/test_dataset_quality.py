from __future__ import annotations

import hashlib

import pytest

from iot_sensor_integrity.registry.dataset_quality import profile_csv_dataset


def _write_csv(tmp_path, text, name="dataset.csv"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8", newline="")
    return path


def test_quality_profile_passes_explicit_schema_and_value_thresholds(tmp_path):
    source = _write_csv(
        tmp_path,
        "timestamp,sensor_id,value\n"
        "2026-01-01T00:00:00Z,s1,1.0\n"
        "2026-01-01T00:01:00Z,s2,2.5\n",
    )
    report = profile_csv_dataset(
        source,
        expected_columns=["timestamp", "sensor_id", "value"],
        expected_row_count=2,
        required_columns=["sensor_id"],
        numeric_columns=["value"],
        timestamp_columns=["timestamp"],
        quality_thresholds={
            "max_missing_rate": 0.0,
            "max_malformed_row_rate": 0.0,
            "max_invalid_numeric_rate": 0.0,
            "max_invalid_timestamp_rate": 0.0,
        },
    )

    assert report["status"] == "pass"
    assert report["scan_complete"] is True
    assert report["rows_scanned"] == 2
    assert report["row_count_matches"] is True
    assert report["schema_valid"] is True
    assert report["source_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert report["numeric_quality"]["value"] == {
        "values_checked": 2,
        "invalid_count": 0,
        "invalid_rate": 0.0,
    }
    assert report["timestamp_quality"]["timestamp"]["invalid_count"] == 0


def test_profile_reports_missing_values_invalid_numeric_and_timestamps(tmp_path):
    source = _write_csv(
        tmp_path,
        "timestamp,sensor_id,value\n"
        "2026-01-01T00:00:00Z,s1,1.0\n"
        "not-a-time,,not-numeric\n",
    )
    report = profile_csv_dataset(
        source,
        required_columns=["sensor_id"],
        numeric_columns=["value"],
        timestamp_columns=["timestamp"],
        quality_thresholds={
            "max_missing_rate": 0.0,
            "max_invalid_numeric_rate": 0.0,
            "max_invalid_timestamp_rate": 0.0,
        },
    )

    assert report["status"] == "fail"
    assert report["missing_values"]["sensor_id"]["missing_count"] == 1
    assert report["required_missing_counts"]["sensor_id"] == 1
    assert report["numeric_quality"]["value"]["invalid_count"] == 1
    assert report["timestamp_quality"]["timestamp"]["invalid_count"] == 1
    assert {item["metric"] for item in report["violations"]} >= {
        "max_missing_rate",
        "max_invalid_numeric_rate",
        "max_invalid_timestamp_rate",
    }


def test_profile_counts_malformed_row_width_and_missing_cells(tmp_path):
    source = _write_csv(tmp_path, "sensor,value\ns1,1.0\ns2\n")
    report = profile_csv_dataset(
        source,
        quality_thresholds={"max_malformed_row_rate": 0.0},
    )

    assert report["malformed_rows"] == 1
    assert report["missing_values"]["value"]["missing_count"] == 1
    assert report["status"] == "fail"
    assert report["violations"][0]["metric"] == "max_malformed_row_rate"


def test_duplicate_check_is_opt_in_and_requires_a_memory_bound(tmp_path):
    source = _write_csv(tmp_path, "sensor,value\ns1,1\ns1,1\ns2,2\n")
    with pytest.raises(ValueError, match="requires max_rows"):
        profile_csv_dataset(source, check_duplicates=True)

    report = profile_csv_dataset(
        source,
        max_rows=10,
        check_duplicates=True,
        quality_thresholds={"max_duplicate_row_rate": 0.25},
    )
    assert report["duplicate_rows"] == 1
    assert report["metrics"]["max_duplicate_row_rate"] == pytest.approx(1 / 3)
    assert report["status"] == "fail"


def test_row_limit_reports_partial_unless_the_file_ends_at_the_limit(tmp_path):
    longer = _write_csv(tmp_path, "value\n1\n2\n3\n", "longer.csv")
    partial = profile_csv_dataset(longer, max_rows=2)
    assert partial["rows_scanned"] == 2
    assert partial["scan_complete"] is False
    assert partial["status"] == "partial"

    exact = _write_csv(tmp_path, "value\n1\n2\n", "exact.csv")
    complete = profile_csv_dataset(exact, max_rows=2, expected_row_count=2)
    assert complete["rows_scanned"] == 2
    assert complete["scan_complete"] is True
    assert complete["row_count_matches"] is True
    assert complete["status"] == "profiled_review_required"


def test_schema_mismatch_duplicate_headers_and_expected_row_count_are_reported(tmp_path):
    source = _write_csv(tmp_path, "sensor,sensor,value\ns1,s2,1.0\n")
    report = profile_csv_dataset(
        source,
        expected_columns=["sensor", "timestamp", "value"],
        expected_row_count=2,
        quality_thresholds={"max_missing_rate": 0.0},
    )

    assert report["header_valid"] is False
    assert report["schema_valid"] is False
    assert report["schema"]["duplicate_headers"] == ["sensor"]
    assert report["schema"]["missing_columns"] == ["timestamp"]
    assert report["violations"][0]["metric"] == "header_valid"
    assert any(item["metric"] == "schema_valid" for item in report["violations"])
    assert any(item["metric"] == "expected_row_count" for item in report["violations"])


def test_timestamp_report_distinguishes_invalid_and_timezone_naive_values(tmp_path):
    source = _write_csv(
        tmp_path,
        "timestamp,value\n"
        "2026-01-01T00:00:00Z,1\n"
        "2026-01-01T00:01:00,2\n"
        "bad-timestamp,3\n",
    )
    report = profile_csv_dataset(source, timestamp_columns=["timestamp"])

    assert report["timestamp_quality"]["timestamp"] == {
        "values_checked": 3,
        "invalid_count": 1,
        "invalid_rate": pytest.approx(1 / 3),
        "naive_timestamp_count": 1,
    }


def test_no_threshold_means_review_required_not_pass(tmp_path):
    source = _write_csv(tmp_path, "value\n1\n2\n")
    report = profile_csv_dataset(source)
    assert report["status"] == "profiled_review_required"
    assert report["violations"] == []


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"max_rows": 0}, ValueError, "max_rows must be a positive integer"),
        ({"expected_row_count": -1}, ValueError, "expected_row_count"),
        ({"expected_columns": ["value", "value"]}, ValueError, "unique non-empty strings"),
        ({"expected_columns": "value"}, ValueError, "sequence of unique non-empty strings"),
        ({"numeric_columns": ["missing"]}, ValueError, "configured_columns_present"),
        ({"quality_thresholds": {"unknown": 0.1}}, ValueError, "unknown quality threshold keys"),
        ({"quality_thresholds": {"max_missing_rate": float("nan")}}, ValueError, "finite number"),
        ({"missing_tokens": "NA"}, ValueError, "sequence of strings"),
    ],
)
def test_invalid_profile_options_are_rejected(tmp_path, kwargs, error, message):
    source = _write_csv(tmp_path, "value\n1\n")
    if kwargs.get("numeric_columns") == ["missing"]:
        report = profile_csv_dataset(source, **kwargs)
        assert report["status"] == "fail"
        assert report["schema"]["configured_columns_missing"] == ["missing"]
    else:
        with pytest.raises(error, match=message):
            profile_csv_dataset(source, **kwargs)


def test_profiler_rejects_empty_non_csv_and_missing_files(tmp_path):
    with pytest.raises(ValueError, match="CSV file is empty"):
        profile_csv_dataset(_write_csv(tmp_path, "", "empty.csv"))
    with pytest.raises(ValueError, match="CSV files only"):
        profile_csv_dataset(_write_csv(tmp_path, "value\n1\n", "data.txt"))
    with pytest.raises(FileNotFoundError):
        profile_csv_dataset(tmp_path / "missing.csv")


def test_missing_token_configuration_is_case_insensitive(tmp_path):
    source = _write_csv(tmp_path, "value\nNA\nunknown\n")
    report = profile_csv_dataset(
        source,
        missing_tokens=["NA", "unknown"],
        quality_thresholds={"max_missing_rate": 1.0},
    )
    assert report["missing_values"]["value"]["missing_count"] == 2
    assert report["status"] == "pass"

    source_with_blank = _write_csv(tmp_path, "value\\nNA\\nunknown\\n\\n", "blank.csv")
    blank_report = profile_csv_dataset(
        source_with_blank,
        missing_tokens=["NA", "unknown"],
        quality_thresholds={"max_missing_rate": 1.0},
    )
    assert blank_report["missing_values"]["value"]["missing_count"] == 3


def test_expected_columns_reject_names_that_duplicate_after_trimming(tmp_path):
    source = _write_csv(tmp_path, "sensor,value\ns1,1.0\n")
    with pytest.raises(ValueError, match="unique non-empty strings"):
        profile_csv_dataset(
            source,
            expected_columns=["sensor", " sensor "],
        )


def test_duplicate_detection_includes_cells_beyond_expected_header_width(tmp_path):
    source = _write_csv(
        tmp_path,
        "sensor,value\ns1,1.0,extra-a\ns1,1.0,extra-b\n",
    )
    report = profile_csv_dataset(
        source,
        check_duplicates=True,
        max_rows=10,
        quality_thresholds={
            "max_duplicate_row_rate": 0.0,
            "max_malformed_row_rate": 0.0,
        },
    )
    assert report["malformed_rows"] == 2
    assert report["duplicate_rows"] == 0
    assert report["status"] == "fail"
    assert any(item["metric"] == "max_malformed_row_rate" for item in report["violations"])


def test_duplicate_detection_caps_memory_bound(tmp_path):
    source = _write_csv(tmp_path, "value\n1\n")
    with pytest.raises(ValueError, match="supports max_rows up to 1000000"):
        profile_csv_dataset(source, check_duplicates=True, max_rows=1_000_001)


def test_invalid_numeric_and_timestamp_thresholds_use_worst_column_not_pooled_rate(
    tmp_path,
):
    source = _write_csv(
        tmp_path,
        "bad_numeric,good_numeric,bad_timestamp,good_timestamp\n"
        "not-a-number,1.0,not-a-time,2026-01-01T00:00:00Z\n"
        "still-bad,2.0,also-not-a-time,2026-01-01T00:01:00Z\n"
        "invalid-again,3.0,again-invalid,2026-01-01T00:02:00Z\n",
    )
    report = profile_csv_dataset(
        source,
        numeric_columns=["bad_numeric", "good_numeric"],
        timestamp_columns=["bad_timestamp", "good_timestamp"],
        quality_thresholds={
            "max_invalid_numeric_rate": 0.1,
            "max_invalid_timestamp_rate": 0.1,
        },
    )

    assert report["numeric_quality"]["bad_numeric"]["invalid_rate"] == 1.0
    assert report["numeric_quality"]["good_numeric"]["invalid_rate"] == 0.0
    assert report["timestamp_quality"]["bad_timestamp"]["invalid_rate"] == 1.0
    assert report["timestamp_quality"]["good_timestamp"]["invalid_rate"] == 0.0
    assert report["metrics"]["max_invalid_numeric_rate"] == 1.0
    assert report["metrics"]["max_invalid_timestamp_rate"] == 1.0
    assert report["status"] == "fail"
    assert {item["metric"] for item in report["violations"]} == {
        "max_invalid_numeric_rate",
        "max_invalid_timestamp_rate",
    }


def test_header_only_csv_never_passes_as_a_valid_nonempty_dataset(tmp_path):
    source = _write_csv(tmp_path, "sensor,value\n")
    report = profile_csv_dataset(
        source,
        expected_row_count=0,
        numeric_columns=["value"],
        quality_thresholds={
            "max_missing_rate": 0.0,
            "max_invalid_numeric_rate": 0.0,
        },
    )

    assert report["rows_scanned"] == 0
    assert report["scan_complete"] is True
    assert report["status"] == "fail"
    assert {
        "metric": "non_empty_dataset",
        "actual": 0,
        "minimum": 1,
        "detail": "CSV contains a header but no data rows",
    } in report["violations"]

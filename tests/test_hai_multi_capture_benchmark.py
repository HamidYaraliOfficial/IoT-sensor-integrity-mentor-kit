from __future__ import annotations

from pathlib import Path

import pytest

from experiments.scripts.run_hai_multi_capture_benchmark import (
    EXPECTED_TEST_FILES,
    build_result_rows,
    macro_summary,
    validate_capture_set,
)


def _touch_capture_set(root: Path) -> list[Path]:
    paths = []
    for name in EXPECTED_TEST_FILES:
        path = root / name
        path.write_bytes(b"test-fixture")
        paths.append(path)
    return paths


def test_validate_capture_set_requires_all_five_and_returns_canonical_order(tmp_path) -> None:
    paths = _touch_capture_set(tmp_path)
    result = validate_capture_set(list(reversed(paths)))
    assert [path.name for path in result] == list(EXPECTED_TEST_FILES)


def test_validate_capture_set_rejects_missing_duplicate_and_unknown_files(tmp_path) -> None:
    paths = _touch_capture_set(tmp_path)
    with pytest.raises(ValueError, match="missing"):
        validate_capture_set(paths[:-1])
    with pytest.raises(ValueError, match="duplicate"):
        validate_capture_set(paths + [paths[0]])
    extra = tmp_path / "test6.csv.gz"
    extra.write_bytes(b"extra")
    with pytest.raises(ValueError, match="unexpected"):
        validate_capture_set(paths[:-1] + [extra])


def test_macro_summary_is_descriptive_and_keeps_families_separate() -> None:
    base = {
        "capture": "test1.csv.gz",
        "evaluation_family": "scalar_tag_stream",
        "method": "robust_zscore_only",
        "precision": 0.5,
        "recall": 0.25,
        "f1": 1.0 / 3.0,
        "false_positive_rate": 0.05,
        "event_f1": 0.2,
        "eTaPR_f1": 0.1,
        "false_alarms_per_unit_hour": 2.0,
    }
    second = {**base, "capture": "test2.csv.gz", "f1": 0.5, "eTaPR_f1": 0.3}
    process = {**base, "evaluation_family": "process_multivariate"}
    rows = macro_summary([base, second, process])
    assert len(rows) == 2
    scalar = next(row for row in rows if row["evaluation_family"] == "scalar_tag_stream")
    assert scalar["capture_count"] == 2
    assert scalar["f1_mean"] == pytest.approx((1.0 / 3.0 + 0.5) / 2.0)
    assert scalar["f1_sample_sd"] == pytest.approx(0.11785113019775792)
    assert "not a confidence interval" in scalar["statistic_type"]


def test_build_result_rows_rejects_label_leakage_and_inconsistent_capture() -> None:
    scalar = {
        "dataset": {
            "dataset_commit": "2a814cebc9a66b06c9e5cd545e2d72e65d383737",
            "target_capture": "hai-21.03/test1.csv.gz",
            "target_rows": 100,
            "target_attack_rows": 10,
        },
        "protocol": {"target_labels_used_for_fit_or_prediction": False},
        "method_summary": [{
            "method": "always_normal",
            "sensor_count": 8,
            "scored_rows": 800,
            "eTaPR_f1_macro": 0.0,
            "false_alarms_per_sensor_hour": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "false_positive_rate": 0.0,
            "event_f1": 0.0,
            "predicted_positive_rows": 0,
        }],
    }
    multivariate = {
        "dataset": {
            "commit": "2a814cebc9a66b06c9e5cd545e2d72e65d383737",
            "target_capture": "test1",
        },
        "protocol": {"target_labels_used_for_fit_or_prediction": False},
        "process_metrics": [{"method": "always_normal", "attack_rows": 20}],
        "method_summary": [{
            "method": "always_normal",
            "process_count": 4,
            "target_rows": 400,
            "eTaPR_macro_f1": 0.0,
            "false_alarms_per_process_hour": 0.0,
            "precision": 0.0,
            "recall": 0.0,
            "f1": 0.0,
            "false_positive_rate": 0.0,
            "event_f1": 0.0,
            "predicted_positive_rows": 0,
        }],
    }
    rows = build_result_rows("test1.csv.gz", scalar, multivariate)
    assert len(rows) == 2
    assert {row["evaluation_family"] for row in rows} == {
        "scalar_tag_stream", "process_multivariate"
    }
    assert all(row["ground_truth_used_for_fit_or_prediction"] is False for row in rows)
    assert rows[0]["attack_positive_observations"] == 10
    assert rows[1]["attack_positive_observations"] == 20

    scalar["protocol"]["target_labels_used_for_fit_or_prediction"] = True
    with pytest.raises(AssertionError, match="leakage"):
        build_result_rows("test1.csv.gz", scalar, multivariate)

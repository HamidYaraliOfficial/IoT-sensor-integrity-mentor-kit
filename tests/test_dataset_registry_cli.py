from __future__ import annotations

import hashlib
import json

from iot_sensor_integrity.registry.dataset_cli import main


def _write_inputs(tmp_path, *, content=b"sensor,value\ns1,1.0\n"):
    dataset = tmp_path / "measurements.csv"
    dataset.write_bytes(content)
    metadata = tmp_path / "metadata.json"
    metadata.write_text(
        json.dumps(
            {
                "data_origin": "external",
                "license": "unknown",
                "usage_rights_verified": False,
                "source_url": "https://example.invalid/dataset",
                "row_count": 1,
                "columns": ["sensor", "value"],
            }
        ),
        encoding="utf-8",
    )
    return dataset, metadata


def test_dataset_cli_register_list_show_and_verify(tmp_path, capsys):
    dataset, metadata = _write_inputs(tmp_path)
    registry = tmp_path / "registry"
    common = ["--registry", str(registry), "--dataset-id", "demo-dataset", "--version", "v1"]

    result = main(
        [
            "register",
            "--registry",
            str(registry),
            "--file",
            str(dataset),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
            "--metadata-json",
            str(metadata),
        ]
    )
    registered = json.loads(capsys.readouterr().out)
    assert result == 0
    assert registered["status"] == "registered"
    assert registered["dataset"]["sha256"]

    result = main(["list", "--registry", str(registry)])
    listed = json.loads(capsys.readouterr().out)
    assert result == 0
    assert listed["status"] == "ok"
    assert len(listed["datasets"]) == 1

    result = main(["show", *common])
    shown = json.loads(capsys.readouterr().out)
    assert result == 0
    assert shown["dataset"]["dataset_id"] == "demo-dataset"

    result = main(["verify", *common])
    verified = json.loads(capsys.readouterr().out)
    assert result == 0
    assert verified["status"] == "verified"
    assert verified["verified"] is True


def test_dataset_cli_verify_returns_nonzero_after_artifact_tampering(tmp_path, capsys):
    dataset, metadata = _write_inputs(tmp_path)
    registry = tmp_path / "registry"
    assert main(
        [
            "register",
            "--registry",
            str(registry),
            "--file",
            str(dataset),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
            "--metadata-json",
            str(metadata),
        ]
    ) == 0
    record = json.loads(capsys.readouterr().out)["dataset"]
    artifact = registry / record["artifact_path"]
    artifact.write_bytes(b"tampered\n")

    result = main(
        [
            "verify",
            "--registry",
            str(registry),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
        ]
    )
    report = json.loads(capsys.readouterr().out)
    assert result == 2
    assert report["status"] == "integrity_error"
    assert report["verified"] is False


def test_dataset_cli_reports_invalid_metadata_json_without_registering(tmp_path, capsys):
    dataset = tmp_path / "data.csv"
    dataset.write_text("value\n1\n", encoding="utf-8")
    metadata = tmp_path / "metadata.json"
    metadata.write_text("[]", encoding="utf-8")
    registry = tmp_path / "registry"

    result = main(
        [
            "register",
            "--registry",
            str(registry),
            "--file",
            str(dataset),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
            "--metadata-json",
            str(metadata),
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert error["status"] == "error"
    assert "metadata JSON must contain an object" in error["message"]

    listing = main(["list", "--registry", str(registry)])
    assert json.loads(capsys.readouterr().out)["datasets"] == []
    assert listing == 0


def test_dataset_cli_reports_immutable_version_conflict_as_json(tmp_path, capsys):
    dataset, metadata = _write_inputs(tmp_path)
    registry = tmp_path / "registry"
    args = [
        "register",
        "--registry",
        str(registry),
        "--file",
        str(dataset),
        "--dataset-id",
        "demo-dataset",
        "--version",
        "v1",
        "--metadata-json",
        str(metadata),
    ]
    assert main(args) == 0
    capsys.readouterr()
    dataset.write_bytes(b"different-content\n")

    result = main(args)
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert error["error_type"] == "FileExistsError"
    assert "immutable" in error["message"]


def test_dataset_cli_exports_draft_card_without_overwriting_existing_file(
    tmp_path, capsys
):
    dataset, metadata = _write_inputs(tmp_path)
    registry = tmp_path / "registry"
    register_args = [
        "register",
        "--registry",
        str(registry),
        "--file",
        str(dataset),
        "--dataset-id",
        "demo-dataset",
        "--version",
        "v1",
        "--metadata-json",
        str(metadata),
    ]
    assert main(register_args) == 0
    record = json.loads(capsys.readouterr().out)["dataset"]

    output = tmp_path / "cards" / "demo-dataset-v1.md"
    args = [
        "card",
        "--registry",
        str(registry),
        "--dataset-id",
        "demo-dataset",
        "--version",
        "v1",
        "--output",
        str(output),
    ]
    result = main(args)
    report = json.loads(capsys.readouterr().out)
    assert result == 0
    assert report["status"] == "card_exported"
    assert report["sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert report["size_bytes"] == output.stat().st_size
    card = output.read_text(encoding="utf-8")
    assert "# Dataset Card: demo-dataset @ v1" in card
    assert record["sha256"] in card
    assert "Human review is required" in card

    result = main(args)
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert error["error_type"] == "FileExistsError"
    assert output.read_text(encoding="utf-8") == card


def test_dataset_cli_refuses_to_export_card_for_tampered_dataset(tmp_path, capsys):
    dataset, metadata = _write_inputs(tmp_path)
    registry = tmp_path / "registry"
    assert main(
        [
            "register",
            "--registry",
            str(registry),
            "--file",
            str(dataset),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
            "--metadata-json",
            str(metadata),
        ]
    ) == 0
    record = json.loads(capsys.readouterr().out)["dataset"]
    (registry / record["artifact_path"]).write_bytes(b"tampered\n")

    output = tmp_path / "should-not-exist.md"
    result = main(
        [
            "card",
            "--registry",
            str(registry),
            "--dataset-id",
            "demo-dataset",
            "--version",
            "v1",
            "--output",
            str(output),
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert "checksum verification" in error["message"]
    assert not output.exists()


def _set_quality_metadata(metadata_path, *, max_missing_rate=0.0):
    payload = json.loads(metadata_path.read_text(encoding="utf-8"))
    payload.update(
        {
            "row_count": 2,
            "columns": ["timestamp", "sensor", "value"],
            "required_columns": ["sensor"],
            "numeric_columns": ["value"],
            "timestamp_columns": ["timestamp"],
            "quality_thresholds": {
                "max_missing_rate": max_missing_rate,
                "max_malformed_row_rate": 0.0,
                "max_invalid_numeric_rate": 0.0,
                "max_invalid_timestamp_rate": 0.0,
            },
        }
    )
    metadata_path.write_text(json.dumps(payload), encoding="utf-8")


def _register_quality_dataset(tmp_path, capsys, *, csv_content, max_missing_rate=0.0):
    dataset, metadata = _write_inputs(
        tmp_path,
        content=csv_content,
    )
    _set_quality_metadata(metadata, max_missing_rate=max_missing_rate)
    registry = tmp_path / "quality-registry"
    result = main(
        [
            "register",
            "--registry",
            str(registry),
            "--file",
            str(dataset),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--metadata-json",
            str(metadata),
        ]
    )
    record = json.loads(capsys.readouterr().out)["dataset"]
    assert result == 0
    return registry, record


def test_dataset_cli_profiles_registered_csv_and_hashes_report(tmp_path, capsys):
    registry, record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    output = tmp_path / "quality" / "report.json"
    result = main(
        [
            "profile",
            "--registry",
            str(registry),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--output",
            str(output),
        ]
    )
    response = json.loads(capsys.readouterr().out)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result == 0
    assert response["status"] == "profiled"
    assert response["profile_status"] == "pass"
    assert response["sha256"] == hashlib.sha256(output.read_bytes()).hexdigest()
    assert response["size_bytes"] == output.stat().st_size
    assert report["status"] == "pass"
    assert report["dataset_id"] == "quality-sensors"
    assert report["version"] == "v1"
    assert report["registry_sha256"] == record["sha256"]
    assert report["source_sha256"] == record["sha256"]
    assert report["rows_scanned"] == 2
    assert report["scan_complete"] is True


def test_dataset_cli_writes_failure_report_and_returns_nonzero(tmp_path, capsys):
    registry, _record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,,2.0\n"
        ),
    )
    output = tmp_path / "quality-fail.json"
    result = main(
        [
            "profile",
            "--registry",
            str(registry),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--output",
            str(output),
        ]
    )
    response = json.loads(capsys.readouterr().out)
    report = json.loads(output.read_text(encoding="utf-8"))

    assert result == 2
    assert response["status"] == "profiled"
    assert response["profile_status"] == "fail"
    assert report["required_missing_counts"]["sensor"] == 1
    assert report["violations"]


def test_dataset_cli_reports_partial_sample_and_requires_bound_for_duplicates(
    tmp_path, capsys
):
    registry, _record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    output = tmp_path / "partial.json"
    result = main(
        [
            "profile",
            "--registry",
            str(registry),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--output",
            str(output),
            "--max-rows",
            "1",
        ]
    )
    response = json.loads(capsys.readouterr().out)
    report = json.loads(output.read_text(encoding="utf-8"))
    assert result == 2
    assert response["profile_status"] == "partial"
    assert report["scan_complete"] is False
    assert report["rows_scanned"] == 1

    duplicate_output = tmp_path / "duplicate-check.json"
    duplicate_result = main(
        [
            "profile",
            "--registry",
            str(registry),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--output",
            str(duplicate_output),
            "--check-duplicates",
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert duplicate_result == 2
    assert "requires max_rows" in error["message"]
    assert not duplicate_output.exists()


def test_dataset_cli_refuses_to_profile_tampered_registered_csv(tmp_path, capsys):
    registry, record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    (registry / record["artifact_path"]).write_bytes(b"tampered\n")
    output = tmp_path / "tampered-profile.json"

    result = main(
        [
            "profile",
            "--registry",
            str(registry),
            "--dataset-id",
            "quality-sensors",
            "--version",
            "v1",
            "--output",
            str(output),
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert "checksum verification" in error["message"]
    assert not output.exists()


def test_dataset_cli_attaches_hash_matched_quality_report_to_card(tmp_path, capsys):
    registry, record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    profile_output = tmp_path / "quality" / "report.json"
    assert main(
        [
            "profile",
            "--registry", str(registry),
            "--dataset-id", "quality-sensors",
            "--version", "v1",
            "--output", str(profile_output),
        ]
    ) == 0
    profile_response = json.loads(capsys.readouterr().out)
    profile_bytes = profile_output.read_bytes()
    profile_hash = hashlib.sha256(profile_bytes).hexdigest()

    card_output = tmp_path / "cards" / "quality-sensors-v1.md"
    result = main(
        [
            "card",
            "--registry", str(registry),
            "--dataset-id", "quality-sensors",
            "--version", "v1",
            "--quality-report", str(profile_output),
            "--output", str(card_output),
        ]
    )
    response = json.loads(capsys.readouterr().out)
    card = card_output.read_text(encoding="utf-8")

    assert result == 0
    assert profile_response["profile_status"] == "pass"
    assert response["status"] == "card_exported"
    assert response["quality_report_sha256"] == profile_hash
    assert response["sha256"] == hashlib.sha256(card_output.read_bytes()).hexdigest()
    assert "## Automated structural quality profile" in card
    assert "Profile status: pass" in card
    assert "Rows scanned: 2" in card
    assert record["sha256"] in card
    assert profile_hash in card


def test_dataset_cli_rejects_quality_report_for_another_dataset_version(
    tmp_path, capsys
):
    registry, _record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    profile_output = tmp_path / "quality" / "report.json"
    assert main(
        [
            "profile",
            "--registry", str(registry),
            "--dataset-id", "quality-sensors",
            "--version", "v1",
            "--output", str(profile_output),
        ]
    ) == 0
    capsys.readouterr()
    report = json.loads(profile_output.read_text(encoding="utf-8"))
    report["dataset_id"] = "different-dataset"
    profile_output.write_text(
        json.dumps(report, ensure_ascii=False),
        encoding="utf-8",
    )

    card_output = tmp_path / "cards" / "must-not-exist.md"
    result = main(
        [
            "card",
            "--registry", str(registry),
            "--dataset-id", "quality-sensors",
            "--version", "v1",
            "--quality-report", str(profile_output),
            "--output", str(card_output),
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert error["error_type"] == "ValueError"
    assert "dataset_id does not match" in error["message"]
    assert not card_output.exists()


def test_dataset_cli_rejects_invalid_quality_report_without_card(tmp_path, capsys):
    registry, _record = _register_quality_dataset(
        tmp_path,
        capsys,
        csv_content=(
            b"timestamp,sensor,value\n"
            b"2026-01-01T00:00:00Z,s1,1.0\n"
            b"2026-01-01T00:01:00Z,s2,2.0\n"
        ),
    )
    invalid_report = tmp_path / "invalid-report.json"
    invalid_report.write_text("[]", encoding="utf-8")
    card_output = tmp_path / "cards" / "invalid.md"
    result = main(
        [
            "card",
            "--registry", str(registry),
            "--dataset-id", "quality-sensors",
            "--version", "v1",
            "--quality-report", str(invalid_report),
            "--output", str(card_output),
        ]
    )
    error = json.loads(capsys.readouterr().err)
    assert result == 2
    assert "must contain an object" in error["message"]
    assert not card_output.exists()

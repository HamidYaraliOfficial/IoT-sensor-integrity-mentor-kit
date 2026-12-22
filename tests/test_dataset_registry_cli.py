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

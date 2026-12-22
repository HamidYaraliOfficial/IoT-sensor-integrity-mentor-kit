from __future__ import annotations

import pytest

from iot_sensor_integrity.registry.dataset_card import render_dataset_card


def _record(**metadata):
    return {
        "dataset_id": "swat-a1",
        "version": "1.0.0",
        "sha256": "a" * 64,
        "size_bytes": 128,
        "artifact_path": "artifacts/datasets/swat-a1/1.0.0/" + "a" * 64 + ".csv",
        "registered_at": "2026-12-22T00:00:00+00:00",
        "metadata": {
            "data_origin": "external",
            "license": "unknown",
            "usage_rights_verified": False,
            **metadata,
        },
    }


def test_dataset_card_contains_registry_integrity_and_required_review_fields():
    card = render_dataset_card(
        _record(
            provider="iTrust",
            source_url="https://example.invalid/swat",
            row_count=1000,
            sensor_columns=["FIT101", "LIT101"],
            timestamp_columns=["timestamp"],
            label_columns=["label"],
            limitations=["No guarantee that network attack labels indicate sensor forgery."],
        )
    )

    assert "# Dataset Card: swat-a1 @ 1.0.0" in card
    assert "SHA-256:" in card
    assert "a" * 64 in card
    assert "Size (bytes): 128" in card
    assert "Row count: 1000" in card
    assert "Sensor columns: FIT101; LIT101" in card
    assert "License status: Unresolved" in card
    assert "self-reported metadata" in card
    assert "Independent human review of usage and redistribution rights" in card
    assert "- [ ] Sampling frequency, timezone, and time semantics" in card
    assert "Draft generated from registry metadata" in card


def test_dataset_card_escapes_untrusted_metadata_without_double_escaping():
    card = render_dataset_card(
        _record(
            description="<script>alert('x')</script>",
            limitations=["<img src=x onerror=alert(1)>"],
        )
    )

    assert "<script>" not in card
    assert "<img" not in card
    assert "&lt;script&gt;" in card
    assert "&lt;img" in card
    assert "&amp;lt;script" not in card


def test_dataset_card_marks_missing_fields_and_review_items():
    card = render_dataset_card(_record())

    assert "Provider: Not provided" in card
    assert "DOI: Not provided" in card
    assert "Sampling frequency: Not provided" in card
    assert "Label columns: Not provided" in card
    assert "- [ ] Provider and acquisition route" in card
    assert "- [ ] License identifier, terms, and redistribution permission" in card


def test_dataset_card_does_not_claim_independent_review_when_all_fields_are_present():
    card = render_dataset_card(
        _record(
            provider="Research Institute",
            domain="industrial water treatment",
            source_url="https://example.invalid/swat",
            doi="10.0000/example",
            citation="Example Dataset, 2026",
            download_date_utc="2026-12-20",
            description="Sensor time series",
            license="CC-BY-4.0",
            license_url="https://creativecommons.org/licenses/by/4.0/",
            usage_rights_verified=True,
            row_count=10,
            columns=["timestamp", "sensor", "value"],
            sensor_columns=["sensor"],
            timestamp_columns=["timestamp"],
            sampling_frequency="1 Hz",
            label_columns=["label"],
            attack_types=["operational_fault"],
            label_policy="Operational label only",
            relevance_to_sensor_tampering="Not directly assessed",
            limitations=["Small sample"],
            notes="Review against source documentation.",
        )
    )

    assert "The listed metadata fields are present." in card
    assert "rights-review value is self-reported metadata" in card
    assert "License status: Unresolved" not in card


@pytest.mark.parametrize(
    ("record", "error", "message"),
    [
        (None, TypeError, "record must be a mapping"),
        ({}, ValueError, "record is missing required fields"),
        (
            {
                "dataset_id": "dataset",
                "version": "v1",
                "sha256": "a" * 64,
                "size_bytes": 0,
                "artifact_path": "file.csv",
                "metadata": [],
            },
            ValueError,
            "metadata must be a mapping",
        ),
    ],
)
def test_dataset_card_rejects_invalid_registry_records(record, error, message):
    with pytest.raises(error, match=message):
        render_dataset_card(record)


def test_dataset_card_rejects_invalid_license_and_rights_types():
    record = _record()
    record["metadata"]["license"] = ["not", "a", "license"]
    with pytest.raises(ValueError, match="license must be a string"):
        render_dataset_card(record)

    record = _record()
    record["metadata"]["usage_rights_verified"] = "yes"
    with pytest.raises(ValueError, match="usage_rights_verified must be boolean"):
        render_dataset_card(record)


def test_dataset_card_escapes_markdown_links_and_heading_in_metadata():
    card = render_dataset_card(
        _record(description="[click](https://evil.invalid/path) # injected heading")
    )

    assert "[click](" not in card
    assert r"\\[click\\]\\(https://evil\\.invalid/path\\)" in card
    assert r"\\# injected heading" in card

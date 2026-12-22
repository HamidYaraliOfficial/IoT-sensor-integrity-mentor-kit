"""Draft Markdown Dataset Cards generated from immutable registry metadata.

The renderer presents caller-supplied metadata only. It does not inspect dataset
contents or independently validate provenance, licensing, or label semantics.
"""
from __future__ import annotations

import html
import json
from collections.abc import Mapping
from typing import Any


def _plain_text(value: Any) -> str:
    """Convert JSON-compatible metadata to a normalized plain-text value."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, (list, tuple)):
        return "; ".join(_plain_text(item) for item in value)
    if isinstance(value, Mapping):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    text = str(value)
    return " ".join(text.replace("\r", " ").replace("\n", " ").split())


def _escape_markdown(text: str, *, special: set[str]) -> str:
    return "".join(
        f"\\{character}" if character in special else character
        for character in text
    )


def _display(value: Any) -> str:
    """Render untrusted metadata as HTML-safe, single-line Markdown text."""
    text = _plain_text(value)
    if not text:
        return "Not provided"
    # Escape Markdown syntax first, but leave angle brackets to HTML escaping;
    # escaping '>' with a backslash would corrupt entities such as &lt;script&gt;.
    markdown_special = set("\\*_{}[]()#+-.!|~") | {chr(96)}
    markdown_safe = _escape_markdown(text, special=markdown_special)
    return html.escape(markdown_safe, quote=True)


def _heading(value: Any) -> str:
    """Render a compact identifier safely inside a Markdown heading."""
    text = _plain_text(value)
    # Hyphen and period are ordinary identifier characters here; keep them
    # readable while escaping syntax that can create headings or links.
    markdown_special = set("\\*_{}[]()#+!|~") | {chr(96)}
    markdown_safe = _escape_markdown(text, special=markdown_special)
    return html.escape(markdown_safe, quote=True)


def _bullet(metadata: Mapping[str, Any], key: str, label: str) -> str:
    # Labels are fixed renderer strings, not untrusted metadata.
    return f"- {label}: {_display(metadata.get(key))}"


def render_dataset_card(record: Mapping[str, Any]) -> str:
    """Render a review-required Dataset Card draft from one registry record.

    Missing fields are shown as "Not provided" and collected in a review list.
    The output never claims independent license or source verification.
    """
    if not isinstance(record, Mapping):
        raise TypeError("record must be a mapping")
    required = ("dataset_id", "version", "sha256", "size_bytes", "artifact_path", "metadata")
    missing_record = [name for name in required if name not in record]
    if missing_record:
        raise ValueError(f"record is missing required fields: {', '.join(missing_record)}")
    metadata = record["metadata"]
    if not isinstance(metadata, Mapping):
        raise ValueError("record metadata must be a mapping")

    dataset_id = _display(record["dataset_id"])
    version = _display(record["version"])
    heading_dataset_id = _heading(record["dataset_id"])
    heading_version = _heading(record["version"])
    license_value = metadata.get("license", "unknown")
    rights_verified = metadata.get("usage_rights_verified", False)
    if not isinstance(license_value, str):
        raise ValueError("record metadata license must be a string")
    if not isinstance(rights_verified, bool):
        raise ValueError("record metadata usage_rights_verified must be boolean")

    fields = [
        ("provider", "Provider"),
        ("domain", "Domain"),
        ("source_url", "Source URL"),
        ("doi", "DOI"),
        ("citation", "Citation"),
        ("download_date_utc", "Download date (UTC)"),
        ("description", "Description"),
        ("data_origin", "Data origin"),
        ("license", "License"),
        ("license_url", "License URL"),
        ("usage_rights_verified", "Rights review reported by registrant"),
        ("row_count", "Row count"),
        ("columns", "Columns"),
        ("sensor_columns", "Sensor columns"),
        ("actuator_columns", "Actuator columns"),
        ("timestamp_columns", "Timestamp columns"),
        ("sampling_frequency", "Sampling frequency"),
        ("label_columns", "Label columns"),
        ("attack_types", "Attack types"),
        ("label_policy", "Label policy"),
        ("relevance_to_sensor_tampering", "Relevance to sensor tampering"),
        ("limitations", "Limitations"),
        ("notes", "Notes"),
    ]
    lines = [
        f"# Dataset Card: {heading_dataset_id} @ {heading_version}",
        "",
        "> **Draft generated from registry metadata. Human review is required before research use or redistribution.**",
        "",
        "## Artifact identity and integrity",
        "",
        f"- **Dataset ID:** {dataset_id}",
        f"- **Version:** {version}",
        f"- **SHA-256:** {_display(record['sha256'])}",
        f"- **Size (bytes):** {_display(record['size_bytes'])}",
        f"- **Registry artifact path:** {_display(record['artifact_path'])}",
        f"- **Registered at (UTC):** {_display(record.get('registered_at'))}",
        "",
        "## Provenance, license and access",
        "",
    ]
    provenance_keys = {
        "provider", "domain", "source_url", "doi", "citation",
        "download_date_utc", "data_origin", "license", "license_url",
        "usage_rights_verified",
    }
    for key, label in fields:
        if key in provenance_keys:
            lines.append(_bullet(metadata, key, label))
    if license_value in (None, "", "unknown", "VERIFY_BEFORE_USE"):
        lines.append("- **License status:** Unresolved; do not assume permission to use or redistribute.")
    lines.append(
        "- **Rights-review caveat:** the rights-review value is self-reported metadata. "
        "The registry does not validate the license, source terms, DOI, citation, or redistribution rights."
    )
    lines.extend(["", "## Dataset structure and sampling", ""])
    structure_keys = {
        "description", "row_count", "columns", "sensor_columns",
        "actuator_columns", "timestamp_columns", "sampling_frequency",
    }
    for key, label in fields:
        if key in structure_keys:
            lines.append(_bullet(metadata, key, label))
    lines.extend(["", "## Labels and intended use", ""])
    label_keys = {
        "label_columns", "attack_types", "label_policy",
        "relevance_to_sensor_tampering",
    }
    for key, label in fields:
        if key in label_keys:
            lines.append(_bullet(metadata, key, label))
    lines.extend(["", "## Limitations and notes", ""])
    for key, label in fields:
        if key in {"limitations", "notes"}:
            lines.append(_bullet(metadata, key, label))

    review_fields = [
        ("provider", "Provider and acquisition route"),
        ("source_url", "Source URL and access terms"),
        ("download_date_utc", "Download date and exact source version"),
        ("sampling_frequency", "Sampling frequency, timezone, and time semantics"),
        ("sensor_columns", "Sensor/actuator names, units, and physical meaning"),
        ("timestamp_columns", "Timestamp columns and missing/duplicate policy"),
        ("label_columns", "Point/event label definitions and annotation process"),
        ("limitations", "Limitations, exclusions, and unsuitable use cases"),
    ]
    missing_review = [
        label for key, label in review_fields
        if metadata.get(key) in (None, "", [], {})
    ]
    if license_value in (None, "", "unknown", "VERIFY_BEFORE_USE"):
        missing_review.append("License identifier, terms, and redistribution permission")
    if not rights_verified:
        missing_review.append("Independent human review of usage and redistribution rights")
    lines.extend(["", "## Required human review", ""])
    if missing_review:
        lines.append("The following items are missing or remain unverified:")
        lines.extend(f"- [ ] {html.escape(item, quote=True)}" for item in missing_review)
    else:
        lines.append(
            "The listed metadata fields are present. Their accuracy and legal status "
            "still require independent human review."
        )
    lines.extend(
        [
            "",
            "**Important:** this card is a structured summary of submitted metadata, not "
            "an audit of the raw file. Network-intrusion labels must not be interpreted as "
            "sensor-forgery labels without checking the dataset's annotation semantics.",
            "",
        ]
    )
    return "\n".join(lines)

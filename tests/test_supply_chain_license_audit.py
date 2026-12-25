from __future__ import annotations

import json

import pytest

from scripts import validate_supply_chain


PURL = "pkg:pypi/pydeck@0.9.4"


def _override() -> dict:
    return {
        "schema_version": 1,
        "reviewed_on": "2026-12-24",
        "overrides": [
            {
                "purl": PURL,
                "name": "pydeck",
                "version": "0.9.4",
                "spdx_license_id": "Apache-2.0",
                "source_url": "https://pypi.org/project/pydeck/0.9.4/",
                "upstream_reference_artifact": {
                    "filename": "pydeck-0.9.4-py2.py3-none-any.whl",
                    "sha256": "d9d5501e8aa82616751ff0649b2041dec774a2630c28d3655305f365de9e2895",
                },
                "provenance_available": False,
                "rationale": (
                    "The exact PyPI release page declares Apache License 2.0. "
                    "The SBOM omitted the field and the PyPI release file has no provenance."
                ),
            }
        ],
    }


def _write_override(tmp_path, monkeypatch, document: dict) -> None:
    path = tmp_path / "license-overrides.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    monkeypatch.setattr(validate_supply_chain, "LICENSE_OVERRIDES_PATH", path)


def test_license_override_resolves_only_the_exact_sbom_component(tmp_path, monkeypatch) -> None:
    _write_override(tmp_path, monkeypatch, _override())
    components = [
        {
            "name": "pydeck",
            "version": "0.9.4",
            "purl": PURL,
            "licenses": [],
        }
    ]

    report = validate_supply_chain.validate_license_metadata(components)

    assert report["status"] == "passed_with_explicit_upstream_overrides"
    assert report["sbom_components"] == 1
    assert report["components_with_license_metadata"] == 0
    assert report["unresolved_missing_license_metadata"] == []
    resolved = report["components_resolved_by_version_scoped_override"]
    assert len(resolved) == 1
    assert resolved[0]["spdx_license_id"] == "Apache-2.0"
    assert resolved[0]["provenance_available"] == "false"


def test_license_override_rejects_a_different_package_version(tmp_path, monkeypatch) -> None:
    _write_override(tmp_path, monkeypatch, _override())
    components = [
        {
            "name": "pydeck",
            "version": "0.9.5",
            "purl": "pkg:pypi/pydeck@0.9.5",
            "licenses": [],
        }
    ]

    with pytest.raises(SystemExit, match="identity mismatch"):
        validate_supply_chain.validate_license_metadata(components)


def test_license_audit_fails_for_unapproved_missing_metadata(tmp_path, monkeypatch) -> None:
    document = _override()
    document["overrides"] = []
    _write_override(tmp_path, monkeypatch, document)
    components = [
        {
            "name": "unknown-package",
            "version": "1.0.0",
            "purl": "pkg:pypi/unknown-package@1.0.0",
            "licenses": [],
        }
    ]

    with pytest.raises(SystemExit, match="missing license evidence"):
        validate_supply_chain.validate_license_metadata(components)


def test_license_audit_fails_when_an_override_is_stale_or_unused(tmp_path, monkeypatch) -> None:
    _write_override(tmp_path, monkeypatch, _override())
    components = [
        {
            "name": "pydeck",
            "version": "0.9.4",
            "purl": PURL,
            "licenses": [{"license": {"id": "Apache-2.0"}}],
        }
    ]

    with pytest.raises(SystemExit, match="Unused or stale"):
        validate_supply_chain.validate_license_metadata(components)


def test_license_override_rejects_an_invalid_upstream_checksum(tmp_path, monkeypatch) -> None:
    document = _override()
    document["overrides"][0]["upstream_reference_artifact"]["sha256"] = "not-a-sha256"
    _write_override(tmp_path, monkeypatch, document)
    components = [{"name": "pydeck", "version": "0.9.4", "purl": PURL, "licenses": []}]

    with pytest.raises(SystemExit, match="Invalid upstream reference SHA-256"):
        validate_supply_chain.validate_license_metadata(components)

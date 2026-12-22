"""Tests for checksum-verified PIADE downloads and CLI wiring."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from iot_sensor_integrity.evaluation import piade_download
from iot_sensor_integrity.cli.main import main


class FakeResponse:
    def __init__(
        self,
        content: bytes = b"",
        *,
        status: int = 200,
        chunk_size: int = 7,
        location: str | None = None,
    ):
        self.content = content
        self.status = status
        self.chunk_size = chunk_size
        self.offset = 0
        self.location = location
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self, size: int = -1) -> bytes:
        if self.offset >= len(self.content):
            return b""
        count = self.chunk_size if size < 0 else min(size, self.chunk_size)
        chunk = self.content[self.offset:self.offset + count]
        self.offset += len(chunk)
        return chunk

    def getheader(self, name: str):
        return self.location if name.casefold() == "location" else None

    def close(self) -> None:
        self.closed = True


def _fake_record(monkeypatch, content: bytes):
    expected_md5 = hashlib.md5(content, usedforsecurity=False).hexdigest()
    filename = "raw_data.csv"
    original = piade_download.PIADE_FILES[filename]
    monkeypatch.setitem(
        piade_download.PIADE_FILES,
        filename,
        {
            **original,
            "md5": expected_md5,
            "url": "https://zenodo.example.test/raw_data.csv",
        },
    )
    monkeypatch.setattr(
        piade_download,
        "PIADE_ALLOWED_HOSTS",
        frozenset({"zenodo.example.test"}),
    )
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["user_agent"] = request.get_header("User-agent")
        captured["timeout"] = timeout
        return FakeResponse(content)

    monkeypatch.setattr(piade_download, "_open_https", fake_urlopen)
    return captured, expected_md5


def test_piade_download_verifies_checksum_and_writes_sha256_manifest(tmp_path, monkeypatch):
    payload = b"interval_start,equipment_ID,type\n2020-01-01,s_1,production\n"
    captured, expected_md5 = _fake_record(monkeypatch, payload)

    result = piade_download.download_piade_dataset(
        tmp_path, files=("raw_data.csv",), timeout=12
    )
    target = tmp_path / "raw_data.csv"
    manifest_path = tmp_path / "piade_download_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert target.read_bytes() == payload
    assert captured["url"] == "https://zenodo.example.test/raw_data.csv"
    assert captured["user_agent"]
    assert captured["timeout"] == 12
    assert result["status"] == "downloaded"
    assert manifest["doi"] == "10.5281/zenodo.7071747"
    assert manifest["license"] == "CC-BY-4.0"
    assert manifest["files"][0]["md5"] == expected_md5
    assert manifest["files"][0]["sha256"] == hashlib.sha256(payload).hexdigest()
    assert manifest["files"][0]["official_md5_verified"] is True
    assert manifest["files"][0]["reused_existing_file"] is False
    assert not list(tmp_path.glob("*.part"))


def test_piade_download_discards_corrupt_transfer_and_keeps_existing_file(
    tmp_path, monkeypatch
):
    target = tmp_path / "raw_data.csv"
    target.write_bytes(b"previous-data")
    payload = b"corrupted-transfer"
    original = piade_download.PIADE_FILES["raw_data.csv"]
    monkeypatch.setitem(
        piade_download.PIADE_FILES,
        "raw_data.csv",
        {**original, "md5": "0" * 32},
    )
    monkeypatch.setattr(
        piade_download,
        "_open_https",
        lambda request, timeout: FakeResponse(payload),
    )

    with pytest.raises(ValueError, match="Official MD5 mismatch"):
        piade_download.download_piade_dataset(
            tmp_path, files=("raw_data.csv",), overwrite=True
        )
    assert target.read_bytes() == b"previous-data"
    assert not list(tmp_path.glob(".*.part"))


def test_piade_download_reuses_only_files_matching_official_md5(tmp_path, monkeypatch):
    payload = b"verified-file"
    target = tmp_path / "raw_data.csv"
    target.write_bytes(payload)
    captured, expected_md5 = _fake_record(monkeypatch, payload)

    result = piade_download.download_piade_dataset(
        tmp_path, files=("raw_data.csv",)
    )

    assert result["files"][0]["md5"] == expected_md5
    assert result["files"][0]["reused_existing_file"] is True
    assert "url" not in captured


def test_piade_download_refuses_to_replace_unverified_existing_file(tmp_path, monkeypatch):
    target = tmp_path / "raw_data.csv"
    target.write_bytes(b"unverified-existing-file")
    monkeypatch.setattr(
        piade_download,
        "_open_https",
        lambda request, timeout: pytest.fail("download must not start"),
    )
    with pytest.raises(FileExistsError, match="does not match"):
        piade_download.download_piade_dataset(
            tmp_path, files=("raw_data.csv",)
        )
    assert target.read_bytes() == b"unverified-existing-file"


@pytest.mark.parametrize(
    "files,timeout",
    [
        ((), 60),
        (("unknown.csv",), 60),
        (("raw_data.csv", "raw_data.csv"), 60),
        (("raw_data.csv",), 0),
        (("raw_data.csv",), True),
    ],
)
def test_piade_download_rejects_invalid_options(tmp_path, files, timeout):
    with pytest.raises(ValueError):
        piade_download.download_piade_dataset(
            tmp_path, files=files, timeout=timeout
        )


def test_piade_download_cli_wires_selected_files_and_output_directory(
    tmp_path, monkeypatch, capsys
):
    captured = {}

    def fake_download(output_dir, *, files, overwrite, timeout):
        captured.update({
            "output_dir": Path(output_dir),
            "files": tuple(files),
            "overwrite": overwrite,
            "timeout": timeout,
        })
        return {"status": "downloaded", "dataset_doi": "10.5281/zenodo.7071747"}

    monkeypatch.setattr(
        "iot_sensor_integrity.cli.main.download_piade_dataset",
        fake_download,
    )
    assert main([
        "piade-download",
        "--output-dir", str(tmp_path),
        "--files", "raw_data.csv",
        "--overwrite",
        "--timeout", "10",
    ]) == 0
    assert captured == {
        "output_dir": tmp_path,
        "files": ("raw_data.csv",),
        "overwrite": True,
        "timeout": 10.0,
    }
    assert json.loads(capsys.readouterr().out)["status"] == "downloaded"


@pytest.mark.parametrize(
    "url",
    [
        "http://zenodo.example.test/file.csv",
        "file:///etc/passwd",
        "ftp://zenodo.example.test/file.csv",
        "https://user:password@zenodo.example.test/file.csv",
    ],
)
def test_piade_downloader_rejects_non_https_or_credential_bearing_urls(
    tmp_path, monkeypatch, url
):
    original = piade_download.PIADE_FILES["raw_data.csv"]
    monkeypatch.setitem(
        piade_download.PIADE_FILES,
        "raw_data.csv",
        {**original, "url": url},
    )
    with pytest.raises(ValueError, match="credential-free HTTPS"):
        piade_download.download_piade_dataset(tmp_path, files=("raw_data.csv",))
    assert not list(tmp_path.glob(".*.part"))


def test_piade_redirect_handler_rejects_downgrade_and_non_https_targets():
    from urllib.request import Request

    handler = piade_download._HTTPSOnlyRedirectHandler()
    request = Request("https://zenodo.org/records/7071747/files/raw_data.csv")
    for destination in (
        "http://zenodo.org/records/7071747/files/raw_data.csv",
        "file:///etc/passwd",
        "https://user:password@cdn.example.test/file.csv",
    ):
        with pytest.raises(ValueError, match="credential-free HTTPS"):
            handler.redirect_request(
                request,
                object(),
                302,
                "Found",
                {},
                destination,
            )


def test_piade_redirect_handler_allows_https_target():
    from urllib.request import Request

    handler = piade_download._HTTPSOnlyRedirectHandler()
    request = Request("https://zenodo.org/records/7071747/files/raw_data.csv")
    redirected = handler.redirect_request(
        request,
        object(),
        302,
        "Found",
        {},
        "https://cdn.example.test/files/raw_data.csv",
    )
    assert redirected is not None
    assert redirected.full_url == "https://cdn.example.test/files/raw_data.csv"


@pytest.mark.parametrize(
    "url",
    [
        "http://zenodo.org/records/7071747/files/data.csv",
        "file:///etc/passwd",
        "ftp://zenodo.org/data.csv",
        "https://evil.example/data.csv",
        "https://zenodo.org.evil.example/data.csv",
        "https://user:password@zenodo.org/data.csv",
        "https://zenodo.org:8443/data.csv",
    ],
)
def test_piade_download_rejects_non_https_or_unapproved_urls(url):
    with pytest.raises(ValueError, match="HTTPS on an approved Zenodo host"):
        piade_download._validate_download_url(url)


def test_piade_download_rejects_untrusted_redirect_before_second_connection(
    monkeypatch,
):
    connections = []

    class FakeConnection:
        def __init__(self, host, *, port, timeout, context):
            connections.append({"host": host, "port": port, "timeout": timeout})
            self.response = FakeResponse(
                status=302,
                location="https://attacker.example/payload.csv",
            )

        def request(self, method, target, *, headers):
            assert method == "GET"
            assert target == "/records/7071747/file.csv"

        def getresponse(self):
            return self.response

        def close(self):
            pass

    monkeypatch.setattr(piade_download, "HTTPSConnection", FakeConnection)
    with pytest.raises(ValueError, match="HTTPS on an approved Zenodo host"):
        with piade_download._open_verified_https(
            "https://zenodo.org/records/7071747/file.csv",
            timeout=5,
            headers={"User-Agent": piade_download.USER_AGENT},
        ):
            pytest.fail("untrusted redirect must not be followed")

    assert connections == [{"host": "zenodo.org", "port": 443, "timeout": 5}]

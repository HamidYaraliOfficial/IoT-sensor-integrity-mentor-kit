"""Checksum-verified downloader for the public PIADE dataset."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

PIADE_DOI = "10.5281/zenodo.7071747"
PIADE_RECORD_URL = "https://zenodo.org/records/7071747"
PIADE_LICENSE = "CC-BY-4.0"
PIADE_VERSION = "1.0.0"
USER_AGENT = "iot-sensor-integrity-mentor-kit/1.6"
CHUNK_SIZE = 1024 * 1024
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_REDIRECTS = 5
PIADE_ALLOWED_HOSTS = frozenset({"zenodo.org"})

PIADE_FILES: dict[str, dict[str, str]] = {
    "raw_data.csv": {
        "url": "https://zenodo.org/records/7071747/files/raw_data.csv?download=1",
        "md5": "a0fc01fbfc9414b0f754cd0a8e70c429",
        "role": "event_based_raw_intervals",
    },
    "sequences_1h_data.csv": {
        "url": "https://zenodo.org/records/7071747/files/sequences_1h_data.csv?download=1",
        "md5": "5edf8a6806f272228d522c76825d955c",
        "role": "hourly_aggregated_sequences",
    },
}


def _require_https_url(url: str) -> None:
    """Reject non-HTTPS, credential-bearing, or non-Zenodo download targets."""
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").casefold()
        port = parsed.port
    except ValueError as exc:
        raise ValueError("PIADE download URL is malformed") from exc

    approved_host = any(
        hostname == allowed.casefold()
        or hostname.endswith("." + allowed.casefold())
        for allowed in PIADE_ALLOWED_HOSTS
    )
    if (
        parsed.scheme.casefold() != "https"
        or not hostname
        or not approved_host
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.fragment
    ):
        raise ValueError(
            "PIADE downloads and redirects must use approved credential-free HTTPS URLs"
        )


class _HTTPSOnlyRedirectHandler(HTTPRedirectHandler):
    """Allow redirects only to approved Zenodo HTTPS hosts."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_https(request: Request, *, timeout: float):
    """Open a validated HTTPS request with HTTPS-only, host-allowlisted redirects."""
    _require_https_url(request.full_url)
    opener = build_opener(_HTTPSOnlyRedirectHandler())
    return opener.open(request, timeout=timeout)


def _hash_file(path: Path) -> tuple[str, str, int]:
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK_SIZE):
            size += len(chunk)
            md5.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha256.hexdigest(), size


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    encoded = json.dumps(
        payload, ensure_ascii=False, indent=2, allow_nan=False
    ).encode("utf-8") + b"\n"
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".part", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def _validate_download_url(url: str) -> Any:
    """Accept only HTTPS URLs hosted by Zenodo or one of its subdomains."""
    if not isinstance(url, str) or not url:
        raise ValueError("PIADE download URL must be a non-empty HTTPS URL")
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").casefold()
        port = parsed.port
    except ValueError as exc:
        raise ValueError("PIADE download URL is malformed") from exc

    approved_host = any(
        hostname == allowed.casefold()
        or hostname.endswith("." + allowed.casefold())
        for allowed in PIADE_ALLOWED_HOSTS
    )
    if (
        parsed.scheme.casefold() != "https"
        or not hostname
        or not approved_host
        or parsed.username is not None
        or parsed.password is not None
        or port not in (None, 443)
        or parsed.fragment
    ):
        raise ValueError(
            "PIADE download URL must use HTTPS on an approved Zenodo host"
        )
    return parsed


@contextmanager
def _open_verified_https(
    url: str,
    *,
    timeout: float,
    headers: dict[str, str],
) -> Iterator[http.client.HTTPResponse]:
    """Open an HTTPS URL and revalidate every redirect before connecting."""
    current_url = url
    redirect_statuses = {301, 302, 303, 307, 308}

    for redirect_number in range(MAX_REDIRECTS + 1):
        parsed = _validate_download_url(current_url)
        hostname = parsed.hostname
        assert hostname is not None
        connection = http.client.HTTPSConnection(
            hostname,
            port=parsed.port or 443,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
        request_target = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        try:
            connection.request("GET", request_target, headers=headers)
            response = connection.getresponse()
        except Exception:
            connection.close()
            raise

        location = response.getheader("Location")
        if response.status in redirect_statuses and location:
            response.close()
            connection.close()
            if redirect_number >= MAX_REDIRECTS:
                raise OSError("PIADE download exceeded the redirect limit")
            current_url = urljoin(current_url, location)
            continue

        try:
            yield response
        finally:
            response.close()
            connection.close()
        return

    raise OSError("PIADE download exceeded the redirect limit")


def _download_one(
    filename: str,
    destination: Path,
    *,
    timeout: float,
    overwrite: bool,
) -> dict[str, Any]:
    metadata = PIADE_FILES[filename]
    expected_md5 = metadata["md5"]

    if destination.exists() and not overwrite:
        actual_md5, actual_sha256, size = _hash_file(destination)
        if actual_md5 != expected_md5:
            raise FileExistsError(
                f"{destination} already exists but does not match the official "
                "PIADE checksum; inspect it or pass overwrite=True"
            )
        return {
            "filename": filename,
            "path": str(destination),
            "bytes": size,
            "md5": actual_md5,
            "sha256": actual_sha256,
            "official_md5_verified": True,
            "reused_existing_file": True,
            "role": metadata["role"],
            "source_url": metadata["url"],
        }

    request = Request(
        metadata["url"],
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/csv,application/octet-stream;q=0.9,*/*;q=0.8",
        },
    )
    _require_https_url(request.full_url)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{filename}.", suffix=".part", dir=destination.parent
    )
    temporary = Path(temporary_name)
    md5 = hashlib.md5(usedforsecurity=False)
    sha256 = hashlib.sha256()
    size = 0

    try:
        with os.fdopen(descriptor, "wb") as output:
            with _open_https(request, timeout=timeout) as response:
                status = getattr(response, "status", 200)
                if status < 200 or status >= 300:
                    raise OSError(f"PIADE download returned HTTP status {status}")
                while chunk := response.read(CHUNK_SIZE):
                    size += len(chunk)
                    if size > MAX_FILE_BYTES:
                        raise ValueError(
                            f"{filename} exceeds the {MAX_FILE_BYTES}-byte safety limit"
                        )
                    md5.update(chunk)
                    sha256.update(chunk)
                    output.write(chunk)
            output.flush()
            os.fsync(output.fileno())

        actual_md5 = md5.hexdigest()
        if actual_md5 != expected_md5:
            raise ValueError(
                f"Official MD5 mismatch for {filename}: expected {expected_md5}, "
                f"received {actual_md5}; the temporary file was discarded"
            )
        os.replace(temporary, destination)
        return {
            "filename": filename,
            "path": str(destination),
            "bytes": size,
            "md5": actual_md5,
            "sha256": sha256.hexdigest(),
            "official_md5_verified": True,
            "reused_existing_file": False,
            "role": metadata["role"],
            "source_url": metadata["url"],
        }
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def download_piade_dataset(
    output_dir: str | Path,
    *,
    files: Sequence[str] = ("raw_data.csv", "sequences_1h_data.csv"),
    overwrite: bool = False,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Download selected PIADE files, verify MD5, and emit a SHA-256 manifest."""
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout must be a positive number")
    if not isinstance(overwrite, bool):
        raise ValueError("overwrite must be a boolean")
    if isinstance(files, (str, bytes)) or not isinstance(files, Sequence) or not files:
        raise ValueError("files must be a non-empty sequence of PIADE file names")
    normalized = tuple(str(filename).strip() for filename in files)
    if len(set(normalized)) != len(normalized):
        raise ValueError("files must not contain duplicates")
    unsupported = set(normalized) - set(PIADE_FILES)
    if unsupported:
        raise ValueError(f"unsupported PIADE file names: {sorted(unsupported)}")

    directory = Path(output_dir).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    downloaded = [
        _download_one(
            filename,
            directory / filename,
            timeout=float(timeout),
            overwrite=overwrite,
        )
        for filename in normalized
    ]

    manifest = {
        "manifest_version": 1,
        "dataset": "Packaging Industry Anomaly DEtection (PIADE)",
        "doi": PIADE_DOI,
        "record_url": PIADE_RECORD_URL,
        "version": PIADE_VERSION,
        "license": PIADE_LICENSE,
        "license_url": "https://creativecommons.org/licenses/by/4.0/",
        "citation": (
            "Tosato, D., Convento, E., Masiero, C., Susto, G. A., & Beghi, A. "
            "(2022). Packaging Industry Anomaly DEtection (PIADE) Dataset "
            "[Data set]. Zenodo. https://doi.org/10.5281/zenodo.7071747"
        ),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "checksum_policy": (
            "Official MD5 values from the Zenodo record are checked for transfer "
            "integrity; local SHA-256 values are recorded for reproducibility."
        ),
        "files": downloaded,
        "label_semantics": (
            "Operational process states and losses; the dataset does not provide "
            "cybersecurity attack ground truth."
        ),
    }
    manifest_path = directory / "piade_download_manifest.json"
    _write_json_atomic(manifest_path, manifest)
    return {
        "status": "downloaded",
        "dataset_doi": PIADE_DOI,
        "license": PIADE_LICENSE,
        "output_dir": str(directory),
        "files": downloaded,
        "manifest_path": str(manifest_path),
    }

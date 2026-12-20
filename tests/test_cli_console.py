"""Console compatibility tests for the command-line interface."""

from __future__ import annotations

import sys

from iot_sensor_integrity.cli.main import _configure_console_encoding


class _ReconfigurableStream:
    def __init__(self) -> None:
        self.settings: dict[str, str] | None = None

    def reconfigure(self, *, encoding: str, errors: str) -> None:
        self.settings = {"encoding": encoding, "errors": errors}


def test_windows_cli_configures_utf8_stdout_and_stderr(monkeypatch) -> None:
    stdout = _ReconfigurableStream()
    stderr = _ReconfigurableStream()
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.setattr(sys, "stderr", stderr)

    _configure_console_encoding()

    expected = {"encoding": "utf-8", "errors": "backslashreplace"}
    assert stdout.settings == expected
    assert stderr.settings == expected


def test_non_windows_cli_leaves_console_streams_unchanged(monkeypatch) -> None:
    stdout = _ReconfigurableStream()
    stderr = _ReconfigurableStream()
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(sys, "stdout", stdout)
    monkeypatch.setattr(sys, "stderr", stderr)

    _configure_console_encoding()

    assert stdout.settings is None
    assert stderr.settings is None

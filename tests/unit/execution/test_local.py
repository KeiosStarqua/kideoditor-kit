"""Local process execution tests (no ffmpeg required)."""

from __future__ import annotations

import sys

import pytest

from kideoditor_kit.execution import (
    ProcessNotFoundError,
    ProcessTimeoutError,
    find_executable,
    run_process,
)


def test_run_process_captures_output_and_exit_code():
    result = run_process(
        [sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr)"]
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "out"
    assert result.stderr.strip() == "err"


def test_run_process_returns_nonzero_and_honors_cwd(tmp_path):
    result = run_process(
        [sys.executable, "-c", "import os, sys; print(os.getcwd()); sys.exit(3)"],
        cwd=tmp_path,
    )
    assert result.returncode == 3
    assert result.stdout.strip() == str(tmp_path)


def test_run_process_missing_executable():
    with pytest.raises(ProcessNotFoundError):
        run_process(["kideo-definitely-missing-executable"])


def test_run_process_timeout():
    with pytest.raises(ProcessTimeoutError):
        run_process(
            [sys.executable, "-c", "import time; time.sleep(5)"],
            timeout=0.05,
        )


def test_find_executable_env_override_and_path(monkeypatch):
    monkeypatch.setenv("KIDEO_TEST_BIN", "/custom/bin/tool")
    assert find_executable("tool", env_var="KIDEO_TEST_BIN") == "/custom/bin/tool"

    monkeypatch.delenv("KIDEO_TEST_BIN", raising=False)
    monkeypatch.setattr("kideoditor_kit.execution.local.shutil.which", lambda name: f"/path/{name}")
    assert find_executable("tool", env_var="KIDEO_TEST_BIN") == "/path/tool"
    assert find_executable("missing") == "/path/missing"

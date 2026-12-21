"""Local process execution primitives."""

from __future__ import annotations

import os
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass
class ProcessResult:
    """Captured outcome of a local process invocation."""

    returncode: int
    stdout: str
    stderr: str


class ExecutionError(RuntimeError):
    """Base error for local process execution failures."""


class ProcessNotFoundError(ExecutionError):
    """The requested executable could not be started."""


class ProcessTimeoutError(ExecutionError):
    """The process exceeded its timeout."""


def run_process(
    command: Sequence[str],
    *,
    timeout: float | None = None,
    cwd: str | Path | None = None,
) -> ProcessResult:
    """Run a command and capture its text output."""
    argv = [str(part) for part in command]
    try:
        result = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(cwd) if cwd is not None else None,
            check=False,
        )
    except FileNotFoundError as exc:
        raise ProcessNotFoundError(f"process not found: {argv[0] if argv else ''}") from exc
    except subprocess.TimeoutExpired as exc:
        raise ProcessTimeoutError(f"process timed out after {timeout}s") from exc
    return ProcessResult(
        returncode=result.returncode,
        stdout=result.stdout or "",
        stderr=result.stderr or "",
    )


def find_executable(name: str, *, env_var: str | None = None) -> str | None:
    """Resolve an executable from an explicit env override first, then PATH."""
    if env_var is not None:
        override = os.environ.get(env_var)
        if override:
            return override
    return shutil.which(name)

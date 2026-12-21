"""FFmpeg/ffprobe discovery and command execution."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from ...execution import (
    ExecutionError,
    ProcessNotFoundError,
    ProcessTimeoutError,
    find_executable,
    run_process,
)


class FFmpegError(RuntimeError):
    """FFmpeg/ffprobe command failure with captured stderr."""


class FFmpegNotFoundError(FFmpegError):
    """FFmpeg or ffprobe binary could not be located."""


def ffmpeg_executable() -> str:
    """Resolve the ffmpeg binary from ``KIDEODITOR_FFMPEG`` or PATH."""
    found = find_executable("ffmpeg", env_var="KIDEODITOR_FFMPEG")
    if not found:
        raise FFmpegNotFoundError(
            "ffmpeg not found on PATH; install ffmpeg or set KIDEODITOR_FFMPEG"
        )
    return found


def ffprobe_executable() -> str:
    """Resolve the ffprobe binary from ``KIDEODITOR_FFPROBE`` or PATH."""
    found = find_executable("ffprobe", env_var="KIDEODITOR_FFPROBE")
    if not found:
        raise FFmpegNotFoundError(
            "ffprobe not found on PATH; install ffmpeg or set KIDEODITOR_FFPROBE"
        )
    return found


def ffmpeg_available() -> bool:
    try:
        ffmpeg_executable()
        return True
    except FFmpegNotFoundError:
        return False


def ffprobe_available() -> bool:
    try:
        ffprobe_executable()
        return True
    except FFmpegNotFoundError:
        return False


def ffmpeg_version() -> str | None:
    """Return the first line of ``ffmpeg -version`` or ``None`` when unavailable."""
    try:
        result = run_process([ffmpeg_executable(), "-version"], timeout=10)
    except (FFmpegNotFoundError, ExecutionError, OSError):
        return None
    lines = result.stdout.strip().splitlines()
    return lines[0] if lines else None


def has_filter(name: str) -> bool:
    """Check whether the installed ffmpeg exposes a named filter."""
    try:
        result = run_process([ffmpeg_executable(), "-hide_banner", "-filters"], timeout=10)
    except (FFmpegNotFoundError, ExecutionError, OSError):
        return False
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == name:
            return True
    return False


def default_command_flags(*, overwrite: bool = True, loglevel: str = "error") -> list[str]:
    return ["-hide_banner", "-nostdin", "-loglevel", loglevel, "-y" if overwrite else "-n"]


def run_ffmpeg(
    args: Sequence[str],
    *,
    dry_run: bool = False,
    overwrite: bool = True,
    timeout: float | None = None,
    cwd: str | Path | None = None,
) -> list[str]:
    """Run ffmpeg with ``args`` (which include the output); return the full command."""
    command = [ffmpeg_executable(), *default_command_flags(overwrite=overwrite), *map(str, args)]
    if dry_run:
        return command
    try:
        result = run_process(command, timeout=timeout, cwd=cwd)
    except ProcessNotFoundError as exc:
        raise FFmpegNotFoundError(
            "ffmpeg not found; install ffmpeg or set KIDEODITOR_FFMPEG"
        ) from exc
    except ProcessTimeoutError as exc:
        raise FFmpegError(f"ffmpeg timed out after {timeout}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[-2000:]
        raise FFmpegError(f"ffmpeg failed (exit {result.returncode}): {detail}")
    return command


def ffmpeg_stderr(
    args: Sequence[str],
    *,
    loglevel: str = "info",
    timeout: float | None = None,
) -> str:
    """Run ffmpeg analysis command and return stderr (where filters log their results)."""
    command = [
        ffmpeg_executable(),
        "-hide_banner",
        "-nostdin",
        "-loglevel",
        loglevel,
        *map(str, args),
    ]
    try:
        result = run_process(command, timeout=timeout)
    except ProcessNotFoundError as exc:
        raise FFmpegNotFoundError(
            "ffmpeg not found; install ffmpeg or set KIDEODITOR_FFMPEG"
        ) from exc
    except ProcessTimeoutError as exc:
        raise FFmpegError(f"ffmpeg timed out after {timeout}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()[-2000:]
        raise FFmpegError(f"ffmpeg failed (exit {result.returncode}): {detail}")
    return result.stderr


__all__ = [
    "FFmpegError",
    "FFmpegNotFoundError",
    "default_command_flags",
    "ffmpeg_available",
    "ffmpeg_executable",
    "ffmpeg_stderr",
    "ffmpeg_version",
    "ffprobe_available",
    "ffprobe_executable",
    "has_filter",
    "run_ffmpeg",
]

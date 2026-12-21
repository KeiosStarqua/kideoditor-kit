"""`kd ffmpeg` commands: inspect the FFmpeg backend adapter."""

from __future__ import annotations

from typing import Any

import typer

from ...context import run_command
from ...options import JsonFlag, OutputFormat
from ...output import CommandResult

ffmpeg_app = typer.Typer(
    no_args_is_help=True,
    help="Inspect the FFmpeg engine backend.",
)


def _resolve(resolver: Any) -> str | None:
    try:
        return str(resolver())
    except Exception:  # noqa: BLE001
        return None


def ffmpeg_info_impl() -> CommandResult:
    from ....adapters.ffmpeg import (
        ffmpeg_available,
        ffmpeg_executable,
        ffmpeg_version,
        ffprobe_available,
        ffprobe_executable,
    )

    available = bool(ffmpeg_available() and ffprobe_available())
    version = ffmpeg_version() if available else None
    paths = {
        "ffmpeg": _resolve(ffmpeg_executable),
        "ffprobe": _resolve(ffprobe_executable),
    }
    data = {"available": available, "version": version, "paths": paths}
    human = [
        f"ffmpeg  {'available' if available else 'unavailable'}"
        + (f"  {version}" if version else ""),
        f"ffmpeg: {paths['ffmpeg'] or 'not found'}",
        f"ffprobe: {paths['ffprobe'] or 'not found'}",
    ]
    return CommandResult(data=data, human=human)


@ffmpeg_app.command("info")
def ffmpeg_info(
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show FFmpeg availability, version and executable paths."""
    run_command("ffmpeg info", lambda: ffmpeg_info_impl(), fmt=fmt, as_json=as_json)

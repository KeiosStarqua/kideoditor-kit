"""Compatibility shim re-exporting the ffmpeg adapter public API."""

from __future__ import annotations

from ..adapters.ffmpeg.client import (
    FFmpegError,
    FFmpegNotFoundError,
    default_command_flags,
    ffmpeg_available,
    ffmpeg_executable,
    ffmpeg_stderr,
    ffmpeg_version,
    ffprobe_available,
    ffprobe_executable,
    has_filter,
    run_ffmpeg,
)
from ..adapters.ffmpeg.probe import _as_float as _as_float
from ..adapters.ffmpeg.probe import _as_int as _as_int
from ..adapters.ffmpeg.probe import _as_str_map as _as_str_map
from ..adapters.ffmpeg.probe import (
    media_info_from_ffprobe,
    probe,
)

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
    "media_info_from_ffprobe",
    "probe",
    "run_ffmpeg",
]

"""FFmpeg/ffprobe adapter public API."""

from __future__ import annotations

from .arguments import (
    DEFAULT_AUDIO_ARGS,
    DEFAULT_VIDEO_ARGS,
    FASTSTART_SUFFIXES,
    default_encode_args,
    faststart_args,
    scale_filter,
)
from .client import (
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
from .filters import escape_filter_text, quote_filter_path
from .probe import media_info_from_ffprobe, probe
from .render import RenderResult, check_output, render_media

__all__ = [
    "DEFAULT_AUDIO_ARGS",
    "DEFAULT_VIDEO_ARGS",
    "FASTSTART_SUFFIXES",
    "FFmpegError",
    "FFmpegNotFoundError",
    "RenderResult",
    "check_output",
    "default_command_flags",
    "default_encode_args",
    "escape_filter_text",
    "faststart_args",
    "ffmpeg_available",
    "ffmpeg_executable",
    "ffmpeg_stderr",
    "ffmpeg_version",
    "ffprobe_available",
    "ffprobe_executable",
    "has_filter",
    "media_info_from_ffprobe",
    "probe",
    "quote_filter_path",
    "render_media",
    "run_ffmpeg",
    "scale_filter",
]

"""Core foundation: media models, ffmpeg execution, timebase and render helpers."""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS = {
    "FFmpegError": "ffmpeg",
    "FFmpegNotFoundError": "ffmpeg",
    "ffmpeg_available": "ffmpeg",
    "ffmpeg_executable": "ffmpeg",
    "ffmpeg_version": "ffmpeg",
    "ffprobe_available": "ffmpeg",
    "ffprobe_executable": "ffmpeg",
    "has_filter": "ffmpeg",
    "probe": "ffmpeg",
    "run_ffmpeg": "ffmpeg",
    "MediaInfo": "models",
    "StreamInfo": "models",
    "RenderResult": "render",
    "check_output": "render",
    "DEFAULT_AUDIO_ARGS": "render",
    "DEFAULT_VIDEO_ARGS": "render",
    "default_encode_args": "render",
    "faststart_args": "render",
    "render_media": "render",
    "scale_filter": "render",
    "DEFAULT_FPS": "timebase",
    "format_time": "timebase",
    "format_timecode": "timebase",
    "frames_to_seconds": "timebase",
    "parse_frame_rate": "timebase",
    "parse_time": "timebase",
    "seconds_to_frames": "timebase",
    "snap_seconds": "timebase",
}

__all__ = [
    "DEFAULT_AUDIO_ARGS",
    "DEFAULT_FPS",
    "DEFAULT_VIDEO_ARGS",
    "FFmpegError",
    "FFmpegNotFoundError",
    "MediaInfo",
    "RenderResult",
    "StreamInfo",
    "check_output",
    "default_encode_args",
    "faststart_args",
    "ffmpeg_available",
    "ffmpeg_executable",
    "ffmpeg_version",
    "ffprobe_available",
    "ffprobe_executable",
    "format_time",
    "format_timecode",
    "frames_to_seconds",
    "has_filter",
    "parse_frame_rate",
    "parse_time",
    "probe",
    "render_media",
    "run_ffmpeg",
    "scale_filter",
    "seconds_to_frames",
    "snap_seconds",
]


def __getattr__(name: str) -> Any:
    """Load core symbols from their submodule on first access."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(f".{module_name}", __name__), name)
    globals()[name] = value
    return value

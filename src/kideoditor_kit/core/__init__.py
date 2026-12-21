"""Core foundation: media models, ffmpeg execution, timebase and render helpers."""

from __future__ import annotations

import importlib
from typing import Any

_EXPORTS = {
    "FFmpegError": "kideoditor_kit.adapters.ffmpeg.client",
    "FFmpegNotFoundError": "kideoditor_kit.adapters.ffmpeg.client",
    "ffmpeg_available": "kideoditor_kit.adapters.ffmpeg.client",
    "ffmpeg_executable": "kideoditor_kit.adapters.ffmpeg.client",
    "ffmpeg_version": "kideoditor_kit.adapters.ffmpeg.client",
    "ffprobe_available": "kideoditor_kit.adapters.ffmpeg.client",
    "ffprobe_executable": "kideoditor_kit.adapters.ffmpeg.client",
    "has_filter": "kideoditor_kit.adapters.ffmpeg.client",
    "run_ffmpeg": "kideoditor_kit.adapters.ffmpeg.client",
    "probe": "kideoditor_kit.adapters.ffmpeg.probe",
    "MediaInfo": "kideoditor_kit.contracts.media",
    "StreamInfo": "kideoditor_kit.contracts.media",
    "RenderResult": "kideoditor_kit.adapters.ffmpeg.render",
    "check_output": "kideoditor_kit.adapters.ffmpeg.render",
    "render_media": "kideoditor_kit.adapters.ffmpeg.render",
    "DEFAULT_AUDIO_ARGS": "kideoditor_kit.adapters.ffmpeg.arguments",
    "DEFAULT_VIDEO_ARGS": "kideoditor_kit.adapters.ffmpeg.arguments",
    "default_encode_args": "kideoditor_kit.adapters.ffmpeg.arguments",
    "faststart_args": "kideoditor_kit.adapters.ffmpeg.arguments",
    "scale_filter": "kideoditor_kit.adapters.ffmpeg.arguments",
    "DEFAULT_FPS": "kideoditor_kit.core.timebase",
    "format_time": "kideoditor_kit.core.timebase",
    "format_timecode": "kideoditor_kit.core.timebase",
    "frames_to_seconds": "kideoditor_kit.core.timebase",
    "parse_frame_rate": "kideoditor_kit.core.timebase",
    "parse_time": "kideoditor_kit.core.timebase",
    "seconds_to_frames": "kideoditor_kit.core.timebase",
    "snap_seconds": "kideoditor_kit.core.timebase",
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
    """Load core symbols from their canonical module on first access."""
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(importlib.import_module(module_name), name)
    globals()[name] = value
    return value

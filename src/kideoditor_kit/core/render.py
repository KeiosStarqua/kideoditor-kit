"""Compatibility shim re-exporting the ffmpeg adapter render helpers."""

from __future__ import annotations

from ..adapters.ffmpeg.arguments import (
    DEFAULT_AUDIO_ARGS,
    DEFAULT_VIDEO_ARGS,
    FASTSTART_SUFFIXES,
    default_encode_args,
    faststart_args,
    scale_filter,
)
from ..adapters.ffmpeg.render import (
    RenderResult,
    check_output,
    render_media,
)
from ..adapters.ffmpeg.render import _conflicts as _conflicts
from ..adapters.ffmpeg.render import _source_list as _source_list

__all__ = [
    "DEFAULT_AUDIO_ARGS",
    "DEFAULT_VIDEO_ARGS",
    "FASTSTART_SUFFIXES",
    "RenderResult",
    "check_output",
    "default_encode_args",
    "faststart_args",
    "render_media",
    "scale_filter",
]

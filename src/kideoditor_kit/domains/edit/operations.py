"""Compatibility shim re-exporting the ffmpeg edit adapter operations."""

from __future__ import annotations

from ...adapters.ffmpeg.edit import (
    DEFAULT_THREADS,
    crop,
    fade,
    flip,
    fps,
    loop,
    remux,
    resize,
    reverse,
    rotate,
    speed,
    strip_metadata,
    trim,
)
from ...adapters.ffmpeg.edit import _atempo_chain as _atempo_chain
from ...adapters.ffmpeg.edit import _resolve_end as _resolve_end

__all__ = [
    "DEFAULT_THREADS",
    "crop",
    "fade",
    "flip",
    "fps",
    "loop",
    "remux",
    "resize",
    "reverse",
    "rotate",
    "speed",
    "strip_metadata",
    "trim",
]

"""Compatibility shim for the FFmpeg compose overlay implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import compose as _impl
from ...adapters.ffmpeg.compose import (
    WATERMARK_POSITIONS,
    overlay,
    position_expression,
    watermark,
)

sys.modules[__name__] = _impl

__all__ = ["WATERMARK_POSITIONS", "overlay", "position_expression", "watermark"]

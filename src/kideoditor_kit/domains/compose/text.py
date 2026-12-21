"""Compatibility shim for the FFmpeg compose text/title-card implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import compose as _impl
from ...adapters.ffmpeg.compose import (
    TEXT_MARGIN,
    TEXT_POSITIONS,
    build_drawtext_filter,
    text,
    title_card,
)

sys.modules[__name__] = _impl

__all__ = ["TEXT_MARGIN", "TEXT_POSITIONS", "build_drawtext_filter", "text", "title_card"]

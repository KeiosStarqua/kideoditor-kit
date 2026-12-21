"""Compatibility shim for the FFmpeg subtitle burn-in implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import subtitles as _impl
from ...adapters.ffmpeg.subtitles import build_subtitles_filter, burn_subtitles

sys.modules[__name__] = _impl

__all__ = ["build_subtitles_filter", "burn_subtitles"]

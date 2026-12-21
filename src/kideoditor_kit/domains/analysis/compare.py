"""Compatibility shim for the FFmpeg analysis compare implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import analysis as _impl
from ...adapters.ffmpeg.analysis import METRICS, compare_media

sys.modules[__name__] = _impl

__all__ = ["METRICS", "compare_media"]

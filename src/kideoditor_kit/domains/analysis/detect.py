"""Compatibility shim for the FFmpeg analysis detection implementations."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import analysis as _impl
from ...adapters.ffmpeg.analysis import (
    detect_black,
    detect_freeze,
    detect_scenes,
    detect_silence,
    measure_loudness,
)

sys.modules[__name__] = _impl

__all__ = [
    "detect_black",
    "detect_freeze",
    "detect_scenes",
    "detect_silence",
    "measure_loudness",
]

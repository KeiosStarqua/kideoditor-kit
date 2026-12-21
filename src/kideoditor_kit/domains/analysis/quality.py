"""Compatibility shim for the FFmpeg analysis quality-check implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import analysis as _impl
from ...adapters.ffmpeg.analysis import check_media

sys.modules[__name__] = _impl

__all__ = ["check_media"]

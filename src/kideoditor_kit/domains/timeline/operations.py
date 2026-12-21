"""Compatibility shim for the FFmpeg timeline render implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import timeline as _impl
from ...adapters.ffmpeg.timeline import render_timeline

__all__ = ["render_timeline"]

sys.modules[__name__] = _impl

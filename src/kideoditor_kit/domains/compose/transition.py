"""Compatibility shim for the FFmpeg compose transition implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import compose as _impl
from ...adapters.ffmpeg.compose import TRANSITIONS, transition

sys.modules[__name__] = _impl

__all__ = ["TRANSITIONS", "transition"]

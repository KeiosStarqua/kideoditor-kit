"""Compatibility shim for the FFmpeg compose stack implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import compose as _impl
from ...adapters.ffmpeg.compose import STACK_LAYOUTS, stack

sys.modules[__name__] = _impl

__all__ = ["STACK_LAYOUTS", "stack"]

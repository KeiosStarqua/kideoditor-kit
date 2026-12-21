"""Compatibility shim for the FFmpeg timeline planner implementation."""

from __future__ import annotations

import sys

from ...adapters.ffmpeg import timeline as _impl
from ...adapters.ffmpeg.timeline import (
    FIT_MODES,
    _build_timeline_args,
    build_timeline_command,
    plan_timeline,
)

__all__ = ["FIT_MODES", "_build_timeline_args", "build_timeline_command", "plan_timeline"]

sys.modules[__name__] = _impl

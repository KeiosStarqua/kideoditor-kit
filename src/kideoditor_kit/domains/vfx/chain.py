"""Compatibility shim re-exporting the ffmpeg VFX chain config operations."""

from __future__ import annotations

from ...adapters.ffmpeg.vfx import _NAME_RE as _NAME_RE
from ...adapters.ffmpeg.vfx import _QUOTE_CHARS as _QUOTE_CHARS
from ...adapters.ffmpeg.vfx import (
    EffectChain,
    apply_chain,
    filters_from_config,
    load_chain,
    parse_filter_spec,
)
from ...adapters.ffmpeg.vfx import _format_param_value as _format_param_value
from ...adapters.ffmpeg.vfx import _quote_value as _quote_value
from ...adapters.ffmpeg.vfx import apply_filter as apply_filter
from ...adapters.ffmpeg.vfx import apply_filter_expr as apply_filter_expr

__all__ = [
    "EffectChain",
    "apply_chain",
    "filters_from_config",
    "load_chain",
    "parse_filter_spec",
]

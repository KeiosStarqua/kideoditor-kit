"""Compatibility shim re-exporting the ffmpeg filter escaping helpers."""

from __future__ import annotations

from ..adapters.ffmpeg.filters import escape_filter_text, quote_filter_path

__all__ = ["escape_filter_text", "quote_filter_path"]

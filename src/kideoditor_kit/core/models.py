"""Compatibility shim re-exporting the shared media models."""

from __future__ import annotations

from ..contracts.media import MediaInfo, StreamInfo

__all__ = ["MediaInfo", "StreamInfo"]

"""Compatibility shim re-exporting the ffmpeg audio adapter operations."""

from __future__ import annotations

from ...adapters.ffmpeg.audio import extract_audio, mute, normalize_loudness, replace_audio

__all__ = ["extract_audio", "mute", "normalize_loudness", "replace_audio"]

"""FFmpeg implementation of the backend capability protocols."""

from __future__ import annotations

from pathlib import Path

from kideoditor_kit.adapters.ffmpeg.client import (
    ffmpeg_available,
    ffmpeg_version,
    ffprobe_available,
)
from kideoditor_kit.adapters.ffmpeg.probe import probe as _probe
from kideoditor_kit.contracts import ALL_CAPABILITIES, MediaInfo


class FFmpegBackend:
    """Media backend backed by the local ffmpeg/ffprobe binaries."""

    name = "ffmpeg"
    capabilities: frozenset[str] = frozenset(ALL_CAPABILITIES)

    def available(self) -> bool:
        return ffmpeg_available() and ffprobe_available()

    def version(self) -> str | None:
        return ffmpeg_version()

    def probe(self, path: str | Path, *, timeout: float | None = 30.0) -> MediaInfo:
        return _probe(path, timeout=timeout)


__all__ = ["FFmpegBackend"]

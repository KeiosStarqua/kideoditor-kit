"""Shared media information models produced by ffprobe."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StreamInfo(BaseModel):
    """One ffprobe stream."""

    model_config = ConfigDict(extra="ignore")

    index: int = 0
    codec_type: str = "unknown"
    codec_name: str | None = None
    codec_long_name: str | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    pix_fmt: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    channel_layout: str | None = None
    bit_rate: int | None = None
    duration: float | None = None
    frames: int | None = None
    rotation: int | None = None
    is_attached_pic: bool = False
    tags: dict[str, str] = Field(default_factory=dict)


class MediaInfo(BaseModel):
    """Probed media file metadata with convenience stream properties."""

    model_config = ConfigDict(extra="ignore")

    path: str
    format_name: str = ""
    format_long_name: str | None = None
    duration: float = 0.0
    size: int = 0
    bit_rate: int | None = None
    streams: list[StreamInfo] = Field(default_factory=list)
    tags: dict[str, str] = Field(default_factory=dict)

    @property
    def video_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "video" and not s.is_attached_pic]

    @property
    def audio_streams(self) -> list[StreamInfo]:
        return [s for s in self.streams if s.codec_type == "audio"]

    @property
    def video(self) -> StreamInfo | None:
        streams = self.video_streams
        return streams[0] if streams else None

    @property
    def audio(self) -> StreamInfo | None:
        streams = self.audio_streams
        return streams[0] if streams else None

    @property
    def has_video(self) -> bool:
        return self.video is not None

    @property
    def has_audio(self) -> bool:
        return self.audio is not None

    @property
    def width(self) -> int | None:
        return self.video.width if self.video else None

    @property
    def height(self) -> int | None:
        return self.video.height if self.video else None

    @property
    def fps(self) -> float | None:
        return self.video.fps if self.video else None

    @property
    def video_codec(self) -> str | None:
        return self.video.codec_name if self.video else None

    @property
    def audio_codec(self) -> str | None:
        return self.audio.codec_name if self.audio else None

    @property
    def pix_fmt(self) -> str | None:
        return self.video.pix_fmt if self.video else None

    @property
    def sample_rate(self) -> int | None:
        return self.audio.sample_rate if self.audio else None

    @property
    def channels(self) -> int | None:
        return self.audio.channels if self.audio else None

    @property
    def resolution(self) -> str | None:
        if self.width is None or self.height is None:
            return None
        return f"{self.width}x{self.height}"

    @property
    def rotation(self) -> int:
        return self.video.rotation or 0 if self.video else 0

    def summary(self) -> dict[str, Any]:
        """Flat JSON-friendly summary used by the CLI and reports."""
        return {
            "path": self.path,
            "format_name": self.format_name,
            "duration": self.duration,
            "size": self.size,
            "bit_rate": self.bit_rate,
            "has_video": self.has_video,
            "has_audio": self.has_audio,
            "stream_count": len(self.streams),
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "resolution": self.resolution,
            "video_codec": self.video_codec,
            "pix_fmt": self.video.pix_fmt if self.video else None,
            "rotation": self.rotation,
            "audio_codec": self.audio_codec,
            "sample_rate": self.audio.sample_rate if self.audio else None,
            "channels": self.audio.channels if self.audio else None,
        }

    def to_dict(self) -> dict[str, Any]:
        return {**self.summary(), "streams": [s.model_dump(mode="json") for s in self.streams]}


__all__ = ["MediaInfo", "StreamInfo"]

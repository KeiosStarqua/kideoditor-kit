"""Pydantic models for timeline projects (canvas, clips, audio, subtitles)."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, field_validator, model_validator

from ...core.timebase import parse_time

FIT_MODES = ("contain", "cover", "stretch")


def _finite(value: float, name: str) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _parse_time_field(value: Any) -> Any:
    """Accept seconds as numbers or ``HH:MM:SS(.ms)`` / ``MM:SS`` strings."""
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("time value cannot be a boolean")
    if isinstance(value, (int, float)):
        parsed = parse_time(value)
    elif isinstance(value, str):
        parsed = parse_time(value)
    else:
        raise ValueError(f"invalid time value: {value!r}")
    return _finite(parsed, "time")


def _non_blank(value: str, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must not be blank")
    return value.strip()


class Canvas(BaseModel):
    """Output canvas size, frame rate and background color."""

    model_config = ConfigDict(extra="forbid")

    width: int = 1920
    height: int = 1080
    fps: float = 30.0
    background: str = "black"

    @field_validator("width", "height")
    @classmethod
    def _positive_int(cls, value: int, info: Any) -> int:
        if value <= 0:
            raise ValueError(f"{info.field_name} must be positive")
        return value

    @field_validator("fps")
    @classmethod
    def _positive_fps(cls, value: float) -> float:
        if not math.isfinite(value) or value <= 0:
            raise ValueError("fps must be a finite positive number")
        return float(value)

    @field_validator("background")
    @classmethod
    def _background(cls, value: str) -> str:
        return _non_blank(value, "background")


class Clip(BaseModel):
    """A video clip placed on the timeline at ``start`` (seconds).

    ``duration=None`` uses the remaining source length after the in-point ``at``.
    Time fields also accept ``HH:MM:SS(.ms)`` strings.
    """

    model_config = ConfigDict(extra="forbid")

    source: str
    start: float = 0.0
    at: float = 0.0
    duration: float | None = None
    track: int = 0
    fit: str = "contain"
    filters: list[str] = Field(default_factory=list)
    muted: bool = False
    volume_db: float = 0.0

    @field_validator("source")
    @classmethod
    def _source(cls, value: str) -> str:
        return _non_blank(value, "source")

    @field_validator("start", "at", "duration", mode="before")
    @classmethod
    def _times(cls, value: Any) -> Any:
        return _parse_time_field(value)

    @field_validator("start", "at")
    @classmethod
    def _non_negative_times(cls, value: float, info: Any) -> float:
        if value < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return value

    @field_validator("duration")
    @classmethod
    def _positive_duration(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("duration must be positive")
        return value

    @field_validator("track")
    @classmethod
    def _track(cls, value: int) -> int:
        if value < 0:
            raise ValueError("track must be non-negative")
        return value

    @field_validator("fit")
    @classmethod
    def _fit(cls, value: str) -> str:
        if value not in FIT_MODES:
            raise ValueError(f"fit must be one of: {', '.join(FIT_MODES)}")
        return value

    @field_validator("filters")
    @classmethod
    def _filters(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for index, item in enumerate(value):
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"filters[{index}] must not be blank")
            cleaned.append(item.strip())
        return cleaned

    @field_validator("volume_db")
    @classmethod
    def _volume(cls, value: float) -> float:
        return _finite(value, "volume_db")


class AudioClip(BaseModel):
    """A standalone audio clip layered onto the timeline.

    ``loop=True`` repeats the source and defaults its duration to the total video
    length when ``duration`` is omitted. Time fields accept ``HH:MM:SS(.ms)``.
    """

    model_config = ConfigDict(extra="forbid")

    source: str
    start: float = 0.0
    at: float = 0.0
    duration: float | None = None
    volume_db: float = 0.0
    loop: bool = False
    fade_in: float = 0.0
    fade_out: float = 0.0

    @field_validator("source")
    @classmethod
    def _source(cls, value: str) -> str:
        return _non_blank(value, "source")

    @field_validator("start", "at", "duration", mode="before")
    @classmethod
    def _times(cls, value: Any) -> Any:
        return _parse_time_field(value)

    @field_validator("start", "at")
    @classmethod
    def _non_negative_times(cls, value: float, info: Any) -> float:
        if value < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return value

    @field_validator("duration")
    @classmethod
    def _positive_duration(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("duration must be positive")
        return value

    @field_validator("volume_db")
    @classmethod
    def _volume(cls, value: float) -> float:
        return _finite(value, "volume_db")

    @field_validator("fade_in", "fade_out")
    @classmethod
    def _fades(cls, value: float, info: Any) -> float:
        value = _finite(value, info.field_name)
        if value < 0:
            raise ValueError(f"{info.field_name} must be non-negative")
        return value

    @model_validator(mode="after")
    def _fades_fit_duration(self) -> AudioClip:
        if self.duration is not None and self.fade_in + self.fade_out > self.duration + 1e-6:
            raise ValueError("fade_in + fade_out cannot exceed duration")
        return self


class TimelineProject(BaseModel):
    """A declarative multi-track timeline project loaded from YAML or JSON.

    Relative source and subtitle paths resolve against the timeline file's
    directory (or an explicit ``base_dir`` passed to the domain functions).
    """

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    name: str = "untitled"
    canvas: Canvas = Field(default_factory=Canvas)
    clips: list[Clip] = Field(default_factory=list)
    audio: list[AudioClip] = Field(default_factory=list)
    subtitles: str | None = None

    _base_dir: Path = PrivateAttr(default=Path("."))

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("name must not be blank")
        return value.strip()

    @field_validator("subtitles", mode="before")
    @classmethod
    def _subtitles(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            text = value.strip()
            return text or None
        return value

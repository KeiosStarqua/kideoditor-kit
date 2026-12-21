"""Export preset model and loading from the bundled preset library."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ...presets import Preset, get_preset, list_presets


class ExportPreset(BaseModel):
    """Delivery encoding preset configured in YAML."""

    model_config = ConfigDict(extra="forbid")

    name: str
    description: str = ""
    video_codec: str = "libx264"
    video_preset: str | None = "medium"
    crf: int | None = None
    video_bitrate: str | None = None
    pixel_format: str | None = "yuv420p"
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"
    audio: bool = True
    width: int | None = None
    height: int | None = None
    fit: str = "fit"
    fps: float | None = None
    filters: list[str] = Field(default_factory=list)
    extra_args: list[str] = Field(default_factory=list)

    @field_validator("name", "video_codec", "audio_codec")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("preset fields must be non-empty")
        return value

    @field_validator("crf")
    @classmethod
    def _crf(cls, value: int | None) -> int | None:
        if value is not None and not 0 <= value <= 51:
            raise ValueError("crf must be between 0 and 51")
        return value

    @field_validator("width", "height")
    @classmethod
    def _positive_dim(cls, value: int | None) -> int | None:
        if value is not None and value <= 0:
            raise ValueError("width/height must be positive")
        return value

    @field_validator("fps")
    @classmethod
    def _positive_fps(cls, value: float | None) -> float | None:
        if value is not None and value <= 0:
            raise ValueError("fps must be positive")
        return value

    @field_validator("fit")
    @classmethod
    def _fit(cls, value: str) -> str:
        if value not in {"fit", "cover", "stretch"}:
            raise ValueError("fit must be 'fit', 'cover' or 'stretch'")
        return value

    @field_validator("filters")
    @classmethod
    def _filters(cls, value: list[str]) -> list[str]:
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("filters entries must be non-empty strings")
        return value

    @model_validator(mode="after")
    def _codec_checks(self) -> ExportPreset:
        if self.video_preset and self.video_codec not in {"libx264", "libx264rgb", "libx265"}:
            self.video_preset = None
        if self.audio_codec.startswith("pcm_") or self.audio_codec == "flac":
            self.audio_bitrate = ""
        return self

    @classmethod
    def from_preset(cls, preset: Preset) -> ExportPreset:
        data: dict[str, Any] = dict(preset.data)
        data.setdefault("name", preset.name)
        return cls.model_validate(data)


def list_export_presets() -> list[ExportPreset]:
    """List bundled export presets."""
    return [ExportPreset.from_preset(item) for item in list_presets("exports")]


def load_export_preset(name: str) -> ExportPreset:
    """Load one bundled export preset by name."""
    preset = get_preset(name, kind="exports")
    return ExportPreset.from_preset(preset)

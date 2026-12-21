"""Pipeline config models (YAML/JSON multi-step video processing)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PipelineStep(BaseModel):
    """One processing step in a pipeline."""

    model_config = ConfigDict(extra="forbid")

    id: str
    op: str
    args: dict[str, Any] = Field(default_factory=dict)
    out: str
    source: str | None = None
    backend: str = "ffmpeg"

    @field_validator("id", "op", "out", "backend")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("step id/op/out/backend must be non-empty")
        return value

    @field_validator("out")
    @classmethod
    def _relative_out(cls, value: str) -> str:
        if Path(value).is_absolute():
            raise ValueError("step out must be relative to the workdir")
        if ".." in Path(value).parts:
            raise ValueError("step out must stay inside the workdir")
        return value

    @field_validator("source")
    @classmethod
    def _source(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("step source must be non-empty when provided")
        return value


class PipelineConfig(BaseModel):
    """Pipeline config file contents."""

    model_config = ConfigDict(extra="forbid")

    source: str
    workdir: str = "out"
    steps: list[PipelineStep]

    @field_validator("source", "workdir")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("source/workdir must be non-empty")
        return value

    @model_validator(mode="after")
    def _unique_ids(self) -> PipelineConfig:
        if not self.steps:
            raise ValueError("pipeline needs at least one step")
        ids = [step.id for step in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("step ids must be unique")
        return self


def load_pipeline(path: str | Path) -> PipelineConfig:
    """Load and validate a pipeline YAML/JSON file."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"pipeline config not found: {target}")
    try:
        raw = yaml.safe_load(target.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"cannot parse pipeline config {target}: {exc}") from exc
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError(f"pipeline config {target} must be a mapping")
    try:
        return PipelineConfig.model_validate(raw)
    except Exception as exc:
        raise ValueError(f"invalid pipeline config {target}: {exc}") from exc

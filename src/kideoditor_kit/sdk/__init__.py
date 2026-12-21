"""Curated public Python API for kideoditor-kit."""

from __future__ import annotations

from kideoditor_kit import __version__
from kideoditor_kit.adapters import BackendRegistry, get_registry
from kideoditor_kit.adapters.ffmpeg import FFmpegError, FFmpegNotFoundError, probe
from kideoditor_kit.application import list_backends, probe_media
from kideoditor_kit.contracts import Backend, MediaInfo, StreamInfo
from kideoditor_kit.core import (
    RenderResult,
    check_output,
    format_time,
    format_timecode,
    parse_time,
    render_media,
)
from kideoditor_kit.domains.timeline import (
    AudioClip,
    Canvas,
    Clip,
    TimelineProject,
    load_timeline,
    plan_timeline,
    render_timeline,
    validate_timeline,
)
from kideoditor_kit.pipeline import (
    PipelineConfig,
    PipelineStep,
    load_pipeline,
    plan_pipeline,
    run_pipeline,
    validate_pipeline,
)

__all__ = [
    "AudioClip",
    "Backend",
    "BackendRegistry",
    "Canvas",
    "Clip",
    "FFmpegError",
    "FFmpegNotFoundError",
    "MediaInfo",
    "PipelineConfig",
    "PipelineStep",
    "RenderResult",
    "StreamInfo",
    "TimelineProject",
    "__version__",
    "check_output",
    "format_time",
    "format_timecode",
    "get_registry",
    "list_backends",
    "load_pipeline",
    "load_timeline",
    "parse_time",
    "plan_pipeline",
    "plan_timeline",
    "probe",
    "probe_media",
    "render_media",
    "render_timeline",
    "run_pipeline",
    "validate_pipeline",
    "validate_timeline",
]

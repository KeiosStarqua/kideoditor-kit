"""Timeline project loading, path resolution and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from .models import TimelineProject


def load_timeline(path: str | Path) -> TimelineProject:
    """Load a YAML/JSON timeline file and remember its directory as ``base_dir``."""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"timeline file not found: {target}")
    try:
        payload = yaml.safe_load(target.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{target}: cannot parse timeline: {exc}") from exc
    if payload is None:
        raise ValueError(f"{target}: timeline file is empty")
    if not isinstance(payload, dict):
        raise ValueError(f"{target}: timeline root must be a mapping")
    try:
        project = TimelineProject.model_validate(payload)
    except ValidationError as exc:
        raise ValueError(f"{target}: invalid timeline: {exc}") from exc
    project._base_dir = target.resolve().parent
    return project


def timeline_base_dir(project: TimelineProject, base_dir: Path | str | None = None) -> Path:
    """Resolve the directory relative paths are anchored to."""
    if base_dir is not None:
        return Path(base_dir).resolve()
    return Path(project._base_dir).resolve()


def resolve_source(base_dir: Path, source: str) -> Path:
    """Resolve a clip/audio/subtitle source against ``base_dir``."""
    raw = Path(source)
    if raw.is_absolute():
        return raw.resolve()
    return (base_dir / raw).resolve()


def resolve_project(
    source: str | Path | TimelineProject,
    base_dir: Path | str | None = None,
) -> tuple[TimelineProject, Path]:
    """Return a project and its resolved base directory from a path or project."""
    if isinstance(source, TimelineProject):
        return source, timeline_base_dir(source, base_dir)
    project = load_timeline(source)
    base = Path(base_dir).resolve() if base_dir is not None else Path(project._base_dir)
    return project, base


def validate_timeline(
    source: str | Path | TimelineProject,
    *,
    base_dir: Path | str | None = None,
    check_files: bool = True,
) -> dict[str, Any]:
    """Validate a timeline and report structured issues instead of raising."""
    if isinstance(source, TimelineProject):
        project = source
        base = timeline_base_dir(project, base_dir)
    else:
        try:
            project = load_timeline(source)
        except Exception as exc:  # noqa: BLE001
            return {
                "ok": False,
                "issues": [{"code": "PARSE_ERROR", "severity": "error", "message": str(exc)}],
            }
        base = timeline_base_dir(project, base_dir)

    issues: list[dict[str, str]] = []
    if not project.clips:
        issues.append(
            {
                "code": "NO_CLIPS",
                "severity": "error",
                "message": "timeline has no video clips",
            }
        )
    if check_files:
        for index, clip in enumerate(project.clips):
            if not resolve_source(base, clip.source).is_file():
                issues.append(
                    {
                        "code": "SOURCE_NOT_FOUND",
                        "severity": "error",
                        "message": f"clip {index}: source not found: {clip.source}",
                    }
                )
        for index, audio_clip in enumerate(project.audio):
            if not resolve_source(base, audio_clip.source).is_file():
                issues.append(
                    {
                        "code": "SOURCE_NOT_FOUND",
                        "severity": "error",
                        "message": f"audio {index}: source not found: {audio_clip.source}",
                    }
                )
        if project.subtitles:
            if not resolve_source(base, project.subtitles).is_file():
                issues.append(
                    {
                        "code": "SUBTITLES_NOT_FOUND",
                        "severity": "error",
                        "message": f"subtitles not found: {project.subtitles}",
                    }
                )
    ok = not any(issue["severity"] == "error" for issue in issues)
    return {
        "ok": ok,
        "issues": issues,
        "name": project.name,
        "clip_count": len(project.clips),
        "audio_count": len(project.audio),
    }

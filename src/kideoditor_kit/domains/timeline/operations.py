"""Timeline rendering: build the filter graph and run ffmpeg through render_media."""

from __future__ import annotations

from pathlib import Path

from ...core.render import RenderResult, render_media
from .models import TimelineProject
from .planner import _build_timeline_args
from .project import resolve_project


def render_timeline(
    source: str | Path | TimelineProject,
    out: Path | str,
    *,
    base_dir: Path | str | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Render a timeline to ``out``; refuses to overwrite any input unless ``force``."""
    project, base = resolve_project(source, base_dir)
    target = Path(out)
    args, meta = _build_timeline_args(project, base, target)
    return render_media(
        args,
        target,
        sources=meta["sources"],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "timeline": project.name,
            "clip_count": meta["clip_count"],
            "audio_count": meta["audio_count"],
            "duration": meta["duration"],
            "has_audio": meta["has_audio"],
        },
    )

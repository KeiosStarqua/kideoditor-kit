"""Shared render result, output safety and default encode arguments."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ffmpeg import probe, run_ffmpeg
from .models import MediaInfo

DEFAULT_VIDEO_ARGS = ("-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p")
DEFAULT_AUDIO_ARGS = ("-c:a", "aac", "-b:a", "192k")
FASTSTART_SUFFIXES = {".mp4", ".m4v", ".mov"}


@dataclass
class RenderResult:
    """Outcome of one media render (or its dry-run plan)."""

    output: Path | None
    command: list[str]
    info: MediaInfo | None = None
    dry_run: bool = False
    artifacts: list[str] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "out": str(self.output) if self.output is not None else None,
            "dry_run": self.dry_run,
            "command": self.command,
            "artifacts": list(self.artifacts),
        }
        if self.info is not None:
            data.update(self.info.summary())
        data.update(self.extra)
        return data


def _source_list(
    sources: Path | str | Iterable[Path | str] | None,
) -> list[Path]:
    if sources is None:
        return []
    if isinstance(sources, (str, Path)):
        return [Path(sources)]
    return [Path(item) for item in sources]


def _conflicts(sources: Path | str | Iterable[Path | str] | None, target: Path) -> bool:
    target_resolved = target.resolve()
    return any(
        source.exists() and target_resolved == source.resolve() for source in _source_list(sources)
    )


def check_output(
    sources: Path | str | Iterable[Path | str] | None,
    out: Path | str,
    *,
    force: bool = False,
) -> Path:
    """Refuse writing over any input path unless ``force`` is set."""
    target = Path(out)
    if sources is None or force:
        return target
    for source in _source_list(sources):
        if source.exists() and target.resolve() == source.resolve():
            raise ValueError(
                f"refusing to overwrite input in place: {source} "
                "(pass --force or a different --output)"
            )
    return target


def faststart_args(out: Path) -> list[str]:
    return ["-movflags", "+faststart"] if out.suffix.lower() in FASTSTART_SUFFIXES else []


def default_encode_args(
    out: Path,
    *,
    video: bool = True,
    audio: bool = True,
    crf: int | None = None,
    video_preset: str = "fast",
) -> list[str]:
    """Default H.264/AAC re-encode arguments plus MP4 faststart when relevant."""
    args: list[str] = []
    if video:
        args += ["-c:v", "libx264", "-preset", video_preset, "-crf", str(crf or 20)]
        args += ["-pix_fmt", "yuv420p"]
    if audio:
        args += list(DEFAULT_AUDIO_ARGS)
    args += faststart_args(out)
    return args


def render_media(
    args: Sequence[str],
    out: Path | str,
    *,
    sources: Path | str | Iterable[Path | str] | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
    probe_output: bool = True,
    artifacts: list[str] | None = None,
    extra: dict[str, Any] | None = None,
    timeout: float | None = None,
) -> RenderResult:
    """Validate output safety, run ffmpeg (or plan it) and probe the result."""
    target = check_output(sources, out, force=force)
    args_list = [str(part) for part in args]
    temp_target: Path | None = None
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        if _conflicts(sources, target):
            # ffmpeg cannot read and write the same path; render beside it and swap.
            temp_target = target.with_name(f".{target.name}.kideo-tmp{target.suffix}")
            if args_list and args_list[-1] == str(target):
                args_list[-1] = str(temp_target)
            else:
                args_list = [
                    str(temp_target) if part == str(target) else part for part in args_list
                ]
    try:
        command = run_ffmpeg(args_list, dry_run=dry_run, overwrite=overwrite, timeout=timeout)
        if temp_target is not None:
            temp_target.replace(target)
    except Exception:
        if temp_target is not None and temp_target.exists():
            temp_target.unlink()
        raise
    info: MediaInfo | None = None
    if not dry_run and probe_output and target.is_file():
        info = probe(target)
    result_artifacts = (
        list(artifacts) if artifacts is not None else ([] if dry_run else [str(target)])
    )
    return RenderResult(
        output=target,
        command=command,
        info=info,
        dry_run=dry_run,
        artifacts=result_artifacts,
        extra=dict(extra or {}),
    )


def scale_filter(
    width: int | None,
    height: int | None,
    *,
    mode: str = "fit",
    background: str = "black",
) -> str:
    """Build an ffmpeg scale/pad filter expression for fit/cover/stretch modes."""
    if width is None and height is None:
        raise ValueError("width or height is required")
    if width is not None and width <= 0:
        raise ValueError("width must be positive")
    if height is not None and height <= 0:
        raise ValueError("height must be positive")
    if width is None:
        return f"scale=-2:{height}"
    if height is None:
        return f"scale={width}:-2"
    if mode == "stretch":
        return f"scale={width}:{height}"
    if mode == "fit":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={background}"
        )
    if mode == "cover":
        return f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    raise ValueError("mode must be 'fit', 'cover' or 'stretch'")

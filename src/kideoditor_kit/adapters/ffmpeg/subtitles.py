"""FFmpeg subtitle burn-in via the ``subtitles`` filter."""

from __future__ import annotations

from pathlib import Path

from .arguments import default_encode_args
from .filters import quote_filter_path
from .render import RenderResult, render_media


def build_subtitles_filter(
    subtitles: str | Path,
    *,
    force_style: str | None = None,
    fonts_dir: str | Path | None = None,
) -> str:
    """Build a ``subtitles`` filter string with escaped path and optional style."""
    parts = [f"subtitles=filename={quote_filter_path(subtitles)}"]
    if force_style:
        style = force_style.replace("\\", "\\\\").replace("'", r"\'").replace(":", r"\:")
        parts.append(f"force_style='{style}'")
    if fonts_dir is not None:
        parts.append(f"fontsdir={quote_filter_path(fonts_dir)}")
    return ":".join(parts)


def burn_subtitles(
    video: str | Path,
    out: str | Path,
    subtitles: str | Path,
    *,
    force_style: str | None = None,
    fonts_dir: str | Path | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Burn an SRT/VTT subtitle file into video frames."""
    subtitle_path = Path(subtitles)
    if not subtitle_path.exists():
        raise FileNotFoundError(f"subtitle file not found: {subtitle_path}")
    if fonts_dir is not None and not Path(fonts_dir).is_dir():
        raise ValueError(f"fonts_dir is not a directory: {fonts_dir}")
    target = Path(out)
    filter_str = build_subtitles_filter(subtitle_path, force_style=force_style, fonts_dir=fonts_dir)
    args = [
        "-i",
        str(video),
        "-vf",
        filter_str,
        *default_encode_args(target),
        str(target),
    ]
    return render_media(
        args,
        target,
        sources=video,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "subtitles": str(subtitle_path),
            "force_style": force_style,
            "fonts_dir": str(fonts_dir) if fonts_dir is not None else None,
        },
    )

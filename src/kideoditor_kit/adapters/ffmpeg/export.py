"""FFmpeg export arguments and rendering from an ExportPreset."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from .arguments import faststart_args, scale_filter
from .render import RenderResult, render_media

if TYPE_CHECKING:
    from ...domains.export.models import ExportPreset


def preset_to_ffmpeg_args(
    preset: ExportPreset,
    out: str | Path,
) -> list[str]:
    """Build ffmpeg output arguments (without input) for an export preset."""
    target = Path(out)
    vfilters: list[str] = []
    if preset.width is not None or preset.height is not None:
        vfilters.append(scale_filter(preset.width, preset.height, mode=preset.fit))
    if preset.fps is not None:
        vfilters.append(f"fps={preset.fps:.6f}")
    vfilters.extend(preset.filters)
    args: list[str] = []
    if vfilters:
        args += ["-vf", ",".join(vfilters)]
    args += ["-c:v", preset.video_codec]
    if preset.video_preset:
        args += ["-preset", preset.video_preset]
    if preset.crf is not None:
        args += ["-crf", str(preset.crf)]
    if preset.video_bitrate:
        args += ["-b:v", preset.video_bitrate]
    if preset.pixel_format:
        args += ["-pix_fmt", preset.pixel_format]
    if preset.audio:
        args += ["-c:a", preset.audio_codec]
        if preset.audio_bitrate:
            args += ["-b:a", preset.audio_bitrate]
    else:
        args.append("-an")
    args += list(preset.extra_args)
    args += faststart_args(target)
    args.append(str(target))
    return args


def render_export(
    src: str | Path,
    out: str | Path,
    *,
    preset: str | ExportPreset = "youtube-1080p",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Transcode ``src`` to ``out`` using a named or loaded export preset."""
    from ...domains.export.models import load_export_preset

    chosen = load_export_preset(preset) if isinstance(preset, str) else preset
    target = Path(out)
    args = ["-i", str(src), *preset_to_ffmpeg_args(chosen, target)]
    return render_media(
        args,
        target,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"preset": chosen.name},
    )


__all__ = ["preset_to_ffmpeg_args", "render_export"]

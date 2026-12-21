"""Cross-fade transitions between two clips via ffmpeg xfade."""

from __future__ import annotations

import math
from pathlib import Path

from ...core.ffmpeg import probe
from ...core.render import RenderResult, default_encode_args, render_media

TRANSITIONS: frozenset[str] = frozenset(
    {
        "fade",
        "fadeblack",
        "fadewhite",
        "dissolve",
        "wipeleft",
        "wiperight",
        "wipeup",
        "wipedown",
        "slideleft",
        "slideright",
        "slideup",
        "slidedown",
        "smoothleft",
        "smoothright",
        "smoothup",
        "smoothdown",
        "circleopen",
        "circleclose",
        "circlecrop",
        "rectcrop",
        "radial",
        "distance",
        "pixelize",
        "diagtl",
        "diagtr",
        "diagbl",
        "diagbr",
        "hlslice",
        "hrslice",
        "vuslice",
        "vdslice",
        "hblur",
        "wipetl",
        "wipetr",
        "wipebl",
        "wipebr",
        "squeezeh",
        "squeezev",
    }
)

_TOLERANCE = 0.05


def transition(
    clip_a: Path | str,
    clip_b: Path | str,
    out: Path | str,
    *,
    type: str = "fade",
    duration: float = 1.0,
    offset: float | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Join two clips with an xfade transition.

    Audio is cross-faded with ``acrossfade`` only when both clips contain audio;
    otherwise the output has no audio stream.
    """
    if type not in TRANSITIONS:
        raise ValueError(
            f"unknown transition: {type!r} (choose from {', '.join(sorted(TRANSITIONS))})"
        )
    if isinstance(duration, bool) or not math.isfinite(float(duration)) or float(duration) <= 0:
        raise ValueError("duration must be positive")
    duration = float(duration)
    source_a = Path(clip_a)
    source_b = Path(clip_b)
    info_a = probe(source_a)
    info_b = probe(source_b)
    if info_a.width is None or info_a.height is None:
        raise ValueError("first clip has no video stream")
    width, height = info_a.width, info_a.height
    fps = info_a.fps or 30.0
    dur_a = info_a.duration
    dur_b = info_b.duration
    if offset is None:
        offset = max(0.0, dur_a - duration)
    elif isinstance(offset, bool) or not math.isfinite(float(offset)):
        raise ValueError("offset must be a finite number")
    offset = float(offset)
    if offset < 0:
        raise ValueError("offset must be non-negative")
    if offset + duration > dur_a + _TOLERANCE:
        raise ValueError("offset + duration cannot exceed the first clip duration")
    if duration > dur_b + _TOLERANCE:
        raise ValueError("duration cannot exceed the second clip duration")

    both_audio = info_a.has_audio and info_b.has_audio
    norm = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"fps={fps:.6f},format=yuv420p,settb=AVTB"
    )
    graph = (
        f"[0:v]{norm}[a];[1:v]{norm}[b];"
        f"[a][b]xfade=transition={type}:duration={duration:.6f}:offset={offset:.6f}[v]"
    )
    if both_audio:
        graph += f";[0:a][1:a]acrossfade=d={duration:.6f}[aout]"

    target = Path(out)
    args: list[str] = [
        "-i",
        str(source_a),
        "-i",
        str(source_b),
        "-filter_complex",
        graph,
        "-map",
        "[v]",
    ]
    if both_audio:
        args += ["-map", "[aout]"]
    else:
        args += ["-an"]
    args += [*default_encode_args(target, audio=both_audio), str(target)]
    return render_media(
        args,
        target,
        sources=[source_a, source_b],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "type": type,
            "duration": duration,
            "offset": offset,
            "audio": both_audio,
            "inputs": [str(source_a), str(source_b)],
        },
    )

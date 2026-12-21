"""Core editing operations: trim, crop, resize, rotate, flip, speed, fade, loop, reverse."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ...core.ffmpeg import probe
from ...core.render import (
    RenderResult,
    default_encode_args,
    faststart_args,
    render_media,
    scale_filter,
)

DEFAULT_THREADS: Any = None


def _resolve_end(
    src: Path,
    start: float,
    end: float | None,
    duration: float | None,
) -> float:
    if start < 0:
        raise ValueError("start must be non-negative")
    if end is not None and duration is not None:
        raise ValueError("provide either end or duration, not both")
    if duration is not None:
        if duration <= 0:
            raise ValueError("duration must be positive")
        return start + duration
    if end is None:
        end = probe(src).duration
    if end <= start:
        raise ValueError("end must be greater than start")
    return end


def trim(
    src: Path | str,
    out: Path | str,
    *,
    start: float = 0.0,
    end: float | None = None,
    duration: float | None = None,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Cut ``[start, end)`` from a clip; re-encodes by default for frame accuracy."""
    source = Path(src)
    end_time = _resolve_end(source, start, end, duration)
    length = end_time - start
    args: list[str] = ["-ss", f"{start:.6f}", "-i", str(source)]
    if copy:
        args += ["-t", f"{length:.6f}", "-c", "copy", "-avoid_negative_ts", "make_zero"]
        args += faststart_args(Path(out))
    else:
        args += ["-t", f"{length:.6f}", *default_encode_args(Path(out))]
    args.append(str(out))
    return render_media(
        args,
        out,
        sources=source,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"start": start, "end": end_time, "duration": length, "copy": copy},
    )


def crop(
    src: Path | str,
    out: Path | str,
    *,
    width: int,
    height: int,
    x: int = 0,
    y: int = 0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Crop a ``width x height`` rectangle at ``(x, y)``."""
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    if x < 0 or y < 0:
        raise ValueError("x and y must be non-negative")
    vf = f"crop={width}:{height}:{x}:{y}"
    args = ["-i", str(src), "-vf", vf, *default_encode_args(Path(out)), str(out)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"width": width, "height": height, "x": x, "y": y},
    )


def resize(
    src: Path | str,
    out: Path | str,
    *,
    width: int | None = None,
    height: int | None = None,
    mode: str = "fit",
    background: str = "black",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Scale to width/height using ``fit`` (pad), ``cover`` (crop) or ``stretch``."""
    if mode not in {"fit", "cover", "stretch"}:
        raise ValueError("mode must be 'fit', 'cover' or 'stretch'")
    vf = scale_filter(width, height, mode=mode, background=background)
    args = ["-i", str(src), "-vf", vf, *default_encode_args(Path(out)), str(out)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"width": width, "height": height, "mode": mode},
    )


def rotate(
    src: Path | str,
    out: Path | str,
    *,
    degrees: float = 90.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Rotate by arbitrary degrees; right angles use transpose for exact dimensions."""
    if not math.isfinite(degrees):
        raise ValueError("degrees must be finite")
    normalized = degrees % 360.0
    if abs(normalized) < 1e-6:
        vf = "null"
    elif abs(normalized - 90.0) < 1e-6:
        vf = "transpose=1"
    elif abs(normalized - 180.0) < 1e-6:
        vf = "hflip,vflip"
    elif abs(normalized - 270.0) < 1e-6:
        vf = "transpose=2"
    else:
        radians = normalized * math.pi / 180.0
        vf = f"rotate={radians:.6f}:ow=rotw({radians:.6f}):oh=roth({radians:.6f})"
    args = ["-i", str(src), "-vf", vf, *default_encode_args(Path(out)), str(out)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"degrees": normalized},
    )


def flip(
    src: Path | str,
    out: Path | str,
    *,
    horizontal: bool = True,
    vertical: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Mirror horizontally and/or vertically."""
    if not horizontal and not vertical:
        raise ValueError("enable horizontal and/or vertical flip")
    filters = []
    if horizontal:
        filters.append("hflip")
    if vertical:
        filters.append("vflip")
    args = [
        "-i",
        str(src),
        "-vf",
        ",".join(filters),
        *default_encode_args(Path(out)),
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"horizontal": horizontal, "vertical": vertical},
    )


def _atempo_chain(factor: float) -> list[float]:
    """Split a speed factor into atempo stages supported by ffmpeg (0.5..2.0)."""
    remaining = factor
    stages: list[float] = []
    while remaining > 2.0:
        stages.append(2.0)
        remaining /= 2.0
    while remaining < 0.5:
        stages.append(0.5)
        remaining /= 0.5
    stages.append(remaining)
    return stages


def speed(
    src: Path | str,
    out: Path | str,
    *,
    factor: float,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Change playback speed (video setpts + pitch-preserving audio atempo)."""
    if not math.isfinite(factor) or factor <= 0:
        raise ValueError("factor must be positive")
    if factor < 0.01 or factor > 100.0:
        raise ValueError("factor must be between 0.01 and 100")
    stages = _atempo_chain(factor)
    # Re-timing PTS alone keeps the old frame rate and drops frames; fps rescales them.
    vf = f"setpts=PTS/{factor:.6f},fps=fps='source_fps*{factor:.6f}'"
    af = ",".join(f"atempo={stage:.6f}" for stage in stages)
    args = [
        "-i",
        str(src),
        "-vf",
        vf,
        "-filter:a",
        af,
        *default_encode_args(Path(out)),
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"factor": factor},
    )


def fade(
    src: Path | str,
    out: Path | str,
    *,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
    color: str = "black",
    audio: bool = True,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Fade video (and audio) in from / out to a color."""
    if fade_in < 0 or fade_out < 0:
        raise ValueError("fade_in and fade_out must be non-negative")
    if fade_in == 0 and fade_out == 0:
        raise ValueError("fade_in or fade_out must be positive")
    total = probe(src).duration if fade_out > 0 else 0.0
    if fade_out > 0 and fade_out > total + 1e-6:
        raise ValueError("fade_out cannot exceed the clip duration")
    if fade_in > 0 and total > 0 and fade_in + fade_out > total + 1e-3:
        raise ValueError("fade_in + fade_out cannot exceed the clip duration")
    vfilters: list[str] = []
    afilters: list[str] = []
    if fade_in > 0:
        vfilters.append(f"fade=t=in:st=0:d={fade_in:.6f}:color={color}")
        afilters.append(f"afade=t=in:st=0:d={fade_in:.6f}")
    if fade_out > 0:
        start_out = max(0.0, total - fade_out)
        vfilters.append(f"fade=t=out:st={start_out:.6f}:d={fade_out:.6f}:color={color}")
        afilters.append(f"afade=t=out:st={start_out:.6f}:d={fade_out:.6f}")
    args: list[str] = ["-i", str(src), "-vf", ",".join(vfilters)]
    if audio:
        args += ["-filter:a", ",".join(afilters)]
    args += [*default_encode_args(Path(out)), str(out)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"fade_in": fade_in, "fade_out": fade_out, "color": color},
    )


def loop(
    src: Path | str,
    out: Path | str,
    *,
    times: int = 2,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Repeat the clip ``times`` times in total."""
    if times < 1:
        raise ValueError("times must be at least 1")
    loop_count = times - 1
    args = [
        "-stream_loop",
        str(loop_count),
        "-i",
        str(src),
        *default_encode_args(Path(out)),
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"times": times},
    )


def reverse(
    src: Path | str,
    out: Path | str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Play the clip backwards (video and audio)."""
    args = [
        "-i",
        str(src),
        "-vf",
        "reverse",
        "-filter:a",
        "areverse",
        *default_encode_args(Path(out)),
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
    )


def fps(
    src: Path | str,
    out: Path | str,
    *,
    fps: float,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Resample the video to a target frame rate."""
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("fps must be positive")
    args = [
        "-i",
        str(src),
        "-vf",
        f"fps={fps:.6f}",
        *default_encode_args(Path(out)),
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"fps": fps},
    )


def remux(
    src: Path | str,
    out: Path | str,
    *,
    copy: bool = True,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Change container/stream copy (or re-encode with ``copy=False``)."""
    target = Path(out)
    if copy:
        args = ["-i", str(src), "-map", "0", "-c", "copy", *faststart_args(target), str(target)]
    else:
        args = ["-i", str(src), *default_encode_args(target), str(target)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"copy": copy},
    )


def strip_metadata(
    src: Path | str,
    out: Path | str,
    *,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Remove container/stream metadata and chapters."""
    target = Path(out)
    args = ["-i", str(src), "-map_metadata", "-1", "-map_chapters", "-1"]
    if copy:
        args += ["-c", "copy", *faststart_args(target)]
    else:
        args += default_encode_args(target)
    args.append(str(target))
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"copy": copy},
    )

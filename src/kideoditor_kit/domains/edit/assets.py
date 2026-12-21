"""File-oriented editing operations: concat, split, frames, thumbnails, contact sheet, GIF."""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from pathlib import Path

from ...core.ffmpeg import probe
from ...core.render import RenderResult, render_media
from .operations import trim

DITHER_MODES = {"bayer", "sierra2_4a", "floyd_steinberg", "none"}


def concat(
    srcs: Sequence[Path | str],
    out: Path | str,
    *,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Join clips with the concat demuxer.

    ``copy=True`` remuxes without re-encoding; the default re-encodes. All inputs
    should share the same resolution/frame rate/stream layout.
    """
    if len(srcs) < 2:
        raise ValueError("concat needs at least two input files")
    sources = [Path(item) for item in srcs]
    for index, source in enumerate(sources):
        if not source.exists():
            raise FileNotFoundError(f"media not found: {source}")
        if source.resolve() == Path(out).resolve():
            if not force:
                raise ValueError(
                    f"refusing to overwrite input in place: {source} "
                    "(pass --force or a different --output)"
                )
    target = Path(out)
    list_path = target.with_name(f".{target.name}.concat.txt")
    lines = []
    for source in sources:
        resolved = str(source.resolve()).replace("'", "'\\''")
        lines.append(f"file '{resolved}'")
    args = [
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_path),
        *(["-map", "0", "-c", "copy"] if copy else []),
        *([] if copy else ["-c:v", "libx264", "-preset", "fast", "-crf", "20"]),
        *([] if copy else ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]),
        *(["-movflags", "+faststart"] if target.suffix.lower() in {".mp4", ".m4v", ".mov"} else []),
        str(target),
    ]
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        return render_media(
            args,
            target,
            sources=sources,
            dry_run=dry_run,
            force=force,
            overwrite=overwrite,
            extra={"inputs": [str(item) for item in sources], "copy": copy},
        )
    finally:
        if list_path.exists():
            list_path.unlink()


def split(
    src: Path | str,
    out_dir: Path | str,
    *,
    at: Sequence[float],
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> list[RenderResult]:
    """Split a clip at absolute timestamps into numbered parts in ``out_dir``."""
    if not at:
        raise ValueError("provide at least one split time in --at")
    times = sorted(float(value) for value in at)
    if any(value <= 0 for value in times):
        raise ValueError("split times must be positive")
    if len(set(times)) != len(times):
        raise ValueError("split times must be unique")
    source = Path(src)
    total = probe(source).duration
    if any(value >= total for value in times):
        raise ValueError("split times must be less than the clip duration")
    boundaries = [0.0, *times, total]
    segments = list(zip(boundaries[:-1], boundaries[1:], strict=True))
    directory = Path(out_dir)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"output path is not a directory: {directory}")
    stem = source.stem
    suffix = source.suffix or ".mp4"
    results: list[RenderResult] = []
    for index, (start, end) in enumerate(segments, start=1):
        part = directory / f"{stem}_part{index:02d}{suffix}"
        results.append(
            trim(
                source,
                part,
                start=start,
                end=end,
                copy=copy,
                dry_run=dry_run,
                force=force,
                overwrite=overwrite,
            )
        )
    return results


def extract_frames(
    src: Path | str,
    out_dir: Path | str,
    *,
    fps: float | None = None,
    start: float | None = None,
    end: float | None = None,
    pattern: str = "frame_%06d.png",
    quality: int | None = None,
    dry_run: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Extract still frames sequentially into ``out_dir`` using ``pattern``."""
    if fps is not None and fps <= 0:
        raise ValueError("fps must be positive")
    if start is not None and start < 0:
        raise ValueError("start must be non-negative")
    if end is not None and start is not None and end <= start:
        raise ValueError("end must be greater than start")
    if "%" not in pattern:
        raise ValueError("pattern must contain a numeric printf placeholder, e.g. frame_%06d.png")
    directory = Path(out_dir)
    if directory.exists() and not directory.is_dir():
        raise ValueError(f"output path is not a directory: {directory}")
    pattern_path = directory / pattern
    args: list[str] = []
    if start is not None:
        args += ["-ss", f"{start:.6f}"]
    args += ["-i", str(src)]
    if end is not None:
        length = end - (start or 0.0)
        args += ["-t", f"{length:.6f}"]
    vf_args: list[str] = []
    if fps is not None:
        vf_args.append(f"fps={fps:.6f}")
    if vf_args:
        args += ["-vf", ",".join(vf_args)]
    if quality is not None and pattern_path.suffix.lower() in {".jpg", ".jpeg"}:
        args += ["-q:v", str(int(quality))]
    args += ["-an"]
    if not dry_run:
        directory.mkdir(parents=True, exist_ok=True)
    args.append(str(pattern_path))
    glob_pattern = re.sub(r"%\d*d", "*", pattern)
    result = render_media(
        args,
        directory,
        sources=src,
        dry_run=dry_run,
        force=False,
        overwrite=overwrite,
        probe_output=False,
        extra={"pattern": str(pattern_path), "fps": fps, "start": start, "end": end},
    )
    files = sorted(str(item) for item in directory.glob(glob_pattern)) if not dry_run else []
    result.extra["count"] = len(files)
    result.extra["files"] = files
    result.artifacts = files if files else ([] if dry_run else [str(directory)])
    return result


def thumbnail(
    src: Path | str,
    out: Path | str,
    *,
    at: float = 0.0,
    width: int | None = None,
    quality: int | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Export a single still frame at timestamp ``at``."""
    if at < 0:
        raise ValueError("at must be non-negative")
    if width is not None and width <= 0:
        raise ValueError("width must be positive")
    source = Path(src)
    total = probe(source).duration
    if total > 0 and at >= total:
        raise ValueError("at must be before the end of the clip")
    args: list[str] = ["-ss", f"{at:.6f}", "-i", str(source), "-frames:v", "1", "-update", "1"]
    if width is not None:
        args += ["-vf", f"scale={width}:-2"]
    if quality is not None:
        args += ["-q:v", str(int(quality))]
    args.append(str(out))
    return render_media(
        args,
        out,
        sources=source,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"at": at, "width": width},
    )


def contact_sheet(
    src: Path | str,
    out: Path | str,
    *,
    count: int = 12,
    columns: int = 4,
    width: int = 320,
    start: float = 0.0,
    end: float | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Render an evenly sampled contact sheet (grid of thumbnails)."""
    if count < 1:
        raise ValueError("count must be at least 1")
    if columns < 1:
        raise ValueError("columns must be at least 1")
    if width <= 0:
        raise ValueError("width must be positive")
    if start < 0:
        raise ValueError("start must be non-negative")
    source = Path(src)
    total_duration = probe(source).duration
    end_time = end if end is not None else total_duration
    if end_time <= start:
        raise ValueError("end must be greater than start")
    length = end_time - start
    rows = max(1, math.ceil(count / columns))
    rate = count / length
    vf = f"fps={rate:.6f},scale={width}:-2,tile={columns}x{rows}:nb_frames={count}"
    args = [
        "-ss",
        f"{start:.6f}",
        "-i",
        str(source),
        "-t",
        f"{length:.6f}",
        "-vf",
        vf,
        "-frames:v",
        "1",
        "-update",
        "1",
        str(out),
    ]
    return render_media(
        args,
        out,
        sources=source,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"count": count, "columns": columns, "rows": rows, "width": width},
    )


def gif(
    src: Path | str,
    out: Path | str,
    *,
    start: float = 0.0,
    end: float | None = None,
    duration: float | None = None,
    fps: float = 12.0,
    width: int = 480,
    dither: str = "bayer",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Convert a clip (or segment) to an animated GIF with palette generation."""
    if start < 0:
        raise ValueError("start must be non-negative")
    if end is not None and duration is not None:
        raise ValueError("provide either end or duration, not both")
    if duration is not None and duration <= 0:
        raise ValueError("duration must be positive")
    if fps <= 0:
        raise ValueError("fps must be positive")
    if width <= 0:
        raise ValueError("width must be positive")
    if dither not in DITHER_MODES:
        raise ValueError(f"dither must be one of: {', '.join(sorted(DITHER_MODES))}")
    length = duration
    if end is not None:
        if end <= start:
            raise ValueError("end must be greater than start")
        length = end - start
    graph = (
        f"[0:v]fps={fps:.6f},scale={width}:-1:flags=lanczos,split[s0][s1];"
        f"[s0]palettegen=stats_mode=diff[p];"
        f"[s1][p]paletteuse=dither={dither}"
    )
    args: list[str] = ["-ss", f"{start:.6f}", "-i", str(src)]
    if length is not None:
        args += ["-t", f"{length:.6f}"]
    args += ["-filter_complex", graph, "-an", str(out)]
    return render_media(
        args,
        out,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "start": start,
            "duration": length,
            "fps": fps,
            "width": width,
            "dither": dither,
        },
    )

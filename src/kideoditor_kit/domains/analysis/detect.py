"""Detection operations: scenes, black, freeze, silence and loudness."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ...core.ffmpeg import ffmpeg_stderr
from .parsers import (
    parse_blackdetect_output,
    parse_ebur128_output,
    parse_freeze_output,
    parse_scene_output,
    parse_silence_output,
)


def _require_media(src: Path | str) -> Path:
    path = Path(src)
    if not path.exists():
        raise FileNotFoundError(f"media not found: {src}")
    return path


def detect_scenes(src: Path | str, *, threshold: float = 0.3) -> dict[str, Any]:
    """Detect scene-change timestamps above ``threshold`` (0..1)."""
    if not math.isfinite(threshold) or not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0 and 1")
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        [
            "-i",
            str(path),
            "-an",
            "-vf",
            f"select='gt(scene,{threshold})',showinfo",
            "-f",
            "null",
            "-",
        ]
    )
    times = parse_scene_output(stderr)
    return {
        "path": str(src),
        "threshold": threshold,
        "count": len(times),
        "times": times,
        "scenes": [{"time": time, "index": index} for index, time in enumerate(times, start=1)],
    }


def detect_black(
    src: Path | str,
    *,
    min_duration: float = 0.5,
    pixel_threshold: float = 0.10,
    picture_threshold: float = 0.98,
) -> dict[str, Any]:
    """Detect black segments in a video."""
    if not math.isfinite(min_duration) or min_duration <= 0:
        raise ValueError("min_duration must be positive")
    if not math.isfinite(pixel_threshold) or not 0.0 < pixel_threshold < 1.0:
        raise ValueError("pixel_threshold must be between 0 and 1")
    if not math.isfinite(picture_threshold) or not 0.0 < picture_threshold <= 1.0:
        raise ValueError("picture_threshold must be between 0 and 1")
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        [
            "-i",
            str(path),
            "-vf",
            f"blackdetect=d={min_duration}:pix_th={pixel_threshold}:pic_th={picture_threshold}",
            "-f",
            "null",
            "-",
        ]
    )
    events = parse_blackdetect_output(stderr)
    return {"path": str(src), "count": len(events), "events": events}


def detect_freeze(
    src: Path | str, *, noise_db: float = -60.0, min_duration: float = 0.5
) -> dict[str, Any]:
    """Detect frozen (static) video segments."""
    if not math.isfinite(noise_db) or noise_db > 0:
        raise ValueError("noise_db must be finite and <= 0")
    if not math.isfinite(min_duration) or min_duration <= 0:
        raise ValueError("min_duration must be positive")
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        [
            "-i",
            str(path),
            "-vf",
            f"freezedetect=n={noise_db}dB:d={min_duration}",
            "-f",
            "null",
            "-",
        ]
    )
    events = parse_freeze_output(stderr)
    return {"path": str(src), "count": len(events), "events": events}


def detect_silence(
    src: Path | str, *, threshold_db: float = -40.0, min_duration: float = 0.5
) -> dict[str, Any]:
    """Detect silent audio segments."""
    if not math.isfinite(threshold_db):
        raise ValueError("threshold_db must be finite")
    if not math.isfinite(min_duration) or min_duration <= 0:
        raise ValueError("min_duration must be positive")
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        [
            "-i",
            str(path),
            "-af",
            f"silencedetect=n={threshold_db}dB:d={min_duration}",
            "-f",
            "null",
            "-",
        ]
    )
    events = parse_silence_output(stderr)
    return {"path": str(src), "count": len(events), "events": events}


def measure_loudness(src: Path | str, *, timeout: float | None = None) -> dict[str, Any]:
    """Measure integrated loudness, LRA and true peak with ebur128."""
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        ["-i", str(path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        timeout=timeout,
    )
    return {"path": str(src), **parse_ebur128_output(stderr)}

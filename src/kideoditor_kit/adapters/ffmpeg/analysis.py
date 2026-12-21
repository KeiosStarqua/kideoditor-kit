"""FFmpeg implementations for detection, loudness, comparison and quality checks."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from .client import ffmpeg_stderr
from .probe import probe

METRICS = {"ssim", "psnr"}


def _require_media(src: Path | str) -> Path:
    path = Path(src)
    if not path.exists():
        raise FileNotFoundError(f"media not found: {src}")
    return path


def compare_media(a: Path | str, b: Path | str, *, metric: str = "ssim") -> dict[str, Any]:
    """Compare two videos with SSIM or PSNR (same resolution required)."""
    if metric not in METRICS:
        raise ValueError(f"metric must be one of: {', '.join(sorted(METRICS))}")
    first = _require_media(a)
    second = _require_media(b)
    stderr = ffmpeg_stderr(
        [
            "-i",
            str(first),
            "-i",
            str(second),
            "-lavfi",
            f"[0:v][1:v]{metric}",
            "-f",
            "null",
            "-",
        ]
    )
    data: dict[str, Any] = {"a": str(a), "b": str(b), "metric": metric}
    if metric == "ssim":
        from ...domains.analysis.parsers import parse_ssim_output

        parsed = parse_ssim_output(stderr)
        data.update(parsed)
        data["score"] = parsed.get("all")
    else:
        from ...domains.analysis.parsers import parse_psnr_output

        parsed = parse_psnr_output(stderr)
        data.update(parsed)
        data["score"] = parsed.get("average")
    return data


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
    from ...domains.analysis.parsers import parse_scene_output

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
    from ...domains.analysis.parsers import parse_blackdetect_output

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
    from ...domains.analysis.parsers import parse_freeze_output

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
    from ...domains.analysis.parsers import parse_silence_output

    events = parse_silence_output(stderr)
    return {"path": str(src), "count": len(events), "events": events}


def measure_loudness(src: Path | str, *, timeout: float | None = None) -> dict[str, Any]:
    """Measure integrated loudness, LRA and true peak with ebur128."""
    path = _require_media(src)
    stderr = ffmpeg_stderr(
        ["-i", str(path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        timeout=timeout,
    )
    from ...domains.analysis.parsers import parse_ebur128_output

    return {"path": str(src), **parse_ebur128_output(stderr)}


def _issue(code: str, severity: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": severity, "message": message}


def check_media(
    path: Path | str,
    *,
    min_width: int | None = 320,
    min_height: int | None = 240,
    require_audio: bool = False,
    min_duration: float | None = None,
    max_duration: float | None = None,
) -> dict[str, Any]:
    """Validate media streams, resolution, frame rate and duration."""
    if min_width is not None and min_width < 0:
        raise ValueError("min_width must be non-negative")
    if min_height is not None and min_height < 0:
        raise ValueError("min_height must be non-negative")
    if min_duration is not None:
        if not math.isfinite(min_duration) or min_duration < 0:
            raise ValueError("min_duration must be non-negative")
    if max_duration is not None:
        if not math.isfinite(max_duration) or max_duration < 0:
            raise ValueError("max_duration must be non-negative")
    if min_duration is not None and max_duration is not None and min_duration >= max_duration:
        raise ValueError("min_duration must be less than max_duration")

    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"media not found: {path}")
    info = probe(target)
    issues: list[dict[str, str]] = []

    if not info.has_video:
        issues.append(_issue("NO_VIDEO", "error", "no video stream found"))
    else:
        width = info.width
        height = info.height
        if min_width is not None and width is not None and width < min_width:
            issues.append(
                _issue(
                    "RESOLUTION_TOO_LOW",
                    "error",
                    f"width {width} is below minimum {min_width}",
                )
            )
        if min_height is not None and height is not None and height < min_height:
            if not any(item["code"] == "RESOLUTION_TOO_LOW" for item in issues):
                issues.append(
                    _issue(
                        "RESOLUTION_TOO_LOW",
                        "error",
                        f"height {height} is below minimum {min_height}",
                    )
                )
        if (width is not None and width % 2 == 1) or (height is not None and height % 2 == 1):
            issues.append(
                _issue(
                    "ODD_DIMENSIONS",
                    "warning",
                    f"odd dimensions {width}x{height} may fail with some codecs",
                )
            )
        if info.fps is None or info.fps < 1:
            issues.append(
                _issue("LOW_FPS", "warning", f"frame rate {info.fps} is below 1 fps or missing")
            )

    if not info.has_audio:
        if require_audio:
            issues.append(_issue("NO_AUDIO", "error", "no audio stream found (required)"))
        else:
            issues.append(_issue("NO_AUDIO", "warning", "no audio stream found"))

    if min_duration is not None and info.duration < min_duration:
        issues.append(
            _issue(
                "TOO_SHORT",
                "error",
                f"duration {info.duration:.3f}s is below minimum {min_duration:.3f}s",
            )
        )
    if max_duration is not None and info.duration > max_duration:
        issues.append(
            _issue(
                "TOO_LONG",
                "error",
                f"duration {info.duration:.3f}s exceeds maximum {max_duration:.3f}s",
            )
        )

    ok = not any(item["severity"] == "error" for item in issues)
    return {
        "path": str(path),
        "ok": ok,
        "issues": issues,
        "media": info.to_dict(),
    }

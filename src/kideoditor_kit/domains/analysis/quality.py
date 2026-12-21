"""Media quality checks built on ffprobe metadata."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from ...core.ffmpeg import probe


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

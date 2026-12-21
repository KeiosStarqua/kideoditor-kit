"""Video comparison metrics (SSIM / PSNR) between two media files."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ...core.ffmpeg import ffmpeg_stderr
from .parsers import parse_psnr_output, parse_ssim_output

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
        parsed = parse_ssim_output(stderr)
        data.update(parsed)
        data["score"] = parsed.get("all")
    else:
        parsed = parse_psnr_output(stderr)
        data.update(parsed)
        data["score"] = parsed.get("average")
    return data

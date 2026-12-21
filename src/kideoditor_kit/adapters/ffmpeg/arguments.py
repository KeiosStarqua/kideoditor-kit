"""Default ffmpeg encode arguments and scale filter builders."""

from __future__ import annotations

from pathlib import Path

DEFAULT_VIDEO_ARGS = ("-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p")
DEFAULT_AUDIO_ARGS = ("-c:a", "aac", "-b:a", "192k")
FASTSTART_SUFFIXES = {".mp4", ".m4v", ".mov"}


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


__all__ = [
    "DEFAULT_AUDIO_ARGS",
    "DEFAULT_VIDEO_ARGS",
    "FASTSTART_SUFFIXES",
    "default_encode_args",
    "faststart_args",
    "scale_filter",
]

"""Synthetic media fixture builders for ffmpeg-backed tests.

Every helper writes a tiny clip/image under a caller-provided ``tmp_path`` and
never touches the repo. Videos default to 160x120 @ 10 fps with short durations
so tests stay fast (<5 s each).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from kideoditor_kit.core.ffmpeg import ffmpeg_executable, ffprobe_executable


def run_ffmpeg(args: list[str]) -> None:
    command = [
        ffmpeg_executable(),
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        *map(str, args),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"fixture ffmpeg failed: {result.stderr[-1000:]}")


def make_video(
    path: Path,
    *,
    duration: float = 1.0,
    width: int = 160,
    height: int = 120,
    fps: int = 10,
    audio: bool = True,
    freq: int = 440,
    color: str | None = None,
) -> Path:
    """Create a short H.264 clip (testsrc2 unless ``color`` is given)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if color is not None:
        source = f"color=c={color}:s={width}x{height}:r={fps}:d={duration}"
    else:
        source = f"testsrc2=s={width}x{height}:r={fps}:d={duration}"
    args: list[str] = ["-f", "lavfi", "-i", source]
    if audio:
        args += [
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={freq}:sample_rate=48000:duration={duration}",
        ]
    args += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "32", "-pix_fmt", "yuv420p"]
    if audio:
        args += ["-c:a", "aac", "-b:a", "64k", "-shortest"]
    args.append(str(path))
    run_ffmpeg(args)
    return path


def make_audio(path: Path, *, duration: float = 1.0, freq: int = 440) -> Path:
    """Create a short sine wave (WAV/FLAC PCM, other containers AAC)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    args: list[str] = [
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency={freq}:sample_rate=48000:duration={duration}",
    ]
    if path.suffix.lower() in {".wav", ".flac"}:
        args += ["-c:a", "pcm_s16le"]
    else:
        args += ["-c:a", "aac", "-b:a", "128k"]
    args.append(str(path))
    run_ffmpeg(args)
    return path


def make_image(path: Path, *, width: int = 64, height: int = 48, color: str = "blue") -> Path:
    """Create a solid-color still image."""
    path.parent.mkdir(parents=True, exist_ok=True)
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            f"color=c={color}:s={width}x{height}",
            "-frames:v",
            "1",
            "-update",
            "1",
            str(path),
        ]
    )
    return path


def probe_duration(path: Path) -> float:
    """Read clip duration with ffprobe."""
    result = subprocess.run(
        [
            ffprobe_executable(),
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=nw=1:nk=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(result.stdout.strip())

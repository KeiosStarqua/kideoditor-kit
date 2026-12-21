"""Time parsing, timecode formatting and frame-rate helpers."""

from __future__ import annotations

import math
from typing import Any

DEFAULT_FPS = 30.0


def parse_frame_rate(value: str | int | float | None) -> float:
    """Parse an ffprobe frame rate like ``30000/1001`` or a plain number."""
    if value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    if not text or text in {"0/0", "N/A"}:
        return 0.0
    if "/" in text:
        num, _, den = text.partition("/")
        try:
            denominator = float(den)
            return float(num) / denominator if denominator else 0.0
        except ValueError:
            return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def parse_time(value: Any, *, fps: float = DEFAULT_FPS) -> float:
    """Parse seconds or ``SS`` / ``MM:SS`` / ``HH:MM:SS`` / ``HH:MM:SS:FF`` into seconds."""
    if isinstance(value, bool):
        raise ValueError(f"invalid time: {value!r}")
    if isinstance(value, (int, float)):
        seconds = float(value)
        if not math.isfinite(seconds):
            raise ValueError(f"invalid time: {value!r}")
        return seconds
    if not isinstance(value, str):
        raise ValueError(f"invalid time: {value!r}")
    text = value.strip()
    if not text:
        raise ValueError("time value is empty")
    sign = 1.0
    if text[0] in "+-":
        sign = -1.0 if text[0] == "-" else 1.0
        text = text[1:].strip()
    parts = text.split(":")
    if len(parts) > 4:
        raise ValueError(f"invalid time: {value!r}")
    try:
        numbers = [float(part) for part in parts]
    except ValueError as exc:
        raise ValueError(f"invalid time: {value!r}") from exc
    if len(parts) == 1:
        seconds = numbers[0]
    elif len(parts) == 2:
        seconds = numbers[0] * 60 + numbers[1]
    elif len(parts) == 3:
        seconds = numbers[0] * 3600 + numbers[1] * 60 + numbers[2]
    else:
        if fps <= 0:
            raise ValueError("frame rate must be positive to parse frame field")
        seconds = numbers[0] * 3600 + numbers[1] * 60 + numbers[2] + numbers[3] / fps
    return sign * seconds


def format_time(seconds: float, *, precision: int = 3, always_hours: bool = False) -> str:
    """Format seconds as ``HH:MM:SS(.mmm)``."""
    if not math.isfinite(seconds):
        raise ValueError("seconds must be finite")
    sign = "-" if seconds < 0 else ""
    total = abs(seconds)
    hours = int(total // 3600)
    minutes = int((total % 3600) // 60)
    secs = total % 60
    if precision <= 0:
        sec_text = f"{int(round(secs)):02d}"
        if int(round(secs)) == 60:
            secs = 0.0
            sec_text = "00"
            minutes += 1
            if minutes == 60:
                minutes = 0
                hours += 1
    else:
        sec_text = f"{secs:0{3 + precision}.{precision}f}"
        if sec_text.startswith("60"):
            secs = 0.0
            sec_text = f"{0.0:0{3 + precision}.{precision}f}"
            minutes += 1
            if minutes == 60:
                minutes = 0
                hours += 1
    if always_hours or hours:
        return f"{sign}{hours:02d}:{minutes:02d}:{sec_text}"
    return f"{sign}{minutes:02d}:{sec_text}"


def format_timecode(seconds: float, fps: float = DEFAULT_FPS) -> str:
    """Format seconds as non-drop-frame ``HH:MM:SS:FF``."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    total_frames = int(round(seconds * fps))
    fps_round = int(round(fps))
    frames = total_frames % fps_round
    total_seconds = total_frames // fps_round
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d}:{frames:02d}"


def seconds_to_frames(seconds: float, fps: float = DEFAULT_FPS, *, mode: str = "round") -> int:
    """Convert seconds to a frame index/count using the requested rounding mode."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    frames = seconds * fps
    if mode == "round":
        return int(round(frames))
    if mode == "floor":
        return int(math.floor(frames))
    if mode == "ceil":
        return int(math.ceil(frames))
    raise ValueError("mode must be 'round', 'floor' or 'ceil'")


def frames_to_seconds(frames: int, fps: float = DEFAULT_FPS) -> float:
    """Convert a frame count to seconds."""
    if fps <= 0:
        raise ValueError("fps must be positive")
    return frames / fps


def snap_seconds(seconds: float, fps: float = DEFAULT_FPS, *, mode: str = "round") -> float:
    """Snap a timestamp to the nearest frame boundary."""
    return frames_to_seconds(seconds_to_frames(seconds, fps, mode=mode), fps)

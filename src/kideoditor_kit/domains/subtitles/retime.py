"""Subtitle retiming and validation."""

from __future__ import annotations

import math
from typing import Any

from .models import Cue


def shift_subtitles(cues: list[Cue], offset: float) -> list[Cue]:
    """Shift all cues by ``offset`` seconds; cues ending at/before 0 are dropped."""
    if not math.isfinite(offset):
        raise ValueError("offset must be finite")
    shifted: list[Cue] = []
    for cue in cues:
        start = cue.start + offset
        end = cue.end + offset
        if end <= 0:
            continue
        shifted.append(Cue(start=max(0.0, start), end=end, text=cue.text))
    return shifted


def scale_subtitles(cues: list[Cue], factor: float, *, origin: float = 0.0) -> list[Cue]:
    """Scale cue times around ``origin`` seconds (factor > 1 stretches, < 1 tightens)."""
    if not math.isfinite(factor) or factor <= 0:
        raise ValueError("factor must be positive")
    if not math.isfinite(origin):
        raise ValueError("origin must be finite")
    scaled: list[Cue] = []
    for cue in cues:
        start = origin + (cue.start - origin) * factor
        end = origin + (cue.end - origin) * factor
        if start < -1e-9 or end < -1e-9:
            raise ValueError("scaled subtitle time becomes negative")
        scaled.append(Cue(start=max(0.0, start), end=max(0.0, end), text=cue.text))
    return scaled


def validate_subtitles(cues: list[Cue]) -> dict[str, Any]:
    """Check cue timing/overlaps/text and return structured issues."""
    issues: list[dict[str, str]] = []
    if not cues:
        issues.append({"code": "EMPTY", "severity": "warning", "message": "no subtitle cues"})
    previous_end: float | None = None
    previous_index = 0
    for index, cue in enumerate(cues, start=1):
        if not math.isfinite(cue.start) or not math.isfinite(cue.end):
            issues.append(
                {
                    "code": "INVALID_TIME",
                    "severity": "error",
                    "message": f"cue {index}: non-finite time",
                }
            )
            continue
        if cue.start < 0:
            issues.append(
                {
                    "code": "NEGATIVE_TIME",
                    "severity": "error",
                    "message": f"cue {index}: negative start time",
                }
            )
        if cue.end <= cue.start:
            issues.append(
                {
                    "code": "CUE_TIMING",
                    "severity": "error",
                    "message": f"cue {index}: end must be greater than start",
                }
            )
        if not cue.text.strip():
            issues.append(
                {
                    "code": "EMPTY_TEXT",
                    "severity": "warning",
                    "message": f"cue {index}: empty text",
                }
            )
        if cue.end - cue.start > 60.0:
            issues.append(
                {
                    "code": "LONG_CUE",
                    "severity": "warning",
                    "message": f"cue {index}: duration exceeds 60 seconds",
                }
            )
        if previous_end is not None and cue.start < previous_end - 1e-6:
            issues.append(
                {
                    "code": "OVERLAP",
                    "severity": "warning",
                    "message": f"cue {index} overlaps cue {previous_index}",
                }
            )
        if previous_end is None or cue.start >= previous_end - 1e-6:
            previous_index = index
        previous_end = max(previous_end or 0.0, cue.end)
    ok = not any(issue["severity"] == "error" for issue in issues)
    duration = max((cue.end for cue in cues), default=0.0)
    return {"ok": ok, "issues": issues, "count": len(cues), "duration": duration}

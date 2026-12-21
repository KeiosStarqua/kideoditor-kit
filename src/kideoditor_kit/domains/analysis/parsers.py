"""Pure parsers for ffmpeg analysis filter logs (no ffmpeg dependency)."""

from __future__ import annotations

import math
import re

# Numeric token ffmpeg may print: decimals, scientific-ish plain floats and inf.
_NUM = r"[+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+)|inf(?:inity)?)"

_SCENE_RE = re.compile(r"pts_time:\s*(" + _NUM + r")", re.IGNORECASE)
_BLACK_START_RE = re.compile(r"black_start:\s*(" + _NUM + r")", re.IGNORECASE)
_BLACK_END_RE = re.compile(r"black_end:\s*(" + _NUM + r")", re.IGNORECASE)
_BLACK_DURATION_RE = re.compile(r"black_duration:\s*(" + _NUM + r")", re.IGNORECASE)

_SSIM_RE = re.compile(
    r"SSIM\s+Y:\s*(" + _NUM + r")(?:\s*\([^)]*\))?\s+"
    r"U:\s*(" + _NUM + r")(?:\s*\([^)]*\))?\s+"
    r"V:\s*(" + _NUM + r")(?:\s*\([^)]*\))?\s+"
    r"All:\s*(" + _NUM + r")(?:\s*\([^)]*\))?",
    re.IGNORECASE,
)
_PSNR_RE = re.compile(
    r"PSNR\s+y:\s*(" + _NUM + r")\s+u:\s*(" + _NUM + r")\s+v:\s*(" + _NUM + r")\s+"
    r"average:\s*(" + _NUM + r")\s+min:\s*(" + _NUM + r")\s+max:\s*(" + _NUM + r")",
    re.IGNORECASE,
)


def _parse_number(token: str | None, *, allow_inf: bool = True) -> float | None:
    if token is None:
        return None
    text = token.strip()
    if not text:
        return None
    lowered = text.lower()
    if lowered in {"inf", "+inf", "infinity", "+infinity"}:
        return math.inf if allow_inf else None
    if lowered in {"-inf", "-infinity"}:
        return -math.inf if allow_inf else None
    try:
        value = float(text)
    except ValueError:
        return None
    if math.isnan(value):
        return None
    if math.isinf(value):
        return value if allow_inf else None
    return value


def parse_scene_output(text: str) -> list[float]:
    """Extract unique sorted scene-change timestamps from showinfo stderr."""
    times: set[float] = set()
    for match in _SCENE_RE.finditer(text or ""):
        value = _parse_number(match.group(1))
        if value is not None:
            times.add(value)
    return sorted(times)


def parse_blackdetect_output(text: str) -> list[dict[str, float | None]]:
    """Parse blackdetect events; end/duration are None when the log is incomplete."""
    events: list[dict[str, float | None]] = []
    for line in (text or "").splitlines():
        start_match = _BLACK_START_RE.search(line)
        if not start_match:
            continue
        end_match = _BLACK_END_RE.search(line)
        duration_match = _BLACK_DURATION_RE.search(line)
        events.append(
            {
                "start": _parse_number(start_match.group(1)),
                "end": _parse_number(end_match.group(1)) if end_match else None,
                "duration": _parse_number(duration_match.group(1)) if duration_match else None,
            }
        )
    return events


def _parse_paired_events(text: str, prefix: str) -> list[dict[str, float | None]]:
    """Pair ``<prefix>_start/end/duration`` log tokens into ordered events."""
    pattern = re.compile(rf"{prefix}_(start|end|duration):\s*({_NUM})", re.IGNORECASE)
    events: list[dict[str, float | None]] = []
    current: dict[str, float | None] = {}

    def flush() -> None:
        nonlocal current
        if current:
            events.append(
                {
                    "start": current.get("start"),
                    "end": current.get("end"),
                    "duration": current.get("duration"),
                }
            )
            current = {}

    for match in pattern.finditer(text or ""):
        key = match.group(1).lower()
        value = _parse_number(match.group(2))
        if key == "start":
            if "start" in current or "end" in current:
                flush()
            current["start"] = value
        else:
            current[key] = value
    flush()
    return events


def parse_freeze_output(text: str) -> list[dict[str, float | None]]:
    """Parse freezedetect events from one or more log lines."""
    return _parse_paired_events(text, "freeze")


def parse_silence_output(text: str) -> list[dict[str, float | None]]:
    """Parse silencedetect events from one or more log lines."""
    return _parse_paired_events(text, "silence")


def _ebur128_summary_block(text: str) -> str:
    if not text:
        return ""
    marker = text.rfind("Summary:")
    if marker != -1:
        return text[marker:]
    return text


def parse_ebur128_output(text: str) -> dict[str, float | None]:
    """Parse the ebur128 summary (integrated, LRA, true peak)."""
    result: dict[str, float | None] = {
        "integrated_lufs": None,
        "lra_lu": None,
        "true_peak_dbfs": None,
    }
    block = _ebur128_summary_block(text)
    if not block:
        return result

    match = re.search(r"^\s*I:\s*(" + _NUM + r")\s*LUFS", block, re.MULTILINE | re.IGNORECASE)
    if match:
        result["integrated_lufs"] = _parse_number(match.group(1), allow_inf=False)

    match = re.search(r"^\s*LRA:\s*(" + _NUM + r")\s*LU\b", block, re.MULTILINE | re.IGNORECASE)
    if match:
        result["lra_lu"] = _parse_number(match.group(1), allow_inf=False)

    match = re.search(
        r"^\s*True\s+peak:\s*(" + _NUM + r")\s*dBFS", block, re.MULTILINE | re.IGNORECASE
    )
    if match:
        result["true_peak_dbfs"] = _parse_number(match.group(1), allow_inf=False)
    else:
        peaks = re.findall(
            r"^\s*Peak:\s*(" + _NUM + r")\s*dBFS", block, re.MULTILINE | re.IGNORECASE
        )
        if peaks:
            result["true_peak_dbfs"] = _parse_number(peaks[-1], allow_inf=False)
    return result


def parse_ssim_output(text: str) -> dict[str, float | None]:
    """Parse the last ffmpeg SSIM summary line."""
    matches = _SSIM_RE.findall(text or "")
    if not matches:
        return {"all": None, "y": None, "u": None, "v": None}
    y, u, v, all_value = matches[-1]
    return {
        "all": _parse_number(all_value),
        "y": _parse_number(y),
        "u": _parse_number(u),
        "v": _parse_number(v),
    }


def parse_psnr_output(text: str) -> dict[str, float | None]:
    """Parse the last ffmpeg PSNR summary line."""
    matches = _PSNR_RE.findall(text or "")
    if not matches:
        return {"average": None, "min": None, "max": None}
    _, _, _, average, minimum, maximum = matches[-1]
    return {
        "average": _parse_number(average),
        "min": _parse_number(minimum),
        "max": _parse_number(maximum),
    }

"""SRT/VTT parsing, formatting and file I/O."""

from __future__ import annotations

import math
import re
from pathlib import Path

from .models import Cue

_TIMING_RE = re.compile(r"(\S+)\s*-->\s*(\S+)")


def parse_timestamp(text: str) -> float:
    """Parse ``HH:MM:SS,mmm`` / ``HH:MM:SS.mmm`` / ``MM:SS.mmm`` / ``SS.mmm`` into seconds."""
    raw = text.strip().replace(",", ".")
    if not raw:
        raise ValueError("empty timestamp")
    parts = raw.split(":")
    if len(parts) > 3:
        raise ValueError(f"invalid timestamp: {text!r}")
    try:
        numbers = [float(part) for part in parts]
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {text!r}") from exc
    seconds = 0.0
    for number in numbers:
        seconds = seconds * 60.0 + number
    if not math.isfinite(seconds) or seconds < 0:
        raise ValueError(f"invalid timestamp: {text!r}")
    return seconds


def format_timestamp(seconds: float, *, sep: str = ",", include_hours: bool = True) -> str:
    """Format seconds as ``HH:MM:SS,mmm`` (or ``MM:SS.mmm`` when requested)."""
    if not math.isfinite(seconds):
        raise ValueError("seconds must be finite")
    total_ms = int(round(max(0.0, seconds) * 1000))
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    if include_hours or hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}{sep}{millis:03d}"
    return f"{minutes:02d}:{secs:02d}{sep}{millis:03d}"


def _split_blocks(text: str) -> list[str]:
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return []
    return [block for block in re.split(r"\n[ \t]*\n+", normalized) if block.strip()]


def parse_srt(text: str) -> list[Cue]:
    """Parse SubRip text into cues; raises ValueError on malformed timing."""
    cues: list[Cue] = []
    for block in _split_blocks(text):
        lines = block.split("\n")
        timing_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing_index is None:
            raise ValueError(f"malformed SRT block (no timing line): {block[:80]!r}")
        timing_line = lines[timing_index]
        match = _TIMING_RE.search(timing_line)
        if not match:
            raise ValueError(f"malformed SRT timing line: {timing_line!r}")
        start = parse_timestamp(match.group(1))
        end = parse_timestamp(match.group(2))
        body = "\n".join(lines[timing_index + 1 :]).strip("\n")
        cues.append(Cue(start=start, end=end, text=body))
    return cues


def parse_vtt(text: str) -> list[Cue]:
    """Parse WebVTT text into cues, skipping header/NOTE/STYLE/REGION blocks."""
    cues: list[Cue] = []
    for block in _split_blocks(text):
        stripped = block.lstrip("\ufeff").strip()
        if not stripped or stripped.startswith("WEBVTT"):
            continue
        first = stripped.split("\n", 1)[0].strip()
        if first.startswith(("NOTE", "STYLE", "REGION")):
            continue
        lines = stripped.split("\n")
        timing_index = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing_index is None:
            continue
        timing_line = lines[timing_index]
        match = _TIMING_RE.search(timing_line)
        if not match:
            raise ValueError(f"malformed VTT timing line: {timing_line!r}")
        start = parse_timestamp(match.group(1))
        end = parse_timestamp(match.group(2))
        body = "\n".join(lines[timing_index + 1 :]).strip("\n")
        cues.append(Cue(start=start, end=end, text=body))
    return cues


def format_srt(cues: list[Cue]) -> str:
    """Format cues as SubRip text."""
    blocks = []
    for index, cue in enumerate(cues, start=1):
        start = format_timestamp(cue.start, sep=",")
        end = format_timestamp(cue.end, sep=",")
        blocks.append(f"{index}\n{start} --> {end}\n{cue.text}")
    return "\n\n".join(blocks) + ("\n" if blocks else "")


def format_vtt(cues: list[Cue]) -> str:
    """Format cues as WebVTT text."""
    blocks = []
    for cue in cues:
        start = format_timestamp(cue.start, sep=".")
        end = format_timestamp(cue.end, sep=".")
        blocks.append(f"{start} --> {end}\n{cue.text}")
    body = "\n\n".join(blocks)
    return "WEBVTT\n" + (f"\n{body}\n" if body else "\n")


def detect_subtitle_format(path: str | Path, text: str | None = None) -> str:
    """Return ``"vtt"`` or ``"srt"`` from suffix or WEBVTT content header."""
    suffix = Path(path).suffix.lower()
    if suffix in {".vtt", ".webvtt"}:
        return "vtt"
    if suffix in {".srt", ".sub"}:
        return "srt"
    if text is not None and text.lstrip("\ufeff").lstrip().startswith("WEBVTT"):
        return "vtt"
    return "srt"


def load_subtitles(path: str | Path) -> list[Cue]:
    """Load and parse a subtitle file (SRT or VTT)."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"subtitle file not found: {target}")
    text = target.read_text(encoding="utf-8-sig")
    fmt = detect_subtitle_format(target, text)
    return parse_vtt(text) if fmt == "vtt" else parse_srt(text)


def save_subtitles(cues: list[Cue], out: str | Path, *, fmt: str | None = None) -> Path:
    """Write cues to ``out`` as SRT or VTT (inferred from suffix unless ``fmt`` given)."""
    target = Path(out)
    chosen = (fmt or detect_subtitle_format(target)).lower()
    if chosen not in {"srt", "vtt"}:
        raise ValueError("subtitle format must be 'srt' or 'vtt'")
    body = format_vtt(cues) if chosen == "vtt" else format_srt(cues)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding="utf-8")
    return target


def convert_subtitles(
    src: str | Path,
    out: str | Path,
    *,
    fmt: str | None = None,
) -> Path:
    """Convert a subtitle file between SRT and VTT."""
    cues = load_subtitles(src)
    return save_subtitles(cues, out, fmt=fmt)

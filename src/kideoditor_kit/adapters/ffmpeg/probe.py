"""FFprobe invocation and JSON-to-model conversion."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ...contracts.media import MediaInfo, StreamInfo
from ...core.timebase import parse_frame_rate
from ...execution import ProcessNotFoundError, ProcessTimeoutError, run_process
from .client import FFmpegError, FFmpegNotFoundError, ffprobe_executable


def _as_int(value: Any) -> int | None:
    try:
        return int(float(value)) if value is not None else None
    except (TypeError, ValueError):
        return None


def _as_float(value: Any) -> float | None:
    try:
        parsed = float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
    return parsed if parsed is not None and parsed == parsed else None


def _as_str_map(value: Any) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {str(key): str(item) for key, item in value.items()}


def probe(path: str | Path, *, timeout: float | None = 30.0) -> MediaInfo:
    """Probe a media file with ffprobe and return :class:`MediaInfo`."""
    target = Path(path)
    if not target.exists():
        raise FileNotFoundError(f"media not found: {target}")
    command = [
        ffprobe_executable(),
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(target),
    ]
    try:
        result = run_process(command, timeout=timeout)
    except ProcessNotFoundError as exc:
        raise FFmpegNotFoundError(
            "ffprobe not found; install ffmpeg or set KIDEODITOR_FFPROBE"
        ) from exc
    except ProcessTimeoutError as exc:
        raise FFmpegError(f"ffprobe timed out after {timeout}s") from exc
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[-1000:]
        raise FFmpegError(f"ffprobe failed for {target}: {detail}")
    try:
        payload = json.loads(result.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise FFmpegError(f"invalid ffprobe output for {target}: {exc}") from exc
    return media_info_from_ffprobe(payload, target)


def media_info_from_ffprobe(payload: dict[str, Any], path: str | Path) -> MediaInfo:
    """Convert an ffprobe JSON payload into :class:`MediaInfo`."""
    fmt = payload.get("format") or {}
    streams: list[StreamInfo] = []
    for raw in payload.get("streams") or []:
        if not isinstance(raw, dict):
            continue
        disposition = raw.get("disposition") or {}
        fps = parse_frame_rate(raw.get("avg_frame_rate")) or parse_frame_rate(
            raw.get("r_frame_rate")
        )
        tags = _as_str_map(raw.get("tags"))
        rotation = _as_int(tags.get("rotate"))
        side_data = raw.get("side_data_list") or []
        if rotation is None and isinstance(side_data, list):
            for item in side_data:
                if isinstance(item, dict) and "rotation" in item:
                    rotation = _as_int(item.get("rotation"))
                    break
        streams.append(
            StreamInfo(
                index=_as_int(raw.get("index")) or 0,
                codec_type=str(raw.get("codec_type") or "unknown"),
                codec_name=raw.get("codec_name"),
                codec_long_name=raw.get("codec_long_name"),
                width=_as_int(raw.get("width")),
                height=_as_int(raw.get("height")),
                fps=fps or None,
                pix_fmt=raw.get("pix_fmt"),
                sample_rate=_as_int(raw.get("sample_rate")),
                channels=_as_int(raw.get("channels")),
                channel_layout=raw.get("channel_layout"),
                bit_rate=_as_int(raw.get("bit_rate")),
                duration=_as_float(raw.get("duration")),
                frames=_as_int(raw.get("nb_frames")),
                rotation=rotation,
                is_attached_pic=bool(disposition.get("attached_pic")),
                tags=tags,
            )
        )
    duration = _as_float(fmt.get("duration"))
    if duration is None:
        durations = [s.duration for s in streams if s.duration is not None]
        duration = max(durations) if durations else 0.0
    size = _as_int(fmt.get("size"))
    if size is None:
        try:
            size = Path(path).stat().st_size
        except OSError:
            size = 0
    return MediaInfo(
        path=str(path),
        format_name=str(fmt.get("format_name") or ""),
        format_long_name=fmt.get("format_long_name"),
        duration=duration or 0.0,
        size=size or 0,
        bit_rate=_as_int(fmt.get("bit_rate")),
        streams=streams,
        tags=_as_str_map(fmt.get("tags")),
    )


__all__ = ["media_info_from_ffprobe", "probe"]

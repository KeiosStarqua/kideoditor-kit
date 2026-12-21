"""Overlay and watermark compositing operations."""

from __future__ import annotations

import math
from pathlib import Path

from ...core.render import RenderResult, default_encode_args, render_media

WATERMARK_POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right", "center")


def _check_number(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def _check_int(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _enable_expression(start: float | None, end: float | None) -> str:
    if start is not None:
        start = _check_number(start, "start")
        if start < 0:
            raise ValueError("start must be non-negative")
    if end is not None:
        end = _check_number(end, "end")
        if end <= 0:
            raise ValueError("end must be positive")
    if start is not None and end is not None and end <= start:
        raise ValueError("end must be greater than start")
    if start is not None and end is not None:
        return f"between(t,{start:.6f},{end:.6f})"
    if start is not None:
        return f"gte(t,{start:.6f})"
    if end is not None:
        return f"lte(t,{end:.6f})"
    return ""


def position_expression(position: str, margin: int = 20) -> tuple[str, str]:
    """Return ffmpeg overlay ``(x, y)`` expressions for a named corner/center position."""
    if position not in WATERMARK_POSITIONS:
        raise ValueError(
            f"unknown position: {position!r} (choose from {', '.join(WATERMARK_POSITIONS)})"
        )
    margin = _check_int(margin, "margin")
    if margin < 0:
        raise ValueError("margin must be non-negative")
    m = str(margin)
    return {
        "top-left": (m, m),
        "top-right": (f"W-w-{m}", m),
        "bottom-left": (m, f"H-h-{m}"),
        "bottom-right": (f"W-w-{m}", f"H-h-{m}"),
        "center": ("(W-w)/2", "(H-h)/2"),
    }[position]


def _overlay_render(
    base: Path | str,
    out: Path | str,
    overlay_src: Path | str,
    *,
    x: int | str = 0,
    y: int | str = 0,
    scale_width: int | None = None,
    opacity: float = 1.0,
    start: float | None = None,
    end: float | None = None,
    key_color: str | None = None,
    key_similarity: float = 0.1,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
    extra: dict[str, object] | None = None,
) -> RenderResult:
    opacity = _check_number(opacity, "opacity")
    if not 0.0 <= opacity <= 1.0:
        raise ValueError("opacity must be between 0 and 1")
    key_similarity = _check_number(key_similarity, "key_similarity")
    if not 0.0 <= key_similarity <= 1.0:
        raise ValueError("key_similarity must be between 0 and 1")
    if key_color is not None and not str(key_color).strip():
        raise ValueError("key_color must be non-empty")
    if scale_width is not None:
        scale_width = _check_int(scale_width, "scale_width")
        if scale_width <= 0:
            raise ValueError("scale_width must be positive")
    enable = _enable_expression(start, end)

    chain: list[str] = []
    if scale_width is not None:
        chain.append(f"scale={scale_width}:-1")
    if key_color is not None:
        chain.append(f"chromakey={key_color}:{key_similarity:g}:0")
    if opacity != 1.0:
        chain.append(f"format=rgba,colorchannelmixer=aa={opacity:g}")

    enable_part = f":enable='{enable}'" if enable else ""
    if chain:
        graph = f"[1:v]{','.join(chain)}[ov];[0:v][ov]overlay={x}:{y}{enable_part}[v]"
    else:
        graph = f"[0:v][1:v]overlay={x}:{y}{enable_part}[v]"

    target = Path(out)
    args = [
        "-i",
        str(base),
        "-i",
        str(overlay_src),
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-map",
        "0:a?",
        *default_encode_args(target),
        str(target),
    ]
    fields: dict[str, object] = {
        "x": x,
        "y": y,
        "scale_width": scale_width,
        "opacity": opacity,
        "start": start,
        "end": end,
        "key_color": key_color,
        "key_similarity": key_similarity,
    }
    fields.update(extra or {})
    return render_media(
        args,
        target,
        sources=[base, overlay_src],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra=fields,
    )


def overlay(
    base: Path | str,
    out: Path | str,
    overlay: Path | str,
    *,
    x: int = 0,
    y: int = 0,
    scale_width: int | None = None,
    opacity: float = 1.0,
    start: float | None = None,
    end: float | None = None,
    key_color: str | None = None,
    key_similarity: float = 0.1,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Overlay a second video/image over ``base``; keeps base audio."""
    x = _check_int(x, "x")
    y = _check_int(y, "y")
    return _overlay_render(
        base,
        out,
        overlay,
        x=x,
        y=y,
        scale_width=scale_width,
        opacity=opacity,
        start=start,
        end=end,
        key_color=key_color,
        key_similarity=key_similarity,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
    )


def watermark(
    src: Path | str,
    out: Path | str,
    image: Path | str,
    *,
    position: str = "bottom-right",
    margin: int = 20,
    width: int | None = None,
    opacity: float = 1.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Overlay a logo/image at a corner or center position."""
    x_expr, y_expr = position_expression(position, margin)
    return _overlay_render(
        src,
        out,
        image,
        x=x_expr,
        y=y_expr,
        scale_width=width,
        opacity=opacity,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"position": position, "margin": margin, "width": width},
    )

"""Drawtext overlays and generated title cards."""

from __future__ import annotations

import math
from pathlib import Path

from ...core.filter import escape_filter_text, quote_filter_path
from ...core.render import RenderResult, default_encode_args, render_media

TEXT_POSITIONS = (
    "center",
    "top",
    "bottom",
    "top-left",
    "top-right",
    "bottom-left",
    "bottom-right",
)
TEXT_MARGIN = 40

# Second (filtergraph) escaping level applied on top of escape_filter_text.
_GRAPH_SPECIALS = "\\'\"[],;"


def _escape_drawtext(text: str) -> str:
    escaped = escape_filter_text(text)
    out: list[str] = []
    for char in escaped:
        if char in _GRAPH_SPECIALS:
            out.append("\\")
        out.append(char)
    return "".join(out)


def _check_time(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def build_drawtext_filter(
    text: str,
    *,
    position: str = "center",
    x: int | str | None = None,
    y: int | str | None = None,
    font_size: int = 48,
    font_color: str = "white",
    box: bool = False,
    box_color: str = "black@0.5",
    box_border: int = 10,
    border_width: int = 0,
    border_color: str = "black",
    start: float | None = None,
    end: float | None = None,
    font: str | Path | None = None,
) -> str:
    """Build a ``drawtext=...`` filter string with safe escaping."""
    if not isinstance(text, str) or not text:
        raise ValueError("text must be non-empty")
    if position not in TEXT_POSITIONS:
        raise ValueError(
            f"unknown position: {position!r} (choose from {', '.join(TEXT_POSITIONS)})"
        )
    if isinstance(font_size, bool) or not isinstance(font_size, int) or font_size <= 0:
        raise ValueError("font_size must be positive")
    if not str(font_color).strip():
        raise ValueError("font_color must be non-empty")
    if not str(box_color).strip():
        raise ValueError("box_color must be non-empty")
    if not str(border_color).strip():
        raise ValueError("border_color must be non-empty")
    if isinstance(box_border, bool) or not isinstance(box_border, int) or box_border < 0:
        raise ValueError("box_border must be non-negative")
    if isinstance(border_width, bool) or not isinstance(border_width, int) or border_width < 0:
        raise ValueError("border_width must be non-negative")

    margin = TEXT_MARGIN
    pos_x, pos_y = {
        "center": ("(w-text_w)/2", "(h-text_h)/2"),
        "top": ("(w-text_w)/2", str(margin)),
        "bottom": ("(w-text_w)/2", f"h-text_h-{margin}"),
        "top-left": (str(margin), str(margin)),
        "top-right": (f"w-text_w-{margin}", str(margin)),
        "bottom-left": (str(margin), f"h-text_h-{margin}"),
        "bottom-right": (f"w-text_w-{margin}", f"h-text_h-{margin}"),
    }[position]
    x_expr = pos_x if x is None else str(x)
    y_expr = pos_y if y is None else str(y)

    parts = [
        f"text={_escape_drawtext(text)}",
        "expansion=none",
        f"fontsize={font_size}",
        f"fontcolor={font_color}",
        f"x={x_expr}",
        f"y={y_expr}",
    ]
    if font is not None:
        if not Path(font).is_file():
            raise ValueError(f"font not found: {font}")
        parts.append(f"fontfile={quote_filter_path(font)}")
    if box:
        parts += ["box=1", f"boxcolor={box_color}", f"boxborderw={box_border}"]
    if border_width > 0:
        parts += [f"borderw={border_width}", f"bordercolor={border_color}"]

    if start is not None:
        start = _check_time(start, "start")
        if start < 0:
            raise ValueError("start must be non-negative")
    if end is not None:
        end = _check_time(end, "end")
        if end <= 0:
            raise ValueError("end must be positive")
    if start is not None and end is not None and end <= start:
        raise ValueError("end must be greater than start")
    if start is not None and end is not None:
        parts.append(f"enable='between(t,{start:.6f},{end:.6f})'")
    elif start is not None:
        parts.append(f"enable='gte(t,{start:.6f})'")
    elif end is not None:
        parts.append(f"enable='lte(t,{end:.6f})'")

    return "drawtext=" + ":".join(parts)


def text(
    src: Path | str,
    out: Path | str,
    *,
    text: str,
    position: str = "center",
    x: int | str | None = None,
    y: int | str | None = None,
    font_size: int = 48,
    font_color: str = "white",
    box: bool = False,
    box_color: str = "black@0.5",
    box_border: int = 10,
    border_width: int = 0,
    border_color: str = "black",
    start: float | None = None,
    end: float | None = None,
    font: str | Path | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Burn a text overlay into a clip, preserving its audio."""
    vf = build_drawtext_filter(
        text,
        position=position,
        x=x,
        y=y,
        font_size=font_size,
        font_color=font_color,
        box=box,
        box_color=box_color,
        box_border=box_border,
        border_width=border_width,
        border_color=border_color,
        start=start,
        end=end,
        font=font,
    )
    target = Path(out)
    args = [
        "-i",
        str(src),
        "-vf",
        vf,
        *default_encode_args(target),
        str(target),
    ]
    return render_media(
        args,
        target,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "text": text,
            "position": position,
            "font_size": font_size,
            "start": start,
            "end": end,
        },
    )


def title_card(
    out: Path | str,
    *,
    text: str,
    width: int = 1280,
    height: int = 720,
    duration: float = 3.0,
    background: str = "black",
    font_size: int = 64,
    font_color: str = "white",
    fps: float = 30.0,
    position: str = "center",
    box: bool = False,
    box_color: str = "black@0.4",
    border_width: int = 0,
    border_color: str = "black",
    font: str | Path | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Render a silent solid-background text title card."""
    for name, value in (("width", width), ("height", height)):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{name} must be positive")
    if isinstance(fps, bool) or not isinstance(fps, (int, float)) or not math.isfinite(float(fps)):
        raise ValueError("fps must be a positive number")
    if float(fps) <= 0:
        raise ValueError("fps must be positive")
    if (
        isinstance(duration, bool)
        or not isinstance(duration, (int, float))
        or not math.isfinite(float(duration))
        or float(duration) <= 0
    ):
        raise ValueError("duration must be positive")
    if not str(background).strip():
        raise ValueError("background must be non-empty")
    vf = build_drawtext_filter(
        text,
        position=position,
        font_size=font_size,
        font_color=font_color,
        box=box,
        box_color=box_color,
        border_width=border_width,
        border_color=border_color,
        font=font,
    )
    target = Path(out)
    source = f"color=c={background}:s={width}x{height}:r={float(fps):.6f}:d={float(duration):.6f}"
    args = [
        "-f",
        "lavfi",
        "-i",
        source,
        "-vf",
        vf,
        "-an",
        *default_encode_args(target, audio=False),
        str(target),
    ]
    return render_media(
        args,
        target,
        sources=None,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "text": text,
            "width": width,
            "height": height,
            "duration": float(duration),
            "background": background,
            "font_size": font_size,
            "fps": float(fps),
            "position": position,
        },
    )

"""FFmpeg implementations for overlay, watermark, stack, transition, text and title cards."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

from .arguments import default_encode_args
from .filters import escape_filter_text, quote_filter_path
from .probe import probe
from .render import RenderResult, render_media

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


STACK_LAYOUTS = ("hstack", "vstack", "grid")


def stack(
    clips: Sequence[Path | str],
    out: Path | str,
    *,
    layout: str = "hstack",
    columns: int = 2,
    cell_width: int | None = None,
    cell_height: int | None = None,
    background: str = "black",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Join at least two clips with hstack, vstack or a grid; audio is dropped."""
    if len(clips) < 2:
        raise ValueError("stack needs at least two clips")
    if layout not in STACK_LAYOUTS:
        raise ValueError(f"layout must be one of: {', '.join(STACK_LAYOUTS)}")
    if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
        raise ValueError("columns must be at least 1")
    if not str(background).strip():
        raise ValueError("background must be non-empty")
    sources = [Path(item) for item in clips]
    for source in sources:
        if not source.exists():
            raise FileNotFoundError(f"media not found: {source}")

    info = probe(sources[0])
    if cell_width is None:
        if info.width is None:
            raise ValueError("first clip has no video stream; pass cell_width")
        cell_width = info.width
    if cell_height is None:
        if info.height is None:
            raise ValueError("first clip has no video stream; pass cell_height")
        cell_height = info.height
    if isinstance(cell_width, bool) or not isinstance(cell_width, int) or cell_width <= 0:
        raise ValueError("cell_width must be positive")
    if isinstance(cell_height, bool) or not isinstance(cell_height, int) or cell_height <= 0:
        raise ValueError("cell_height must be positive")

    chains = []
    for index in range(len(sources)):
        norm = (
            f"scale={cell_width}:{cell_height}:force_original_aspect_ratio=decrease,"
            f"pad={cell_width}:{cell_height}:(ow-iw)/2:(oh-ih)/2:color={background},setsar=1"
        )
        chains.append(f"[{index}:v]{norm}[v{index}]")
    labels = "".join(f"[v{index}]" for index in range(len(sources)))
    rows = max(1, math.ceil(len(sources) / columns))
    if layout == "hstack":
        chains.append(f"{labels}hstack=inputs={len(sources)}[v]")
    elif layout == "vstack":
        chains.append(f"{labels}vstack=inputs={len(sources)}[v]")
    else:
        positions = []
        for index in range(len(sources)):
            row, col = divmod(index, columns)
            positions.append(f"{col * cell_width}_{row * cell_height}")
        layout_expr = "|".join(positions)
        chains.append(f"{labels}xstack=inputs={len(sources)}:layout={layout_expr}[v]")

    target = Path(out)
    args: list[str] = []
    for source in sources:
        args += ["-i", str(source)]
    args += [
        "-filter_complex",
        ";".join(chains),
        "-map",
        "[v]",
        "-an",
        *default_encode_args(target, audio=False),
        str(target),
    ]
    return render_media(
        args,
        target,
        sources=sources,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "layout": layout,
            "columns": columns,
            "rows": rows,
            "cell_width": cell_width,
            "cell_height": cell_height,
            "background": background,
            "inputs": [str(item) for item in sources],
        },
    )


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


TRANSITIONS: frozenset[str] = frozenset(
    {
        "fade",
        "fadeblack",
        "fadewhite",
        "dissolve",
        "wipeleft",
        "wiperight",
        "wipeup",
        "wipedown",
        "slideleft",
        "slideright",
        "slideup",
        "slidedown",
        "smoothleft",
        "smoothright",
        "smoothup",
        "smoothdown",
        "circleopen",
        "circleclose",
        "circlecrop",
        "rectcrop",
        "radial",
        "distance",
        "pixelize",
        "diagtl",
        "diagtr",
        "diagbl",
        "diagbr",
        "hlslice",
        "hrslice",
        "vuslice",
        "vdslice",
        "hblur",
        "wipetl",
        "wipetr",
        "wipebl",
        "wipebr",
        "squeezeh",
        "squeezev",
    }
)

_TOLERANCE = 0.05


def transition(
    clip_a: Path | str,
    clip_b: Path | str,
    out: Path | str,
    *,
    type: str = "fade",
    duration: float = 1.0,
    offset: float | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Join two clips with an xfade transition.

    Audio is cross-faded with ``acrossfade`` only when both clips contain audio;
    otherwise the output has no audio stream.
    """
    if type not in TRANSITIONS:
        raise ValueError(
            f"unknown transition: {type!r} (choose from {', '.join(sorted(TRANSITIONS))})"
        )
    if isinstance(duration, bool) or not math.isfinite(float(duration)) or float(duration) <= 0:
        raise ValueError("duration must be positive")
    duration = float(duration)
    source_a = Path(clip_a)
    source_b = Path(clip_b)
    info_a = probe(source_a)
    info_b = probe(source_b)
    if info_a.width is None or info_a.height is None:
        raise ValueError("first clip has no video stream")
    width, height = info_a.width, info_a.height
    fps = info_a.fps or 30.0
    dur_a = info_a.duration
    dur_b = info_b.duration
    if offset is None:
        offset = max(0.0, dur_a - duration)
    elif isinstance(offset, bool) or not math.isfinite(float(offset)):
        raise ValueError("offset must be a finite number")
    offset = float(offset)
    if offset < 0:
        raise ValueError("offset must be non-negative")
    if offset + duration > dur_a + _TOLERANCE:
        raise ValueError("offset + duration cannot exceed the first clip duration")
    if duration > dur_b + _TOLERANCE:
        raise ValueError("duration cannot exceed the second clip duration")

    both_audio = info_a.has_audio and info_b.has_audio
    norm = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"fps={fps:.6f},format=yuv420p,settb=AVTB"
    )
    graph = (
        f"[0:v]{norm}[a];[1:v]{norm}[b];"
        f"[a][b]xfade=transition={type}:duration={duration:.6f}:offset={offset:.6f}[v]"
    )
    if both_audio:
        graph += f";[0:a][1:a]acrossfade=d={duration:.6f}[aout]"

    target = Path(out)
    args: list[str] = [
        "-i",
        str(source_a),
        "-i",
        str(source_b),
        "-filter_complex",
        graph,
        "-map",
        "[v]",
    ]
    if both_audio:
        args += ["-map", "[aout]"]
    else:
        args += ["-an"]
    args += [*default_encode_args(target, audio=both_audio), str(target)]
    return render_media(
        args,
        target,
        sources=[source_a, source_b],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "type": type,
            "duration": duration,
            "offset": offset,
            "audio": both_audio,
            "inputs": [str(source_a), str(source_b)],
        },
    )

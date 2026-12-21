"""Stacking clips into horizontal, vertical or grid layouts."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

from ...core.ffmpeg import probe
from ...core.render import RenderResult, default_encode_args, render_media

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

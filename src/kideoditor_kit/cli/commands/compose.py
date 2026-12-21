"""`kd compose` commands: overlays, watermarks, stacks, transitions and text."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command, time_value
from ..options import (
    DryRunOption,
    ForceOption,
    JsonFlag,
    OutputFormat,
    OutputOption,
    TimeDurationOption,
    TimeEndOption,
    TimeStartOption,
)
from ..output import CommandResult

compose_app = typer.Typer(
    no_args_is_help=True,
    help="Compositing: overlay, watermark, stack, transitions and text/title cards.",
)


def overlay_impl(
    base: Path,
    out: Path,
    overlay: Path,
    *,
    x: int = 0,
    y: int = 0,
    scale_width: int | None = None,
    opacity: float = 1.0,
    start: str | None = None,
    end: str | None = None,
    key_color: str | None = None,
    key_similarity: float = 0.1,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import overlay as compose_overlay

    result = compose_overlay(
        base,
        out,
        overlay,
        x=x,
        y=y,
        scale_width=scale_width,
        opacity=opacity,
        start=time_value(start),
        end=time_value(end),
        key_color=key_color,
        key_similarity=key_similarity,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=base)


@compose_app.command("overlay")
def compose_overlay_cmd(
    base: Annotated[Path, typer.Argument(help="Base video.")],
    overlay: Annotated[Path, typer.Argument(help="Overlay video or image.")],
    out: OutputOption,
    x: Annotated[int, typer.Option("--x", help="Overlay X offset in pixels.")] = 0,
    y: Annotated[int, typer.Option("--y", help="Overlay Y offset in pixels.")] = 0,
    scale_width: Annotated[
        int | None, typer.Option("--scale-width", help="Scale overlay width (px).")
    ] = None,
    opacity: Annotated[float, typer.Option("--opacity", help="Overlay opacity 0..1.")] = 1.0,
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    key_color: Annotated[
        str | None, typer.Option("--key-color", help="Chroma-key color to remove.")
    ] = None,
    key_similarity: Annotated[
        float, typer.Option("--key-similarity", help="Chroma-key similarity 0..1.")
    ] = 0.1,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Overlay a video or image onto a base clip."""
    run_command(
        "compose overlay",
        lambda: overlay_impl(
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
        ),
        fmt=fmt,
        as_json=as_json,
    )


def watermark_impl(
    src: Path,
    out: Path,
    image: Path,
    *,
    position: str = "bottom-right",
    margin: int = 20,
    width: int | None = None,
    opacity: float = 1.0,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import watermark

    result = watermark(
        src,
        out,
        image,
        position=position,
        margin=margin,
        width=width,
        opacity=opacity,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@compose_app.command("watermark")
def compose_watermark(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    image: Annotated[Path, typer.Argument(help="Logo/watermark image.")],
    out: OutputOption,
    position: Annotated[
        str,
        typer.Option("--position", help="top-left, top-right, bottom-left, bottom-right, center."),
    ] = "bottom-right",
    margin: Annotated[int, typer.Option("--margin", help="Edge margin in pixels.")] = 20,
    width: Annotated[int | None, typer.Option("--width", "-w", min=1)] = None,
    opacity: Annotated[float, typer.Option("--opacity", help="Watermark opacity 0..1.")] = 1.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Overlay a logo/watermark image at a corner or center position."""
    run_command(
        "compose watermark",
        lambda: watermark_impl(
            src,
            out,
            image,
            position=position,
            margin=margin,
            width=width,
            opacity=opacity,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def stack_impl(
    clips: list[Path],
    out: Path,
    *,
    layout: str = "hstack",
    columns: int = 2,
    cell_width: int | None = None,
    cell_height: int | None = None,
    background: str = "black",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import stack

    result = stack(
        clips,
        out,
        layout=layout,
        columns=columns,
        cell_width=cell_width,
        cell_height=cell_height,
        background=background,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=clips[0] if clips else None)


@compose_app.command("stack")
def compose_stack(
    clips: Annotated[list[Path], typer.Argument(help="Clips to stack (at least two).")],
    out: OutputOption,
    layout: Annotated[str, typer.Option("--layout", help="hstack, vstack or grid.")] = "hstack",
    columns: Annotated[int, typer.Option("--columns", min=1, help="Grid columns.")] = 2,
    cell_width: Annotated[int | None, typer.Option("--cell-width", min=1)] = None,
    cell_height: Annotated[int | None, typer.Option("--cell-height", min=1)] = None,
    background: Annotated[str, typer.Option("--background", help="Pad color.")] = "black",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Join clips with hstack, vstack or a grid layout (audio dropped)."""
    run_command(
        "compose stack",
        lambda: stack_impl(
            clips,
            out,
            layout=layout,
            columns=columns,
            cell_width=cell_width,
            cell_height=cell_height,
            background=background,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def transition_impl(
    clip_a: Path,
    clip_b: Path,
    out: Path,
    *,
    type: str = "fade",
    duration: str | float | None = None,
    offset: str | float | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import transition

    result = transition(
        clip_a,
        clip_b,
        out,
        type=type,
        duration=time_value(duration, 1.0) or 1.0,
        offset=time_value(offset),
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=clip_a)


@compose_app.command("transition")
def compose_transition(
    clip_a: Annotated[Path, typer.Argument(help="First clip.")],
    clip_b: Annotated[Path, typer.Argument(help="Second clip.")],
    out: OutputOption,
    type: Annotated[str, typer.Option("--type", help="xfade transition name.")] = "fade",
    duration: TimeDurationOption = None,
    offset: Annotated[
        str | None, typer.Option("--offset", help="Transition start offset in seconds or HH:MM:SS.")
    ] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Join two clips with an xfade transition."""
    run_command(
        "compose transition",
        lambda: transition_impl(
            clip_a,
            clip_b,
            out,
            type=type,
            duration=duration,
            offset=offset,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def text_impl(
    src: Path,
    out: Path,
    *,
    text: str,
    position: str = "center",
    x: str | None = None,
    y: str | None = None,
    font_size: int = 48,
    font_color: str = "white",
    box: bool = False,
    box_color: str = "black@0.5",
    box_border: int = 10,
    border_width: int = 0,
    border_color: str = "black",
    start: str | None = None,
    end: str | None = None,
    font: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import text as draw_text

    result = draw_text(
        src,
        out,
        text=text,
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
        start=time_value(start),
        end=time_value(end),
        font=font,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@compose_app.command("text")
def compose_text(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    text: Annotated[str, typer.Option("--text", help="Text to draw.")],
    position: Annotated[str, typer.Option("--position", help="Text anchor position.")] = "center",
    x: Annotated[str | None, typer.Option("--x", help="X expression (overrides position).")] = None,
    y: Annotated[str | None, typer.Option("--y", help="Y expression (overrides position).")] = None,
    font_size: Annotated[int, typer.Option("--font-size", min=1)] = 48,
    font_color: Annotated[str, typer.Option("--font-color")] = "white",
    box: Annotated[bool, typer.Option("--box/--no-box", help="Draw a background box.")] = False,
    box_color: Annotated[str, typer.Option("--box-color")] = "black@0.5",
    box_border: Annotated[int, typer.Option("--box-border", min=0)] = 10,
    border_width: Annotated[int, typer.Option("--border-width", min=0)] = 0,
    border_color: Annotated[str, typer.Option("--border-color")] = "black",
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    font: Annotated[str | None, typer.Option("--font", help="Path to a font file.")] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Burn a text overlay into a clip."""
    run_command(
        "compose text",
        lambda: text_impl(
            src,
            out,
            text=text,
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
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def title_card_impl(
    out: Path,
    *,
    text: str,
    width: int = 1280,
    height: int = 720,
    duration: str | float | None = None,
    background: str = "black",
    font_size: int = 64,
    font_color: str = "white",
    fps: float = 30.0,
    position: str = "center",
    font: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.compose import title_card

    result = title_card(
        out,
        text=text,
        width=width,
        height=height,
        duration=time_value(duration, 3.0) or 3.0,
        background=background,
        font_size=font_size,
        font_color=font_color,
        fps=fps,
        position=position,
        font=font,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result)


@compose_app.command("title-card")
def compose_title_card(
    out: OutputOption,
    text: Annotated[str, typer.Option("--text", help="Title text.")],
    width: Annotated[int, typer.Option("--width", "-w", min=1)] = 1280,
    height: Annotated[int, typer.Option("--height", "-h", min=1)] = 720,
    duration: TimeDurationOption = None,
    background: Annotated[str, typer.Option("--background", help="Background color.")] = "black",
    font_size: Annotated[int, typer.Option("--font-size", min=1)] = 64,
    font_color: Annotated[str, typer.Option("--font-color")] = "white",
    fps: Annotated[float, typer.Option("--fps", min=0.1)] = 30.0,
    position: Annotated[str, typer.Option("--position", help="Text anchor position.")] = "center",
    font: Annotated[str | None, typer.Option("--font", help="Path to a font file.")] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Render a silent solid-background title card."""
    run_command(
        "compose title-card",
        lambda: title_card_impl(
            out,
            text=text,
            width=width,
            height=height,
            duration=duration,
            background=background,
            font_size=font_size,
            font_color=font_color,
            fps=fps,
            position=position,
            font=font,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )

"""`kd edit` commands: trimming, transforms, playback, frames, GIFs and stills."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command, time_value
from ..errors import CLIError, ExitCode, parse_csv
from ..options import (
    DryRunOption,
    ForceOption,
    FpsOption,
    JsonFlag,
    OutputDir,
    OutputFormat,
    OutputOption,
    TimeAtOption,
    TimeDurationOption,
    TimeEndOption,
    TimeStartOption,
)
from ..output import CommandResult

edit_app = typer.Typer(
    no_args_is_help=True,
    help="Editing: trim, split, concat, crop, resize, rotate, flip, speed, fade, loop, frames.",
)


def trim_impl(
    src: Path,
    out: Path,
    *,
    start: str | None = None,
    end: str | None = None,
    duration: str | None = None,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import trim

    result = trim(
        src,
        out,
        start=time_value(start, 0.0) or 0.0,
        end=time_value(end),
        duration=time_value(duration),
        copy=copy,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("trim")
def edit_trim(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    duration: TimeDurationOption = None,
    copy: Annotated[bool, typer.Option("--copy", help="Stream copy (keyframe aligned).")] = False,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Cut a segment from a video."""
    run_command(
        "edit trim",
        lambda: trim_impl(
            src,
            out,
            start=start,
            end=end,
            duration=duration,
            copy=copy,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def crop_impl(
    src: Path,
    out: Path,
    *,
    width: int,
    height: int,
    x: int = 0,
    y: int = 0,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import crop

    result = crop(src, out, width=width, height=height, x=x, y=y, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("crop")
def edit_crop(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    width: Annotated[int, typer.Option("--width", "-w", min=1)],
    height: Annotated[int, typer.Option("--height", "-h", min=1)],
    x: Annotated[int, typer.Option("--x", min=0)] = 0,
    y: Annotated[int, typer.Option("--y", min=0)] = 0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Crop a rectangle from a video."""
    run_command(
        "edit crop",
        lambda: crop_impl(
            src, out, width=width, height=height, x=x, y=y, dry_run=dry_run, force=force
        ),
        fmt=fmt,
        as_json=as_json,
    )


def resize_impl(
    src: Path,
    out: Path,
    *,
    width: int | None = None,
    height: int | None = None,
    mode: str = "fit",
    background: str = "black",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import resize

    result = resize(
        src,
        out,
        width=width,
        height=height,
        mode=mode,
        background=background,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("resize")
def edit_resize(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    width: Annotated[int | None, typer.Option("--width", "-w", min=1)] = None,
    height: Annotated[int | None, typer.Option("--height", "-h", min=1)] = None,
    mode: Annotated[str, typer.Option("--mode", help="fit, cover or stretch.")] = "fit",
    background: Annotated[
        str, typer.Option("--background", help="Pad color for fit mode.")
    ] = "black",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Scale a video (fit with padding, cover crop, or stretch)."""
    run_command(
        "edit resize",
        lambda: resize_impl(
            src,
            out,
            width=width,
            height=height,
            mode=mode,
            background=background,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def rotate_impl(
    src: Path,
    out: Path,
    *,
    degrees: float = 90.0,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import rotate

    result = rotate(src, out, degrees=degrees, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("rotate")
def edit_rotate(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    degrees: Annotated[
        float, typer.Option("--degrees", help="Rotation clockwise in degrees.")
    ] = 90.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Rotate a video."""
    run_command(
        "edit rotate",
        lambda: rotate_impl(src, out, degrees=degrees, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def flip_impl(
    src: Path,
    out: Path,
    *,
    axis: str = "horizontal",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import flip

    if axis == "horizontal":
        horizontal, vertical = True, False
    elif axis == "vertical":
        horizontal, vertical = False, True
    elif axis in {"both", "hv"}:
        horizontal, vertical = True, True
    else:
        raise CLIError("axis must be horizontal, vertical or both", ExitCode.USAGE)
    result = flip(
        src,
        out,
        horizontal=horizontal,
        vertical=vertical,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("flip")
def edit_flip(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    axis: Annotated[
        str, typer.Option("--axis", help="horizontal, vertical or both.")
    ] = "horizontal",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Mirror a video horizontally/vertically."""
    run_command(
        "edit flip",
        lambda: flip_impl(src, out, axis=axis, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def speed_impl(
    src: Path,
    out: Path,
    *,
    factor: float,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import speed

    result = speed(src, out, factor=factor, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("speed")
def edit_speed(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    factor: Annotated[float, typer.Option("--factor", help="Speed multiplier (>1 faster).")],
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Speed up or slow down a video (pitch-preserving audio)."""
    run_command(
        "edit speed",
        lambda: speed_impl(src, out, factor=factor, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def fade_impl(
    src: Path,
    out: Path,
    *,
    fade_in: str | None = None,
    fade_out: str | None = None,
    color: str = "black",
    audio: bool = True,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import fade

    result = fade(
        src,
        out,
        fade_in=time_value(fade_in, 0.0) or 0.0,
        fade_out=time_value(fade_out, 0.0) or 0.0,
        color=color,
        audio=audio,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("fade")
def edit_fade(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    fade_in: Annotated[str | None, typer.Option("--fade-in", help="Fade-in duration.")] = None,
    fade_out: Annotated[str | None, typer.Option("--fade-out", help="Fade-out duration.")] = None,
    color: Annotated[str, typer.Option("--color", help="Fade color.")] = "black",
    audio: Annotated[bool, typer.Option("--audio/--no-audio", help="Fade audio too.")] = True,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Fade video/audio in from and out to a color."""
    run_command(
        "edit fade",
        lambda: fade_impl(
            src,
            out,
            fade_in=fade_in,
            fade_out=fade_out,
            color=color,
            audio=audio,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def loop_impl(
    src: Path,
    out: Path,
    *,
    times: int = 2,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import loop

    result = loop(src, out, times=times, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("loop")
def edit_loop(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    times: Annotated[int, typer.Option("--times", min=1, help="Total number of plays.")] = 2,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Repeat a clip N times."""
    run_command(
        "edit loop",
        lambda: loop_impl(src, out, times=times, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def reverse_impl(
    src: Path,
    out: Path,
    *,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import reverse

    result = reverse(src, out, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("reverse")
def edit_reverse(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Play a clip backwards."""
    run_command(
        "edit reverse",
        lambda: reverse_impl(src, out, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def fps_impl(
    src: Path,
    out: Path,
    *,
    fps: float,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import fps as fps_op

    result = fps_op(src, out, fps=fps, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("fps")
def edit_fps(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    fps: Annotated[float, typer.Option("--fps", min=0.1, help="Target frame rate.")],
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Resample a video's frame rate."""
    run_command(
        "edit fps",
        lambda: fps_impl(src, out, fps=fps, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def split_impl(
    src: Path,
    out_dir: Path,
    *,
    at: str,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import split

    times = [float(part) for part in parse_csv(at)]
    if not times:
        raise CLIError("provide split times via --at", ExitCode.USAGE)
    results = split(src, out_dir, at=times, copy=copy, dry_run=dry_run, force=force)
    parts = [render_command_result(item, source=src).data for item in results]
    if dry_run:
        human = [
            f"dry-run part {index}: {result.output}"
            for index, result in enumerate(results, start=1)
        ]
    else:
        human = [f"Wrote {item.output}" for item in results]
    return CommandResult(
        data={"source": str(src), "out_dir": str(out_dir), "dry_run": dry_run, "parts": parts},
        human=human,
        artifacts=[str(item.output) for item in results if not dry_run and item.output],
    )


@edit_app.command("split")
def edit_split(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out_dir: OutputDir,
    at: Annotated[
        str, typer.Option("--at", help="Comma-separated split times (seconds/HH:MM:SS).")
    ],
    copy: Annotated[bool, typer.Option("--copy", help="Stream copy (keyframe aligned).")] = False,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Split a clip at absolute timestamps."""
    run_command(
        "edit split",
        lambda: split_impl(src, out_dir, at=at, copy=copy, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def concat_impl(
    srcs: list[Path],
    out: Path,
    *,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import concat

    result = concat(srcs, out, copy=copy, dry_run=dry_run, force=force)
    return render_command_result(result, source=srcs[0] if srcs else None)


@edit_app.command("concat")
def edit_concat(
    srcs: Annotated[list[Path], typer.Argument(help="Input clips in order.")],
    out: OutputOption,
    copy: Annotated[bool, typer.Option("--copy", help="Stream copy without re-encoding.")] = False,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Join clips in order."""
    run_command(
        "edit concat",
        lambda: concat_impl(srcs, out, copy=copy, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def remux_impl(
    src: Path,
    out: Path,
    *,
    copy: bool = True,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import remux

    result = remux(src, out, copy=copy, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("remux")
def edit_remux(
    src: Annotated[Path, typer.Argument(help="Input media.")],
    out: OutputOption,
    copy: Annotated[
        bool, typer.Option("--copy/--no-copy", help="Stream copy or re-encode.")
    ] = True,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Change container (stream copy by default)."""
    run_command(
        "edit remux",
        lambda: remux_impl(src, out, copy=copy, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def strip_metadata_impl(
    src: Path,
    out: Path,
    *,
    copy: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import strip_metadata

    result = strip_metadata(src, out, copy=copy, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@edit_app.command("strip-metadata")
def edit_strip_metadata(
    src: Annotated[Path, typer.Argument(help="Input media.")],
    out: OutputOption,
    copy: Annotated[bool, typer.Option("--copy", help="Stream copy without re-encoding.")] = False,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Remove metadata and chapters."""
    run_command(
        "edit strip-metadata",
        lambda: strip_metadata_impl(src, out, copy=copy, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def extract_frames_impl(
    src: Path,
    out_dir: Path,
    *,
    fps: float | None = None,
    start: str | None = None,
    end: str | None = None,
    pattern: str = "frame_%06d.png",
    quality: int | None = None,
    dry_run: bool = False,
) -> CommandResult:
    from ...domains.edit import extract_frames

    result = extract_frames(
        src,
        out_dir,
        fps=fps,
        start=time_value(start),
        end=time_value(end),
        pattern=pattern,
        quality=quality,
        dry_run=dry_run,
    )
    return render_command_result(result, source=src)


@edit_app.command("extract-frames")
def edit_extract_frames(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out_dir: OutputDir,
    fps: FpsOption = None,
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    pattern: Annotated[
        str, typer.Option("--pattern", help="Output frame filename pattern.")
    ] = "frame_%06d.png",
    quality: Annotated[int | None, typer.Option("--quality", min=1, max=31)] = None,
    dry_run: DryRunOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Extract frames as images."""
    run_command(
        "edit extract-frames",
        lambda: extract_frames_impl(
            src,
            out_dir,
            fps=fps,
            start=start,
            end=end,
            pattern=pattern,
            quality=quality,
            dry_run=dry_run,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def thumbnail_impl(
    src: Path,
    out: Path,
    *,
    at: str | None = None,
    width: int | None = None,
    quality: int | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import thumbnail

    result = thumbnail(
        src,
        out,
        at=time_value(at, 0.0) or 0.0,
        width=width,
        quality=quality,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("thumbnail")
def edit_thumbnail(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    at: TimeAtOption = None,
    width: Annotated[int | None, typer.Option("--width", "-w", min=1)] = None,
    quality: Annotated[int | None, typer.Option("--quality", min=1, max=31)] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Export one still frame."""
    run_command(
        "edit thumbnail",
        lambda: thumbnail_impl(
            src, out, at=at, width=width, quality=quality, dry_run=dry_run, force=force
        ),
        fmt=fmt,
        as_json=as_json,
    )


def contact_sheet_impl(
    src: Path,
    out: Path,
    *,
    count: int = 12,
    columns: int = 4,
    width: int = 320,
    start: str | None = None,
    end: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import contact_sheet

    result = contact_sheet(
        src,
        out,
        count=count,
        columns=columns,
        width=width,
        start=time_value(start, 0.0) or 0.0,
        end=time_value(end),
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("contact-sheet")
def edit_contact_sheet(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    count: Annotated[int, typer.Option("--count", min=1, help="Number of thumbnails.")] = 12,
    columns: Annotated[int, typer.Option("--columns", min=1, help="Grid columns.")] = 4,
    width: Annotated[int, typer.Option("--width", "-w", min=1, help="Thumbnail width.")] = 320,
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Render a contact sheet grid of thumbnails."""
    run_command(
        "edit contact-sheet",
        lambda: contact_sheet_impl(
            src,
            out,
            count=count,
            columns=columns,
            width=width,
            start=start,
            end=end,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def gif_impl(
    src: Path,
    out: Path,
    *,
    start: str | None = None,
    end: str | None = None,
    duration: str | None = None,
    fps: float = 12.0,
    width: int = 480,
    dither: str = "bayer",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.edit import gif

    result = gif(
        src,
        out,
        start=time_value(start, 0.0) or 0.0,
        end=time_value(end),
        duration=time_value(duration),
        fps=fps,
        width=width,
        dither=dither,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@edit_app.command("gif")
def edit_gif(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    start: TimeStartOption = None,
    end: TimeEndOption = None,
    duration: TimeDurationOption = None,
    fps: Annotated[float, typer.Option("--fps", min=0.1)] = 12.0,
    width: Annotated[int, typer.Option("--width", "-w", min=1)] = 480,
    dither: Annotated[str, typer.Option("--dither")] = "bayer",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Export a segment as an animated GIF."""
    run_command(
        "edit gif",
        lambda: gif_impl(
            src,
            out,
            start=start,
            end=end,
            duration=duration,
            fps=fps,
            width=width,
            dither=dither,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )

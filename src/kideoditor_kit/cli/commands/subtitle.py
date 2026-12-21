"""`kd subtitle` commands: inspect, validate, retime, convert and burn-in."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command, time_value
from ..errors import ExitCode, require_path
from ..options import DryRunOption, ForceOption, JsonFlag, OutputFormat, OutputOption
from ..output import CommandResult

subtitle_app = typer.Typer(
    no_args_is_help=True,
    help="Subtitle parsing, validation, retiming, conversion and burn-in.",
)


def inspect_impl(path: Path) -> CommandResult:
    from ...domains.subtitles import detect_subtitle_format, load_subtitles

    require_path(path)
    text = path.read_text(encoding="utf-8-sig")
    cues = load_subtitles(path)
    data = {
        "path": str(path),
        "format": detect_subtitle_format(path, text),
        "count": len(cues),
        "cues": [cue.to_dict(index) for index, cue in enumerate(cues, start=1)],
    }
    human = [f"{path}: {data['format']} ({data['count']} cues)"]
    for index, cue in enumerate(cues[:5], start=1):
        human.append(f"  {index}. {cue.start:.3f} -> {cue.end:.3f}: {cue.text[:60]}")
    if len(cues) > 5:
        human.append(f"  ... {len(cues) - 5} more")
    return CommandResult(data=data, human=human)


@subtitle_app.command("inspect")
def subtitle_inspect(
    path: Annotated[Path, typer.Argument(help="Input .srt/.vtt file.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show subtitle format and cue summary."""
    run_command("subtitle inspect", lambda: inspect_impl(path), fmt=fmt, as_json=as_json)


def validate_impl(path: Path) -> CommandResult:
    from ...domains.subtitles import load_subtitles, validate_subtitles

    require_path(path)
    cues = load_subtitles(path)
    report = validate_subtitles(cues)
    issues = report["issues"]
    ok = bool(report["ok"])
    warnings = [str(issue["message"]) for issue in issues if issue["severity"] == "warning"]
    human = [f"{path}: {'OK' if ok else 'ISSUES'} ({report['count']} cues)"]
    human += [f"  [{issue['severity']}] {issue['code']}: {issue['message']}" for issue in issues]
    return CommandResult(
        data={"path": str(path), **report},
        human=human,
        warnings=warnings,
        status="ok" if ok else "failed",
        exit_code=0 if ok else int(ExitCode.VALIDATION),
    )


@subtitle_app.command("validate")
def subtitle_validate(
    path: Annotated[Path, typer.Argument(help="Input .srt/.vtt file.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Validate subtitle timing, overlaps and text."""
    run_command("subtitle validate", lambda: validate_impl(path), fmt=fmt, as_json=as_json)


def shift_impl(path: Path, out: Path, *, offset: str) -> CommandResult:
    from ...domains.subtitles import load_subtitles, save_subtitles, shift_subtitles

    require_path(path)
    seconds = time_value(offset, 0.0) or 0.0
    cues = shift_subtitles(load_subtitles(path), seconds)
    save_subtitles(cues, out)
    return CommandResult(
        data={"source": str(path), "out": str(out), "offset": seconds, "count": len(cues)},
        human=f"Wrote {out} ({len(cues)} cues, offset {seconds:+.3f}s)",
        artifacts=[str(out)],
    )


@subtitle_app.command("shift")
def subtitle_shift(
    path: Annotated[Path, typer.Argument(help="Input subtitle file.")],
    out: OutputOption,
    offset: Annotated[str, typer.Option("--offset", help="Shift in seconds or HH:MM:SS(.ms).")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Shift all cue times by an offset."""
    run_command(
        "subtitle shift", lambda: shift_impl(path, out, offset=offset), fmt=fmt, as_json=as_json
    )


def scale_impl(path: Path, out: Path, *, factor: float, origin: str | None = None) -> CommandResult:
    from ...domains.subtitles import load_subtitles, save_subtitles, scale_subtitles

    require_path(path)
    origin_seconds = time_value(origin, 0.0) or 0.0
    cues = scale_subtitles(load_subtitles(path), factor, origin=origin_seconds)
    save_subtitles(cues, out)
    return CommandResult(
        data={
            "source": str(path),
            "out": str(out),
            "factor": factor,
            "origin": origin_seconds,
            "count": len(cues),
        },
        human=f"Wrote {out} ({len(cues)} cues, factor {factor})",
        artifacts=[str(out)],
    )


@subtitle_app.command("scale")
def subtitle_scale(
    path: Annotated[Path, typer.Argument(help="Input subtitle file.")],
    out: OutputOption,
    factor: Annotated[float, typer.Option("--factor", help="Time scale factor (>1 stretches).")],
    origin: Annotated[
        str | None, typer.Option("--origin", help="Anchor time in seconds/HH:MM:SS.")
    ] = None,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Scale cue timings around an origin."""
    run_command(
        "subtitle scale",
        lambda: scale_impl(path, out, factor=factor, origin=origin),
        fmt=fmt,
        as_json=as_json,
    )


def convert_impl(path: Path, out: Path, *, container_format: str | None = None) -> CommandResult:
    from ...domains.subtitles import convert_subtitles, detect_subtitle_format, load_subtitles

    require_path(path)
    chosen = container_format
    if chosen is not None:
        chosen = chosen.lower()
        if chosen not in {"srt", "vtt"}:
            raise ValueError("format must be 'srt' or 'vtt'")
    source_cues = load_subtitles(path)
    convert_subtitles(path, out, fmt=chosen)
    target_format = chosen or detect_subtitle_format(out)
    return CommandResult(
        data={
            "source": str(path),
            "out": str(out),
            "format": target_format,
            "count": len(source_cues),
        },
        human=f"Wrote {out} ({target_format}, {len(source_cues)} cues)",
        artifacts=[str(out)],
    )


@subtitle_app.command("convert")
def subtitle_convert(
    path: Annotated[Path, typer.Argument(help="Input subtitle file.")],
    out: OutputOption,
    container_format: Annotated[
        str | None, typer.Option("--to", "--subtitle-format", help="Output format: srt or vtt.")
    ] = None,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Convert subtitles between SRT and VTT."""
    run_command(
        "subtitle convert",
        lambda: convert_impl(path, out, container_format=container_format),
        fmt=fmt,
        as_json=as_json,
    )


def burn_impl(
    video: Path,
    subtitles: Path,
    out: Path,
    *,
    style: str | None = None,
    fonts_dir: Path | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.subtitles import burn_subtitles

    require_path(video)
    require_path(subtitles)
    result = burn_subtitles(
        video,
        out,
        subtitles,
        force_style=style,
        fonts_dir=fonts_dir,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=video)


@subtitle_app.command("burn")
def subtitle_burn(
    video: Annotated[Path, typer.Argument(help="Input video.")],
    subtitles: Annotated[Path, typer.Argument(help="Subtitle .srt/.vtt file.")],
    out: OutputOption,
    style: Annotated[str | None, typer.Option("--style", help="libass force_style string.")] = None,
    fonts_dir: Annotated[Path | None, typer.Option("--fonts-dir", help="Fonts directory.")] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Burn subtitles into video frames."""
    run_command(
        "subtitle burn",
        lambda: burn_impl(
            video,
            subtitles,
            out,
            style=style,
            fonts_dir=fonts_dir,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )

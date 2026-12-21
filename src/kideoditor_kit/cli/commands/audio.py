"""`kd audio` commands: extraction, muting, replacement, loudness and normalization."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command
from ..errors import require_path
from ..options import DryRunOption, ForceOption, JsonFlag, OutputFormat, OutputOption
from ..output import CommandResult

audio_app = typer.Typer(
    no_args_is_help=True,
    help="Audio on video: extract, mute, replace, mix, loudness and normalize.",
)


def extract_impl(
    src: Path,
    out: Path,
    *,
    bitrate: str | None = None,
    sample_rate: int | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.audio import extract_audio

    require_path(src)
    result = extract_audio(
        src,
        out,
        bitrate=bitrate,
        sample_rate=sample_rate,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@audio_app.command("extract")
def audio_extract(
    src: Annotated[Path, typer.Argument(help="Input video/audio.")],
    out: OutputOption,
    bitrate: Annotated[
        str | None, typer.Option("--bitrate", help="Lossy audio bitrate e.g. 192k.")
    ] = None,
    sample_rate: Annotated[int | None, typer.Option("--sample-rate", min=1)] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Extract the audio track."""
    run_command(
        "audio extract",
        lambda: extract_impl(
            src, out, bitrate=bitrate, sample_rate=sample_rate, dry_run=dry_run, force=force
        ),
        fmt=fmt,
        as_json=as_json,
    )


def mute_impl(
    src: Path,
    out: Path,
    *,
    copy: bool = True,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.audio import mute

    require_path(src)
    result = mute(src, out, copy=copy, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@audio_app.command("mute")
def audio_mute(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    copy: Annotated[bool, typer.Option("--copy/--no-copy", help="Copy video stream.")] = True,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Remove all audio from a video."""
    run_command(
        "audio mute",
        lambda: mute_impl(src, out, copy=copy, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def replace_impl(
    video: Path,
    audio: Path,
    out: Path,
    *,
    mix: bool = False,
    shortest: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.audio import replace_audio

    require_path(video)
    require_path(audio)
    result = replace_audio(
        video,
        audio,
        out,
        mix=mix,
        shortest=shortest,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=video)


@audio_app.command("replace")
def audio_replace(
    video: Annotated[Path, typer.Argument(help="Input video.")],
    audio: Annotated[Path, typer.Argument(help="Replacement audio file.")],
    out: OutputOption,
    mix: Annotated[bool, typer.Option("--mix", help="Mix with existing video audio.")] = False,
    shortest: Annotated[bool, typer.Option("--shortest", help="Stop at shortest stream.")] = False,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Replace a video's audio (or mix with --mix)."""
    run_command(
        "audio replace",
        lambda: replace_impl(
            video,
            audio,
            out,
            mix=mix,
            shortest=shortest,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def loudness_impl(src: Path) -> CommandResult:
    from ...domains.analysis import measure_loudness

    require_path(src)
    data = measure_loudness(src)
    human = [
        (
            f"integrated: {data.get('integrated_lufs')} LUFS  "
            f"lra: {data.get('lra_lu')} LU  true_peak: {data.get('true_peak_dbfs')} dBFS"
        )
    ]
    return CommandResult(data=data, human=human)


@audio_app.command("loudness")
def audio_loudness(
    src: Annotated[Path, typer.Argument(help="Input media.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Measure EBU R128 integrated loudness, LRA and true peak."""
    run_command("audio loudness", lambda: loudness_impl(src), fmt=fmt, as_json=as_json)


def normalize_impl(
    src: Path,
    out: Path,
    *,
    target_lufs: float = -14.0,
    true_peak: float = -1.5,
    lra: float = 11.0,
    copy_video: bool = True,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.audio import normalize_loudness

    require_path(src)
    result = normalize_loudness(
        src,
        out,
        target_lufs=target_lufs,
        true_peak=true_peak,
        lra=lra,
        copy_video=copy_video,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@audio_app.command("normalize")
def audio_normalize(
    src: Annotated[Path, typer.Argument(help="Input video/audio.")],
    out: OutputOption,
    target_lufs: Annotated[
        float, typer.Option("--target-lufs", help="Target integrated LUFS.")
    ] = -14.0,
    true_peak: Annotated[float, typer.Option("--true-peak", help="True peak ceiling dB.")] = -1.5,
    lra: Annotated[float, typer.Option("--lra", help="Loudness range target LU.")] = 11.0,
    copy_video: Annotated[bool, typer.Option("--copy-video/--reencode-video")] = True,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Normalize audio loudness (single-pass loudnorm)."""
    run_command(
        "audio normalize",
        lambda: normalize_impl(
            src,
            out,
            target_lufs=target_lufs,
            true_peak=true_peak,
            lra=lra,
            copy_video=copy_video,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )

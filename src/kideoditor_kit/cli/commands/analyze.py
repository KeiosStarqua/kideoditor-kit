"""`kd analyze` commands: detection, loudness, comparison and quality checks."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Annotated, Any

import typer

from ..context import run_command
from ..errors import CLIError, ExitCode, require_path
from ..options import JsonFlag, OutputFormat
from ..output import CommandResult

analyze_app = typer.Typer(
    no_args_is_help=True,
    help="Scene, black, freeze, silence, loudness, SSIM/PSNR and quality checks.",
)


def _fmt_seconds(value: float | None) -> str:
    return f"{value:.3f}s" if value is not None else "?"


def _event_lines(prefix: str, events: list[dict[str, Any]], *, limit: int = 5) -> list[str]:
    lines: list[str] = []
    for event in events[:limit]:
        parts = [f"{_fmt_seconds(event.get('start'))}-{_fmt_seconds(event.get('end'))}"]
        if event.get("duration") is not None:
            parts.append(f"({event['duration']:.3f}s)")
        lines.append(f"  {prefix} {' '.join(parts)}")
    if len(events) > limit:
        lines.append(f"  ... {len(events) - limit} more")
    return lines


def scenes_impl(src: Path, *, threshold: float = 0.3) -> CommandResult:
    from ...domains.analysis import detect_scenes

    result = detect_scenes(src, threshold=threshold)
    human = [f"{result['path']}: {result['count']} scene(s) (threshold {threshold})"]
    for scene in result["scenes"][:5]:
        human.append(f"  scene {scene['index']}: {_fmt_seconds(scene['time'])}")
    if len(result["scenes"]) > 5:
        human.append(f"  ... {len(result['scenes']) - 5} more")
    return CommandResult(data=result, human=human)


def black_impl(
    src: Path,
    *,
    min_duration: float = 0.5,
    pixel_threshold: float = 0.1,
    picture_threshold: float = 0.98,
) -> CommandResult:
    from ...domains.analysis import detect_black

    result = detect_black(
        src,
        min_duration=min_duration,
        pixel_threshold=pixel_threshold,
        picture_threshold=picture_threshold,
    )
    human = [f"{result['path']}: {result['count']} black event(s)"]
    human += _event_lines("black", result["events"])
    return CommandResult(data=result, human=human)


def freeze_impl(src: Path, *, noise_db: float = -60.0, min_duration: float = 0.5) -> CommandResult:
    from ...domains.analysis import detect_freeze

    result = detect_freeze(src, noise_db=noise_db, min_duration=min_duration)
    human = [f"{result['path']}: {result['count']} freeze event(s)"]
    human += _event_lines("freeze", result["events"])
    return CommandResult(data=result, human=human)


def silence_impl(
    src: Path, *, threshold_db: float = -40.0, min_duration: float = 0.5
) -> CommandResult:
    from ...domains.analysis import detect_silence

    result = detect_silence(src, threshold_db=threshold_db, min_duration=min_duration)
    human = [f"{result['path']}: {result['count']} silence event(s)"]
    human += _event_lines("silence", result["events"])
    return CommandResult(data=result, human=human)


def loudness_impl(src: Path, *, timeout: float | None = None) -> CommandResult:
    from ...domains.analysis import measure_loudness

    result = measure_loudness(src, timeout=timeout)
    integrated = result.get("integrated_lufs")
    lra = result.get("lra_lu")
    peak = result.get("true_peak_dbfs")
    integrated_s = f"{integrated:.1f} LUFS" if integrated is not None else "n/a"
    lra_s = f"{lra:.1f} LU" if lra is not None else "n/a"
    peak_s = f"{peak:.1f} dBFS" if peak is not None else "n/a"
    human = [f"{result['path']}: integrated {integrated_s}, LRA {lra_s}, true peak {peak_s}"]
    return CommandResult(data=result, human=human)


def compare_impl(a: Path, b: Path, *, metric: str = "ssim") -> CommandResult:
    from ...domains.analysis import compare_media

    result = compare_media(a, b, metric=metric)
    score = result.get("score")
    if score is None:
        score_s = "n/a"
    elif isinstance(score, float) and math.isinf(score):
        score_s = "inf"
    else:
        score_s = f"{score:.4f}"
    human = [f"{result['a']} vs {result['b']} ({result['metric']}): {score_s}"]
    return CommandResult(data=result, human=human)


def check_impl(
    files: list[Path],
    *,
    min_width: int | None = 320,
    min_height: int | None = 240,
    require_audio: bool = False,
    min_duration: float | None = None,
    max_duration: float | None = None,
) -> CommandResult:
    from ...domains.analysis import check_media

    if not files:
        raise CLIError("provide at least one media file", ExitCode.USAGE)
    results: list[dict[str, Any]] = []
    human: list[str] = []
    warnings: list[str] = []
    for path in files:
        require_path(path)
        result = check_media(
            path,
            min_width=min_width,
            min_height=min_height,
            require_audio=require_audio,
            min_duration=min_duration,
            max_duration=max_duration,
        )
        results.append(result)
        codes = [issue["code"] for issue in result["issues"]]
        if result["ok"]:
            human.append(f"OK {path}")
        else:
            human.append(f"ISSUES {path}: {', '.join(codes)}")
        for issue in result["issues"]:
            if issue["severity"] == "warning":
                warnings.append(f"{path}: {issue['code']}: {issue['message']}")
    all_ok = all(item["ok"] for item in results)
    return CommandResult(
        data={"ok": all_ok, "files": results},
        human=human,
        warnings=warnings,
        status="ok" if all_ok else "failed",
        exit_code=0 if all_ok else int(ExitCode.VALIDATION),
    )


def _scenes_runner(src: Path, threshold: float) -> CommandResult:
    require_path(src)
    return scenes_impl(src, threshold=threshold)


def _black_runner(
    src: Path, min_duration: float, pixel_threshold: float, picture_threshold: float
) -> CommandResult:
    require_path(src)
    return black_impl(
        src,
        min_duration=min_duration,
        pixel_threshold=pixel_threshold,
        picture_threshold=picture_threshold,
    )


def _freeze_runner(src: Path, noise_db: float, min_duration: float) -> CommandResult:
    require_path(src)
    return freeze_impl(src, noise_db=noise_db, min_duration=min_duration)


def _silence_runner(src: Path, threshold_db: float, min_duration: float) -> CommandResult:
    require_path(src)
    return silence_impl(src, threshold_db=threshold_db, min_duration=min_duration)


def _loudness_runner(src: Path) -> CommandResult:
    require_path(src)
    return loudness_impl(src)


def _compare_runner(a: Path, b: Path, metric: str) -> CommandResult:
    require_path(a)
    require_path(b)
    return compare_impl(a, b, metric=metric)


@analyze_app.command("scenes")
def analyze_scenes(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    threshold: Annotated[
        float, typer.Option("--threshold", min=0.0, max=1.0, help="Scene change threshold.")
    ] = 0.3,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Detect scene changes in a video."""
    run_command(
        "analyze scenes",
        lambda: _scenes_runner(src, threshold),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("black")
def analyze_black(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    min_duration: Annotated[
        float, typer.Option("--min-duration", min=0.01, help="Minimum black duration in seconds.")
    ] = 0.5,
    pixel_threshold: Annotated[
        float, typer.Option("--pixel-threshold", min=0.0, max=1.0, help="Pixel darkness ratio.")
    ] = 0.1,
    picture_threshold: Annotated[
        float, typer.Option("--picture-threshold", min=0.0, max=1.0, help="Picture darkness ratio.")
    ] = 0.98,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Detect black frames/segments."""
    run_command(
        "analyze black",
        lambda: _black_runner(src, min_duration, pixel_threshold, picture_threshold),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("freeze")
def analyze_freeze(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    noise_db: Annotated[
        float, typer.Option("--noise-db", help="Noise tolerance in dB (<= 0).")
    ] = -60.0,
    min_duration: Annotated[
        float, typer.Option("--min-duration", min=0.01, help="Minimum freeze duration in seconds.")
    ] = 0.5,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Detect frozen (static) video segments."""
    run_command(
        "analyze freeze",
        lambda: _freeze_runner(src, noise_db, min_duration),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("silence")
def analyze_silence(
    src: Annotated[Path, typer.Argument(help="Input media.")],
    threshold_db: Annotated[
        float, typer.Option("--threshold-db", help="Silence threshold in dB.")
    ] = -40.0,
    min_duration: Annotated[
        float, typer.Option("--min-duration", min=0.01, help="Minimum silence duration in seconds.")
    ] = 0.5,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Detect silent audio segments."""
    run_command(
        "analyze silence",
        lambda: _silence_runner(src, threshold_db, min_duration),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("loudness")
def analyze_loudness(
    src: Annotated[Path, typer.Argument(help="Input media.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Measure integrated loudness, LRA and true peak."""
    run_command(
        "analyze loudness",
        lambda: _loudness_runner(src),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("compare")
def analyze_compare(
    a: Annotated[Path, typer.Argument(help="First video.")],
    b: Annotated[Path, typer.Argument(help="Second video.")],
    metric: Annotated[
        str, typer.Option("--metric", help="Comparison metric: ssim or psnr.")
    ] = "ssim",
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Compare two videos with SSIM or PSNR."""
    run_command(
        "analyze compare",
        lambda: _compare_runner(a, b, metric),
        fmt=fmt,
        as_json=as_json,
    )


@analyze_app.command("check")
def analyze_check(
    files: Annotated[list[Path], typer.Argument(help="Media file(s) to check.")],
    min_width: Annotated[
        int | None, typer.Option("--min-width", min=0, help="Minimum video width.")
    ] = 320,
    min_height: Annotated[
        int | None, typer.Option("--min-height", min=0, help="Minimum video height.")
    ] = 240,
    require_audio: Annotated[
        bool, typer.Option("--require-audio", help="Treat missing audio as an error.")
    ] = False,
    min_duration: Annotated[
        float | None, typer.Option("--min-duration", min=0.0, help="Minimum duration in seconds.")
    ] = None,
    max_duration: Annotated[
        float | None, typer.Option("--max-duration", min=0.0, help="Maximum duration in seconds.")
    ] = None,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Check media for stream, resolution, frame rate and duration issues."""
    run_command(
        "analyze check",
        lambda: check_impl(
            files,
            min_width=min_width,
            min_height=min_height,
            require_audio=require_audio,
            min_duration=min_duration,
            max_duration=max_duration,
        ),
        fmt=fmt,
        as_json=as_json,
    )

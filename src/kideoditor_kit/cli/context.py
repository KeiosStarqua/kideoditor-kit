"""Shared command runtime: error mapping, time parsing, config I/O and result wrapping."""

from __future__ import annotations

import json
import shlex
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

import typer

from .errors import CLIError, ExitCode, require_path
from .output import CommandResult, _stdout_is_tty, emit_result, fail, resolve_mode

if TYPE_CHECKING:
    from ..core.render import RenderResult


def run_command(
    command: str,
    impl: Callable[[], CommandResult],
    *,
    fmt: str | None = None,
    as_json: bool = False,
    legacy: bool = False,
) -> None:
    """Run a command implementation, map errors to exit codes and emit output."""
    try:
        mode = resolve_mode(fmt, as_json)
    except ValueError as exc:
        fallback = "json" if as_json or not _stdout_is_tty() else "text"
        fail(command, str(exc), ExitCode.USAGE, mode=fallback, legacy=legacy)
    try:
        result = impl()
    except CLIError as exc:
        fail(
            command,
            exc.message,
            exc.exit_code,
            mode=mode,
            legacy=legacy,
            details=exc.details,
            warnings=exc.warnings,
        )
    except Exception as exc:  # noqa: BLE001
        from ..core.ffmpeg import FFmpegError, FFmpegNotFoundError

        if isinstance(exc, FFmpegNotFoundError):
            fail(command, str(exc), ExitCode.DEPENDENCY, mode=mode, legacy=legacy)
        elif isinstance(exc, FFmpegError):
            fail(command, str(exc), ExitCode.ERROR, mode=mode, legacy=legacy)
        elif isinstance(exc, (FileNotFoundError, KeyError)):
            message = str(exc.args[0]) if isinstance(exc, KeyError) and exc.args else str(exc)
            fail(
                command,
                message or type(exc).__name__,
                ExitCode.NOT_FOUND,
                mode=mode,
                legacy=legacy,
            )
        elif isinstance(exc, (ImportError, ModuleNotFoundError)):
            fail(
                command, f"missing dependency: {exc}", ExitCode.DEPENDENCY, mode=mode, legacy=legacy
            )
        elif isinstance(exc, ValueError):
            fail(command, str(exc), ExitCode.USAGE, mode=mode, legacy=legacy)
        else:
            message = str(exc) or type(exc).__name__
            fail(command, message, ExitCode.ERROR, mode=mode, legacy=legacy)
    emit_result(command, result, mode=mode, legacy=legacy)
    if result.exit_code:
        raise typer.Exit(result.exit_code)


def time_value(value: Any, default: float | None = None) -> float | None:
    """Parse a CLI time option (seconds or HH:MM:SS) into seconds."""
    if value is None:
        return default
    from ..core.timebase import parse_time

    return parse_time(value)


def require_time(value: Any, name: str = "time") -> float:
    parsed = time_value(value)
    if parsed is None:
        raise CLIError(f"{name} is required", ExitCode.USAGE)
    return parsed


def render_command_result(
    result: RenderResult,
    *,
    source: Path | str | None = None,
    human: str | list[str] | None = None,
) -> CommandResult:
    """Build the standard CLI result for commands that write a media output or plan it."""
    data: dict[str, Any] = {
        "source": str(source) if source is not None else None,
        "out": str(result.output) if result.output is not None else None,
        "dry_run": result.dry_run,
        "command": result.command,
    }
    if result.info is not None:
        data.update(result.info.summary())
    data.update(result.extra)
    if human is None:
        if result.dry_run:
            human = [f"dry-run: {shlex.join(result.command)}"]
        elif result.output is not None:
            info = result.info
            if info is not None and info.has_video:
                human = (
                    f"Wrote {result.output} ({info.duration:.3f}s, "
                    f"{info.width}x{info.height}, {info.fps or 0:.2f} fps, "
                    f"{info.video_codec or 'unknown'})"
                )
            elif info is not None:
                human = (
                    f"Wrote {result.output} ({info.duration:.3f}s, {info.audio_codec or 'unknown'})"
                )
            else:
                human = f"Wrote {result.output}"
        else:
            human = "done"
    return CommandResult(
        data=data,
        human=human,
        artifacts=list(result.artifacts),
    )


def load_media(path: Path) -> Any:
    """Check existence and probe a media file, mapping failures to CLI errors."""
    from ..application.media import probe_media

    require_path(path)
    try:
        return probe_media(path)
    except Exception as exc:
        if isinstance(exc, (FileNotFoundError, ValueError)):
            raise
        raise CLIError(f"cannot probe {path}: {exc}", ExitCode.ERROR) from exc


def load_yaml_json(path: Path, *, error_code: int = ExitCode.VALIDATION) -> Any:
    """Read a YAML or JSON file, mapping parse failures to ``error_code``."""
    import yaml

    require_path(path)
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise CLIError(f"cannot parse {path}: {exc}", error_code) from exc


def write_json(path: Path, data: Any) -> Path:
    """Write JSON with parent directories, mapping I/O errors to CLI errors."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8"
        )
        return path
    except Exception as exc:
        raise CLIError(f"could not write {path}: {exc}", ExitCode.ERROR) from exc

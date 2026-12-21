"""`kd` application entry point and top-level commands."""

from __future__ import annotations

import importlib
import importlib.util
import shutil
import sys
from dataclasses import dataclass
from typing import Any

import typer
from typer.main import get_group as _get_typer_group

from .. import __version__
from .errors import ExitCode
from .options import JsonFlag, NoInputFlag, OutputFormat, QuietFlag, VerboseFlag


@dataclass(frozen=True)
class _LazyCommand:
    module: str
    attr: str
    help: str
    hidden: bool = False
    factory: bool = False


# Domains load on first dispatch so --help and light commands stay fast.
_LAZY_COMMANDS: dict[str, _LazyCommand] = {
    "media": _LazyCommand(
        ".commands.media", "media_app", "Media probing, stream inspection and summaries."
    ),
    "edit": _LazyCommand(
        ".commands.edit",
        "edit_app",
        "Editing: trim, split, concat, crop, resize, rotate, speed, fade, loop, frames.",
    ),
    "vfx": _LazyCommand(
        ".commands.vfx", "vfx_app", "VFX filters, looks, chains and motion effects."
    ),
    "compose": _LazyCommand(
        ".commands.compose",
        "compose_app",
        "Compositing: overlay, watermark, stack, transitions and text/title cards.",
    ),
    "audio": _LazyCommand(
        ".commands.audio",
        "audio_app",
        "Video/audio operations: extract, mute, replace, mix, loudness and normalize.",
    ),
    "subtitle": _LazyCommand(
        ".commands.subtitle",
        "subtitle_app",
        "Subtitle parsing, validation, retiming, conversion and burn-in.",
    ),
    "analyze": _LazyCommand(
        ".commands.analyze",
        "analyze_app",
        "Scene, black, freeze, silence, loudness, SSIM/PSNR and quality checks.",
    ),
    "export": _LazyCommand(
        ".commands.export", "export_app", "Preset-driven transcoding and delivery exports."
    ),
    "preset": _LazyCommand(
        ".commands.preset", "preset_app", "Bundled export, VFX and style presets."
    ),
    "timeline": _LazyCommand(
        ".commands.timeline",
        "timeline_app",
        "Timeline project validation, planning and rendering.",
    ),
    "pipeline": _LazyCommand(
        ".commands.pipeline",
        "pipeline_app",
        "Cached multi-step video processing pipelines.",
    ),
    "backend": _LazyCommand(
        ".commands.backend",
        "backend_app",
        "Inspect available media backends and capabilities.",
    ),
    "ffmpeg": _LazyCommand(
        ".commands.engines.ffmpeg",
        "ffmpeg_app",
        "Inspect the FFmpeg engine backend.",
    ),
}


def _load_lazy_app(name: str) -> Any:
    spec = _LAZY_COMMANDS[name]
    module = importlib.import_module(spec.module, __package__)
    target = getattr(module, spec.attr)
    return target(name) if spec.factory else target


class _LazyGroup(typer.core.TyperGroup):
    """Top-level Typer group that imports domain command modules on demand."""

    def list_commands(self, ctx: Any) -> list[str]:
        names = super().list_commands(ctx)
        names.extend(
            name
            for name, spec in _LAZY_COMMANDS.items()
            if not spec.hidden and name not in self.commands
        )
        return names

    def get_command(self, ctx: Any, cmd_name: str) -> Any:
        command = self.commands.get(cmd_name)
        if command is not None:
            return command
        spec = _LAZY_COMMANDS.get(cmd_name)
        if spec is None:
            return None
        command = _get_typer_group(_load_lazy_app(cmd_name))
        command.name = cmd_name
        command.hidden = spec.hidden
        self.commands[cmd_name] = command
        return command

    def format_commands(self, ctx: Any, formatter: Any) -> None:
        entries: list[tuple[str, Any]] = []
        for name in self.list_commands(ctx):
            command = self.commands.get(name)
            if command is not None:
                if command.hidden:
                    continue
                entries.append((name, command))
            else:
                entries.append((name, None))
        if not entries:
            return
        limit = formatter.width - 6 - max(len(name) for name, _ in entries)
        rows = [
            (
                name,
                command.get_short_help_str(limit)
                if command is not None
                else _LAZY_COMMANDS[name].help,
            )
            for name, command in entries
        ]
        with formatter.section("Commands"):
            formatter.write_dl(rows)


app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    cls=_LazyGroup,
    rich_markup_mode=None,
    help="kideoditor-kit — programmable video editing and VFX toolkit CLI.",
    epilog=(
        "Agents: commands emit a JSON envelope ({schema_version, command, status, data, "
        "warnings, artifacts}) when stdout is piped. Use --dry-run to plan without rendering."
    ),
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"kideoditor-kit {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        None, "--version", callback=_version_callback, is_eager=True, help="Show SDK version."
    ),
    verbose: VerboseFlag = False,
    quiet: QuietFlag = False,
    no_input: NoInputFlag = False,
) -> None:
    """kideoditor-kit — programmable video editing and VFX toolkit."""
    # Accepted globally for scripts/agents; no command currently prompts for input.
    del verbose, quiet, no_input, version


@app.command("version")
def version_command(
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show the SDK version (JSON envelope in machine mode)."""
    from .context import run_command
    from .output import CommandResult

    run_command(
        "version",
        lambda: CommandResult(
            data={"name": "kideoditor-kit", "version": __version__},
            human=f"kideoditor-kit {__version__}",
        ),
        fmt=fmt,
        as_json=as_json,
    )


def _check_module(name: str) -> bool:
    try:
        importlib.import_module(name)
        return True
    except Exception:  # noqa: BLE001
        return False


def _check_spec(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def doctor_impl() -> Any:
    from .output import CommandResult

    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, *, required: bool, detail: str) -> None:
        checks.append({"name": name, "ok": bool(ok), "required": required, "detail": detail})

    py_ok = sys.version_info >= (3, 12)
    add(
        "python>=3.12",
        py_ok,
        required=True,
        detail=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
    )
    for module in ("typer", "pydantic", "yaml", "rich"):
        add(f"python:{module}", _check_module(module), required=True, detail="importable")

    from ..core.ffmpeg import (
        ffmpeg_executable,
        ffmpeg_version,
        ffprobe_executable,
        has_filter,
    )

    for tool, resolver in (("ffmpeg", ffmpeg_executable), ("ffprobe", ffprobe_executable)):
        try:
            path = resolver()
        except Exception:  # noqa: BLE001
            path = None
        detail = path or "not found on PATH"
        if tool == "ffmpeg" and path:
            detail = f"{path} ({ffmpeg_version() or 'unknown version'})"
        add(f"tool:{tool}", bool(path), required=True, detail=detail)
    for filt in (
        "xfade",
        "drawtext",
        "subtitles",
        "zoompan",
        "palettegen",
        "chromakey",
        "ssim",
        "loudnorm",
    ):
        add(f"filter:{filt}", has_filter(filt), required=False, detail="ffmpeg filter")
    add(
        "optional:pillow",
        _check_spec("PIL"),
        required=False,
        detail="optional image helper extra",
    )

    required_ok = all(item["ok"] for item in checks if item["required"])
    warnings = [
        f"{item['name']}: {item['detail']}"
        for item in checks
        if not item["ok"] and not item["required"]
    ]
    human = [
        f"[{'ok' if item['ok'] else 'missing'}] {item['name']} ({item['detail']})"
        for item in checks
    ]
    return CommandResult(
        data={"ok": required_ok, "checks": checks, "ffmpeg": shutil.which("ffmpeg")},
        human=human,
        warnings=warnings,
        status="ok" if required_ok else "failed",
        exit_code=0 if required_ok else int(ExitCode.DEPENDENCY),
    )


@app.command("doctor")
def doctor(
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Check Python, core dependencies, ffmpeg/ffprobe and useful filters."""
    from .context import run_command

    run_command("doctor", doctor_impl, fmt=fmt, as_json=as_json)


if __name__ == "__main__":  # pragma: no cover
    app()

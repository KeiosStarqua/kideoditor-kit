"""`kd export` commands: preset-driven transcoding and delivery exports."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command
from ..errors import require_path
from ..options import DryRunOption, ForceOption, JsonFlag, OutputFormat, OutputOption
from ..output import CommandResult

export_app = typer.Typer(
    no_args_is_help=True,
    help="Preset-driven transcoding and delivery exports.",
)


def export_list_impl() -> CommandResult:
    from ...domains.export import list_export_presets

    presets = list_export_presets()
    data = {
        "count": len(presets),
        "presets": [preset.model_dump() for preset in presets],
    }
    human = [f"{preset.name}: {preset.description or preset.video_codec}" for preset in presets]
    return CommandResult(data=data, human=human)


@export_app.command("list")
def export_list(
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """List bundled export presets."""
    run_command("export list", export_list_impl, fmt=fmt, as_json=as_json)


def export_show_impl(name: str) -> CommandResult:
    from ...domains.export import load_export_preset

    preset = load_export_preset(name)
    data = preset.model_dump()
    human = [f"{key}: {value}" for key, value in data.items()]
    return CommandResult(data=data, human=human)


@export_app.command("show")
def export_show(
    name: Annotated[str, typer.Argument(help="Export preset name.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show one export preset definition."""
    run_command("export show", lambda: export_show_impl(name), fmt=fmt, as_json=as_json)


def export_render_impl(
    src: Path,
    out: Path,
    *,
    preset: str = "youtube-1080p",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.export import render_export

    require_path(src)
    result = render_export(src, out, preset=preset, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@export_app.command("render")
def export_render(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    preset: Annotated[str, typer.Option("--preset", help="Export preset name.")] = "youtube-1080p",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Transcode a video using an export preset."""
    run_command(
        "export render",
        lambda: export_render_impl(src, out, preset=preset, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )

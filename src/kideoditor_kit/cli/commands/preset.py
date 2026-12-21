"""`kd preset` commands: list and inspect bundled YAML presets."""

from __future__ import annotations

from typing import Annotated

import typer
import yaml

from ..context import run_command
from ..options import JsonFlag, OutputFormat
from ..output import CommandResult

preset_app = typer.Typer(
    no_args_is_help=True,
    help="Bundled export, VFX and style presets.",
)


def preset_list_impl(kind: str | None = None) -> CommandResult:
    from ...presets import list_presets

    presets = list_presets(kind)
    data = {
        "count": len(presets),
        "presets": [
            {
                "name": item.name,
                "kind": item.kind,
                "description": item.description,
                "path": str(item.path),
            }
            for item in presets
        ],
    }
    human = [
        f"{item.kind}/{item.name}" + (f": {item.description}" if item.description else "")
        for item in presets
    ]
    return CommandResult(data=data, human=human or ["no presets found"])


@preset_app.command("list")
def preset_list(
    kind: Annotated[str | None, typer.Option("--kind", help="exports or vfx.")] = None,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """List bundled presets."""
    run_command("preset list", lambda: preset_list_impl(kind), fmt=fmt, as_json=as_json)


def preset_show_impl(name: str, kind: str | None = None) -> CommandResult:
    from ...presets import get_preset

    preset = get_preset(name, kind=kind)
    data = preset.to_dict()
    human = [
        f"{preset.kind}/{preset.name}: {preset.description}".rstrip(": "),
        yaml.safe_dump(preset.data, sort_keys=False).rstrip(),
    ]
    return CommandResult(data=data, human=human)


@preset_app.command("show")
def preset_show(
    name: Annotated[str, typer.Argument(help="Preset name.")],
    kind: Annotated[str | None, typer.Option("--kind", help="exports or vfx.")] = None,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show one preset's YAML definition."""
    run_command("preset show", lambda: preset_show_impl(name, kind), fmt=fmt, as_json=as_json)

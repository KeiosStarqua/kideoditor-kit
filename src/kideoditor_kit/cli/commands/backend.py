"""`kd backend` commands: list available media backends and their capabilities."""

from __future__ import annotations

import typer

from ..context import run_command
from ..options import JsonFlag, OutputFormat
from ..output import CommandResult

backend_app = typer.Typer(
    no_args_is_help=True,
    help="Inspect available media backends and capabilities.",
)


def backend_list_impl() -> CommandResult:
    from ...application.backends import list_backends

    backends = list_backends()
    human = [
        f"{item['name']}  {'available' if item['available'] else 'unavailable'}  "
        f"capabilities: {', '.join(item['capabilities']) or 'none'}"
        for item in backends
    ]
    return CommandResult(data={"backends": backends}, human=human or ["no backends found"])


@backend_app.command("list")
def backend_list(
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """List media backends with availability and capabilities."""
    run_command("backend list", lambda: backend_list_impl(), fmt=fmt, as_json=as_json)

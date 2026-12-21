"""`kd timeline` commands: validate, plan and render timeline projects."""

from __future__ import annotations

import shlex
from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command
from ..errors import ExitCode, require_path
from ..options import DryRunOption, ForceOption, JsonFlag, OutputFormat, OutputOption
from ..output import CommandResult

timeline_app = typer.Typer(
    no_args_is_help=True,
    help="Timeline project validation, planning and rendering.",
)


def validate_impl(path: Path) -> CommandResult:
    from ...domains.timeline import validate_timeline

    target = require_path(path)
    data = validate_timeline(target)
    issues = data.get("issues", [])
    warnings = [
        f"[{issue['code']}] {issue['message']}"
        for issue in issues
        if issue.get("severity") == "warning"
    ]
    ok = bool(data.get("ok"))
    if ok:
        human = [
            f"OK {target} ({data.get('clip_count', 0)} clips, {data.get('audio_count', 0)} audio)"
        ]
        human += [f"warning: {item}" for item in warnings]
    else:
        human = [
            f"{issue.get('severity', 'error')}: [{issue.get('code', 'ERROR')}] "
            f"{issue.get('message', '')}"
            for issue in issues
        ]
        if not human:
            human = [f"FAILED {target}"]
    return CommandResult(
        data=data,
        human=human,
        warnings=warnings,
        status="ok" if ok else "failed",
        exit_code=0 if ok else int(ExitCode.VALIDATION),
    )


@timeline_app.command("validate")
def timeline_validate(
    file: Annotated[Path, typer.Argument(help="Timeline YAML/JSON file.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Validate a timeline project and its referenced source files."""
    run_command(
        "timeline validate",
        lambda: validate_impl(file),
        fmt=fmt,
        as_json=as_json,
    )


def plan_impl(path: Path) -> CommandResult:
    from ...domains.timeline import plan_timeline

    target = require_path(path)
    plan = plan_timeline(target)
    canvas = plan["canvas"]
    human = [
        f"Timeline: {plan['name']}",
        f"duration: {plan['duration']:.3f}s",
        f"canvas: {canvas['width']}x{canvas['height']} @ {canvas['fps']:.3f} fps",
        f"clips: {plan['clip_count']}, audio: {plan['audio_count']}",
    ]
    for item in plan["inputs"]:
        if item["kind"] == "clip":
            human.append(
                f"input {item['index']}: clip {item['path']} "
                f"(start={item['start']:.3f}s, at={item['at']:.3f}s, "
                f"duration={item['duration']:.3f}s, track={item['track']})"
            )
        else:
            human.append(
                f"input {item['index']}: audio {item['path']} "
                f"(start={item['start']:.3f}s, at={item['at']:.3f}s, "
                f"duration={item['duration']:.3f}s)"
            )
    human.append(f"out: {plan['out']}")
    human.append(f"command: {shlex.join(plan['command'])}")
    return CommandResult(data=plan, human=human)


@timeline_app.command("plan")
def timeline_plan(
    file: Annotated[Path, typer.Argument(help="Timeline YAML/JSON file.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Resolve durations and print the planned ffmpeg command without rendering."""
    run_command(
        "timeline plan",
        lambda: plan_impl(file),
        fmt=fmt,
        as_json=as_json,
    )


def render_impl(
    path: Path,
    out: Path,
    *,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.timeline import render_timeline

    target = require_path(path)
    result = render_timeline(target, out, dry_run=dry_run, force=force)
    return render_command_result(result, source=target)


@timeline_app.command("render")
def timeline_render(
    file: Annotated[Path, typer.Argument(help="Timeline YAML/JSON file.")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Render a timeline project to a video file."""
    run_command(
        "timeline render",
        lambda: render_impl(file, out, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )

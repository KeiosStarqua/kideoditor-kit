"""`kd pipeline` commands: cached multi-step video processing."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import run_command
from ..errors import CLIError, ExitCode, require_path
from ..options import DryRunOption, ForceOption, InputFile, JsonFlag, OutputFormat
from ..output import CommandResult

pipeline_app = typer.Typer(
    no_args_is_help=True,
    help="Cached multi-step video processing pipelines.",
)


def validate_impl(config: Path) -> CommandResult:
    from ...pipeline import validate_pipeline

    require_path(config)
    report = validate_pipeline(config)
    issues = report["issues"]
    ok = bool(report["ok"])
    human = [f"OK  {config}" if ok else f"INVALID  {config}"]
    human += [f"  - [{issue['code']}] {issue['message']}" for issue in issues]
    warnings = [] if ok else [str(issue["message"]) for issue in issues]
    return CommandResult(
        data={"config": str(config), **report},
        human=human,
        warnings=warnings,
        status="ok" if ok else "failed",
        exit_code=0 if ok else int(ExitCode.VALIDATION),
    )


@pipeline_app.command("validate")
def pipeline_validate(
    config: InputFile,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Validate pipeline config, ops and source paths."""
    run_command("pipeline validate", lambda: validate_impl(config), fmt=fmt, as_json=as_json)


def plan_impl(config: Path) -> CommandResult:
    from ...pipeline import plan_pipeline

    require_path(config)
    try:
        plan = plan_pipeline(config)
    except Exception as exc:  # noqa: BLE001
        raise CLIError(f"invalid pipeline config: {exc}", ExitCode.VALIDATION) from exc
    human = [f"source: {plan['source']}  workdir: {plan['workdir']}"]
    for step in plan["steps"]:
        exists = "" if step["input_exists"] else " (input missing)"
        human.append(
            f"  [{step['index']}] {step['id']} ({step['op']}) "
            f"{step['input']} -> {step['out']}{exists}"
        )
    return CommandResult(data=plan, human=human)


@pipeline_app.command("plan")
def pipeline_plan(
    config: InputFile,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Show resolved inputs, outputs and ops for a pipeline config."""
    run_command("pipeline plan", lambda: plan_impl(config), fmt=fmt, as_json=as_json)


def run_impl(
    config: Path,
    *,
    workdir: Path | None = None,
    force: bool = False,
    only: list[str] | None = None,
    dry_run: bool = False,
) -> CommandResult:
    from ...pipeline import run_pipeline

    require_path(config)
    try:
        results = run_pipeline(
            config,
            workdir=workdir,
            force=force,
            only=only,
            dry_run=dry_run,
        )
    except Exception as exc:  # noqa: BLE001
        raise CLIError(f"pipeline failed: {exc}", ExitCode.ERROR) from exc
    payload = [item.to_dict() for item in results]
    human: list[str] = []
    artifacts: list[str] = []
    for item in results:
        human.append(f"[{item.status}] {item.id} ({item.op})")
        if item.error:
            human.append(f"  error: {item.error}")
        if item.output and item.status in {"ran", "cached"} and not dry_run:
            artifacts.append(item.output)
    failed = any(item.status == "failed" for item in results)
    return CommandResult(
        data={"config": str(config), "dry_run": dry_run, "steps": payload},
        human=human,
        artifacts=artifacts,
        status="failed" if failed else "ok",
        exit_code=int(ExitCode.ERROR) if failed else 0,
    )


@pipeline_app.command("run")
def pipeline_run(
    config: InputFile,
    workdir: Annotated[
        Path | None, typer.Option("--workdir", help="Work directory override.")
    ] = None,
    force: ForceOption = False,
    only: Annotated[
        list[str] | None, typer.Option("--only", help="Run only named step(s).")
    ] = None,
    dry_run: DryRunOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Run pipeline steps with caching and a manifest under <workdir>/.kideo."""
    run_command(
        "pipeline run",
        lambda: run_impl(
            config,
            workdir=workdir,
            force=force,
            only=only,
            dry_run=dry_run,
        ),
        fmt=fmt,
        as_json=as_json,
    )

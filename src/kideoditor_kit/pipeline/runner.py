"""Cached sequential pipeline execution and planning."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .models import PipelineConfig, load_pipeline
from .ops import registry, resolve_args, resolve_path


@dataclass
class StepResult:
    """Outcome of one pipeline step."""

    id: str
    status: str  # "ran" | "cached" | "failed" | "skipped" | "planned"
    key: str
    op: str
    output: str | None = None
    result: Any = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status,
            "key": self.key,
            "op": self.op,
            "output": self.output,
            "result": self.result,
            "error": self.error,
        }


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str, ensure_ascii=False)


def _file_fingerprint(path: Path) -> dict[str, Any]:
    try:
        stat = path.stat()
    except OSError:
        return {"path": str(path), "exists": False}
    return {
        "path": str(path.resolve()),
        "exists": True,
        "size": stat.st_size,
        "mtime_ns": stat.st_mtime_ns,
    }


def _config_base(path: str | Path) -> tuple[PipelineConfig, Path]:
    target = Path(path)
    config = load_pipeline(target)
    return config, target.resolve().parent


def _backend_known(name: str) -> bool:
    from ..adapters.registry import get_registry

    try:
        get_registry().get(name)
    except ValueError:
        return False
    return True


def plan_pipeline(
    path: str | Path,
    *,
    workdir: str | Path | None = None,
) -> dict[str, Any]:
    """Resolve config paths, step inputs and outputs without executing anything."""
    config, base_dir = _config_base(path)
    work = (
        resolve_path(workdir, Path.cwd())
        if workdir is not None
        else resolve_path(config.workdir, base_dir)
    )
    source = resolve_path(config.source, base_dir)
    steps: list[dict[str, Any]] = []
    previous: Path | None = None
    for index, step in enumerate(config.steps):
        if not _backend_known(step.backend):
            raise ValueError(f"unknown pipeline backend: {step.backend}")
        ops = registry(backend=step.backend)
        if step.op not in ops:
            raise ValueError(f"unknown pipeline op: {step.op}")
        input_path = (
            resolve_path(step.source, base_dir) if step.source is not None else (previous or source)
        )
        out_path = work / step.out
        steps.append(
            {
                "index": index,
                "id": step.id,
                "backend": step.backend,
                "op": step.op,
                "args": resolve_args(step.args, base_dir),
                "input": str(input_path),
                "out": str(out_path),
                "input_exists": input_path.exists(),
            }
        )
        previous = out_path
    return {
        "config": str(Path(path).resolve()),
        "base_dir": str(base_dir),
        "source": str(source),
        "source_exists": source.exists(),
        "workdir": str(work),
        "steps": steps,
    }


def validate_pipeline(path: str | Path) -> dict[str, Any]:
    """Validate a pipeline config and report structured issues."""
    issues: list[dict[str, str]] = []
    try:
        config, base_dir = _config_base(path)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "issues": [{"code": "CONFIG_ERROR", "message": str(exc)}]}
    ops_cache: dict[str, dict[str, Callable[..., Any]]] = {}
    for step in config.steps:
        if not _backend_known(step.backend):
            issues.append(
                {
                    "code": "UNKNOWN_BACKEND",
                    "message": f"step {step.id}: unknown backend '{step.backend}'",
                }
            )
            continue
        ops = ops_cache.setdefault(step.backend, registry(backend=step.backend))
        if step.op not in ops:
            issues.append(
                {
                    "code": "UNKNOWN_OP",
                    "message": f"step {step.id}: unknown op {step.op!r}",
                }
            )
    source = resolve_path(config.source, base_dir)
    if not source.exists():
        issues.append({"code": "SOURCE_NOT_FOUND", "message": f"source file not found: {source}"})
    for step in config.steps:
        if step.source is not None:
            override = resolve_path(step.source, base_dir)
            if not override.exists():
                issues.append(
                    {
                        "code": "SOURCE_NOT_FOUND",
                        "message": f"step {step.id}: source file not found: {override}",
                    }
                )
    return {
        "ok": not issues,
        "issues": issues,
        "source": str(source),
        "workdir": config.workdir,
        "steps": [step.id for step in config.steps],
    }


def _load_manifest(manifest_path: Path) -> dict[str, Any]:
    if not manifest_path.is_file():
        return {"version": 1, "steps": {}}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("steps"), dict):
            raise TypeError("invalid manifest layout")
        return data
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"corrupt pipeline manifest {manifest_path}: {exc}") from exc


def _save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    tmp.replace(manifest_path)


def run_pipeline(
    path: str | Path,
    *,
    workdir: str | Path | None = None,
    force: bool = False,
    only: Iterable[str] | None = None,
    dry_run: bool = False,
) -> list[StepResult]:
    """Run pipeline steps in order, caching by op/args/input fingerprint."""
    config, base_dir = _config_base(path)
    work = (
        resolve_path(workdir, Path.cwd())
        if workdir is not None
        else resolve_path(config.workdir, base_dir)
    )
    wanted = set(only) if only is not None else None
    if wanted is not None:
        unknown = wanted - {step.id for step in config.steps}
        if unknown:
            raise ValueError(f"unknown step(s): {', '.join(sorted(unknown))}")
    manifest_path = work / ".kideo" / "manifest.json"
    manifest = _load_manifest(manifest_path)
    source = resolve_path(config.source, base_dir)
    previous: Path | None = None
    previous_key: str | None = None
    results: list[StepResult] = []
    failed = False
    for step in config.steps:
        input_path = (
            resolve_path(step.source, base_dir) if step.source is not None else (previous or source)
        )
        out_path = work / step.out
        args = resolve_args(step.args, base_dir)
        payload = {
            "backend": step.backend,
            "op": step.op,
            "args": args,
            "input": _file_fingerprint(input_path),
            "upstream": previous_key,
        }
        key = hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()[:16]
        if failed or (wanted is not None and step.id not in wanted):
            results.append(StepResult(step.id, "skipped", key, step.op, str(out_path)))
            previous = out_path
            previous_key = key
            continue
        if not _backend_known(step.backend):
            error = f"unknown pipeline backend: {step.backend}"
            results.append(StepResult(step.id, "failed", key, step.op, str(out_path), error=error))
            failed = True
            previous = out_path
            previous_key = key
            continue
        ops = registry(backend=step.backend)
        if step.op not in ops:
            error = f"unknown pipeline op: {step.op}"
            results.append(StepResult(step.id, "failed", key, step.op, str(out_path), error=error))
            failed = True
            previous = out_path
            previous_key = key
            continue
        entry = manifest["steps"].get(step.id)
        cached = bool(
            entry
            and entry.get("key") == key
            and entry.get("status") == "ok"
            and Path(entry.get("output", "")).is_file()
        )
        if dry_run:
            try:
                result = ops[step.op](
                    input_path,
                    out_path,
                    **args,
                    dry_run=True,
                    force=True,
                )
            except Exception as exc:  # noqa: BLE001
                results.append(
                    StepResult(step.id, "failed", key, step.op, str(out_path), error=str(exc))
                )
                failed = True
                previous = out_path
                previous_key = key
                continue
            results.append(
                StepResult(
                    step.id,
                    "planned",
                    key,
                    step.op,
                    str(out_path),
                    result=result.to_dict(),
                )
            )
            previous = out_path
            previous_key = key
            continue
        if not force and cached:
            results.append(
                StepResult(
                    step.id,
                    "cached",
                    key,
                    step.op,
                    str(out_path),
                    result=entry.get("result"),
                )
            )
            previous = out_path
            previous_key = key
            continue
        try:
            result = ops[step.op](
                input_path,
                out_path,
                **args,
                dry_run=False,
                force=True,
            )
        except Exception as exc:  # noqa: BLE001
            results.append(
                StepResult(step.id, "failed", key, step.op, str(out_path), error=str(exc))
            )
            failed = True
            previous = out_path
            previous_key = key
            continue
        summary = {
            "out": str(out_path),
            "command": result.command,
            "artifacts": list(result.artifacts),
        }
        manifest["steps"][step.id] = {
            "key": key,
            "status": "ok",
            "output": str(out_path),
            "result": summary,
        }
        results.append(StepResult(step.id, "ran", key, step.op, str(out_path), result=summary))
        previous = out_path
        previous_key = key
    if not dry_run:
        _save_manifest(manifest_path, manifest)
    return results

"""Pipeline multi-backend contract unit tests."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

import kideoditor_kit.pipeline.ops as ops_module
from kideoditor_kit.pipeline import (
    PipelineStep,
    plan_pipeline,
    register_ops,
    registry,
    run_pipeline,
    validate_pipeline,
)


class _FakeRegistry:
    def __init__(self, known: set[str]) -> None:
        self.known = known

    def get(self, name: str) -> object:
        if name not in self.known:
            raise ValueError(f"unknown backend: {name}")
        return object()


def _fake_registry(monkeypatch, known: set[str]) -> None:
    monkeypatch.setattr(
        "kideoditor_kit.adapters.registry.get_registry", lambda: _FakeRegistry(known)
    )


def _dummy_op(src: Path, out: Path, **kwargs: object) -> SimpleNamespace:
    del kwargs
    return SimpleNamespace(to_dict=lambda: {"command": [str(src), str(out)]})


def test_step_backend_defaults_and_validation():
    step = PipelineStep(id="cut", op="edit.trim", out="cut.mp4")
    assert step.backend == "ffmpeg"
    explicit = PipelineStep(id="cut", op="edit.trim", out="cut.mp4", backend="compose")
    assert explicit.backend == "compose"
    with pytest.raises(ValidationError):
        PipelineStep(id="cut", op="edit.trim", out="cut.mp4", backend="  ")
    with pytest.raises(ValidationError):
        PipelineStep(
            id="cut",
            op="edit.trim",
            out="cut.mp4",
            backend="ffmpeg",
            extra_field=1,  # type: ignore[call-arg]
        )


def test_register_ops_and_backend_registry(monkeypatch):
    monkeypatch.setattr(ops_module, "_BACKEND_OPS", {})
    register_ops("dummy", {"dummy.op": _dummy_op})
    assert registry(backend="dummy") == {"dummy.op": _dummy_op}
    assert "dummy.op" not in registry()
    assert registry(backend="unknown") == {}
    with pytest.raises(ValueError):
        register_ops("ffmpeg", {"edit.trim": _dummy_op})


def test_plan_preserves_backend_and_defaults(tmp_path, monkeypatch):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    monkeypatch.setattr(ops_module, "_BACKEND_OPS", {})
    register_ops("dummy", {"dummy.op": _dummy_op})
    _fake_registry(monkeypatch, {"ffmpeg", "dummy"})
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        """
source: in.mp4
workdir: renders
steps:
  - id: cut
    op: edit.trim
    args: {end: 1}
    out: cut.mp4
  - id: other
    backend: dummy
    op: dummy.op
    out: other.mp4
""",
        encoding="utf-8",
    )
    plan = plan_pipeline(config)
    assert [step["backend"] for step in plan["steps"]] == ["ffmpeg", "dummy"]
    assert [step["id"] for step in plan["steps"]] == ["cut", "other"]


def test_unknown_backend_validation_plan_and_run(tmp_path):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        """
source: in.mp4
workdir: out
steps:
  - id: cut
    backend: does-not-exist
    op: edit.trim
    out: cut.mp4
  - id: flip
    op: edit.flip
    out: final.mp4
""",
        encoding="utf-8",
    )
    report = validate_pipeline(config)
    assert report["ok"] is False
    assert [issue["code"] for issue in report["issues"]] == ["UNKNOWN_BACKEND"]
    assert report["issues"][0]["message"] == "step cut: unknown backend 'does-not-exist'"

    with pytest.raises(ValueError, match="unknown pipeline backend"):
        plan_pipeline(config)

    results = run_pipeline(config)
    assert [item.status for item in results] == ["failed", "skipped"]
    assert results[0].error and "unknown pipeline backend" in results[0].error


def test_known_non_ffmpeg_backend_without_ops_is_unknown_op(tmp_path, monkeypatch):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    _fake_registry(monkeypatch, {"ffmpeg", "dummy"})
    config = tmp_path / "pipeline.yaml"
    config.write_text(
        """
source: in.mp4
workdir: out
steps:
  - id: cut
    backend: dummy
    op: edit.trim
    out: cut.mp4
""",
        encoding="utf-8",
    )
    report = validate_pipeline(config)
    assert report["ok"] is False
    assert [issue["code"] for issue in report["issues"]] == ["UNKNOWN_OP"]

    with pytest.raises(ValueError, match="unknown pipeline op"):
        plan_pipeline(config)

    results = run_pipeline(config)
    assert results[0].status == "failed"
    assert results[0].error and "unknown pipeline op" in results[0].error


def test_cache_key_differs_by_backend(tmp_path, monkeypatch):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    monkeypatch.setattr(ops_module, "_BACKEND_OPS", {})
    register_ops("dummy-a", {"test.op": _dummy_op})
    register_ops("dummy-b", {"test.op": _dummy_op})
    _fake_registry(monkeypatch, {"ffmpeg", "dummy-a", "dummy-b"})

    keys = []
    for backend in ("dummy-a", "dummy-b"):
        config = tmp_path / f"{backend}.yaml"
        config.write_text(
            f"""
source: in.mp4
workdir: out
steps:
  - id: step
    backend: {backend}
    op: test.op
    out: out.mp4
""",
            encoding="utf-8",
        )
        results = run_pipeline(config, dry_run=True)
        assert [item.status for item in results] == ["planned"]
        keys.append(results[0].key)
    assert keys[0] != keys[1]

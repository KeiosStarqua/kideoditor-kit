"""Pipeline config, validation and planning unit tests."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from kideoditor_kit.pipeline import (
    load_pipeline,
    plan_pipeline,
    registry,
    resolve_args,
    validate_pipeline,
)
from kideoditor_kit.pipeline.models import PipelineConfig, PipelineStep


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "pipeline.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_pipeline_models_validation():
    step = PipelineStep(id="cut", op="edit.trim", args={"end": 1}, out="cut.mp4")
    config = PipelineConfig(source="in.mp4", steps=[step])
    assert config.workdir == "out"
    assert config.steps[0].args == {"end": 1}

    with pytest.raises(ValidationError):
        PipelineConfig(source="in.mp4", steps=[])
    with pytest.raises(ValidationError):
        PipelineConfig(
            source="in.mp4", steps=[step, PipelineStep(id="cut", op="edit.flip", out="b.mp4")]
        )
    with pytest.raises(ValidationError):
        PipelineStep(id="x", op="edit.trim", out="/abs/out.mp4")
    with pytest.raises(ValidationError):
        PipelineStep(id="x", op="edit.trim", out="../escape.mp4")
    with pytest.raises(ValidationError):
        PipelineStep(id="x", op="", out="x.mp4")
    with pytest.raises(ValidationError):
        PipelineStep(id="x", op="edit.trim", out="x.mp4", extra_field=1)  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        PipelineConfig(source="in.mp4", steps=[step], extra=1)  # type: ignore[call-arg]


def test_load_and_validate_pipeline(tmp_path):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    path = _write(
        tmp_path,
        """
source: in.mp4
workdir: renders
steps:
  - id: cut
    op: edit.trim
    args: {start: 0, end: 1}
    out: cut.mp4
  - id: look
    op: vfx.apply_chain
    args: {preset: cinematic}
    out: graded.mp4
""",
    )
    config = load_pipeline(path)
    assert [step.id for step in config.steps] == ["cut", "look"]
    report = validate_pipeline(path)
    assert report["ok"] is True
    assert report["issues"] == []

    bad_op = _write(
        tmp_path,
        """
source: missing.mp4
steps:
  - id: cut
    op: edit.nope
    out: cut.mp4
""",
    )
    report = validate_pipeline(bad_op)
    assert report["ok"] is False
    codes = {issue["code"] for issue in report["issues"]}
    assert {"UNKNOWN_OP", "SOURCE_NOT_FOUND"} <= codes

    broken = tmp_path / "broken.yaml"
    broken.write_text("source: x\nsteps: [not-a-mapping]\n", encoding="utf-8")
    report = validate_pipeline(broken)
    assert report["ok"] is False
    assert report["issues"][0]["code"] == "CONFIG_ERROR"

    with pytest.raises(FileNotFoundError):
        load_pipeline(tmp_path / "missing.yaml")


def test_plan_pipeline_resolves_paths_and_inputs(tmp_path):
    (tmp_path / "in.mp4").write_bytes(b"fake")
    path = _write(
        tmp_path,
        """
source: media/in.mp4
workdir: renders
steps:
  - id: cut
    op: edit.trim
    args: {end: 1}
    out: cut.mp4
  - id: look
    op: vfx.apply_chain
    args: {chain: looks/look.yaml}
    out: graded.mp4
  - id: alt
    op: edit.flip
    source: other.mp4
    out: alt.mp4
""",
    )
    plan = plan_pipeline(path)
    assert plan["source"] == str((tmp_path / "media" / "in.mp4").resolve())
    assert plan["source_exists"] is False
    assert plan["workdir"] == str((tmp_path / "renders").resolve())
    steps = plan["steps"]
    assert [step["id"] for step in steps] == ["cut", "look", "alt"]
    assert steps[0]["input"] == plan["source"]
    assert steps[1]["input"] == str((tmp_path / "renders" / "cut.mp4").resolve())
    assert steps[1]["args"]["chain"] == str((tmp_path / "looks" / "look.yaml").resolve())
    assert steps[2]["input"] == str((tmp_path / "other.mp4").resolve())
    assert steps[2]["out"] == str((tmp_path / "renders" / "alt.mp4").resolve())


def test_resolve_args_and_registry():
    base = Path("/tmp/project")
    resolved = resolve_args(
        {"chain": "looks/a.yaml", "preset": "cinematic", "start": 1, "fonts_dir": "fonts"},
        base,
    )
    assert resolved["chain"] == "/tmp/project/looks/a.yaml"
    assert resolved["fonts_dir"] == "/tmp/project/fonts"
    assert resolved["preset"] == "cinematic"
    assert resolve_args({"chain": "/abs/a.yaml"}, base)["chain"] == "/abs/a.yaml"
    ops = registry()
    for name in (
        "edit.trim",
        "edit.resize",
        "edit.gif",
        "vfx.apply_chain",
        "vfx.color",
        "export.render",
        "audio.mute",
        "compose.watermark",
        "compose.text",
        "subtitle.burn",
    ):
        assert name in ops
    assert "audio.replace" not in ops
    assert "compose.stack" not in ops
    assert "compose.transition" not in ops
    with pytest.raises(KeyError):
        resolve_args({}, base)["missing"]

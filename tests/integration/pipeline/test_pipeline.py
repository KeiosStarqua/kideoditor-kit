"""Pipeline execution and caching integration tests."""

import json

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from kideoditor_kit.pipeline import run_pipeline
from tests.fixtures.media import make_video

runner = CliRunner()


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("media") / "clip.mp4"
    return make_video(path, duration=0.6, width=160, height=120, fps=10, audio=True)


def _config(tmp_path, clip, extra_step: bool = False) -> object:
    text = f"""
source: {clip.name}
workdir: out
steps:
  - id: cut
    op: edit.trim
    args: {{start: 0, end: 0.4}}
    out: cut.mp4
  - id: flip
    op: edit.flip
    args: {{horizontal: true}}
    out: final.mp4
"""
    path = tmp_path / "pipeline.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_pipeline_run_and_cache(clip, tmp_path):
    import shutil

    shutil.copy(clip, tmp_path / clip.name)
    config = _config(tmp_path, clip)

    first = run_pipeline(config)
    assert [item.status for item in first] == ["ran", "ran"]
    out_cut = tmp_path / "out" / "cut.mp4"
    out_final = tmp_path / "out" / "final.mp4"
    assert out_cut.is_file() and out_final.is_file()
    assert probe(out_final).has_video
    assert probe(out_final).duration == pytest.approx(0.4, abs=0.15)
    manifest = tmp_path / "out" / ".kideo" / "manifest.json"
    assert manifest.is_file()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert set(data["steps"]) == {"cut", "flip"}

    second = run_pipeline(config)
    assert [item.status for item in second] == ["cached", "cached"]

    forced = run_pipeline(config, force=True)
    assert [item.status for item in forced] == ["ran", "ran"]

    only = run_pipeline(config, only=["cut"])
    assert [item.status for item in only] == ["cached", "skipped"]

    planned = run_pipeline(config, only=["cut"], dry_run=True)
    assert planned[0].status == "planned"
    assert planned[0].result and planned[0].result["command"]
    assert planned[1].status == "skipped"


def test_pipeline_dry_run_no_outputs(clip, tmp_path):
    import shutil

    shutil.copy(clip, tmp_path / clip.name)
    config = _config(tmp_path, clip)
    results = run_pipeline(config, dry_run=True)
    assert [item.status for item in results] == ["planned", "planned"]
    assert not (tmp_path / "out").exists()
    assert all(item.result and item.result["command"] for item in results)


def test_pipeline_mixed_ops(clip, tmp_path):
    import shutil

    shutil.copy(clip, tmp_path / clip.name)
    config = tmp_path / "mixed.yaml"
    config.write_text(
        f"""
source: {clip.name}
workdir: out
steps:
  - id: look
    op: vfx.apply_chain
    args: {{preset: cinematic}}
    out: graded.mp4
  - id: caption
    op: compose.text
    args: {{text: "Hello", position: bottom, font_size: 18}}
    out: captioned.mp4
  - id: silent
    op: audio.mute
    args: {{copy: true}}
    out: silent.mp4
""",
        encoding="utf-8",
    )
    results = run_pipeline(config)
    assert [item.status for item in results] == ["ran", "ran", "ran"], [
        item.error for item in results
    ]
    out = tmp_path / "out" / "silent.mp4"
    info = probe(out)
    assert info.has_video and not info.has_audio
    assert probe(tmp_path / "out" / "captioned.mp4").has_audio


def test_pipeline_subtitle_path_resolution_dry_run(clip, tmp_path):
    import shutil

    shutil.copy(clip, tmp_path / clip.name)
    subs = tmp_path / "subs.srt"
    subs.write_text("1\n00:00:00,000 --> 00:00:00,400\nHi\n", encoding="utf-8")
    config = tmp_path / "subs.yaml"
    config.write_text(
        f"""
source: {clip.name}
workdir: out
steps:
  - id: burned
    op: subtitle.burn
    args: {{subtitles: subs.srt}}
    out: burned.mp4
""",
        encoding="utf-8",
    )
    results = run_pipeline(config, dry_run=True)
    assert results[0].status == "planned", results[0].error
    assert results[0].result and "subtitles=" in " ".join(results[0].result["command"])
    assert not (tmp_path / "out").exists()


def test_pipeline_cli(clip, tmp_path):
    import shutil

    shutil.copy(clip, tmp_path / clip.name)
    good = _config(tmp_path, clip)
    planned = runner.invoke(app, ["pipeline", "plan", str(good), "--json"])
    assert planned.exit_code == 0
    envelope = json.loads(planned.stdout)
    assert envelope["command"] == "pipeline plan"
    assert [step["id"] for step in envelope["data"]["steps"]] == ["cut", "flip"]

    validated = runner.invoke(app, ["pipeline", "validate", str(good), "--json"])
    assert validated.exit_code == 0
    assert json.loads(validated.stdout)["data"]["ok"] is True

    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "source: missing.mp4\nsteps:\n  - id: x\n    op: edit.nope\n    out: x.mp4\n",
        encoding="utf-8",
    )
    result = runner.invoke(app, ["pipeline", "validate", str(bad), "--json"])
    assert result.exit_code == 4
    assert json.loads(result.stdout)["status"] == "failed"

    dry = runner.invoke(app, ["pipeline", "run", str(good), "--dry-run", "--json"])
    assert dry.exit_code == 0
    data = json.loads(dry.stdout)["data"]
    assert data["dry_run"] is True
    assert [step["status"] for step in data["steps"]] == ["planned", "planned"]
    assert not (tmp_path / "out").exists()

    real = runner.invoke(app, ["pipeline", "run", str(good), "--json"])
    assert real.exit_code == 0, real.output
    data = json.loads(real.stdout)["data"]
    assert [step["status"] for step in data["steps"]] == ["ran", "ran"]
    assert (tmp_path / "out" / "final.mp4").is_file()
    artifacts = json.loads(real.stdout)["artifacts"]
    assert str(tmp_path / "out" / "final.mp4") in artifacts

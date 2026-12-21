"""CLI tests for `kd timeline validate|plan|render`."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli.app import app
from tests.fixtures.media import make_audio, make_video

runner = CliRunner()


def _setup(tmp_path: Path) -> Path:
    make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=False)
    make_audio(tmp_path / "clips" / "bg.wav", duration=0.5)
    timeline = tmp_path / "timeline.yaml"
    timeline.write_text(
        "name: cli-demo\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.5, muted: true}\n"
        "audio:\n"
        "  - {source: clips/bg.wav, start: 0, duration: 0.5, volume_db: -6}\n",
        encoding="utf-8",
    )
    return timeline


def test_cli_validate_ok_text_and_json(tmp_path):
    timeline = _setup(tmp_path)
    text = runner.invoke(app, ["timeline", "validate", str(timeline), "--format", "text"])
    assert text.exit_code == 0
    assert "OK" in text.stdout
    assert "1 clips" in text.stdout
    assert "1 audio" in text.stdout

    as_json = runner.invoke(app, ["timeline", "validate", str(timeline), "--json"])
    assert as_json.exit_code == 0
    payload = json.loads(as_json.stdout)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "timeline validate"
    assert payload["status"] == "ok"
    assert payload["data"]["ok"] is True
    assert payload["data"]["clip_count"] == 1


def test_cli_validate_failed_and_parse_error(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("clips:\n  - {source: nope.mp4, duration: 1}\n", encoding="utf-8")
    result = runner.invoke(app, ["timeline", "validate", str(bad), "--json"])
    assert result.exit_code == 4
    payload = json.loads(result.stdout)
    assert payload["status"] == "failed"
    assert payload["data"]["ok"] is False
    assert payload["data"]["issues"][0]["code"] == "SOURCE_NOT_FOUND"

    broken = tmp_path / "broken.yaml"
    broken.write_text("clips: [\n", encoding="utf-8")
    result = runner.invoke(app, ["timeline", "validate", str(broken), "--json"])
    assert result.exit_code == 4
    payload = json.loads(result.stdout)
    assert payload["data"]["issues"][0]["code"] == "PARSE_ERROR"

    missing = runner.invoke(app, ["timeline", "validate", str(tmp_path / "nope.yaml")])
    assert missing.exit_code == 3


def test_cli_plan_json_and_text(tmp_path):
    timeline = _setup(tmp_path)
    result = runner.invoke(app, ["timeline", "plan", str(timeline), "--json"])
    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "timeline plan"
    assert payload["status"] == "ok"
    data = payload["data"]
    assert data["name"] == "cli-demo"
    assert data["duration"] == pytest.approx(0.5)
    assert data["clip_count"] == 1
    assert data["audio_count"] == 1
    assert len(data["inputs"]) == 2
    assert "-filter_complex" in data["command"]

    text = runner.invoke(app, ["timeline", "plan", str(timeline), "--format", "text"])
    assert text.exit_code == 0
    assert "duration:" in text.stdout
    assert "command:" in text.stdout


def test_cli_render_dry_run_and_actual(tmp_path):
    timeline = _setup(tmp_path)
    out = tmp_path / "out" / "cli.mp4"
    dry = runner.invoke(
        app,
        [
            "timeline",
            "render",
            str(timeline),
            "-o",
            str(out),
            "--dry-run",
            "--json",
        ],
    )
    assert dry.exit_code == 0
    payload = json.loads(dry.stdout)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "timeline render"
    assert payload["status"] == "ok"
    assert payload["data"]["dry_run"] is True
    assert payload["data"]["out"] == str(out)
    assert "-filter_complex" in payload["data"]["command"]
    assert not out.exists()

    rendered = runner.invoke(
        app, ["timeline", "render", str(timeline), "-o", str(out), "--format", "text"]
    )
    assert rendered.exit_code == 0
    assert out.is_file()
    assert "Wrote" in rendered.stdout

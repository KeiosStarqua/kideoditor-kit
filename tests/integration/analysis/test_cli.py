"""CLI integration tests for `kd analyze`."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from kideoditor_kit.cli import app
from tests.fixtures.media import make_video

runner = CliRunner()


def test_cli_analyze_scenes_json_envelope(redblue_clip: Path) -> None:
    result = runner.invoke(
        app, ["analyze", "scenes", str(redblue_clip), "--threshold", "0.2", "--json"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "analyze scenes"
    assert payload["status"] == "ok"
    assert payload["warnings"] == []
    assert payload["artifacts"] == []
    assert payload["data"]["path"] == str(redblue_clip)
    assert payload["data"]["threshold"] == 0.2
    assert payload["data"]["count"] >= 1


def test_cli_analyze_check_small_video_fails_exit_4(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "small.mp4", duration=0.5, audio=True)
    result = runner.invoke(app, ["analyze", "check", str(clip), "--json"])
    assert result.exit_code == 4, result.output
    payload = json.loads(result.stdout)
    assert payload["command"] == "analyze check"
    assert payload["status"] == "failed"
    assert payload["data"]["ok"] is False
    assert payload["data"]["files"][0]["path"] == str(clip)
    codes = [issue["code"] for issue in payload["data"]["files"][0]["issues"]]
    assert "RESOLUTION_TOO_LOW" in codes


def test_cli_analyze_check_human_text(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "small.mp4", duration=0.5, audio=True)
    result = runner.invoke(app, ["analyze", "check", str(clip), "--format", "text"])
    assert result.exit_code == 4, result.output
    assert f"ISSUES {clip}:" in result.output


def test_cli_analyze_missing_file_exit_3(tmp_path: Path) -> None:
    missing = tmp_path / "missing.mp4"
    result = runner.invoke(app, ["analyze", "black", str(missing), "--json"])
    assert result.exit_code == 3


def test_cli_analyze_loudness_json(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "clip.mp4", duration=0.5, audio=True)
    result = runner.invoke(app, ["analyze", "loudness", str(clip), "--json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["command"] == "analyze loudness"
    assert payload["status"] == "ok"
    assert payload["data"]["path"] == str(clip)
    assert payload["data"]["integrated_lufs"] is not None

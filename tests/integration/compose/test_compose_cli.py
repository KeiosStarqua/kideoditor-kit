"""CLI tests for `kd compose` commands."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from kideoditor_kit.cli.app import app
from tests.fixtures.media import make_image, make_video

runner = CliRunner()


def test_cli_title_card_json_envelope(tmp_path: Path) -> None:
    out = tmp_path / "card.mp4"
    result = runner.invoke(
        app,
        [
            "compose",
            "title-card",
            "-o",
            str(out),
            "--text",
            "Hello",
            "--width",
            "160",
            "--height",
            "120",
            "--duration",
            "0.5",
            "--fps",
            "10",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "compose title-card"
    assert payload["status"] == "ok"
    assert payload["artifacts"] == [str(out)]
    assert payload["data"]["width"] == 160
    assert payload["data"]["height"] == 120
    assert out.exists()


def test_cli_watermark_bad_position_exit_code_2(tmp_path: Path) -> None:
    src = make_video(tmp_path / "src.mp4", duration=0.4)
    image = make_image(tmp_path / "logo.png")
    result = runner.invoke(
        app,
        [
            "compose",
            "watermark",
            str(src),
            str(image),
            "-o",
            str(tmp_path / "out.mp4"),
            "--position",
            "nowhere",
            "--json",
        ],
    )
    assert result.exit_code == 2
    payload = json.loads(result.output)
    assert payload["status"] == "error"
    assert payload["error"]["exit_code"] == 2


def test_cli_missing_argument_exit_code_2() -> None:
    result = runner.invoke(app, ["compose", "overlay", "--dry-run"])
    assert result.exit_code == 2


def test_cli_overlay_dry_run_json(tmp_path: Path) -> None:
    base = tmp_path / "base.mp4"
    image = tmp_path / "logo.png"
    out = tmp_path / "out.mp4"
    result = runner.invoke(
        app,
        [
            "compose",
            "overlay",
            str(base),
            str(image),
            "-o",
            str(out),
            "--x",
            "5",
            "--opacity",
            "0.5",
            "--dry-run",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["command"] == "compose overlay"
    assert payload["data"]["dry_run"] is True
    assert "overlay=5:0" in " ".join(payload["data"]["command"])
    assert not out.exists()

"""Subtitle burn-in and CLI workflow integration tests."""

import json

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from kideoditor_kit.domains.subtitles import burn_subtitles
from tests.fixtures.media import make_video

runner = CliRunner()


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("media") / "clip.mp4"
    return make_video(path, duration=0.6, width=160, height=120, fps=10, audio=True)


def test_burn_subtitles(clip, tmp_path):
    srt = tmp_path / "subs.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:00,400\nHi there\n", encoding="utf-8")
    out = tmp_path / "burned.mp4"
    result = burn_subtitles(clip, out, srt)
    info = probe(out)
    assert result.info is not None
    assert info.has_video and info.has_audio
    assert (info.width, info.height) == (160, 120)
    assert result.extra["subtitles"] == str(srt)

    planned = tmp_path / "planned.mp4"
    result = burn_subtitles(clip, planned, srt, force_style="FontSize=18", dry_run=True)
    assert result.dry_run and not planned.exists()
    assert any("subtitles=" in part for part in result.command)

    with pytest.raises(FileNotFoundError):
        burn_subtitles(clip, out, tmp_path / "missing.srt")


def test_subtitle_cli_workflow(clip, tmp_path):
    srt = tmp_path / "subs.srt"
    srt.write_text("1\n00:00:01,000 --> 00:00:02,000\nHello\n", encoding="utf-8")

    inspect = runner.invoke(app, ["subtitle", "inspect", str(srt), "--json"])
    assert inspect.exit_code == 0
    envelope = json.loads(inspect.stdout)
    assert envelope["command"] == "subtitle inspect"
    assert envelope["data"]["count"] == 1
    assert envelope["data"]["format"] == "srt"

    shifted = tmp_path / "shifted.srt"
    result = runner.invoke(
        app, ["subtitle", "shift", str(srt), "-o", str(shifted), "--offset", "-0.5", "--json"]
    )
    assert result.exit_code == 0
    data = json.loads(result.stdout)["data"]
    assert data["offset"] == -0.5
    assert "00:00:00,500 --> 00:00:01,500" in shifted.read_text(encoding="utf-8")

    scaled = tmp_path / "scaled.srt"
    result = runner.invoke(
        app,
        ["subtitle", "scale", str(srt), "-o", str(scaled), "--factor", "2", "--json"],
    )
    assert result.exit_code == 0
    assert "00:00:02,000 --> 00:00:04,000" in scaled.read_text(encoding="utf-8")

    vtt = tmp_path / "converted.vtt"
    result = runner.invoke(
        app, ["subtitle", "convert", str(srt), "-o", str(vtt), "--to", "vtt", "--json"]
    )
    assert result.exit_code == 0
    assert vtt.read_text(encoding="utf-8").startswith("WEBVTT")

    bad = tmp_path / "bad.srt"
    bad.write_text("1\n00:00:02,000 --> 00:00:01,000\nReversed\n", encoding="utf-8")
    result = runner.invoke(app, ["subtitle", "validate", str(bad), "--json"])
    assert result.exit_code == 4
    envelope = json.loads(result.stdout)
    assert envelope["status"] == "failed"
    assert envelope["data"]["ok"] is False

    ok = runner.invoke(app, ["subtitle", "validate", str(srt), "--json"])
    assert ok.exit_code == 0

    burn_out = tmp_path / "cli-burned.mp4"
    result = runner.invoke(
        app,
        [
            "subtitle",
            "burn",
            str(clip),
            str(srt),
            "-o",
            str(burn_out),
            "--style",
            "FontSize=18",
            "--json",
        ],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["command"] == "subtitle burn"
    assert burn_out.is_file()

    missing = runner.invoke(app, ["subtitle", "inspect", str(tmp_path / "nope.srt")])
    assert missing.exit_code == 3

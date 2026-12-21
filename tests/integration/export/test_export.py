"""Export transcoding integration tests."""

import json

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from kideoditor_kit.domains.export import ExportPreset, render_export
from tests.fixtures.media import make_video

runner = CliRunner()


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("media") / "clip.mp4"
    return make_video(path, duration=0.5, width=160, height=120, fps=10, audio=True)


def test_render_export_with_preset(clip, tmp_path):
    preset = ExportPreset(
        name="tiny-test",
        width=80,
        height=60,
        fit="stretch",
        video_preset="ultrafast",
        crf=32,
        audio_bitrate="64k",
    )
    out = tmp_path / "export.mp4"
    result = render_export(clip, out, preset=preset)
    info = probe(out)
    assert result.info is not None
    assert info.width == 80 and info.height == 60
    assert info.has_audio
    assert result.extra["preset"] == "tiny-test"

    planned = tmp_path / "planned.mp4"
    result = render_export(clip, planned, preset="youtube-720p", dry_run=True)
    assert result.dry_run and not planned.exists()
    assert any("scale=1280:720" in part for part in result.command)


def test_export_overwrite_refusal(clip, tmp_path):
    import shutil

    local = tmp_path / "local.mp4"
    shutil.copy(clip, local)
    with pytest.raises(ValueError, match="refusing to overwrite input"):
        render_export(local, local, preset="web-h264-720p")
    result = render_export(local, local, preset="web-h264-720p", force=True, dry_run=True)
    assert result.dry_run


def test_export_cli(clip, tmp_path):
    listing = runner.invoke(app, ["export", "list", "--json"])
    assert listing.exit_code == 0
    envelope = json.loads(listing.stdout)
    assert envelope["command"] == "export list"
    assert envelope["data"]["count"] >= 10
    names = {item["name"] for item in envelope["data"]["presets"]}
    assert "youtube-1080p" in names

    shown = runner.invoke(app, ["export", "show", "youtube-1080p", "--json"])
    assert shown.exit_code == 0
    assert json.loads(shown.stdout)["data"]["width"] == 1920

    out = tmp_path / "cli-export.mp4"
    planned = runner.invoke(
        app,
        [
            "export",
            "render",
            str(clip),
            "-o",
            str(out),
            "--preset",
            "web-h264-720p",
            "--dry-run",
            "--json",
        ],
    )
    assert planned.exit_code == 0
    data = json.loads(planned.stdout)["data"]
    assert data["dry_run"] is True and data["preset"] == "web-h264-720p"
    assert not out.exists()

    missing = runner.invoke(app, ["export", "show", "nope", "--json"])
    assert missing.exit_code == 3

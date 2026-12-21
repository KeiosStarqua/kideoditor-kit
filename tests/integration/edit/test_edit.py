"""Editing operations integration tests with tiny synthetic ffmpeg clips."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from kideoditor_kit.domains.edit import (
    concat,
    contact_sheet,
    crop,
    extract_frames,
    fade,
    flip,
    fps,
    gif,
    loop,
    remux,
    resize,
    reverse,
    rotate,
    speed,
    split,
    strip_metadata,
    thumbnail,
    trim,
)
from tests.fixtures.media import make_video

runner = CliRunner()


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("media") / "clip.mp4"
    return make_video(path, duration=0.6, width=160, height=120, fps=10, audio=True)


def test_trim_and_dry_run(clip, tmp_path):
    out = tmp_path / "trimmed.mp4"
    result = trim(clip, out, start=0.1, end=0.4)
    info = probe(out)
    assert result.dry_run is False
    assert result.info is not None
    assert info.width == 160 and info.height == 120
    assert info.duration == pytest.approx(0.3, abs=0.12)
    assert info.has_audio
    assert result.extra == {"start": 0.1, "end": 0.4, "duration": pytest.approx(0.3), "copy": False}

    planned = tmp_path / "planned.mp4"
    result = trim(clip, planned, start=0.1, end=0.4, dry_run=True)
    assert result.dry_run and not planned.exists()
    assert "-ss" in result.command and "-t" in result.command

    copied = trim(clip, tmp_path / "copy.mp4", start=0, end=0.4, copy=True)
    assert probe(copied.output).has_video


def test_transform_ops(clip, tmp_path):
    out = tmp_path / "resized.mp4"
    resize(clip, out, width=80, height=60, mode="fit")
    assert (probe(out).width, probe(out).height) == (80, 60)

    out = tmp_path / "cover.mp4"
    resize(clip, out, width=80, height=80, mode="cover")
    assert (probe(out).width, probe(out).height) == (80, 80)

    out = tmp_path / "rotated.mp4"
    rotate(clip, out, degrees=90)
    assert (probe(out).width, probe(out).height) == (120, 160)

    out = tmp_path / "cropped.mp4"
    crop(clip, out, width=80, height=60, x=10, y=10)
    assert (probe(out).width, probe(out).height) == (80, 60)

    out = tmp_path / "flipped.mp4"
    flip(clip, out, horizontal=True, vertical=True)
    assert (probe(out).width, probe(out).height) == (160, 120)


def test_playback_ops(clip, tmp_path):
    out = tmp_path / "fast.mp4"
    speed(clip, out, factor=2.0)
    assert probe(out).duration == pytest.approx(0.3, abs=0.12)

    out = tmp_path / "faded.mp4"
    fade(clip, out, fade_in=0.1, fade_out=0.1)
    assert probe(out).duration == pytest.approx(0.6, abs=0.12)

    out = tmp_path / "looped.mp4"
    loop(clip, out, times=2)
    assert probe(out).duration == pytest.approx(1.2, abs=0.2)

    out = tmp_path / "reversed.mp4"
    reverse(clip, out)
    assert probe(out).duration == pytest.approx(0.6, abs=0.12)

    out = tmp_path / "fps.mp4"
    fps(clip, out, fps=5.0)
    assert probe(out).fps == pytest.approx(5.0, abs=0.1)


def test_split_concat_remux_strip_metadata(clip, tmp_path):
    parts_dir = tmp_path / "parts"
    results = split(clip, parts_dir, at=[0.2, 0.4])
    assert len(results) == 3
    parts = [Path(result.output) for result in results]
    assert [part.name for part in parts] == [
        "clip_part01.mp4",
        "clip_part02.mp4",
        "clip_part03.mp4",
    ]
    assert all(part.is_file() for part in parts)

    joined = tmp_path / "joined.mp4"
    result = concat(parts, joined)
    assert result.info is not None and result.info.has_video
    assert probe(joined).duration == pytest.approx(0.6, abs=0.25)

    remuxed = tmp_path / "remuxed.mkv"
    remux(clip, remuxed, copy=True)
    assert probe(remuxed).has_video

    clean = tmp_path / "clean.mp4"
    strip_metadata(clip, clean)
    assert probe(clean).has_video


def test_frames_thumbnail_contact_sheet_gif(clip, tmp_path):
    frames_dir = tmp_path / "frames"
    result = extract_frames(clip, frames_dir, fps=5.0)
    files = sorted(frames_dir.glob("frame_*.png"))
    assert len(files) >= 2
    assert result.extra["count"] == len(files)
    assert "frame_%06d.png" in result.command[-1]

    thumb = tmp_path / "thumb.jpg"
    thumbnail(clip, thumb, at=0.2, width=80)
    info = probe(thumb)
    assert info.width == 80 and info.has_video

    sheet = tmp_path / "sheet.png"
    contact_sheet(clip, sheet, count=4, columns=2, width=80)
    assert sheet.is_file() and probe(sheet).has_video

    animation = tmp_path / "anim.gif"
    gif(clip, animation, duration=0.4, fps=5.0, width=80)
    assert animation.is_file() and probe(animation).duration > 0


def test_overwrite_refusal_and_force(clip, tmp_path):
    local = tmp_path / "local.mp4"
    shutil.copy(clip, local)
    with pytest.raises(ValueError, match="refusing to overwrite input"):
        crop(local, local, width=80, height=60)
    result = crop(local, local, width=80, height=60, force=True)
    assert result.output == local
    assert (probe(local).width, probe(local).height) == (80, 60)


def test_edit_cli_envelope(clip, tmp_path):
    out = tmp_path / "cli.mp4"
    result = runner.invoke(
        app,
        ["edit", "trim", str(clip), "-o", str(out), "--start", "0.1", "--end", "0.4", "--json"],
    )
    assert result.exit_code == 0, result.output
    envelope = json.loads(result.stdout)
    assert envelope["schema_version"] == "1.0"
    assert envelope["command"] == "edit trim"
    assert envelope["status"] == "ok"
    assert envelope["data"]["out"] == str(out)
    assert envelope["data"]["width"] == 160
    assert envelope["artifacts"] == [str(out)]
    assert out.is_file()

    text = runner.invoke(
        app,
        [
            "edit",
            "trim",
            str(clip),
            "-o",
            str(tmp_path / "t2.mp4"),
            "--end",
            "0.3",
            "--format",
            "text",
        ],
    )
    assert text.exit_code == 0 and "Wrote" in text.stdout
    assert "schema_version" not in text.stdout

    dry = runner.invoke(
        app,
        [
            "edit",
            "crop",
            str(clip),
            "-o",
            str(tmp_path / "nope.mp4"),
            "--width",
            "80",
            "--height",
            "60",
            "--dry-run",
            "--json",
        ],
    )
    assert dry.exit_code == 0
    data = json.loads(dry.stdout)["data"]
    assert data["dry_run"] is True
    assert not (tmp_path / "nope.mp4").exists()

    missing = runner.invoke(app, ["edit", "trim", str(tmp_path / "missing.mp4"), "-o", str(out)])
    assert missing.exit_code == 3

    fps_out = tmp_path / "cli-fps.mp4"
    fps_result = runner.invoke(
        app,
        ["edit", "fps", str(clip), "-o", str(fps_out), "--fps", "5", "--json"],
    )
    assert fps_result.exit_code == 0, fps_result.output
    assert probe(fps_out).fps == pytest.approx(5.0, abs=0.1)

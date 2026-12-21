"""Editing parameter validation unit tests (no ffmpeg required)."""

import math
from pathlib import Path

import pytest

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
    strip_metadata,
    thumbnail,
    trim,
)
from kideoditor_kit.domains.edit.operations import _atempo_chain


def test_atempo_chain_covers_factors():
    assert _atempo_chain(1.0) == [1.0]
    assert _atempo_chain(4.0) == [2.0, 2.0]
    assert _atempo_chain(0.25) == [0.5, 0.5]
    assert math.prod(_atempo_chain(3.0)) == pytest.approx(3.0)


def test_edit_validation_errors(tmp_path):
    src, out = Path("in.mp4"), Path("out.mp4")
    with pytest.raises(ValueError):
        trim(src, out, start=-1, end=2)
    with pytest.raises(ValueError):
        trim(src, out, duration=1, end=2)
    with pytest.raises(ValueError):
        crop(src, out, width=0, height=10)
    with pytest.raises(ValueError):
        crop(src, out, width=10, height=10, x=-1)
    with pytest.raises(ValueError):
        resize(src, out)
    with pytest.raises(ValueError):
        resize(src, out, width=100, mode="bad")
    with pytest.raises(ValueError):
        rotate(src, out, degrees=float("nan"))
    with pytest.raises(ValueError):
        flip(src, out, horizontal=False, vertical=False)
    with pytest.raises(ValueError):
        speed(src, out, factor=0)
    with pytest.raises(ValueError):
        speed(src, out, factor=1000)
    with pytest.raises(ValueError):
        fade(src, out)
    with pytest.raises(ValueError):
        fade(src, out, fade_in=-1)
    with pytest.raises(ValueError):
        loop(src, out, times=0)
    with pytest.raises(ValueError):
        fps(src, out, fps=0)
    with pytest.raises(ValueError):
        gif(src, out, dither="bad")
    with pytest.raises(ValueError):
        gif(src, out, fps=0)
    with pytest.raises(ValueError):
        concat([src], out)
    with pytest.raises(FileNotFoundError):
        concat([tmp_path / "a.mp4", tmp_path / "b.mp4"], tmp_path / "o.mp4")
    with pytest.raises(ValueError):
        thumbnail(src, out, at=-1)
    with pytest.raises(ValueError):
        contact_sheet(src, out, count=0)
    with pytest.raises(ValueError):
        extract_frames(src, tmp_path / "frames", pattern="frame.png")
    with pytest.raises(ValueError):
        resize(src, out, height=0)
    assert remux is not None


def test_dry_run_builds_commands(tmp_path, monkeypatch):
    # Avoid running ffmpeg for ops that do not need probing.
    src = tmp_path / "in.mp4"
    src.write_bytes(b"fake")
    out = tmp_path / "out.mp4"
    result = crop(src, out, width=100, height=80, dry_run=True)
    assert result.dry_run and result.output == out and not out.exists()
    assert any("crop=100:80" in part for part in result.command)
    assert result.artifacts == []

    result = trim(src, out, start=0, end=1, dry_run=True)
    assert "-ss" in result.command and "-t" in result.command
    result = trim(src, out, start=0, end=1, copy=True, dry_run=True)
    assert "copy" in result.command
    result = speed(src, out, factor=2, dry_run=True)
    assert any("setpts" in part for part in result.command)
    result = resize(src, out, width=200, height=100, mode="cover", dry_run=True)
    assert any("crop=200:100" in part for part in result.command)
    result = flip(src, out, horizontal=True, vertical=True, dry_run=True)
    assert any("hflip,vflip" in part for part in result.command)
    result = loop(src, out, times=3, dry_run=True)
    assert "2" in result.command
    result = reverse(src, out, dry_run=True)
    assert "reverse" in result.command and "areverse" in result.command
    result = fps(src, out, fps=24, dry_run=True)
    assert any("fps=24" in part for part in result.command)
    result = remux(src, out, copy=True, dry_run=True)
    assert "copy" in result.command
    result = strip_metadata(src, out, dry_run=True)
    assert "-map_metadata" in result.command
    result = gif(src, out.with_suffix(".gif"), duration=1, dry_run=True)
    assert any("palettegen" in part for part in result.command)


def test_dry_run_refuses_in_place(tmp_path):
    src = tmp_path / "in.mp4"
    src.write_bytes(b"fake")
    with pytest.raises(ValueError, match="refusing to overwrite input"):
        crop(src, src, width=100, height=80, dry_run=True)
    result = crop(src, src, width=100, height=80, dry_run=True, force=True)
    assert result.dry_run

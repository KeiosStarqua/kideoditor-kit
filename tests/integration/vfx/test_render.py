"""FFmpeg-backed VFX render tests with tiny synthetic clips."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.core.ffmpeg import probe
from kideoditor_kit.domains.vfx import (
    apply_chain,
    apply_filter,
    black_and_white,
    blur,
    color,
    curves,
    denoise,
    echo,
    edge_detect,
    glitch,
    grain,
    interpolate,
    key_background,
    negate,
    pixelate,
    posterize,
    sepia,
    sharpen,
    stabilize,
    vhs,
    vignette,
    zoom_pan,
)
from tests.fixtures.media import make_video

PRESETS = [
    "cinematic",
    "teal-orange",
    "warm-film",
    "cold-noir",
    "vintage",
    "black-and-white",
    "dreamy",
    "vhs",
]


def _clip(tmp_path: Path, name: str = "src.mp4", duration: float = 0.5) -> Path:
    return make_video(tmp_path / name, duration=duration, width=160, height=120, fps=10)


def test_color_render_preserves_dimensions_and_audio(tmp_path: Path) -> None:
    src = _clip(tmp_path)
    out = tmp_path / "color.mp4"
    result = color(src, out, contrast=1.1, brightness=0.02, temperature=5000)
    assert result.output == out
    assert out.is_file()
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio


def test_blur_and_pixelate_preserve_dimensions(tmp_path: Path) -> None:
    src = _clip(tmp_path)
    blurred = tmp_path / "blur.mp4"
    blur(src, blurred, sigma=3)
    assert probe(blurred).resolution == "160x120"
    pixelated = tmp_path / "pixel.mp4"
    pixelate(src, pixelated, size=12)
    assert probe(pixelated).resolution == "160x120"


def test_zoom_pan_output_dimensions(tmp_path: Path) -> None:
    src = _clip(tmp_path)
    out = tmp_path / "zoom.mp4"
    zoom_pan(src, out, start_zoom=1.0, end_zoom=1.3, duration=0.5)
    assert out.is_file()
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.duration > 0.2


def test_key_background_runs_and_keeps_audio(tmp_path: Path) -> None:
    src = make_video(tmp_path / "green.mp4", duration=0.5, color="green")
    out = tmp_path / "keyed.mp4"
    key_background(src, out, key_color="0x00ff00", background="black")
    assert out.is_file()
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio


def test_dry_run_does_not_create_output(tmp_path: Path) -> None:
    src = _clip(tmp_path)
    out = tmp_path / "planned.mp4"
    result = color(src, out, dry_run=True)
    assert result.dry_run is True
    assert "-vf" in result.command
    assert result.output == out
    assert not out.exists()


def test_source_overwrite_refusal_and_force(tmp_path: Path) -> None:
    src = _clip(tmp_path, name="work.mp4")
    with pytest.raises(ValueError):
        color(src, src)
    result = color(src, src, contrast=1.05, force=True)
    assert result.output == src
    assert src.is_file()
    info = probe(src)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio


@pytest.mark.parametrize("preset", PRESETS)
def test_bundled_preset_chain_renders(tmp_path: Path, preset: str) -> None:
    src = _clip(tmp_path, duration=0.3)
    out = tmp_path / f"{preset}.mp4"
    result = apply_chain(src, out, preset=preset)
    assert result.extra["filters"]
    assert out.is_file()
    assert probe(out).resolution == "160x120"


@pytest.mark.parametrize(
    "func",
    [
        apply_filter,
        curves,
        sharpen,
        vignette,
        grain,
        edge_detect,
        posterize,
        sepia,
        negate,
        black_and_white,
        denoise,
        glitch,
        vhs,
        stabilize,
        interpolate,
        echo,
    ],
)
def test_curated_filters_render(tmp_path: Path, func) -> None:
    src = _clip(tmp_path, duration=0.3)
    out = tmp_path / f"{func.__name__}.mp4"
    if func is apply_filter:
        func(src, out, "eq=contrast=1.05,vignette")
    elif func is curves:
        func(src, out, master="0/0 0.5/0.55 1/1")
    elif func is interpolate:
        func(src, out, fps=20.0)
    else:
        func(src, out)
    assert out.is_file()
    assert probe(out).resolution == "160x120"

"""Pure filter-builder tests for the VFX domain (no ffmpeg)."""

from __future__ import annotations

import pytest

from kideoditor_kit.domains.vfx import (
    apply_filter_expr,
    black_and_white_filter,
    blur_filter,
    color_filter,
    curves_filter,
    denoise_filter,
    echo_filter,
    edge_detect_filter,
    glitch_filter,
    grain_filter,
    interpolate_filter,
    key_background_filter,
    lut_filter,
    negate_filter,
    pixelate_filter,
    posterize_filter,
    sepia_filter,
    sharpen_filter,
    stabilize_filter,
    vhs_filter,
    vignette_filter,
    zoom_pan_filter,
)


def test_color_filter_defaults_and_extras() -> None:
    assert color_filter() == "eq=brightness=0:contrast=1:saturation=1:gamma=1"
    out = color_filter(
        brightness=0.1, contrast=1.2, saturation=0.8, gamma=1.1, hue_deg=15, temperature=5000
    )
    assert "eq=brightness=0.1:contrast=1.2:saturation=0.8:gamma=1.1" in out
    assert "hue=h=15" in out
    assert "colortemperature=temperature=5000" in out


@pytest.mark.parametrize(
    "kwargs",
    [
        {"brightness": 1.5},
        {"contrast": 0},
        {"saturation": -1},
        {"gamma": 0},
        {"temperature": 500},
        {"temperature": 50000},
        {"hue_deg": float("nan")},
    ],
)
def test_color_filter_validation(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        color_filter(**kwargs)


def test_curves_filter_preset_and_points() -> None:
    assert curves_filter(preset="vintage") == "curves=preset=vintage"
    assert curves_filter(master="0/0 0.5/0.6 1/1") == "curves=master='0/0 0.5/0.6 1/1'"
    assert curves_filter(red=["0/0", "1/0.9"]) == "curves=red='0/0 1/0.9'"
    with pytest.raises(ValueError):
        curves_filter()
    with pytest.raises(ValueError):
        curves_filter(preset="not_a_preset")
    with pytest.raises(ValueError):
        curves_filter(master="0/0 bad")
    with pytest.raises(ValueError):
        curves_filter(master="0/0 1/2")


def test_lut_filter_quotes_path() -> None:
    out = lut_filter("/tmp/my lut.cube")
    assert out.startswith("lut3d=file=")
    assert "my lut.cube" in out


def test_blur_filter_variants() -> None:
    assert blur_filter(sigma=2) == "gblur=sigma=2"
    assert blur_filter(kind="box", sigma=3) == "boxblur=luma_radius=3:luma_power=1"
    assert blur_filter(kind="box", radius=7) == "boxblur=luma_radius=7:luma_power=1"
    with pytest.raises(ValueError):
        blur_filter(sigma=0)
    with pytest.raises(ValueError):
        blur_filter(kind="motion")
    with pytest.raises(ValueError):
        blur_filter(kind="box", radius=0)


def test_scalar_filter_builders() -> None:
    assert sharpen_filter(amount=1.5) == "unsharp=5:5:1.5"
    assert vignette_filter() == "vignette"
    assert vignette_filter(angle=0.5) == "vignette=angle=0.5"
    assert grain_filter(strength=12, seed=3) == "noise=alls=12:allf=t+u:all_seed=3"
    assert grain_filter(strength=12, seed=3, temporal=False) == "noise=alls=12:allf=u:all_seed=3"
    assert pixelate_filter(size=8) == "pixelize=width=8:height=8:mode=avg"
    assert edge_detect_filter(low=0.2, high=0.5) == "edgedetect=low=0.2:high=0.5"
    assert posterize_filter(levels=8).startswith("lutrgb=r=")
    assert "colorchannelmixer" in sepia_filter()
    assert negate_filter() == "negate"
    assert black_and_white_filter() == "hue=s=0"
    assert denoise_filter(strength=2.5) == "hqdn3d=2.5:2.5:2.5:2.5"


@pytest.mark.parametrize(
    ("func", "kwargs"),
    [
        (sharpen_filter, {"amount": 0}),
        (vignette_filter, {"angle": -1}),
        (grain_filter, {"strength": 101}),
        (grain_filter, {"seed": -1}),
        (pixelate_filter, {"size": 0}),
        (edge_detect_filter, {"low": 0.8, "high": 0.2}),
        (edge_detect_filter, {"low": -0.1}),
        (posterize_filter, {"levels": 1}),
        (posterize_filter, {"levels": 257}),
        (denoise_filter, {"strength": 0}),
    ],
)
def test_scalar_filter_validation(func, kwargs) -> None:
    with pytest.raises(ValueError):
        func(**kwargs)


def test_glitch_and_vhs_filter_builders() -> None:
    glitch = glitch_filter(strength=1.0, seed=2)
    assert glitch.startswith("rgbashift=")
    assert "all_seed=2" in glitch
    assert "eq=contrast=" in glitch
    vhs = vhs_filter(strength=1.0)
    assert vhs.startswith("gblur=sigma=")
    assert "chromashift=" in vhs
    assert "curves=master=" in vhs
    for func in (glitch_filter, vhs_filter):
        with pytest.raises(ValueError):
            func(strength=0)
        with pytest.raises(ValueError):
            func(strength=10)


def test_zoom_pan_filter_expression_and_validation() -> None:
    out = zoom_pan_filter(
        start_zoom=1.0,
        end_zoom=1.3,
        x="left",
        y="bottom",
        width=160,
        height=120,
        fps=10,
        total_frames=11,
    )
    assert "zoompan=z='" in out
    assert "x='0'" in out
    assert "y='ih-(ih/zoom)'" in out
    assert "d=1:s=160x120:fps=10" in out
    assert zoom_pan_filter(
        start_zoom=1.2, end_zoom=1.2, width=160, height=120, fps=10, total_frames=5
    ).startswith("zoompan=z='1.2'")
    with pytest.raises(ValueError):
        zoom_pan_filter(start_zoom=0.5, end_zoom=1.3, width=160, height=120, fps=10, total_frames=5)
    with pytest.raises(ValueError):
        zoom_pan_filter(end_zoom=0.9, width=160, height=120, fps=10, total_frames=5)
    with pytest.raises(ValueError):
        zoom_pan_filter(x="middle", width=160, height=120, fps=10, total_frames=5)
    with pytest.raises(ValueError):
        zoom_pan_filter(width=0, height=120, fps=10, total_frames=5)


def test_stabilize_interpolate_echo_builders() -> None:
    assert stabilize_filter(rx=8, ry=12) == "deshake=rx=8:ry=12"
    assert interpolate_filter(fps=30, mode="blend") == "minterpolate=fps=30:mi_mode=blend"
    assert echo_filter(frames=3, decay=0.5) == "tmix=frames=3:weights='1 0.5 0.25'"
    with pytest.raises(ValueError):
        stabilize_filter(rx=0)
    with pytest.raises(ValueError):
        interpolate_filter(fps=0)
    with pytest.raises(ValueError):
        interpolate_filter(mode="dup")
    with pytest.raises(ValueError):
        echo_filter(frames=1)
    with pytest.raises(ValueError):
        echo_filter(decay=0)


def test_key_background_filter_and_validation() -> None:
    out = key_background_filter(
        key_color="0x00ff00",
        background="black",
        similarity=0.1,
        blend=0.2,
        width=160,
        height=120,
        fps=10,
        duration=1.0,
    )
    assert "[0:v]chromakey=color=0x00ff00:similarity=0.1:blend=0.2" in out
    assert "color=c=black:s=160x120:r=10:d=1[bg]" in out
    assert out.endswith("[bg][keyed]overlay=shortest=1,format=yuv420p[outv]")
    with pytest.raises(ValueError):
        key_background_filter(similarity=1.5, width=160, height=120, fps=10, duration=1.0)
    with pytest.raises(ValueError):
        key_background_filter(blend=-0.1, width=160, height=120, fps=10, duration=1.0)
    with pytest.raises(ValueError):
        key_background_filter(key_color="", width=160, height=120, fps=10, duration=1.0)
    with pytest.raises(ValueError):
        key_background_filter(duration=0, width=160, height=120, fps=10)


def test_apply_filter_expr_validation() -> None:
    assert apply_filter_expr("  eq=contrast=1.1  ") == "eq=contrast=1.1"
    for bad in ("", "   ", "eq=1\nvignette", None):
        with pytest.raises(ValueError):
            apply_filter_expr(bad)

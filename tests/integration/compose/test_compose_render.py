"""Integration tests for compositing renders and dry-run plans."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.core.ffmpeg import probe
from kideoditor_kit.domains.compose import (
    overlay,
    stack,
    text,
    title_card,
    transition,
    watermark,
)
from tests.fixtures.media import make_image, make_video, probe_duration


def test_overlay_image_and_video(tmp_path: Path) -> None:
    base = make_video(tmp_path / "base.mp4", duration=0.6, audio=True)
    image = make_image(tmp_path / "logo.png", width=40, height=30)
    out_img = tmp_path / "overlay_img.mp4"
    result = overlay(base, out_img, image, x=10, y=10, scale_width=30, opacity=0.5)
    info = probe(out_img)
    assert result.info is not None
    assert result.output == out_img
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio
    assert result.artifacts == [str(out_img)]

    other = make_video(tmp_path / "other.mp4", duration=0.4, color="red", audio=False)
    out_vid = tmp_path / "overlay_vid.mp4"
    overlay(base, out_vid, other, x=20, y=20, start=0.1, end=0.5)
    info2 = probe(out_vid)
    assert (info2.width, info2.height) == (160, 120)
    assert probe_duration(out_vid) == pytest.approx(0.6, abs=0.15)


def test_watermark_corners_dry_run_and_render(tmp_path: Path) -> None:
    base = make_video(tmp_path / "base.mp4", duration=0.5)
    image = make_image(tmp_path / "logo.png", width=32, height=24)
    for position, expected in (
        ("top-left", ("overlay=20:20",)),
        ("top-right", ("overlay=W-w-20:20",)),
        ("bottom-left", ("overlay=20:H-h-20",)),
        ("bottom-right", ("overlay=W-w-20:H-h-20",)),
        ("center", ("overlay=(W-w)/2:(H-h)/2",)),
    ):
        plan = watermark(base, tmp_path / "plan.mp4", image, position=position, dry_run=True)
        joined = " ".join(plan.command)
        assert expected[0] in joined
        assert plan.dry_run
        assert not (tmp_path / "plan.mp4").exists()

    out = tmp_path / "watermark.mp4"
    watermark(base, out, image, position="bottom-right", margin=8, width=24)
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio


def test_stack_hstack_vstack_grid_dims(tmp_path: Path) -> None:
    a = make_video(tmp_path / "a.mp4", duration=0.4, width=160, height=120)
    b = make_video(tmp_path / "b.mp4", duration=0.4, width=80, height=60)
    c = make_video(tmp_path / "c.mp4", duration=0.4, width=120, height=90)

    out_h = tmp_path / "h.mp4"
    stack([a, b], out_h, layout="hstack")
    info_h = probe(out_h)
    assert (info_h.width, info_h.height) == (320, 120)
    assert not info_h.has_audio

    out_v = tmp_path / "v.mp4"
    stack([a, b], out_v, layout="vstack")
    info_v = probe(out_v)
    assert (info_v.width, info_v.height) == (160, 240)

    out_g = tmp_path / "g.mp4"
    stack([a, b, c], out_g, layout="grid", columns=2)
    info_g = probe(out_g)
    assert (info_g.width, info_g.height) == (320, 240)


def test_transition_render_and_dry_run(tmp_path: Path) -> None:
    a = make_video(tmp_path / "a.mp4", duration=0.5, color="red")
    b = make_video(tmp_path / "b.mp4", duration=0.5, color="blue")

    plan = transition(a, b, tmp_path / "plan.mp4", type="dissolve", duration=0.2, dry_run=True)
    assert plan.dry_run
    joined = " ".join(plan.command)
    assert "xfade=transition=dissolve:duration=0.200000:offset=0.300000" in joined
    assert "acrossfade=d=0.200000" in joined
    assert not (tmp_path / "plan.mp4").exists()

    out = tmp_path / "transition.mp4"
    result = transition(a, b, out, type="wipeleft", duration=0.2)
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio
    assert probe_duration(out) == pytest.approx(0.8, abs=0.15)
    assert result.info is not None


def test_transition_without_matching_audio_drops_audio(tmp_path: Path) -> None:
    a = make_video(tmp_path / "a.mp4", duration=0.5, audio=True)
    b = make_video(tmp_path / "b.mp4", duration=0.5, audio=False)
    out = tmp_path / "silent.mp4"
    transition(a, b, out, type="fade", duration=0.2)
    info = probe(out)
    assert not info.has_audio
    assert probe_duration(out) == pytest.approx(0.8, abs=0.15)


def test_transition_validation_probed(tmp_path: Path) -> None:
    a = make_video(tmp_path / "a.mp4", duration=0.5)
    b = make_video(tmp_path / "b.mp4", duration=0.5)
    with pytest.raises(ValueError):
        transition(a, b, tmp_path / "x.mp4", duration=0.1, offset=0.6)
    with pytest.raises(ValueError):
        transition(a, b, tmp_path / "x.mp4", duration=0.1, offset=-0.1)


def test_text_render_preserves_audio(tmp_path: Path) -> None:
    src = make_video(tmp_path / "src.mp4", duration=0.5)
    out = tmp_path / "text.mp4"
    result = text(
        src,
        out,
        text='Hi: it\'s 50% [ok], a;b "q"',
        position="bottom-right",
        box=True,
        border_width=2,
        start=0.1,
        end=0.4,
    )
    info = probe(out)
    assert (info.width, info.height) == (160, 120)
    assert info.has_audio
    assert result.info is not None


def test_title_card_render_dims_and_duration(tmp_path: Path) -> None:
    out = tmp_path / "card.mp4"
    result = title_card(
        out,
        text="Title Card",
        width=320,
        height=180,
        duration=0.6,
        background="navy",
        font_size=32,
        fps=15.0,
    )
    info = probe(out)
    assert (info.width, info.height) == (320, 180)
    assert not info.has_audio
    assert info.fps == pytest.approx(15.0, abs=0.5)
    assert probe_duration(out) == pytest.approx(0.6, abs=0.15)
    assert result.info is not None


def test_source_overwrite_refusal_without_force(tmp_path: Path) -> None:
    src = make_video(tmp_path / "src.mp4", duration=0.4)
    image = make_image(tmp_path / "i.png")
    with pytest.raises(ValueError):
        watermark(src, src, image, dry_run=True)
    with pytest.raises(ValueError):
        overlay(src, src, image, dry_run=True)
    with pytest.raises(FileNotFoundError):
        stack([src, tmp_path / "missing.mp4"], tmp_path / "o.mp4")
    with pytest.raises(ValueError):
        stack([src, src], src, dry_run=True)
    with pytest.raises(ValueError):
        text(src, src, text="Hi", dry_run=True)

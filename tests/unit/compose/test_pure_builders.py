"""Pure unit tests for compositing expression/filter builders and validation."""

from __future__ import annotations

import pytest

from kideoditor_kit.domains.compose import (
    TRANSITIONS,
    build_drawtext_filter,
    overlay,
    position_expression,
    stack,
    text,
    title_card,
    transition,
    watermark,
)


def test_position_expression_corners() -> None:
    assert position_expression("top-left", 20) == ("20", "20")
    assert position_expression("top-right", 20) == ("W-w-20", "20")
    assert position_expression("bottom-left", 20) == ("20", "H-h-20")
    assert position_expression("bottom-right", 20) == ("W-w-20", "H-h-20")
    assert position_expression("bottom-right", 0) == ("W-w-0", "H-h-0")
    assert position_expression("center", 20) == ("(W-w)/2", "(H-h)/2")
    with pytest.raises(ValueError):
        position_expression("nowhere")
    with pytest.raises(ValueError):
        position_expression("center", -1)
    with pytest.raises(ValueError):
        position_expression("center", True)  # type: ignore[arg-type]


def test_build_drawtext_filter_positions_and_enable() -> None:
    f = build_drawtext_filter("Hello")
    assert f.startswith("drawtext=text=Hello:")
    assert "expansion=none" in f
    assert "fontsize=48" in f
    assert "fontcolor=white" in f
    assert "x=(w-text_w)/2" in f
    assert "y=(h-text_h)/2" in f

    assert "x=40:y=40" in build_drawtext_filter("Hi", position="top-left")
    assert "y=h-text_h-40" in build_drawtext_filter("Hi", position="bottom")
    assert "x=w-text_w-40" in build_drawtext_filter("Hi", position="top-right")
    assert "x=12" in build_drawtext_filter("Hi", x=12)
    assert "y=99" in build_drawtext_filter("Hi", y="99")

    assert "enable='between(t,1.000000,2.500000)'" in build_drawtext_filter(
        "Hi", start=1.0, end=2.5
    )
    assert "enable='gte(t,0.500000)'" in build_drawtext_filter("Hi", start=0.5)
    assert "enable='lte(t,2.000000)'" in build_drawtext_filter("Hi", end=2.0)
    assert "enable=" not in build_drawtext_filter("Hi")


def test_build_drawtext_filter_escapes_text() -> None:
    f = build_drawtext_filter('Hi: it\'s 50% [ok], a;b=c "q"')
    # colons, quotes, percent, commas, brackets and semicolons all escaped
    assert "\\:" in f
    assert "\\'" in f
    assert "\\%" in f
    assert "\\," in f
    assert "\\[" in f
    assert "\\]" in f
    assert "\\;" in f
    assert '\\"' in f
    assert ":expansion=none:" in f


def test_build_drawtext_filter_box_border_font(tmp_path) -> None:
    font = tmp_path / "font.ttf"
    font.write_bytes(b"")
    f = build_drawtext_filter(
        "Hi",
        box=True,
        box_color="black@0.4",
        box_border=8,
        border_width=3,
        border_color="red",
        font=font,
    )
    assert "box=1" in f
    assert "boxcolor=black@0.4" in f
    assert "boxborderw=8" in f
    assert "borderw=3" in f
    assert "bordercolor=red" in f
    assert "fontfile='" in f
    assert str(font.resolve()) in f

    no_box = build_drawtext_filter("Hi")
    assert "box=1" not in no_box
    assert "borderw=" not in no_box

    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", font=tmp_path / "missing.ttf")


def test_build_drawtext_filter_validation() -> None:
    with pytest.raises(ValueError):
        build_drawtext_filter("")
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", position="nowhere")
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", font_size=0)
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", border_width=-1)
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", box_border=-1)
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", start=2.0, end=1.0)
    with pytest.raises(ValueError):
        build_drawtext_filter("Hi", font_color=" ")


def test_transitions_membership() -> None:
    for name in (
        "fade",
        "fadeblack",
        "fadewhite",
        "dissolve",
        "wipeleft",
        "circlecrop",
        "pixelize",
        "diagtl",
        "hlslice",
        "hblur",
        "squeezeh",
        "squeezev",
    ):
        assert name in TRANSITIONS
    assert isinstance(TRANSITIONS, frozenset)


def test_render_validation_errors(tmp_path) -> None:
    src = tmp_path / "src.mp4"
    img = tmp_path / "img.png"
    out = tmp_path / "out.mp4"

    with pytest.raises(ValueError):
        overlay(src, out, img, x=1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        overlay(src, out, img, y=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        overlay(src, out, img, scale_width=0)
    with pytest.raises(ValueError):
        overlay(src, out, img, opacity=1.5)
    with pytest.raises(ValueError):
        overlay(src, out, img, opacity=-0.1)
    with pytest.raises(ValueError):
        overlay(src, out, img, key_similarity=2.0)
    with pytest.raises(ValueError):
        overlay(src, out, img, key_color=" ")
    with pytest.raises(ValueError):
        overlay(src, out, img, start=2.0, end=1.0)
    with pytest.raises(ValueError):
        overlay(src, out, img, start=-1.0)

    with pytest.raises(ValueError):
        watermark(src, out, img, position="middle")
    with pytest.raises(ValueError):
        watermark(src, out, img, margin=-1)
    with pytest.raises(ValueError):
        watermark(src, out, img, opacity=2.0)

    with pytest.raises(ValueError):
        stack([src], out)
    with pytest.raises(ValueError):
        stack([src, img], out, layout="diagonal")
    with pytest.raises(ValueError):
        stack([src, img], out, columns=0)
    with pytest.raises(ValueError):
        stack([src, img], out, background=" ")

    with pytest.raises(ValueError):
        transition(src, img, out, type="woosh")
    with pytest.raises(ValueError):
        transition(src, img, out, duration=0)
    with pytest.raises(ValueError):
        transition(src, img, out, duration=-1)

    with pytest.raises(ValueError):
        text(src, out, text="")
    with pytest.raises(ValueError):
        text(src, out, text="Hi", position="nowhere")

    with pytest.raises(ValueError):
        title_card(out, text="")
    with pytest.raises(ValueError):
        title_card(out, text="Hi", width=0)
    with pytest.raises(ValueError):
        title_card(out, text="Hi", height=-1)
    with pytest.raises(ValueError):
        title_card(out, text="Hi", duration=0)
    with pytest.raises(ValueError):
        title_card(out, text="Hi", fps=0)
    with pytest.raises(ValueError):
        title_card(out, text="Hi", background=" ")


def test_dry_run_plans_without_ffmpeg(tmp_path) -> None:
    src = tmp_path / "src.mp4"
    img = tmp_path / "img.png"
    out = tmp_path / "out.mp4"

    r = overlay(
        src,
        out,
        img,
        x=4,
        y=-2,
        scale_width=80,
        opacity=0.5,
        key_color="green",
        key_similarity=0.2,
        start=0.5,
        end=2.0,
        dry_run=True,
    )
    cmd = " ".join(r.command)
    assert r.dry_run and r.info is None and r.output == out
    assert "-filter_complex" in r.command
    assert "scale=80:-1" in cmd
    assert "chromakey=green:0.2:0" in cmd
    assert "colorchannelmixer=aa=0.5" in cmd
    assert "overlay=4:-2:enable='between(t,0.500000,2.000000)'" in cmd
    assert "-map [v]" in cmd or "-map [v]" in " ".join(r.command)
    assert "0:a?" in r.command
    assert not out.exists()

    w = watermark(
        src, out, img, position="top-right", margin=12, width=64, opacity=0.75, dry_run=True
    )
    wcmd = " ".join(w.command)
    assert "overlay=W-w-12:12" in wcmd
    assert "scale=64:-1" in wcmd
    assert "colorchannelmixer=aa=0.75" in wcmd

    t = text(
        src, out, text="Hello", position="bottom", box=True, border_width=2, start=0.5, dry_run=True
    )
    assert "-vf" in t.command
    assert "-an" not in t.command
    assert "drawtext=" in " ".join(t.command)

    c = title_card(out, text="Title", width=320, height=180, duration=1.5, fps=12.0, dry_run=True)
    ccmd = " ".join(c.command)
    assert "color=c=black:s=320x180:r=12.000000:d=1.500000" in ccmd
    assert "-an" in c.command
    assert "drawtext=" in ccmd
    assert not out.exists()

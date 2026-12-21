"""Subtitle parsing, formatting, retiming and validation tests."""

import pytest

from kideoditor_kit.domains.subtitles import (
    Cue,
    convert_subtitles,
    detect_subtitle_format,
    format_srt,
    format_timestamp,
    format_vtt,
    load_subtitles,
    parse_srt,
    parse_timestamp,
    parse_vtt,
    save_subtitles,
    scale_subtitles,
    shift_subtitles,
    validate_subtitles,
)

SRT = """1
00:00:01,000 --> 00:00:03,500
Hello world
second line

2
00:00:04,000 --> 00:00:05,000
Bye
"""

VTT = """WEBVTT

NOTE this is a comment

cue-1
00:00:01.000 --> 00:00:03.500 align:start
Hello world

00:04.000 --> 00:05.000
Bye
"""


def test_timestamp_parse_and_format():
    assert parse_timestamp("00:00:01,500") == 1.5
    assert parse_timestamp("01:02:03.250") == pytest.approx(3723.25)
    assert parse_timestamp("02:03.5") == 123.5
    assert format_timestamp(1.5) == "00:00:01,500"
    assert format_timestamp(3723.25, sep=".") == "01:02:03.250"
    assert format_timestamp(65.0, include_hours=False) == "01:05,000"
    with pytest.raises(ValueError):
        parse_timestamp("")
    with pytest.raises(ValueError):
        parse_timestamp("1:2:3:4")
    with pytest.raises(ValueError):
        format_timestamp(float("nan"))


def test_parse_and_format_roundtrip():
    cues = parse_srt(SRT)
    assert len(cues) == 2
    assert cues[0] == Cue(1.0, 3.5, "Hello world\nsecond line")
    assert cues[1].text == "Bye"
    assert format_srt(cues) == SRT
    assert parse_srt("\ufeff" + SRT.replace("\n", "\r\n")) == cues

    vtt_cues = parse_vtt(VTT)
    assert len(vtt_cues) == 2
    assert vtt_cues[0].start == 1.0 and vtt_cues[0].end == 3.5
    assert vtt_cues[1].start == 4.0 and vtt_cues[1].text == "Bye"
    rendered = format_vtt(vtt_cues)
    assert rendered.startswith("WEBVTT\n")
    assert parse_vtt(rendered) == vtt_cues

    with pytest.raises(ValueError):
        parse_srt("1\nnot a timing line\ntext")
    with pytest.raises(ValueError):
        parse_srt("1\nbad --> also-bad\ntext")
    assert parse_srt("") == []
    assert parse_vtt("WEBVTT\n") == []


def test_detect_load_save_convert(tmp_path):
    srt_path = tmp_path / "subs.srt"
    assert save_subtitles(parse_srt(SRT), srt_path) == srt_path
    assert load_subtitles(srt_path) == parse_srt(SRT)
    assert detect_subtitle_format(srt_path, SRT) == "srt"
    assert detect_subtitle_format("caption.vtt", "anything") == "vtt"
    assert detect_subtitle_format("subtitles.txt", "WEBVTT\n") == "vtt"

    vtt_path = tmp_path / "subs.vtt"
    convert_subtitles(srt_path, vtt_path)
    assert vtt_path.read_text(encoding="utf-8").startswith("WEBVTT")
    assert load_subtitles(vtt_path)[0].text == "Hello world\nsecond line"

    explicit = tmp_path / "output.txt"
    save_subtitles([Cue(0, 1, "hi")], explicit, fmt="vtt")
    assert explicit.read_text(encoding="utf-8").startswith("WEBVTT")
    with pytest.raises(ValueError):
        save_subtitles([], explicit, fmt="ass")
    with pytest.raises(FileNotFoundError):
        load_subtitles(tmp_path / "missing.srt")


def test_shift_and_scale_subtitles():
    cues = [Cue(1.0, 2.0, "a"), Cue(5.0, 6.0, "b")]
    shifted = shift_subtitles(cues, 2.5)
    assert [(c.start, c.end) for c in shifted] == [(3.5, 4.5), (7.5, 8.5)]
    earlier = shift_subtitles(cues, -1.5)
    assert [(c.start, c.end) for c in earlier] == [(0.0, 0.5), (3.5, 4.5)]
    dropped = shift_subtitles(cues, -10)
    assert dropped == []
    clamped = shift_subtitles(cues, -5.5)
    assert [(c.start, c.end) for c in clamped] == [(0.0, 0.5)]
    with pytest.raises(ValueError):
        shift_subtitles(cues, float("inf"))

    scaled = scale_subtitles(cues, 2.0)
    assert [(c.start, c.end) for c in scaled] == [(2.0, 4.0), (10.0, 12.0)]
    anchored = scale_subtitles(cues, 0.5, origin=1.0)
    assert [(c.start, c.end) for c in anchored] == [(1.0, 1.5), (3.0, 3.5)]
    assert [c.text for c in anchored] == ["a", "b"]
    with pytest.raises(ValueError):
        scale_subtitles(cues, 0)
    with pytest.raises(ValueError):
        scale_subtitles(cues, float("nan"))
    with pytest.raises(ValueError):
        scale_subtitles(cues, 2.0, origin=float("inf"))


def test_validate_subtitles_issues():
    ok = validate_subtitles([Cue(0, 1, "one"), Cue(1, 2, "two")])
    assert ok["ok"] is True and ok["issues"] == []
    assert ok["count"] == 2 and ok["duration"] == 2.0

    bad = validate_subtitles(
        [
            Cue(2, 1, "reversed"),
            Cue(-1, 0.5, "negative"),
            Cue(0, 0.02, ""),
            Cue(0.1, 70, "overlap long"),
        ]
    )
    assert bad["ok"] is False
    codes = {issue["code"] for issue in bad["issues"]}
    assert {"CUE_TIMING", "NEGATIVE_TIME", "OVERLAP", "EMPTY_TEXT", "LONG_CUE"} <= codes
    errors = [issue for issue in bad["issues"] if issue["severity"] == "error"]
    assert {issue["code"] for issue in errors} == {"CUE_TIMING", "NEGATIVE_TIME"}
    empty = validate_subtitles([])
    assert empty["ok"] is True
    assert empty["issues"][0]["code"] == "EMPTY"
    assert validate_subtitles([Cue(0, float("nan"), "x")])["ok"] is False

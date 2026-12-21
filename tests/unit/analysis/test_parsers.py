"""Unit tests for pure ffmpeg log parsers."""

from __future__ import annotations

import math

from kideoditor_kit.domains.analysis.parsers import (
    parse_blackdetect_output,
    parse_ebur128_output,
    parse_freeze_output,
    parse_psnr_output,
    parse_scene_output,
    parse_silence_output,
    parse_ssim_output,
)


def test_parse_scene_output_sorted_unique() -> None:
    text = """
frame= 3 fps=0.0 q=-0.0 size=N/A time=00:00:00.30 bitrate=N/A speed=1x
[Parsed_showinfo_1 @ 0x1] n:   3 pts:   3072 pts_time:0.5     pos: 1 fmt:yuv420p
[Parsed_showinfo_1 @ 0x1] n:   6 pts:   6144 pts_time:1.0     pos: 2 fmt:yuv420p
[Parsed_showinfo_1 @ 0x1] n:   9 pts:   9216 pts_time:0.5     pos: 3 fmt:yuv420p
[Parsed_showinfo_1 @ 0x1] config in time_base: 1/10240
"""
    assert parse_scene_output(text) == [0.5, 1.0]


def test_parse_scene_output_empty() -> None:
    assert parse_scene_output("") == []
    assert parse_scene_output("no scene output here") == []


def test_parse_blackdetect_multiple_and_incomplete() -> None:
    text = """
[blackdetect @ 0x1] black_start:0 black_end:0.5 black_duration:0.5
[blackdetect @ 0x1] black_start:1.25 black_end:2.0 black_duration:0.75
[blackdetect @ 0x2] black_start:3.5
"""
    events = parse_blackdetect_output(text)
    assert events == [
        {"start": 0.0, "end": 0.5, "duration": 0.5},
        {"start": 1.25, "end": 2.0, "duration": 0.75},
        {"start": 3.5, "end": None, "duration": None},
    ]


def test_parse_blackdetect_empty() -> None:
    assert parse_blackdetect_output("nothing") == []


def test_parse_freeze_lines_paired() -> None:
    text = """
[freezedetect @ 0x1] lavfi.freezedetect.freeze_start: 0
[freezedetect @ 0x1] lavfi.freezedetect.freeze_duration: 0.5
[freezedetect @ 0x1] lavfi.freezedetect.freeze_end: 0.5
[freezedetect @ 0x1] lavfi.freezedetect.freeze_start: 1.0
"""
    assert parse_freeze_output(text) == [
        {"start": 0.0, "end": 0.5, "duration": 0.5},
        {"start": 1.0, "end": None, "duration": None},
    ]


def test_parse_freeze_single_line_variant() -> None:
    text = "[freezedetect @ 0x1] freeze_start: 0.25 | freeze_end: 1.5 | freeze_duration: 1.25"
    assert parse_freeze_output(text) == [{"start": 0.25, "end": 1.5, "duration": 1.25}]


def test_parse_silence_combined_and_separate_lines() -> None:
    text = """
[silencedetect @ 0x1] silence_start: 0
[silencedetect @ 0x1] silence_end: 0.6 | silence_duration: 0.6
[silencedetect @ 0x2] silence_start: 2.0
[silencedetect @ 0x2] silence_end: 2.5
[silencedetect @ 0x2] silence_duration: 0.5
[silencedetect @ 0x3] silence_start: 3.0
"""
    assert parse_silence_output(text) == [
        {"start": 0.0, "end": 0.6, "duration": 0.6},
        {"start": 2.0, "end": 2.5, "duration": 0.5},
        {"start": 3.0, "end": None, "duration": None},
    ]


def test_parse_silence_empty() -> None:
    assert parse_silence_output("") == []


def test_parse_ebur128_summary_ignores_per_frame_noise() -> None:
    text = """
[Parsed_ebur128_0 @ 0x1] t: 0.499979   TARGET:-23 LUFS    M: -21.8 S:-120.7     I: -21.8 LUFS       LRA:   0.0 LU  FTPK: -18.1 dBFS  TPK: -18.1 dBFS
[Parsed_ebur128_0 @ 0x1] Summary:

  Integrated loudness:
    I:         -14.0 LUFS
    Threshold: -24.0 LUFS

  Loudness range:
    LRA:         5.0 LU
    Threshold:   -34.0 LUFS
    LRA low:     -16.0 LUFS
    LRA high:    -11.0 LUFS

  True peak:
    Peak:      -1.0 dBFS
"""
    parsed = parse_ebur128_output(text)
    assert parsed == {
        "integrated_lufs": -14.0,
        "lra_lu": 5.0,
        "true_peak_dbfs": -1.0,
    }


def test_parse_ebur128_inf_and_single_line_true_peak() -> None:
    text = """
  Integrated loudness:
    I:         -inf LUFS
    Threshold: -70.0 LUFS
  Loudness range:
    LRA:         -inf LU
  True peak: -inf dBFS
"""
    parsed = parse_ebur128_output(text)
    assert parsed == {
        "integrated_lufs": None,
        "lra_lu": None,
        "true_peak_dbfs": None,
    }

    one_line = "  True peak: -2.5 dBFS\n  I: -16.0 LUFS\n  LRA: 3.0 LU\n"
    assert parse_ebur128_output(one_line) == {
        "integrated_lufs": -16.0,
        "lra_lu": 3.0,
        "true_peak_dbfs": -2.5,
    }


def test_parse_ebur128_missing_returns_none_fields() -> None:
    assert parse_ebur128_output("") == {
        "integrated_lufs": None,
        "lra_lu": None,
        "true_peak_dbfs": None,
    }
    assert parse_ebur128_output("no loudness info") == {
        "integrated_lufs": None,
        "lra_lu": None,
        "true_peak_dbfs": None,
    }


def test_parse_ssim_last_match_with_inf_parens() -> None:
    text = """
[Parsed_ssim_0 @ 0x1] SSIM Y:0.950000 (13.0) U:0.960000 (14.0) V:0.970000 (15.0) All:0.955000 (13.5)
[Parsed_ssim_0 @ 0x2] SSIM Y:1.000000 (inf) U:1.000000 (inf) V:1.000000 (inf) All:1.000000 (inf)
"""
    assert parse_ssim_output(text) == {
        "all": 1.0,
        "y": 1.0,
        "u": 1.0,
        "v": 1.0,
    }


def test_parse_ssim_missing() -> None:
    assert parse_ssim_output("") == {"all": None, "y": None, "u": None, "v": None}


def test_parse_psnr_last_match_handles_inf() -> None:
    text = """
[Parsed_psnr_0 @ 0x1] PSNR y:35.5 u:40.2 v:41.0 average:36.1 min:30.0 max:50.0
[Parsed_psnr_0 @ 0x2] PSNR y:inf u:inf v:inf average:inf min:inf max:inf
"""
    parsed = parse_psnr_output(text)
    assert math.isinf(parsed["average"] or 0.0)
    assert math.isinf(parsed["min"] or 0.0)
    assert math.isinf(parsed["max"] or 0.0)

    numeric = parse_psnr_output(
        "[Parsed_psnr_0 @ 0x1] PSNR y:35.5 u:40.2 v:41.0 average:36.1 min:30.0 max:50.0"
    )
    assert numeric == {"average": 36.1, "min": 30.0, "max": 50.0}


def test_parse_psnr_missing() -> None:
    assert parse_psnr_output("") == {"average": None, "min": None, "max": None}

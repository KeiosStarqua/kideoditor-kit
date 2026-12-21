"""Operation dispatch tests with mocked ffmpeg/probe (no subprocesses)."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.core.models import MediaInfo, StreamInfo
from kideoditor_kit.domains.analysis import (
    check_media,
    compare_media,
    detect_black,
    detect_freeze,
    detect_scenes,
    detect_silence,
    measure_loudness,
)


def _fake_media(path: Path) -> Path:
    path.write_bytes(b"x")
    return path


def test_detect_scenes_builds_command_and_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def fake_stderr(args: list[str], **kwargs: object) -> str:
        calls.append(list(args))
        return "[Parsed_showinfo_1 @ 0x1] n: 0 pts_time:0.5 fmt:yuv420p\n"

    monkeypatch.setattr("kideoditor_kit.domains.analysis.detect.ffmpeg_stderr", fake_stderr)
    media = _fake_media(tmp_path / "clip.mp4")
    result = detect_scenes(media, threshold=0.4)
    assert calls == [
        [
            "-i",
            str(media),
            "-an",
            "-vf",
            "select='gt(scene,0.4)',showinfo",
            "-f",
            "null",
            "-",
        ]
    ]
    assert result == {
        "path": str(media),
        "threshold": 0.4,
        "count": 1,
        "times": [0.5],
        "scenes": [{"time": 0.5, "index": 1}],
    }


def test_detect_black_filter_and_events(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[list[str]] = []

    def fake_stderr(args: list[str], **kwargs: object) -> str:
        captured.append(list(args))
        return "[blackdetect @ 0x1] black_start:0 black_end:0.6 black_duration:0.6\n"

    monkeypatch.setattr("kideoditor_kit.domains.analysis.detect.ffmpeg_stderr", fake_stderr)
    media = _fake_media(tmp_path / "clip.mp4")
    result = detect_black(media, min_duration=0.2, pixel_threshold=0.05, picture_threshold=0.9)
    assert "blackdetect=d=0.2:pix_th=0.05:pic_th=0.9" in captured[0]
    assert result["count"] == 1
    assert result["events"][0]["duration"] == 0.6


def test_detect_freeze_and_silence_filters(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[list[str]] = []

    def fake_stderr(args: list[str], **kwargs: object) -> str:
        captured.append(list(args))
        if "freezedetect" in " ".join(args):
            return "[freezedetect @ 0x1] lavfi.freezedetect.freeze_start: 0.2\n"
        return "[silencedetect @ 0x1] silence_start: 0\n[silencedetect @ 0x1] silence_end: 0.5 | silence_duration: 0.5\n"

    monkeypatch.setattr("kideoditor_kit.domains.analysis.detect.ffmpeg_stderr", fake_stderr)
    media = _fake_media(tmp_path / "clip.mp4")
    freeze = detect_freeze(media, noise_db=-50, min_duration=0.3)
    assert "freezedetect=n=-50dB:d=0.3" in captured[0]
    assert freeze["count"] == 1
    assert freeze["events"][0] == {"start": 0.2, "end": None, "duration": None}

    silence = detect_silence(media, threshold_db=-30, min_duration=0.2)
    assert "-af" in captured[1]
    assert "silencedetect=n=-30dB:d=0.2" in captured[1]
    assert silence["count"] == 1
    assert silence["events"][0] == {"start": 0.0, "end": 0.5, "duration": 0.5}


def test_measure_loudness_parses_and_accepts_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[tuple[list[str], dict[str, object]]] = []

    def fake_stderr(args: list[str], **kwargs: object) -> str:
        captured.append((list(args), kwargs))
        return (
            "  Integrated loudness:\n    I: -14.0 LUFS\n"
            "  Loudness range:\n    LRA: 5.0 LU\n"
            "  True peak:\n    Peak: -1.0 dBFS\n"
        )

    monkeypatch.setattr("kideoditor_kit.domains.analysis.detect.ffmpeg_stderr", fake_stderr)
    media = _fake_media(tmp_path / "clip.wav")
    result = measure_loudness(media, timeout=12.5)
    assert captured[0][0] == [
        "-i",
        str(media),
        "-filter_complex",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    assert captured[0][1] == {"timeout": 12.5}
    assert result == {
        "path": str(media),
        "integrated_lufs": -14.0,
        "lra_lu": 5.0,
        "true_peak_dbfs": -1.0,
    }


def test_compare_media_dispatch_ssim_and_psnr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: list[list[str]] = []

    def fake_stderr(args: list[str], **kwargs: object) -> str:
        captured.append(list(args))
        joined = " ".join(args)
        if joined.endswith("[0:v][1:v]ssim -f null -"):
            return (
                "[Parsed_ssim_0 @ 0x1] SSIM Y:1.0 (inf) U:1.0 (inf) V:1.0 (inf) All:0.98 (20.0)\n"
            )
        return "[Parsed_psnr_0 @ 0x1] PSNR y:40.0 u:40.0 v:40.0 average:35.5 min:30.0 max:45.0\n"

    monkeypatch.setattr("kideoditor_kit.domains.analysis.compare.ffmpeg_stderr", fake_stderr)
    a = _fake_media(tmp_path / "a.mp4")
    b = _fake_media(tmp_path / "b.mp4")
    ssim = compare_media(a, b)
    assert captured[0] == [
        "-i",
        str(a),
        "-i",
        str(b),
        "-lavfi",
        "[0:v][1:v]ssim",
        "-f",
        "null",
        "-",
    ]
    assert ssim == {
        "a": str(a),
        "b": str(b),
        "metric": "ssim",
        "all": 0.98,
        "y": 1.0,
        "u": 1.0,
        "v": 1.0,
        "score": 0.98,
    }

    psnr = compare_media(a, b, metric="psnr")
    assert "[0:v][1:v]psnr" in captured[1]
    assert psnr == {
        "a": str(a),
        "b": str(b),
        "metric": "psnr",
        "average": 35.5,
        "min": 30.0,
        "max": 45.0,
        "score": 35.5,
    }


def _info(
    path: Path,
    *,
    video: bool = True,
    audio: bool = False,
    width: int = 320,
    height: int = 240,
    fps: float | None = 30.0,
    duration: float = 1.0,
) -> MediaInfo:
    streams: list[StreamInfo] = []
    if video:
        streams.append(
            StreamInfo(
                index=0,
                codec_type="video",
                codec_name="h264",
                width=width,
                height=height,
                fps=fps,
            )
        )
    if audio:
        streams.append(StreamInfo(index=1, codec_type="audio", codec_name="aac"))
    return MediaInfo(path=str(path), format_name="mp4", duration=duration, streams=streams)


def _patch_probe(monkeypatch: pytest.MonkeyPatch, info: MediaInfo) -> None:
    monkeypatch.setattr(
        "kideoditor_kit.domains.analysis.quality.probe", lambda path, **kwargs: info
    )


def test_check_media_ok_and_missing_audio_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media = _fake_media(tmp_path / "clip.mp4")
    _patch_probe(monkeypatch, _info(media, audio=False))
    result = check_media(media)
    assert result["ok"] is True
    assert result["path"] == str(media)
    assert result["media"]["width"] == 320
    assert result["issues"] == [
        {
            "code": "NO_AUDIO",
            "severity": "warning",
            "message": "no audio stream found",
        }
    ]


def test_check_media_require_audio_and_no_video(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media = _fake_media(tmp_path / "clip.mp4")
    _patch_probe(monkeypatch, _info(media, audio=False))
    required = check_media(media, require_audio=True)
    assert required["ok"] is False
    assert required["issues"][0]["code"] == "NO_AUDIO"
    assert required["issues"][0]["severity"] == "error"

    audio_only = _fake_media(tmp_path / "audio.wav")
    _patch_probe(monkeypatch, _info(audio_only, video=False, audio=True, duration=1.0))
    result = check_media(audio_only)
    codes = [(item["code"], item["severity"]) for item in result["issues"]]
    assert ("NO_VIDEO", "error") in codes
    assert result["ok"] is False


def test_check_media_collects_resolution_odd_fps_and_duration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    media = _fake_media(tmp_path / "clip.mp4")
    _patch_probe(
        monkeypatch,
        _info(media, audio=True, width=161, height=101, fps=0.5, duration=0.2),
    )
    result = check_media(media, min_width=320, min_height=240, min_duration=1.0, max_duration=10.0)
    assert result["ok"] is False
    codes = {item["code"]: item["severity"] for item in result["issues"]}
    assert codes == {
        "RESOLUTION_TOO_LOW": "error",
        "ODD_DIMENSIONS": "warning",
        "LOW_FPS": "warning",
        "TOO_SHORT": "error",
    }

    _patch_probe(monkeypatch, _info(media, audio=True, duration=5.0))
    too_long = check_media(media, min_width=None, min_height=None, max_duration=2.0)
    assert [item["code"] for item in too_long["issues"]] == ["TOO_LONG"]
    assert too_long["ok"] is False

    _patch_probe(monkeypatch, _info(media, audio=True, fps=None, duration=1.0))
    missing_fps = check_media(media, min_width=0, min_height=0)
    assert [item["code"] for item in missing_fps["issues"]] == ["LOW_FPS"]
    assert missing_fps["ok"] is True

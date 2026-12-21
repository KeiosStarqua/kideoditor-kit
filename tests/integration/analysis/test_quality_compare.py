"""Integration tests for compare_media and check_media on real media."""

from __future__ import annotations

import math
from pathlib import Path

from kideoditor_kit.domains.analysis import check_media, compare_media
from tests.fixtures.media import make_audio, make_video


def test_check_media_ok_on_good_video(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "good.mp4", width=320, height=240, audio=True)
    result = check_media(clip)
    assert result["path"] == str(clip)
    assert result["ok"] is True
    assert result["issues"] == []
    assert result["media"]["width"] == 320
    assert result["media"]["height"] == 240


def test_check_media_audio_only_has_no_video_error(tmp_path: Path) -> None:
    audio = make_audio(tmp_path / "audio.wav", duration=0.5)
    result = check_media(audio)
    assert result["ok"] is False
    codes = {(item["code"], item["severity"]) for item in result["issues"]}
    assert ("NO_VIDEO", "error") in codes


def test_check_media_require_audio_on_silent_video(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "noaudio.mp4", width=320, height=240, duration=0.5, audio=False)
    result = check_media(clip, require_audio=True)
    assert result["ok"] is False
    assert any(
        item["code"] == "NO_AUDIO" and item["severity"] == "error" for item in result["issues"]
    )

    warning = check_media(clip)
    assert warning["ok"] is True
    assert any(
        item["code"] == "NO_AUDIO" and item["severity"] == "warning" for item in warning["issues"]
    )


def test_check_media_resolution_and_duration(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "small.mp4", duration=0.5, audio=False)
    result = check_media(clip, min_duration=1.0, max_duration=2.0)
    codes = {item["code"]: item["severity"] for item in result["issues"]}
    assert result["ok"] is False
    assert codes["RESOLUTION_TOO_LOW"] == "error"
    assert codes["TOO_SHORT"] == "error"


def test_compare_media_ssim_and_psnr_same_clip(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "clip.mp4", duration=0.5, audio=False)
    ssim = compare_media(clip, clip, metric="ssim")
    assert ssim["a"] == str(clip)
    assert ssim["b"] == str(clip)
    assert ssim["metric"] == "ssim"
    assert ssim["score"] is not None and ssim["score"] > 0.9
    assert ssim["all"] == ssim["score"]

    psnr = compare_media(clip, clip, metric="psnr")
    assert psnr["metric"] == "psnr"
    assert psnr["score"] is not None
    assert math.isinf(psnr["score"]) or psnr["score"] > 20
    assert psnr["average"] == psnr["score"]

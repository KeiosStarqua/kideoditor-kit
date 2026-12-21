"""Integration tests for detection/loudness operations on real ffmpeg output."""

from __future__ import annotations

import math
from pathlib import Path

from kideoditor_kit.domains.analysis import (
    detect_black,
    detect_freeze,
    detect_scenes,
    detect_silence,
    measure_loudness,
)
from tests.fixtures.media import make_audio, make_video


def test_detect_scenes_finds_color_transition(redblue_clip: Path) -> None:
    result = detect_scenes(redblue_clip, threshold=0.2)
    assert result["path"] == str(redblue_clip)
    assert result["threshold"] == 0.2
    assert result["count"] == len(result["times"])
    assert result["count"] == len(result["scenes"])
    assert result["times"] == sorted(result["times"])
    assert result["count"] >= 1
    assert any(abs(time - 0.5) <= 0.15 for time in result["times"])
    assert result["scenes"][0]["index"] == 1


def test_detect_black_on_black_clip(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "black.mp4", duration=0.6, color="black", audio=False)
    result = detect_black(clip, min_duration=0.3)
    assert result["path"] == str(clip)
    assert result["count"] >= 1
    event = result["events"][0]
    assert event["start"] <= 0.1
    assert event["end"] is None or event["end"] > event["start"]
    assert event["duration"] is None or event["duration"] > 0


def test_detect_freeze_on_static_clip(tmp_path: Path) -> None:
    clip = make_video(tmp_path / "static.mp4", duration=0.6, color="blue", audio=False)
    result = detect_freeze(clip, noise_db=-60.0, min_duration=0.3)
    assert result["path"] == str(clip)
    assert result["count"] >= 1
    event = result["events"][0]
    assert event["start"] is not None and event["start"] <= 0.1


def test_detect_silence_on_silent_audio(silent_wav: Path) -> None:
    result = detect_silence(silent_wav, threshold_db=-40.0, min_duration=0.3)
    assert result["path"] == str(silent_wav)
    assert result["count"] >= 1
    event = result["events"][0]
    assert event["start"] == 0.0
    assert event["end"] is not None and event["end"] >= 0.5
    assert event["duration"] is not None and event["duration"] >= 0.5


def test_measure_loudness_on_sine(tmp_path: Path) -> None:
    audio = make_audio(tmp_path / "sine.wav", duration=1.0, freq=440)
    result = measure_loudness(audio)
    assert result["path"] == str(audio)
    assert isinstance(result["integrated_lufs"], float)
    assert math.isfinite(result["integrated_lufs"])
    assert result["lra_lu"] is not None and math.isfinite(result["lra_lu"])
    assert result["true_peak_dbfs"] is not None and math.isfinite(result["true_peak_dbfs"])

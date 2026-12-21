"""Validation and error-mapping tests for the analysis domain."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.domains.analysis import (
    check_media,
    compare_media,
    detect_black,
    detect_freeze,
    detect_scenes,
    detect_silence,
    measure_loudness,
)


@pytest.mark.parametrize("threshold", [-0.1, 1.1, float("nan")])
def test_detect_scenes_rejects_bad_threshold(tmp_path: Path, threshold: float) -> None:
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"x")
    with pytest.raises(ValueError):
        detect_scenes(media, threshold=threshold)


def test_detect_black_rejects_bad_params(tmp_path: Path) -> None:
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"x")
    with pytest.raises(ValueError):
        detect_black(media, min_duration=0)
    with pytest.raises(ValueError):
        detect_black(media, pixel_threshold=0)
    with pytest.raises(ValueError):
        detect_black(media, pixel_threshold=1)
    with pytest.raises(ValueError):
        detect_black(media, picture_threshold=0)
    with pytest.raises(ValueError):
        detect_black(media, picture_threshold=1.1)


def test_detect_freeze_rejects_bad_params(tmp_path: Path) -> None:
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"x")
    with pytest.raises(ValueError):
        detect_freeze(media, noise_db=1.0)
    with pytest.raises(ValueError):
        detect_freeze(media, noise_db=float("inf"))
    with pytest.raises(ValueError):
        detect_freeze(media, min_duration=0)


def test_detect_silence_rejects_bad_params(tmp_path: Path) -> None:
    media = tmp_path / "clip.wav"
    media.write_bytes(b"x")
    with pytest.raises(ValueError):
        detect_silence(media, threshold_db=float("nan"))
    with pytest.raises(ValueError):
        detect_silence(media, min_duration=-1)


def test_compare_rejects_bad_metric(tmp_path: Path) -> None:
    a = tmp_path / "a.mp4"
    b = tmp_path / "b.mp4"
    a.write_bytes(b"x")
    b.write_bytes(b"x")
    with pytest.raises(ValueError):
        compare_media(a, b, metric="vmaf")


def test_check_media_rejects_bad_params(tmp_path: Path) -> None:
    media = tmp_path / "clip.mp4"
    media.write_bytes(b"x")
    with pytest.raises(ValueError):
        check_media(media, min_width=-1)
    with pytest.raises(ValueError):
        check_media(media, min_height=-1)
    with pytest.raises(ValueError):
        check_media(media, min_duration=-0.1)
    with pytest.raises(ValueError):
        check_media(media, max_duration=-0.1)
    with pytest.raises(ValueError):
        check_media(media, min_duration=5, max_duration=5)
    with pytest.raises(ValueError):
        check_media(media, min_duration=6, max_duration=5)


def test_missing_media_raises_file_not_found(tmp_path: Path) -> None:
    missing = tmp_path / "missing.mp4"
    expected = f"media not found: {missing}"
    for func in (
        lambda: detect_scenes(missing),
        lambda: detect_black(missing),
        lambda: detect_freeze(missing),
        lambda: detect_silence(missing),
        lambda: measure_loudness(missing),
        lambda: check_media(missing),
    ):
        with pytest.raises(FileNotFoundError, match="media not found") as exc_info:
            func()
        assert str(exc_info.value) == expected
    other = tmp_path / "other.mp4"
    with pytest.raises(FileNotFoundError, match="media not found"):
        compare_media(missing, other)
    with pytest.raises(FileNotFoundError, match="media not found"):
        compare_media(other, missing)

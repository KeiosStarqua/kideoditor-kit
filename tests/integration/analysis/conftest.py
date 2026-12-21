"""Shared synthetic media builders for analysis integration tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.fixtures.media import run_ffmpeg


def make_redblue(path: Path) -> Path:
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "color=c=red:s=160x120:r=10:d=0.5",
            "-f",
            "lavfi",
            "-i",
            "color=c=blue:s=160x120:r=10:d=0.5",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1:a=0[v]",
            "-map",
            "[v]",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ]
    )
    return path


def make_silent_audio(path: Path, *, duration: float = 0.6) -> Path:
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=mono",
            "-t",
            str(duration),
            "-c:a",
            "pcm_s16le",
            str(path),
        ]
    )
    return path


@pytest.fixture
def redblue_clip(tmp_path: Path) -> Path:
    return make_redblue(tmp_path / "redblue.mp4")


@pytest.fixture
def silent_wav(tmp_path: Path) -> Path:
    return make_silent_audio(tmp_path / "silent.wav")

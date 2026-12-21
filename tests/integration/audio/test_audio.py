"""Audio operations on video integration tests."""

import json

import pytest
from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from kideoditor_kit.domains.audio import (
    extract_audio,
    mute,
    normalize_loudness,
    replace_audio,
)
from tests.fixtures.media import make_audio, make_video

runner = CliRunner()


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("media") / "clip.mp4"
    return make_video(path, duration=0.6, width=160, height=120, fps=10, audio=True)


def test_extract_and_mute(clip, tmp_path):
    wav = tmp_path / "audio.wav"
    result = extract_audio(clip, wav)
    info = probe(wav)
    assert result.info is not None
    assert info.has_audio and not info.has_video
    assert info.sample_rate == 48000
    assert result.extra["codec"] == "pcm_s16le"

    planned = tmp_path / "planned.wav"
    result = extract_audio(clip, planned, dry_run=True)
    assert result.dry_run and not planned.exists()

    muted = tmp_path / "muted.mp4"
    result = mute(clip, muted)
    info = probe(muted)
    assert result.info is not None
    assert info.has_video and not info.has_audio
    assert (info.width, info.height) == (160, 120)

    reencoded = tmp_path / "muted2.mp4"
    mute(clip, reencoded, copy=False)
    assert probe(reencoded).has_video and not probe(reencoded).has_audio


def test_replace_and_mix(clip, tmp_path):
    music = make_audio(tmp_path / "music.wav", duration=0.5)
    out = tmp_path / "replaced.mp4"
    result = replace_audio(clip, music, out)
    info = probe(out)
    assert result.info is not None
    assert info.has_video and info.has_audio
    assert result.extra["mix"] is False

    mixed = tmp_path / "mixed.mp4"
    result = replace_audio(clip, music, mixed, mix=True)
    assert result.extra["mix"] is True
    assert probe(mixed).has_audio

    planned = tmp_path / "planned.mp4"
    result = replace_audio(clip, music, planned, dry_run=True)
    assert result.dry_run and not planned.exists()


def test_normalize_loudness(clip, tmp_path):
    out = tmp_path / "normalized.mp4"
    result = normalize_loudness(clip, out, target_lufs=-16.0, true_peak=-1.0)
    info = probe(out)
    assert result.info is not None
    assert info.has_video and info.has_audio
    assert result.extra["target_lufs"] == -16.0
    command_text = " ".join(result.command)
    assert "loudnorm" in command_text

    planned = tmp_path / "planned.mp4"
    result = normalize_loudness(clip, planned, dry_run=True)
    assert result.dry_run and not planned.exists()
    assert any("loudnorm" in part for part in result.command)


def test_audio_cli_envelope(clip, tmp_path):
    out = tmp_path / "cli-audio.wav"
    result = runner.invoke(app, ["audio", "extract", str(clip), "-o", str(out), "--json"])
    assert result.exit_code == 0, result.output
    envelope = json.loads(result.stdout)
    assert envelope["command"] == "audio extract"
    assert envelope["status"] == "ok"
    assert envelope["artifacts"] == [str(out)]

    muted = tmp_path / "cli-muted.mp4"
    result = runner.invoke(app, ["audio", "mute", str(clip), "-o", str(muted), "--json"])
    assert result.exit_code == 0
    assert json.loads(result.stdout)["command"] == "audio mute"
    assert muted.is_file()

    loud = runner.invoke(app, ["audio", "loudness", str(clip), "--json"])
    assert loud.exit_code == 0, loud.output
    loud_data = json.loads(loud.stdout)["data"]
    assert loud_data["integrated_lufs"] is not None

"""Media probing integration tests."""

import json

from typer.testing import CliRunner

from kideoditor_kit.cli import app
from kideoditor_kit.core import probe
from tests.fixtures.media import make_audio, make_video

runner = CliRunner()


def test_probe_video_and_audio(tmp_path):
    video = make_video(tmp_path / "clip.mp4", duration=0.5, width=160, height=120, fps=10)
    info = probe(video)
    assert info.has_video and info.has_audio
    assert info.width == 160 and info.height == 120
    assert info.fps == 10.0
    assert info.video_codec == "h264"
    assert info.audio_codec == "aac"
    assert info.resolution == "160x120"
    assert info.duration > 0.3

    audio = make_audio(tmp_path / "tone.wav", duration=0.4)
    audio_info = probe(audio)
    assert audio_info.has_audio and not audio_info.has_video
    assert audio_info.sample_rate == 48000

    result = runner.invoke(app, ["media", "probe", str(video), str(audio), "--json"])
    assert result.exit_code == 0
    envelope = json.loads(result.stdout)
    assert envelope["schema_version"] == "1.0"
    assert envelope["command"] == "media probe"
    assert envelope["data"]["count"] == 2
    first = envelope["data"]["files"][0]
    assert first["resolution"] == "160x120"
    assert first["streams"]

    text = runner.invoke(app, ["media", "probe", str(video), "--format", "text"])
    assert text.exit_code == 0 and "160x120" in text.stdout
    assert "schema_version" not in text.stdout

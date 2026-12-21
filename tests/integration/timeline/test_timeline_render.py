"""FFmpeg-backed timeline render integration tests on tiny synthetic clips."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.core.ffmpeg import has_filter
from kideoditor_kit.domains.timeline import plan_timeline, render_timeline
from tests.fixtures.media import make_audio, make_video


def _timeline(tmp_path: Path, body: str) -> Path:
    target = tmp_path / "timeline.yaml"
    target.write_text(body, encoding="utf-8")
    return target


def test_single_clip_muted_render(tmp_path):
    make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=True)
    timeline = _timeline(
        tmp_path,
        "name: single\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.5, muted: true}\n",
    )
    out = tmp_path / "out" / "single.mp4"
    result = render_timeline(timeline, out)
    assert out.is_file()
    assert result.dry_run is False
    assert result.output == out
    assert result.artifacts == [str(out)]
    assert result.extra["timeline"] == "single"
    assert result.extra["clip_count"] == 1
    assert result.extra["audio_count"] == 0
    assert result.extra["duration"] == pytest.approx(0.5)
    info = result.info
    assert info is not None
    assert info.width == 160
    assert info.height == 120
    assert info.has_audio is False
    assert info.duration == pytest.approx(0.5, abs=0.15)


def test_sequential_clips_with_filters_and_audio(tmp_path):
    make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=True)
    make_video(
        tmp_path / "clips" / "b.mp4",
        duration=0.5,
        width=80,
        height=60,
        color="blue",
        audio=False,
    )
    timeline = _timeline(
        tmp_path,
        "name: sequential\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.5}\n"
        "  - source: clips/b.mp4\n"
        "    start: 0.5\n"
        "    duration: 0.5\n"
        "    fit: contain\n"
        "    filters:\n"
        "      - eq=contrast=1.2\n",
    )
    out = tmp_path / "sequential.mp4"
    result = render_timeline(timeline, out)
    assert out.is_file()
    info = result.info
    assert info is not None
    assert info.width == 160
    assert info.height == 120
    assert info.has_audio is True
    assert info.duration == pytest.approx(1.0, abs=0.2)


def test_overlay_and_looped_background_audio(tmp_path):
    make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=False)
    make_video(tmp_path / "clips" / "b.mp4", duration=0.5, color="blue", audio=False)
    make_audio(tmp_path / "clips" / "bg.wav", duration=0.25)
    timeline = _timeline(
        tmp_path,
        "name: layered\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.4, track: 0, muted: true}\n"
        "  - {source: clips/b.mp4, start: 0.1, duration: 0.2, track: 1, muted: true}\n"
        "audio:\n"
        "  - source: clips/bg.wav\n"
        "    start: 0\n"
        "    loop: true\n"
        "    volume_db: -6\n",
    )
    plan = plan_timeline(timeline)
    assert plan["duration"] == pytest.approx(0.4)
    audio_input = [item for item in plan["inputs"] if item["kind"] == "audio"][0]
    assert audio_input["loop"] is True
    assert audio_input["duration"] == pytest.approx(0.4)
    command = plan["command"]
    assert "-stream_loop" in command
    assert command[command.index("-stream_loop") + 1] == "-1"
    graph = command[command.index("-filter_complex") + 1]
    assert graph.count("overlay=") == 2
    assert "amix" not in graph

    out = tmp_path / "layered.mp4"
    result = render_timeline(timeline, out)
    assert out.is_file()
    info = result.info
    assert info is not None
    assert info.width == 160
    assert info.height == 120
    assert info.has_audio is True
    assert info.duration == pytest.approx(0.4, abs=0.15)


def test_subtitles_burn_in(tmp_path):
    if not has_filter("subtitles"):
        pytest.skip("ffmpeg build lacks the subtitles filter")
    make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=False)
    (tmp_path / "subs.srt").write_text("1\n00:00:00,000 --> 00:00:00,450\nHi\n", encoding="utf-8")
    timeline = _timeline(
        tmp_path,
        "name: subs\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.5, muted: true}\n"
        "subtitles: subs.srt\n",
    )
    out = tmp_path / "subs.mp4"
    result = render_timeline(timeline, out)
    assert out.is_file()
    assert result.info is not None
    assert result.info.width == 160
    assert result.info.duration == pytest.approx(0.5, abs=0.15)


def test_dry_run_and_overwrite_safety(tmp_path):
    source = make_video(tmp_path / "clips" / "a.mp4", duration=0.5, color="red", audio=True)
    timeline = _timeline(
        tmp_path,
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - {source: clips/a.mp4, start: 0, duration: 0.5, muted: true}\n",
    )
    out = tmp_path / "dry.mp4"
    dry = render_timeline(timeline, out, dry_run=True)
    assert dry.dry_run is True
    assert dry.output == out
    assert not out.exists()
    assert "-filter_complex" in dry.command

    with pytest.raises(ValueError, match="refusing to overwrite input in place"):
        render_timeline(timeline, source)
    # force bypasses the output-safety check without writing during a dry-run.
    forced = render_timeline(timeline, source, dry_run=True, force=True)
    assert forced.dry_run is True
    assert source.is_file()

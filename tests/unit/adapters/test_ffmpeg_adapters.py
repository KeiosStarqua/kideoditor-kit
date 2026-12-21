"""Compatibility and error-mapping tests for the ffmpeg adapter (no ffmpeg required)."""

from __future__ import annotations

import importlib
import sys

import pytest

from kideoditor_kit.adapters.ffmpeg import arguments, client, filters, render
from kideoditor_kit.core import ffmpeg as core_ffmpeg
from kideoditor_kit.core import filter as core_filter
from kideoditor_kit.core import models as core_models
from kideoditor_kit.core import render as core_render
from kideoditor_kit.execution import ProcessTimeoutError

probe_module = importlib.import_module("kideoditor_kit.adapters.ffmpeg.probe")


def test_core_shims_reuse_canonical_objects():
    pairs = [
        (core_ffmpeg.FFmpegError, client.FFmpegError),
        (core_ffmpeg.FFmpegNotFoundError, client.FFmpegNotFoundError),
        (core_ffmpeg.ffmpeg_executable, client.ffmpeg_executable),
        (core_ffmpeg.ffprobe_executable, client.ffprobe_executable),
        (core_ffmpeg.ffmpeg_available, client.ffmpeg_available),
        (core_ffmpeg.ffprobe_available, client.ffprobe_available),
        (core_ffmpeg.ffmpeg_version, client.ffmpeg_version),
        (core_ffmpeg.has_filter, client.has_filter),
        (core_ffmpeg.default_command_flags, client.default_command_flags),
        (core_ffmpeg.run_ffmpeg, client.run_ffmpeg),
        (core_ffmpeg.ffmpeg_stderr, client.ffmpeg_stderr),
        (core_ffmpeg.probe, probe_module.probe),
        (core_ffmpeg.media_info_from_ffprobe, probe_module.media_info_from_ffprobe),
        (core_filter.quote_filter_path, filters.quote_filter_path),
        (core_filter.escape_filter_text, filters.escape_filter_text),
        (core_render.RenderResult, render.RenderResult),
        (core_render.check_output, render.check_output),
        (core_render.render_media, render.render_media),
        (core_render._source_list, render._source_list),
        (core_render.FASTSTART_SUFFIXES, arguments.FASTSTART_SUFFIXES),
        (core_render.default_encode_args, arguments.default_encode_args),
        (core_render.faststart_args, arguments.faststart_args),
        (core_render.scale_filter, arguments.scale_filter),
    ]
    assert all(old is new for old, new in pairs)


def test_core_lazy_exports_identity():
    import kideoditor_kit.core as core
    from kideoditor_kit.contracts import media

    assert core.MediaInfo is media.MediaInfo
    assert core.StreamInfo is media.StreamInfo
    assert core_models.MediaInfo is media.MediaInfo
    assert core_models.StreamInfo is media.StreamInfo
    assert core.probe is probe_module.probe
    assert core.render_media is render.render_media
    assert core.default_encode_args is arguments.default_encode_args
    assert core.run_ffmpeg is client.run_ffmpeg
    assert (
        core.parse_frame_rate
        is __import__(
            "kideoditor_kit.core.timebase", fromlist=["parse_frame_rate"]
        ).parse_frame_rate
    )


def test_run_ffmpeg_maps_missing_binary(monkeypatch):
    monkeypatch.setattr(client, "ffmpeg_executable", lambda: "/no/such/ffmpeg")
    with pytest.raises(client.FFmpegNotFoundError, match="ffmpeg not found"):
        client.run_ffmpeg(["out.mp4"])


def test_run_ffmpeg_maps_timeout(monkeypatch):
    monkeypatch.setattr(client, "ffmpeg_executable", lambda: sys.executable)

    def fake_run_process(command, **kwargs):
        raise ProcessTimeoutError("timed out")

    monkeypatch.setattr(client, "run_process", fake_run_process)
    with pytest.raises(client.FFmpegError, match=r"ffmpeg timed out after 1\.5s"):
        client.run_ffmpeg(["out.mp4"], timeout=1.5)


def test_run_ffmpeg_dry_run_builds_command(monkeypatch):
    monkeypatch.setattr(client, "ffmpeg_executable", lambda: "/fake/ffmpeg")
    command = client.run_ffmpeg(["out.mp4"], dry_run=True, overwrite=False, timeout=1)
    assert command == ["/fake/ffmpeg", *client.default_command_flags(overwrite=False), "out.mp4"]


def test_probe_maps_missing_binary(tmp_path, monkeypatch):
    target = tmp_path / "clip.mp4"
    target.write_bytes(b"x")
    monkeypatch.setattr(probe_module, "ffprobe_executable", lambda: "/no/such/ffprobe")
    with pytest.raises(client.FFmpegNotFoundError, match="ffprobe not found"):
        probe_module.probe(target)


def test_probe_maps_timeout(tmp_path, monkeypatch):
    target = tmp_path / "clip.mp4"
    target.write_bytes(b"x")
    monkeypatch.setattr(probe_module, "ffprobe_executable", lambda: sys.executable)

    def fake_run_process(command, **kwargs):
        raise ProcessTimeoutError("timed out")

    monkeypatch.setattr(probe_module, "run_process", fake_run_process)
    with pytest.raises(client.FFmpegError, match=r"ffprobe timed out after 30\.0s"):
        probe_module.probe(target)

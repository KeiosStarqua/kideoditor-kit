"""Export preset model, arguments and preset loader tests."""

import pytest
from pydantic import ValidationError

from kideoditor_kit.domains.export import (
    ExportPreset,
    list_export_presets,
    load_export_preset,
    preset_to_ffmpeg_args,
)
from kideoditor_kit.presets import get_preset, list_presets


def test_all_bundled_export_presets_load():
    presets = list_export_presets()
    names = {preset.name for preset in presets}
    for expected in {
        "youtube-1080p",
        "youtube-4k",
        "youtube-720p",
        "shorts-1080p",
        "tiktok-1080p",
        "instagram-reel",
        "instagram-square",
        "web-h264-720p",
        "webm-vp9-1080p",
        "prores-master",
        "archive-ffv1",
    }:
        assert expected in names
    for preset in presets:
        args = preset_to_ffmpeg_args(preset, "out.mp4")
        assert "-c:v" in args
        assert args[-1] == "out.mp4"
        assert "-vf" not in args or any("scale=" in part for part in args)


def test_preset_to_ffmpeg_args_scale_and_audio(tmp_path):
    preset = ExportPreset(
        name="test",
        width=640,
        height=360,
        fit="cover",
        crf=23,
        video_preset="ultrafast",
        audio=False,
    )
    args = preset_to_ffmpeg_args(preset, tmp_path / "out.mp4")
    vf = args[args.index("-vf") + 1]
    assert "force_original_aspect_ratio=increase" in vf
    assert "crop=640:360" in vf
    assert args[args.index("-c:v") + 1] == "libx264"
    assert args[args.index("-preset") + 1] == "ultrafast"
    assert args[args.index("-crf") + 1] == "23"
    assert "-an" in args
    assert "-movflags" in args

    video_only = ExportPreset(
        name="vp9",
        video_codec="libvpx-vp9",
        crf=30,
        video_bitrate="0",
        audio_codec="libopus",
        audio_bitrate="128k",
    )
    args = preset_to_ffmpeg_args(video_only, tmp_path / "out.webm")
    assert "-preset" not in args
    assert args[args.index("-b:v") + 1] == "0"
    assert args[args.index("-c:a") + 1] == "libopus"
    assert "-movflags" not in args

    prores = load_export_preset("prores-master")
    args = preset_to_ffmpeg_args(prores, tmp_path / "master.mov")
    assert "-preset" not in args
    assert args[args.index("-c:v") + 1] == "prores_ks"
    assert args[args.index("-c:a") + 1] == "pcm_s16le"
    assert "-b:a" not in args

    archive = load_export_preset("archive-ffv1")
    args = preset_to_ffmpeg_args(archive, tmp_path / "archive.mkv")
    assert args[args.index("-pix_fmt") + 1] == "yuv420p"
    assert "-b:a" not in args


def test_export_preset_validation():
    with pytest.raises(ValidationError):
        ExportPreset(name="")
    with pytest.raises(ValidationError):
        ExportPreset(name="x", crf=60)
    with pytest.raises(ValidationError):
        ExportPreset(name="x", width=0)
    with pytest.raises(ValidationError):
        ExportPreset(name="x", fps=-1)
    with pytest.raises(ValidationError):
        ExportPreset(name="x", fit="nope")
    with pytest.raises(ValidationError):
        ExportPreset(name="x", filters=[" "])
    with pytest.raises(ValidationError):
        ExportPreset(name="x", bogus=1)  # type: ignore[call-arg]
    assert (
        ExportPreset(name="x", width=100, height=100, audio_codec="pcm_s16le").audio_bitrate == ""
    )


def test_preset_library_errors_and_kinds():
    kinds = {item.kind for item in list_presets("exports")}
    assert kinds == {"exports"}
    assert get_preset("youtube-1080p", kind="exports").name == "youtube-1080p"
    with pytest.raises(KeyError):
        get_preset("definitely-not-a-preset")
    with pytest.raises(ValueError):
        list_presets("bogus")
    with pytest.raises(ValueError):
        get_preset("youtube-1080p", kind="bogus")

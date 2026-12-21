"""Core timebase, model and render-helper tests (no ffmpeg required)."""

import pytest

from kideoditor_kit.core import (
    MediaInfo,
    StreamInfo,
    check_output,
    default_encode_args,
    faststart_args,
    format_time,
    format_timecode,
    frames_to_seconds,
    parse_frame_rate,
    parse_time,
    scale_filter,
    seconds_to_frames,
    snap_seconds,
)


def test_parse_time_formats():
    assert parse_time(1.5) == 1.5
    assert parse_time("90") == 90.0
    assert parse_time("1:30") == 90.0
    assert parse_time("01:02:03.250") == pytest.approx(3723.25)
    assert parse_time("01:02:03:15", fps=30) == pytest.approx(3723.5)
    assert parse_time("-0.5") == -0.5
    for bad in ("", "abc", "1:2:3:4:5", "1:xx"):
        with pytest.raises(ValueError):
            parse_time(bad)
    with pytest.raises(ValueError):
        parse_time(True)


def test_format_time_and_timecode():
    assert format_time(0) == "00:00.000"
    assert format_time(65.5) == "01:05.500"
    assert format_time(3661.0) == "01:01:01.000"
    assert format_time(3661.0, precision=0) == "01:01:01"
    assert format_time(59.999, precision=2) == "01:00.00"
    assert format_timecode(0, 30) == "00:00:00:00"
    assert format_timecode(61.5, 30) == "00:01:01:15"
    with pytest.raises(ValueError):
        format_timecode(-1, 30)


def test_frame_rate_helpers():
    assert parse_frame_rate("30000/1001") == pytest.approx(29.97002997)
    assert parse_frame_rate("25/1") == 25.0
    assert parse_frame_rate("0/0") == 0.0
    assert parse_frame_rate(None) == 0.0
    assert seconds_to_frames(1.0, 30) == 30
    assert seconds_to_frames(1.01, 30, mode="floor") == 30
    assert seconds_to_frames(1.01, 30, mode="ceil") == 31
    assert frames_to_seconds(15, 30) == 0.5
    assert snap_seconds(1.018, 30) == pytest.approx(31 / 30)
    with pytest.raises(ValueError):
        seconds_to_frames(1, 0)
    with pytest.raises(ValueError):
        seconds_to_frames(1, 30, mode="bad")
    with pytest.raises(ValueError):
        snap_seconds(1, 0)


def _info() -> MediaInfo:
    return MediaInfo(
        path="clip.mp4",
        format_name="mov,mp4",
        duration=2.5,
        size=1234,
        bit_rate=4000,
        streams=[
            StreamInfo(
                index=0,
                codec_type="video",
                codec_name="h264",
                width=1920,
                height=1080,
                fps=30.0,
                pix_fmt="yuv420p",
            ),
            StreamInfo(
                index=1, codec_type="audio", codec_name="aac", channels=2, sample_rate=48000
            ),
        ],
    )


def test_media_info_properties_and_summary():
    info = _info()
    assert info.has_video and info.has_audio
    assert info.width == 1920 and info.height == 1080
    assert info.fps == 30.0
    assert info.resolution == "1920x1080"
    assert info.video_codec == "h264"
    assert info.audio_codec == "aac"
    summary = info.summary()
    assert summary["resolution"] == "1920x1080"
    assert summary["channels"] == 2
    data = info.to_dict()
    assert len(data["streams"]) == 2
    assert data["streams"][0]["codec_name"] == "h264"

    audio_only = MediaInfo(
        path="a.wav",
        duration=1.0,
        streams=[StreamInfo(codec_type="audio", codec_name="pcm_s16le", channels=1)],
    )
    assert audio_only.has_audio and not audio_only.has_video
    assert audio_only.width is None and audio_only.resolution is None
    assert audio_only.rotation == 0

    attached = StreamInfo(codec_type="video", is_attached_pic=True)
    cover = MediaInfo(path="song.mp3", streams=[attached])
    assert not cover.has_video


def test_check_output_refuses_in_place(tmp_path):
    source = tmp_path / "input.mp4"
    other = tmp_path / "other.mp4"
    source.write_bytes(b"x")
    other.write_bytes(b"y")
    assert check_output(source, tmp_path / "output.mp4") == tmp_path / "output.mp4"
    with pytest.raises(ValueError, match="refusing to overwrite input"):
        check_output(source, source)
    with pytest.raises(ValueError, match="refusing to overwrite input"):
        check_output([source, other], other)
    assert check_output(source, source, force=True) == source


def test_encode_args_and_scale_filters(tmp_path):
    out = tmp_path / "video.mp4"
    args = default_encode_args(out)
    assert "-c:v" in args and "libx264" in args
    assert "-c:a" in args and "aac" in args
    assert "-movflags" in args and "+faststart" in args
    assert faststart_args(tmp_path / "clip.mov") == ["-movflags", "+faststart"]
    assert faststart_args(tmp_path / "clip.mkv") == []
    assert "-an" not in default_encode_args(out, audio=False)
    assert "-c:v" not in default_encode_args(out, video=False)

    assert scale_filter(640, 360, mode="stretch") == "scale=640:360"
    fit = scale_filter(640, 360, mode="fit")
    assert "force_original_aspect_ratio=decrease" in fit and "pad=640:360" in fit
    cover = scale_filter(640, 360, mode="cover", background="red")
    assert "force_original_aspect_ratio=increase" in cover and "crop=640:360" in cover
    assert scale_filter(640, None) == "scale=640:-2"
    assert scale_filter(None, 360) == "scale=-2:360"
    with pytest.raises(ValueError):
        scale_filter(None, None)
    with pytest.raises(ValueError):
        scale_filter(0, 100)
    with pytest.raises(ValueError):
        scale_filter(100, 100, mode="nope")

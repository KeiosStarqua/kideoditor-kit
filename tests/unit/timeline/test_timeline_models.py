"""Timeline model validation, loading and validation reports."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from kideoditor_kit.domains.timeline import (
    AudioClip,
    Canvas,
    Clip,
    TimelineProject,
    load_timeline,
    validate_timeline,
)


def test_defaults():
    project = TimelineProject()
    assert project.name == "untitled"
    assert project.canvas.width == 1920
    assert project.canvas.height == 1080
    assert project.canvas.fps == 30.0
    assert project.canvas.background == "black"
    assert project.clips == []
    assert project.audio == []
    assert project.subtitles is None

    clip = Clip(source="a.mp4")
    assert clip.start == 0.0
    assert clip.at == 0.0
    assert clip.duration is None
    assert clip.track == 0
    assert clip.fit == "contain"
    assert clip.filters == []
    assert clip.muted is False
    assert clip.volume_db == 0.0

    audio = AudioClip(source="bg.wav")
    assert audio.loop is False
    assert audio.fade_in == 0.0
    assert audio.fade_out == 0.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"source": "a.mp4", "fit": "zoom"},
        {"source": "a.mp4", "start": -1},
        {"source": "a.mp4", "at": -0.5},
        {"source": "a.mp4", "duration": 0},
        {"source": "a.mp4", "track": -1},
        {"source": "a.mp4", "filters": ["eq=contrast=1.1", "  "]},
        {"source": "  "},
        {"source": "a.mp4", "volume_db": float("nan")},
        {"source": "a.mp4", "volume_db": float("-inf")},
        {"source": "a.mp4", "unknown": 1},
    ],
)
def test_clip_rejects_invalid(kwargs):
    with pytest.raises(ValidationError):
        Clip(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"source": "a.wav", "start": -1},
        {"source": "a.wav", "duration": 0},
        {"source": "a.wav", "fade_in": -0.1},
        {"source": "a.wav", "fade_out": float("inf")},
        {"source": "a.wav", "volume_db": float("nan")},
        {"source": "a.wav", "duration": 1.0, "fade_in": 0.7, "fade_out": 0.7},
        {"source": ""},
        {"source": "a.wav", "extra_field": True},
    ],
)
def test_audio_clip_rejects_invalid(kwargs):
    with pytest.raises(ValidationError):
        AudioClip(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"width": 0},
        {"height": -10},
        {"fps": 0},
        {"fps": float("nan")},
        {"fps": float("inf")},
        {"background": "  "},
        {"typo": 1},
    ],
)
def test_canvas_rejects_invalid(kwargs):
    with pytest.raises(ValidationError):
        Canvas(**kwargs)


def test_timeline_project_rejects_extra_and_normalizes_subtitles():
    with pytest.raises(ValidationError):
        TimelineProject(unknown=True)
    assert TimelineProject(subtitles="   ").subtitles is None
    assert TimelineProject(subtitles=" subs.srt ").subtitles == "subs.srt"
    with pytest.raises(ValidationError):
        TimelineProject(name="  ")


def test_time_strings_are_parsed():
    clip = Clip(source="a.mp4", start="00:00:01.5", at="01:00", duration="2.25")
    assert clip.start == 1.5
    assert clip.at == 60.0
    assert clip.duration == 2.25
    audio = AudioClip(source="a.wav", start="0:00:00.25", fade_in="0.1", fade_out="0.2")
    assert audio.start == 0.25
    assert audio.fade_in == 0.1
    assert audio.fade_out == 0.2
    with pytest.raises(ValidationError):
        Clip(source="a.mp4", start="not-a-time")


def test_load_yaml_and_json_remember_base_dir(tmp_path):
    (tmp_path / "clips").mkdir()
    yaml_file = tmp_path / "timeline.yaml"
    yaml_file.write_text(
        "name: demo\n"
        "canvas: {width: 160, height: 120, fps: 10}\n"
        "clips:\n"
        "  - source: clips/a.mp4\n"
        "    duration: 0.5\n"
        "audio:\n"
        "  - source: clips/bg.wav\n"
        "    duration: 0.5\n",
        encoding="utf-8",
    )
    yaml_project = load_timeline(yaml_file)
    assert yaml_project.name == "demo"
    assert yaml_project.canvas.width == 160
    assert yaml_project._base_dir == tmp_path.resolve()

    json_file = tmp_path / "timeline.json"
    json_file.write_text(
        json.dumps(
            {
                "name": "json-demo",
                "clips": [{"source": "clips/a.mp4", "duration": 1}],
            }
        ),
        encoding="utf-8",
    )
    json_project = load_timeline(json_file)
    assert json_project.name == "json-demo"
    assert json_project._base_dir == tmp_path.resolve()


def test_load_timeline_errors_include_file(tmp_path):
    bad_yaml = tmp_path / "broken.yaml"
    bad_yaml.write_text("clips: [\n", encoding="utf-8")
    with pytest.raises(ValueError, match="broken.yaml"):
        load_timeline(bad_yaml)

    bad_model = tmp_path / "bad-model.yaml"
    bad_model.write_text("clips:\n  - source: a.mp4\n    fit: nope\n", encoding="utf-8")
    with pytest.raises(ValueError, match="bad-model.yaml"):
        load_timeline(bad_model)

    empty = tmp_path / "empty.yaml"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="empty.yaml"):
        load_timeline(empty)

    with pytest.raises(FileNotFoundError):
        load_timeline(tmp_path / "missing.yaml")


def test_validate_reports_issues_and_ok(tmp_path):
    clips = tmp_path / "clips"
    clips.mkdir()
    (clips / "a.mp4").write_bytes(b"")
    (clips / "bg.wav").write_bytes(b"")
    (tmp_path / "subs.srt").write_text("1\n", encoding="utf-8")

    project = TimelineProject(
        name="demo",
        clips=[Clip(source="clips/a.mp4", duration=0.5)],
        audio=[AudioClip(source="clips/bg.wav", duration=0.5)],
        subtitles="subs.srt",
    )
    report = validate_timeline(project, base_dir=tmp_path)
    assert report == {
        "ok": True,
        "issues": [],
        "name": "demo",
        "clip_count": 1,
        "audio_count": 1,
    }

    no_clips = validate_timeline(TimelineProject(), base_dir=tmp_path)
    assert no_clips["ok"] is False
    assert no_clips["issues"][0]["code"] == "NO_CLIPS"
    assert no_clips["issues"][0]["severity"] == "error"

    missing = TimelineProject(
        clips=[Clip(source="nope.mp4")],
        audio=[AudioClip(source="nope.wav")],
        subtitles="nope.srt",
    )
    report = validate_timeline(missing, base_dir=tmp_path)
    assert report["ok"] is False
    codes = [issue["code"] for issue in report["issues"]]
    assert codes.count("SOURCE_NOT_FOUND") == 2
    assert "SUBTITLES_NOT_FOUND" in codes
    assert report["clip_count"] == 1

    unchecked = validate_timeline(missing, base_dir=tmp_path, check_files=False)
    assert unchecked["ok"] is True
    assert unchecked["issues"] == []


def test_validate_path_and_parse_error(tmp_path):
    timeline = tmp_path / "timeline.yaml"
    timeline.write_text("clips:\n  - source: missing.mp4\n    duration: 1\n", encoding="utf-8")
    report = validate_timeline(timeline)
    assert report["ok"] is False
    assert report["issues"][0]["code"] == "SOURCE_NOT_FOUND"

    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    report = validate_timeline(broken)
    assert report["ok"] is False
    assert report["issues"][0]["code"] == "PARSE_ERROR"
    assert "broken.json" in report["issues"][0]["message"]

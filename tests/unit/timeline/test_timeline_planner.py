"""Pure timeline planning tests with ffprobe monkeypatched."""

from __future__ import annotations

from pathlib import Path

import pytest

from kideoditor_kit.core.models import MediaInfo, StreamInfo
from kideoditor_kit.domains.timeline import (
    AudioClip,
    Canvas,
    Clip,
    TimelineProject,
    build_timeline_command,
    plan_timeline,
    planner,
)


def _media(
    path: Path, *, duration: float = 2.0, audio: bool = True, video: bool = True
) -> MediaInfo:
    streams = []
    index = 0
    if video:
        streams.append(StreamInfo(index=index, codec_type="video", width=160, height=120))
        index += 1
    if audio:
        streams.append(StreamInfo(index=index, codec_type="audio", channels=2))
    return MediaInfo(path=str(path), duration=duration, streams=streams)


def _install_probe(
    monkeypatch,
    *,
    durations: dict[str, float] | None = None,
    audio: dict[str, bool] | None = None,
):
    durations = durations or {}
    audio = audio or {}
    calls: list[Path] = []

    def fake_probe(path, **kwargs):
        target = Path(path)
        calls.append(target)
        if not target.is_file():
            raise FileNotFoundError(f"media not found: {target}")
        return _media(
            target,
            duration=durations.get(target.name, 2.0),
            audio=audio.get(target.name, True),
        )

    monkeypatch.setattr(planner, "probe", fake_probe)
    return calls


def _touch(tmp_path: Path, *names: str) -> None:
    (tmp_path / "clips").mkdir(exist_ok=True)
    for name in names:
        (tmp_path / "clips" / name).write_bytes(b"")


def test_plan_explicit_durations_and_overlay_order(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "b.mp4")
    _install_probe(monkeypatch)
    project = TimelineProject(
        name="layered",
        canvas=Canvas(width=160, height=120, fps=10, background="#000000"),
        clips=[
            Clip(
                source="clips/a.mp4",
                start=0,
                duration=0.5,
                track=1,
                fit="cover",
                muted=True,
            ),
            Clip(
                source="clips/b.mp4",
                start=0.1,
                duration=0.2,
                track=0,
                fit="stretch",
                muted=True,
            ),
            Clip(
                source="clips/a.mp4",
                start=0.2,
                duration=0.3,
                track=1,
                muted=True,
                filters=["eq=contrast=1.1"],
            ),
        ],
    )
    plan = plan_timeline(project, base_dir=tmp_path, out=tmp_path / "out.mp4")
    assert plan["name"] == "layered"
    assert plan["base_dir"] == str(tmp_path.resolve())
    assert plan["duration"] == 0.5
    assert plan["canvas"]["width"] == 160
    assert plan["clip_count"] == 3
    assert plan["audio_count"] == 0
    assert plan["out"] == str(tmp_path / "out.mp4")
    assert len(plan["inputs"]) == 3
    assert all(item["kind"] == "clip" for item in plan["inputs"])
    assert [item["index"] for item in plan["inputs"]] == [1, 2, 3]
    assert plan["inputs"][0]["path"] == str((tmp_path / "clips" / "a.mp4").resolve())
    assert plan["inputs"][0]["fit"] == "cover"
    assert plan["inputs"][1]["fit"] == "stretch"
    assert plan["inputs"][2]["filters"] == ["eq=contrast=1.1"]

    command = plan["command"]
    assert "ffmpeg" in Path(command[0]).name
    assert "-filter_complex" in command
    assert "-an" in command
    assert plan["has_audio"] is False
    graph = command[command.index("-filter_complex") + 1]
    # Sorted by (track, index): b (track 0) first, then clip 0, then clip 2.
    assert "[base][c1]overlay=" in graph
    assert "[v1][c0]overlay=" in graph
    assert "[v2][c2]overlay=" in graph
    assert "setpts=PTS-STARTPTS+0.100000/TB" in graph
    assert "scale=160:120:force_original_aspect_ratio=increase,crop=160:120" in graph
    assert "scale=160:120,setsar" not in graph
    assert "eq=contrast=1.1" in graph
    assert "color=c=#000000:s=160x120:r=10.000000" in command
    assert command[command.index("-map") + 1] == "[v3]"

    built = build_timeline_command(project, tmp_path / "out.mp4", base_dir=tmp_path)
    assert built["command"] == plan["command"]


def test_plan_resolves_durations_and_loop_audio(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "music.wav", "sfx.wav")
    _install_probe(
        monkeypatch,
        durations={"a.mp4": 2.0, "sfx.wav": 2.0},
        audio={"a.mp4": True, "music.wav": True, "sfx.wav": True},
    )
    project = TimelineProject(
        canvas=Canvas(width=160, height=120, fps=10),
        clips=[Clip(source="clips/a.mp4", at=0.5, duration=None)],
        audio=[
            AudioClip(source="clips/music.wav", loop=True, start=0, volume_db=-6),
            AudioClip(source="clips/sfx.wav", at=1.0, start=0.75, duration=None),
        ],
    )
    plan = plan_timeline(project, base_dir=tmp_path)
    # clip: 2.0 - 0.5 = 1.5; sfx: 1.0 remaining from 0.75 -> ends 1.75; loop music gets 1.5.
    assert plan["duration"] == pytest.approx(1.75)
    assert plan["has_audio"] is True
    inputs = plan["inputs"]
    assert [item["kind"] for item in inputs] == ["clip", "audio", "audio"]
    assert inputs[0]["duration"] == pytest.approx(1.5)
    assert inputs[1]["duration"] == pytest.approx(1.5)
    assert inputs[1]["loop"] is True
    assert inputs[2]["duration"] == pytest.approx(1.0)
    assert [item["index"] for item in inputs] == [1, 2, 3]

    command = plan["command"]
    assert "-stream_loop" in command
    assert command[command.index("-stream_loop") + 1] == "-1"
    graph = command[command.index("-filter_complex") + 1]
    assert "adelay=750|750" in graph
    assert "amix=inputs=3:normalize=0:duration=longest" in graph
    assert "atrim=0:1.750000" in graph
    assert graph.count("volume=") == 3
    assert command[command.index("-map") + 1] == "[v1]"
    # second -map maps [aout]
    map_indexes = [i for i, token in enumerate(command) if token == "-map"]
    assert len(map_indexes) == 2
    assert command[map_indexes[1] + 1] == "[aout]"


def test_plan_audio_fades_and_subtitles(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "music.wav")
    (tmp_path / "subs.srt").write_text("1\n", encoding="utf-8")
    _install_probe(monkeypatch, durations={"a.mp4": 1.0, "music.wav": 1.0})
    project = TimelineProject(
        canvas=Canvas(width=160, height=120, fps=10),
        clips=[Clip(source="clips/a.mp4", duration=1.0, muted=True)],
        audio=[
            AudioClip(
                source="clips/music.wav",
                duration=1.0,
                fade_in=0.2,
                fade_out=0.3,
                volume_db=-6.0,
            )
        ],
        subtitles="subs.srt",
    )
    plan = plan_timeline(project, base_dir=tmp_path)
    graph = plan["command"][plan["command"].index("-filter_complex") + 1]
    assert "afade=t=in:st=0:d=0.200000" in graph
    assert "afade=t=out:st=0.700000:d=0.300000" in graph
    assert "subtitles=filename='" in graph
    assert plan["subtitles"] == str((tmp_path / "subs.srt").resolve())
    assert "amix=" not in graph
    assert "[a0]atrim=0:1.000000,asetpts=PTS-STARTPTS[aout]" in graph


def test_plan_clip_audio_muted_and_mixed(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "b.mp4")
    _install_probe(
        monkeypatch,
        durations={"a.mp4": 0.5, "b.mp4": 0.5},
        audio={"a.mp4": True, "b.mp4": False},
    )
    project = TimelineProject(
        canvas=Canvas(width=160, height=120, fps=10),
        clips=[
            Clip(source="clips/a.mp4", start=0.5, duration=0.5, volume_db=-6),
            Clip(source="clips/b.mp4", start=0, duration=0.5),
        ],
    )
    plan = plan_timeline(project, base_dir=tmp_path)
    assert plan["duration"] == pytest.approx(1.0)
    assert plan["has_audio"] is True
    graph = plan["command"][plan["command"].index("-filter_complex") + 1]
    assert graph.count("aformat=sample_rates=48000:channel_layouts=stereo") == 1
    assert "volume=0.501187" in graph
    # b.mp4 has no audio stream, so only one audio label: direct trim, no amix.
    assert "amix=" not in graph
    assert "adelay=500|500" in graph


def test_plan_errors(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "silent.wav")
    _install_probe(
        monkeypatch,
        durations={"a.mp4": 0.5, "silent.wav": 0.5},
        audio={"a.mp4": False, "silent.wav": False},
    )
    with pytest.raises(ValueError, match="no clips"):
        plan_timeline(TimelineProject(), base_dir=tmp_path)
    with pytest.raises(FileNotFoundError, match="media not found"):
        plan_timeline(
            TimelineProject(clips=[Clip(source="missing.mp4", duration=1)]),
            base_dir=tmp_path,
        )
    with pytest.raises(ValueError, match="no audio stream"):
        plan_timeline(
            TimelineProject(
                clips=[Clip(source="clips/a.mp4", duration=0.5)],
                audio=[AudioClip(source="clips/silent.wav", duration=0.5)],
            ),
            base_dir=tmp_path,
        )
    with pytest.raises(FileNotFoundError, match="subtitles not found"):
        plan_timeline(
            TimelineProject(
                clips=[Clip(source="clips/a.mp4", duration=0.5)],
                subtitles="missing.srt",
            ),
            base_dir=tmp_path,
        )
    with pytest.raises(ValueError, match="at or beyond source duration"):
        plan_timeline(
            TimelineProject(clips=[Clip(source="clips/a.mp4", at=1.0, duration=0.5)]),
            base_dir=tmp_path,
        )


def test_plan_rejects_fades_longer_than_resolved_duration(tmp_path, monkeypatch):
    _touch(tmp_path, "a.mp4", "music.wav")
    _install_probe(
        monkeypatch,
        durations={"a.mp4": 0.5, "music.wav": 0.5},
        audio={"a.mp4": False, "music.wav": True},
    )
    project = TimelineProject(
        clips=[Clip(source="clips/a.mp4", duration=0.5)],
        audio=[
            AudioClip(
                source="clips/music.wav",
                loop=True,
                fade_in=0.4,
                fade_out=0.4,
            )
        ],
    )
    with pytest.raises(ValueError, match="fade_in"):
        plan_timeline(project, base_dir=tmp_path)

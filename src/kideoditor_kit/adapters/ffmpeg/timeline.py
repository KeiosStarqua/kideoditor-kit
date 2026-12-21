"""FFmpeg timeline planning, filter-graph construction and rendering."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...contracts.media import MediaInfo
from .arguments import default_encode_args, scale_filter
from .client import default_command_flags, ffmpeg_executable
from .filters import quote_filter_path
from .probe import probe
from .render import RenderResult, render_media

if TYPE_CHECKING:
    from ...domains.timeline.models import AudioClip, Clip, TimelineProject

FIT_MODES = {"contain": "fit", "cover": "cover", "stretch": "stretch"}


def _fmt(seconds: float) -> str:
    return f"{seconds:.6f}"


def _linear_gain(volume_db: float) -> float:
    return 10.0 ** (volume_db / 20.0)


def _delay_ms(start: float) -> int:
    return max(0, round(start * 1000))


def _clip_duration(clip: Clip, info: MediaInfo, index: int) -> float:
    if info.duration > 0 and clip.at >= info.duration + 1e-6:
        raise ValueError(
            f"clip {index}: at {clip.at:.3f}s is at or beyond source duration "
            f"{info.duration:.3f}s ({clip.source})"
        )
    if clip.duration is not None:
        return clip.duration
    if info.duration <= 0:
        raise ValueError(
            f"clip {index}: cannot determine duration of {clip.source!r}; set duration explicitly"
        )
    duration = info.duration - clip.at
    if duration <= 0:
        raise ValueError(f"clip {index}: no source remaining at {clip.at:.3f}s ({clip.source})")
    return duration


def _audio_duration(
    clip: AudioClip,
    info: MediaInfo,
    video_total: float,
    index: int,
) -> float:
    if clip.duration is not None:
        duration = clip.duration
    elif clip.loop:
        duration = video_total
    else:
        if info.duration > 0 and clip.at >= info.duration + 1e-6:
            raise ValueError(
                f"audio {index}: at {clip.at:.3f}s is at or beyond source duration "
                f"{info.duration:.3f}s ({clip.source})"
            )
        if info.duration <= 0:
            raise ValueError(
                f"audio {index}: cannot determine duration of {clip.source!r}; "
                "set duration explicitly"
            )
        duration = info.duration - clip.at
    if duration <= 0:
        raise ValueError(f"audio {index}: duration must be positive")
    if clip.fade_in + clip.fade_out > duration + 1e-6:
        raise ValueError(
            f"audio {index}: fade_in + fade_out cannot exceed duration {duration:.3f}s"
        )
    return duration


def _build_timeline_args(
    project: TimelineProject,
    base_dir: Path,
    out: Path,
) -> tuple[list[str], dict[str, Any]]:
    """Build ffmpeg arguments plus metadata shared by plan and render."""
    from ...domains.timeline.project import resolve_source

    if not project.clips:
        raise ValueError("timeline has no clips")
    base = Path(base_dir).resolve()
    canvas = project.canvas
    width, height, fps, background = (
        canvas.width,
        canvas.height,
        canvas.fps,
        canvas.background,
    )
    probe_cache: dict[Path, MediaInfo] = {}

    def cached_probe(path: Path) -> MediaInfo:
        if path not in probe_cache:
            probe_cache[path] = probe(path)
        return probe_cache[path]

    clip_entries: list[tuple[Clip, Path, MediaInfo, float]] = []
    video_total = 0.0
    for index, clip in enumerate(project.clips):
        path = resolve_source(base, clip.source)
        info = cached_probe(path)
        duration = _clip_duration(clip, info, index)
        clip_entries.append((clip, path, info, duration))
        video_total = max(video_total, clip.start + duration)

    audio_entries: list[tuple[AudioClip, Path, MediaInfo, float]] = []
    total = video_total
    for index, audio_clip in enumerate(project.audio):
        path = resolve_source(base, audio_clip.source)
        info = cached_probe(path)
        if not info.has_audio:
            raise ValueError(f"audio {index}: source has no audio stream: {audio_clip.source}")
        duration = _audio_duration(audio_clip, info, video_total, index)
        audio_entries.append((audio_clip, path, info, duration))
        total = max(total, audio_clip.start + duration)

    if total <= 0:
        raise ValueError("timeline duration must be positive")

    sources: list[Path] = []
    sub_path: Path | None = None
    if project.subtitles:
        sub_path = resolve_source(base, project.subtitles)
        if not sub_path.is_file():
            raise FileNotFoundError(f"subtitles not found: {sub_path}")
        sources.append(sub_path)

    args: list[str] = [
        "-f",
        "lavfi",
        "-t",
        _fmt(total),
        "-i",
        f"color=c={background}:s={width}x{height}:r={fps:.6f}",
    ]
    inputs: list[dict[str, Any]] = []

    for index, (clip, path, info, duration) in enumerate(clip_entries):
        if clip.at > 0:
            args += ["-ss", _fmt(clip.at)]
        args += ["-t", _fmt(duration), "-i", str(path)]
        inputs.append(
            {
                "index": 1 + index,
                "path": str(path),
                "kind": "clip",
                "start": clip.start,
                "at": clip.at,
                "duration": duration,
                "track": clip.track,
                "fit": clip.fit,
                "filters": list(clip.filters),
                "muted": clip.muted,
                "volume_db": clip.volume_db,
                "has_audio": info.has_audio,
            }
        )
        sources.append(path)

    for index, (audio_clip, path, info, duration) in enumerate(audio_entries):
        if audio_clip.loop:
            args += ["-stream_loop", "-1"]
        if audio_clip.at > 0:
            args += ["-ss", _fmt(audio_clip.at)]
        args += ["-t", _fmt(duration), "-i", str(path)]
        inputs.append(
            {
                "index": 1 + len(clip_entries) + index,
                "path": str(path),
                "kind": "audio",
                "start": audio_clip.start,
                "at": audio_clip.at,
                "duration": duration,
                "loop": audio_clip.loop,
                "volume_db": audio_clip.volume_db,
                "fade_in": audio_clip.fade_in,
                "fade_out": audio_clip.fade_out,
                "has_audio": True,
            }
        )
        sources.append(path)

    graph: list[str] = ["[0:v]setsar=1,format=yuv420p[base]"]

    for index, (clip, _path, _info, _duration) in enumerate(clip_entries):
        chain = [
            scale_filter(width, height, mode=FIT_MODES[clip.fit], background=background),
            f"fps={fps:.6f}",
            "setsar=1",
            "format=yuv420p",
            *clip.filters,
            f"setpts=PTS-STARTPTS+{clip.start:.6f}/TB",
        ]
        graph.append(f"[{1 + index}:v]" + ",".join(chain) + f"[c{index}]")

    order = sorted(
        range(len(clip_entries)),
        key=lambda item: (clip_entries[item][0].track, item),
    )
    previous = "base"
    for step, index in enumerate(order):
        clip, _path, _info, duration = clip_entries[index]
        label = f"v{step + 1}"
        start = clip.start
        end = clip.start + duration
        graph.append(
            f"[{previous}][c{index}]overlay=eof_action=pass:"
            f"enable='between(t,{start:.6f},{end:.6f})'[{label}]"
        )
        previous = label

    if sub_path is not None:
        graph.append(
            f"[{previous}]subtitles=filename={quote_filter_path(sub_path)},format=yuv420p[vout]"
        )
        video_label = "vout"
    else:
        video_label = previous

    audio_labels: list[str] = []
    for index, (clip, _path, info, duration) in enumerate(clip_entries):
        if clip.muted or not info.has_audio:
            continue
        chain = [
            "aformat=sample_rates=48000:channel_layouts=stereo",
            f"atrim=0:{_fmt(duration)}",
            "asetpts=PTS-STARTPTS",
            f"volume={_linear_gain(clip.volume_db):.6f}",
        ]
        delay = _delay_ms(clip.start)
        if delay > 0:
            chain.append(f"adelay={delay}|{delay}")
        label = f"a{len(audio_labels)}"
        graph.append(f"[{1 + index}:a:0]" + ",".join(chain) + f"[{label}]")
        audio_labels.append(label)

    audio_offset = 1 + len(clip_entries)
    for index, (audio_clip, _path, _info, duration) in enumerate(audio_entries):
        chain = [
            "aformat=sample_rates=48000:channel_layouts=stereo",
            f"atrim=0:{_fmt(duration)}",
            "asetpts=PTS-STARTPTS",
            f"volume={_linear_gain(audio_clip.volume_db):.6f}",
        ]
        if audio_clip.fade_in > 0:
            chain.append(f"afade=t=in:st=0:d={audio_clip.fade_in:.6f}")
        if audio_clip.fade_out > 0:
            fade_start = max(0.0, duration - audio_clip.fade_out)
            chain.append(f"afade=t=out:st={fade_start:.6f}:d={audio_clip.fade_out:.6f}")
        delay = _delay_ms(audio_clip.start)
        if delay > 0:
            chain.append(f"adelay={delay}|{delay}")
        label = f"a{len(audio_labels)}"
        graph.append(f"[{audio_offset + index}:a:0]" + ",".join(chain) + f"[{label}]")
        audio_labels.append(label)

    has_audio_output = bool(audio_labels)
    if has_audio_output:
        if len(audio_labels) == 1:
            graph.append(f"[{audio_labels[0]}]atrim=0:{_fmt(total)},asetpts=PTS-STARTPTS[aout]")
        else:
            joined = "".join(f"[{label}]" for label in audio_labels)
            graph.append(
                f"{joined}amix=inputs={len(audio_labels)}:normalize=0:duration=longest,"
                f"atrim=0:{_fmt(total)},asetpts=PTS-STARTPTS[aout]"
            )

    args += ["-filter_complex", ";".join(graph), "-map", f"[{video_label}]"]
    if has_audio_output:
        args += ["-map", "[aout]"]
    else:
        args += ["-an"]
    args += ["-t", _fmt(total)]
    args += default_encode_args(Path(out), audio=has_audio_output)
    args.append(str(out))

    meta: dict[str, Any] = {
        "duration": total,
        "canvas": canvas.model_dump(),
        "inputs": inputs,
        "clip_count": len(project.clips),
        "audio_count": len(project.audio),
        "has_audio": has_audio_output,
        "subtitles": str(sub_path) if sub_path is not None else None,
        "sources": sources,
    }
    return args, meta


def plan_timeline(
    source: str | Path | TimelineProject,
    *,
    base_dir: Path | str | None = None,
    out: Path | str | None = None,
) -> dict[str, Any]:
    """Plan a timeline render and return metadata plus the ffmpeg command (no writes)."""
    from ...domains.timeline.project import resolve_project

    project, base = resolve_project(source, base_dir)
    target = Path(out) if out is not None else base / f"{project.name}.mp4"
    args, meta = _build_timeline_args(project, base, target)
    command = [ffmpeg_executable(), *default_command_flags(overwrite=True), *args]
    return {
        "name": project.name,
        "base_dir": str(base),
        "out": str(target),
        "duration": meta["duration"],
        "canvas": meta["canvas"],
        "inputs": meta["inputs"],
        "clip_count": meta["clip_count"],
        "audio_count": meta["audio_count"],
        "has_audio": meta["has_audio"],
        "subtitles": meta["subtitles"],
        "command": command,
    }


def build_timeline_command(
    source: str | Path | TimelineProject,
    out: Path | str,
    *,
    base_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Return :func:`plan_timeline` for a concrete output path."""
    return plan_timeline(source, base_dir=base_dir, out=out)


def render_timeline(
    source: str | Path | TimelineProject,
    out: Path | str,
    *,
    base_dir: Path | str | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Render a timeline to ``out``; refuses to overwrite any input unless ``force``."""
    from ...domains.timeline.project import resolve_project

    project, base = resolve_project(source, base_dir)
    target = Path(out)
    args, meta = _build_timeline_args(project, base, target)
    return render_media(
        args,
        target,
        sources=meta["sources"],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "timeline": project.name,
            "clip_count": meta["clip_count"],
            "audio_count": meta["audio_count"],
            "duration": meta["duration"],
            "has_audio": meta["has_audio"],
        },
    )

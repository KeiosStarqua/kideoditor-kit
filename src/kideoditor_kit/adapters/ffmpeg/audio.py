"""FFmpeg-backed audio track operations."""

from __future__ import annotations

import math
from pathlib import Path

from .arguments import default_encode_args, faststart_args
from .probe import probe
from .render import RenderResult, render_media

_LOSSLESS_CODECS = {"pcm_s16le", "flac"}
_BITRATE_DEFAULT = {"libmp3lame": "192k"}


def _audio_codec_for(out: Path) -> str | None:
    suffix = out.suffix.lower()
    return {
        ".wav": "pcm_s16le",
        ".mp3": "libmp3lame",
        ".m4a": "aac",
        ".aac": "aac",
        ".flac": "flac",
        ".opus": "libopus",
        ".ogg": "libvorbis",
        ".oga": "libvorbis",
    }.get(suffix)


def extract_audio(
    src: Path | str,
    out: Path | str,
    *,
    bitrate: str | None = None,
    sample_rate: int | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Detach the first audio stream from a video into a standalone audio file."""
    target = Path(out)
    if sample_rate is not None and sample_rate <= 0:
        raise ValueError("sample_rate must be positive")
    codec = _audio_codec_for(target)
    args: list[str] = ["-i", str(src), "-vn", "-map", "0:a:0"]
    if codec is not None:
        args += ["-c:a", codec]
    effective_bitrate = bitrate if bitrate is not None else _BITRATE_DEFAULT.get(codec or "")
    if effective_bitrate is not None and codec not in _LOSSLESS_CODECS:
        args += ["-b:a", effective_bitrate]
    if sample_rate is not None:
        args += ["-ar", str(sample_rate)]
    args.append(str(target))
    return render_media(
        args,
        target,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "codec": codec,
            "bitrate": effective_bitrate,
            "sample_rate": sample_rate,
        },
    )


def mute(
    src: Path | str,
    out: Path | str,
    *,
    copy: bool = True,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Drop all audio streams from a video (video copied by default)."""
    target = Path(out)
    args: list[str] = ["-i", str(src), "-map", "0:v:0", "-an"]
    if copy:
        args += ["-c:v", "copy", *faststart_args(target)]
    else:
        args += default_encode_args(target, audio=False)
    args.append(str(target))
    return render_media(
        args,
        target,
        sources=src,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"copy": copy},
    )


def replace_audio(
    video: Path | str,
    audio: Path | str,
    out: Path | str,
    *,
    mix: bool = False,
    shortest: bool = False,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Replace a video's audio with ``audio``, or mix it with the existing track."""
    audio_path = Path(audio)
    target = Path(out)
    video_path = Path(video)
    if not audio_path.exists():
        raise FileNotFoundError(f"media not found: {audio_path}")
    effective_mix = False
    if mix:
        effective_mix = probe(video_path).has_audio
    args: list[str] = ["-i", str(video_path), "-i", str(audio_path)]
    if effective_mix:
        args += [
            "-filter_complex",
            "[0:a:0][1:a:0]amix=inputs=2:normalize=0:duration=first[a]",
            "-map",
            "0:v:0",
            "-map",
            "[a]",
        ]
    else:
        args += ["-map", "0:v:0", "-map", "1:a:0"]
    args += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
    if shortest:
        args.append("-shortest")
    args += faststart_args(target)
    args.append(str(target))
    return render_media(
        args,
        target,
        sources=[video_path, audio_path],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"mix": effective_mix, "shortest": shortest},
    )


def normalize_loudness(
    src: Path | str,
    out: Path | str,
    *,
    target_lufs: float = -14.0,
    true_peak: float = -1.5,
    lra: float = 11.0,
    copy_video: bool = True,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Normalize audio to an EBU R128 loudness target with single-pass loudnorm."""
    if not math.isfinite(target_lufs) or not -70.0 <= target_lufs <= -5.0:
        raise ValueError("target_lufs must be between -70 and -5")
    if not math.isfinite(true_peak) or not -9.0 <= true_peak <= 0.0:
        raise ValueError("true_peak must be between -9 and 0")
    if not math.isfinite(lra) or not 1.0 <= lra <= 50.0:
        raise ValueError("lra must be between 1 and 50")
    source = Path(src)
    info = probe(source)
    if not info.has_audio:
        raise ValueError(f"source has no audio stream: {source}")
    target = Path(out)
    args: list[str] = ["-i", str(source), "-map", "0:a:0"]
    if info.has_video:
        args += ["-map", "0:v:0", "-c:v", "copy" if copy_video else "libx264"]
        if not copy_video:
            args += ["-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p"]
    args += [
        "-filter:a",
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA={lra}",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        *faststart_args(target),
        str(target),
    ]
    return render_media(
        args,
        target,
        sources=source,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "target_lufs": target_lufs,
            "true_peak": true_peak,
            "lra": lra,
            "copy_video": copy_video,
        },
    )


__all__ = ["extract_audio", "mute", "normalize_loudness", "replace_audio"]

# API summary

The package is `kideoditor_kit`; the CLI is `kd`. Public symbols are re-exported from module
`__init__.py` files. This page is a quick map — see root `AGENTS.md` for full contracts.

## SDK, contracts, adapters and execution

```python
from kideoditor_kit.sdk import (
    probe_media, MediaInfo, RenderResult, render_media,
    TimelineProject, load_timeline, plan_timeline, render_timeline,
    load_pipeline, validate_pipeline, plan_pipeline, run_pipeline,
    get_registry, list_backends,
)
from kideoditor_kit.contracts import Backend, MediaProbe, MediaInfo, StreamInfo
from kideoditor_kit.adapters import BackendRegistry, get_registry
from kideoditor_kit.application import list_backends, resolve_backend, probe_media
from kideoditor_kit.execution import run_process, find_executable, ProcessResult
from kideoditor_kit.adapters.ffmpeg import probe, render_media, run_ffmpeg
```

- `contracts` defines stable media models, capability names and small `Backend`/`MediaProbe`
  protocols.
- `adapters.registry` (`BackendRegistry`, `create_registry`, `get_registry`) resolves backends
  by name or capability; the default FFmpeg backend implements all current capabilities.
- `application.probe_media` resolves a `media.probe` backend; `list_backends` reports
  name/capabilities/availability/version.
- `execution` centralizes text subprocess execution (`run_process`, timeout/error mapping) and
  executable discovery (`find_executable`).

## Core compatibility

Legacy imports still work via lazy compatibility shims; canonical FFmpeg helpers live in
`adapters.ffmpeg`, models in `contracts.media`, and render safety in `adapters.ffmpeg.render`.

```python
from kideoditor_kit.core import (
    MediaInfo, StreamInfo, probe,
    RenderResult, render_media, check_output,
    run_ffmpeg, ffmpeg_stderr, ffmpeg_executable, ffprobe_executable,
    FFmpegError, FFmpegNotFoundError, has_filter, ffmpeg_version,
    default_encode_args, faststart_args, scale_filter,
    parse_time, format_time, format_timecode, parse_frame_rate,
)
from kideoditor_kit.core.filter import quote_filter_path, escape_filter_text
from kideoditor_kit.adapters.ffmpeg import (
    FFmpegError, FFmpegNotFoundError, probe, render_media, check_output,
    default_encode_args, faststart_args, scale_filter,
    quote_filter_path, escape_filter_text,
)
```

- `probe(path) -> MediaInfo` — ffprobe-backed metadata (`summary()`/`to_dict()` for JSON).
- `render_media(args, out, *, sources=None, dry_run=False, force=False, overwrite=True,
  probe_output=True, artifacts=None, extra=None, timeout=None) -> RenderResult` — shared
  render pipeline with in-place protection, temp-swap `force`, dry-run command planning and
  output probing.
- `RenderResult(output, command, info, dry_run, artifacts, extra)` — returned by every render
  operation.

## Domains

```python
from kideoditor_kit.domains.edit import trim, split, concat, crop, resize, rotate, flip, speed, fade, loop, reverse, fps, remux, strip_metadata, extract_frames, thumbnail, contact_sheet, gif
from kideoditor_kit.domains.vfx import apply_filter, color, curves, lut, blur, sharpen, vignette, grain, pixelate, edge_detect, posterize, sepia, negate, black_and_white, denoise, glitch, vhs, zoom_pan, stabilize, interpolate, echo, key_background, EffectChain, apply_chain
from kideoditor_kit.domains.compose import overlay, watermark, stack, transition, text, title_card, position_expression, build_drawtext_filter, TRANSITIONS
from kideoditor_kit.domains.audio import extract_audio, mute, replace_audio, normalize_loudness
from kideoditor_kit.domains.subtitles import Cue, parse_srt, parse_vtt, format_srt, format_vtt, load_subtitles, save_subtitles, convert_subtitles, shift_subtitles, scale_subtitles, validate_subtitles, burn_subtitles
from kideoditor_kit.domains.analysis import detect_scenes, detect_black, detect_freeze, detect_silence, measure_loudness, compare_media, check_media
from kideoditor_kit.domains.export import ExportPreset, load_export_preset, list_export_presets, preset_to_ffmpeg_args, render_export
from kideoditor_kit.domains.timeline import Canvas, Clip, AudioClip, TimelineProject, load_timeline, validate_timeline, plan_timeline, build_timeline_command, render_timeline
from kideoditor_kit.pipeline import load_pipeline, validate_pipeline, plan_pipeline, run_pipeline
from kideoditor_kit.presets import list_presets, get_preset
```

All render operations accept `dry_run=False, force=False, overwrite=True` and return
`RenderResult`; argument validation raises `ValueError`, missing media raises
`FileNotFoundError`. FFmpeg-backed implementations live in `adapters/ffmpeg/<domain>.py` and
are re-exported from `domains/<domain>/__init__.py`.

## CLI

`uv run kd --help`, `uv run kd doctor`, `uv run kd <domain> --help`. Domains:
`media`, `edit`, `vfx`, `compose`, `audio`, `subtitle`, `analyze`, `export`, `preset`,
`timeline`, `pipeline`, plus top-level `version` and `doctor`. Backend discovery:
`kd backend list`; backend-specific commands use engine namespaces such as `kd ffmpeg info`.
Pipeline steps accept optional `backend` (default `"ffmpeg"`).

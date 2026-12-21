# kideoditor-kit

**Kideoditor Kit** — a programmable multi-engine video editing toolkit for media inspection,
editing, effects, compositing, audio-on-video, subtitles, analysis, timelines and cached
pipelines. FFmpeg is the current built-in engine behind a small backend registry/contract layer.

The package is `kideoditor_kit`, the CLI is `kd`. The SDK is project-agnostic: video projects
depend on `kideoditor-kit`, never the other way around.

```python
from kideoditor_kit import sdk
from kideoditor_kit.domains.edit import trim, resize
from kideoditor_kit.domains.vfx import apply_chain, color
from kideoditor_kit.domains.compose import overlay, watermark, transition, title_card
from kideoditor_kit.domains.export import render_export, ExportPreset
from kideoditor_kit.domains.timeline import TimelineProject, render_timeline
from kideoditor_kit.pipeline import run_pipeline
```

Runtime requirements: Python 3.12+ and `ffmpeg`/`ffprobe` on `PATH` (override with
`KIDEODITOR_FFMPEG` / `KIDEODITOR_FFPROBE`). Python dependencies stay light (`typer`, `rich`,
`pydantic`, `pyyaml`). FFmpeg-specific code lives under `adapters/ffmpeg/`; `contracts/`,
`execution/`, `application/` and `sdk/` are the multi-engine extension boundary. Existing
`core.*` imports remain available as compatibility shims.

```sh
uv sync                 # dev setup
uv run kd --help
uv run kd doctor --json
```

## CLI

Every command supports `--help`; render commands support `--dry-run` (print the planned ffmpeg
command, write nothing) and `--force` (allow overwriting an input path via temp-file swap).
Time options accept seconds or `HH:MM:SS(.ms)`.

```
# Inspect media
kd media probe clip.mp4 --json
kd doctor --json

# Editing
kd edit trim clip.mp4 -o cut.mp4 --start 0:02 --end 0:10
kd edit split clip.mp4 --out-dir parts --at 2,5.5
kd edit concat a.mp4 b.mp4 c.mp4 -o joined.mp4
kd edit crop clip.mp4 -o crop.mp4 --width 1080 --height 1080 --x 420 --y 0
kd edit resize clip.mp4 -o 1080p.mp4 --width 1920 --height 1080 --mode fit
kd edit rotate clip.mp4 -o rotated.mp4 --degrees 90
kd edit flip clip.mp4 -o flipped.mp4 --axis horizontal
kd edit speed clip.mp4 -o fast.mp4 --factor 1.5
kd edit fade clip.mp4 -o faded.mp4 --fade-in 0.5 --fade-out 1.0
kd edit loop clip.mp4 -o looped.mp4 --times 3
kd edit reverse clip.mp4 -o reversed.mp4
kd edit fps clip.mp4 -o 60fps.mp4 --fps 60
kd edit remux clip.mp4 -o clip.mkv
kd edit strip-metadata clip.mp4 -o clean.mp4
kd edit extract-frames clip.mp4 --out-dir frames --fps 2
kd edit thumbnail clip.mp4 -o thumb.jpg --at 1.5 --width 640
kd edit contact-sheet clip.mp4 -o sheet.png --count 12 --columns 4 --width 320
kd edit gif clip.mp4 -o preview.gif --start 0.5 --duration 3 --fps 12 --width 480

# VFX
kd vfx apply clip.mp4 -o filtered.mp4 --filter "eq=contrast=1.1,vignette"
kd vfx chain apply clip.mp4 -o graded.mp4 --preset cinematic
kd vfx chain apply clip.mp4 -o graded.mp4 --config my-look.yaml
kd vfx chain validate my-look.yaml
kd vfx color clip.mp4 -o color.mp4 --brightness 0.05 --contrast 1.1 --saturation 1.2 --hue-deg 5 --temperature 5600
kd vfx curves clip.mp4 -o curves.mp4 --preset cross_process
kd vfx lut clip.mp4 look.cube -o lut.mp4
kd vfx blur clip.mp4 -o blur.mp4 --sigma 4
kd vfx sharpen clip.mp4 -o sharp.mp4 --amount 1.2
kd vfx vignette clip.mp4 -o vignette.mp4
kd vfx grain clip.mp4 -o grain.mp4 --strength 8 --seed 7
kd vfx pixelate clip.mp4 -o pixel.mp4 --size 24
kd vfx edge-detect clip.mp4 -o edges.mp4
kd vfx posterize clip.mp4 -o poster.mp4 --levels 6
kd vfx sepia clip.mp4 -o sepia.mp4
kd vfx negate clip.mp4 -o negate.mp4
kd vfx black-and-white clip.mp4 -o bw.mp4
kd vfx denoise clip.mp4 -o clean.mp4 --strength 4
kd vfx glitch clip.mp4 -o glitch.mp4 --strength 1.2 --seed 3
kd vfx vhs clip.mp4 -o vhs.mp4
kd vfx zoom-pan clip.mp4 -o kenburns.mp4 --start-zoom 1.0 --end-zoom 1.25
kd vfx stabilize clip.mp4 -o stable.mp4
kd vfx interpolate clip.mp4 -o smooth.mp4 --fps 60 --mode mci
kd vfx echo clip.mp4 -o echo.mp4 --frames 4 --decay 0.5
kd vfx key-background clip.mp4 -o keyed.mp4 --key-color 0x00ff00 --background black

# Compositing
kd compose overlay base.mp4 overlay.mp4 -o pip.mp4 --x 1200 --y 60 --scale-width 640 --start 2 --end 8
kd compose watermark clip.mp4 logo.png -o branded.mp4 --position bottom-right --width 160 --opacity 0.8
kd compose stack a.mp4 b.mp4 -o side.mp4 --layout hstack
kd compose stack a.mp4 b.mp4 c.mp4 d.mp4 -o grid.mp4 --layout grid --columns 2 --cell-width 640 --cell-height 360
kd compose transition a.mp4 b.mp4 -o joined.mp4 --type fade --duration 1.0
kd compose text clip.mp4 -o captioned.mp4 --text "Episode 1" --position top --font-size 64 --box
kd compose title-card -o title.mp4 --text "My Film" --width 1920 --height 1080 --duration 3

# Audio on video
kd audio extract clip.mp4 -o audio.wav
kd audio extract clip.mp4 -o audio.mp3 --bitrate 256k
kd audio mute clip.mp4 -o silent.mp4
kd audio replace clip.mp4 music.wav -o final.mp4
kd audio replace clip.mp4 music.wav -o mixed.mp4 --mix
kd audio loudness clip.mp4
kd audio normalize clip.mp4 -o normalized.mp4 --target-lufs -14 --true-peak -1.5

# Subtitles
kd subtitle inspect captions.srt
kd subtitle validate captions.srt
kd subtitle shift captions.srt -o shifted.srt --offset 0.5
kd subtitle scale captions.srt -o retimed.srt --factor 1.05 --origin 0
kd subtitle convert captions.srt -o captions.vtt --to vtt
kd subtitle burn clip.mp4 captions.srt -o subtitled.mp4 --style "FontSize=24"

# Analysis
kd analyze scenes clip.mp4 --threshold 0.3
kd analyze black clip.mp4 --min-duration 0.5
kd analyze freeze clip.mp4 --min-duration 0.5
kd analyze silence clip.mp4 --threshold-db -40 --min-duration 0.5
kd analyze loudness clip.mp4
kd analyze compare encode_a.mp4 encode_b.mp4 --metric ssim
kd analyze compare a.mp4 b.mp4 --metric psnr
kd analyze check clip.mp4 --min-width 1280 --min-height 720 --require-audio

# Export presets
kd export list
kd export show youtube-1080p
kd export render clip.mp4 -o final.mp4 --preset youtube-1080p
kd export render clip.mp4 -o short.mp4 --preset shorts-1080p
kd preset list --kind exports
kd preset list --kind vfx
kd preset show cinematic --kind vfx

# Timeline projects
kd timeline validate project.yaml
kd timeline plan project.yaml
kd timeline render project.yaml -o final.mp4
kd timeline render project.yaml -o final.mp4 --dry-run

# Cached pipelines
kd pipeline validate pipeline.yaml
kd pipeline plan pipeline.yaml
kd pipeline run pipeline.yaml
kd pipeline run pipeline.yaml --workdir renders --only look --force
kd pipeline run pipeline.yaml --dry-run

# Backends
kd backend list
kd ffmpeg info

# Version
kd --version
kd version --json
```

Output follows the same contract as `toikhoi-kit`: a TTY gets concise human text, piped stdout
gets a JSON envelope automatically, and `--format json|text` (or `--json`) forces either. The
envelope is `{schema_version, command, status, data, warnings, artifacts}`. Exit codes: `0`
ok, `1` execution error, `2` bad arguments/usage (including in-place refusal), `3` resource not
found, `4` validation/quality check failed, `5` provider (reserved), `6` external dependency
missing (ffmpeg/ffprobe). Commands never overwrite a source file unless `--force`; with
`--force` the render goes to a hidden temp file beside the target and swaps atomically.

## Formats

### VFX chain / look YAML (`presets/vfx/*.yaml`, `examples/vfx/look.yaml`)

```yaml
name: warm-dream
description: Warm soft look.
filters:
  - eq: {contrast: 1.05, saturation: 1.08, gamma: 1.02}
  - colortemperature: {temperature: 5200}
  - gblur: {sigma: 0.6}
  - vignette: {}
  - noise: {alls: 4, allf: "t+u", all_seed: 7}
```

Each filter entry is either a string (`"eq=contrast=1.1"`) or a single-key mapping
(`{filter_name: {option: value}}` or empty/null options); chains join with commas into `-vf`.

Bundled looks: `cinematic`, `teal-orange`, `warm-film`, `cold-noir`, `vintage`,
`black-and-white`, `dreamy`, `vhs`.

### Timeline YAML (`examples/timelines/sample.yaml`)

```yaml
name: promo
canvas: {width: 1920, height: 1080, fps: 30, background: black}
clips:
  - {source: clips/intro.mp4, start: 0, at: 0, duration: 4, track: 0, fit: contain}
  - {source: clips/overlay.mp4, start: 2, at: 0.5, duration: 3, track: 1, fit: cover,
     filters: ["eq=contrast=1.05"]}
audio:
  - {source: audio/music.wav, start: 0, loop: true, volume_db: -6, fade_in: 1.0}
subtitles: captions.srt
```

Clips fill the canvas via `fit` (`contain` pad / `cover` crop / `stretch`); higher `track`
paints over lower tracks; `filters` are pass-through ffmpeg video filter strings; `muted`
drops clip audio; audio clips support `loop`, `volume_db`, `fade_in`, `fade_out`, `start`,
`at`, `duration`. Time fields also accept `HH:MM:SS(.ms)` strings; relative paths resolve
against the timeline file's directory. Timeline v1 has no transitions between clips.

### Pipeline YAML (`examples/pipelines/pipeline.yaml`)

```yaml
source: clips/input.mp4
workdir: renders
steps:
  - id: cut
    op: edit.trim
    args: {start: 0, end: 5}
    out: cut.mp4
  - id: look
    op: vfx.apply_chain
    args: {preset: cinematic}
    out: graded.mp4
  - id: final
    op: export.render
    args: {preset: youtube-1080p}
    out: final.mp4
```

Steps chain single-input ops: each step's input is the previous step's output (or its own
`source` override; the first defaults to config `source`). Each step may set `backend`
(default `ffmpeg`); backends are validated against the registry and future engines register
their own ops via `pipeline.register_ops`. Known path args (`chain`, `audio`, `overlay`,
`subtitles`, `image`, `music`, `fonts_dir`) resolve against the config directory. Built-in
FFmpeg ops: `edit.*` (trim, crop, resize, rotate, flip, speed, fade, loop, reverse, fps,
remux, strip_metadata, thumbnail, contact_sheet, gif), `vfx.*` (all VFX functions incl.
`apply_chain`), `export.render`, `audio.{extract,mute,normalize}`, `compose.{overlay,watermark,
text}`, `subtitle.burn`. Cache manifest lives at `<workdir>/.kideo/manifest.json`; steps are
keyed by backend + op + resolved args + input file fingerprint + upstream key. `--force`
reruns, `--only` selects steps, `--dry-run` plans commands without rendering or writing the
manifest.

### Export presets (`presets/exports/*.yaml`)

Bundled: `youtube-1080p`, `youtube-4k`, `youtube-720p`, `shorts-1080p`, `tiktok-1080p`,
`instagram-reel`, `instagram-square`, `web-h264-720p`, `webm-vp9-1080p`, `prores-master`,
`archive-ffv1`. Fields: `name`, `description`, `video_codec`, `video_preset`, `crf`,
`video_bitrate`, `pixel_format`, `audio_codec`, `audio_bitrate`, `audio`, `width`, `height`,
`fit` (`fit|cover|stretch`), `fps`, `filters`, `extra_args`; unknown fields are rejected.
Preset files are package data (force-included in the wheel) and loaded from
`presets_dir()` (package dir first, repo-root fallback, `KIDEODITOR_PRESETS_DIR` override).

## Modules

| Module | Responsibility |
| --- | --- |
| `core` | Backend-independent timebase; lazy compatibility re-exports for legacy media/FFmpeg imports |
| `contracts` | `MediaInfo`/`StreamInfo`, capability names, small `Backend`/`MediaProbe` protocols |
| `execution` | Local process execution (`run_process`) and executable discovery (`find_executable`) |
| `adapters` | `BackendRegistry`, default FFmpeg backend, and canonical `adapters/ffmpeg/` client/probe/filter/args/render + per-domain implementations |
| `application` | Use cases: `list_backends`, `resolve_backend`, `probe_media` |
| `sdk` | Curated public Python API (media, backends, timeline, pipeline) |
| `domains.edit` | Trim, split, concat, crop, resize, rotate, flip, speed, fade, loop, reverse, fps, remux, metadata strip, frame extraction, thumbnail, contact sheet, GIF |
| `domains.vfx` | Curated VFX filters + pure builders, `EffectChain`/YAML chain parsing, bundled look presets, `apply_chain` |
| `domains.compose` | Overlay, watermark, stack (hstack/vstack/grid), xfade transitions with acrossfade, drawtext text overlays, title cards |
| `domains.audio` | Audio extraction, mute, replace/mix audio, single-pass EBU R128 loudness normalization |
| `domains.subtitles` | Cue model, SRT/VTT parse/format, shift/scale retiming, validation, burn-in filter |
| `domains.analysis` | Scene/black/freeze/silence detection, EBU R128 loudness measurement, SSIM/PSNR compare, media quality checks, pure parsers |
| `domains.export` | Strict `ExportPreset` model, preset loading, ffmpeg arg builder, `render_export` |
| `domains.timeline` | Typed Canvas/Clip/AudioClip/TimelineProject, load/validate, planner, renderer |
| `presets` | YAML preset loader (`Preset`, `list_presets`, `get_preset`, `presets_dir`) |
| `pipeline` | Pipeline config models (optional per-step `backend`), per-backend op registry/path resolution, cached sequential runner |
| `cli` | Typer app `kd` with lazy loading, shared options/context/output/errors, `commands/<domain>.py`, `backend list` and engine namespaces |

FFmpeg-backed domain implementations live under `src/kideoditor_kit/adapters/ffmpeg/`; the
matching `domains/` modules keep pure models/parsers and re-export adapter ops through
compatibility shims. Package layout: contracts, execution, adapters and application in
`src/kideoditor_kit/{contracts,execution,adapters,application}`, curated public API in
`src/kideoditor_kit/sdk`, domains under `src/kideoditor_kit/domains/*`, pipeline under
`src/kideoditor_kit/pipeline`, preset loader under `src/kideoditor_kit/presets`, CLI under
`src/kideoditor_kit/cli`. Presets live in root `presets/{exports,vfx}/`; examples in
`examples/`; docs in `docs/`. See `docs/architecture/overview.md`, `docs/api/README.md`,
`docs/development/README.md` and `docs/decisions/README.md`.

## Development

```sh
uv sync
uv run pytest
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy src/kideoditor_kit
uv run kd --help
uv run python examples/quickstart.py
```

CI runs lint/format, typecheck, the full pytest suite (with `ffmpeg` installed) and `uv build`
in GitHub Actions (`.github/workflows/ci.yml`) on every push/PR. Locally run targeted tests for
the area you changed (`tests/unit/<area>`, `tests/integration/<area>`); integration tests build
tiny synthetic clips via `tests/fixtures/media.py`.

## Known limitations

- `kd edit concat` uses the concat demuxer; inputs should share resolution, fps and stream
  layout. Re-encoding is default; `--copy` remuxes stream copy (keyframe-aligned).
- `kd edit speed` uses `setpts` plus an fps rescale (`fps='source_fps*factor'`) to keep frame
  durations correct; pitch-preserving audio uses `atempo` stages.
- `kd vfx zoom-pan`/`key-background`/`kd edit fade --fade-out`/`kd audio normalize`/`kd
  analyze *` probe the input (ffprobe) where geometry/duration/streams are required; dry-run on
  a pipeline step whose input is a not-yet-created upstream output can fail for those ops.
- `kd compose transition` cross-fades audio only when both clips have audio (otherwise drops
  audio) and normalizes clip B to clip A's dimensions/fps.
- `kd compose title-card` renders video only (no input source, so no in-place refusal).
- `kd audio normalize` is single-pass `loudnorm` (dynamic mode), not two-pass linear.
- `kd audio loudness` and `kd analyze loudness` measure EBU R128 integrated loudness/LRA/true
  peak from ffmpeg `ebur128`; unusual or silent audio may report missing (`null`) fields.
- Timeline v1 has no transitions or timeline diff; timeline rendering probes every unique
  source for duration/audio presence. Pipeline steps are single-input; multi-input ops (concat,
  stack, transition, audio replace) are CLI commands for now.
- FFmpeg `drawtext`/`subtitles` may print harmless fontconfig/libass warnings on stderr.
- `kd doctor` reports optional filters and Python extras; required checks are Python 3.12+,
  core Python modules and ffmpeg/ffprobe.

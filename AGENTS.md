# DOX framework

- DOX is a highly performant AGENTS.md hierarchy installed here.
- Agent must follow DOX instructions across any edits.

## Core Contract

- AGENTS.md files are binding work contracts for their subtrees.
- Work products, source materials, instructions, records, assets, and durable docs must stay understandable from the nearest applicable AGENTS.md plus every parent AGENTS.md above it.

## Read Before Editing

1. Read the root AGENTS.md.
2. Identify every file or folder you expect to touch.
3. Walk from the repository root to each target path.
4. Read every AGENTS.md found along each route.
5. If a parent AGENTS.md lists a child AGENTS.md whose scope contains the path, read that child and continue from there.
6. Use the nearest AGENTS.md as the local contract and parent docs for repo-wide rules.
7. If docs conflict, the closer doc controls local work details, but no child doc may weaken DOX.

Do not rely on memory. Re-read the applicable DOX chain in the current session before editing.

## Update After Editing

Every meaningful change requires a DOX pass before the task is done. Update the closest owning AGENTS.md when a change affects purpose, scope, ownership, durable structure, contracts, workflows, operating rules, required inputs/outputs/permissions/constraints/side effects/artifacts, or AGENTS.md structure. Update parent docs when parent-level structure or child index changes; update child docs when parent changes alter local rules. Remove stale or contradictory text immediately. Small edits that do not change behavior or contracts may leave docs unchanged, but the DOX pass still must happen.

## Hierarchy

- Root AGENTS.md is the DOX rail: project-wide instructions, global preferences, durable workflow rules, and the top-level Child DOX Index.
- Child AGENTS.md files own domain-specific instructions and their own Child DOX Index.
- The closer a doc is to the work, the more specific and practical it must be.

## Child Doc Shape

Default section order: Purpose, Ownership, Local Contracts, Work Guidance, Verification, Child DOX Index.
Keep docs concise, current, and operational. Document stable contracts, not diary entries. Delete stale notes instead of explaining history.

## Closeout

1. Re-check changed paths against the DOX chain.
2. Update nearest owning docs and any affected parents or children.
3. Refresh every affected Child DOX Index.
4. Remove stale or contradictory text.
5. Run existing verification when relevant.
6. Report any docs intentionally left unchanged and why.

## User Preferences

### Project Rules (kideoditor-kit)

**kideoditor-kit** is a standalone, project-agnostic video editing and VFX SDK (Python
3.12+, managed by `uv`). The package is `kideoditor_kit`, the CLI is `kd`. Never hardcode a
specific project, clip name, absolute path, asset, resolution or timeline in SDK code or presets.

- Use `uv` for development: `uv sync`, `uv run pytest`, `uv run kd ...`, `uv run ruff ...`,
  `uv run mypy ...`. Do not install dependencies globally.
- Locally run only targeted tests for the area you changed; GitHub Actions CI runs the full
  suite, lint, typecheck and build on every push/PR. CI installs `ffmpeg` (which provides
  `ffmpeg` and `ffprobe`) because integration tests generate tiny synthetic clips.
- Install or refresh the `kd` CLI (after CLI changes) with `just install`
  (`uv tool install --force --editable .`); do not use ad-hoc install commands.
- Do not edit `pyproject.toml` / `uv.lock` unless you are the lead; ask for dependencies.
  Runtime dependencies are intentionally light: `typer`, `rich`, `pydantic`, `pyyaml`; current
  media work is FFmpeg/ffprobe via the `adapters/ffmpeg` backend.
- FFmpeg/ffprobe are resolved from `KIDEODITOR_FFMPEG` / `KIDEODITOR_FFPROBE` first, then
  `PATH`. Missing binaries raise `FFmpegNotFoundError` (CLI exit 6).
- All media processing is non-destructive: operations return a new `RenderResult` and write
  only to caller-specified paths. `render_media` refuses an output path that equals any input
  source unless `force=True`; with `force=True` it renders to a hidden temp file beside the
  target and atomically swaps it, because ffmpeg cannot read and write the same path.
- Deterministic algorithms (`grain`, `glitch`, etc.) accept an explicit `seed`; defaults are fixed.
- Module folders use `__init__.py` re-exports for their public API. Keep APIs typed, small and
  documented (one-line docstrings are enough for trivial code).
- Each domain ships unit tests under `tests/unit/<area>/` (no FFmpeg needed where feasible) and
  integration tests under `tests/integration/<area>/` using synthetic clips from
  `tests/fixtures/media.py`. No network calls in tests; no real media assets in the repo.
- Keep tests fast (<5 s each) with tiny synthetic clips (e.g. 160x120 @ 10 fps, 0.5-1 s).
- Other agents may be editing sibling folders in the same workspace. Touch only files you own.
- Do not leave scratch files in the repo; write outputs to `tmp_path` in tests.
- This repo does not use loop engineering / LOOP.mdc / issue-tracker progress reporting.

### Architecture Principles

Code follows **Clean Architecture**: dependencies point inward. Package boundaries:

- `core/` holds backend-independent timebase primitives; legacy media/ffmpeg names are
  lazy compatibility re-exports.
- `contracts/` owns stable models (`MediaInfo`, `StreamInfo`), capability names and small
  `Backend` / `MediaProbe` protocols; it imports no adapters, application, domains or CLI.
- `execution/` is the only layer that invokes subprocesses (`run_process`) or resolves
  executables (`find_executable`); it imports only the standard library.
- `adapters/ffmpeg/` owns all FFmpeg/ffprobe implementation and FFmpeg-specific argument/filter
  builders. `adapters/registry.py` registers backends by name and capability.
- `application/` orchestrates use cases (`list_backends`, `resolve_backend`, `probe_media`)
  without exposing engine details to callers.
- `domains/` keeps pure models, parsers, validation and compatibility shims; FFmpeg-backed
  implementations live in `adapters/ffmpeg/<domain>.py`, and domain shims re-export them.
- `sdk/` is the curated public Python API; `cli/` orchestrates SDK/application calls and
  contains no media logic. `pipeline/` orchestrates domain ops through a backend-aware
  registry and imports them lazily per call.

Domain pure modules import only `core`, `presets`, sibling domains and stdlib; they never
import `cli` or `pipeline`. Adapters never import `cli` or `pipeline`.

#### SOLID

- **S**: One reason to change per module.
- **O**: Extend behavior with new types (new effect builder, new export preset) instead of
  editing stable code.
- **L**: Subtypes must honor base contracts (every render op returns `RenderResult`).
- **I**: Small, role-specific interfaces.
- **D**: Inner layers depend on abstractions (`contracts`, `execution`), not concrete engines;
  engine-specific code stays in `adapters/`.

#### Deep modules

Prefer modules with simple interfaces and substantial hidden complexity (e.g. timeline
planner builds a full filter_complex graph behind `render_timeline`). Avoid shallow
pass-through wrappers. Split only when a module hides real complexity.

### Core & Media Contracts (`core/`, `contracts/`, `adapters/`, `execution/`)

Canonical imports live in `adapters.ffmpeg`, `contracts` and `application`; the old `core`
imports remain as lazy compatibility re-exports (including `core.ffmpeg`, `core.filter`,
`core.render`, `core.models`). New code should use:

```python
from kideoditor_kit.adapters.ffmpeg import (
    FFmpegError, FFmpegNotFoundError, probe, run_ffmpeg, ffmpeg_stderr,
    RenderResult, render_media, check_output,
    default_encode_args, faststart_args, scale_filter,
    quote_filter_path, escape_filter_text,
)
from kideoditor_kit.contracts import Backend, MediaInfo, StreamInfo, MediaProbe
from kideoditor_kit.adapters import BackendRegistry, get_registry
from kideoditor_kit.execution import run_process, find_executable
from kideoditor_kit.application import list_backends, resolve_backend, probe_media
from kideoditor_kit.sdk import (
    probe_media, MediaInfo, RenderResult, TimelineProject, render_timeline,
    load_pipeline, run_pipeline,
)
```

- `execution.run_process(command, *, timeout=None, cwd=None) -> ProcessResult` captures text
  stdout/stderr and raises `ProcessNotFoundError` / `ProcessTimeoutError`; `find_executable`
  checks an optional env var override before `PATH`. No other SDK module calls `subprocess`.
- `contracts` defines `MediaInfo`/`StreamInfo`, capability string constants, and small
  `Backend` (`name`, `capabilities`, `available()`, `version()`) and `MediaProbe` protocols.
- `adapters.registry` provides `BackendRegistry` (`register`, `get`, `resolve`,
  `list`), `create_registry()` and the process-wide `get_registry()`; default registry contains
  the `ffmpeg` backend (advertises all current capabilities, available when both binaries
  resolve). `application.probe_media` resolves a `media.probe` backend and delegates to it.
- `sdk` is the curated public API for scripts; import `kideoditor_kit.sdk` explicitly when you
  want the full surface (keeps `kd --version`/`--help` light).

- `probe(path) -> MediaInfo`: ffprobe JSON → pydantic models `MediaInfo`/`StreamInfo`.
  `MediaInfo` properties: `.video`, `.audio`, `.video_streams`, `.audio_streams`,
  `.has_video`, `.has_audio`, `.width`, `.height`, `.fps`, `.pix_fmt`, `.sample_rate`,
  `.channels`, `.video_codec`, `.audio_codec`, `.resolution`, `.rotation`, `.duration`,
  `.summary()`, `.to_dict()`.
- `RenderResult(output, command, info, dry_run, artifacts, extra)`: returned by every render
  operation; `.to_dict()` includes summary fields plus extra. `extra` carries op-specific
  details (params, preset name, timeline metadata, frame file list, etc.).
- `render_media(args, out, *, sources=None, dry_run=False, force=False, overwrite=True,
  probe_output=True, artifacts=None, extra=None, timeout=None) -> RenderResult`: enforces the
  in-place rule, creates parent dirs for real runs, runs `run_ffmpeg` (or only builds the
  command in dry-run), swaps temp output on `force` in-place writes, probes output unless
  `probe_output=False`. Operations pass the full ffmpeg argument list including output path
  as the last argument (render_media redirects that argument for in-place force).
- `run_ffmpeg(args, *, dry_run=False, overwrite=True, timeout=None, cwd=None) -> list[str]`:
  prepends `ffmpeg -hide_banner -nostdin -loglevel error -y|-n`, raises `FFmpegError` with
  stderr tail on failure. `ffmpeg_stderr(args, loglevel="info")` runs analysis commands and
  returns stderr for parsers. `ffmpeg_executable()`, `ffprobe_executable()`,
  `ffmpeg_available()`, `ffmpeg_version()`, `has_filter(name)`.
- `default_encode_args(out, *, video=True, audio=True, crf=None, video_preset="fast")`:
  libx264/fast/crf20/yuv420p + aac/192k + `+faststart` for `.mp4/.m4v/.mov`.
  `faststart_args(out)`; `scale_filter(width, height, *, mode="fit"|"cover"|"stretch",
  background="black")`.
- `check_output(sources, out, *, force=False)`: raise `ValueError` when `out` resolves to an
  existing source and `force` is false.
- Timebase: `parse_time(value, fps=30)` accepts numeric seconds, `"SS"`, `"MM:SS"`,
  `"HH:MM:SS(.ms)"`, `"HH:MM:SS:FF"` (and leading sign); `format_time`,
  `format_timecode`, `parse_frame_rate`, `seconds_to_frames`, `frames_to_seconds`,
  `snap_seconds`.
- Filter escaping: `quote_filter_path(path)` (single-quoted escaped absolute path for filter
  options) and `escape_filter_text(text)` (literal text in filter option values).

### Module Map

| Area | Files | Public API |
| --- | --- | --- |
| core | `core/*` | backend-independent `timebase`; lazy compatibility re-exports for legacy `core.ffmpeg`/`filter`/`render`/`models` and `core.__init__` exports |
| execution | `execution/*` | `ProcessResult`, `run_process`, `find_executable`, `ExecutionError`, `ProcessNotFoundError`, `ProcessTimeoutError` |
| contracts | `contracts/*` | `MediaInfo`, `StreamInfo`, capability constants, `Backend`/`MediaProbe` protocols |
| adapters | `adapters/*`, `adapters/ffmpeg/*` | `BackendRegistry`, `create_registry`, `get_registry`, `FFmpegBackend`; canonical FFmpeg client/probe/filter/arg/render helpers and per-domain FFmpeg implementations (`edit`, `vfx`, `compose`, `audio`, `analysis`, `subtitles`, `export`, `timeline`) |
| application | `application/*` | `list_backends`, `resolve_backend`, `probe_media` use cases |
| sdk | `sdk/*` | curated public Python API re-exports (media, backends, timeline, pipeline) |
| domains.edit | `domains/edit/*` | `trim`, `split`, `concat`, `crop`, `resize`, `rotate`, `flip`, `speed`, `fade`, `loop`, `reverse`, `fps`, `remux`, `strip_metadata`, `extract_frames`, `thumbnail`, `contact_sheet`, `gif` (public shims over `adapters/ffmpeg/edit.py`); CLI `kd edit ...` |
| domains.vfx | `domains/vfx/*`, `presets/vfx/*` | curated filters (`color`, `curves`, `lut`, `blur`, `sharpen`, `vignette`, `grain`, `pixelate`, `edge_detect`, `posterize`, `sepia`, `negate`, `black_and_white`, `denoise`, `glitch`, `vhs`, `zoom_pan`, `stabilize`, `interpolate`, `echo`, `key_background`, `apply_filter`), `EffectChain`/`apply_chain` with YAML filter-spec chains and bundled look presets; CLI `kd vfx ...` |
| domains.compose | `domains/compose/*` | `overlay`, `watermark`, `position_expression`, `stack` (hstack/vstack/grid), `transition` (xfade/acrossfade, `TRANSITIONS`), `text`/`build_drawtext_filter`, `title_card`; CLI `kd compose ...` |
| domains.audio | `domains/audio/*` | `extract_audio`, `mute`, `replace_audio` (with `mix`), `normalize_loudness` (single-pass loudnorm); CLI `kd audio ...` |
| domains.subtitles | `domains/subtitles/*` | `Cue`, `parse_srt`, `parse_vtt`, `format_srt`, `format_vtt`, `parse_timestamp`, `format_timestamp`, `detect_subtitle_format`, `load_subtitles`, `save_subtitles`, `convert_subtitles`, `shift_subtitles`, `scale_subtitles`, `validate_subtitles`, `burn_subtitles`; CLI `kd subtitle ...` |
| domains.analysis | `domains/analysis/*` | `detect_scenes`, `detect_black`, `detect_freeze`, `detect_silence`, `measure_loudness`, `compare_media` (SSIM/PSNR), `check_media`, pure output parsers; CLI `kd analyze ...` |
| domains.export | `domains/export/*`, `presets/exports/*` | `ExportPreset`, `load_export_preset`, `list_export_presets`, `preset_to_ffmpeg_args`, `render_export`; CLI `kd export list|show|render` |
| domains.timeline | `domains/timeline/*` | `Canvas`, `Clip`, `AudioClip`, `TimelineProject`, `load_timeline`, `validate_timeline`, `plan_timeline`, `build_timeline_command`, `render_timeline`; CLI `kd timeline validate|plan|render` |
| preset library | `presets/__init__.py`, `presets/{exports,vfx}/*.yaml` | `Preset`, `list_presets`, `get_preset`, `presets_dir` (env `KIDEODITOR_PRESETS_DIR` override; package data first, repo-root fallback) |
| pipeline | `pipeline/*` | `PipelineConfig`, `PipelineStep`, `load_pipeline`, `validate_pipeline`, `plan_pipeline`, `run_pipeline`, `StepResult`, `registry(backend=...)`, `register_ops`, `resolve_args`; CLI `kd pipeline validate|plan|run` |

### CLI Contracts (`cli/`)

- `cli/__init__.py` exposes console entry `main` (`kideoditor_kit.cli:main`) with a no-Typer
  `--version` fast path and lazy `app` attribute. `app.py` registers lazy domain command
  modules; add new command modules to `_LAZY_COMMANDS` instead of importing eagerly. Keep SDK
  imports inside impls/lambdas so `--help` stays light.
- Capability commands stay domain-named (`kd media probe`, `kd edit ...`, etc.); engine-specific
  commands live under a backend namespace (`kd ffmpeg info` in `cli/commands/engines/ffmpeg.py`).
  `kd backend list` lists registered backends/capabilities/availability/version via
  `application.list_backends`. Future engines add a `commands/engines/<engine>.py` module and a
  lazy entry; no empty engine packages are created up front.
- Command shape: `kd <domain> [resource] <action> [args] [options]`; domain nouns, verb
  actions, kebab-case names and flags. `--format` is reserved for the CLI output format
  (`text|json`) — never use `--format` for a domain value (e.g. subtitle convert uses `--to`).
- Output contract: TTY stdout gets human text; piped stdout gets a JSON envelope automatically;
  `--format json|text` and `--json` override. Envelope schema `1.0`:
  `{schema_version, command, status, data, warnings, artifacts}`. Errors in JSON mode go to
  stderr with `error {exit_code, message, details?}`. Commands return `CommandResult` via
  `context.run_command(...)`; never print directly.
- Exit codes (`errors.ExitCode`): 0 ok, 1 execution error (ffmpeg/pipeline), 2 bad args/usage
  (ValueError from domain validation, in-place refusal), 3 resource not found (missing file,
  unknown preset/KeyError), 4 validation/quality check failed (validate/check commands emit
  `status: "failed"` on stdout with exit 4), 5 provider (reserved), 6 external dependency
  missing (ffmpeg/ffprobe/module).
- Render commands support `--dry-run` (returns planned command in `data.command` and human
  `dry-run: ...`, writes nothing) and `--force` (allow in-place overwrite via temp swap). Use
  `context.render_command_result(result, source=src)` to build their `CommandResult`.
- Time options are strings parsed with `parse_time` (`core.timebase`) via
  `context.time_value`; accept seconds and `HH:MM:SS(.ms)`.
- Tests patch `kideoditor_kit.cli.output._stdout_is_tty` for human view; contract tests live
  in `tests/contract/cli/test_cli.py`.

### VFX chains & presets

- `presets/vfx/<name>.yaml` format: `{name, description, filters}` where each filter entry is
  either a string (`"eq=contrast=1.1"`) or a single-key mapping
  (`{eq: {contrast: 1.1, saturation: 0.9}}`, `{vignette: {}}`, `{vignette: null}`). The chain
  is joined with commas into `-vf`. `apply_chain(src, out, chain=None, *, preset=None, ...)`
  accepts a YAML path `chain` or bundled `preset` name (not both, not neither).
- `EffectChain` / pure chain parsing lives in `domains/vfx`; tests cover specs without FFmpeg.
- Export presets `presets/exports/<name>.yaml` validate against `ExportPreset` (extra fields
  forbidden): `name, description, video_codec, video_preset, crf, video_bitrate, pixel_format,
  audio_codec, audio_bitrate, audio, width, height, fit, fps, filters, extra_args`. Lossless
  audio codecs (`pcm_*`, `flac`) drop `audio_bitrate`; `video_preset` is kept only for
  libx264/libx264rgb/libx265. `render_export` applies scale (fit/cover/stretch), fps, filters,
  codecs, extra args and MP4 faststart, preserving audio unless `audio: false`.

### Timeline

- Project YAML/JSON fields: `name`, `canvas {width,height,fps,background}`, `clips
  [{source,start,at,duration,track,fit,filters,muted,volume_db}]`, `audio [{source,start,at,
  duration,volume_db,loop,fade_in,fade_out}]`, optional `subtitles` path. All models forbid
  extra fields; numeric time fields accept `HH:MM:SS(.ms)` strings. Relative paths resolve
  against the timeline file's directory.
- `render_timeline` builds a lavfi color base + overlay chain ordered by `(track, index)` with
  `setpts`/`overlay enable='between(t,...)'`, mixes clip and background audio with
  `aformat`/`atrim`/`afade`/`volume`/`adelay`/`amix`, optionally burns subtitles, clamps output
  with `-t`, and encodes with default H.264/AAC args. `plan_timeline` returns metadata, inputs
  and the full ffmpeg command without writing. `render_timeline` passes every source to
  `render_media` sources so in-place overwrite is refused unless `--force`.

### Pipeline

- Config YAML/JSON: `source`, optional `workdir` (default `out`), non-empty `steps` with unique
  `id`, `op`, optional `args` mapping, `out` (relative inside workdir; no absolute/`..`),
  optional `source` override, optional `backend` (default `"ffmpeg"`). Relative config paths
  resolve against the config file's directory; explicit `--workdir` resolves relative to the
  current directory. Known path args (`chain, audio, overlay, subtitles, image, music,
  fonts_dir`) resolve relative to the config dir.
- Ops registry (`pipeline.ops.registry(backend="ffmpeg")`): built-in ffmpeg ops are
  `edit.{trim,crop,resize,rotate,flip,speed,fade,loop,reverse,fps,remux,strip_metadata,
  thumbnail,contact_sheet,gif}`, `vfx.{all domain functions}`, `export.render`,
  `audio.{extract,mute,normalize}`, `compose.{overlay,watermark,text}`, `subtitle.burn`.
  Future engines register their own op dict via `pipeline.register_ops(backend, operations)`
  (ffmpeg ops are built in and cannot be overridden); registry only returns ops for the chosen
  backend, so engines need not support a universal feature set. Multi-input ops (concat, stack,
  transition, audio replace) are CLI only. Step input is the previous step's output unless a
  step `source` overrides it.
- `plan_pipeline`/`run_pipeline` validate each step's backend against the adapter registry;
  `validate_pipeline` reports `UNKNOWN_BACKEND` and `UNKNOWN_OP` structured issues. Cache
  manifest at `<workdir>/.kideo/manifest.json`: key = SHA-256 of backend, op, resolved args,
  input fingerprint (`path,size,mtime_ns,exists`) and upstream key, truncated to 16 hex. Cached
  steps require matching key + status ok + output file present. `force` re-runs; `--only` skips
  unselected steps (status `skipped`); `--dry-run` calls ops with `dry_run=True, force=True`,
  status `planned`, writes no manifest and no outputs (ops that probe their input can fail if
  the input is a not-yet-created upstream output). Existing ffmpeg manifests re-run once after
  the backend field was added to cache keys.

### Known limitations / gotchas

- `edit.speed` must include the fps rescale (`setpts=PTS/factor,fps=fps='source_fps*factor'`);
  setpts alone keeps the old output frame rate and drops frames in this ffmpeg build.
- `edit.concat` uses the concat demuxer; inputs should share resolution/fps/stream layout.
- `compose.transition` only cross-fades audio when both clips have audio (otherwise drops
  audio); it normalizes clip B to clip A's dimensions/fps.
- `compose.title_card` has no input source, so output overwrite refusal doesn't apply.
- `audio.normalize_loudness` is a single-pass `loudnorm` (dynamic mode), not two-pass.
- Timeline v1 has no transitions/effects per clip beyond pass-through filter strings and no
  timeline diff command.
- FFmpeg drawtext emits a harmless fontconfig stderr warning in some environments.
- Tests require `ffmpeg`/`ffprobe` on PATH (CI installs `ffmpeg`).
- Compatibility shims: `core.ffmpeg` etc. re-export canonical modules, so monkeypatching a
  symbol on the old shim namespace (e.g. `core.ffmpeg.ffmpeg_executable`) does not patch the
  canonical adapter module; patch the canonical path or `adapters.ffmpeg.client`. Domain op
  shims alias the adapter module in `sys.modules` so existing domain monkeypatch paths still
  reach live code. `adapters.ffmpeg.probe` is a function attribute on the package; import
  `kideoditor_kit.adapters.ffmpeg.probe` explicitly for the module.
- Only `execution/` may call `subprocess`; new engine integrations add a `contracts` backend
  protocol implementation and `adapters/<engine>/` module (plus `commands/engines/<engine>.py`
  for engine-specific CLI) rather than adding engine code to `core/` or `domains/`.

## Verification baseline

Commands run for the v0.1 scaffold (all passing):

- `uv sync`
- `uv run pytest` — full unit/integration/contract suite with synthetic ffmpeg clips
- `uv run ruff check src tests examples/quickstart.py`
- `uv run ruff format --check src tests examples/quickstart.py`
- `uv run mypy src/kideoditor_kit`
- `uv run python examples/quickstart.py` — renders `artifacts/quickstart/` (gitignored)
- `uv run kd vfx chain validate examples/vfx/look.yaml` / `presets/vfx/cinematic.yaml`
- `uv run kd backend list --json` / `uv run kd ffmpeg info --json`
- `uv build` — sdist + wheel with `kideoditor_kit/presets/{exports,vfx}` data

Remaining ideas / deferred work: timeline transitions and per-clip audio fades, two-pass
loudnorm mode, multi-input pipeline steps (concat/stack/transition/replace audio via explicit
inputs), more export presets (hardware encoders, AV1), subtitle style presets, and optional
image/photo enhancement operations. Keep the in-place, dry-run and JSON-envelope contracts when
extending. Scratch outputs (`artifacts/`, `dist/`) are gitignored and should not be committed.

## Child DOX Index

- [`.github/AGENTS.md`](.github/AGENTS.md) — GitHub Actions CI workflow contracts.
- [`src/kideoditor_kit/AGENTS.md`](src/kideoditor_kit/AGENTS.md) — SDK package layout, module ownership and CLI contracts.
- [`src/kideoditor_kit/domains/AGENTS.md`](src/kideoditor_kit/domains/AGENTS.md) — domain modules namespace and dependency contract.
- [`tests/AGENTS.md`](tests/AGENTS.md) — test layout, synthetic fixtures and verification commands.
- [`presets/AGENTS.md`](presets/AGENTS.md) — bundled YAML export/VFX preset rules.
- [`docs/AGENTS.md`](docs/AGENTS.md) — architecture/API/development docs rules.
- [`examples/AGENTS.md`](examples/AGENTS.md) — runnable examples and sample configs.

Root owns `pyproject.toml`, `justfile`, `README.md`, `.github/` and this DOX rail.

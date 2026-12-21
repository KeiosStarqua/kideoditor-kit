# Architecture overview

`kideoditor-kit` separates **decisions** (a video project's clips, timelines, looks and export
choices living in a video project) from **capabilities** (reusable, tested video editing, VFX,
compositing, analysis and export operations in this SDK).

```
video project (clips, timelines, subtitles, pipelines, renders)
        │  imports / CLI
        ▼
kideoditor-kit
  src/kideoditor_kit/
    core          MediaInfo/StreamInfo, ffmpeg/ffprobe execution, RenderResult/render_media,
                  timebase, filter escaping
    domains/      video-production domains (no CLI/pipeline imports)
      edit        trim, split, concat, crop, resize, rotate, flip, speed, fade, loop, reverse,
                  fps, remux, strip metadata, frames, thumbnail, contact sheet, GIF
      vfx         curated effects, pure filter builders, EffectChain, YAML looks, apply_chain
      compose     overlay, watermark, stack, xfade transitions, drawtext text, title cards
      audio       extract audio, mute, replace/mix audio, single-pass loudness normalization
      subtitles   Cue, SRT/VTT parse/format, shift/scale retime, validate, burn-in
      analysis    scene/black/freeze/silence detection, EBU R128 loudness, SSIM/PSNR, checks
      export      ExportPreset model, preset loader, ffmpeg export args, render_export
      timeline    Canvas/Clip/AudioClip/TimelineProject, load/validate/plan/render
    presets/      YAML preset loader (exports + vfx kinds; package data or repo-root fallback)
    pipeline/     config models, op registry + path resolution, cached sequential runner
    cli/          Typer app `kd` (lazy command loading, JSON envelope, exit codes)
  presets/        bundled YAML: exports/*.yaml, vfx/*.yaml
  tests/          unit, integration, contract suites with synthetic ffmpeg media
```

## Rules

- Core types never import domains, pipeline or CLI code.
- Domain modules under `domains/` import only `core`, `presets`, sibling domains and stdlib;
  they never import `cli` or `pipeline`. `pipeline` imports domains lazily per op call.
- Every render operation is non-destructive: it writes only to the caller's output path, returns
  a `RenderResult`, and `render_media` refuses writing over an input path unless `force=True`
  (then renders to a temp file beside the target and swaps atomically, since ffmpeg cannot
  read/write the same path).
- FFmpeg and ffprobe are external runtime tools resolved from `KIDEODITOR_FFMPEG` /
  `KIDEODITOR_FFPROBE` then `PATH`; the Python dependency set stays small (`typer`, `rich`,
  `pydantic`, `pyyaml`).
- Presets are configuration only; no project names, asset paths or personal data live in the
  SDK or bundled presets.
- Filter/path escaping is centralized in `core.filter` (`quote_filter_path`,
  `escape_filter_text`) so every domain handles paths/colons/quotes consistently.

## Rendering flow

1. A CLI command or SDK caller validates arguments and builds an ffmpeg argument list
   (for timeline/pipeline, a `filter_complex` graph of `lavfi` color base + overlays +
   audio mix).
2. `core.render.render_media` checks output safety (`check_output`), creates parent dirs,
   prepends ffmpeg's quiet flags via `run_ffmpeg` (or only returns the command for `dry_run`),
   probes the output with `ffprobe` (`probe_output=True`) and returns `RenderResult`.
3. The CLI wraps the result with `context.render_command_result` into the shared
   `CommandResult` envelope `{schema_version, command, status, data, warnings, artifacts}`.

## Timeline and pipeline

- Timeline projects are typed pydantic models with extra fields forbidden; `plan_timeline`
  returns metadata + full command without writing, and `render_timeline` runs the graph.
  Video tracks composite in `(track, index)` order via `overlay=eof_action=pass:enable=...`
  over a lavfi color base; clip and background audio are delayed/trimmed/volumed and mixed with
  `amix=inputs=N:normalize=0`.
- Pipelines are sequential single-input steps with a content/config cache key (op + resolved
  args + input `path/size/mtime_ns` fingerprint + upstream key) stored in
  `<workdir>/.kideo/manifest.json`. Editing a step's args or its input invalidates only that
  step and downstream steps. `--only`/`--force`/`--dry-run` control selective runs.

## CLI startup and output

- `kd --version` fast-paths only `__version__`; domain command modules load lazily through
  `_LAZY_COMMANDS` so `--help` stays light.
- TTY stdout gets concise human text; piped stdout gets the JSON envelope `1.0`; `--json` and
  `--format json|text` override. Errors in JSON mode are emitted on stderr with
  `error {exit_code, message, details?}`. Exit codes: 0 ok, 1 execution error, 2 usage/bad
  arguments (including in-place refusal), 3 not found, 4 validation/quality failed, 5 provider
  (reserved), 6 missing dependency (ffmpeg/ffprobe/import).

# Architecture overview

`kideoditor-kit` separates **decisions** (a video project's clips, timelines, looks and export
choices living in a video project) from **capabilities** (reusable, tested video editing, VFX,
compositing, analysis and export operations in this SDK). The toolkit is multi-engine by
construction: FFmpeg is the current concrete backend behind stable contracts, not a hard-coded
dependency of `core/` or the public SDK.

```
video project (clips, timelines, subtitles, pipelines, renders)
        │  CLI / Python SDK
        ▼
kideoditor-kit
  src/kideoditor_kit/
    cli/          Typer app `kd` (lazy loading, JSON envelope, exit codes, backend namespaces)
    sdk/          curated public Python API (media, backends, timeline, pipeline)
    application/  use cases: list_backends, resolve_backend, probe_media
    contracts/    MediaInfo/StreamInfo, capability constants, Backend/MediaProbe protocols
    core/         backend-independent timebase + lazy compatibility re-exports
    execution/    local process execution (`run_process`, `find_executable`)
    adapters/
      registry.py named/capability backend registry (default: ffmpeg)
      ffmpeg/     FFmpeg/ffprobe client, probe, filters, arguments, render,
                  FFmpegBackend and per-domain implementations
    domains/      pure models/parsers/config + compatibility facades over adapter ops
    presets/      YAML preset loader (exports + vfx; package data or repo-root fallback)
    pipeline/     config models, backend-aware op registry, cached sequential runner
  presets/        bundled YAML: exports/*.yaml, vfx/*.yaml
  tests/          unit, integration, contract suites with synthetic ffmpeg media
```

## Rules

- `execution/` is the only SDK layer that calls `subprocess` or resolves executables; it
  imports only the standard library.
- `contracts/` owns stable media models, capability names and small protocols; it imports no
  adapters, application, domains or CLI. Backends implement only the capability protocols they
  actually support (no universal 100-method backend interface).
- `adapters/ffmpeg/` owns all FFmpeg/ffprobe code: process invocation, probing, filter/path
  escaping, encode arguments, render safety and per-domain argument builders. Adapters never
  import `cli` or `pipeline`.
- `core/` contains only backend-independent timebase primitives. `core.ffmpeg`,
  `core.filter`, `core.render`, `core.models` and the old `core` exports are lazy compatibility
  shims mapping to canonical adapter/contract modules.
- `domains/` keeps pure models, parsers, retime/validation and config logic; FFmpeg-backed
  implementations live in `adapters/ffmpeg/<domain>.py` and domain modules re-export them as
  compatibility shims (aliasing the adapter module so existing monkeypatch paths keep working).
  Pure domain modules never import `cli` or `pipeline`.
- Every render operation is non-destructive: it writes only to the caller's output path, returns
  a `RenderResult`, and `render_media` refuses writing over an input path unless `force=True`
  (then renders to a temp file beside the target and swaps atomically, since ffmpeg cannot
  read/write the same path).
- FFmpeg and ffprobe are external runtime tools resolved from `KIDEODITOR_FFMPEG` /
  `KIDEODITOR_FFPROBE` then `PATH`; the Python dependency set stays small (`typer`, `rich`,
  `pydantic`, `pyyaml`).
- Presets are configuration only; no project names, asset paths or personal data live in the
  SDK or bundled presets.
- Filter/path escaping is centralized in `adapters.ffmpeg.filters` (re-exported by
  `core.filter`) so every domain handles paths/colons/quotes consistently.

## Rendering flow

1. A CLI command or SDK caller validates arguments and builds an ffmpeg argument list
   (for timeline/pipeline, a `filter_complex` graph of `lavfi` color base + overlays +
   audio mix). CLI `media probe` goes through `application.probe_media`, which resolves a
   backend supporting `media.probe` and delegates to it.
2. `adapters.ffmpeg.render.render_media` checks output safety (`check_output`), creates parent
   dirs, runs `run_ffmpeg` through `execution.run_process` (or only returns the command for
   `dry_run`), probes the output with `ffprobe` (`probe_output=True`) and returns
   `RenderResult`.
3. The CLI wraps the result with `context.render_command_result` into the shared
   `CommandResult` envelope `{schema_version, command, status, data, warnings, artifacts}`.

## Backends and extension points

- `adapters.registry.BackendRegistry` registers named backends, resolves by name or capability
  deterministically (preferring available backends for capability-only lookup) and lists
  name/capabilities/availability/version. `create_registry()` builds the default registry with
  the FFmpeg backend; `get_registry()` exposes the process-wide instance.
- `kd backend list` reports registered backends via `application.list_backends`. Engine-specific
  commands use a backend namespace (`kd ffmpeg info`); future engines add a
  `cli/commands/engines/<engine>.py` module and a lazy root entry, with no empty placeholder
  packages.
- New engines add an `adapters/<engine>/` integration implementing the `contracts` protocols
  and, for pipeline use, register their own op mapping through
  `pipeline.register_ops(backend, operations)`. Engines are not required to implement a
  universal feature set.

## Timeline and pipeline

- Timeline projects are typed pydantic models with extra fields forbidden; `plan_timeline`
  returns metadata + full command without writing, and `render_timeline` runs the graph.
  Video tracks composite in `(track, index)` order via `overlay=eof_action=pass:enable=...`
  over a lavfi color base; clip and background audio are delayed/trimmed/volumed and mixed with
  `amix=inputs=N:normalize=0`.
- Pipelines are sequential single-input steps with optional `backend` (default `"ffmpeg"`),
  validated against the backend registry. Each backend gets its own op registry
  (`registry(backend=...)`); the cache key hashes backend + op + resolved args + input
  `path/size/mtime_ns` fingerprint + upstream key and is stored in
  `<workdir>/.kideo/manifest.json`. Editing a step's args, backend or input invalidates that
  step and downstream steps. `--only`/`--force`/`--dry-run` control selective runs;
  `validate_pipeline` reports `UNKNOWN_BACKEND`/`UNKNOWN_OP` issues.

## CLI startup and output

- `kd --version` fast-paths only `__version__`; command modules load lazily through
  `_LAZY_COMMANDS` so `--help` stays light.
- TTY stdout gets concise human text; piped stdout gets the JSON envelope `1.0`; `--json` and
  `--format json|text` override. Errors in JSON mode are emitted on stderr with
  `error {exit_code, message, details?}`. Exit codes: 0 ok, 1 execution error, 2 usage/bad
  arguments (including in-place refusal), 3 not found, 4 validation/quality failed, 5 provider
  (reserved), 6 missing dependency (ffmpeg/ffprobe/import).

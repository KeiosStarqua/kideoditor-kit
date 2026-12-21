# kideoditor_kit — SDK package

## Purpose

Reusable, project-agnostic video editing/VFX SDK. The `kd` CLI in `cli/` is the entry point
that wires domains together for shell use; everything else is importable library code.

## Ownership

Owns all library modules under `src/kideoditor_kit/`: `core/`, `contracts/`, `execution/`,
`adapters/`, `application/`, `sdk/`, `domains/`, `pipeline/`, `presets/` (loader package),
`cli/`. Tests live in `tests/`; YAML preset data in repo-root `presets/`; user-facing docs in
`docs/` and `README.md`.

## Local Contracts

- `core/` owns backend-independent timebase (`parse_time`, `format_time`, `format_timecode`,
  frame helpers) and lazy compatibility re-exports. `core/ffmpeg.py`, `core/filter.py`,
  `core/render.py`, `core/models.py` are thin shims over canonical adapter/contract modules;
  no new engine code goes in `core/`. Core never imports domains or CLI.
- `contracts/` owns media models (`MediaInfo`, `StreamInfo`), capability string constants and
  small `Backend`/`MediaProbe` protocols. It imports no adapters, application, domains or CLI.
- `execution/` (`local.py`) is the only SDK layer allowed to call `subprocess`; it provides
  `run_process`, `find_executable`, `ProcessResult` and execution errors and imports only
  stdlib. Remote/RPC executors are not implemented yet; add real implementations when needed.
- `adapters/ffmpeg/` is the canonical FFmpeg/ffprobe implementation: `client.py` (discovery,
  run_ffmpeg, ffmpeg_stderr, errors), `probe.py`, `filters.py`, `arguments.py` (encode args,
  scale/faststart helpers), `render.py` (`RenderResult`, `check_output`, `render_media`),
  `backend.py` (`FFmpegBackend`) and per-domain implementation modules (`edit.py`, `vfx.py`,
  `compose.py`, `audio.py`, `analysis.py`, `subtitles.py`, `export.py`, `timeline.py`).
  Domain modules in `domains/*` re-export these implementations through compatibility shims.
- `adapters/registry.py` owns `BackendRegistry`, `create_registry()` and `get_registry()`;
  deterministic lookup by name/capability, sorted listings, default registry registers only
  the `ffmpeg` backend. Backends implement `contracts.Backend` and only the capability
  protocols they support; there is no universal feature interface.
- `application/` owns thin use cases: `list_backends()`, `resolve_backend()`,
  `probe_media(path, *, timeout=30.0)`. CLI `media probe` and `context.load_media` go through
  `probe_media`.
- `sdk/__init__.py` is the curated public Python API (media, backend registry/application,
  timeline, pipeline); keep it importable and typed when adding public symbols.
- Every render operation returns `RenderResult` via `adapters.ffmpeg.render.render_media`
  (legacy `core.render.render_media` re-exports it), accepts `dry_run`, `force`, `overwrite`,
  validates inputs with `ValueError`/`FileNotFoundError`, and passes all input paths as
  `sources` so in-place writes are refused unless `force=True`.
- `domains/` keeps pure models/parsers/retime/config logic (`timeline/models.py`,
  `timeline/project.py`, `subtitles/{models,parse,retime}.py`, `analysis/parsers.py`,
  `export/models.py`, etc.) plus compatibility shims for FFmpeg-backed ops. Pure domain
  modules import only `core`, `presets`, sibling domains and stdlib; shims re-export
  `adapters/ffmpeg/<domain>.py` (and alias the adapter module in `sys.modules` so existing
  monkeypatch paths still work). Domains never import `cli` or `pipeline`; adapters never
  import `cli` or `pipeline`.
- `domains/timeline` models forbid extra fields and accept `HH:MM:SS(.ms)` time strings;
  timeline tests rely on `timeline_base_dir` resolving sources relative to the config file.
- `presets/__init__.py` is the single preset loader (`KINDS = ("exports", "vfx")`,
  `list_presets`, `get_preset`, `presets_dir`). Package-data dir first, repo-root `presets/`
  fallback; `KIDEODITOR_PRESETS_DIR` overrides both. Export presets validate via
  `domains.export.models.ExportPreset`; VFX chains parse via `domains.vfx`.
- `pipeline/` holds config models (`load_pipeline`; `PipelineStep.backend` defaults to
  `"ffmpeg"`), op registry/path resolution (`ops.registry(backend="ffmpeg")`,
  `register_ops(backend, operations)`, `resolve_args`, `PATH_ARG_KEYS`) and cached runner
  (`validate_pipeline`, `plan_pipeline`, `run_pipeline`). Backend names are validated against
  `adapters.registry`; non-ffmpeg backends only see ops registered for them. Manifest lives at
  `<workdir>/.kideo/manifest.json`; cache keys include backend, op, resolved args, input
  fingerprint and upstream key.
- `cli/` layout: `app.py` (root Typer app, lazy `_LAZY_COMMANDS`, version/doctor),
  `context.py` (`run_command` error mapping, `time_value`, `render_command_result`,
  `load_media` via application, `load_yaml_json`, `write_json`), `options.py` (shared
  Annotated options), `output.py` (`CommandResult`, JSON envelope `1.0`), `errors.py`
  (`ExitCode`, `CLIError`, `require_path`, `parse_csv`), `commands/<domain>.py` per domain,
  plus `commands/backend.py` (`kd backend list`) and `commands/engines/<engine>.py`
  (`kd ffmpeg info`) for backend-specific namespaces. Only real implemented engines get an
  engine command module.
- Startup contract: `kd --version` imports only `kideoditor_kit.__version__`;
  `kd --help` / domain `--help` must not import heavy SDK modules. Keep SDK imports inside
  command impls/lambdas or behind `TYPE_CHECKING`.
- JSON envelope on stdout: `{schema_version: "1.0", command, status, data, warnings,
  artifacts}`; errors on stderr with `error {exit_code, message, details?}`. Exit codes:
  0 ok, 1 execution failure, 2 usage/bad args (`ValueError` from domain or in-place refusal),
  3 not found (`FileNotFoundError`/`KeyError`), 4 validation/quality failed, 5 provider
  (reserved), 6 dependency missing (`FFmpegNotFoundError`, `ImportError`).
- `--dry-run` returns the planned ffmpeg command and writes nothing; `--force` allows
  overwriting an input path via temp-file swap inside `render_media`.
- `--format` is reserved for CLI output format (`text|json`). Use `--to`/`--subtitle-format`
  etc. for domain formats.

## Work Guidance

- New FFmpeg-backed domain op: implement in `adapters/ffmpeg/<domain>.py`, call
  `render_media`, re-export through the matching domain module/shim and
  `domains/<name>/__init__.py`, add a CLI command using `render_command_result`, add unit +
  integration tests, update root AGENTS/README module map. Pure parsing/validation stays in
  `domains/`; new engines add `adapters/<engine>/` implementing `contracts` protocols, not
  new code in `core/` or `domains/`.
- Keep public surfaces typed and small; use `py.typed`; do not add heavy dependencies.
- Do not hardcode project names, asset paths, resolutions or absolute local paths in SDK
  code or presets.
- `cli/commands/preset.py` and `export.py` expose bundled preset listing/inspection;
  `kd export render` transcodes with `ExportPreset`; `kd preset show` dumps YAML data.
- Gotcha: `render_media` redirects only the last ffmpeg argument (or exact target match)
  when `force=True` overwrites an input; every op must pass the output path as the final
  argument.

## Verification

- `uv run pytest tests/unit/<area> tests/integration/<area> -q`
- `uv run ruff check src tests && uv run ruff format --check src tests`
- `uv run mypy src/kideoditor_kit`

## Child DOX Index

- [`domains/AGENTS.md`](domains/AGENTS.md) — domain modules namespace and dependency contract.

# kideoditor_kit — SDK package

## Purpose

Reusable, project-agnostic video editing/VFX SDK. The `kd` CLI in `cli/` is the entry point
that wires domains together for shell use; everything else is importable library code.

## Ownership

Owns all library modules under `src/kideoditor_kit/`: `core/`, `domains/`, `pipeline/`,
`presets/` (loader package), `cli/`. Tests live in `tests/`; YAML preset data in repo-root
`presets/`; user-facing docs in `docs/` and `README.md`.

## Local Contracts

- `core/` owns media models (`MediaInfo`, `StreamInfo`), FFmpeg/ffprobe execution
  (`probe`, `run_ffmpeg`, `ffmpeg_stderr`, executable resolution, `has_filter`), render
  helpers (`RenderResult`, `render_media`, `check_output`, encode args, `scale_filter`),
  timebase (`parse_time`, `format_time`, `format_timecode`, frame helpers) and filter
  escaping (`core/filter.py`). Core never imports domains or CLI.
- Every render operation returns `RenderResult` via `core.render.render_media`, accepts
  `dry_run`, `force`, `overwrite`, validates inputs with `ValueError`/`FileNotFoundError`,
  and passes all input paths as `sources` so in-place writes are refused unless `force=True`.
- `domains/` modules own domain logic and import only `core`, `presets`, sibling domains and
  stdlib. They never import `cli` or `pipeline`.
- `domains/timeline` models forbid extra fields and accept `HH:MM:SS(.ms)` time strings;
  timeline tests rely on `timeline_base_dir` resolving sources relative to the config file.
- `presets/__init__.py` is the single preset loader (`KINDS = ("exports", "vfx")`,
  `list_presets`, `get_preset`, `presets_dir`). Package-data dir first, repo-root `presets/`
  fallback; `KIDEODITOR_PRESETS_DIR` overrides both. Export presets validate via
  `domains.export.models.ExportPreset`; VFX chains parse via `domains.vfx`.
- `pipeline/` holds config models (`load_pipeline`), op registry/path resolution
  (`ops.registry`, `resolve_args`, `PATH_ARG_KEYS`) and cached runner
  (`validate_pipeline`, `plan_pipeline`, `run_pipeline`). Manifest lives at
  `<workdir>/.kideo/manifest.json`.
- `cli/` layout: `app.py` (root Typer app, lazy `_LAZY_COMMANDS`, version/doctor),
  `context.py` (`run_command` error mapping, `time_value`, `render_command_result`,
  `load_yaml_json`, `write_json`), `options.py` (shared Annotated options),
  `output.py` (`CommandResult`, JSON envelope `1.0`), `errors.py` (`ExitCode`, `CLIError`,
  `require_path`, `parse_csv`) and `commands/<domain>.py` per domain.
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

- New domain op: pure validation + builder, call `render_media`, export from
  `domains/<name>/__init__.py`, add a CLI command using `render_command_result`, add unit +
  integration tests, update root AGENTS/README module map.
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

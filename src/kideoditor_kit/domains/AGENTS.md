# domains — video production domain modules

## Purpose

Project-agnostic video production domains: pure models/parsers plus public compatibility
facades for the FFmpeg adapter implementations. Each domain exposes a small typed public API
through its `__init__.py` and owns its tests.

## Ownership

- `edit/` — edit models/public ops; FFmpeg implementation lives in `adapters/ffmpeg/edit.py`.
- `vfx/` — filter-spec/chain config models and public ops; FFmpeg builders and effects live
  in `adapters/ffmpeg/vfx.py`.
- `compose/` — public composition ops; FFmpeg implementation in
  `adapters/ffmpeg/compose.py`.
- `audio/` — public audio-on-video ops; FFmpeg implementation in
  `adapters/ffmpeg/audio.py`.
- `subtitles/` — pure `Cue` model, SRT/VTT parse/format and retime/validation stay here;
  burn-in FFmpeg implementation in `adapters/ffmpeg/subtitles.py`.
- `analysis/` — pure stderr parsers stay here; scene/black/freeze/silence/loudness/compare/
  quality FFmpeg implementation in `adapters/ffmpeg/analysis.py`.
- `export/` — pure `ExportPreset` model and preset loader stay here; FFmpeg args/render live
  in `adapters/ffmpeg/export.py`.
- `timeline/` — pure Canvas/Clip/AudioClip/TimelineProject models and project load/validate
  stay here; FFmpeg planner/renderer live in `adapters/ffmpeg/timeline.py`.
- Tests: `tests/unit/<area>/`, `tests/integration/<area>/`; domain tests import public APIs
  through `__init__.py` where possible. Existing internal shim paths
  (`edit.operations`, `vfx.builders`, `vfx.chain`, etc.) remain importable/compatible.

## Local Contracts

- Pure domain modules import `core`, `presets`, sibling domains and stdlib only; never import
  `cli` or `pipeline`. FFmpeg-backed implementations live in `adapters/ffmpeg/<domain>.py` and
  import adapter helpers/contracts, not `cli`/`pipeline`; domain files are thin compatibility
  shims re-exporting them (and aliasing the adapter module in `sys.modules` so existing
  monkeypatch paths affect live code).
- Every render op returns `RenderResult` and validates inputs with `ValueError` for bad
  arguments / `FileNotFoundError` for missing media. Use
  `adapters.ffmpeg.render.render_media` for all ffmpeg writing so in-place protection,
  dry-run, faststart defaults and probing stay consistent.
- Analysis operations return plain JSON-able dicts and parse ffmpeg stderr via pure parser
  functions in `analysis/parsers.py`.
- `domains/export` and `domains/vfx` read bundled YAML through `kideoditor_kit.presets`.
- `domains/timeline` takes `source: str | Path | TimelineProject`; relative asset paths resolve
  against the timeline file directory unless `base_dir` is passed explicitly.

## Work Guidance

- Keep public exports in `domains/<name>/__init__.py`, FFmpeg implementations in
  `adapters/ffmpeg/<domain>.py`, compatibility shims at existing module paths, tests under
  matching `tests/unit/<area>/` or `tests/integration/<area>/`, and references in
  `src/kideoditor_kit/AGENTS.md` and root `AGENTS.md` in sync.
- Do not add new FFmpeg logic to `domains/`; add it to the matching adapter module and
  re-export from the domain facade. Pure validation/parsing stays in the domain.
- Preserve the no-overwrite-input rule; use `force=True` (temp swap) only when requested.
- Keep integration tests tiny (160x120 @ 10 fps, 0.5-1 s) and fast.
- Update `docs/architecture/overview.md` when a domain boundary changes.

## Verification

- `uv run pytest tests/unit/<area>/ tests/integration/<area>/`
- `uv run ruff check src tests && uv run ruff format --check src tests`
- `uv run mypy src/kideoditor_kit`

## Child DOX Index

None.

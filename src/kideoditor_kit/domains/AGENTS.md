# domains — video production domain modules

## Purpose

Project-agnostic video production capabilities: editing, VFX, compositing, audio on video,
subtitles, analysis and timeline assembly. Each domain exposes a small typed public API
through its `__init__.py` and owns its tests.

## Ownership

- `edit/` — trim, crop, resize, rotate, flip, speed, fade, loop, reverse, fps, split, concat,
  remux, strip metadata, extract frames, thumbnail, contact sheet, GIF; `tests/unit/edit/`,
  `tests/integration/edit/`.
- `vfx/` — curated FFmpeg effects, pure filter builders, chain/preset parsing and
  `apply_chain`; `tests/unit/vfx/`, `tests/integration/vfx/`.
- `compose/` — overlay, watermark, stack (hstack/vstack/grid), transition (xfade/acrossfade),
  drawtext text overlays and title cards; `tests/unit/compose/`,
  `tests/integration/compose/`.
- `audio/` — extract audio, mute, replace/mix audio, single-pass loudness normalization;
  `tests/unit/audio/` if added, `tests/integration/audio/`.
- `subtitles/` — Cue model, SRT/VTT parse/format, retime (shift/scale), validation and burn-in;
  `tests/unit/subtitles/`, `tests/integration/subtitles/`.
- `analysis/` — scene/black/freeze/silence detection, EBU R128 loudness measurement, SSIM/PSNR
  compare, quality checks and pure stderr parsers; `tests/unit/analysis/`,
  `tests/integration/analysis/`.
- `export/` — `ExportPreset` model, preset loader, ffmpeg export args and `render_export`;
  `tests/unit/export/`, `tests/integration/export/`.
- `timeline/` — Canvas/Clip/AudioClip/TimelineProject models, project load/validate, planner
  and renderer; `tests/unit/timeline/`, `tests/integration/timeline/`.

## Local Contracts

- Domains import `core`, `presets`, sibling domains and stdlib only; never import `cli`,
  `pipeline` or `web` (none exists).
- Every render op returns `RenderResult` and validates inputs with `ValueError` for bad
  arguments / `FileNotFoundError` for missing media. Use `core.render.render_media` for all
  ffmpeg writing so in-place protection, dry-run, faststart defaults and probing stay
  consistent.
- Analysis operations return plain JSON-able dicts and parse ffmpeg stderr via pure parser
  functions in `analysis/parsers.py`.
- `domains/export` and `domains/vfx` read bundled YAML through `kideoditor_kit.presets`.
- `domains/timeline` takes `source: str | Path | TimelineProject`; relative asset paths resolve
  against the timeline file directory unless `base_dir` is passed explicitly.

## Work Guidance

- Keep public exports in `domains/<name>/__init__.py`, tests under matching
  `tests/unit/<area>/` or `tests/integration/<area>/`, and references in
  `src/kideoditor_kit/AGENTS.md` and root `AGENTS.md` in sync.
- Preserve the no-overwrite-input rule; use `force=True` (temp swap) only when requested.
- Keep integration tests tiny (160x120 @ 10 fps, 0.5-1 s) and fast.
- Update `docs/architecture/overview.md` when a domain boundary changes.

## Verification

- `uv run pytest tests/unit/<area>/ tests/integration/<area>/`
- `uv run ruff check src tests && uv run ruff format --check src tests`
- `uv run mypy src/kideoditor_kit`

## Child DOX Index

None.

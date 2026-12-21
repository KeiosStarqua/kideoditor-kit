# presets — bundled YAML preset library

## Purpose

Configuration-only YAML presets shipped inside the wheel under `kideoditor_kit/presets/`
(force-included from repo-root `presets/`). No project-specific asset names, paths or
personal data belong here.

## Ownership

- `exports/*.yaml` — delivery/export presets validated by
  `kideoditor_kit.domains.export.models.ExportPreset`: `name`, `description`, `video_codec`,
  `video_preset` (libx264/libx265 only, otherwise null/omitted), `crf` (0-51),
  `video_bitrate`, `pixel_format`, `audio_codec`, `audio_bitrate` (must be empty/omitted for
  `pcm_*`/`flac`), `audio` bool, `width`/`height` (>0), `fit` (`fit|cover|stretch`),
  `fps`, `filters` list of non-empty ffmpeg video filters, `extra_args` list.
- `vfx/*.yaml` — look presets in VFX chain format: `name`, `description`, `filters` list of
  filter specs (string `"eq=contrast=1.1"` or single-key mapping `{eq: {contrast: 1.1}}`),
  loaded by `kideoditor_kit.domains.vfx` via `presets.get_preset(name, kind="vfx")`.
- `presets/__init__.py` (under `src/kideoditor_kit/presets/`) is the loader; do not add
  preset YAML under `src/`.

## Local Contracts

- Preset `name` must match the filename stem; file suffix `.yaml`/`.yml`.
- Export presets forbid unknown fields (`ConfigDict(extra="forbid")`); never use bitrate with
  a lossless audio codec expecting `-b:a`.
- VFX filters must be valid ffmpeg 5.1+ filters and runnable; keep parameter values
  conservative and deterministic.
- Bundled look/export names are referenced by docs, examples and tests; rename only with
  doc/test updates in the same change.
- `KIDEODITOR_PRESETS_DIR` overrides the lookup root for experiments; keep repo presets
  self-contained.

## Work Guidance

- Add new export format as a new YAML file; no code changes needed for `kd export list/show`
  or `render_export`.
- Add new look as a new YAML file in `presets/vfx/`; test it via unit chain validation and at
  least one ffmpeg render test.
- Do not create duplicate names across kinds (the loader treats a name matching multiple kinds
  as ambiguous unless `kind` is specified).

## Verification

- `uv run pytest tests/unit/export tests/unit/vfx tests/unit/presets -q` (where present)
- `uv run kd preset list --json` and `uv run kd export list --json`

## Child DOX Index

None.

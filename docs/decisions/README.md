# Decisions

## 0001 — FFmpeg/ffprobe subprocess backend instead of Python media libraries

Video editing and VFX are built on `ffmpeg`/`ffprobe` executed as subprocesses through
`core.ffmpeg`, with only `typer`, `rich`, `pydantic`, `pyyaml` as Python dependencies. This
keeps installs light and gives broad codec/filter coverage, at the cost of a runtime ffmpeg
dependency (doctor checks it, CI installs it). Binaries resolve from
`KIDEODITOR_FFMPEG`/`KIDEODITOR_FFPROBE` then `PATH`.

## 0002 — `RenderResult` + `render_media` as the universal render contract

Every domain operation builds an ffmpeg arg list ending with the output path and routes it
through `core.render.render_media`. That single helper enforces dry-run planning, input
overwrite refusal unless `force` (temp file beside target + atomic swap for in-place ffmpeg),
output parent creation, quiet ffmpeg flags, ffprobe output metadata and the standard
`RenderResult` shape consumed by the CLI envelope.

## 0003 — CLI envelope/exit codes and lazy domains (mirrors toikhoi-kit)

The `kd` CLI follows the same machine/human output split as `tk`: TTY stdout gets short human
text; piped stdout gets a schema-versioned JSON envelope; `--json`/`--format json|text`
override. Exit codes distinguish usage (2), not found (3), validation/quality failure (4) and
missing dependency (6). Command modules load lazily to keep `--help`/`--version` light.
`--format` is reserved for CLI output format; domain format flags use explicit names such as
`--to`.

## 0004 — Presets as YAML configuration with a single loader

Export presets and VFX look chains live in repo-root `presets/{exports,vfx}/*.yaml` (force-
included into the wheel) and load through `kideoditor_kit.presets` (`list_presets`, `get_preset`,
`presets_dir`). Export presets validate via a strict pydantic model (`extra="forbid"`); VFX
chains are parsed as comma-joined filter strings with a small mapping/string spec grammar.

## 0005 — Timeline projects as typed models, v1 single-output ffmpeg graph

Timelines are pydantic models (`extra="forbid"`, time strings accepted via `parse_time`) that
the planner compiles to one ffmpeg `filter_complex`: a lavfi color base, clip overlays ordered
by `(track, index)` with per-clip scale/fit/fps/setpts/filters, audio mixing with
adelay/afade/amix, optional subtitle burn and output `-t`. No transitions in timeline v1;
those remain explicit `compose.transition` operations.

## 0006 — Cached sequential pipeline with file fingerprints

Pipelines chain single-input ops from a registry with step cache keys hashing op + resolved
args + input stat fingerprint (`path,size,mtime_ns`) + upstream key, stored in
`<workdir>/.kideo/manifest.json`. This makes repeated renders with unchanged config free while
editing upstream args or files invalidates only affected steps. Multi-input ops remain CLI
commands for now.

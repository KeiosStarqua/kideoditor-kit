# examples — runnable usage examples and sample configs

## Purpose

Small illustrative configs and one runnable Python quickstart demonstrating SDK usage without
depending on real project media.

## Ownership

- `examples/quickstart.py` — runnable SDK quickstart that generates its own tiny synthetic
  media under `artifacts/quickstart/` (gitignored) and exercises edit/vfx/export/timeline.
- `examples/pipelines/pipeline.yaml` — sample cached pipeline config (trim -> vfx chain ->
  export preset). Placeholder `source` is expected in a real project.
- `examples/timelines/sample.yaml` — sample timeline project referencing project-relative clips.
- `examples/vfx/look.yaml` — sample custom VFX filter chain.
- `examples/subtitles/sample.srt` — tiny SRT sample for burn-in examples.

## Local Contracts

- Examples are standalone illustrations, not fixtures consumed by tests; relative asset paths
  in YAML configs are placeholders resolved against the config directory in a real project.
- Never check in real media assets, credentials or personal project paths.
- `quickstart.py` writes only under `artifacts/` (gitignored) and exits 0 when ffmpeg is
  available.

## Work Guidance

- Keep quickstart short and runnable with `uv run python examples/quickstart.py`.
- Keep sample YAML valid against current models (extra fields forbidden).

## Verification

- `uv run python examples/quickstart.py`
- Dry-run/validate sample configs after editing if corresponding assets exist:
  `uv run kd pipeline validate examples/pipelines/pipeline.yaml` reports missing source as
  expected in a fresh checkout; use `--dry-run` CLI checks in docs for live demos.

## Child DOX Index

None.

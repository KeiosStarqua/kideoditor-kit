# Development guide

```sh
uv sync                 # create .venv with dev tools and the editable package
uv run kd --help
uv run pytest           # full suite (fast, synthetic ffmpeg clips)
uv run pytest tests/unit/<area> tests/integration/<area> -q   # targeted checks
uv run ruff check src tests
uv run ruff format --check src tests
uv run mypy src/kideoditor_kit
uv run python examples/quickstart.py
```

FFmpeg (`ffmpeg` + `ffprobe`) must be on `PATH` (or set `KIDEODITOR_FFMPEG` /
`KIDEODITOR_FFPROBE`). `uv run kd doctor --json` reports available tools, versions and useful
filters (`xfade`, `drawtext`, `subtitles`, `zoompan`, `palettegen`, `chromakey`, `ssim`,
`loudnorm`).

## Repo layout

- `src/kideoditor_kit/core/` — backend-independent timebase plus lazy compatibility shims
  for legacy media/FFmpeg imports.
- `src/kideoditor_kit/contracts/` — stable media models, capability names and backend protocols.
- `src/kideoditor_kit/execution/` — the single subprocess/executable-discovery layer.
- `src/kideoditor_kit/adapters/` — backend registry and `ffmpeg/` canonical engine adapter
  (client, probe, filters, arguments, render, per-domain implementations).
- `src/kideoditor_kit/application/` — backend discovery and media probing use cases.
- `src/kideoditor_kit/sdk/` — curated public Python API.
- `src/kideoditor_kit/domains/<domain>/` — pure domain models/parsers plus public facades
  re-exporting FFmpeg adapter implementations where needed.
- `src/kideoditor_kit/pipeline/` — cached sequential pipeline models, backend-aware op registry
  and runner.
- `src/kideoditor_kit/presets/` — YAML preset loader package (data lives in root `presets/`).
- `src/kideoditor_kit/cli/` — Typer `kd` app, shared context/options/output/errors,
  `commands/<domain>.py`, `commands/backend.py` and `commands/engines/<engine>.py`.
- `presets/{exports,vfx}/*.yaml` — bundled presets (force-included in the wheel).
- `tests/{unit,integration,contract}/` — test suites; `tests/fixtures/media.py` builds tiny
  synthetic clips with ffmpeg.
- `examples/` — quickstart and sample configs; `docs/` — architecture/API/development notes.

## Testing notes

- Integration tests require ffmpeg/ffprobe; they generate tiny clips (160x120 @ 10 fps,
  0.5-1 s) per module and write outputs to `tmp_path`.
- Contract tests patch `kideoditor_kit.cli.output._stdout_is_tty` and assert the JSON
  envelope, exit codes and help output.
- Do not add real media assets or network calls.
- Full suite, lint, typecheck and build run in `.github/workflows/ci.yml` on push/PR (CI
  installs `ffmpeg`).

## CLI install

```sh
just install            # uv tool install --force --editable .
uv run kd doctor
```

## Presets

- `presets/exports/<name>.yaml` → `ExportPreset` (see `presets/AGENTS.md`).
- `presets/vfx/<name>.yaml` → VFX filter chain (`filters` list of strings or single-key
  mappings). `kd vfx chain apply SRC -o OUT --preset cinematic` or
  `kd vfx chain apply SRC -o OUT --config my-look.yaml`.
- `kd preset list --kind exports|vfx`, `kd preset show NAME [--kind ...]`.

## Timeline and pipeline configs

Timeline YAML:

```yaml
name: demo
canvas: {width: 1920, height: 1080, fps: 30, background: black}
clips:
  - {source: clips/intro.mp4, start: 0, at: 0, duration: 4, track: 0, fit: contain}
  - {source: clips/overlay.mp4, start: 2, at: 0, duration: 3, track: 1, fit: cover, filters: ["eq=contrast=1.05"]}
audio:
  - {source: audio/music.wav, start: 0, loop: true, volume_db: -6, fade_in: 1.0}
subtitles: captions.srt
```

Pipeline YAML:

```yaml
source: clips/input.mp4
workdir: renders
steps:
  - id: cut
    op: edit.trim
    args: {start: 0, end: 5}
    out: cut.mp4
  - id: look
    op: vfx.apply_chain
    args: {preset: cinematic}
    out: graded.mp4
  - id: final
    op: export.render
    args: {preset: youtube-1080p}
    out: final.mp4
```

Stage cache manifest: `<workdir>/.kideo/manifest.json`. Use `kd pipeline run config.yaml
--only look --force` for targeted rebuilds; `--dry-run` plans without writing.

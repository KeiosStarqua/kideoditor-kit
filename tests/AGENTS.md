# tests — test suite

## Purpose

Tests for every `kideoditor_kit` module, using tiny synthetic media generated with ffmpeg only
(no real assets, no network). Suites group tests by role: unit, filesystem/ffmpeg integration,
public CLI contracts.

## Ownership

- `tests/unit/<area>/` — pure or mocked tests for a domain/core area; no ffmpeg invocation.
  Includes new architecture-layer areas: `adapters/`, `execution/`, `contracts/`,
  `application/`, `sdk/`, `architecture/`.
- `tests/integration/<area>/` — real ffmpeg/ffprobe workflows using tiny synthetic clips.
- `tests/contract/cli/` — public CLI envelope, output mode, exit codes and help contracts,
  including `backend list` and `ffmpeg info` namespaces.
- `tests/unit/architecture/` — AST dependency-boundary checks (execution stdlib-only,
  contracts/adapters/domains import direction, no subprocess outside execution).
- `tests/fixtures/media.py` — shared synthetic fixture helpers `make_video`, `make_audio`,
  `make_image`, `probe_duration`; also `tests/fixtures/README.md`. Prefer inline `tmp_path`
  outputs for everything else.

## Local Contracts

- pytest (`testpaths = ["tests"]`, `pythonpath = ["."]`, `addopts = "-q"`).
- Synthetic media only via `tests.fixtures.media`; no real songs/videos/images, no network.
- Keep tests fast (<5 s each): default synthetic clips are 160x120 @ 10 fps, 0.5-1 s, audio
  optional; 48000 Hz audio for audio tests. Use module-scoped fixtures when several tests share
  an input clip, and copy shared clips before in-place `--force` tests.
- Never leave scratch files in the repo; write outputs to `tmp_path`.
- No DAW/provider/network commands; tests requiring missing tools should skip or tolerate exit
  code 6 only in doctor-style checks.

## Work Guidance

- Add or update tests alongside any module change; put new tests in the suite matching their
  dependencies. Prefer one focused test file per area; test public API through module `__init__`
  re-exports.
- Use `typer.testing.CliRunner` against `from kideoditor_kit.cli import app` and assert the
  JSON envelope fields (`schema_version`, `command`, `status`, `data`, `artifacts`).

## Verification

- Local focused checks: `uv run pytest tests/unit/<area> tests/integration/<area> -q`; contract
  tests: `uv run pytest tests/contract -q`; lint: `uv run ruff check src tests`.
- Full suite runs in GitHub Actions CI on push/PR (CI installs `ffmpeg`).

## Child DOX Index

None.

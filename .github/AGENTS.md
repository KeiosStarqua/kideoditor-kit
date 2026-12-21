# .github — CI/CD workflows

## Purpose

GitHub Actions automation for lint, typecheck, tests and package build.

## Ownership

- `.github/workflows/ci.yml` — on push to `main` and pull requests: Python 3.12 via `uv`,
  installs `ffmpeg`/`ffprobe` for integration tests, runs `uv sync --frozen`,
  `uv run ruff check src tests`, `uv run ruff format --check src tests`,
  `uv run mypy src/kideoditor_kit`, `uv run pytest`, and `uv build`.
- Release automation, if added, follows PyPI trusted publishing on `v*` tags.

## Local Contracts

- Do not weaken CI checks to make a change pass; fix lint/types/tests.
- Workflow installs ffmpeg with apt (`sudo apt-get update && sudo apt-get install -y ffmpeg`);
  integration tests assume ffmpeg 5.x with libx264/aac/drawtext/subtitles/xfade/loudnorm.
- Cache uv via `astral-sh/setup-uv@v10.4.2` with `enable-cache: true`; Python 3.12 matrix.
- Full suite runs in CI only; locally run targeted tests for changed areas.

## Work Guidance

- Keep CI job names/steps aligned with `docs/development/README.md` and `justfile`.
- Add new required runtime tools to both CI and `justfile`/README doctor notes.

## Verification

- `uv run pytest tests/contract tests/unit tests/integration -q` locally covers what CI runs
  (CI also runs lint/typecheck/build).
- `uv build` produces sdist/wheel containing `presets/` package data.

## Child DOX Index

None.

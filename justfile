set shell := ["bash", "-euo", "pipefail", "-c"]

default: test

sync:
    uv sync

test:
    uv run pytest

lint:
    uv run ruff check src tests
    uv run ruff format --check src tests

fmt:
    uv run ruff format src tests

typecheck:
    uv run mypy src/kideoditor_kit

cli *args:
    uv run kd {{args}}

# Install the `kd` command into uv's tool bin dir (~/.local/bin), editable from this repo.
install:
    uv tool install --force --editable .

uninstall:
    uv tool uninstall kideoditor-kit

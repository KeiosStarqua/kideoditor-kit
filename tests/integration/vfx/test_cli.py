"""`kd vfx` CLI tests via Typer's CliRunner."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from kideoditor_kit.cli.commands.vfx import vfx_app
from tests.fixtures.media import make_video

runner = CliRunner()


def _payload(result) -> dict:
    return json.loads(result.stdout)


def test_cli_render_json_envelope(tmp_path: Path) -> None:
    src = make_video(tmp_path / "src.mp4", duration=0.4, width=160, height=120, fps=10)
    out = tmp_path / "out.mp4"
    result = runner.invoke(vfx_app, ["color", str(src), "-o", str(out), "--json"])
    assert result.exit_code == 0, result.output
    payload = _payload(result)
    assert payload["schema_version"] == "1.0"
    assert payload["command"] == "vfx color"
    assert payload["status"] == "ok"
    assert payload["artifacts"] == [str(out)]
    assert out.is_file()


def test_cli_chain_validate_success(tmp_path: Path) -> None:
    config = tmp_path / "look.yaml"
    config.write_text(
        "name: test\nfilters:\n  - eq: {contrast: 1.1}\n  - vignette: {}\n",
        encoding="utf-8",
    )
    result = runner.invoke(vfx_app, ["chain", "validate", str(config), "--json"])
    assert result.exit_code == 0, result.output
    payload = _payload(result)
    assert payload["command"] == "vfx chain validate"
    assert payload["status"] == "ok"
    assert payload["data"] == {
        "ok": True,
        "filters": ["eq=contrast=1.1", "vignette"],
        "issues": [],
    }


def test_cli_chain_validate_failure_exit_code_4(tmp_path: Path) -> None:
    config = tmp_path / "bad.yaml"
    config.write_text("filters:\n  - 123\n", encoding="utf-8")
    result = runner.invoke(vfx_app, ["chain", "validate", str(config), "--json"])
    assert result.exit_code == 4, result.output
    payload = _payload(result)
    assert payload["command"] == "vfx chain validate"
    assert payload["status"] == "failed"
    assert payload["data"]["ok"] is False
    assert payload["data"]["issues"]


def test_cli_chain_validate_bad_yaml_exit_code_4(tmp_path: Path) -> None:
    config = tmp_path / "broken.yaml"
    config.write_text("filters: [unclosed\n", encoding="utf-8")
    result = runner.invoke(vfx_app, ["chain", "validate", str(config), "--json"])
    assert result.exit_code == 4, result.output
    payload = _payload(result)
    assert payload["status"] == "failed"
    assert payload["data"]["ok"] is False

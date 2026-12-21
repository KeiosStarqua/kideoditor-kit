"""CLI contract tests for backend discovery and the ffmpeg engine namespace."""

import json

from typer.testing import CliRunner

from kideoditor_kit.cli import app

runner = CliRunner()


def _json(result):
    return json.loads(result.stdout)


def test_backend_list_json():
    result = runner.invoke(app, ["backend", "list", "--json"])
    assert result.exit_code == 0, result.output
    envelope = _json(result)
    assert envelope["schema_version"] == "1.0"
    assert envelope["command"] == "backend list"
    assert envelope["status"] == "ok"
    assert envelope["warnings"] == []
    assert envelope["artifacts"] == []
    backends = envelope["data"]["backends"]
    assert isinstance(backends, list) and backends
    names = {item["name"] for item in backends}
    assert "ffmpeg" in names
    for item in backends:
        assert set(item) == {"name", "capabilities", "available", "version"}
        assert isinstance(item["capabilities"], list)
        assert isinstance(item["available"], bool)


def test_backend_list_human():
    result = runner.invoke(app, ["backend", "list", "--format", "text"])
    assert result.exit_code == 0, result.output
    assert "schema_version" not in result.stdout
    assert "ffmpeg" in result.stdout
    assert "capabilities:" in result.stdout


def test_ffmpeg_info_json():
    result = runner.invoke(app, ["ffmpeg", "info", "--json"])
    assert result.exit_code == 0, result.output
    envelope = _json(result)
    assert envelope["schema_version"] == "1.0"
    assert envelope["command"] == "ffmpeg info"
    assert envelope["status"] == "ok"
    data = envelope["data"]
    assert isinstance(data["available"], bool)
    assert data["version"] is None or isinstance(data["version"], str)
    assert set(data["paths"]) == {"ffmpeg", "ffprobe"}


def test_help_lists_new_and_existing_commands():
    help_result = runner.invoke(app, ["--help"])
    assert help_result.exit_code == 0
    for name in (
        "media",
        "edit",
        "vfx",
        "compose",
        "audio",
        "subtitle",
        "analyze",
        "export",
        "preset",
        "timeline",
        "pipeline",
        "backend",
        "ffmpeg",
    ):
        assert name in help_result.stdout
    for domain in ("backend", "ffmpeg"):
        sub = runner.invoke(app, [domain, "--help"])
        assert sub.exit_code == 0, sub.output

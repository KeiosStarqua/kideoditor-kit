"""CLI contract tests: envelope, output modes, exit codes and top-level commands."""

import json

from typer.testing import CliRunner

from kideoditor_kit.cli import app

runner = CliRunner()


def _json(result):
    return json.loads(result.stdout)


def test_version_and_help(tmp_path):
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "kideoditor-kit" in result.stdout

    result = runner.invoke(app, ["version", "--json"])
    assert result.exit_code == 0
    envelope = _json(result)
    assert envelope["schema_version"] == "1.0"
    assert envelope["command"] == "version"
    assert envelope["status"] == "ok"
    assert envelope["data"]["version"]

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
    ):
        assert name in help_result.stdout


def test_output_mode_follows_tty(monkeypatch):
    # Piped stdout -> JSON envelope automatically.
    piped = runner.invoke(app, ["preset", "list", "--kind", "exports"])
    assert piped.exit_code == 0
    assert _json(piped)["command"] == "preset list"
    assert "youtube-1080p" in piped.stdout

    # --format text forces human output even when piped.
    text = runner.invoke(app, ["preset", "list", "--kind", "exports", "--format", "text"])
    assert text.exit_code == 0
    assert "youtube-1080p" in text.stdout
    assert "schema_version" not in text.stdout

    # TTY gets human output; --json and --format json force JSON there.
    monkeypatch.setattr("kideoditor_kit.cli.output._stdout_is_tty", lambda: True)
    human = runner.invoke(app, ["preset", "list", "--kind", "exports"])
    assert human.exit_code == 0 and "schema_version" not in human.stdout
    forced = runner.invoke(app, ["preset", "list", "--kind", "exports", "--json"])
    assert forced.exit_code == 0 and _json(forced)["status"] == "ok"
    formatted = runner.invoke(app, ["preset", "list", "--kind", "exports", "--format", "json"])
    assert formatted.exit_code == 0 and _json(formatted)["command"] == "preset list"


def test_preset_show_and_not_found_json_error(tmp_path):
    result = runner.invoke(app, ["preset", "show", "youtube-1080p", "--json"])
    assert result.exit_code == 0
    envelope = _json(result)
    assert envelope["command"] == "preset show"
    assert envelope["data"]["kind"] == "exports"
    assert envelope["data"]["data"]["width"] == 1920

    vfx = runner.invoke(app, ["preset", "list", "--kind", "vfx", "--json"])
    assert vfx.exit_code == 0
    vfx_names = {item["name"] for item in _json(vfx)["data"]["presets"]}
    assert "cinematic" in vfx_names and len(vfx_names) >= 8

    missing = runner.invoke(app, ["preset", "show", "does-not-exist", "--json"])
    assert missing.exit_code == 3
    raw = missing.stdout if missing.stdout.strip() else missing.output
    body = json.loads(raw)
    assert body["schema_version"] == "1.0"
    assert body["status"] == "error"
    assert body["error"]["exit_code"] == 3
    assert "preset not found" in body["error"]["message"]

    bad_kind = runner.invoke(app, ["preset", "list", "--kind", "bogus", "--json"])
    assert bad_kind.exit_code == 2

    missing_file = runner.invoke(app, ["pipeline", "plan", str(tmp_path / "nope.yaml"), "--json"])
    assert missing_file.exit_code == 3


def test_doctor_json():
    result = runner.invoke(app, ["doctor", "--json"])
    assert result.exit_code in (0, 6), result.output
    envelope = _json(result)
    assert envelope["command"] == "doctor"
    checks = {item["name"]: item for item in envelope["data"]["checks"]}
    assert checks["python>=3.12"]["ok"] is True
    assert checks["python:typer"]["ok"] is True
    assert checks["tool:ffmpeg"]["required"] is True
    if checks["tool:ffmpeg"]["ok"]:
        assert envelope["data"]["ok"] is True


def test_subcommand_help_and_unknown_command():
    for domain in ("media", "edit", "audio", "subtitle", "export", "preset", "pipeline"):
        result = runner.invoke(app, [domain, "--help"])
        assert result.exit_code == 0, result.output
    unknown = runner.invoke(app, ["not-a-command"])
    assert unknown.exit_code == 2


def test_bad_format_option_exit_code():
    result = runner.invoke(app, ["preset", "list", "--format", "yaml"])
    assert result.exit_code == 2
    assert result.exception is not None


def test_cli_in_place_refusal_is_usage_error(tmp_path):
    from tests.fixtures.media import make_video

    clip = make_video(tmp_path / "clip.mp4", duration=0.3, width=64, height=48, fps=10, audio=False)
    result = runner.invoke(
        app,
        ["edit", "resize", str(clip), "-o", str(clip), "--width", "32", "--height", "24", "--json"],
    )
    assert result.exit_code == 2, result.output
    raw = result.stdout if result.stdout.strip() else result.output
    body = json.loads(raw)
    assert body["status"] == "error"
    assert "refusing to overwrite input" in body["error"]["message"]

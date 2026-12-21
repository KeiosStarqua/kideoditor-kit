"""`kd media` commands: probing and inspecting media streams."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command  # noqa: F401
from ..errors import ExitCode
from ..options import JsonFlag, OutputFormat
from ..output import CommandResult

media_app = typer.Typer(no_args_is_help=True, help="Media probing, streams and summaries.")


def media_probe_impl(paths: list[Path]) -> CommandResult:
    from ...application.media import probe_media
    from ..errors import require_path

    if not paths:
        raise typer.BadParameter("provide at least one media file")
    files = []
    human: list[str] = []
    for path in paths:
        require_path(path)
        info = probe_media(path)
        files.append(info.to_dict())
        if info.has_video:
            human.append(
                f"{path}: {info.duration:.3f}s {info.width}x{info.height} "
                f"@ {info.fps or 0:.2f} fps, {info.video_codec}"
                f"{', ' + info.audio_codec if info.audio_codec else ', no audio'}"
            )
        else:
            human.append(
                f"{path}: {info.duration:.3f}s audio {info.audio_codec}"
                if info.has_audio
                else f"{path}: {info.duration:.3f}s (no video/audio streams)"
            )
    return CommandResult(
        data={"count": len(files), "files": files},
        human=human,
        status="ok" if files else "failed",
        exit_code=0 if files else int(ExitCode.NOT_FOUND),
    )


@media_app.command("probe")
def media_probe(
    paths: Annotated[list[Path], typer.Argument(help="Media file(s) to probe.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Probe media files with ffprobe and report streams and format details."""
    run_command("media probe", lambda: media_probe_impl(paths), fmt=fmt, as_json=as_json)

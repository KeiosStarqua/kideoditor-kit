"""Shared Typer option/argument annotations for the `kd` CLI."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

OutputFormat = Annotated[
    str | None,
    typer.Option("--format", help="Report format: text or json."),
]
JsonFlag = Annotated[
    bool,
    typer.Option("--json", help="Force JSON output (same as --format json)."),
]
OutputOption = Annotated[
    Path,
    typer.Option("--output", "-o", "--out", help="Output path."),
]
OptionalOutput = Annotated[
    Path | None,
    typer.Option("--output", "-o", "--out", help="Output path."),
]
OutputDir = Annotated[
    Path,
    typer.Option("--output-dir", help="Output directory."),
]
ConfigOption = Annotated[
    Path,
    typer.Option("--config", help="YAML/JSON configuration file."),
]
DryRunOption = Annotated[
    bool,
    typer.Option("--dry-run", help="Show the planned command without executing it."),
]
ForceOption = Annotated[
    bool,
    typer.Option("--force", help="Allow overwriting the input path in place."),
]
VerboseFlag = Annotated[
    bool,
    typer.Option("--verbose", "-v", help="Verbose diagnostics (stderr)."),
]
QuietFlag = Annotated[
    bool,
    typer.Option("--quiet", "-q", help="Suppress non-essential diagnostics."),
]
NoInputFlag = Annotated[
    bool,
    typer.Option("--no-input", help="Never prompt for interactive input."),
]
InputFile = Annotated[
    Path,
    typer.Argument(help="Input file."),
]
TimeStartOption = Annotated[
    str | None,
    typer.Option("--start", help="Start time in seconds or HH:MM:SS(.ms)."),
]
TimeEndOption = Annotated[
    str | None,
    typer.Option("--end", help="End time in seconds or HH:MM:SS(.ms)."),
]
TimeDurationOption = Annotated[
    str | None,
    typer.Option("--duration", help="Duration in seconds or HH:MM:SS(.ms)."),
]
TimeAtOption = Annotated[
    str | None,
    typer.Option("--at", help="Timestamp in seconds or HH:MM:SS(.ms)."),
]
FpsOption = Annotated[
    float | None,
    typer.Option("--fps", min=0.1, help="Frames per second."),
]

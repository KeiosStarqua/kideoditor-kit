"""`kd vfx` commands: filters, looks, chains and motion effects."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer

from ..context import render_command_result, run_command, time_value
from ..errors import ExitCode
from ..options import (
    DryRunOption,
    ForceOption,
    JsonFlag,
    OutputFormat,
    OutputOption,
    TimeDurationOption,
)
from ..output import CommandResult

vfx_app = typer.Typer(no_args_is_help=True, help="VFX filters, looks, chains and motion effects.")
chain_app = typer.Typer(no_args_is_help=True, help="Named and config-driven filter chains.")
vfx_app.add_typer(chain_app, name="chain")


def apply_impl(
    src: Path, out: Path, *, filter_expr: str, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import apply_filter

    result = apply_filter(src, out, filter_expr, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("apply")
def vfx_apply(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    filter_expr: Annotated[str, typer.Option("--filter", help="ffmpeg -vf filter expression.")],
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply an arbitrary ffmpeg -vf filter expression."""
    run_command(
        "vfx apply",
        lambda: apply_impl(src, out, filter_expr=filter_expr, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def chain_apply_impl(
    src: Path,
    out: Path,
    *,
    preset: str | None = None,
    config: Path | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import apply_chain

    result = apply_chain(src, out, chain=config, preset=preset, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@chain_app.command("apply")
def vfx_chain_apply(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    preset: Annotated[str | None, typer.Option("--preset", help="Bundled VFX preset name.")] = None,
    config: Annotated[
        Path | None, typer.Option("--config", help="Chain YAML/JSON config file.")
    ] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a bundled preset or config-file filter chain."""
    run_command(
        "vfx chain apply",
        lambda: chain_apply_impl(
            src, out, preset=preset, config=config, dry_run=dry_run, force=force
        ),
        fmt=fmt,
        as_json=as_json,
    )


def validate_impl(path: Path) -> CommandResult:
    from ...domains.vfx import load_chain

    try:
        chain = load_chain(path)
    except ValueError as exc:
        issue = str(exc)
        return CommandResult(
            data={"ok": False, "filters": [], "issues": [issue]},
            human=[f"invalid: {issue}"],
            status="failed",
            exit_code=int(ExitCode.VALIDATION),
        )
    filters = list(chain.filters)
    return CommandResult(
        data={"ok": True, "filters": filters, "issues": []},
        human=[f"valid chain: {len(filters)} filter(s)", *filters],
    )


@chain_app.command("validate")
def vfx_chain_validate(
    path: Annotated[Path, typer.Argument(help="Chain YAML/JSON file.")],
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Validate a chain YAML/JSON file without rendering."""
    run_command("vfx chain validate", lambda: validate_impl(path), fmt=fmt, as_json=as_json)


def color_impl(
    src: Path,
    out: Path,
    *,
    brightness: float = 0.0,
    contrast: float = 1.0,
    saturation: float = 1.0,
    gamma: float = 1.0,
    hue_deg: float = 0.0,
    temperature: float | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import color

    result = color(
        src,
        out,
        brightness=brightness,
        contrast=contrast,
        saturation=saturation,
        gamma=gamma,
        hue_deg=hue_deg,
        temperature=temperature,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@vfx_app.command("color")
def vfx_color(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    brightness: Annotated[
        float, typer.Option("--brightness", min=-1.0, max=1.0, help="Brightness -1..1.")
    ] = 0.0,
    contrast: Annotated[float, typer.Option("--contrast", min=0.0, help="Contrast >0.")] = 1.0,
    saturation: Annotated[
        float, typer.Option("--saturation", min=0.0, help="Saturation >0.")
    ] = 1.0,
    gamma: Annotated[float, typer.Option("--gamma", min=0.0, help="Gamma >0.")] = 1.0,
    hue_deg: Annotated[float, typer.Option("--hue-deg", help="Hue rotation in degrees.")] = 0.0,
    temperature: Annotated[
        float | None,
        typer.Option("--temperature", min=1000.0, max=40000.0, help="Color temperature in K."),
    ] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Adjust brightness, contrast, saturation, gamma, hue and temperature."""
    run_command(
        "vfx color",
        lambda: color_impl(
            src,
            out,
            brightness=brightness,
            contrast=contrast,
            saturation=saturation,
            gamma=gamma,
            hue_deg=hue_deg,
            temperature=temperature,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def curves_impl(
    src: Path,
    out: Path,
    *,
    preset: str | None = None,
    master: str | None = None,
    red: str | None = None,
    green: str | None = None,
    blue: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import curves

    result = curves(
        src,
        out,
        preset=preset,
        master=master,
        red=red,
        green=green,
        blue=blue,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@vfx_app.command("curves")
def vfx_curves(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    preset: Annotated[str | None, typer.Option("--preset", help="Curves preset name.")] = None,
    master: Annotated[
        str | None, typer.Option("--master", help="Master points like '0/0 0.5/0.6 1/1'.")
    ] = None,
    red: Annotated[str | None, typer.Option("--red", help="Red channel points.")] = None,
    green: Annotated[str | None, typer.Option("--green", help="Green channel points.")] = None,
    blue: Annotated[str | None, typer.Option("--blue", help="Blue channel points.")] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Adjust channel curves with a preset or x/y point list."""
    run_command(
        "vfx curves",
        lambda: curves_impl(
            src,
            out,
            preset=preset,
            master=master,
            red=red,
            green=green,
            blue=blue,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def lut_impl(
    src: Path,
    out: Path,
    lut_file: Path,
    *,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import lut

    result = lut(src, out, lut_file, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("lut")
def vfx_lut(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    lut_file: Annotated[Path, typer.Argument(help="3D LUT file (.cube/.3dl).")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a 3D LUT to the video."""
    run_command(
        "vfx lut",
        lambda: lut_impl(src, out, lut_file, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def blur_impl(
    src: Path,
    out: Path,
    *,
    sigma: float = 5.0,
    kind: str = "gaussian",
    radius: int | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import blur

    result = blur(src, out, sigma=sigma, kind=kind, radius=radius, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("blur")
def vfx_blur(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    sigma: Annotated[float, typer.Option("--sigma", min=0.0, help="Blur sigma.")] = 5.0,
    kind: Annotated[str, typer.Option("--kind", help="gaussian or box.")] = "gaussian",
    radius: Annotated[int | None, typer.Option("--radius", min=1, help="Box blur radius.")] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Blur with a Gaussian or box kernel."""
    run_command(
        "vfx blur",
        lambda: blur_impl(
            src, out, sigma=sigma, kind=kind, radius=radius, dry_run=dry_run, force=force
        ),
        fmt=fmt,
        as_json=as_json,
    )


def sharpen_impl(
    src: Path, out: Path, *, amount: float = 1.0, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import sharpen

    result = sharpen(src, out, amount=amount, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("sharpen")
def vfx_sharpen(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    amount: Annotated[
        float, typer.Option("--amount", min=0.0, max=5.0, help="Sharpen amount.")
    ] = 1.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Sharpen the video."""
    run_command(
        "vfx sharpen",
        lambda: sharpen_impl(src, out, amount=amount, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def vignette_impl(
    src: Path,
    out: Path,
    *,
    angle: float | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import vignette

    result = vignette(src, out, angle=angle, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("vignette")
def vfx_vignette(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    angle: Annotated[
        float | None, typer.Option("--angle", min=0.0, help="Lens angle in radians.")
    ] = None,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a vignette."""
    run_command(
        "vfx vignette",
        lambda: vignette_impl(src, out, angle=angle, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def grain_impl(
    src: Path,
    out: Path,
    *,
    strength: int = 10,
    seed: int = 0,
    temporal: bool = True,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import grain

    result = grain(
        src,
        out,
        strength=strength,
        seed=seed,
        temporal=temporal,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@vfx_app.command("grain")
def vfx_grain(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    strength: Annotated[
        int, typer.Option("--strength", min=0, max=100, help="Noise strength 0..100.")
    ] = 10,
    seed: Annotated[int, typer.Option("--seed", min=0, help="Noise seed.")] = 0,
    temporal: Annotated[
        bool, typer.Option("--temporal/--no-temporal", help="Temporal noise.")
    ] = True,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Add film grain."""
    run_command(
        "vfx grain",
        lambda: grain_impl(
            src,
            out,
            strength=strength,
            seed=seed,
            temporal=temporal,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def pixelate_impl(
    src: Path, out: Path, *, size: int = 16, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import pixelate

    result = pixelate(src, out, size=size, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("pixelate")
def vfx_pixelate(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    size: Annotated[
        int, typer.Option("--size", min=1, max=1024, help="Block size in pixels.")
    ] = 16,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Pixelate the video."""
    run_command(
        "vfx pixelate",
        lambda: pixelate_impl(src, out, size=size, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def edge_detect_impl(
    src: Path,
    out: Path,
    *,
    low: float = 0.1,
    high: float = 0.4,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import edge_detect

    result = edge_detect(src, out, low=low, high=high, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("edge-detect")
def vfx_edge_detect(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    low: Annotated[float, typer.Option("--low", min=0.0, max=1.0, help="Low threshold.")] = 0.1,
    high: Annotated[float, typer.Option("--high", min=0.0, max=1.0, help="High threshold.")] = 0.4,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Detect and draw edges."""
    run_command(
        "vfx edge-detect",
        lambda: edge_detect_impl(src, out, low=low, high=high, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def posterize_impl(
    src: Path, out: Path, *, levels: int = 8, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import posterize

    result = posterize(src, out, levels=levels, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("posterize")
def vfx_posterize(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    levels: Annotated[int, typer.Option("--levels", min=2, max=256, help="Color levels.")] = 8,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Reduce color levels."""
    run_command(
        "vfx posterize",
        lambda: posterize_impl(src, out, levels=levels, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def sepia_impl(
    src: Path, out: Path, *, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import sepia

    result = sepia(src, out, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("sepia")
def vfx_sepia(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a sepia look."""
    run_command(
        "vfx sepia",
        lambda: sepia_impl(src, out, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def negate_impl(
    src: Path, out: Path, *, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import negate

    result = negate(src, out, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("negate")
def vfx_negate(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Invert video colors."""
    run_command(
        "vfx negate",
        lambda: negate_impl(src, out, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def black_and_white_impl(
    src: Path, out: Path, *, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import black_and_white

    result = black_and_white(src, out, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("black-and-white")
def vfx_black_and_white(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Convert video to black and white."""
    run_command(
        "vfx black-and-white",
        lambda: black_and_white_impl(src, out, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def denoise_impl(
    src: Path, out: Path, *, strength: float = 3.0, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import denoise

    result = denoise(src, out, strength=strength, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("denoise")
def vfx_denoise(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    strength: Annotated[float, typer.Option("--strength", min=0.0, help="Denoise strength.")] = 3.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Reduce video noise."""
    run_command(
        "vfx denoise",
        lambda: denoise_impl(src, out, strength=strength, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def glitch_impl(
    src: Path,
    out: Path,
    *,
    strength: float = 1.0,
    seed: int = 0,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import glitch

    result = glitch(src, out, strength=strength, seed=seed, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("glitch")
def vfx_glitch(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    strength: Annotated[
        float, typer.Option("--strength", min=0.0, max=5.0, help="Glitch strength.")
    ] = 1.0,
    seed: Annotated[int, typer.Option("--seed", min=0, help="Noise seed.")] = 0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a digital glitch look."""
    run_command(
        "vfx glitch",
        lambda: glitch_impl(src, out, strength=strength, seed=seed, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def vhs_impl(
    src: Path, out: Path, *, strength: float = 1.0, dry_run: bool = False, force: bool = False
) -> CommandResult:
    from ...domains.vfx import vhs

    result = vhs(src, out, strength=strength, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("vhs")
def vfx_vhs(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    strength: Annotated[
        float, typer.Option("--strength", min=0.0, max=5.0, help="VHS strength.")
    ] = 1.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Apply a VHS look."""
    run_command(
        "vfx vhs",
        lambda: vhs_impl(src, out, strength=strength, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def zoom_pan_impl(
    src: Path,
    out: Path,
    *,
    start_zoom: float = 1.0,
    end_zoom: float = 1.3,
    duration: str | None = None,
    x: str = "center",
    y: str = "center",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import zoom_pan

    result = zoom_pan(
        src,
        out,
        start_zoom=start_zoom,
        end_zoom=end_zoom,
        duration=time_value(duration),
        x=x,
        y=y,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@vfx_app.command("zoom-pan")
def vfx_zoom_pan(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    start_zoom: Annotated[
        float, typer.Option("--start-zoom", min=1.0, help="Initial zoom (>=1).")
    ] = 1.0,
    end_zoom: Annotated[float, typer.Option("--end-zoom", min=1.0, help="Final zoom (>=1).")] = 1.3,
    duration: TimeDurationOption = None,
    x: Annotated[str, typer.Option("--x", help="center, left or right.")] = "center",
    y: Annotated[str, typer.Option("--y", help="center, top or bottom.")] = "center",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Ken Burns zoom/pan effect."""
    run_command(
        "vfx zoom-pan",
        lambda: zoom_pan_impl(
            src,
            out,
            start_zoom=start_zoom,
            end_zoom=end_zoom,
            duration=duration,
            x=x,
            y=y,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )


def stabilize_impl(
    src: Path,
    out: Path,
    *,
    rx: int = 16,
    ry: int = 16,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import stabilize

    result = stabilize(src, out, rx=rx, ry=ry, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("stabilize")
def vfx_stabilize(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    rx: Annotated[int, typer.Option("--rx", min=1, max=64, help="Horizontal search radius.")] = 16,
    ry: Annotated[int, typer.Option("--ry", min=1, max=64, help="Vertical search radius.")] = 16,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Stabilize shaky footage."""
    run_command(
        "vfx stabilize",
        lambda: stabilize_impl(src, out, rx=rx, ry=ry, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def interpolate_impl(
    src: Path,
    out: Path,
    *,
    fps: float = 60.0,
    mode: str = "mci",
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import interpolate

    result = interpolate(src, out, fps=fps, mode=mode, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("interpolate")
def vfx_interpolate(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    fps: Annotated[float, typer.Option("--fps", min=0.1, help="Target frame rate.")] = 60.0,
    mode: Annotated[str, typer.Option("--mode", help="mci or blend.")] = "mci",
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Increase frame rate by interpolation or blending."""
    run_command(
        "vfx interpolate",
        lambda: interpolate_impl(src, out, fps=fps, mode=mode, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def echo_impl(
    src: Path,
    out: Path,
    *,
    frames: int = 4,
    decay: float = 0.5,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import echo

    result = echo(src, out, frames=frames, decay=decay, dry_run=dry_run, force=force)
    return render_command_result(result, source=src)


@vfx_app.command("echo")
def vfx_echo(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    frames: Annotated[int, typer.Option("--frames", min=2, help="Frames to mix.")] = 4,
    decay: Annotated[
        float, typer.Option("--decay", min=0.0, max=1.0, help="Weight decay per frame.")
    ] = 0.5,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Mix successive frames for motion trails."""
    run_command(
        "vfx echo",
        lambda: echo_impl(src, out, frames=frames, decay=decay, dry_run=dry_run, force=force),
        fmt=fmt,
        as_json=as_json,
    )


def key_background_impl(
    src: Path,
    out: Path,
    *,
    key_color: str = "0x00ff00",
    background: str = "black",
    similarity: float = 0.1,
    blend: float = 0.0,
    dry_run: bool = False,
    force: bool = False,
) -> CommandResult:
    from ...domains.vfx import key_background

    result = key_background(
        src,
        out,
        key_color=key_color,
        background=background,
        similarity=similarity,
        blend=blend,
        dry_run=dry_run,
        force=force,
    )
    return render_command_result(result, source=src)


@vfx_app.command("key-background")
def vfx_key_background(
    src: Annotated[Path, typer.Argument(help="Input video.")],
    out: OutputOption,
    key_color: Annotated[
        str, typer.Option("--key-color", help="Chroma key color (e.g. 0x00ff00).")
    ] = "0x00ff00",
    background: Annotated[
        str, typer.Option("--background", help="Solid background color.")
    ] = "black",
    similarity: Annotated[
        float, typer.Option("--similarity", min=0.0, max=1.0, help="Key similarity 0..1.")
    ] = 0.1,
    blend: Annotated[
        float, typer.Option("--blend", min=0.0, max=1.0, help="Key edge blend 0..1.")
    ] = 0.0,
    dry_run: DryRunOption = False,
    force: ForceOption = False,
    fmt: OutputFormat = None,
    as_json: JsonFlag = False,
) -> None:
    """Chroma-key the source over a solid background."""
    run_command(
        "vfx key-background",
        lambda: key_background_impl(
            src,
            out,
            key_color=key_color,
            background=background,
            similarity=similarity,
            blend=blend,
            dry_run=dry_run,
            force=force,
        ),
        fmt=fmt,
        as_json=as_json,
    )

"""Render operations for the VFX domain."""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ...core.ffmpeg import probe
from ...core.render import (
    RenderResult,
    default_encode_args,
    render_media,
)
from ...core.timebase import DEFAULT_FPS
from .builders import (
    apply_filter_expr,
    black_and_white_filter,
    blur_filter,
    color_filter,
    curves_filter,
    denoise_filter,
    echo_filter,
    edge_detect_filter,
    glitch_filter,
    grain_filter,
    interpolate_filter,
    key_background_filter,
    lut_filter,
    negate_filter,
    pixelate_filter,
    posterize_filter,
    sepia_filter,
    sharpen_filter,
    stabilize_filter,
    vhs_filter,
    vignette_filter,
    zoom_pan_filter,
)


def _render_built(
    src: Path | str,
    out: Path | str,
    build_args: Callable[[Path], list[str]],
    *,
    dry_run: bool,
    force: bool,
    overwrite: bool,
    extra: dict[str, Any],
) -> RenderResult:
    source = Path(src)
    target = Path(out)
    return render_media(
        build_args(target),
        target,
        sources=source,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra=extra,
    )


def _render_vf(
    src: Path | str,
    out: Path | str,
    vf: str,
    *,
    dry_run: bool,
    force: bool,
    overwrite: bool,
    extra: dict[str, Any],
) -> RenderResult:
    source = Path(src)
    return _render_built(
        source,
        out,
        lambda target: [
            "-i",
            str(source),
            "-vf",
            vf,
            *default_encode_args(target),
            str(target),
        ],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"filter": vf, **extra},
    )


def apply_filter(
    src: Path | str,
    out: Path | str,
    filter_expr: str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply one explicit ffmpeg ``-vf`` filter expression."""
    expr = apply_filter_expr(filter_expr)
    return _render_vf(src, out, expr, dry_run=dry_run, force=force, overwrite=overwrite, extra={})


def color(
    src: Path | str,
    out: Path | str,
    *,
    brightness: float = 0.0,
    contrast: float = 1.0,
    saturation: float = 1.0,
    gamma: float = 1.0,
    hue_deg: float = 0.0,
    temperature: float | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Adjust brightness, contrast, saturation, gamma, hue and color temperature."""
    vf = color_filter(
        brightness=brightness,
        contrast=contrast,
        saturation=saturation,
        gamma=gamma,
        hue_deg=hue_deg,
        temperature=temperature,
    )
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "brightness": brightness,
            "contrast": contrast,
            "saturation": saturation,
            "gamma": gamma,
            "hue_deg": hue_deg,
            "temperature": temperature,
        },
    )


def curves(
    src: Path | str,
    out: Path | str,
    *,
    preset: str | None = None,
    master: str | list[str] | None = None,
    red: str | list[str] | None = None,
    green: str | list[str] | None = None,
    blue: str | list[str] | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Adjust channel curves with a preset or explicit x/y points."""
    vf = curves_filter(preset=preset, master=master, red=red, green=green, blue=blue)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"preset": preset},
    )


def lut(
    src: Path | str,
    out: Path | str,
    lut_file: Path | str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a 3D LUT (.cube/.3dl) to the video."""
    path = Path(lut_file)
    if not path.is_file():
        raise FileNotFoundError(f"LUT file not found: {path}")
    vf = lut_filter(path)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"lut_file": str(path)},
    )


def blur(
    src: Path | str,
    out: Path | str,
    *,
    sigma: float = 5.0,
    kind: str = "gaussian",
    radius: int | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Blur with a Gaussian or box kernel."""
    vf = blur_filter(sigma=sigma, kind=kind, radius=radius)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"sigma": sigma, "kind": kind, "radius": radius},
    )


def sharpen(
    src: Path | str,
    out: Path | str,
    *,
    amount: float = 1.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Sharpen the image with unsharp masking."""
    vf = sharpen_filter(amount=amount)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"amount": amount},
    )


def vignette(
    src: Path | str,
    out: Path | str,
    *,
    angle: float | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a vignette, optionally with a lens angle in radians."""
    vf = vignette_filter(angle=angle)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"angle": angle},
    )


def grain(
    src: Path | str,
    out: Path | str,
    *,
    strength: int = 10,
    seed: int = 0,
    temporal: bool = True,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Add film grain noise."""
    vf = grain_filter(strength=strength, seed=seed, temporal=temporal)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"strength": strength, "seed": seed, "temporal": temporal},
    )


def pixelate(
    src: Path | str,
    out: Path | str,
    *,
    size: int = 16,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Pixelate with square blocks while keeping output dimensions."""
    vf = pixelate_filter(size=size)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"size": size},
    )


def edge_detect(
    src: Path | str,
    out: Path | str,
    *,
    low: float = 0.1,
    high: float = 0.4,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Draw detected edges."""
    vf = edge_detect_filter(low=low, high=high)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"low": low, "high": high},
    )


def posterize(
    src: Path | str,
    out: Path | str,
    *,
    levels: int = 8,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Reduce each color channel to a limited number of levels."""
    vf = posterize_filter(levels=levels)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"levels": levels},
    )


def sepia(
    src: Path | str,
    out: Path | str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a classic sepia color matrix."""
    return _render_vf(
        src,
        out,
        sepia_filter(),
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={},
    )


def negate(
    src: Path | str,
    out: Path | str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Invert video colors."""
    return _render_vf(
        src,
        out,
        negate_filter(),
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={},
    )


def black_and_white(
    src: Path | str,
    out: Path | str,
    *,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Desaturate video to black and white."""
    return _render_vf(
        src,
        out,
        black_and_white_filter(),
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={},
    )


def denoise(
    src: Path | str,
    out: Path | str,
    *,
    strength: float = 3.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Reduce noise with hqdn3d."""
    vf = denoise_filter(strength=strength)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"strength": strength},
    )


def glitch(
    src: Path | str,
    out: Path | str,
    *,
    strength: float = 1.0,
    seed: int = 0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a digital glitch look (channel shift, noise, contrast)."""
    vf = glitch_filter(strength=strength, seed=seed)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"strength": strength, "seed": seed},
    )


def vhs(
    src: Path | str,
    out: Path | str,
    *,
    strength: float = 1.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a VHS videotape look."""
    vf = vhs_filter(strength=strength)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"strength": strength},
    )


def zoom_pan(
    src: Path | str,
    out: Path | str,
    *,
    start_zoom: float = 1.0,
    end_zoom: float = 1.3,
    duration: float | None = None,
    x: str = "center",
    y: str = "center",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Ken Burns zoom/pan over the source clip, keeping its dimensions."""
    source = Path(src)
    info = probe(source)
    width = info.width
    height = info.height
    if width is None or height is None:
        raise ValueError("source has no video stream")
    fps = info.fps or DEFAULT_FPS
    if duration is None:
        length = info.duration
        if length <= 0:
            raise ValueError("source duration must be positive")
    else:
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise ValueError("duration must be a number")
        length = float(duration)
        if not math.isfinite(length) or length <= 0:
            raise ValueError("duration must be finite and positive")
    total_frames = max(1, round(length * fps))
    vf = zoom_pan_filter(
        start_zoom=start_zoom,
        end_zoom=end_zoom,
        x=x,
        y=y,
        width=width,
        height=height,
        fps=fps,
        total_frames=total_frames,
    )
    trim_args = ["-t", f"{length:.6f}"] if duration is not None else []
    return _render_built(
        source,
        out,
        lambda target: [
            "-i",
            str(source),
            "-vf",
            vf,
            *trim_args,
            *default_encode_args(target),
            str(target),
        ],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "filter": vf,
            "start_zoom": start_zoom,
            "end_zoom": end_zoom,
            "duration": length,
            "x": x,
            "y": y,
        },
    )


def stabilize(
    src: Path | str,
    out: Path | str,
    *,
    rx: int = 16,
    ry: int = 16,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Stabilize shaky footage with deshake."""
    vf = stabilize_filter(rx=rx, ry=ry)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"rx": rx, "ry": ry},
    )


def interpolate(
    src: Path | str,
    out: Path | str,
    *,
    fps: float = 60.0,
    mode: str = "mci",
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Increase frame rate with motion interpolation or frame blending."""
    vf = interpolate_filter(fps=fps, mode=mode)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"fps": fps, "mode": mode},
    )


def echo(
    src: Path | str,
    out: Path | str,
    *,
    frames: int = 4,
    decay: float = 0.5,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Mix successive frames with decaying weights for motion trails."""
    vf = echo_filter(frames=frames, decay=decay)
    return _render_vf(
        src,
        out,
        vf,
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={"frames": frames, "decay": decay},
    )


def key_background(
    src: Path | str,
    out: Path | str,
    *,
    key_color: str = "0x00ff00",
    background: str = "black",
    similarity: float = 0.1,
    blend: float = 0.0,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Chroma-key the source and composite it over a solid background color."""
    source = Path(src)
    info = probe(source)
    width = info.width
    height = info.height
    if width is None or height is None:
        raise ValueError("source has no video stream")
    fps = info.fps or DEFAULT_FPS
    length = info.duration
    if length <= 0:
        raise ValueError("source duration must be positive")
    filter_complex = key_background_filter(
        key_color=key_color,
        background=background,
        similarity=similarity,
        blend=blend,
        width=width,
        height=height,
        fps=fps,
        duration=length,
    )
    return _render_built(
        source,
        out,
        lambda target: [
            "-i",
            str(source),
            "-filter_complex",
            filter_complex,
            "-map",
            "[outv]",
            "-map",
            "0:a?",
            *default_encode_args(target),
            str(target),
        ],
        dry_run=dry_run,
        force=force,
        overwrite=overwrite,
        extra={
            "filter_complex": filter_complex,
            "key_color": key_color,
            "background": background,
            "similarity": similarity,
            "blend": blend,
        },
    )

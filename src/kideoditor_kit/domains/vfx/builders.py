"""Compatibility shim re-exporting the ffmpeg VFX filter builders."""

from __future__ import annotations

from ...adapters.ffmpeg.vfx import (
    BLUR_KINDS,
    CURVES_PRESETS,
    INTERPOLATE_MODES,
    ZOOM_X_POSITIONS,
    ZOOM_Y_POSITIONS,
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
from ...adapters.ffmpeg.vfx import _color_token as _color_token
from ...adapters.ffmpeg.vfx import _finite as _finite
from ...adapters.ffmpeg.vfx import _fmt as _fmt
from ...adapters.ffmpeg.vfx import _integer as _integer
from ...adapters.ffmpeg.vfx import _normalize_point_channel as _normalize_point_channel

__all__ = [
    "BLUR_KINDS",
    "CURVES_PRESETS",
    "INTERPOLATE_MODES",
    "ZOOM_X_POSITIONS",
    "ZOOM_Y_POSITIONS",
    "apply_filter_expr",
    "black_and_white_filter",
    "blur_filter",
    "color_filter",
    "curves_filter",
    "denoise_filter",
    "echo_filter",
    "edge_detect_filter",
    "glitch_filter",
    "grain_filter",
    "interpolate_filter",
    "key_background_filter",
    "lut_filter",
    "negate_filter",
    "pixelate_filter",
    "posterize_filter",
    "sepia_filter",
    "sharpen_filter",
    "stabilize_filter",
    "vhs_filter",
    "vignette_filter",
    "zoom_pan_filter",
]

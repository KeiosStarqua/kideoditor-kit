"""Pure ffmpeg filter builders for the VFX domain (no ffmpeg calls)."""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from pathlib import Path

from ...core.filter import quote_filter_path

_FILTER_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
CURVES_PRESETS = frozenset(
    {
        "none",
        "color_negative",
        "cross_process",
        "darker",
        "increase_contrast",
        "lighter",
        "linear_contrast",
        "medium_contrast",
        "negative",
        "strong_contrast",
        "vintage",
    }
)
BLUR_KINDS = ("gaussian", "box")
INTERPOLATE_MODES = ("mci", "blend")
ZOOM_X_POSITIONS = ("center", "left", "right")
ZOOM_Y_POSITIONS = ("center", "top", "bottom")
_COLOR_RE = re.compile(r"^[A-Za-z0-9_@.]+$")


def _finite(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite")
    return number


def _integer(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer")
    return value


def _fmt(value: float) -> str:
    return format(float(value), ".10g")


def _color_token(value: str, name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    text = value.strip()
    if not text:
        raise ValueError(f"{name} must not be empty")
    if not _COLOR_RE.match(text):
        raise ValueError(f"{name} contains unsupported characters: {value!r}")
    return text


def apply_filter_expr(filter_expr: str) -> str:
    """Validate and normalize a generic filter expression."""
    if not isinstance(filter_expr, str):
        raise ValueError("filter expression must be a string")
    expr = filter_expr.strip()
    if not expr:
        raise ValueError("filter expression must not be empty")
    if any(ch in expr for ch in "\r\n\x00"):
        raise ValueError("filter expression must be a single line")
    head, sep, tail = expr.partition("=")
    name = head.strip()
    if not name or not _FILTER_NAME_RE.match(name):
        raise ValueError(f"invalid filter name in expression: {filter_expr!r}")
    if sep and not tail.strip():
        raise ValueError(f"filter options are empty in expression: {filter_expr!r}")
    return expr


def color_filter(
    *,
    brightness: float = 0.0,
    contrast: float = 1.0,
    saturation: float = 1.0,
    gamma: float = 1.0,
    hue_deg: float = 0.0,
    temperature: float | None = None,
) -> str:
    bright = _finite(brightness, "brightness")
    if not -1.0 <= bright <= 1.0:
        raise ValueError("brightness must be between -1 and 1")
    contrast_v = _finite(contrast, "contrast")
    if contrast_v <= 0:
        raise ValueError("contrast must be positive")
    saturation_v = _finite(saturation, "saturation")
    if saturation_v <= 0:
        raise ValueError("saturation must be positive")
    gamma_v = _finite(gamma, "gamma")
    if gamma_v <= 0:
        raise ValueError("gamma must be positive")
    hue_v = _finite(hue_deg, "hue_deg")
    filters = [
        f"eq=brightness={_fmt(bright)}:contrast={_fmt(contrast_v)}:"
        f"saturation={_fmt(saturation_v)}:gamma={_fmt(gamma_v)}"
    ]
    if hue_v != 0:
        filters.append(f"hue=h={_fmt(hue_v)}")
    if temperature is not None:
        temp = _finite(temperature, "temperature")
        if not 1000.0 <= temp <= 40000.0:
            raise ValueError("temperature must be between 1000 and 40000")
        filters.append(f"colortemperature=temperature={_fmt(temp)}")
    return ",".join(filters)


def _normalize_point_channel(points: str | Sequence[str], name: str) -> str:
    if isinstance(points, str):
        text = points
    elif isinstance(points, (list, tuple)):
        if not all(isinstance(item, str) for item in points):
            raise ValueError(f"{name} points must be strings")
        text = " ".join(points)
    else:
        raise ValueError(f"{name} points must be a string or list of 'x/y' strings")
    tokens = text.split()
    if not tokens:
        raise ValueError(f"{name} points must not be empty")
    for token in tokens:
        parts = token.split("/")
        if len(parts) != 2:
            raise ValueError(f"{name} points must be 'x/y' pairs: {token!r}")
        try:
            x = float(parts[0])
            y = float(parts[1])
        except ValueError as exc:
            raise ValueError(f"{name} points must be numeric 'x/y' pairs: {token!r}") from exc
        if not (math.isfinite(x) and math.isfinite(y)) or not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
            raise ValueError(f"{name} points must be within [0, 1]: {token!r}")
    return " ".join(tokens)


def curves_filter(
    *,
    preset: str | None = None,
    master: str | Sequence[str] | None = None,
    red: str | Sequence[str] | None = None,
    green: str | Sequence[str] | None = None,
    blue: str | Sequence[str] | None = None,
) -> str:
    options: list[str] = []
    if preset is not None:
        if not isinstance(preset, str) or not preset.strip():
            raise ValueError("curves preset must not be empty")
        preset_name = preset.strip()
        if preset_name not in CURVES_PRESETS:
            choices = ", ".join(sorted(CURVES_PRESETS))
            raise ValueError(f"unknown curves preset: {preset_name} (choose from {choices})")
        options.append(f"preset={preset_name}")
    for key, value in (("master", master), ("red", red), ("green", green), ("blue", blue)):
        if value is not None:
            points = _normalize_point_channel(value, key)
            if " " in points:
                points = f"'{points}'"
            options.append(f"{key}={points}")
    if not options:
        raise ValueError("curves requires a preset or at least one channel of points")
    return "curves=" + ":".join(options)


def lut_filter(lut_file: str | Path) -> str:
    return f"lut3d=file={quote_filter_path(lut_file)}"


def blur_filter(
    *,
    sigma: float = 5.0,
    kind: str = "gaussian",
    radius: int | None = None,
) -> str:
    if not isinstance(kind, str) or kind.strip().lower() not in BLUR_KINDS:
        raise ValueError("kind must be 'gaussian' or 'box'")
    kind_name = kind.strip().lower()
    sigma_v = _finite(sigma, "sigma")
    if sigma_v <= 0:
        raise ValueError("sigma must be positive")
    if kind_name == "gaussian":
        if sigma_v > 1024:
            raise ValueError("sigma must be at most 1024")
        return f"gblur=sigma={_fmt(sigma_v)}"
    if radius is None:
        radius_v = max(1, round(sigma_v))
    else:
        radius_v = _integer(radius, "radius")
        if radius_v <= 0:
            raise ValueError("radius must be positive")
    return f"boxblur=luma_radius={radius_v}:luma_power=1"


def sharpen_filter(*, amount: float = 1.0) -> str:
    amount_v = _finite(amount, "amount")
    if amount_v <= 0:
        raise ValueError("amount must be positive")
    if amount_v > 5:
        raise ValueError("amount must be at most 5")
    return f"unsharp=5:5:{_fmt(amount_v)}"


def vignette_filter(*, angle: float | None = None) -> str:
    if angle is None:
        return "vignette"
    angle_v = _finite(angle, "angle")
    if angle_v <= 0:
        raise ValueError("angle must be positive")
    return f"vignette=angle={_fmt(angle_v)}"


def grain_filter(*, strength: int = 10, seed: int = 0, temporal: bool = True) -> str:
    strength_v = _finite(strength, "strength")
    if not 0 <= strength_v <= 100:
        raise ValueError("strength must be between 0 and 100")
    seed_v = _integer(seed, "seed")
    if seed_v < 0:
        raise ValueError("seed must be non-negative")
    flags = "t+u" if temporal else "u"
    return f"noise=alls={_fmt(strength_v)}:allf={flags}:all_seed={seed_v}"


def pixelate_filter(*, size: int = 16) -> str:
    size_v = _integer(size, "size")
    if size_v <= 0:
        raise ValueError("size must be positive")
    if size_v > 1024:
        raise ValueError("size must be at most 1024")
    return f"pixelize=width={size_v}:height={size_v}:mode=avg"


def edge_detect_filter(*, low: float = 0.1, high: float = 0.4) -> str:
    low_v = _finite(low, "low")
    high_v = _finite(high, "high")
    if not (0.0 <= low_v <= 1.0 and 0.0 <= high_v <= 1.0):
        raise ValueError("low and high must be between 0 and 1")
    if low_v > high_v:
        raise ValueError("low must be less than or equal to high")
    return f"edgedetect=low={_fmt(low_v)}:high={_fmt(high_v)}"


def posterize_filter(*, levels: int = 8) -> str:
    levels_v = _integer(levels, "levels")
    if not 2 <= levels_v <= 256:
        raise ValueError("levels must be between 2 and 256")
    # ffmpeg 5.1 has no `posterize` filter; quantize via lutrgb expressions instead.
    div = levels_v - 1
    expr = f"floor(val*{div}/255+0.5)*255/{div}"
    return f"lutrgb=r='{expr}':g='{expr}':b='{expr}'"


def sepia_filter() -> str:
    return (
        "colorchannelmixer=rr=0.393:rg=0.769:rb=0.189:"
        "gr=0.349:gg=0.686:gb=0.168:"
        "br=0.272:bg=0.534:bb=0.131"
    )


def negate_filter() -> str:
    return "negate"


def black_and_white_filter() -> str:
    return "hue=s=0"


def denoise_filter(*, strength: float = 3.0) -> str:
    strength_v = _finite(strength, "strength")
    if strength_v <= 0:
        raise ValueError("strength must be positive")
    value = _fmt(strength_v)
    return f"hqdn3d={value}:{value}:{value}:{value}"


def glitch_filter(*, strength: float = 1.0, seed: int = 0) -> str:
    strength_v = _finite(strength, "strength")
    if strength_v <= 0:
        raise ValueError("strength must be positive")
    if strength_v > 5:
        raise ValueError("strength must be at most 5")
    seed_v = _integer(seed, "seed")
    if seed_v < 0:
        raise ValueError("seed must be non-negative")
    shift = max(1, min(255, round(6 * strength_v)))
    noise = max(0, min(100, round(18 * strength_v)))
    contrast = 1.0 + 0.1 * strength_v
    saturation = 1.0 + 0.25 * strength_v
    return (
        f"rgbashift=rh={shift}:bh={-shift}:gh={max(1, shift // 2)},"
        f"noise=alls={noise}:allf=t+u:all_seed={seed_v},"
        f"eq=contrast={_fmt(contrast)}:saturation={_fmt(saturation)}"
    )


def vhs_filter(*, strength: float = 1.0) -> str:
    strength_v = _finite(strength, "strength")
    if strength_v <= 0:
        raise ValueError("strength must be positive")
    if strength_v > 5:
        raise ValueError("strength must be at most 5")
    sigma = min(1024.0, 0.4 * strength_v)
    amount = min(5.0, 0.6 * strength_v)
    shift = max(1, min(255, round(2 * strength_v)))
    noise = min(100, round(12 * strength_v))
    saturation = max(0.0, 1.0 - 0.15 * strength_v)
    contrast = 1.0 + 0.05 * strength_v
    return (
        f"gblur=sigma={_fmt(sigma)},"
        f"unsharp=5:5:{_fmt(amount)},"
        f"chromashift=cbh={shift}:crh={-shift},"
        f"noise=alls={noise}:allf=t+u:all_seed=0,"
        "curves=master='0/0.05 0.5/0.52 1/0.95',"
        f"eq=saturation={_fmt(saturation)}:contrast={_fmt(contrast)}"
    )


def zoom_pan_filter(
    *,
    start_zoom: float = 1.0,
    end_zoom: float = 1.3,
    x: str = "center",
    y: str = "center",
    width: int,
    height: int,
    fps: float,
    total_frames: int,
) -> str:
    start_v = _finite(start_zoom, "start_zoom")
    end_v = _finite(end_zoom, "end_zoom")
    if start_v < 1:
        raise ValueError("start_zoom must be at least 1")
    if end_v < 1:
        raise ValueError("end_zoom must be at least 1")
    if not isinstance(x, str) or x.strip() not in ZOOM_X_POSITIONS:
        raise ValueError("x must be 'center', 'left' or 'right'")
    if not isinstance(y, str) or y.strip() not in ZOOM_Y_POSITIONS:
        raise ValueError("y must be 'center', 'top' or 'bottom'")
    width_v = _integer(width, "width")
    height_v = _integer(height, "height")
    if width_v <= 0 or height_v <= 0:
        raise ValueError("width and height must be positive")
    fps_v = _finite(fps, "fps")
    if fps_v <= 0:
        raise ValueError("fps must be positive")
    frames_v = _integer(total_frames, "total_frames")
    if frames_v < 1:
        raise ValueError("total_frames must be at least 1")
    if start_v == end_v:
        zoom_expr = _fmt(start_v)
    else:
        denom = max(frames_v - 1, 1)
        progress = f"{_fmt(start_v)}+({_fmt(end_v)}-{_fmt(start_v)})*on/{denom}"
        if end_v > start_v:
            zoom_expr = f"min({progress},{_fmt(end_v)})"
        else:
            zoom_expr = f"max({progress},{_fmt(end_v)})"
    x_expr = {
        "center": "iw/2-(iw/zoom/2)",
        "left": "0",
        "right": "iw-(iw/zoom)",
    }[x.strip()]
    y_expr = {
        "center": "ih/2-(ih/zoom/2)",
        "top": "0",
        "bottom": "ih-(ih/zoom)",
    }[y.strip()]
    return (
        f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':"
        f"d=1:s={width_v}x{height_v}:fps={_fmt(fps_v)}"
    )


def stabilize_filter(*, rx: int = 16, ry: int = 16) -> str:
    rx_v = _integer(rx, "rx")
    ry_v = _integer(ry, "ry")
    if not 1 <= rx_v <= 64:
        raise ValueError("rx must be between 1 and 64")
    if not 1 <= ry_v <= 64:
        raise ValueError("ry must be between 1 and 64")
    return f"deshake=rx={rx_v}:ry={ry_v}"


def interpolate_filter(*, fps: float = 60.0, mode: str = "mci") -> str:
    fps_v = _finite(fps, "fps")
    if fps_v <= 0:
        raise ValueError("fps must be positive")
    if not isinstance(mode, str) or mode.strip().lower() not in INTERPOLATE_MODES:
        raise ValueError("mode must be 'mci' or 'blend'")
    return f"minterpolate=fps={_fmt(fps_v)}:mi_mode={mode.strip().lower()}"


def echo_filter(*, frames: int = 4, decay: float = 0.5) -> str:
    frames_v = _integer(frames, "frames")
    if frames_v < 2:
        raise ValueError("frames must be at least 2")
    if frames_v > 1024:
        raise ValueError("frames must be at most 1024")
    decay_v = _finite(decay, "decay")
    if not 0.0 < decay_v <= 1.0:
        raise ValueError("decay must be greater than 0 and at most 1")
    weights = " ".join(_fmt(decay_v**index) for index in range(frames_v))
    return f"tmix=frames={frames_v}:weights='{weights}'"


def key_background_filter(
    *,
    key_color: str = "0x00ff00",
    background: str = "black",
    similarity: float = 0.1,
    blend: float = 0.0,
    width: int,
    height: int,
    fps: float,
    duration: float,
) -> str:
    key = _color_token(key_color, "key_color")
    bg = _color_token(background, "background")
    similarity_v = _finite(similarity, "similarity")
    if not 0.0 <= similarity_v <= 1.0:
        raise ValueError("similarity must be between 0 and 1")
    blend_v = _finite(blend, "blend")
    if not 0.0 <= blend_v <= 1.0:
        raise ValueError("blend must be between 0 and 1")
    width_v = _integer(width, "width")
    height_v = _integer(height, "height")
    if width_v <= 0 or height_v <= 0:
        raise ValueError("width and height must be positive")
    fps_v = _finite(fps, "fps")
    if fps_v <= 0:
        raise ValueError("fps must be positive")
    duration_v = _finite(duration, "duration")
    if duration_v <= 0:
        raise ValueError("duration must be positive")
    # ffmpeg's chromakey rejects similarity 0 even though it is a valid "weak key".
    effective_similarity = max(similarity_v, 0.01)
    return (
        f"[0:v]chromakey=color={key}:similarity={_fmt(effective_similarity)}:"
        f"blend={_fmt(blend_v)},format=yuva420p[keyed];"
        f"color=c={bg}:s={width_v}x{height_v}:r={_fmt(fps_v)}:d={_fmt(duration_v)}[bg];"
        "[bg][keyed]overlay=shortest=1,format=yuv420p[outv]"
    )

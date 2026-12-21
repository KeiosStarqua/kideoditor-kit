"""Registry of pipeline operations and path-argument resolution."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

PATH_ARG_KEYS = {"chain", "audio", "overlay", "subtitles", "image", "music", "fonts_dir"}


def _domain_module(module_name: str) -> Any:
    if module_name == "edit":
        from ..domains import edit

        return edit
    if module_name == "vfx":
        from ..domains import vfx

        return vfx
    if module_name == "compose":
        from ..domains import compose

        return compose
    if module_name == "export":
        from ..domains import export

        return export
    if module_name == "audio":
        from ..domains import audio

        return audio
    raise ValueError(f"unknown pipeline op module: {module_name}")


def _op(name: str) -> Callable[..., Any]:
    def call(src: Path, out: Path, **kwargs: Any) -> Any:
        module_name, _, attr = name.partition(":")
        function = getattr(_domain_module(module_name), attr)
        return function(src, out, **kwargs)

    return call


def _burn(src: Path, out: Path, **kwargs: Any) -> Any:
    from ..domains.subtitles import burn_subtitles

    subtitles = kwargs.pop("subtitles")
    return burn_subtitles(src, out, subtitles, **kwargs)


_VFX_FUNCTIONS = (
    "apply_filter",
    "color",
    "curves",
    "lut",
    "blur",
    "sharpen",
    "vignette",
    "grain",
    "pixelate",
    "edge_detect",
    "posterize",
    "sepia",
    "negate",
    "black_and_white",
    "denoise",
    "glitch",
    "vhs",
    "zoom_pan",
    "stabilize",
    "interpolate",
    "echo",
    "key_background",
    "apply_chain",
)

_EDIT_OPS = (
    "trim",
    "crop",
    "resize",
    "rotate",
    "flip",
    "speed",
    "fade",
    "loop",
    "reverse",
    "fps",
    "remux",
    "strip_metadata",
    "thumbnail",
    "contact_sheet",
    "gif",
)


_BACKEND_OPS: dict[str, dict[str, Callable[..., Any]]] = {}


def register_ops(backend: str, operations: dict[str, Callable[..., Any]]) -> None:
    """Register pipeline operations for a non-FFmpeg backend."""
    if backend == "ffmpeg":
        raise ValueError("cannot register ops for built-in ffmpeg backend")
    _BACKEND_OPS.setdefault(backend, {}).update(operations)


def registry(backend: str = "ffmpeg") -> dict[str, Callable[..., Any]]:
    """Build the op name -> callable registry for a backend (ops imported lazily)."""
    if backend != "ffmpeg":
        return dict(_BACKEND_OPS.get(backend, {}))
    ops: dict[str, Callable[..., Any]] = {}
    for name in _EDIT_OPS:
        ops[f"edit.{name}"] = _op(f"edit:{name}")
    for name in _VFX_FUNCTIONS:
        ops[f"vfx.{name}"] = _op(f"vfx:{name}")
    ops["export.render"] = _op("export:render_export")
    ops["audio.extract"] = _op("audio:extract_audio")
    ops["audio.mute"] = _op("audio:mute")
    ops["audio.normalize"] = _op("audio:normalize_loudness")
    ops["compose.overlay"] = _op("compose:overlay")
    ops["compose.watermark"] = _op("compose:watermark")
    ops["compose.text"] = _op("compose:text")
    ops["subtitle.burn"] = _burn
    return ops


def resolve_args(args: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    """Resolve known path-valued args relative to the pipeline config directory."""
    resolved = dict(args)
    for key in PATH_ARG_KEYS:
        value = resolved.get(key)
        if isinstance(value, str) and value:
            path = Path(value)
            resolved[key] = str((base_dir / path).resolve() if not path.is_absolute() else path)
    return resolved


def resolve_path(value: str | Path, base_dir: Path) -> Path:
    path = Path(value).expanduser()
    if path.is_absolute():
        return path
    return (base_dir / path).resolve()

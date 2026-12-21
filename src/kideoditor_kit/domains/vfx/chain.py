"""Filter-spec parsing, chain configs and preset chain application."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from ...core.render import RenderResult
from .builders import apply_filter_expr
from .operations import apply_filter

_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")
_QUOTE_CHARS = set(" \t\r\n,:;[]'")


def _quote_value(value: str) -> str:
    if any(ch in _QUOTE_CHARS for ch in value):
        escaped = value.replace("\\", "\\\\").replace("'", "\\'")
        return f"'{escaped}'"
    return value


def _format_param_value(name: str, value: Any) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"filter option {name} must be finite")
        return format(value, ".10g")
    if isinstance(value, str):
        if not value.strip():
            raise ValueError(f"filter option {name} must not be empty")
        return _quote_value(value)
    raise ValueError(f"filter option {name} must be a scalar value")


def parse_filter_spec(spec: Any) -> str:
    """Convert a string or single-key mapping filter spec into an ffmpeg filter string."""
    if isinstance(spec, str):
        return apply_filter_expr(spec)
    if isinstance(spec, dict):
        if len(spec) != 1:
            raise ValueError("filter spec mapping must contain exactly one filter")
        raw_name, params = next(iter(spec.items()))
        if not isinstance(raw_name, str) or not _NAME_RE.match(raw_name.strip()):
            raise ValueError(f"invalid filter name: {raw_name!r}")
        name = raw_name.strip()
        if params is None:
            return name
        if not isinstance(params, dict):
            raise ValueError(
                f"filter options for {name!r} must be a mapping or null, got {type(params).__name__}"
            )
        if not params:
            return name
        options: list[str] = []
        for raw_key, value in params.items():
            if not isinstance(raw_key, str) or not _NAME_RE.match(raw_key.strip()):
                raise ValueError(f"invalid filter option name: {raw_key!r}")
            key = raw_key.strip()
            options.append(f"{key}={_format_param_value(key, value)}")
        return f"{name}={':'.join(options)}"
    raise ValueError(
        f"filter spec must be a string or single-key mapping, got {type(spec).__name__}"
    )


def filters_from_config(data: Any) -> list[str]:
    """Read a chain config (list or mapping with ``filters``) into filter strings."""
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if "filters" not in data:
            raise ValueError("chain config must be a list or a mapping with a 'filters' key")
        items = data["filters"]
        if not isinstance(items, list):
            raise ValueError("'filters' must be a list")
    else:
        raise ValueError("chain config must be a list or a mapping with a 'filters' key")
    if not items:
        raise ValueError("chain must contain at least one filter")
    return [parse_filter_spec(item) for item in items]


@dataclass
class EffectChain:
    """Ordered list of ffmpeg filter expressions applied as one ``-vf`` chain."""

    filters: list[str]

    def __post_init__(self) -> None:
        if not isinstance(self.filters, list) or not self.filters:
            raise ValueError("chain must contain at least one filter")
        self.filters = [apply_filter_expr(item) for item in self.filters]

    def to_filter(self) -> str:
        return ", ".join(self.filters)

    def apply(
        self,
        src: Path | str,
        out: Path | str,
        *,
        dry_run: bool = False,
        force: bool = False,
        overwrite: bool = True,
    ) -> RenderResult:
        result = apply_filter(
            src, out, self.to_filter(), dry_run=dry_run, force=force, overwrite=overwrite
        )
        result.extra["filters"] = list(self.filters)
        return result


def load_chain(
    path_or_preset: str | Path | list[Any] | dict[str, Any] | EffectChain | None = None,
    *,
    preset: str | None = None,
) -> EffectChain:
    """Load a chain from a YAML/JSON file, a config object or a bundled VFX preset."""
    if path_or_preset is not None and preset is not None:
        raise ValueError("provide either a chain source or preset, not both")
    if path_or_preset is None and preset is None:
        raise ValueError("provide a chain file/config or a preset name")
    if preset is not None:
        from ...presets import get_preset

        return EffectChain(filters_from_config(get_preset(preset, kind="vfx").data))
    source = path_or_preset
    if isinstance(source, EffectChain):
        return source
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"chain file not found: {path}")
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"cannot parse chain {path}: {exc}") from exc
        if data is None:
            raise ValueError(f"chain config {path} is empty")
        return EffectChain(filters_from_config(data))
    if isinstance(source, (list, dict)):
        return EffectChain(filters_from_config(source))
    raise ValueError(
        f"chain must be a file path or config list/mapping, got {type(source).__name__}"
    )


def apply_chain(
    src: Path | str,
    out: Path | str,
    chain: str | Path | list[Any] | dict[str, Any] | EffectChain | None = None,
    *,
    preset: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    overwrite: bool = True,
) -> RenderResult:
    """Apply a config/file chain or a bundled VFX preset."""
    if chain is not None and preset is not None:
        raise ValueError("provide either chain or preset, not both")
    if chain is None and preset is None:
        raise ValueError("provide either chain or preset")
    chain_obj = chain if isinstance(chain, EffectChain) else load_chain(chain, preset=preset)
    return chain_obj.apply(src, out, dry_run=dry_run, force=force, overwrite=overwrite)

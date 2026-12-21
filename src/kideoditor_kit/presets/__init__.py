"""Bundled YAML preset library loader (exports and VFX looks)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

KINDS = ("exports", "vfx")
_SUFFIXES = {".yaml", ".yml"}


@dataclass
class Preset:
    """One preset YAML document with its source path and kind."""

    name: str
    kind: str
    path: Path
    description: str
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "description": self.description,
            "path": str(self.path),
            "data": self.data,
        }


def presets_dir() -> Path:
    """Locate the preset root: ``KIDEODITOR_PRESETS_DIR``, package data, or repo root."""
    override = os.environ.get("KIDEODITOR_PRESETS_DIR")
    if override:
        return Path(override)
    package_dir = Path(__file__).resolve().parent
    if any((package_dir / kind).is_dir() for kind in KINDS):
        return package_dir
    repo_root = package_dir.parents[2]
    if any((repo_root / "presets" / kind).is_dir() for kind in KINDS):
        return repo_root / "presets"
    return package_dir


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"cannot parse preset {path}: {exc}") from exc
    if data is None:
        data = {}
    if not isinstance(data, dict):
        raise ValueError(f"preset {path} must be a YAML mapping")
    return data


def _iter_files(kind: str) -> list[Path]:
    directory = presets_dir() / kind
    if not directory.is_dir():
        return []
    return sorted(
        path for path in directory.rglob("*") if path.is_file() and path.suffix.lower() in _SUFFIXES
    )


def _preset_from_path(path: Path, kind: str) -> Preset:
    data = _load_yaml(path)
    name = str(data.get("name") or path.stem)
    description = str(data.get("description") or "")
    return Preset(name=name, kind=kind, path=path, description=description, data=data)


def list_presets(kind: str | None = None) -> list[Preset]:
    """List bundled presets (all kinds unless ``kind`` is given)."""
    if kind is not None and kind not in KINDS:
        raise ValueError(f"unknown preset kind: {kind} (choose from {', '.join(KINDS)})")
    kinds = (kind,) if kind is not None else KINDS
    presets: list[Preset] = []
    for current in kinds:
        for path in _iter_files(current):
            presets.append(_preset_from_path(path, current))
    return sorted(presets, key=lambda item: (item.kind, item.name))


def get_preset(name: str, kind: str | None = None) -> Preset:
    """Find a preset by YAML ``name`` or filename stem; raise KeyError if absent."""
    if kind is not None and kind not in KINDS:
        raise ValueError(f"unknown preset kind: {kind} (choose from {', '.join(KINDS)})")
    matches = [item for item in list_presets(kind) if item.name == name or item.path.stem == name]
    if not matches:
        scope = f" in kind {kind!r}" if kind else ""
        raise KeyError(f"preset not found{scope}: {name}")
    if len(matches) > 1:
        kinds = sorted({item.kind for item in matches})
        if len(kinds) > 1:
            raise ValueError(
                f"preset {name!r} exists in multiple kinds ({', '.join(kinds)}); specify kind"
            )
    return matches[0]


__all__ = ["KINDS", "Preset", "get_preset", "list_presets", "presets_dir"]

"""Small capability protocols implemented by media backends."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from .media import MediaInfo


@runtime_checkable
class Backend(Protocol):
    """A media engine that advertises capabilities and reports availability."""

    name: str
    capabilities: frozenset[str]

    def available(self) -> bool: ...

    def version(self) -> str | None: ...


@runtime_checkable
class MediaProbe(Protocol):
    """Backend capability for inspecting media metadata."""

    def probe(self, path: str | Path, *, timeout: float | None = 30.0) -> MediaInfo: ...


__all__ = ["Backend", "MediaProbe"]

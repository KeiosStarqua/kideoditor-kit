"""Application use cases for media inspection."""

from __future__ import annotations

from pathlib import Path

from kideoditor_kit.contracts import MEDIA_PROBE, MediaInfo, MediaProbe

from .backends import resolve_backend


def probe_media(path: str | Path, *, timeout: float | None = 30.0) -> MediaInfo:
    backend = resolve_backend(capability=MEDIA_PROBE)
    if not isinstance(backend, MediaProbe):
        name = getattr(backend, "name", type(backend).__name__)
        raise ValueError(f"backend {name} does not implement media probing")
    return backend.probe(path, timeout=timeout)


__all__ = ["probe_media"]

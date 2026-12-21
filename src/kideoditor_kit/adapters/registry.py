"""Registry of media backends with deterministic lookup by name or capability."""

from __future__ import annotations

from typing import Any

from kideoditor_kit.contracts import Backend


class BackendRegistry:
    """In-memory registry of named media backends."""

    def __init__(self) -> None:
        self._backends: dict[str, Backend] = {}

    def register(self, backend: Backend) -> None:
        self._backends[backend.name] = backend

    def get(self, name: str) -> Backend:
        try:
            return self._backends[name]
        except KeyError:
            raise ValueError(f"unknown backend: {name}") from None

    def resolve(self, *, name: str | None = None, capability: str | None = None) -> Backend:
        if name is None and capability is None:
            raise ValueError("resolve requires a backend name or capability")
        if name is not None:
            backend = self.get(name)
            if capability is not None and capability not in backend.capabilities:
                raise ValueError(f"backend {name} does not support capability: {capability}")
            return backend
        assert capability is not None
        matches = sorted(
            (backend for backend in self._backends.values() if capability in backend.capabilities),
            key=lambda backend: backend.name,
        )
        if not matches:
            raise ValueError(f"no backend supports capability: {capability}")
        for backend in matches:
            if _safe_available(backend):
                return backend
        return matches[0]

    def list(self) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        for backend in sorted(self._backends.values(), key=lambda item: item.name):
            available, version = _safe_status(backend)
            entries.append(
                {
                    "name": backend.name,
                    "capabilities": sorted(backend.capabilities),
                    "available": available,
                    "version": version,
                }
            )
        return entries


def _safe_available(backend: Backend) -> bool:
    try:
        return bool(backend.available())
    except Exception:
        return False


def _safe_status(backend: Backend) -> tuple[bool, str | None]:
    try:
        available = bool(backend.available())
    except Exception:
        return False, None
    try:
        version = backend.version()
    except Exception:
        version = None
    return available, version


def create_registry() -> BackendRegistry:
    """Build a fresh registry containing all bundled backends."""
    from kideoditor_kit.adapters.ffmpeg.backend import FFmpegBackend

    registry = BackendRegistry()
    registry.register(FFmpegBackend())
    return registry


_registry: BackendRegistry | None = None


def get_registry() -> BackendRegistry:
    """Return the process-wide default backend registry."""
    global _registry
    if _registry is None:
        _registry = create_registry()
    return _registry


__all__ = ["BackendRegistry", "create_registry", "get_registry"]

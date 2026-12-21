"""Application use cases for discovering and resolving media backends."""

from __future__ import annotations

from typing import Any

from kideoditor_kit.adapters import get_registry
from kideoditor_kit.contracts import Backend


def list_backends() -> list[dict[str, Any]]:
    return get_registry().list()


def resolve_backend(*, name: str | None = None, capability: str | None = None) -> Backend:
    return get_registry().resolve(name=name, capability=capability)


__all__ = ["list_backends", "resolve_backend"]

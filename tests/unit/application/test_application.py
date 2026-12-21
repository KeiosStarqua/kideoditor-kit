from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from kideoditor_kit.application import backends as backends_app
from kideoditor_kit.application import list_backends, probe_media, resolve_backend
from kideoditor_kit.application import media as media_app
from kideoditor_kit.contracts import MEDIA_PROBE


class FakeProbeBackend:
    name = "fake"
    capabilities = frozenset({MEDIA_PROBE})

    def available(self) -> bool:
        return True

    def version(self) -> str | None:
        return "fake-1"

    def probe(self, path: str | Path, *, timeout: float | None = 30.0) -> Any:
        self.calls.append((path, timeout))
        return {"path": str(path), "timeout": timeout}


class FakeRegistry:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def list(self) -> list[dict[str, Any]]:
        return [{"name": "fake"}]

    def resolve(self, *, name: str | None = None, capability: str | None = None) -> Any:
        self.calls.append({"name": name, "capability": capability})
        return FakeProbeBackend()


def test_probe_media_delegates_to_resolved_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    backend = FakeProbeBackend()
    backend.calls = []
    seen: list[dict[str, str | None]] = []

    def fake_resolve(*, name: str | None = None, capability: str | None = None) -> Any:
        seen.append({"name": name, "capability": capability})
        return backend

    monkeypatch.setattr(media_app, "resolve_backend", fake_resolve)
    result = probe_media("clip.mp4", timeout=4.5)
    assert result == {"path": "clip.mp4", "timeout": 4.5}
    assert seen == [{"name": None, "capability": MEDIA_PROBE}]
    assert backend.calls == [("clip.mp4", 4.5)]


def test_probe_media_rejects_backend_without_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(media_app, "resolve_backend", lambda **_: object())
    with pytest.raises(ValueError, match="does not implement media probing"):
        probe_media("clip.mp4")


def test_backends_delegate_to_registry(monkeypatch: pytest.MonkeyPatch) -> None:
    registry = FakeRegistry()
    monkeypatch.setattr(backends_app, "get_registry", lambda: registry)
    assert list_backends() == [{"name": "fake"}]
    backend = resolve_backend(name="fake", capability=MEDIA_PROBE)
    assert backend.name == "fake"
    assert registry.calls == [{"name": "fake", "capability": MEDIA_PROBE}]

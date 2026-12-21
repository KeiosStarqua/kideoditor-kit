from __future__ import annotations

from dataclasses import dataclass

import pytest

from kideoditor_kit.adapters import BackendRegistry, create_registry, get_registry
from kideoditor_kit.adapters.ffmpeg import backend as ffmpeg_backend
from kideoditor_kit.contracts import ALL_CAPABILITIES, MEDIA_PROBE, Backend


@dataclass
class FakeBackend:
    name: str
    capabilities: frozenset[str]
    is_available: bool = True
    version_string: str | None = "1.0"

    def available(self) -> bool:
        return self.is_available

    def version(self) -> str | None:
        return self.version_string


@dataclass
class BrokenBackend:
    name: str
    capabilities: frozenset[str]

    def available(self) -> bool:
        raise RuntimeError("boom")

    def version(self) -> str | None:
        raise RuntimeError("boom")


def test_register_get_and_unknown_error() -> None:
    registry = BackendRegistry()
    backend = FakeBackend("alpha", frozenset({"edit"}))
    registry.register(backend)
    assert registry.get("alpha") is backend
    assert isinstance(backend, Backend)
    with pytest.raises(ValueError, match="unknown backend: missing"):
        registry.get("missing")


def test_resolve_requires_name_or_capability() -> None:
    registry = BackendRegistry()
    with pytest.raises(ValueError):
        registry.resolve()


def test_resolve_by_name_and_capability_check() -> None:
    registry = BackendRegistry()
    backend = FakeBackend("alpha", frozenset({"edit"}))
    registry.register(backend)
    assert registry.resolve(name="alpha") is backend
    assert registry.resolve(name="alpha", capability="edit") is backend
    with pytest.raises(ValueError, match="does not support capability: vfx"):
        registry.resolve(name="alpha", capability="vfx")
    with pytest.raises(ValueError, match="unknown backend: nope"):
        registry.resolve(name="nope")


def test_resolve_by_capability_prefers_available_in_name_order() -> None:
    registry = BackendRegistry()
    registry.register(FakeBackend("zeta", frozenset({MEDIA_PROBE}), is_available=True))
    registry.register(FakeBackend("alpha", frozenset({MEDIA_PROBE}), is_available=False))
    registry.register(FakeBackend("beta", frozenset({MEDIA_PROBE}), is_available=True))
    assert registry.resolve(capability=MEDIA_PROBE).name == "beta"


def test_resolve_by_capability_falls_back_to_sorted_when_none_available() -> None:
    registry = BackendRegistry()
    registry.register(FakeBackend("zeta", frozenset({MEDIA_PROBE}), is_available=False))
    registry.register(FakeBackend("alpha", frozenset({MEDIA_PROBE}), is_available=False))
    assert registry.resolve(capability=MEDIA_PROBE).name == "alpha"


def test_resolve_unknown_capability() -> None:
    registry = BackendRegistry()
    registry.register(FakeBackend("alpha", frozenset({"edit"})))
    with pytest.raises(ValueError, match="no backend supports capability: vfx"):
        registry.resolve(capability="vfx")


def test_list_sorted_and_defensive() -> None:
    registry = BackendRegistry()
    registry.register(FakeBackend("beta", frozenset({"vfx", "edit"}), version_string="2.0"))
    registry.register(BrokenBackend("alpha", frozenset({"audio"})))
    entries = registry.list()
    assert entries == [
        {"name": "alpha", "capabilities": ["audio"], "available": False, "version": None},
        {
            "name": "beta",
            "capabilities": ["edit", "vfx"],
            "available": True,
            "version": "2.0",
        },
    ]


def test_default_registry_contains_ffmpeg() -> None:
    registry = create_registry()
    backend = registry.get("ffmpeg")
    assert isinstance(backend, Backend)
    assert backend.name == "ffmpeg"
    assert backend.capabilities == frozenset(ALL_CAPABILITIES)
    assert MEDIA_PROBE in backend.capabilities
    assert [entry["name"] for entry in registry.list()] == ["ffmpeg"]
    assert get_registry() is get_registry()
    assert get_registry().get("ffmpeg").name == "ffmpeg"


def test_ffmpeg_backend_delegates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ffmpeg_backend, "ffmpeg_available", lambda: True)
    monkeypatch.setattr(ffmpeg_backend, "ffprobe_available", lambda: True)
    assert ffmpeg_backend.FFmpegBackend().available()
    monkeypatch.setattr(ffmpeg_backend, "ffprobe_available", lambda: False)
    assert not ffmpeg_backend.FFmpegBackend().available()

    monkeypatch.setattr(ffmpeg_backend, "ffmpeg_version", lambda: "ffmpeg 7.0")
    assert ffmpeg_backend.FFmpegBackend().version() == "ffmpeg 7.0"

    calls: list[tuple[object, float | None]] = []

    def fake_probe(path: object, *, timeout: float | None = 30.0) -> object:
        calls.append((path, timeout))
        return "sentinel"

    monkeypatch.setattr(ffmpeg_backend, "_probe", fake_probe)
    assert ffmpeg_backend.FFmpegBackend().probe("clip.mp4", timeout=5.0) == "sentinel"
    assert calls == [("clip.mp4", 5.0)]

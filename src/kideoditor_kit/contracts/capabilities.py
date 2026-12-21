"""Capability names advertised by media backends."""

from __future__ import annotations

MEDIA_PROBE = "media.probe"
MEDIA_RENDER = "media.render"
EDIT = "edit"
VFX = "vfx"
COMPOSE = "compose"
AUDIO = "audio"
ANALYSIS = "analysis"
EXPORT = "export"
TIMELINE = "timeline"
SUBTITLES = "subtitles"

ALL_CAPABILITIES: frozenset[str] = frozenset(
    {
        MEDIA_PROBE,
        MEDIA_RENDER,
        EDIT,
        VFX,
        COMPOSE,
        AUDIO,
        ANALYSIS,
        EXPORT,
        TIMELINE,
        SUBTITLES,
    }
)

__all__ = [
    "ALL_CAPABILITIES",
    "ANALYSIS",
    "AUDIO",
    "COMPOSE",
    "EDIT",
    "EXPORT",
    "MEDIA_PROBE",
    "MEDIA_RENDER",
    "SUBTITLES",
    "TIMELINE",
    "VFX",
]

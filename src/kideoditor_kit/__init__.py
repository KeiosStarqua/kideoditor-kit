"""kideoditor-kit: a programmable video editing and VFX toolkit."""

from __future__ import annotations

from typing import Any

__version__ = "0.1.0"
__all__ = ["MediaInfo", "__version__"]


def __getattr__(name: str) -> Any:
    """Load core media types lazily so `kd --version` and light commands start fast."""
    if name == "MediaInfo":
        from .core import MediaInfo

        globals()[name] = MediaInfo
        return MediaInfo
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

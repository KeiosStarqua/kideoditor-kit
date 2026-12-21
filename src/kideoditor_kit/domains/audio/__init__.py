"""Audio operations on video: extraction, muting, replacement, mixing and loudness."""

from .ops import (
    extract_audio,
    mute,
    normalize_loudness,
    replace_audio,
)

__all__ = ["extract_audio", "mute", "normalize_loudness", "replace_audio"]

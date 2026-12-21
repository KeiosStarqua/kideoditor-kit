"""Helpers for safely embedding paths and text inside ffmpeg filter graphs."""

from __future__ import annotations

from pathlib import Path


def quote_filter_path(path: str | Path) -> str:
    """Return a single-quoted, escaped absolute path safe for ffmpeg filter options."""
    text = str(Path(path).resolve()).replace("\\", "/")
    text = text.replace("'", r"\'").replace(":", r"\:")
    return f"'{text}'"


def escape_filter_text(text: str) -> str:
    """Escape literal text embedded directly in a filter option value."""
    return (
        text.replace("\\", "\\\\")
        .replace(":", r"\:")
        .replace("'", r"\'")
        .replace("%", r"\%")
        .replace(",", r"\,")
        .replace("[", r"\[")
        .replace("]", r"\]")
        .replace(";", r"\;")
    )


__all__ = ["escape_filter_text", "quote_filter_path"]

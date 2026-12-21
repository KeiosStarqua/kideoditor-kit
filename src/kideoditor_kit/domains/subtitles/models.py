"""Subtitle cue models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Cue:
    """One subtitle cue with times in seconds."""

    start: float
    end: float
    text: str

    def to_dict(self, index: int | None = None) -> dict[str, object]:
        data: dict[str, object] = {"start": self.start, "end": self.end, "text": self.text}
        if index is not None:
            data = {"index": index, **data}
        return data

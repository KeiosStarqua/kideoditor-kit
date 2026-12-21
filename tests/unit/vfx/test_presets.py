"""Bundled VFX preset library tests."""

from __future__ import annotations

import pytest

from kideoditor_kit.domains.vfx import filters_from_config, load_chain
from kideoditor_kit.presets import get_preset, list_presets

EXPECTED_PRESETS = {
    "cinematic",
    "teal-orange",
    "warm-film",
    "cold-noir",
    "vintage",
    "black-and-white",
    "dreamy",
    "vhs",
}


def test_bundled_vfx_presets_present() -> None:
    names = {preset.name for preset in list_presets("vfx")}
    assert EXPECTED_PRESETS <= names


@pytest.mark.parametrize("name", sorted(EXPECTED_PRESETS))
def test_bundled_preset_loads_and_builds_filters(name: str) -> None:
    preset = get_preset(name, kind="vfx")
    assert preset.path.stem == preset.name == name
    assert preset.description
    filters = filters_from_config(preset.data)
    assert filters
    assert all(isinstance(item, str) and item.strip() for item in filters)
    assert load_chain(preset=name).filters == filters

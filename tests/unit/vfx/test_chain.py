"""Chain parsing, config loading and preset resolution tests (no ffmpeg run)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from kideoditor_kit.domains.vfx import (
    EffectChain,
    apply_chain,
    filters_from_config,
    load_chain,
    parse_filter_spec,
)


@pytest.fixture
def fake_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("kideoditor_kit.core.ffmpeg.ffmpeg_executable", lambda: "ffmpeg")


def test_parse_filter_spec_string_and_mapping() -> None:
    assert parse_filter_spec("eq=contrast=1.1") == "eq=contrast=1.1"
    assert parse_filter_spec("vignette") == "vignette"
    assert parse_filter_spec({"eq": {"contrast": 1.1, "saturation": 0.9}}) == (
        "eq=contrast=1.1:saturation=0.9"
    )
    assert parse_filter_spec({"vignette": None}) == "vignette"
    assert parse_filter_spec({"vignette": {}}) == "vignette"
    assert parse_filter_spec({"noise": {"temporal": True, "level": 3}}) == (
        "noise=temporal=1:level=3"
    )
    assert parse_filter_spec({"curves": {"master": "0/0 0.5/0.6 1/1"}}) == (
        "curves=master='0/0 0.5/0.6 1/1'"
    )


@pytest.mark.parametrize(
    "spec",
    [
        "",
        "   ",
        "eq=",
        "=contrast=1",
        {"eq": {"contrast": 1}, "vignette": None},
        {"eq": [1, 2]},
        {"eq": {"contrast": [1]}},
        {"eq": {"contrast": ""}},
        {"eq": {"contrast": float("nan")}},
        {"eq": {"": 1}},
        {"bad name": {"a": 1}},
        123,
        None,
        ["eq=contrast=1"],
    ],
)
def test_parse_filter_spec_rejects_malformed(spec) -> None:
    with pytest.raises(ValueError):
        parse_filter_spec(spec)


def test_filters_from_config_forms() -> None:
    assert filters_from_config(["eq=contrast=1.1", {"vignette": None}]) == [
        "eq=contrast=1.1",
        "vignette",
    ]
    assert filters_from_config({"filters": [{"hue": {"s": 0}}]}) == ["hue=s=0"]
    for bad in ({}, {"filters": "eq=1"}, {"filters": []}, [], 42):
        with pytest.raises(ValueError):
            filters_from_config(bad)


def test_spec_mapping_quotes_values_with_spaces() -> None:
    assert parse_filter_spec({"curves": {"master": "0/0 1/1"}}) == "curves=master='0/0 1/1'"
    assert parse_filter_spec({"eq": {"note": "a:b"}}) == "eq=note='a:b'"


def test_effect_chain_to_filter_and_validation() -> None:
    chain = EffectChain(["eq=contrast=1.1", "vignette"])
    assert chain.to_filter() == "eq=contrast=1.1, vignette"
    with pytest.raises(ValueError):
        EffectChain([])
    with pytest.raises(ValueError):
        EffectChain(["  "])


def test_load_chain_from_file_and_config(tmp_path: Path, fake_ffmpeg: None) -> None:
    yaml_path = tmp_path / "look.yaml"
    yaml_path.write_text(
        "name: test\ndescription: Test look\nfilters:\n  - eq: {contrast: 1.05}\n  - vignette: {}\n",
        encoding="utf-8",
    )
    chain = load_chain(yaml_path)
    assert chain.filters == ["eq=contrast=1.05", "vignette"]
    json_path = tmp_path / "look.json"
    json_path.write_text(json.dumps({"filters": [{"hue": {"s": 0}}]}), encoding="utf-8")
    assert load_chain(json_path).filters == ["hue=s=0"]
    assert load_chain([{"eq": {"contrast": 1.2}}]).filters == ["eq=contrast=1.2"]
    assert load_chain({"filters": ["negate"]}).filters == ["negate"]
    assert load_chain(chain) is chain
    with pytest.raises(FileNotFoundError):
        load_chain(tmp_path / "missing.yaml")
    bad_yaml = tmp_path / "bad.yaml"
    bad_yaml.write_text("filters: [unclosed\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_chain(bad_yaml)
    with pytest.raises(ValueError):
        load_chain()
    with pytest.raises(ValueError):
        load_chain(yaml_path, preset="cinematic")


def test_load_chain_preset_and_apply_dry_run(tmp_path: Path, fake_ffmpeg: None) -> None:
    chain = load_chain(preset="cinematic")
    assert chain.filters
    src = tmp_path / "src.mp4"
    out = tmp_path / "out.mp4"
    assert apply_chain(src, out, preset="cinematic", dry_run=True).command
    assert not out.exists()
    result = chain.apply(src, out, dry_run=True)
    assert result.dry_run is True
    assert result.extra["filters"] == chain.filters
    assert not out.exists()
    with pytest.raises(ValueError):
        apply_chain(src, out)
    with pytest.raises(ValueError):
        apply_chain(src, out, chain=["negate"], preset="cinematic")

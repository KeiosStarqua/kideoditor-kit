"""Analysis domain: scene/black/freeze/silence detection, loudness, comparison and checks."""

from .compare import compare_media
from .detect import (
    detect_black,
    detect_freeze,
    detect_scenes,
    detect_silence,
    measure_loudness,
)
from .parsers import (
    parse_blackdetect_output,
    parse_ebur128_output,
    parse_freeze_output,
    parse_psnr_output,
    parse_scene_output,
    parse_silence_output,
    parse_ssim_output,
)
from .quality import check_media

__all__ = [
    "check_media",
    "compare_media",
    "detect_black",
    "detect_freeze",
    "detect_scenes",
    "detect_silence",
    "measure_loudness",
    "parse_blackdetect_output",
    "parse_ebur128_output",
    "parse_freeze_output",
    "parse_scene_output",
    "parse_silence_output",
    "parse_psnr_output",
    "parse_ssim_output",
]

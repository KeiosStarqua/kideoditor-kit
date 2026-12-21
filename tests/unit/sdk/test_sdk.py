from __future__ import annotations

import kideoditor_kit.sdk as sdk

EXPECTED = {
    "__version__",
    "MediaInfo",
    "StreamInfo",
    "probe",
    "RenderResult",
    "render_media",
    "check_output",
    "FFmpegError",
    "FFmpegNotFoundError",
    "parse_time",
    "format_time",
    "format_timecode",
    "Backend",
    "BackendRegistry",
    "get_registry",
    "list_backends",
    "probe_media",
    "TimelineProject",
    "Canvas",
    "Clip",
    "AudioClip",
    "load_timeline",
    "validate_timeline",
    "plan_timeline",
    "render_timeline",
    "PipelineConfig",
    "PipelineStep",
    "load_pipeline",
    "validate_pipeline",
    "plan_pipeline",
    "run_pipeline",
}


def test_sdk_exports_public_api() -> None:
    assert EXPECTED <= set(sdk.__all__)
    for name in EXPECTED:
        assert getattr(sdk, name) is not None

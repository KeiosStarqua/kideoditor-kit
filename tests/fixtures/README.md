# tests/fixtures

Shared synthetic media helpers (`media.py`): `make_video`, `make_audio`, `make_image` and
`probe_duration`. They use `ffmpeg`/`ffprobe` (resolved with the same `KIDEODITOR_FFMPEG`
override as the SDK) to write tiny clips into caller-provided `tmp_path` directories so tests
stay fast and leave no scratch files in the repo. Never place real media, screenshots or
personal assets here.

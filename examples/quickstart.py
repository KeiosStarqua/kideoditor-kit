"""Runnable SDK quickstart (run from the repo root: uv run python examples/quickstart.py)."""

from pathlib import Path

from kideoditor_kit.core import probe, run_ffmpeg
from kideoditor_kit.domains import compose, export, vfx
from kideoditor_kit.domains.edit import resize, trim
from kideoditor_kit.domains.subtitles import Cue, burn_subtitles, save_subtitles
from kideoditor_kit.domains.timeline import Canvas, Clip, TimelineProject, render_timeline

out_dir = Path("artifacts/quickstart")
out_dir.mkdir(parents=True, exist_ok=True)

# 0. Generate a tiny synthetic source clip so the example needs no real assets.
source = out_dir / "source.mp4"
if not source.exists():
    run_ffmpeg(
        [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=s=320x180:r=15:d=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=48000:duration=2",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "32",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "64k",
            "-shortest",
            str(source),
        ]
    )

# 1. Cut and scale.
cut = trim(source, out_dir / "cut.mp4", start=0.2, end=1.8)
scaled = resize(cut.output, out_dir / "scaled.mp4", width=320, height=180, mode="fit")

# 2. Apply a bundled VFX look chain (or pass chain="my-look.yaml").
graded = vfx.apply_chain(scaled.output, out_dir / "graded.mp4", preset="cinematic")

# 3. Burn a text overlay and subtitles.
titled = compose.text(graded.output, out_dir / "titled.mp4", text="Kideoditor Kit", position="top")
subs = out_dir / "subs.srt"
save_subtitles([Cue(0.2, 1.2, "Hello from kideoditor-kit")], subs)
burned = burn_subtitles(titled.output, out_dir / "burned.mp4", subs)

# 4. Export with a custom preset (use kd export render --preset youtube-1080p for bundled ones).
preset = export.ExportPreset(
    name="small-preview",
    width=320,
    height=180,
    fit="stretch",
    video_preset="ultrafast",
    crf=30,
    audio_bitrate="96k",
)
final = export.render_export(burned.output, out_dir / "final.mp4", preset=preset)
print("final:", probe(final.output).summary())

# 5. Assemble a title card over the final clip on two tracks.
card = compose.title_card(
    out_dir / "card.mp4",
    text="Demo",
    width=320,
    height=180,
    duration=0.8,
    fps=15,
    font_size=28,
)
project = TimelineProject(
    name="demo",
    canvas=Canvas(width=320, height=180, fps=15),
    clips=[
        Clip(source=str(final.output), start=0, at=0, duration=1.6, track=0, fit="contain"),
        Clip(source=str(card.output), start=0, at=0, duration=0.8, track=1, fit="contain"),
    ],
)
timeline = render_timeline(project, out_dir / "timeline.mp4")
print("timeline:", probe(timeline.output).summary())

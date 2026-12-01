"""One command, script to finished Short:

    .venv/bin/python make_video.py 001-candle-lighthouse [--preview] [--budget-min N]

voice (ElevenLabs, cached) -> word timings (whisper) -> captions (ASS) -> scenes rendered from the
library (Blender/Eevee, resumable) -> SFX + music (ElevenLabs, cached) -> mix -> output/<id>.mp4.
--preview renders at 25% size, every 3rd frame (minutes, not hours) for checking timing and framing.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "pipeline"))

import captions  # noqa: E402
import mix  # noqa: E402
import render  # noqa: E402
import sfx  # noqa: E402
import timings  # noqa: E402
import tts  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("video_id")
ap.add_argument("--preview", action="store_true")
ap.add_argument("--budget-min", type=float, default=0.0, help="stop rendering after N minutes (resume later)")
a = ap.parse_args()

tts.main(a.video_id)
timings.main(a.video_id)
captions.main(a.video_id)
if not render.render(a.video_id, a.preview, budget_min=a.budget_min):
    sys.exit(3)
render.assemble(a.video_id, a.preview)
sfx.main(a.video_id)
mix.final(a.video_id, a.preview)

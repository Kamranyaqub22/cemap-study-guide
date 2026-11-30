"""Phase 1 test: voice -> word timings -> ASS captions -> MP4 over a plain dark background.

    .venv/bin/python pipeline/caption_test.py 001-candle-lighthouse [--guides]
--guides draws the YouTube UI no-go zones (bottom 20%, right 15%) so placement can be checked.
Writes output/<id>-captions-test.mp4.
"""
import sys

import captions
import timings
import tts
from common import CONFIG, OUTPUT, ROOT, build_dir, ffmpeg, probe_duration, run


def main(video_id, guides=False):
    tts.main(video_id)
    timings.main(video_id)
    captions.main(video_id)
    d = build_dir(video_id)
    OUTPUT.mkdir(exist_ok=True)
    W, H, fps = CONFIG["video"]["width"], CONFIG["video"]["height"], CONFIG["video"]["fps"]
    dur = probe_duration(d / "voice.wav")
    fonts = ROOT / "assets/fonts"
    vf = "format=yuv420p"
    if guides:
        vf = (f"drawbox=x=0:y={int(H*0.8)}:w={W}:h={int(H*0.2)}:color=red@0.25:t=fill,"
              f"drawbox=x={int(W*0.85)}:y=0:w={int(W*0.15)}:h={H}:color=red@0.25:t=fill," + vf)
    vf += f",subtitles={d/'captions.ass'}:fontsdir={fonts}"
    out = OUTPUT / f"{video_id}-captions-test{'-guides' if guides else ''}.mp4"
    run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x0d1424:s={W}x{H}:r={fps}:d={dur}",
         "-i", d / "voice.wav", "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out])
    print(f"done: {out} ({probe_duration(out):.2f} s)")


if __name__ == "__main__":
    main(sys.argv[1], "--guides" in sys.argv)

"""Blender side: build one stage of a video from the library (by the script's scene name) and render it.

    xvfb-run -a -s "-screen 0 1280x1024x24" blender -b --python pipeline/build_scene.py -- \
        001-candle-lighthouse <stage-id> [--preview] [--start N] [--end M] [--still N] [--save]

Stage length comes from build/<id>/voice_stages.json (voice + hold), word anchors from timings.json.
Frames go to build/<id>/frames/<stage>/NNNN.png (preview: frames_preview/, 25% size, every 3rd
frame). Existing frames are skipped, so an interrupted render resumes. Writes events/<stage>.json
(stage-relative frames of SFX cues) for mix.py.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import bpy  # noqa: E402

from library import core  # noqa: E402
from library.scenes import REGISTRY  # noqa: E402

CONFIG = json.loads((ROOT / "config.json").read_text())


def norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


class Ctx:
    def __init__(self, video_id, stage_id):
        self.d = ROOT / "build" / video_id
        script = json.loads((ROOT / "scripts" / f"{video_id}.json").read_text())
        self.stage = next(s for s in script["stages"] if s["id"] == stage_id)
        self.script = script
        vs = json.loads((self.d / "voice_stages.json").read_text())
        tm = json.loads((self.d / "timings.json").read_text())
        self.fps = CONFIG["video"]["fps"]
        info = next(s for s in vs["stages"] if s["id"] == stage_id)
        self.start_s = info["start"]
        self.f_start = round(info["start"] * self.fps)
        self.n = round(info["end"] * self.fps) - self.f_start
        self.words = [w for w in tm["words"] if w["stage"] == stage_id]

    def at(self, word, nth=0):
        """Stage-relative frame (1-based) where `word` starts being spoken."""
        hits = [w for w in self.words if norm(w["word"]).startswith(norm(word))]
        if len(hits) <= nth:
            raise KeyError(f"word {word!r} not in stage {self.stage['id']}")
        return int(round((hits[nth]["start"] - self.start_s) * self.fps)) + 1

    def sec(self, t):
        return int(round(t * self.fps)) + 1


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("video_id")
    ap.add_argument("stage")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=0)
    ap.add_argument("--still", type=int, default=0)
    ap.add_argument("--samples", type=int, default=CONFIG.get("render", {}).get("samples", 8))
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    ctx = Ctx(a.video_id, a.stage)
    t0 = time.time()
    scene = core.reset_scene()
    W, H = CONFIG["video"]["width"], CONFIG["video"]["height"]
    core.setup_render(scene, W, H, ctx.fps, ctx.n, samples=a.samples, preview=a.preview)
    builder = REGISTRY[ctx.stage["scene"]]
    info = builder(scene, ctx) or {}
    scene.frame_start, scene.frame_end = 1, ctx.n
    print(f"BUILD {a.stage} scene={ctx.stage['scene']} frames={ctx.n} {time.time() - t0:.1f}s", flush=True)

    ev = ctx.d / "events"
    ev.mkdir(exist_ok=True)
    (ev / f"{a.stage}.json").write_text(json.dumps({"frames": ctx.n, "fps": ctx.fps,
                                                    "events": info.get("sfx_events", {})}, indent=2))
    out = ctx.d / ("frames_preview" if a.preview else "frames") / a.stage
    out.mkdir(parents=True, exist_ok=True)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{a.stage}.blend"))
    if a.still:
        frames = [a.still]
    else:
        frames = list(range(a.start, (a.end or ctx.n) + 1, 3 if a.preview else 1))
    times = []
    for f in frames:
        path = out / f"{f:04d}.png"
        if path.exists() and not a.force and not a.still:
            continue
        scene.frame_set(f)
        scene.render.filepath = str(path)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        times.append(time.time() - t)
        print(f"FRAME {a.stage} {f}/{ctx.n} {times[-1]:.1f}s", flush=True)
    if times:
        steady = times[1:] or times
        print(f"RENDER_DONE {a.stage} frames={len(times)} avg={sum(steady) / len(steady):.1f}s", flush=True)
    else:
        print(f"RENDER_DONE {a.stage} frames=0 (all present)", flush=True)


main()

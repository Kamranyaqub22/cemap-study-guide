"""Render every stage with Blender, then join the frames into one picture track.

    .venv/bin/python pipeline/render.py 001-candle-lighthouse [--preview] [--stages hook,storm]
                                         [--budget-min 110] [--assemble-only]
Resumable: frames already on disk are skipped, so it can run in chunks (--budget-min stops cleanly
before a time limit). On Linux without a display it wraps Blender in xvfb-run; on a Mac it uses
/Applications/Blender.app (or $BLENDER). Writes build/<id>/picture[_preview].mp4.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from common import CONFIG, ROOT, build_dir, ffmpeg, load_script, run


def blender_cmd():
    b = os.environ.get("BLENDER")
    if not b:
        mac = Path("/Applications/Blender.app/Contents/MacOS/Blender")
        b = str(mac) if mac.exists() else (shutil.which("blender") or "blender")
    cmd = [b, "-b", "--factory-startup", "--python", str(ROOT / "pipeline" / "build_scene.py"), "--"]
    if platform.system() == "Linux" and not os.environ.get("DISPLAY"):
        cmd = ["xvfb-run", "-a", "-s", "-screen 0 1280x1024x24"] + cmd
    return cmd


def stage_frames(video_id):
    vs = json.loads((build_dir(video_id) / "voice_stages.json").read_text())
    fps = CONFIG["video"]["fps"]
    out = []
    for s in vs["stages"]:
        f0 = round(s["start"] * fps)
        out.append((s["id"], f0, round(s["end"] * fps) - f0))
    return out, fps


def render(video_id, preview=False, stages=None, budget_min=0.0):
    t_start = time.time()
    d = build_dir(video_id)
    log = d / ("render_preview.log" if preview else "render.log")
    for sid, f0, n in stage_frames(video_id)[0]:
        if stages and sid not in stages:
            continue
        out = d / ("frames_preview" if preview else "frames") / sid
        want = range(1, n + 1, 3 if preview else 1)
        missing = [f for f in want if not (out / f"{f:04d}.png").exists()]
        if not missing:
            print(f"  {sid}: complete ({n} frames)")
            continue
        end = 0
        if budget_min:
            left = budget_min * 60 - (time.time() - t_start)
            if left < 120:
                print("  budget used; stopping (re-run to resume)")
                return False
        cmd = blender_cmd() + [video_id, sid] + (["--preview"] if preview else [])
        print(f"  {sid}: rendering {len(missing)} frames ...", flush=True)
        with open(log, "a") as lf:
            p = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in p.stdout:
                if line.startswith(("BUILD", "FRAME", "RENDER_DONE", "Traceback", "Error")) or "Error" in line:
                    lf.write(line)
                    lf.flush()
                if budget_min and time.time() - t_start > budget_min * 60:
                    p.terminate()
                    print("  budget used mid-stage; stopping (re-run to resume)")
                    p.wait()
                    return False
            if p.wait() != 0:
                raise SystemExit(f"Blender failed on stage {sid}; see {log}")
    return True


def assemble(video_id, preview=False):
    d = build_dir(video_id)
    stages, fps = stage_frames(video_id)
    seq = d / ("seq_preview" if preview else "seq")
    shutil.rmtree(seq, ignore_errors=True)
    seq.mkdir()
    g = 0
    for sid, f0, n in stages:
        src = d / ("frames_preview" if preview else "frames") / sid
        last = None
        for f in range(1, n + 1):
            p = src / f"{f:04d}.png"
            if p.exists():
                last = p
            if last is None:
                raise SystemExit(f"missing frames in {src}")
            g += 1
            (seq / f"{g:06d}.png").symlink_to(last)
    out = d / ("picture_preview.mp4" if preview else "picture.mp4")
    vf = "scale=1080:1920:flags=lanczos,format=yuv420p" if preview else "format=yuv420p"
    run([ffmpeg(), "-y", "-v", "error", "-framerate", fps, "-i", seq / "%06d.png", "-vf", vf,
         "-c:v", "libx264", "-preset", "medium" if preview else "slow", "-crf", "23" if preview else "16", out])
    print(f"picture: {g} frames ({g / fps:.2f} s) -> {out}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video_id")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stages", default="")
    ap.add_argument("--budget-min", type=float, default=0.0)
    ap.add_argument("--assemble-only", action="store_true")
    a = ap.parse_args()
    ok = True
    if not a.assemble_only:
        ok = render(a.video_id, a.preview, [s for s in a.stages.split(",") if s], a.budget_min)
    if ok and not a.stages:
        assemble(a.video_id, a.preview)
    sys.exit(0 if ok else 3)

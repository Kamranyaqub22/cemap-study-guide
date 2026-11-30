"""Phase 2 look test: a 5 s slow push-in on the ship near the reef, night or day.

    xvfb-run -a -s "-screen 0 1280x1024x24" blender -b --python library/environments/test_shot.py -- \
        --tod night [--preview] [--frames 150] [--still 75] [--out build/look/night]
--still N renders only frame N (fast look checks). --start/--end N render a frame range (resume, speed tests). --save writes the .blend for inspection.
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bpy  # noqa: E402

from library import core  # noqa: E402
from library.camera_moves.push_in import push_in  # noqa: E402
from library.environments import ocean_night  # noqa: E402
from library.props import reef, sailing_ship  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--tod", default="night", choices=["night", "day"])
ap.add_argument("--frames", type=int, default=150)
ap.add_argument("--preview", action="store_true")
ap.add_argument("--still", type=int, default=0)
ap.add_argument("--start", type=int, default=1, help="resume: first frame to render")
ap.add_argument("--end", type=int, default=0, help="last frame to render (default: --frames)")
ap.add_argument("--save-only", action="store_true", help="write the .blend and exit without rendering")
ap.add_argument("--samples", type=int, default=16)
ap.add_argument("--out", default="")
ap.add_argument("--save", action="store_true")
a = ap.parse_args(argv)

out = Path(a.out or ROOT / "build" / "look" / a.tod)
out.mkdir(parents=True, exist_ok=True)

t_build = time.time()
scene = core.reset_scene()
core.setup_render(scene, frames=a.frames, samples=a.samples, preview=a.preview)
env = ocean_night.build(scene, a.tod, wave_intensity=0.6, frames=a.frames)
ship = sailing_ship.build(scene, location=(3.0, 48, -0.5), heading=-70, bob=1.0)
reef.build(scene, center=(-3.0, 24), count=7, spread=4.5, seed=5, max_height=1.1)
push_in(scene, start=(-1.0, -6.0, 3.2), end=(-0.2, 6.0, 2.5),
        target=((0.5, 40.0, 3.4), (1.0, 40.0, 3.0)), frames=a.frames, lens=(24, 27))
core.add_glare(scene, threshold=0.9 if a.tod == "night" else 1.4, size=8)
print(f"BUILD {time.time() - t_build:.1f}s")
if a.save or a.save_only:
    blend = out / f"test_{a.tod}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend), relative_remap=True)
    bpy.ops.file.make_paths_relative()   # textures resolve from the repo on any machine
    bpy.ops.wm.save_mainfile()
    print(f"SAVED {blend}")
    if a.save_only:
        sys.exit(0)

frames = [a.still] if a.still else list(range(a.start, (a.end or a.frames) + 1, 3 if a.preview else 1))
times = []
for f in frames:
    scene.frame_set(f)
    scene.render.filepath = str(out / f"{f:04d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    times.append(time.time() - t)
    print(f"FRAME {f} {times[-1]:.1f}s", flush=True)
try:  # which GPU backend actually rendered (Metal on a Mac, OpenGL/llvmpipe here)
    import gpu
    print(f"GPU {gpu.platform.backend_type_get()} | {gpu.platform.renderer_get()}")
except Exception as e:  # noqa: BLE001
    print(f"GPU unknown ({e})")
steady = times[1:] or times
print(f"RENDER_DONE frames={len(times)} first={times[0]:.1f}s avg={sum(steady) / len(steady):.1f}s")

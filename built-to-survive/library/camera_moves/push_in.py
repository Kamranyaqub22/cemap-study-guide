"""Camera move: slow push-in with ease-in-out and a little sea-breathing so it is never static.

    push_in(scene, start, end, target, frames, lens=(28, 32), breathe=1.0) -> camera
`start`/`end` are camera positions; `target` is the look-at point (fixed or (from, to)).
Phase 3 turns this into the full camera library (orbit, crane_up, aerial_pull_back, match_to_start).
"""
import bpy
from mathutils import Vector

from library import core


def push_in(scene, start, end, target, frames, lens=(28, 32), breathe=1.0, name="Camera"):
    cam_data = bpy.data.cameras.new(name)
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24
    cam_data.clip_start = 0.1
    cam_data.clip_end = 6000
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    tgt = bpy.data.objects.new(name + "Target", None)
    scene.collection.objects.link(tgt)
    t0, t1 = (target if isinstance(target[0], (tuple, list)) else (target, target))
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    f0, f1 = 1, frames
    core.key(cam, "location", f0, Vector(start))
    core.key(cam, "location", f1, Vector(end))
    core.key(tgt, "location", f0, Vector(t0))
    core.key(tgt, "location", f1, Vector(t1))
    core.key(cam, "data.lens", f0, lens[0])
    core.key(cam, "data.lens", f1, lens[1])
    if breathe:
        core.add_noise(cam, "location", 2, 0.06 * breathe, 45, phase=5)
        core.add_noise(cam, "location", 0, 0.05 * breathe, 60, phase=17)
        core.add_noise(tgt, "location", 2, 0.04 * breathe, 50, phase=29)
    return cam

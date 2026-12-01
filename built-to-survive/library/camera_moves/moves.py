"""Reusable camera moves. Every move is eased in and out, and the camera always breathes a little.

    camera_path(scene, points, frames, f0=1, ...)   # the general move: a smooth path through points
    orbit(scene, center, radius, height, a0, a1, frames, ...)
    crane_up(scene, start, end, target0, target1, frames, ...)
    aerial_pull_back(scene, target, d0, d1, elev0, elev1, azim, frames, ...)
    match_to_start(scene, start_point, end_point, frames, ...)   # last stage ends on the hook's frame 1

A point is a dict: {"pos": (x, y, z), "target": (x, y, z), "lens": 28}. Positions between points
use a Catmull-Rom spline, so multi-point moves stay smooth. Returns (camera, target_empty).
"""
import math

import bpy
from mathutils import Vector

from library import core


def _rig(scene, name="Camera", clip_end=6000):
    cd = bpy.data.cameras.new(name)
    cd.sensor_fit = "VERTICAL"
    cd.sensor_height = 24
    cd.clip_start = 0.05
    cd.clip_end = clip_end
    cam = bpy.data.objects.new(name, cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    tgt = bpy.data.objects.new(name + "Target", None)
    scene.collection.objects.link(tgt)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    return cam, tgt


def _catmull(ps, u):
    """Uniform Catmull-Rom through points ps at parameter u in [0, 1]."""
    ps = [Vector(p) for p in ps]
    if len(ps) == 1:
        return ps[0]
    n = len(ps) - 1
    x = min(max(u, 0.0), 1.0) * n
    i = min(int(x), n - 1)
    t = x - i
    p0 = ps[i - 1] if i > 0 else ps[i] * 2 - ps[i + 1]
    p1, p2 = ps[i], ps[i + 1]
    p3 = ps[i + 2] if i + 2 <= n else ps[i + 1] * 2 - ps[i]
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def camera_path(scene, points, frames, f0=1, curve=core.ease_in_out, breathe=1.0, shake=0.0,
                name="Camera", step=2, cam=None):
    """Move along `points` from frame f0 to f0+frames-1. `shake` adds storm judder (0-1)."""
    if cam is None:
        cam, tgt = _rig(scene, name)
    else:
        cam, tgt = cam
    f1 = f0 + frames - 1
    pos = [p["pos"] for p in points]
    tg = [p["target"] for p in points]
    lens = [p.get("lens", 28) for p in points]
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        u = curve((f - f0) / max(1, f1 - f0))
        cam.location = _catmull(pos, u)
        tgt.location = _catmull(tg, u)
        x = u * (len(lens) - 1)
        i = min(int(x), len(lens) - 2) if len(lens) > 1 else 0
        cam.data.lens = lens[0] if len(lens) == 1 else lens[i] + (lens[i + 1] - lens[i]) * (x - i)
        cam.keyframe_insert("location", frame=f)
        tgt.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    for o in (cam, tgt, cam.data):
        for fc in core.fcurves(o):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    if breathe:
        core.add_noise(cam, "location", 2, 0.05 * breathe, 45, phase=5)
        core.add_noise(cam, "location", 0, 0.04 * breathe, 60, phase=17)
        core.add_noise(tgt, "location", 2, 0.03 * breathe, 50, phase=29)
    if shake:
        for i, ph in ((0, 3), (1, 11), (2, 7)):
            core.add_noise(tgt, "location", i, 0.25 * shake, 3.5, phase=ph)
            core.add_noise(cam, "location", i, 0.12 * shake, 4.0, phase=ph + 40)
    return cam, tgt


def orbit(scene, center, radius, height, a0, a1, frames, target=None, lens=28, f0=1, **kw):
    """Arc around `center` from angle a0 to a1 (degrees, 0 = camera on -Y looking +Y)."""
    c = Vector(center)
    tgt = Vector(target) if target is not None else c
    pts = []
    for i in range(9):
        a = math.radians(a0 + (a1 - a0) * i / 8) - math.pi / 2
        r = radius[0] + (radius[1] - radius[0]) * i / 8 if isinstance(radius, (tuple, list)) else radius
        h = height[0] + (height[1] - height[0]) * i / 8 if isinstance(height, (tuple, list)) else height
        pts.append({"pos": (c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + h), "target": tuple(tgt),
                    "lens": lens[0] + (lens[1] - lens[0]) * i / 8 if isinstance(lens, (tuple, list)) else lens})
    return camera_path(scene, pts, frames, f0=f0, **kw)


def crane_up(scene, start, end, target0, target1, frames, lens=(28, 28), f0=1, **kw):
    """Rise and travel: height leads, so it reads as a crane, not a dolly."""
    s, e = Vector(start), Vector(end)
    mid = s.lerp(e, 0.45)
    mid.z = s.z + (e.z - s.z) * 0.75
    t0, t1 = Vector(target0), Vector(target1)
    pts = [{"pos": tuple(s), "target": tuple(t0), "lens": lens[0]},
           {"pos": tuple(mid), "target": tuple(t0.lerp(t1, 0.6)), "lens": (lens[0] + lens[1]) / 2},
           {"pos": tuple(e), "target": tuple(t1), "lens": lens[1]}]
    return camera_path(scene, pts, frames, f0=f0, **kw)


def aerial_pull_back(scene, target, d0, d1, elev0, elev1, azim, frames, lens=(30, 28), target1=None, f0=1, **kw):
    """Start close on `target`, pull back and up to a wide aerial."""
    t0 = Vector(target)
    t1 = Vector(target1) if target1 is not None else t0
    pts = []
    for i in range(5):
        u = i / 4
        d = d0 + (d1 - d0) * u
        el = math.radians(elev0 + (elev1 - elev0) * u)
        az = math.radians(azim) - math.pi / 2
        t = t0.lerp(t1, u)
        pts.append({"pos": (t.x + d * math.cos(el) * math.cos(az), t.y + d * math.cos(el) * math.sin(az),
                            t.z + d * math.sin(el)), "target": tuple(t), "lens": lens[0] + (lens[1] - lens[0]) * u})
    return camera_path(scene, pts, frames, f0=f0, **kw)


def match_to_start(scene, start_point, end_point, frames, f0=1, **kw):
    """Last stage: glide into exactly the first frame's camera so the video loops.
    Breathing noise is off at the very end, so the final frame is the hook's frame 1."""
    kw.setdefault("breathe", 0.0)
    return camera_path(scene, [start_point, end_point], frames, f0=f0, **kw)

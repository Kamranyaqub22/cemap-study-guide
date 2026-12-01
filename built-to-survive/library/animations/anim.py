"""Reusable animations. Frames are absolute scene frames; durations are in frames.

    rise_from_ground(obj, f0, dur, depth)               # up out of the ground/water, slight overshoot
    fly_in_and_lock(obj, f0, dur, offset, spin)         # from offset to rest, back-out overshoot
    assemble_piece_by_piece(objs, f0, dur, offset_fn)   # staggered fly-in-and-lock, hidden until each starts
    swept_away(objs, f0, push, seed)                    # ballistic tumble out of frame (the physics moment)
    shake(obj, f0, f1, amount)                          # judder for a range of frames
    pulse(target, path, pattern, f0, f1, fps, on, off)  # light characteristics: Fl(1), Fl(2), Oc
    fade_value(node_input, f0, f1, v0, v1)              # any shader input over time
"""
import math
import random

from mathutils import Euler, Vector

from library import core


def rise_from_ground(obj, f0, dur, depth, overshoot=True):
    rest = Vector(obj.location)
    core.animate(obj, "location", f0, f0 + dur, tuple(rest - Vector((0, 0, depth))), tuple(rest),
                 curve=(lambda u: core.back_out(u, 1.1)) if overshoot else core.ease_in_out)


def fly_in_and_lock(obj, f0, dur, offset, spin=(0, 0, 0), overshoot=1.70158):
    rest = Vector(obj.location)
    rot = Euler(obj.rotation_euler)
    core.animate(obj, "location", f0, f0 + dur, tuple(rest + Vector(offset)), tuple(rest),
                 curve=lambda u: core.back_out(u, overshoot))
    if any(spin):
        core.animate(obj, "rotation_euler", f0, f0 + dur, tuple(Vector(rot) + Vector(spin)), tuple(rot),
                     curve=core.ease_out)


def assemble_piece_by_piece(objs, f0, dur, offset_fn, piece_dur=8, spin_fn=None, hide=True):
    """Pieces arrive one after another across `dur` frames; each takes `piece_dur` frames to lock."""
    n = len(objs)
    span = max(0, dur - piece_dur)
    starts = []
    for i, o in enumerate(objs):
        s = f0 + (span * i / max(1, n - 1))
        fly_in_and_lock(o, s, piece_dur, offset_fn(i, o), spin_fn(i, o) if spin_fn else (0, 0, 0))
        if hide:
            core.key_hidden(o, until=int(s))
        starts.append(int(s))
    return starts


def swept_away(objs, f0, push=(14, 4, 6), seed=1, gravity=9.8, fps=30, frames=60, hide_after=True):
    """Each piece gets a velocity along `push` plus scatter and spin, then falls (scripted
    ballistics, deterministic and cheap). Pieces higher up leave a few frames later."""
    rng = random.Random(seed)
    zs = [o.matrix_world.translation.z for o in objs]
    zmin, zmax = min(zs), max(zs) + 1e-3
    for o, z in zip(objs, zs):
        delay = int(6 * (1 - (z - zmin) / (zmax - zmin)))  # the wave hits the base first
        start = f0 + delay
        p0 = Vector(o.location)
        r0 = Vector(o.rotation_euler)
        v = Vector((push[0] * rng.uniform(0.6, 1.3), push[1] * rng.uniform(-1, 1), push[2] * rng.uniform(0.3, 1.2)))
        w = Vector((rng.uniform(-8, 8), rng.uniform(-8, 8), rng.uniform(-6, 6)))
        o.keyframe_insert("location", frame=start)
        o.keyframe_insert("rotation_euler", frame=start)
        for k in range(1, frames + 1):
            t = k / fps
            o.location = p0 + v * t + Vector((0, 0, -0.5 * gravity * t * t))
            o.rotation_euler = tuple(r0 + w * t)
            o.keyframe_insert("location", frame=start + k)
            o.keyframe_insert("rotation_euler", frame=start + k)
        for fc in core.fcurves(o):
            for kp in fc.keyframe_points:
                if kp.co[0] >= start:
                    kp.interpolation = "LINEAR"
        if hide_after:
            core.key_hidden(o, after=start + frames)


def shake(obj, f0, f1, amount=0.05, scale=2.0, blend=6):
    for i, ph in ((0, 1), (1, 7), (2, 13)):
        m = core.add_noise(obj, "location", i, amount, scale, phase=ph)
        m.use_restricted_range = True
        m.frame_start, m.frame_end = f0, f1
        m.blend_in = m.blend_out = blend
    for i, ph in ((0, 21), (1, 33)):
        m = core.add_noise(obj, "rotation_euler", i, amount * 0.25, scale, phase=ph)
        m.use_restricted_range = True
        m.frame_start, m.frame_end = f0, f1
        m.blend_in = m.blend_out = blend


PATTERNS = {
    # (on, off) seconds, repeated. Compressed in time so the difference reads in a few seconds.
    "Fl(1)": [(0.35, 1.65)],
    "Fl(2)": [(0.25, 0.3), (0.25, 1.6)],
    "Oc": [(1.6, 0.35)],
    "F": [(1.0, 0.0)],
}


def pulse(target, path, pattern, f0, f1, fps, on, off, phase=0.0, ramp=2, owner=None):
    """Key a value (light energy, emission strength) to a light characteristic between f0 and f1."""
    seq = PATTERNS[pattern]
    period = sum(a + b for a, b in seq)
    t = -phase % period - period
    keys = []
    while f0 + t * fps <= f1 + period * fps:
        for a, b in seq:
            s = f0 + t * fps
            keys += [(s, off), (s + ramp, on), (s + a * fps - ramp, on), (s + a * fps, off)]
            t += a + b
    for f, v in keys:
        if f0 - 1 <= f <= f1 + 1:
            setattr(target, path, v)
            target.keyframe_insert(path, frame=f)
    o = owner or target
    ad = getattr(o, "animation_data", None)
    if ad and ad.action:
        for fc in core._fcurves(ad.action):
            if fc.data_path.endswith(path):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def fade_value(sock, f0, f1, v0, v1, curve=core.ease_in_out, owner=None):
    """Animate a node socket's default_value (owner = the node tree or material for the fcurves)."""
    core.animate(sock, "default_value", f0, f1, v0, v1, curve=curve, step=2, owner=owner)

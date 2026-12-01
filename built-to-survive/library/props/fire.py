"""Prop: stylised flames (bonfire, burning roof, lantern flame), plus flickering light and embers.

    flames(scene, location, size=1.0, f_on=1, grow=24, count=7, seed=1, light=True, embers=12,
           color="#ffb347", light_energy=1500, fps=30) -> root empty
`f_on` is the frame the fire catches; it grows over `grow` frames (catch_fire). Before that it is
hidden. Flames are teardrop meshes with a scrolling-noise alpha, so they lick upwards.
"""
import math
import random

import bpy

from library import core
from library.core import _n, hex_rgba


def flame_material(name="Flame", color="#ffb347", strength=14.0):
    mat = core.new_material(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord", (-1200, 0))
    # scroll noise upwards over time: vector = object coords - (0, 0, t)
    mp = _n(nt, "ShaderNodeMapping", (-1000, 0))
    L(tc.outputs["Object"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = (1.6, 1.6, 0.9)
    mp.inputs["Location"].keyframe_insert("default_value", frame=1)
    mp.inputs["Location"].default_value = (0, 0, -12)
    mp.inputs["Location"].keyframe_insert("default_value", frame=301)
    for fc in core._fcurves(nt.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"
    noise = _n(nt, "ShaderNodeTexNoise", (-800, 0))
    noise.inputs["Scale"].default_value = 2.2
    noise.inputs["Detail"].default_value = 4
    noise.inputs["Roughness"].default_value = 0.55
    L(mp.outputs["Vector"], noise.inputs["Vector"])
    # fade towards the tip and edge-on
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-1000, -300))
    L(tc.outputs["Generated"], sep.inputs[0])
    tip = _n(nt, "ShaderNodeMapRange", (-800, -300))
    tip.inputs["From Min"].default_value = 1.0
    tip.inputs["From Max"].default_value = 0.2
    L(sep.outputs["Z"], tip.inputs["Value"])
    lw = _n(nt, "ShaderNodeLayerWeight", (-800, -550))
    lw.inputs["Blend"].default_value = 0.45
    edge = _n(nt, "ShaderNodeMath", (-600, -550), operation="SUBTRACT", use_clamp=True)
    edge.inputs[0].default_value = 1.0
    L(lw.outputs["Facing"], edge.inputs[1])
    m1 = _n(nt, "ShaderNodeMath", (-600, -200), operation="MULTIPLY")
    L(noise.outputs["Fac"], m1.inputs[0])
    L(tip.outputs[0], m1.inputs[1])
    m2 = _n(nt, "ShaderNodeMath", (-450, -300), operation="MULTIPLY")
    L(m1.outputs[0], m2.inputs[0])
    L(edge.outputs[0], m2.inputs[1])
    alpha = _n(nt, "ShaderNodeMapRange", (-300, -300))
    alpha.inputs["From Min"].default_value = 0.16
    alpha.inputs["From Max"].default_value = 0.42
    L(m2.outputs[0], alpha.inputs["Value"])
    # colour: hot yellow core -> accent orange -> deep red at the tips
    ramp = _n(nt, "ShaderNodeValToRGB", (-300, 100))
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, hex_rgba("#b8300c")
    el[1].position, el[1].color = 0.55, hex_rgba(color)
    e = el.new(0.93)
    e.color = hex_rgba("#ffe1a0")
    L(alpha.outputs[0], ramp.inputs["Fac"])
    em = _n(nt, "ShaderNodeEmission", (-50, 100))
    em.inputs["Strength"].default_value = strength
    L(ramp.outputs["Color"], em.inputs["Color"])
    tr = _n(nt, "ShaderNodeBsdfTransparent", (-50, -100))
    mix = _n(nt, "ShaderNodeMixShader", (150, 0))
    L(alpha.outputs[0], mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    out = _n(nt, "ShaderNodeOutputMaterial", (350, 0))
    L(mix.outputs[0], out.inputs["Surface"])
    mat["strength_node"] = em.name
    return mat


def _teardrop(name, r, h):
    prof = []
    for i in range(13):
        t = i / 12
        rr = r * (math.sin(math.pi * min(1, t * 1.25)) ** 0.7) * (1 - t) ** 0.5
        prof.append((max(rr, 0.001), t * h))
    return core.lathe(name, prof, segments=14, cap_bottom=False, cap_top=False)


def flames(scene, location, size=1.0, f_on=1, grow=24, count=7, seed=1, light=True, embers=12,
           color="#ffb347", light_energy=1500, fps=30, frames=400, light_radius=0.3, strength=14.0):
    rng = random.Random(seed)
    root = core.empty("Fire", location)
    mat = flame_material(f"Flame{seed}", color, strength)
    for i in range(count):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0, 0.35) * size if i else 0
        h = size * (rng.uniform(1.1, 1.8) if i == 0 else rng.uniform(0.6, 1.3))
        f = _teardrop(f"Flame{seed}_{i}", size * rng.uniform(0.28, 0.42), h)
        f.parent = root
        f.location = (d * math.cos(a), d * math.sin(a), 0)
        f.rotation_euler = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0, math.tau))
        f.data.materials.append(mat)
        f.visible_shadow = False
        # flicker: scale noise
        for ax, ph in ((2, 3 + i * 7), (0, 11 + i * 5)):
            core.add_noise(f, "scale", ax, 0.18 if ax == 2 else 0.08, 4 + rng.uniform(0, 3), phase=ph, offset=0)
        for fc in core.fcurves(f):
            pass
    # catch fire: the whole fire scales up from nothing with a slight overshoot
    root.scale = (0.001,) * 3
    root.keyframe_insert("scale", frame=1)
    core.animate(root, "scale", f_on, f_on + grow, (0.05, 0.05, 0.05), (1.0, 1.0, 1.0),
                 curve=lambda u: core.back_out(u, 0.8))
    core.key_hidden(root, until=f_on)
    for c in root.children:
        core.key_hidden(c, until=f_on)
    lamp = None
    if light:
        ld = bpy.data.lights.new(f"FireLight{seed}", "POINT")
        ld.color = hex_rgba("#ff9a4a")[:3]
        ld.shadow_soft_size = light_radius
        lamp = bpy.data.objects.new(ld.name, ld)
        scene.collection.objects.link(lamp)
        lamp.location = (location[0], location[1], location[2] + size * 0.9)
        ld.energy = 0
        ld.keyframe_insert("energy", frame=f_on)
        core.animate(ld, "energy", f_on, f_on + grow, 0.0, light_energy, curve=core.ease_out)
        m = ld.animation_data.action
        fc = next(f for f in core._fcurves(m) if f.data_path == "energy")
        nm = fc.modifiers.new("NOISE")
        nm.strength = light_energy * 0.35
        nm.scale = 3
        nm.use_restricted_range = True
        nm.frame_start = f_on + grow
        nm.frame_end = 100000
        nm.blend_in = 6
    if embers:
        emat = core.flat_material(f"Ember{seed}", hex_rgba("#ffcf80"), emission=hex_rgba("#ffb347"),
                                  emission_strength=30, fog=False)
        for i in range(embers):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.018 * size)
            e = bpy.context.object
            e.name = f"Ember{seed}_{i}"
            e.data.materials.append(emat)
            e.visible_shadow = False
            e.parent = root
            life = int(rng.uniform(0.9, 1.6) * fps)
            start = f_on + int(rng.uniform(0, life))
            x0, y0 = rng.uniform(-0.3, 0.3) * size, rng.uniform(-0.3, 0.3) * size
            dx, dy = rng.uniform(-0.5, 0.5) * size, rng.uniform(-0.5, 0.5) * size
            f = start
            while f < f_on + frames:
                e.location = (x0, y0, 0.3 * size)
                e.keyframe_insert("location", frame=f)
                e.location = (x0 + dx, y0 + dy, size * rng.uniform(2.2, 3.4))
                e.keyframe_insert("location", frame=f + life - 1)
                f += life
            for fc in core.fcurves(e):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
            core.key_hidden(e, until=f_on + 6)
    return {"root": root, "light": lamp, "material": mat}

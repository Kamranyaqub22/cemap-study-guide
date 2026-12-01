"""Prop: a jagged rocky reef just breaking the sea surface, with churning foam around each rock.

    build(scene, center=(0, 0), count=6, spread=6.0, seed=3, max_height=1.4) -> list of rock objects
Rocks are displaced icospheres with the dark_rock_02 texture and a darker wet band at the waterline.
"""
import math
import random

import bpy

from library import core
from library.core import _n, hex_rgba


def rock_material(name="ReefRock"):
    mat = core.pbr_material(name, "dark_rock_02", scale=0.45, tint=hex_rgba("#8d8f8c"),
                            normal_strength=1.4, fog=True)
    nt = mat.node_tree
    bsdf = nt.nodes[mat["bsdf"]]
    # wet band: darker and glossier near the water line (z < 0.5 m)
    geo = _n(nt, "ShaderNodeNewGeometry", (-900, 650))
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-700, 650))
    wet = _n(nt, "ShaderNodeMapRange", (-500, 650))
    wet.inputs["From Min"].default_value = 0.7
    wet.inputs["From Max"].default_value = 0.0
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], wet.inputs["Value"])
    base_link = bsdf.inputs["Base Color"].links[0]
    src = base_link.from_socket
    darken = _n(nt, "ShaderNodeMix", (-300, 500), data_type="RGBA", blend_type="MULTIPLY")
    darken.inputs[7].default_value = (0.35, 0.36, 0.38, 1)
    nt.links.new(wet.outputs[0], darken.inputs["Factor"])
    nt.links.new(src, darken.inputs[6])
    nt.links.new(darken.outputs[2], bsdf.inputs["Base Color"])
    rough_src = bsdf.inputs["Roughness"].links[0].from_socket
    rmix = _n(nt, "ShaderNodeMix", (-300, 200))
    rmix.inputs["B"].default_value = 0.2
    nt.links.new(wet.outputs[0], rmix.inputs["Factor"])
    nt.links.new(rough_src, rmix.inputs["A"])
    nt.links.new(rmix.outputs[0], bsdf.inputs["Roughness"])
    return mat


def foam_ring_material(color="#dfe8f0"):
    """Animated foam patch: radial falloff x moving noise, alpha-dithered on the water."""
    mat = core.new_material("ReefFoam")
    mat.surface_render_method = "DITHERED"
    nt = mat.node_tree
    L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord", (-1100, 0))
    grad = _n(nt, "ShaderNodeTexGradient", (-800, 200), gradient_type="SPHERICAL")
    noise = _n(nt, "ShaderNodeTexNoise", (-800, -100), noise_dimensions="4D")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 8
    noise.inputs["Roughness"].default_value = 0.65
    # W drives the churn over time
    noise.inputs["W"].default_value = 0.0
    noise.inputs["W"].keyframe_insert("default_value", frame=1)
    noise.inputs["W"].default_value = 2.5
    noise.inputs["W"].keyframe_insert("default_value", frame=150)
    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        for fc in core._fcurves(mat.node_tree.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.extrapolation = "LINEAR"
    centred = _n(nt, "ShaderNodeMapping", (-950, 200))
    centred.inputs["Location"].default_value = (-1, -1, 0)
    centred.inputs["Scale"].default_value = (2, 2, 1)
    L(tc.outputs["Generated"], centred.inputs["Vector"])
    L(centred.outputs["Vector"], grad.inputs["Vector"])
    L(tc.outputs["Object"], noise.inputs["Vector"])
    mul = _n(nt, "ShaderNodeMath", (-550, 100), operation="MULTIPLY")
    L(grad.outputs["Fac"], mul.inputs[0])
    nr = _n(nt, "ShaderNodeMapRange", (-550, -100))
    nr.inputs["From Min"].default_value = 0.45
    nr.inputs["From Max"].default_value = 0.62
    L(noise.outputs["Fac"], nr.inputs["Value"])
    L(nr.outputs[0], mul.inputs[1])
    ramp = _n(nt, "ShaderNodeMapRange", (-350, 100))
    ramp.inputs["From Min"].default_value = 0.05
    ramp.inputs["From Max"].default_value = 0.22
    L(mul.outputs[0], ramp.inputs["Value"])
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", (-150, -100))
    bsdf.inputs["Base Color"].default_value = hex_rgba(color)
    bsdf.inputs["Roughness"].default_value = 0.8
    tr = _n(nt, "ShaderNodeBsdfTransparent", (-150, 150))
    mix = _n(nt, "ShaderNodeMixShader", (100, 0))
    L(ramp.outputs[0], mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(bsdf.outputs[0], mix.inputs[2])
    core.finish_with_fog(mat, mix.outputs[0], (300, 0))
    return mat


def _rock(name, loc, radius, height, rng, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = (radius * rng.uniform(0.8, 1.2), radius * rng.uniform(0.7, 1.1), height)
    o.rotation_euler = (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, math.tau))
    for kind, scale, strength in (("CLOUDS", 0.55, 0.45), ("VORONOI", 0.35, 0.35)):
        tex = bpy.data.textures.new(f"{name}_{kind}", kind)
        if kind == "CLOUDS":
            tex.noise_scale = scale
            tex.noise_depth = 3
        else:
            tex.noise_scale = scale
            tex.distance_metric = "DISTANCE"
        d = o.modifiers.new(kind, "DISPLACE")
        d.texture = tex
        d.strength = strength
        d.texture_coords = "GLOBAL"
        d.mid_level = 0.5
    o.modifiers.new("Decimate", "DECIMATE").ratio = 0.55   # faceted, game-like breakup
    o.data.materials.append(mat)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
    return o


def build(scene, center=(0, 0), count=6, spread=6.0, seed=3, max_height=1.4, foam=True):
    rng = random.Random(seed)
    mat = rock_material()
    fmat = foam_ring_material() if foam else None
    rocks = []
    for i in range(count):
        a = rng.uniform(0, math.tau)
        r = spread * math.sqrt(rng.uniform(0.05, 1.0))
        x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        big = i < 2
        radius = rng.uniform(1.4, 2.4) if big else rng.uniform(0.7, 1.5)
        height = (max_height if big else rng.uniform(0.4, 0.9) * max_height) + 0.6
        rock = _rock(f"Rock{i}", (x, y, -0.6), radius, height, rng, mat)
        rocks.append(rock)
        if foam:
            bpy.ops.mesh.primitive_plane_add(size=radius * 4.2, location=(x, y, 0.35))
            f = bpy.context.object
            f.name = f"RockFoam{i}"
            f.data.materials.append(fmat)
            f.visible_shadow = False
    return rocks


def eddystone_rock(scene, center=(0, 0), seed=11, foam=True):
    """The lighthouse rock: one broad main rock whose crown sits just above the waves (z ~ 0.9),
    with a few jagged outliers. The tower's foot goes at (center, 0.6)."""
    rng = random.Random(seed)
    mat = rock_material("EddystoneRock")
    fmat = foam_ring_material() if foam else None
    cx, cy = center
    rocks = [_rock("Eddystone", (cx, cy, -0.9), 5.2, 1.8, rng, mat)]
    for i in range(6):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(5.5, 10.0)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        rad = rng.uniform(0.8, 1.8)
        rocks.append(_rock(f"EdOut{i}", (x, y, -0.7), rad, rng.uniform(0.9, 1.6), rng, mat))
    if foam:
        for i, rk in enumerate(rocks):
            s = 5.2 * 4.0 if i == 0 else 6.0
            bpy.ops.mesh.primitive_plane_add(size=s, location=(rk.location.x, rk.location.y, 0.3))
            f = bpy.context.object
            f.name = f"EdFoam{i}"
            f.data.materials.append(fmat)
            f.visible_shadow = False
    return rocks

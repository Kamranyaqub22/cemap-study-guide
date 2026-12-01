"""Prop: a stylised oak whose trunk can morph into another lathe outline (the cutaway beat).

    oak(scene, location, height=9, morph_to=fn(z)->r, morph_height=H) -> {"trunk", "branches", "canopy",
                                                                          "trunk_mat", "canopy_mat"}
The trunk is a lathe with a flared root base. If `morph_to` is given, the trunk gets a shape key
"Morph" whose rings follow that profile instead (same vertex count), so key "Morph" 0 -> 1.
Materials expose an "alpha" value node so the tree can turn into a see-through ghost.
"""
import math
import random

import bpy
from mathutils import Vector

from library import core
from library.core import _n, hex_rgba

RINGS = 28


def ghost_material(name, color, rough=0.7, tex=None, edge="#ffb347"):
    """Opaque at alpha=1; at alpha~0.15 it becomes a glassy x-ray with glowing accent edges."""
    if tex:
        mat = core.pbr_material(name, tex, scale=0.6, tint=color, fog=False)
        nt = mat.node_tree
        bsdf = nt.nodes[mat["bsdf"]]
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    else:
        mat = core.new_material(name)
        nt = mat.node_tree
        bsdf = _n(nt, "ShaderNodeBsdfPrincipled", (-200, 0))
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        out = _n(nt, "ShaderNodeOutputMaterial", (600, 0))
    mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = True
    L = nt.links.new
    if tex:
        # "stone" 0 -> 1 turns bark into pale granite with course lines (the oak becomes the tower)
        stone = _n(nt, "ShaderNodeValue", (-900, 700))
        stone.name = "stone"
        stone.outputs[0].default_value = 0.0
        src = bsdf.inputs["Base Color"].links[0].from_socket
        geo = _n(nt, "ShaderNodeNewGeometry", (-1100, 900))
        sep = _n(nt, "ShaderNodeSeparateXYZ", (-950, 900))
        L(geo.outputs["Position"], sep.inputs[0])
        sc = _n(nt, "ShaderNodeMath", (-800, 900), operation="MULTIPLY")
        sc.inputs[1].default_value = 2.2
        L(sep.outputs["Z"], sc.inputs[0])
        fr = _n(nt, "ShaderNodeMath", (-650, 900), operation="FRACT")
        L(sc.outputs[0], fr.inputs[0])
        ln = _n(nt, "ShaderNodeMath", (-500, 900), operation="LESS_THAN")
        ln.inputs[1].default_value = 0.07
        L(fr.outputs[0], ln.inputs[0])
        gcol = _n(nt, "ShaderNodeMix", (-350, 900), data_type="RGBA")
        gcol.inputs[6].default_value = hex_rgba("#bdb8ae")
        gcol.inputs[7].default_value = hex_rgba("#6e6a63")
        L(ln.outputs[0], gcol.inputs["Factor"])
        mixc = _n(nt, "ShaderNodeMix", (-150, 700), data_type="RGBA")
        L(stone.outputs[0], mixc.inputs["Factor"])
        L(src, mixc.inputs[6])
        L(gcol.outputs[2], mixc.inputs[7])
        L(mixc.outputs[2], bsdf.inputs["Base Color"])
    alpha = _n(nt, "ShaderNodeValue", (-200, -400))
    alpha.name = "alpha"
    alpha.outputs[0].default_value = 1.0
    lw = _n(nt, "ShaderNodeLayerWeight", (-200, -600))
    lw.inputs["Blend"].default_value = 0.25
    em = _n(nt, "ShaderNodeEmission", (100, -500))
    em.inputs["Color"].default_value = hex_rgba(edge)
    inv = _n(nt, "ShaderNodeMath", (-50, -400), operation="SUBTRACT", use_clamp=True)
    inv.inputs[0].default_value = 1.0
    L(alpha.outputs[0], inv.inputs[1])
    es = _n(nt, "ShaderNodeMath", (100, -650), operation="MULTIPLY")
    L(lw.outputs["Fresnel"], es.inputs[0])
    es2 = _n(nt, "ShaderNodeMath", (250, -650), operation="MULTIPLY")
    L(es.outputs[0], es2.inputs[0])
    L(inv.outputs[0], es2.inputs[1])
    es.inputs[1].default_value = 1.2
    L(es2.outputs[0], em.inputs["Strength"])
    tr = _n(nt, "ShaderNodeBsdfTransparent", (100, -250))
    mix = _n(nt, "ShaderNodeMixShader", (300, -100))
    L(alpha.outputs[0], mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(bsdf.outputs[0], mix.inputs[2])
    add = _n(nt, "ShaderNodeAddShader", (450, -200))
    L(mix.outputs[0], add.inputs[0])
    L(em.outputs[0], add.inputs[1])
    L(add.outputs[0], out.inputs["Surface"])
    mat["alpha_node"] = alpha.name
    return mat


def _trunk_profile(z, h, r):
    u = z / h
    flare = 1.0 + 1.3 * math.exp(-u * 9)          # roots spread at the base
    return r * flare * (1 - 0.35 * u)


def oak(scene, location, height=9.0, trunk_h=5.0, trunk_r=0.55, morph_to=None, morph_height=None, seed=4):
    rng = random.Random(seed)
    root = core.empty("Oak", location)
    bark = ghost_material("Bark", hex_rgba("#8a6c55"), tex="medieval_wood")
    prof = [(_trunk_profile(trunk_h * i / (RINGS - 1), trunk_h, trunk_r), trunk_h * i / (RINGS - 1)) for i in range(RINGS)]
    trunk = core.lathe("Trunk", prof, segments=32)
    trunk.parent = root
    trunk.data.materials.append(bark)
    if morph_to:
        trunk.shape_key_add(name="Basis")
        sk = trunk.shape_key_add(name="Morph")
        mh = morph_height or trunk_h
        for v, kv in zip(trunk.data.vertices, sk.data):
            z = v.co.z
            r_old = math.hypot(v.co.x, v.co.y)
            nz = z / trunk_h * mh
            r_new = morph_to(nz)
            if r_old > 1e-4:
                kv.co = Vector((v.co.x / r_old * r_new, v.co.y / r_old * r_new, nz))
            else:
                kv.co = Vector((0, 0, nz))
    branches = []
    for k in range(6):
        a = k * math.tau / 6 + rng.uniform(-0.3, 0.3)
        z0 = trunk_h * rng.uniform(0.7, 0.95)
        L = rng.uniform(2.0, 3.2)
        up = rng.uniform(0.5, 0.9)
        p0 = Vector((0, 0, z0))
        p1 = p0 + Vector((math.cos(a) * L, math.sin(a) * L, L * up))
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.22, radius2=0.07, depth=(p1 - p0).length)
        b = bpy.context.object
        b.name = f"Branch{k}"
        d = (p1 - p0).normalized()
        b.location = (p0 + p1) / 2
        b.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        b.data.materials.append(bark)
        b.parent = root
        branches.append(b)
    leaf = ghost_material("Leaves", hex_rgba("#5f7d3a"), rough=0.8, edge="#ffb347")
    canopy = []
    for k in range(14):
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.5, 3.2)
        c = Vector((math.cos(a) * rr, math.sin(a) * rr, trunk_h + 1.6 + rng.uniform(-0.6, 2.4)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rng.uniform(1.4, 2.2), location=c)
        cl = bpy.context.object
        cl.name = f"Leaf{k}"
        tex = bpy.data.textures.new(f"LeafNoise{k}", "CLOUDS")
        tex.noise_scale = 0.7
        dm = cl.modifiers.new("D", "DISPLACE")
        dm.texture = tex
        dm.strength = 0.6
        dm.texture_coords = "GLOBAL"
        cl.modifiers.new("Dec", "DECIMATE").ratio = 0.4
        cl.data.materials.append(leaf)
        cl.parent = root
        canopy.append(cl)
    return {"root": root, "trunk": trunk, "branches": branches, "canopy": canopy, "trunk_mat": bark,
            "canopy_mat": leaf}


def wind_streaks(scene, center, radius, z_levels, f0, frames, color="#ffffff", count_per_level=2):
    """Curved streaks that flow around a shape: 'storms bend around it'."""
    mat = core.glow_material("WindStreak", hex_rgba(color), strength=2.0)
    objs = []
    for li, z in enumerate(z_levels):
        for k in range(count_per_level):
            cd = bpy.data.curves.new(f"Wind{li}_{k}", "CURVE")
            cd.dimensions = "3D"
            cd.bevel_depth = 0.035
            cd.bevel_resolution = 2
            sp = cd.splines.new("BEZIER")
            n = 7
            sp.bezier_points.add(n - 1)
            side = 1 if k % 2 == 0 else -1
            for i, bp in enumerate(sp.bezier_points):
                t = i / (n - 1)
                x = -9 + 18 * t
                r = radius(z) + 0.5 + 0.25 * li
                y = side * (r * math.exp(-(x / (r * 1.6)) ** 2) + 0.3)
                bp.co = (center[0] + x, center[1] + y, center[2] + z)
                bp.handle_left_type = bp.handle_right_type = "AUTO"
            o = bpy.data.objects.new(cd.name, cd)
            scene.collection.objects.link(o)
            o.data.materials.append(mat)
            o.visible_shadow = False
            s = f0 + li * 4 + k * 6
            cd.bevel_factor_start = 0.0
            cd.bevel_factor_end = 0.0
            cd.keyframe_insert("bevel_factor_end", frame=s)
            cd.keyframe_insert("bevel_factor_start", frame=s + 8)
            cd.bevel_factor_end = 1.0
            cd.keyframe_insert("bevel_factor_end", frame=s + 26)
            cd.bevel_factor_start = 1.0
            cd.keyframe_insert("bevel_factor_start", frame=s + 34)
            objs.append(o)
    return objs

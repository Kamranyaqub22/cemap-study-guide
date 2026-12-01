"""Reusable environment piece: land meeting the sea (cliffs, headlands), to sit on top of ocean_night.

    land(scene, shore, x_range, y_range, height=18, res=(160, 160), cliff_width=6, seed=1, name="Land")
`shore(x)` gives the y of the cliff edge at each x; land is on the +Y side of it (away from a camera
looking +Y from the sea, flip with `land_side=-1`). Grass on the flat tops, rock on the slopes.

    bonfire(scene, location, f_on, size=1.0) -> fire handles (logs + stone ring + flames)
"""
import math

import bpy
from mathutils import Vector, noise

from library import core
from library.core import _n, hex_rgba
from library.props import fire


def land_material(name="Land"):
    grass = core.pbr_material(name + "Grass", "aerial_grass_rock", scale=0.08, tint=hex_rgba("#b9c49a"))
    nt = grass.node_tree
    rock = core.pbr_material(name + "RockTmp", "cliff_side", scale=0.12, tint=hex_rgba("#a8a294"))
    # copy the rock image nodes into the grass tree and blend by slope
    rock_imgs = [n for n in rock.node_tree.nodes if n.type == "TEX_IMAGE"]
    bsdf = nt.nodes[grass["bsdf"]]
    mp = next(n for n in nt.nodes if n.type == "MAPPING")
    mp2 = _n(nt, "ShaderNodeMapping", (-1100, -700))
    mp2.inputs["Scale"].default_value = (0.12,) * 3
    nt.links.new(mp.inputs["Vector"].links[0].from_socket, mp2.inputs["Vector"])
    imgs = {}
    for i, src in enumerate(rock_imgs):
        n = _n(nt, "ShaderNodeTexImage", (-800, -700 - 250 * i))
        n.image = src.image
        n.projection = "BOX"
        n.projection_blend = 0.3
        nt.links.new(mp2.outputs["Vector"], n.inputs["Vector"])
        for k in ("diff", "rough", "nor_gl"):
            if f"_{k}_" in src.image.name:
                imgs[k] = n
    bpy.data.materials.remove(rock)
    geo = _n(nt, "ShaderNodeNewGeometry", (-900, 700))
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-700, 700))
    nt.links.new(geo.outputs["Normal"], sep.inputs[0])
    nz = _n(nt, "ShaderNodeTexNoise", (-900, 900))
    nz.inputs["Scale"].default_value = 0.15
    add = _n(nt, "ShaderNodeMath", (-550, 800), operation="ADD")
    nt.links.new(sep.outputs["Z"], add.inputs[0])
    sub = _n(nt, "ShaderNodeMath", (-700, 900), operation="MULTIPLY")
    sub.inputs[1].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], sub.inputs[0])
    nt.links.new(sub.outputs[0], add.inputs[1])
    slope = _n(nt, "ShaderNodeMapRange", (-400, 800))   # 1 = grass (flat), 0 = rock (steep)
    slope.inputs["From Min"].default_value = 0.82
    slope.inputs["From Max"].default_value = 0.95
    nt.links.new(add.outputs[0], slope.inputs["Value"])
    # base colour
    col_link = bsdf.inputs["Base Color"].links[0].from_socket
    cm = _n(nt, "ShaderNodeMix", (-200, 600), data_type="RGBA")
    rt = _n(nt, "ShaderNodeMix", (-450, -700), data_type="RGBA", blend_type="MULTIPLY")
    rt.inputs["Factor"].default_value = 1.0
    rt.inputs[7].default_value = hex_rgba("#a8a294")
    nt.links.new(imgs["diff"].outputs["Color"], rt.inputs[6])
    nt.links.new(slope.outputs[0], cm.inputs["Factor"])
    nt.links.new(rt.outputs[2], cm.inputs[6])
    nt.links.new(col_link, cm.inputs[7])
    nt.links.new(cm.outputs[2], bsdf.inputs["Base Color"])
    imgs["rough"].image.colorspace_settings.name = "Non-Color"
    imgs["nor_gl"].image.colorspace_settings.name = "Non-Color"
    rl = bsdf.inputs["Roughness"].links[0].from_socket
    rm = _n(nt, "ShaderNodeMix", (-200, 300))
    nt.links.new(slope.outputs[0], rm.inputs["Factor"])
    nt.links.new(imgs["rough"].outputs["Color"], rm.inputs["A"])
    nt.links.new(rl, rm.inputs["B"])
    nt.links.new(rm.outputs[0], bsdf.inputs["Roughness"])
    nl = bsdf.inputs["Normal"].links[0].from_node
    nm2 = _n(nt, "ShaderNodeNormalMap", (-450, -950))
    nm2.inputs["Strength"].default_value = 1.3
    nt.links.new(imgs["nor_gl"].outputs["Color"], nm2.inputs["Color"])
    nmix = _n(nt, "ShaderNodeMix", (-200, 0), data_type="VECTOR")
    nt.links.new(slope.outputs[0], nmix.inputs["Factor"])
    nt.links.new(nm2.outputs["Normal"], nmix.inputs[4])
    nt.links.new(nl.outputs["Normal"], nmix.inputs[5])
    nt.links.new(nmix.outputs[1], bsdf.inputs["Normal"])
    return grass


def land(scene, shore, x_range, y_range, height=18.0, res=(160, 160), cliff_width=6.0, seed=1, name="Land",
         land_side=1, hill=6.0, mat=None):
    x0, x1 = x_range
    y0, y1 = y_range
    nx, ny = res
    verts, faces = [], []
    off = Vector((seed * 13.1, seed * 7.7, 0))
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            d = (y - shore(x)) * land_side          # metres inland (negative = out to sea)
            d += 3.0 * noise.noise(Vector((x * 0.05, y * 0.05, 0)) + off)
            rise = core.ease_in_out(d / cliff_width) if d > 0 else 0.0
            z = -5.0 + (height + 5.0) * rise
            if d > cliff_width:
                z += hill * (0.5 + 0.5 * noise.noise(Vector((x * 0.012, y * 0.012, 1.0)) + off)) * min(1, (d - cliff_width) / 30)
            z += 1.6 * noise.noise(Vector((x * 0.11, y * 0.11, 2.0)) + off) * (0.3 + rise)
            z += 0.35 * noise.noise(Vector((x * 0.5, y * 0.5, 3.0)) + off)
            verts.append((x, y, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    o.data.materials.append(mat or land_material(name))
    return o


def ground_z(obj, x, y):
    """Height of the land surface at (x, y) (ray cast straight down)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ok, loc, *_ = obj.evaluated_get(dg).ray_cast(Vector((x, y, 500)) - obj.location, Vector((0, 0, -1)))
    return loc.z + obj.location.z if ok else 0.0


def bonfire(scene, location, f_on, size=1.0, fps=30, frames=400, light_energy=2500):
    wood = core.pbr_material("BonfireLog", "medieval_wood", scale=1.2, tint=hex_rgba("#6b4a33"))
    stone = core.pbr_material("BonfireStone", "dark_rock_02", scale=0.8, tint=hex_rgba("#8a8780"))
    x, y, z = location
    for k in range(7):
        a = k * math.tau / 7
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.11 * size, depth=1.3 * size)
        lg = bpy.context.object
        lg.name = f"Log{k}"
        lg.location = (x + 0.28 * size * math.cos(a), y + 0.28 * size * math.sin(a), z + 0.38 * size)
        lg.rotation_euler = (0, math.radians(58), a)
        lg.data.materials.append(wood)
    for k in range(11):
        a = k * math.tau / 11
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.2 * size)
        st = bpy.context.object
        st.name = f"FireStone{k}"
        st.location = (x + 0.95 * size * math.cos(a), y + 0.95 * size * math.sin(a), z + 0.05)
        st.scale = (1.2, 0.9, 0.7)
        st.data.materials.append(stone)
    return fire.flames(scene, (x, y, z + 0.15 * size), size=size * 1.3, f_on=f_on, grow=18, count=8, seed=3,
                       light_energy=light_energy, fps=fps, frames=frames, embers=16)

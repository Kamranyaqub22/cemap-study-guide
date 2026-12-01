"""Props: the lighthouse family, built from code so every piece can be animated.

    winstanley_tower(scene, base)       -> {"root", "pieces"}  octagonal plank tower, pieces in build order
    rudyerd_tower(scene, base)          -> {"root", "roof_top"} tall 16-stave conical wooden tower
    smeaton_profile(z, H, rb, rt)       -> radius of the oak-tree curve at height z
    smeaton_tower(scene, base, courses, dovetail_from, merge) -> {"root", "courses": [[block, ...], ...]}
    lantern_room(scene, base, radius)   -> {"root", "glass", "center"}
    fresnel_lens(scene, center, R)      -> {"root", "rings", "material"}
    beam(scene, origin, heading, ...)   -> beam object (a soft glowing cone)
    coastal_lighthouse(scene, location, height, stripe) -> {"root", "lamp", "beams": [obj, obj]}
Units are metres. `base` is the (x, y, z) of the tower's foot.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from library import core
from library.core import _n, hex_rgba

_MATS = {}


def mats():
    if not _MATS:
        _MATS["wood"] = core.pbr_material("TowerWood", "medieval_wood", scale=0.6, tint=hex_rgba("#c9a27a"))
        _MATS["planks"] = core.pbr_material("TowerPlanks", "brown_planks_04", scale=0.5, tint=hex_rgba("#d9b48c"))
        _MATS["granite"] = core.pbr_material("Granite", "granite_wall", scale=0.35, tint=hex_rgba("#c9c9c6"),
                                             normal_strength=0.8, saturation=0.12)
        _MATS["iron"] = core.flat_material("Iron", hex_rgba("#1d2124"), roughness=0.45)
        _MATS["lead"] = core.flat_material("LeadRoof", hex_rgba("#3a4a48"), roughness=0.5)
        _MATS["white"] = core.flat_material("WhitePaint", hex_rgba("#e9e6df"), roughness=0.55)
        _MATS["red"] = core.flat_material("RedPaint", hex_rgba("#9c2a22"), roughness=0.5)
        _MATS["window"] = core.flat_material("LitWindow", hex_rgba("#ffcf8a"), emission=hex_rgba("#ffb347"),
                                             emission_strength=0.0)
    return _MATS


def glass_material(name="LensGlass", tint="#cfe8ef", glow="#ffb347"):
    """Stylised glass: glossy edges, mostly see-through, with an emission term keyed when lit."""
    mat = core.new_material(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    L = nt.links.new
    gl = _n(nt, "ShaderNodeBsdfPrincipled", (-300, 200))
    gl.inputs["Base Color"].default_value = hex_rgba(tint)
    gl.inputs["Roughness"].default_value = 0.08
    gl.inputs["Metallic"].default_value = 0.0
    gl.inputs["Coat Weight"].default_value = 0.6
    gl.inputs["Emission Color"].default_value = hex_rgba(glow)
    gl.inputs["Emission Strength"].default_value = 0.0
    lw = _n(nt, "ShaderNodeLayerWeight", (-300, -150))
    lw.inputs["Blend"].default_value = 0.35
    a = _n(nt, "ShaderNodeMapRange", (-100, -150))
    a.inputs["To Min"].default_value = 0.22
    a.inputs["To Max"].default_value = 0.85
    L(lw.outputs["Facing"], a.inputs["Value"])
    tr = _n(nt, "ShaderNodeBsdfTransparent", (-100, 50))
    mix = _n(nt, "ShaderNodeMixShader", (100, 0))
    L(a.outputs[0], mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(gl.outputs[0], mix.inputs[2])
    core.finish_with_fog(mat, mix.outputs[0], (300, 0))
    mat["bsdf"] = gl.name
    return mat


# --------------------------------------------------------------------- Winstanley
def _plank(name, a, r, side, z0, h, t, mat, parent):
    cx, cy = r * math.cos(a), r * math.sin(a)
    o = core.box(name, (side * 0.97, t, h * 0.96), (cx, cy, z0 + h / 2), (0, 0, a + math.pi / 2), mat, bevel=0.015)
    o.parent = parent
    return o


def winstanley_tower(scene, base, levels=8, level_h=1.15, r0=2.1, r1=1.55):
    m = mats()
    root = core.empty("Winstanley", base)
    pieces = []
    plinth = core.lathe("WinPlinth", [(r0 + 0.35, -1.2), (r0 + 0.35, 0.25), (r0 + 0.1, 0.3), (0.001, 0.3)], 8)
    plinth.data.materials.append(m["granite"])
    plinth.parent = root
    pieces.append(plinth)
    z = 0.3
    for lv in range(levels):
        r = r0 + (r1 - r0) * lv / (levels - 1)
        side = 2 * r * math.tan(math.pi / 8)
        for k in range(8):
            a = math.pi / 8 + k * math.pi / 4
            pieces.append(_plank(f"WinPlank{lv}_{k}", a, r * math.cos(math.pi / 8), side, z, level_h, 0.14,
                                 m["wood"] if lv % 2 == 0 else m["planks"], root))
        z += level_h
    # windows: two small lit openings
    # gallery, railing, lantern, roof, vane
    gal = core.lathe("WinGallery", [(r1 + 0.9, z), (r1 + 0.9, z + 0.18), (0.001, z + 0.18)], 8, smooth=False)
    gal.data.materials.append(m["planks"])
    gal.parent = root
    pieces.append(gal)
    for k in range(8):
        a = k * math.pi / 4
        p = core.box(f"WinRail{k}", (0.08, 0.08, 0.8), ((r1 + 0.8) * math.cos(a), (r1 + 0.8) * math.sin(a), z + 0.58),
                     mat=m["iron"])
        p.parent = root
        pieces.append(p)
    rail = core.lathe("WinRailRing", [(r1 + 0.84, z + 0.94), (r1 + 0.84, z + 1.0), (r1 + 0.76, z + 1.0),
                                      (r1 + 0.76, z + 0.94)], 8, cap_bottom=False, cap_top=False, smooth=False)
    rail.data.materials.append(m["iron"])
    rail.parent = root
    pieces.append(rail)
    lan = core.lathe("WinLantern", [(1.0, z + 0.18), (1.0, z + 1.9), (0.001, z + 1.9)], 8, smooth=False)
    lan.data.materials.append(glass_material("WinGlass"))
    lan.parent = root
    pieces.append(lan)
    roof = core.lathe("WinRoof", [(1.25, z + 1.9), (0.9, z + 2.3), (0.35, z + 2.8), (0.12, z + 3.3), (0.001, z + 3.5)],
                      8, smooth=False)
    roof.data.materials.append(m["lead"])
    roof.parent = root
    pieces.append(roof)
    vane = core.box("WinVane", (0.05, 0.6, 0.35), (0, 0.25, z + 3.75), mat=m["iron"])
    vane.parent = root
    pieces.append(vane)
    return {"root": root, "pieces": pieces, "top": Vector(base) + Vector((0, 0, z + 1.0))}


# --------------------------------------------------------------------- Rudyerd
def rudyerd_tower(scene, base, height=13.0, r0=2.6, r1=1.5, staves=16):
    m = mats()
    root = core.empty("Rudyerd", base)
    tiers = 3
    th = height / tiers
    for t in range(tiers):
        za, zb = t * th, (t + 1) * th
        ra = r0 + (r1 - r0) * za / height
        rb = r0 + (r1 - r0) * zb / height
        for k in range(staves):
            a = (k + 0.5 * (t % 2)) * math.tau / staves
            rm = (ra + rb) / 2 * math.cos(math.pi / staves)
            side = 2 * (ra + rb) / 2 * math.tan(math.pi / staves)
            tilt = math.atan2(ra - rb, th)
            o = core.box(f"Stave{t}_{k}", (side * 0.97, 0.16, th * 0.995), (rm * math.cos(a), rm * math.sin(a),
                         za + th / 2), mat=m["planks"] if (k + t) % 3 else m["wood"], bevel=0.02)
            o.rotation_euler = (0, 0, a + math.pi / 2)
            o.rotation_mode = "ZXY"
            o.rotation_euler = (-tilt, 0, a + math.pi / 2)
            o.parent = root
        hoop = core.lathe(f"Hoop{t}", [(rb + 0.07, zb - 0.12), (rb + 0.07, zb + 0.06)], 32, cap_bottom=False,
                          cap_top=False)
        hoop.data.materials.append(m["iron"])
        hoop.parent = root
    z = height
    gal = core.lathe("RudGallery", [(r1 + 0.6, z), (r1 + 0.6, z + 0.15), (0.001, z + 0.15)], 16)
    gal.data.materials.append(m["planks"])
    gal.parent = root
    lan = core.lathe("RudLantern", [(0.95, z + 0.15), (0.95, z + 1.7), (0.001, z + 1.7)], 8, smooth=False)
    lan.data.materials.append(glass_material("RudGlass"))
    lan.parent = root
    roof = core.lathe("RudRoof", [(1.15, z + 1.7), (0.6, z + 2.4), (0.12, z + 2.9), (0.001, z + 3.0)], 8,
                      smooth=False)
    roof.data.materials.append(m["planks"])
    roof.parent = root
    ball = core.lathe("RudBall", [(0.001, z + 2.95), (0.16, z + 3.1), (0.001, z + 3.25)], 12)
    ball.data.materials.append(m["iron"])
    ball.parent = root
    return {"root": root, "roof_top": Vector(base) + Vector((0, 0, z + 1.9)), "lantern": lan, "roof": roof}


# --------------------------------------------------------------------- Smeaton
def smeaton_profile(z, H=15.0, rb=3.3, rt=2.0, k=2.2):
    """Oak-tree curve: wide, heavy base sweeping in to a slim top."""
    u = min(1.0, max(0.0, z / H))
    return rt + (rb - rt) * (1 - u) ** k


def _dovetail_block(name, a0, a1, ri, ro0, ro1, z0, z1, tab=True, notch=True, mat=None):
    """Annular-sector block whose leading edge has a dovetail tab and trailing edge a matching notch.
    ro0/ro1 = outer radius at the bottom/top, so the outside follows the tower's curve."""
    def outline(ro):
        rm = (ri + ro) / 2
        w1, w2 = (ro - ri) * 0.14, (ro - ri) * 0.24
        d = (ro - ri) * 0.34 / rm
        pts = []
        n = 6
        for i in range(n + 1):  # inner arc a0 -> a1
            a = a0 + (a1 - a0) * i / n
            pts.append((ri, a))
        if tab:
            pts += [(rm - w1, a1), (rm - w2, a1 + d), (rm + w2, a1 + d), (rm + w1, a1)]
        for i in range(n + 1):  # outer arc a1 -> a0
            a = a1 - (a1 - a0) * i / n
            pts.append((ro, a))
        if notch:
            pts += [(rm + w1, a0), (rm + w2, a0 + d), (rm - w2, a0 + d), (rm - w1, a0)]
        return [(r * math.cos(a), r * math.sin(a)) for r, a in pts]

    bot, top = outline(ro0), outline(ro1)
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for x, y in bot]
    vt = [bm.verts.new((x, y, z1)) for x, y in top]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    n = len(vb)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    # mortar gap: shrink the block a little about its own centre so every joint reads
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    for v in me.vertices:
        v.co.x = c.x + (v.co.x - c.x) * 0.955
        v.co.y = c.y + (v.co.y - c.y) * 0.955
    bev = o.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.03
    bev.segments = 1
    bev.limit_method = "ANGLE"
    return o


def smeaton_tower(scene, base, courses=24, H=15.0, per_course=12, merge=False, lantern=True, mat=None):
    m = mats()
    mat = mat or m["granite"]
    root = core.empty("Smeaton", base)
    ch = H / courses
    out = []
    for c in range(courses):
        z0, z1 = c * ch, (c + 1) * ch - 0.02
        ro0, ro1 = smeaton_profile(z0, H), smeaton_profile(z1, H)
        rcore = min(ro0, ro1) * 0.36
        off = (c % 2) * math.pi / per_course
        blocks = []
        core_blk = core.lathe(f"Core{c}", [(rcore - 0.02, z0), (rcore - 0.02, z1)], 12, smooth=False)
        core_blk.data.materials.append(mat)
        blocks.append(core_blk)
        for k in range(per_course):
            a0 = off + k * math.tau / per_course
            a1 = a0 + math.tau / per_course
            b = _dovetail_block(f"Block{c}_{k}", a0 + 0.004, a1 - 0.004, rcore, ro0, ro1, z0, z1, mat=mat)
            blocks.append(b)
        for b in blocks:
            b.parent = root
        out.append(blocks)
    res = {"root": root, "courses": out, "H": H, "top": Vector(base) + Vector((0, 0, H))}
    if merge:
        objs = [b for cs in out for b in cs]
        for o in objs:
            for mod in list(o.modifiers):
                o.modifiers.remove(mod)
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        body = bpy.context.object
        body.name = "SmeatonBody"
        res["courses"] = [[body]]
        res["body"] = body
    if lantern:
        rt = smeaton_profile(H, H)
        gal = core.lathe("SmGallery", [(rt + 0.35, H), (rt + 0.35, H + 0.22), (0.001, H + 0.22)], 24)
        gal.data.materials.append(mat)
        gal.parent = root
        for k in range(16):
            a = k * math.tau / 16
            p = core.box(f"SmRail{k}", (0.06, 0.06, 0.95), ((rt + 0.25) * math.cos(a), (rt + 0.25) * math.sin(a),
                         H + 0.7), mat=m["iron"])
            p.parent = root
        ring = core.lathe("SmRailRing", [(rt + 0.28, H + 1.15), (rt + 0.28, H + 1.2), (rt + 0.22, H + 1.2),
                                         (rt + 0.22, H + 1.15)], 24, cap_bottom=False, cap_top=False)
        ring.data.materials.append(m["iron"])
        ring.parent = root
        lr = lantern_room(scene, (0, 0, H + 0.22), radius=1.25, parent=root)
        res["lantern"] = lr
    return res


# --------------------------------------------------------------------- lantern room & lens
def lantern_room(scene, base, radius=1.25, height=2.3, parent=None, sides=8):
    m = mats()
    root = core.empty("LanternRoom", base, parent=parent)
    bz = 0
    wall = core.lathe("LanWall", [(radius, bz), (radius, bz + 0.55), (radius - 0.08, bz + 0.55), (radius - 0.08, bz),
                                  ], sides, cap_bottom=False, cap_top=False, smooth=False)
    wall.data.materials.append(m["iron"])
    wall.parent = root
    floor = core.lathe("LanFloor", [(radius, bz + 0.01), (0.001, bz + 0.01)], sides, smooth=False)
    floor.data.materials.append(m["iron"])
    floor.parent = root
    gm = glass_material("LanternGlass", tint="#dfeef2", glow="#ffcf8a")
    glass = core.lathe("LanGlass", [(radius - 0.04, bz + 0.55), (radius - 0.04, bz + height)], sides,
                       cap_bottom=False, cap_top=False, smooth=False)
    glass.data.materials.append(gm)
    glass.parent = root
    for k in range(sides):
        a = (k + 0.5) * math.tau / sides
        r = (radius - 0.04) * math.cos(math.pi / sides)
        p = core.box(f"Mullion{k}", (0.07, 0.07, height - 0.55), (r * math.cos(a), r * math.sin(a),
                     bz + 0.55 + (height - 0.55) / 2), mat=m["iron"])
        p.rotation_euler = (0, 0, a)
        p.parent = root
    for zz in (bz + 0.55, bz + 1.45, bz + height):
        band = core.lathe(f"LanBand{zz:.2f}", [(radius - 0.01, zz - 0.04), (radius - 0.01, zz + 0.04)], sides,
                          cap_bottom=False, cap_top=False, smooth=False)
        band.data.materials.append(m["iron"])
        band.parent = root
    dome = core.lathe("LanDome", [(radius + 0.15, bz + height), (radius * 0.85, bz + height + 0.35),
                                  (radius * 0.5, bz + height + 0.8), (0.18, bz + height + 1.05),
                                  (0.001, bz + height + 1.1)], 16)
    dome.data.materials.append(m["lead"])
    dome.parent = root
    ball = core.lathe("LanBall", [(0.001, bz + height + 1.05), (0.15, bz + height + 1.2), (0.001, bz + height + 1.35)], 12)
    ball.data.materials.append(m["iron"])
    ball.parent = root
    return {"root": root, "glass": glass, "glass_mat": gm,
            "center": Vector(base) + Vector((0, 0, bz + 0.55 + (height - 0.55) * 0.45)), "height": height}


def fresnel_lens(scene, center, R=0.62, parent=None):
    """Beehive lens: a central belt of prism panels plus stacked prism rings above and below."""
    root = core.empty("FresnelLens", center, parent=parent)
    gm = glass_material("FresnelGlass", tint="#d6f0f4", glow="#ffb347")
    rings = []
    angles = [-58, -48, -38, -28, -18, 18, 28, 38, 48, 58]
    # central belt: 8 bulls-eye panels
    for k in range(8):
        a = k * math.tau / 8
        prof = [(0.001, -0.16), (0.2, -0.15), (0.24, -0.06), (0.24, 0.06), (0.2, 0.15), (0.001, 0.16)]
        p = core.lathe(f"BullsEye{k}", [(r, z) for r, z in prof], 20)
        p.rotation_euler = (math.pi / 2, 0, a + math.pi / 2)
        p.location = (R * math.cos(a), R * math.sin(a), 0)
        p.scale = (1, 1, 0.3)
        p.data.materials.append(gm)
        p.parent = root
        rings.append(p)
    for i, phi in enumerate(angles):
        ph = math.radians(phi)
        r, z = R * math.cos(ph), R * math.sin(ph)
        w = 0.055
        sgn = 1 if phi > 0 else -1
        prof = [(r - w * 0.3, z - w), (r + w, z - sgn * w * 0.2 if sgn < 0 else z - w), (r + w * 0.4, z + w),
                (r - w * 0.3, z + w)]
        ring = core.lathe(f"PrismRing{i}", prof, 40, cap_bottom=False, cap_top=False, smooth=False)
        ring.data.materials.append(gm)
        ring.parent = root
        rings.append(ring)
    frame = core.lathe("LensFrameTop", [(R * 0.55, R * 0.86), (R * 0.55, R * 0.9)], 24, cap_bottom=False, cap_top=False)
    frame.data.materials.append(mats()["iron"])
    frame.parent = root
    return {"root": root, "rings": rings, "material": gm}


def beam_material(name="Beam", color="#fff0c8", strength=3.0):
    mat = core.new_material(name)
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree
    L = nt.links.new
    tc = _n(nt, "ShaderNodeTexCoord", (-900, 0))
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-700, 0))
    L(tc.outputs["Generated"], sep.inputs[0])
    along = _n(nt, "ShaderNodeMapRange", (-500, 100))      # bright at the lens, fading out to sea
    along.inputs["From Min"].default_value = 0.0
    along.inputs["From Max"].default_value = 1.0
    along.inputs["To Min"].default_value = 1.0
    along.inputs["To Max"].default_value = 0.0
    L(sep.outputs["Z"], along.inputs["Value"])
    pw = _n(nt, "ShaderNodeMath", (-350, 100), operation="POWER")
    pw.inputs[1].default_value = 2.2
    L(along.outputs[0], pw.inputs[0])
    lw = _n(nt, "ShaderNodeLayerWeight", (-500, -150))
    lw.inputs["Blend"].default_value = 0.5
    soft = _n(nt, "ShaderNodeMath", (-350, -150), operation="SUBTRACT", use_clamp=True)
    soft.inputs[0].default_value = 1.0
    L(lw.outputs["Facing"], soft.inputs[1])
    sq = _n(nt, "ShaderNodeMath", (-200, -150), operation="POWER")
    sq.inputs[1].default_value = 1.5
    L(soft.outputs[0], sq.inputs[0])
    m = _n(nt, "ShaderNodeMath", (-150, 50), operation="MULTIPLY")
    L(pw.outputs[0], m.inputs[0])
    L(sq.outputs[0], m.inputs[1])
    s = _n(nt, "ShaderNodeMath", (0, 50), operation="MULTIPLY")
    s.inputs[1].default_value = strength
    L(m.outputs[0], s.inputs[0])
    em = _n(nt, "ShaderNodeEmission", (150, 100))
    em.inputs["Color"].default_value = hex_rgba(color)
    L(s.outputs[0], em.inputs["Strength"])
    tr = _n(nt, "ShaderNodeBsdfTransparent", (150, -50))
    add = _n(nt, "ShaderNodeAddShader", (330, 0))
    L(em.outputs[0], add.inputs[0])
    L(tr.outputs[0], add.inputs[1])
    out = _n(nt, "ShaderNodeOutputMaterial", (500, 0))
    L(add.outputs[0], out.inputs["Surface"])
    mat["gain"] = s.name
    return mat


def beam(scene, origin, heading=0.0, length=400.0, r0=0.5, r1=22.0, pitch=-1.0, color="#fff0c8", strength=3.0,
         name="Beam", parent=None):
    """A glowing cone from `origin` pointing at compass `heading` (deg, 0 = +Y), tipped `pitch` deg."""
    prof = [(r0 + (r1 - r0) * (i / 12) ** 1.0, length * i / 12) for i in range(13)]
    b = core.lathe(name, prof, 24, cap_bottom=False, cap_top=False)
    b.data.materials.append(beam_material(name + "Mat", color, strength))
    b.visible_shadow = False
    piv = core.empty(name + "Pivot", origin, parent=parent)
    b.parent = piv
    b.rotation_euler = (math.radians(-90 + pitch), 0, 0)   # +Z of the cone -> +Y; negative pitch tips it down
    piv.rotation_euler = (0, 0, math.radians(-heading))
    return b, piv


def coastal_lighthouse(scene, location, height=16.0, stripe=True, beams=2, color="#fff0c8"):
    m = mats()
    root = core.empty("CoastLH", location)
    rb, rt = 2.0, 1.35
    prof = [(rb + 0.4, -3), (rb + 0.4, 0.4), (rb, 0.5), (rt, height), (rt + 0.5, height), (rt + 0.5, height + 0.2),
            (0.001, height + 0.2)]
    body = core.lathe("CoastBody", prof, 24)
    if stripe:
        body.data.materials.append(m["white"])
        body.data.materials.append(m["red"])
        for p in body.data.polygons:
            zc = sum(body.data.vertices[v].co.z for v in p.vertices) / len(p.vertices)
            p.material_index = 0
        band = core.lathe("CoastBand", [(rb - (rb - rt) * 0.45 + 0.03, height * 0.45),
                                        (rb - (rb - rt) * 0.62 + 0.03, height * 0.62)], 24, cap_bottom=False,
                          cap_top=False)
        band.data.materials.append(m["red"])
        band.parent = root
    else:
        body.data.materials.append(m["white"])
    body.parent = root
    lr = lantern_room(scene, (0, 0, height + 0.2), radius=1.0, height=1.9, parent=root)
    lamp_mat = core.flat_material("CoastLamp", hex_rgba(color), emission=hex_rgba(color), emission_strength=0.0,
                                  fog=False)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7, location=(0, 0, height + 1.2))
    lamp = bpy.context.object
    lamp.name = "CoastLamp"
    lamp.data.materials.append(lamp_mat)
    lamp.parent = root
    lamp.visible_shadow = False
    bs = []
    for i in range(beams):
        b, piv = beam(scene, (0, 0, height + 1.2), heading=i * 360 / max(1, beams), length=260, r0=0.4, r1=14,
                      pitch=-1.5, color=color, strength=2.4, name=f"CoastBeam{i}", parent=root)
        bs.append((b, piv))
    return {"root": root, "lamp": lamp, "lamp_mat": lamp_mat, "beams": bs, "lantern": lr}

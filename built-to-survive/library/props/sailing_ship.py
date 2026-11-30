"""Prop: a small wooden sailing ship (single-mast cutter, ~9 m), built from code.

    build(scene, location=(0, 0, 0), heading=0, lantern=True, bob=1.0) -> root empty
The hull is lofted from cross-sections, so it has a real curved shape rather than a box.
The root empty bobs and rolls with F-curve noise; parent the character to it later.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from library import core
from library.core import hex_rgba

LENGTH = 9.0
BEAM = 2.8
DEPTH = 1.5


def _hull_mesh():
    """Loft half-sections from stern (x=0) to bow (x=1); mirror for port/starboard."""
    bm = bmesh.new()
    stations = 14
    ring = 7  # points from keel to gunwale on each side
    rows = []
    for i in range(stations + 1):
        t = i / stations
        x = (t - 0.5) * LENGTH
        # width: full amidships, fine at the bow, slightly narrowed transom at the stern
        w = BEAM / 2 * (math.sin(math.pi * min(1.0, 0.18 + t * 0.95)) ** 0.7)
        w = max(w, 0.03)
        depth = DEPTH * (0.75 + 0.25 * math.sin(math.pi * t))
        sheer = 0.35 * ((2 * t - 1) ** 2) + (0.25 * t ** 3)  # gunwale sweeps up at bow and stern
        pts = []
        for j in range(-ring, ring + 1):
            a = j / ring  # -1..1 across
            # U-shaped section: y = w*sin, z from keel up to gunwale
            ang = a * math.pi / 2
            y = w * math.sin(ang)
            z = -depth * math.cos(ang) ** 1.3 + sheer + 0.6
            pts.append(bm.verts.new((x, y, z)))
        rows.append(pts)
    for i in range(stations):
        for j in range(2 * ring):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    # transom (flat stern)
    bm.faces.new(list(reversed(rows[0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Hull")
    bm.to_mesh(me)
    bm.free()
    return me


def _deck_mesh():
    bm = bmesh.new()
    stations = 14
    top = []
    for i in range(stations + 1):
        t = i / stations
        x = (t - 0.5) * LENGTH
        w = BEAM / 2 * (math.sin(math.pi * min(1.0, 0.18 + t * 0.95)) ** 0.7) - 0.08
        w = max(w, 0.02)
        sheer = 0.35 * ((2 * t - 1) ** 2) + (0.25 * t ** 3)
        z = sheer + 0.6 - 0.18
        top.append((bm.verts.new((x, -w, z)), bm.verts.new((x, w, z))))
    for i in range(stations):
        bm.faces.new((top[i][0], top[i + 1][0], top[i + 1][1], top[i][1]))
    me = bpy.data.meshes.new("Deck")
    bm.to_mesh(me)
    bm.free()
    return me


def _cyl(name, p0, p1, r, mat, parent):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, vertices=10, location=(p0 + p1) / 2)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.data.materials.append(mat)
    o.parent = parent
    return o


def _sail(name, corners, mat, parent, billow=0.35, cuts=10):
    """Quad sail between 4 corners (tack, clew, peak, throat) with a soft billow."""
    a, b, c, d = [Vector(v) for v in corners]
    bm = bmesh.new()
    grid = []
    normal = (b - a).cross(d - a).normalized()
    for i in range(cuts + 1):
        u = i / cuts
        row = []
        for j in range(cuts + 1):
            v = j / cuts
            p = (a.lerp(b, u)).lerp(d.lerp(c, u), v)
            p += normal * billow * math.sin(math.pi * u) * math.sin(math.pi * min(1, v * 1.1))
            row.append(bm.verts.new(p))
        grid.append(row)
    for i in range(cuts):
        for j in range(cuts):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = True
    o.parent = parent
    return o


def build(scene, location=(0, 0, 0), heading=0.0, lantern=True, bob=1.0, lantern_color="#ffb347"):
    root = bpy.data.objects.new("Ship", None)
    scene.collection.objects.link(root)
    root.location = location
    root.rotation_euler = (0, 0, math.radians(heading))

    hull_mat = core.pbr_material("ShipHull", "medieval_wood", scale=0.55, tint=hex_rgba("#8a6a4a"),
                                 rotate_z=math.radians(90))
    deck_mat = core.pbr_material("ShipDeck", "brown_planks_04", scale=0.5, tint=hex_rgba("#b59a78"))
    spar_mat = core.flat_material("Spar", hex_rgba("#4a3322"), roughness=0.7)
    trim_mat = core.flat_material("Trim", hex_rgba("#2b2622"), roughness=0.6)
    sail_mat = core.flat_material("Sail", hex_rgba("#d9ccb0"), roughness=0.9, two_sided_translucency=0.25)
    rope_mat = core.flat_material("Rope", hex_rgba("#3a3128"), roughness=0.9)

    hull = bpy.data.objects.new("Hull", _hull_mesh())
    scene.collection.objects.link(hull)
    hull.data.materials.append(hull_mat)
    hull.parent = root
    sol = hull.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.08
    sub = hull.modifiers.new("Smooth", "SUBSURF")
    sub.levels = sub.render_levels = 1
    for poly in hull.data.polygons:
        poly.use_smooth = True

    deck = bpy.data.objects.new("Deck", _deck_mesh())
    scene.collection.objects.link(deck)
    deck.data.materials.append(deck_mat)
    deck.parent = root

    mast_x = 0.6
    deck_z = 0.6 - 0.18 + 0.05
    _cyl("Mast", (mast_x, 0, deck_z), (mast_x, 0, deck_z + 8.2), 0.11, spar_mat, root)
    _cyl("Boom", (mast_x - 0.1, 0, deck_z + 1.3), (-4.0, 0, deck_z + 1.15), 0.07, spar_mat, root)
    _cyl("Gaff", (mast_x - 0.1, 0, deck_z + 6.4), (-3.0, 0, deck_z + 7.6), 0.06, spar_mat, root)
    _cyl("Bowsprit", (3.8, 0, 1.25), (6.6, 0, 1.6), 0.07, spar_mat, root)
    _sail("Mainsail", [(mast_x - 0.2, 0, deck_z + 1.4), (-3.9, 0, deck_z + 1.25),
                       (-2.95, 0, deck_z + 7.5), (mast_x - 0.2, 0, deck_z + 6.35)], sail_mat, root, billow=0.45)
    _sail("Jib", [(6.4, 0, 1.75), (2.3, 0, deck_z + 1.0), (mast_x + 0.1, 0, deck_z + 7.3),
                  (mast_x + 0.15, 0, deck_z + 7.4)], sail_mat, root, billow=0.3, cuts=8)
    _cyl("Forestay", (mast_x, 0, deck_z + 7.9), (6.6, 0, 1.6), 0.015, rope_mat, root)
    _cyl("Backstay", (mast_x, 0, deck_z + 7.9), (-4.4, 0, 1.4), 0.015, rope_mat, root)
    for s in (-1, 1):
        _cyl("Shroud", (mast_x, 0, deck_z + 7.0), (mast_x - 0.4, s * 1.35, 0.95), 0.012, rope_mat, root)
    # gunwale rail
    for s in (-1, 1):
        _cyl("Rail", (-4.2, s * 1.0, 1.05), (3.9, s * 0.55, 1.2), 0.05, trim_mat, root)

    if lantern:
        lc = hex_rgba(lantern_color)
        lm = core.flat_material("Lantern", lc, emission=lc, emission_strength=12.0)
        bpy.ops.mesh.primitive_cube_add(size=0.22, location=(-4.1, 0, 1.75))
        lo = bpy.context.object
        lo.name = "LanternGlass"
        lo.data.materials.append(lm)
        lo.parent = root
        _cyl("LanternPost", (-4.1, 0, 0.95), (-4.1, 0, 1.65), 0.03, spar_mat, root)
        ld = bpy.data.lights.new("LanternLight", "POINT")
        ld.color = lc[:3]
        ld.energy = 60
        ld.shadow_soft_size = 0.15
        ll = bpy.data.objects.new("LanternLight", ld)
        scene.collection.objects.link(ll)
        ll.location = (-4.1, 0, 1.9)
        ll.parent = root

    # gentle bob, pitch and roll; noise never repeats so the ship always feels afloat
    if bob > 0:
        root.keyframe_insert("location", frame=1)
        root.keyframe_insert("rotation_euler", frame=1)
        core.add_noise(root, "location", 2, 0.22 * bob, 38, phase=3)
        core.add_noise(root, "rotation_euler", 0, math.radians(4.5) * bob, 30, phase=11)
        core.add_noise(root, "rotation_euler", 1, math.radians(2.5) * bob, 44, phase=23)
    return root

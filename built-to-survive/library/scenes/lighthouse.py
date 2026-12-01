"""Scene builders for "How a Candle Becomes a Lighthouse", registered by the script's scene names.

Each builder is `fn(scene, ctx)`. `ctx` gives the stage's length in frames (ctx.n), fps, and
ctx.at("word") -> the stage-relative frame where that word is spoken, so upgrades land on the
narration. Builders only combine library pieces (environments, props, animations, camera moves).
"""
import math

import bpy
from mathutils import Vector

from library import core
from library.animations import anim
from library.camera_moves import moves
from library.camera_moves.push_in import push_in
from library.core import hex_rgba
from library.environments import coast, ocean_night
from library.props import fire, lighthouses, oak_tree, reef, sailing_ship

ROCK = Vector((0.0, 60.0, 0.0))
TOWER_FOOT = ROCK + Vector((0, 0, 0.55))
REGISTRY = {}


def scene_builder(name):
    def deco(fn):
        REGISTRY[name] = fn
        return fn
    return deco


# ------------------------------------------------------------------ hook / loop
HOOK_CAM = {"pos": (-1.0, -6.0, 3.2), "target": (0.5, 40.0, 3.4), "lens": 24}
HOOK_END = {"pos": (-0.35, 3.6, 2.64), "target": (0.9, 40.0, 3.08), "lens": 26.4}


def _shift_time(objs_or_trees, frames):
    """Shift every keyframe and noise modifier by `frames` (the loop stage replays the hook's
    world N frames early, so its last frame is the hook's first)."""
    for o in objs_or_trees:
        ad = getattr(o, "animation_data", None)
        if not (ad and ad.action):
            continue
        for fc in core._fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.co.x += frames
                kp.handle_left.x += frames
                kp.handle_right.x += frames
            for m in fc.modifiers:
                if m.type == "NOISE":
                    m.offset += frames
                    if m.use_restricted_range:
                        m.frame_start += frames
                        m.frame_end += frames


def _ship_world(scene, ctx, t0=0.0):
    env = ocean_night.build(scene, "night", wave_intensity=0.6, frames=ctx.n, fps=ctx.fps, t0=t0)
    ship = sailing_ship.build(scene, location=(3.0, 48, -0.5), heading=-70, bob=1.0)
    reef.build(scene, center=(-3.0, 24), count=7, spread=4.5, seed=5, max_height=1.1)
    # the distant lighthouse: dark in the hook, lit (then switched off) in the loop
    lh = lighthouses.coastal_lighthouse(scene, (-60, 700, 0), height=20, stripe=False, beams=1)
    lh["root"].scale = (1.6,) * 3
    return env, ship, lh


def _ship_movers(ship):
    objs = [ship] + list(ship.children_recursive)
    mats = {s.material for o in objs if o.type == "MESH" for s in o.material_slots if s.material}
    return objs, [m.node_tree for m in mats]


@scene_builder("ship-near-rocks")
def ship_near_rocks(scene, ctx):
    if ctx.stage["id"] == "loop":
        return _loop(scene, ctx)
    env, ship, lh = _ship_world(scene, ctx)
    for b, piv in lh["beams"]:
        core.key_hidden(b, after=-500)
    cam, tgt = moves.camera_path(scene, [HOOK_CAM, HOOK_END], ctx.n, curve=core.ease_in_out, breathe=1.0)
    # breathing fades in from zero so frame 1 is exactly HOOK_CAM (the loop lands on it)
    for o in (cam, tgt):
        for fc in core.fcurves(o):
            for m in fc.modifiers:
                m.use_restricted_range = True
                m.frame_start, m.frame_end = 1, 100000
                m.blend_in = 24
    core.add_glare(scene, threshold=0.9, size=8)
    return {"sfx_events": {}}


def _loop(scene, ctx):
    n = ctx.n
    env, ship, lh = _ship_world(scene, ctx, t0=-(n - 1) / ctx.fps)
    # replay the hook's ship bob / foam churn shifted so loop frame n == hook frame 1
    reef_foam = bpy.data.materials.get("ReefFoam")
    _shift_time([ship] + list(ship.children_recursive) + ([reef_foam.node_tree] if reef_foam else []), -(n - 1))
    # the light sweeps, then goes out on "night"
    off = ctx.at("night") + 4
    b, piv = lh["beams"][0]
    core.animate(piv, "rotation_euler", 1, off, (0, 0, math.radians(140)), (0, 0, math.radians(215)),
                 curve=lambda u: u)
    gain = b.active_material.node_tree.nodes[b.active_material["gain"]]
    core.animate(gain.inputs[1], "default_value", 1, off - 3, 2.4, 2.4, owner=b.active_material.node_tree)
    core.animate(gain.inputs[1], "default_value", off - 2, off + 1, 2.4, 0.0, curve=core.ease_in,
                 owner=b.active_material.node_tree)
    em = lh["lamp_mat"].node_tree.nodes["Principled BSDF"]
    core.animate(em.inputs["Emission Strength"], "default_value", 1, off - 3, 40.0, 40.0,
                 owner=lh["lamp_mat"].node_tree)
    core.animate(em.inputs["Emission Strength"], "default_value", off - 2, off + 1, 40.0, 0.0,
                 owner=lh["lamp_mat"].node_tree)
    start = {"pos": (-2.6, -15.0, 6.5), "target": (-0.5, 40.0, 5.0), "lens": 24}
    moves.match_to_start(scene, start, HOOK_CAM, n, curve=core.ease_in_out)
    core.add_glare(scene, threshold=0.9, size=8)
    return {"sfx_events": {"light-off-thunk": off}}


# ------------------------------------------------------------------ bonfire on the cliff
@scene_builder("cliff-bonfire")
def cliff_bonfire(scene, ctx):
    env = ocean_night.build(scene, "night", wave_intensity=0.5, frames=ctx.n, fps=ctx.fps, center=(0, 95),
                            overrides={"exposure": 1.05})
    shore = lambda x: 10 + 4 * math.sin(x * 0.05)
    land = coast.land(scene, shore, (-90, 90), (-60, 16), height=14, res=(170, 110), cliff_width=5,
                      seed=2, land_side=-1, hill=3)
    fx, fy = -2.0, 2.5
    fz = coast.ground_z(land, fx, fy)
    f_on = ctx.at("lights") + 3
    fh = coast.bonfire(scene, (fx, fy, fz), f_on, size=1.0, fps=ctx.fps, frames=ctx.n + 40, light_energy=700)
    # the light spill: a broad warm spot thrown out over the water as the fire takes
    sd = bpy.data.lights.new("Spill", "SPOT")
    sd.color = hex_rgba("#ff9a4a")[:3]
    sd.spot_size = math.radians(70)
    sd.spot_blend = 0.9
    sd.shadow_soft_size = 1.5
    sp = bpy.data.objects.new("Spill", sd)
    scene.collection.objects.link(sp)
    sp.location = (fx, fy, fz + 1.5)
    core.look_at(sp, (fx + 4, fy + 45, -1))
    sd.energy = 0
    sd.keyframe_insert("energy", frame=f_on)
    core.animate(sd, "energy", f_on, f_on + 30, 0.0, 30000.0, curve=core.ease_out)
    sailing_ship.build(scene, location=(14, 95, -0.5), heading=-80, bob=0.8)
    c = Vector((fx, fy, fz))
    moves.orbit(scene, c + Vector((0, 0, 0.9)), radius=(7.4, 6.6), height=(2.6, 2.9), a0=-14, a1=-8, frames=ctx.n,
                target=c + Vector((1.5, 16, 1.0)), lens=(24, 26))
    core.add_glare(scene, threshold=0.9, size=8)
    return {"sfx_events": {"fire-whoosh": f_on}}


# ------------------------------------------------------------------ the first tower
def _rock_world(scene, ctx, tod="day", waves=0.6, **kw):
    env = ocean_night.build(scene, tod, wave_intensity=waves, frames=ctx.n, fps=ctx.fps, center=(0, 60), **kw)
    rocks = reef.eddystone_rock(scene, (ROCK.x, ROCK.y))
    return env, rocks


@scene_builder("eddystone-rock")
def eddystone_rock(scene, ctx):
    sid = ctx.stage["id"]
    if sid == "tower-on-rock":
        return _tower_on_rock(scene, ctx)
    if sid == "rebuild-fire":
        return _rebuild_fire(scene, ctx)
    if sid == "dovetail":
        return _dovetail(scene, ctx)
    raise ValueError(sid)


def _tower_on_rock(scene, ctx):
    env, rocks = _rock_world(scene, ctx, "day")
    coast.land(scene, lambda x: -24 + 3 * math.sin(x * 0.04), (-120, 120), (-90, -10), height=16, res=(150, 50),
               cliff_width=6, seed=5, land_side=-1, hill=4)
    w = lighthouses.winstanley_tower(scene, TOWER_FOOT)
    fb = ctx.at("build")
    order = w["pieces"]
    anim.assemble_piece_by_piece(order, fb, 54, lambda i, o: (0, 0, 7.0 + 0.03 * i),
                                 piece_dur=9, spin_fn=lambda i, o: (0, 0, 0.6))
    f_end_crane = fb + 6
    moves.crane_up(scene, start=(-6, -22.5, 17.5), end=(13.0, 33.0, 13.0), target0=(-1, 60, 3),
                   target1=(0, 60, 5.5), frames=f_end_crane, lens=(30, 28))
    cam = scene.camera
    tgt = bpy.data.objects["CameraTarget"]
    # after the crane, keep drifting gently while the tower assembles and holds
    core.animate(cam, "location", f_end_crane, ctx.n, tuple(cam.location), (14.2, 34.2, 12.6),
                 curve=core.ease_out, step=4)
    core.add_glare(scene, threshold=1.4, size=8)
    return {"sfx_events": {"wood-thud": fb}}


@scene_builder("eddystone-rock-storm")
def storm(scene, ctx):
    env, rocks = _rock_world(scene, ctx, "storm", waves=1.5)
    w = lighthouses.winstanley_tower(scene, TOWER_FOOT)
    hit = ctx.at("hits")
    gone = ctx.at("gone") - 8
    ocean_night.lightning(scene, env, [ctx.at("storm") + 2, ctx.at("night") + 4, gone + 2, ctx.at("builder") + 6])
    anim.shake(w["root"], hit, gone, amount=0.05, scale=2.5)
    # the breaking wave: a white-crested hump that rolls across the rock
    wave = _breaker(scene, env, gone - 14, 30, from_x=-34, to_x=26, y=ROCK.y)
    anim.swept_away(w["pieces"], gone, push=(16, 5, 7), seed=3, fps=ctx.fps, frames=50)
    _spray(scene, ROCK + Vector((0, 0, 1.5)), gone, 60, seed=4)
    moves.camera_path(scene, [
        {"pos": (-17, 33, 5.5), "target": (0, 60, 5.5), "lens": 26},
        {"pos": (-12.5, 39, 4.8), "target": (1, 60, 4.8), "lens": 28}], ctx.n, shake=0.35)
    core.add_glare(scene, threshold=1.0, size=8)
    return {"sfx_events": {"thunder": ctx.at("storm") + 2, "big-wave": gone - 6, "wood-crash": gone}}


def _breaker(scene, env, f0, dur, from_x, to_x, y, length=46, height=9.0):
    nx, ny = 34, 40
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u = (i / nx) * 2 - 1           # across the crest (x)
            v = (j / ny) * 2 - 1           # along the crest (y)
            lean = 0.35 * max(0.0, -u)     # steep front face
            z = height * math.exp(-((u + lean) / 0.42) ** 2) * (1 - v * v) ** 0.6
            verts.append((u * 9, v * length / 2, z))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new("Breaker")
    me.from_pydata(verts, [], faces)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new("Breaker", me)
    scene.collection.objects.link(o)
    o.data.materials.append(env["ocean"].active_material)
    o.location = (from_x, y, -1.5)
    o.scale = (1, 1, 0.2)
    core.key_hidden(o, until=f0, after=f0 + dur + 20)
    core.animate(o, "location", f0, f0 + dur + 20, (from_x, y, -1.5), (to_x, y, -1.5), curve=lambda u: u)
    core.animate(o, "scale", f0, f0 + dur * 0.6, (1, 1, 0.2), (1, 1, 1.0), curve=core.ease_out)
    core.animate(o, "scale", f0 + dur * 0.6 + 1, f0 + dur + 20, (1, 1, 1.0), (1.3, 1, 0.05), curve=core.ease_in)
    return o


def _spray(scene, center, f0, count, seed=1):
    import random
    rng = random.Random(seed)
    from library.props.oak_tree import ghost_material
    mat = ghost_material("Spray", hex_rgba("#e8f0f4"), rough=0.9, edge="#ffffff")
    mat.node_tree.nodes[mat["alpha_node"]].outputs[0].default_value = 0.55
    objs = []
    for i in range(count):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rng.uniform(0.12, 0.4),
                                              location=center + Vector((rng.uniform(-2, 1), rng.uniform(-3, 3),
                                                                        rng.uniform(0, 4))))
        s = bpy.context.object
        s.name = f"Spray{i}"
        s.data.materials.append(mat)
        s.visible_shadow = False
        objs.append(s)
        core.key_hidden(s, until=f0 + rng.randint(0, 6))
    anim.swept_away(objs, f0, push=(12, 6, 10), seed=seed, frames=34)
    return objs


# ------------------------------------------------------------------ rebuild, time-lapse, fire
def _rebuild_fire(scene, ctx):
    env, rocks = _rock_world(scene, ctx, "day")
    r = lighthouses.rudyerd_tower(scene, TOWER_FOOT)
    fb = ctx.at("build")
    anim.rise_from_ground(r["root"], fb, 40, depth=15.0)
    core.key_hidden(r["root"], until=fb)
    for c in r["root"].children_recursive:
        core.key_hidden(c, until=fb)
    f_lapse0, f_lapse1 = ctx.at("lasts"), ctx.at("Then") - 4
    ocean_night.timelapse(scene, env, "dusk", f_lapse0, f_lapse1)
    # lantern starts glowing as dusk falls
    gm = r["lantern"].active_material
    b = gm.node_tree.nodes[gm["bsdf"]]
    core.animate(b.inputs["Emission Strength"], "default_value", f_lapse0, f_lapse1, 0.0, 2.5, owner=gm.node_tree)
    top = r["roof_top"]
    f_spark = ctx.at("spark")
    spark = fire.flames(scene, tuple(top + Vector((0.5, -0.5, 0.3))), size=0.18, f_on=f_spark, grow=8, count=3,
                        seed=21, light_energy=80, frames=ctx.n, embers=4)
    f_fire = ctx.at("roof") - 6
    big = fire.flames(scene, tuple(top + Vector((0, 0, -0.9))), size=2.6, f_on=f_fire, grow=30, count=11, seed=22,
                      light_energy=6000, frames=ctx.n, embers=24, strength=4)
    moves.orbit(scene, (0, 60, 0), radius=(27, 24), height=(8.5, 10.0), a0=-28, a1=-13, frames=ctx.n,
                target=(0, 60, 7.5), lens=(29, 31))
    core.add_glare(scene, threshold=1.2, size=8)
    return {"sfx_events": {"wood-thud": fb, "timelapse-whoosh": f_lapse0, "crackle": f_spark,
                           "fire-whoosh": f_fire}}


# ------------------------------------------------------------------ oak-tree cutaway
@scene_builder("cutaway-white")
def cutaway(scene, ctx):
    w = bpy.data.worlds.new("Studio")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = hex_rgba("#c9c2b6")
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    core.set_fog(scene, hex_rgba("#d6d0c6")[:3], 0.0, 1000)
    scene.view_settings.exposure = 0.2
    # cyclorama backdrop
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    floor = bpy.context.object
    prof = [(0, z) for z in range(1)]
    back_mat = core.flat_material("Cyc", hex_rgba("#d9d2c5"), roughness=0.9, fog=False)
    floor.data.materials.append(back_mat)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=40, depth=80, location=(0, 0, 40))
    cyc = bpy.context.object
    cyc.data.materials.append(back_mat)
    for x, y, z, e, s in ((-6, -8, 10, 5500, 8), (8, -4, 6, 2200, 6), (2, 9, 12, 3000, 6)):
        ld = bpy.data.lights.new("Key", "AREA")
        ld.energy = e
        ld.size = s
        ld.color = hex_rgba("#fff1df")[:3]
        lo = bpy.data.objects.new("Key", ld)
        scene.collection.objects.link(lo)
        lo.location = (x, y, z)
        core.look_at(lo, (0, 0, 3))
    H = 7.5
    prof_fn = lambda z: lighthouses.smeaton_profile(z, H, rb=1.75, rt=1.05)
    tree = oak_tree.oak(scene, (0, 0, 0), trunk_h=5.0, trunk_r=0.62, morph_to=prof_fn, morph_height=H)
    f_ghost = ctx.at("Wide") - 4
    f_morph = ctx.at("Heavy") - 2
    f_wind = ctx.at("Storms") - 6
    for m in (tree["canopy_mat"], tree["trunk_mat"]):
        a = m.node_tree.nodes[m["alpha_node"]]
        tgt_alpha = 0.12 if m is tree["canopy_mat"] else 0.85
        anim.fade_value(a.outputs[0], f_ghost, f_ghost + 18, 1.0, tgt_alpha, owner=m.node_tree)
    ca = tree["canopy_mat"].node_tree.nodes[tree["canopy_mat"]["alpha_node"]]
    anim.fade_value(ca.outputs[0], f_morph + 6, f_morph + 30, 0.12, 0.0, owner=tree["canopy_mat"].node_tree)
    for o in tree["canopy"] + tree["branches"]:
        core.key_hidden(o, after=f_morph + 31)
    # branches belong to the bark material: shrink them away instead of fading the trunk
    for b in tree["branches"]:
        core.animate(b, "scale", f_morph, f_morph + 24, (1, 1, 1), (0.01, 0.01, 0.01), curve=core.ease_in)
    sk = tree["trunk"].data.shape_keys.key_blocks["Morph"]
    core.animate(sk, "value", f_morph, f_morph + 40, 0.0, 1.0, curve=core.ease_in_out, owner=tree["trunk"].data.shape_keys)
    tm = tree["trunk_mat"].node_tree.nodes[tree["trunk_mat"]["alpha_node"]]
    anim.fade_value(tm.outputs[0], f_morph + 40, f_morph + 56, 0.85, 1.0, owner=tree["trunk_mat"].node_tree)
    stone = tree["trunk_mat"].node_tree.nodes.get("stone")
    if stone:
        anim.fade_value(stone.outputs[0], f_morph + 10, f_morph + 40, 0.0, 1.0, owner=tree["trunk_mat"].node_tree)
    oak_tree.wind_streaks(scene, (0, 0, 0), prof_fn, [1.2, 2.8, 4.4, 6.0], f_wind, 60)
    moves.camera_path(scene, [
        {"pos": (-4.0, -19.0, 6.5), "target": (0, 0, 4.4), "lens": 30},
        {"pos": (-2.6, -15.0, 4.6), "target": (0, 0, 3.7), "lens": 32}], ctx.n)
    core.add_glare(scene, threshold=1.5, size=7)
    return {"sfx_events": {"magic-shimmer": f_ghost, "stone-morph": f_morph, "wind-whoosh": f_wind}}


# ------------------------------------------------------------------ dovetailed granite
def _dovetail(scene, ctx):
    env, rocks = _rock_world(scene, ctx, "day")
    sm = lighthouses.smeaton_tower(scene, TOWER_FOOT, courses=24, lantern=False)
    courses = sm["courses"][:15]
    for cs in sm["courses"][15:]:
        for b in cs:
            bpy.data.objects.remove(b)
    f_build = ctx.at("builds")
    f_lock = ctx.at("Every")
    # courses 0-8 stand at the start; 9-13 fly in fast; course 14 locks block by block
    fast = [b for cs in courses[9:14] for b in cs]
    anim.assemble_piece_by_piece(fast, f_build, 44, lambda i, o: (0, 0, 9.0), piece_dur=7)
    top = courses[14]
    core.key_hidden(top[0], until=f_lock - 6)
    anim.fly_in_and_lock(top[0], f_lock - 6, 8, (0, 0, 6))
    ring = top[1:]
    starts = []
    for i, b in enumerate(ring):
        a = i * math.tau / len(ring)
        s = f_lock + i * 4
        off = (5.5 * math.cos(a), 5.5 * math.sin(a), 3.5)
        anim.fly_in_and_lock(b, s, 10, off, overshoot=2.2)
        core.key_hidden(b, until=s)
        starts.append(s)
    zt = TOWER_FOOT.z + sm["H"] / 24 * 15
    c = Vector((TOWER_FOOT.x, TOWER_FOOT.y, zt))
    moves.orbit(scene, c, radius=(13.5, 11.0), height=(9.5, 10.5), a0=-55, a1=-15, frames=ctx.n,
                target=c + Vector((0, 0, -2.2)), lens=(26, 29))
    core.add_glare(scene, threshold=1.4, size=8)
    return {"sfx_events": {"stone-thud": f_build, "stone-lock": f_lock, "stone-lock-final": starts[-1] + 8}}


# ------------------------------------------------------------------ lens and beam
@scene_builder("lantern-room")
def lantern_room(scene, ctx):
    env, rocks = _rock_world(scene, ctx, "night")
    sm = lighthouses.smeaton_tower(scene, TOWER_FOOT, courses=24, merge=True)
    center = TOWER_FOOT + sm["lantern"]["center"]
    flame = fire.flames(scene, tuple(center + Vector((0, 0, -0.18))), size=0.16, f_on=1, grow=1, count=3, seed=31,
                        light_energy=25, frames=ctx.n, embers=0, strength=10)
    wick = core.lathe("Lamp", [(0.09, -0.45), (0.09, -0.18), (0.03, -0.17), (0.001, -0.17)], 16)
    wick.location = center
    wick.data.materials.append(lighthouses.mats()["iron"])
    lens = lighthouses.fresnel_lens(scene, tuple(center), R=0.6)
    f_lens = ctx.at("lens") + 2
    anim.assemble_piece_by_piece(lens["rings"], f_lens, 34,
                                 lambda i, o: tuple(Vector(o.location).normalized() * 1.6 + Vector((0, 0, 0.4)))
                                 if Vector(o.location).length > 1e-3 else (0, 0, 1.6 if i % 2 else -1.6),
                                 piece_dur=10)
    f_beam = ctx.at("beam") - 2
    gm = lens["material"]
    b = gm.node_tree.nodes[gm["bsdf"]]
    core.animate(b.inputs["Emission Strength"], "default_value", f_beam - 6, f_beam + 6, 0.0, 0.6, owner=gm.node_tree)
    fl = flame["light"]
    core.animate(fl.data, "energy", f_beam - 6, f_beam + 6, 25.0, 70.0, curve=core.ease_out)
    # soft warm fill so the inside of the lantern reads before the lamp brightens
    fill = bpy.data.lights.new("LanternFill", "POINT")
    fill.energy, fill.color, fill.shadow_soft_size = 18.0, (1.0, 0.78, 0.5), 0.6
    fo = bpy.data.objects.new("LanternFill", fill)
    scene.collection.objects.link(fo)
    fo.location = tuple(center + Vector((-0.4, -0.3, 0.7)))
    beam, piv = lighthouses.beam(scene, tuple(center), heading=55, length=420, r0=0.55, r1=17, pitch=-0.6,
                                 strength=2.0)
    beam.scale = (1, 1, 0.001)
    # inside the lantern the camera would look straight down the cone (white-out), so the lamp brightens
    # on "beam" and the beam itself shoots out once the camera has backed out through the glass
    f_out_word = ctx.at("You")
    f_reveal = f_beam + 4 + int(0.22 * (f_out_word - f_beam - 4))
    core.animate(beam, "scale", f_reveal, f_reveal + 14, (0.4, 0.4, 0.001), (1, 1, 1), curve=core.ease_out)
    core.key_hidden(beam, until=f_reveal)
    core.animate(piv, "rotation_euler", f_beam, ctx.n, (0, 0, math.radians(-55)), (0, 0, math.radians(-75)),
                 curve=lambda u: u)
    c = center
    f_out = ctx.at("You")
    moves.camera_path(scene, [
        {"pos": tuple(c + Vector((-0.74, -0.52, 0.14))), "target": tuple(c + Vector((0, 0, -0.05))), "lens": 24},
        {"pos": tuple(c + Vector((-0.66, -0.47, 0.2))), "target": tuple(c + Vector((0, 0, -0.02))), "lens": 24},
        {"pos": tuple(c + Vector((-4.5, -7.0, 1.0))), "target": tuple(c + Vector((4, 4, -0.5))), "lens": 24},
        {"pos": tuple(c + Vector((-12.0, -21.0, 5.0))), "target": tuple(c + Vector((30, 20, -6))), "lens": 22}],
        ctx.n, breathe=0.5)
    # hold inside until "beam", then travel out: re-time the path so the first two points fill that span
    _retime_camera(scene, [1, f_beam + 4, f_out, ctx.n])
    core.add_glare(scene, threshold=0.9, size=8)
    return {"sfx_events": {"glass-clink": f_lens, "beam-whoosh": f_reveal}}


def _retime_camera(scene, marks):
    """camera_path spaces points evenly; remap its keys so point i lands on frame marks[i]."""
    cam = scene.camera
    tgt = bpy.data.objects[cam.name + "Target"]
    n = len(marks) - 1
    f_last = marks[-1]

    def remap(f):
        u = (f - 1) / max(1, f_last - 1) * n
        i = min(int(u), n - 1)
        t = u - i
        return marks[i] + (marks[i + 1] - marks[i]) * t
    for o in (cam, tgt, cam.data):
        for fc in core.fcurves(o):
            for kp in fc.keyframe_points:
                kp.co.x = remap(kp.co.x)
                kp.handle_left.x = kp.co.x
                kp.handle_right.x = kp.co.x


# ------------------------------------------------------------------ three lights on a coast
@scene_builder("coastline-three-lighthouses")
def coastline(scene, ctx):
    """The coast runs away from camera along +X, so the three lights stack near / mid / far in a
    vertical frame. Camera starts on the near light (it spins) and pulls back along the coast."""
    env = ocean_night.build(scene, "night", wave_intensity=0.55, frames=ctx.n, fps=ctx.fps, center=(-120, -10),
                            overrides={"fog_density": 0.0028, "exposure": 2.0, "fog_start": 60, "sun_strength": 1.4})
    shore = lambda x: 40 + 10 * math.sin(x * 0.025) + 5 * math.sin(x * 0.07 + 1)
    land = coast.land(scene, shore, (-300, 420), (10, 260), height=22, res=(260, 80), cliff_width=7, seed=8,
                      land_side=1, hill=10)
    specs = [(-150, "Fl(1)", 0.2), (-10, "Fl(2)", 0.9), (150, "Oc", 0.0)]
    lhs = []
    for x, pat, ph in specs:
        y = shore(x) + 9
        z = coast.ground_z(land, x, y)
        lh = lighthouses.coastal_lighthouse(scene, (x, y, z - 0.5), height=16, stripe=(pat != "Oc"),
                                            beams=1 if pat == "Fl(1)" else 2)
        lhs.append(lh)
        em = lh["lamp_mat"].node_tree.nodes["Principled BSDF"]
        anim.pulse(em.inputs["Emission Strength"], "default_value", pat, 1, ctx.n, ctx.fps, 80.0, 0.5, phase=ph,
                   owner=lh["lamp_mat"].node_tree)
        for i, (b, piv) in enumerate(lh["beams"]):
            b.scale = (1.6, 1.6, 1.0)
            g = b.active_material.node_tree.nodes[b.active_material["gain"]]
            anim.pulse(g.inputs[1], "default_value", pat, 1, ctx.n, ctx.fps, 3.4, 0.15, phase=ph,
                       owner=b.active_material.node_tree)
            spin = 120 if pat != "Oc" else 25
            core.animate(piv, "rotation_euler", 1, ctx.n, (0, 0, math.radians(150 + 180 * i)),
                         (0, 0, math.radians(150 + 180 * i + spin * ctx.n / ctx.fps)), curve=lambda u: u, step=3)
        ld = bpy.data.lights.new("LHGlow", "POINT")
        ld.color = hex_rgba("#ffe2b0")[:3]
        ld.energy = 0
        ld.shadow_soft_size = 1.0
        lo = bpy.data.objects.new("LHGlow", ld)
        scene.collection.objects.link(lo)
        lo.location = (x, y - 3, z + 17.5)
        anim.pulse(ld, "energy", pat, 1, ctx.n, ctx.fps, 60000.0, 0.0, phase=ph)
    sailing_ship.build(scene, location=(-110, 0, -0.5), heading=-10, bob=0.8)
    near = lhs[0]["root"].location
    lamp = near + Vector((0, 0, 17))
    moves.camera_path(scene, [
        {"pos": tuple(lamp + Vector((-12, -16, 1.5))), "target": tuple(lamp), "lens": 30},
        {"pos": tuple(lamp + Vector((-60, -60, 18))), "target": tuple(lamp + Vector((60, 10, -6))), "lens": 28},
        {"pos": (-270, -40, 48), "target": (-30, 45, 10), "lens": 30}], ctx.n)
    core.add_glare(scene, threshold=0.9, size=8)
    return {"sfx_events": {}}

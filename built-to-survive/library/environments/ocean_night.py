"""Reusable environment: open sea with stylised animated waves, foam, sky, moon/sun and fog.

    build(scene, time_of_day="night", wave_intensity=0.6, frames=150)

`time_of_day` is "night" (deep-blue moonlight, the channel's default threat setting) or "day"
(warm sun). Every video set at sea starts from this; the props (ship, rocks, towers) go on top.
Returns a dict of handles: ocean, far_sea, sun, moon, presets.
"""
import math

import bpy
from mathutils import Vector

from library import core
from library.core import _n, hex_rgba

PRESETS = {
    "night": {
        "hdri": "kloppenheim_07_puresky",
        "hdri_strength": 0.11,
        "sky_tint": "#5d7fd6",
        "hdri_rotation": 200,
        "sun_color": "#a9c1ff",
        "sun_strength": 0.9,
        "sun_angle": 2.0,
        "sun_elev": 13,
        "sun_azim": 4,          # degrees from the camera's forward axis (+Y), positive = right
        "moon": True,
        "sun_specular": 0.45,
        "water_deep": "#03111c",
        "water_crest": "#1a5a73",
        "water_glow": 0.08,
        "foam": "#b8c9de",
        "fog": "#0c1a2c",
        "fog_density": 0.009,
        "fog_start": 25,
        "exposure": 1.1,
    },
    "day": {
        "hdri": "kloofendal_48d_partly_cloudy_puresky",
        "hdri_strength": 0.9,
        "sky_tint": "#ffffff",
        "hdri_rotation": 140,
        "sun_color": "#ffe2bd",
        "sun_strength": 3.2,
        "sun_angle": 3.0,
        "sun_elev": 32,
        "sun_azim": -55,
        "moon": False,
        "sun_specular": 1.0,
        "water_deep": "#0c3444",
        "water_crest": "#21707c",
        "water_glow": 0.07,
        "foam": "#f4f7f8",
        "fog": "#b9cddc",
        "fog_density": 0.0045,
        "fog_start": 30,
        "exposure": 0.0,
    },
    "storm": {
        "hdri": "kloofendal_overcast_puresky",
        "hdri_strength": 0.16,
        "sky_tint": "#8796a8",
        "hdri_rotation": 90,
        "sun_color": "#9fb2c8",
        "sun_strength": 0.7,
        "sun_angle": 12.0,
        "sun_elev": 35,
        "sun_azim": -30,
        "moon": False,
        "sun_specular": 0.6,
        "water_deep": "#06141a",
        "water_crest": "#23474f",
        "water_glow": 0.05,
        "foam": "#d8e2ea",
        "fog": "#2a3540",
        "fog_density": 0.016,
        "fog_start": 12,
        "exposure": 0.9,
    },
    "dusk": {
        "hdri": "qwantani_dusk_2_puresky",
        "hdri_strength": 0.55,
        "sky_tint": "#ffffff",
        "hdri_rotation": 170,
        "sun_color": "#ff9a5c",
        "sun_strength": 1.6,
        "sun_angle": 3.0,
        "sun_elev": 6,
        "sun_azim": -35,
        "moon": False,
        "sun_specular": 0.8,
        "water_deep": "#0b2230",
        "water_crest": "#2a5763",
        "water_glow": 0.06,
        "foam": "#efe0d4",
        "fog": "#6d6a78",
        "fog_density": 0.0055,
        "fog_start": 30,
        "exposure": 0.4,
    },
}


def _world(scene, p):
    world = bpy.data.worlds.new("BTS_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = _n(nt, "ShaderNodeTexCoord", (-1000, 0))
    mp = _n(nt, "ShaderNodeMapping", (-800, 0))
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(p["hdri_rotation"]))
    env = _n(nt, "ShaderNodeTexEnvironment", (-600, 0))
    env.image = bpy.data.images.load(str(next((core.POLYHAVEN / p["hdri"]).glob("*.hdr"))), check_existing=True)
    tint = _n(nt, "ShaderNodeMix", (-350, 0), data_type="RGBA", blend_type="MULTIPLY")
    tint.inputs["Factor"].default_value = 1.0
    tint.inputs[7].default_value = hex_rgba(p["sky_tint"])
    bg = _n(nt, "ShaderNodeBackground", (-100, 0))
    bg.inputs["Strength"].default_value = p["hdri_strength"]
    out = _n(nt, "ShaderNodeOutputWorld", (150, 0))
    L = nt.links.new
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    L(mp.outputs["Vector"], env.inputs["Vector"])
    L(env.outputs["Color"], tint.inputs[6])
    L(tint.outputs[2], bg.inputs["Color"])
    L(bg.outputs[0], out.inputs["Surface"])
    world["bg"] = bg.name
    world["tint"] = tint.name
    world["env"] = env.name
    world["mapping"] = mp.name
    return world


def _sun_dir(p):
    el, az = math.radians(p["sun_elev"]), math.radians(p["sun_azim"])
    # direction FROM the scene TO the light (camera looks along +Y)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


def _lights(scene, p):
    d = _sun_dir(p)
    sun_data = bpy.data.lights.new("Sun" if not p["moon"] else "Moonlight", "SUN")
    sun_data.color = hex_rgba(p["sun_color"])[:3]
    sun_data.energy = p["sun_strength"]
    sun_data.angle = math.radians(p["sun_angle"])
    sun_data.specular_factor = p["sun_specular"]
    sun = bpy.data.objects.new(sun_data.name, sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    moon = None
    if p["moon"]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=22, location=d * 1100, segments=32, ring_count=16)
        moon = bpy.context.object
        moon.name = "Moon"
        m = core.flat_material("Moon", hex_rgba("#dfe8ff"), emission=hex_rgba("#dfe8ff"),
                               emission_strength=9.0, fog=False)
        moon.data.materials.append(m)
        moon.visible_shadow = False
        moon.visible_glossy = False   # the lamp makes the glitter path; a mirrored disc reads as a blob
    return sun, moon


def water_material(p, name="Water"):
    mat = core.new_material(name)
    nt = mat.node_tree
    L = nt.links.new
    geo = _n(nt, "ShaderNodeNewGeometry", (-1400, 200))
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-1200, 200))
    hmap = _n(nt, "ShaderNodeMapRange", (-1000, 200))
    hmap.inputs["From Min"].default_value = -1.0
    hmap.inputs["From Max"].default_value = 1.2
    L(geo.outputs["Position"], sep.inputs[0])
    L(sep.outputs["Z"], hmap.inputs["Value"])
    body = _n(nt, "ShaderNodeMix", (-750, 300), data_type="RGBA")
    mat["body"] = body.name
    body.inputs[6].default_value = hex_rgba(p["water_deep"])
    body.inputs[7].default_value = hex_rgba(p["water_crest"])
    L(hmap.outputs[0], body.inputs["Factor"])

    # foam: ocean-modifier foam attribute, broken up by noise so it reads as streaks, not blobs
    fa = _n(nt, "ShaderNodeAttribute", (-1400, -200), attribute_type="GEOMETRY", attribute_name="foam")
    tc = _n(nt, "ShaderNodeTexCoord", (-1400, -450))
    noise = _n(nt, "ShaderNodeTexNoise", (-1200, -450))
    noise.inputs["Scale"].default_value = 0.9
    noise.inputs["Detail"].default_value = 6
    noise.inputs["Roughness"].default_value = 0.6
    L(tc.outputs["Object"], noise.inputs["Vector"])
    fmul = _n(nt, "ShaderNodeMath", (-1000, -250), operation="MULTIPLY")
    L(fa.outputs["Fac"], fmul.inputs[0])
    nramp = _n(nt, "ShaderNodeMapRange", (-1000, -450))
    nramp.inputs["From Min"].default_value = 0.35
    nramp.inputs["From Max"].default_value = 0.65
    nramp.inputs["To Min"].default_value = 0.3
    L(noise.outputs["Fac"], nramp.inputs["Value"])
    L(nramp.outputs[0], fmul.inputs[1])
    fr = _n(nt, "ShaderNodeValToRGB", (-800, -250))
    fr.color_ramp.elements[0].position = 0.35
    fr.color_ramp.elements[1].position = 0.7
    L(fmul.outputs[0], fr.inputs["Fac"])
    # extra crest foam where waves peak, so foam sits on crests even when the attribute is thin
    crest = _n(nt, "ShaderNodeMapRange", (-800, -50))
    crest.inputs["From Min"].default_value = 0.68
    crest.inputs["From Max"].default_value = 1.0
    L(hmap.outputs[0], crest.inputs["Value"])
    cm = _n(nt, "ShaderNodeMath", (-600, -50), operation="MULTIPLY")
    L(crest.outputs[0], cm.inputs[0])
    L(nramp.outputs[0], cm.inputs[1])
    foam = _n(nt, "ShaderNodeMath", (-450, -150), operation="MAXIMUM")
    L(fr.outputs["Color"], foam.inputs[0])
    L(cm.outputs[0], foam.inputs[1])

    col = _n(nt, "ShaderNodeMix", (-300, 250), data_type="RGBA")
    L(foam.outputs[0], col.inputs["Factor"])
    L(body.outputs[2], col.inputs[6])
    col.inputs[7].default_value = hex_rgba(p["foam"])
    rough = _n(nt, "ShaderNodeMapRange", (-300, -100))
    rough.inputs["To Min"].default_value = 0.035
    rough.inputs["To Max"].default_value = 0.75
    L(foam.outputs[0], rough.inputs["Value"])

    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", (0, 100))
    bsdf.inputs["IOR"].default_value = 1.33
    L(col.outputs[2], bsdf.inputs["Base Color"])
    L(rough.outputs[0], bsdf.inputs["Roughness"])
    # fake subsurface glow on crests: the stylised "lit from inside" look of game water
    glow = _n(nt, "ShaderNodeMath", (-300, -300), operation="MULTIPLY")
    L(hmap.outputs[0], glow.inputs[0])
    glow.inputs[1].default_value = p["water_glow"]
    L(body.outputs[2], bsdf.inputs["Emission Color"])
    L(glow.outputs[0], bsdf.inputs["Emission Strength"])
    # small-scale ripples on top of the big waves
    bump_noise = _n(nt, "ShaderNodeTexNoise", (-600, -600))
    bump_noise.inputs["Scale"].default_value = 4.0
    bump_noise.inputs["Detail"].default_value = 10
    bump_noise.inputs["Roughness"].default_value = 0.7
    L(tc.outputs["Object"], bump_noise.inputs["Vector"])
    bump = _n(nt, "ShaderNodeBump", (-300, -550))
    bump.inputs["Strength"].default_value = 0.45
    L(bump_noise.outputs["Fac"], bump.inputs["Height"])
    L(bump.outputs["Normal"], bsdf.inputs["Normal"])
    core.finish_with_fog(mat, bsdf.outputs[0], (300, 100))
    return mat


def _ocean(scene, p, wave_intensity, frames, fps, t0=0.0, center=(0, 50)):
    bpy.ops.mesh.primitive_plane_add(size=2)
    ocean = bpy.context.object
    ocean.name = "Ocean"
    mod = ocean.modifiers.new("Ocean", "OCEAN")
    mod.geometry_mode = "GENERATE"
    mod.spatial_size = 50
    mod.repeat_x = mod.repeat_y = 4
    mod.resolution = 12
    mod.viewport_resolution = 4
    k = max(0.05, wave_intensity)
    mod.wave_scale = 0.45 + 0.75 * k
    mod.wind_velocity = 5 + 10 * k
    mod.choppiness = min(2.0, 1.2 + 0.6 * k)
    mod.wave_scale_min = 0.05
    mod.wave_alignment = 0.35
    mod.wave_direction = math.radians(30)
    mod.damping = 0.5
    mod.random_seed = 7
    mod.use_normals = True
    mod.use_foam = True
    mod.foam_layer_name = "foam"
    mod.foam_coverage = 0.2 + 0.25 * k
    # waves move in real time; linear so the sea never speeds up or slows down
    mod.time = t0
    mod.keyframe_insert("time", frame=1)
    mod.time = t0 + (frames - 1) / fps
    mod.keyframe_insert("time", frame=frames)
    for fc in core.fcurves(ocean):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"
    # centre the generated tile on the origin
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ocean.evaluated_get(dg)
    xs = [v.co.x for v in ev.data.vertices]
    ys = [v.co.y for v in ev.data.vertices]
    ocean.location = (-(min(xs) + max(xs)) / 2 + center[0], -(min(ys) + max(ys)) / 2 + center[1], 0)
    ocean.data.materials.append(water_material(p))
    for poly in ocean.data.polygons:
        poly.use_smooth = True

    # flat sea to the horizon beyond the animated tile (fog hides the seam)
    bpy.ops.mesh.primitive_plane_add(size=8000, location=(0, 0, -0.25))
    far = bpy.context.object
    far.name = "FarSea"
    far_p = dict(p, water_crest=p["water_deep"])
    far_mat = water_material(far_p, "FarWater")
    far.data.materials.append(far_mat)
    return ocean, far


def build(scene, time_of_day="night", wave_intensity=0.6, frames=150, fps=30, t0=0.0, center=(0, 50),
          overrides=None):
    """t0: ocean time (s) at frame 1, so the loop stage can end exactly where the hook starts."""
    p = dict(PRESETS[time_of_day], **(overrides or {}))
    core.set_fog(scene, hex_rgba(p["fog"])[:3], p["fog_density"], p["fog_start"])
    scene.view_settings.exposure = p["exposure"]
    _world(scene, p)
    sun, moon = _lights(scene, p)
    ocean, far = _ocean(scene, p, wave_intensity, frames, fps, t0, center)
    return {"ocean": ocean, "far_sea": far, "sun": sun, "moon": moon, "preset": p, "world": scene.world}


def timelapse(scene, env, to, f0, f1, curve=core.ease_in_out):
    """Blend sky, sun, fog, water and exposure from the current preset to preset `to` (e.g. day -> dusk
    -> night) between frames f0 and f1. The second sky is mixed in on top of the first."""
    a, b = env["preset"], dict(PRESETS[to])
    w = env["world"]
    nt = w.node_tree
    env_a = nt.nodes[w["env"]]
    mp = nt.nodes[w["mapping"]]
    tint = nt.nodes[w["tint"]]
    bg = nt.nodes[w["bg"]]
    env_b = _n(nt, "ShaderNodeTexEnvironment", (-600, -300))
    env_b.image = bpy.data.images.load(str(next((core.POLYHAVEN / b["hdri"]).glob("*.hdr"))), check_existing=True)
    mp_b = _n(nt, "ShaderNodeMapping", (-800, -300))
    mp_b.inputs["Rotation"].default_value = (0, 0, math.radians(b["hdri_rotation"]))
    nt.links.new(mp.inputs["Vector"].links[0].from_socket, mp_b.inputs["Vector"])
    nt.links.new(mp_b.outputs["Vector"], env_b.inputs["Vector"])
    # each sky goes through its own strength, then they cross-fade
    sa = _n(nt, "ShaderNodeMix", (-450, 150), data_type="RGBA", blend_type="MULTIPLY")
    sa.inputs["Factor"].default_value = 1.0
    sa.inputs[7].default_value = (a["hdri_strength"],) * 3 + (1,)
    sb = _n(nt, "ShaderNodeMix", (-450, -300), data_type="RGBA", blend_type="MULTIPLY")
    sb.inputs["Factor"].default_value = 1.0
    sb.inputs[7].default_value = tuple(x * b["hdri_strength"] for x in hex_rgba(b["sky_tint"])[:3]) + (1,)
    nt.links.new(env_a.outputs["Color"], sa.inputs[6])
    nt.links.new(env_b.outputs["Color"], sb.inputs[6])
    xf = _n(nt, "ShaderNodeMix", (-250, 0), data_type="RGBA")
    nt.links.new(sa.outputs[2], xf.inputs[6])
    nt.links.new(sb.outputs[2], xf.inputs[7])
    tint.inputs["Factor"].default_value = 1.0
    nt.links.new(xf.outputs[2], tint.inputs[6])
    tint.inputs[7].default_value = hex_rgba(a["sky_tint"])
    bg.inputs["Strength"].default_value = 1.0
    o = {"owner": nt}
    core.animate(xf.inputs["Factor"], "default_value", f0, f1, 0.0, 1.0, curve=curve, step=2, **o)
    core.animate(tint.inputs[7], "default_value", f0, f1, tuple(hex_rgba(a["sky_tint"])), (1, 1, 1, 1),
                 curve=curve, step=2, **o)
    # slide the clouds: the time-lapse feel
    core.animate(mp.inputs["Rotation"], "default_value", f0, f1, (0, 0, math.radians(a["hdri_rotation"])),
                 (0, 0, math.radians(a["hdri_rotation"] + 50)), curve=lambda u: u, step=2, **o)
    sun = env["sun"]
    core.animate(sun.data, "energy", f0, f1, a["sun_strength"], b["sun_strength"], curve=curve, step=2)
    core.animate(sun.data, "color", f0, f1, tuple(hex_rgba(a["sun_color"])[:3]), tuple(hex_rgba(b["sun_color"])[:3]),
                 curve=curve, step=2)
    d0, d1 = _sun_dir(a), _sun_dir(b)
    core.animate(sun, "rotation_euler", f0, f1, tuple((-d0).to_track_quat("-Z", "Y").to_euler()),
                 tuple((-d1).to_track_quat("-Z", "Y").to_euler()), curve=curve, step=2)
    core.animate(scene.view_settings, "exposure", f0, f1, a["exposure"], b["exposure"], curve=curve, step=2,
                 owner=scene)
    steps = 8
    for i in range(steps + 1):
        u = curve(i / steps)
        f = int(f0 + (f1 - f0) * i / steps)
        core.key_fog(scene, f, color=core.lerp(tuple(hex_rgba(a["fog"])[:3]), tuple(hex_rgba(b["fog"])[:3]), u),
                     density=a["fog_density"] + (b["fog_density"] - a["fog_density"]) * u)
    for mat in (env["ocean"].active_material, env["far_sea"].active_material):
        body = mat.node_tree.nodes[mat["body"]]
        core.animate(body.inputs[6], "default_value", f0, f1, tuple(hex_rgba(a["water_deep"])),
                     tuple(hex_rgba(b["water_deep"])), curve=curve, step=4, owner=mat.node_tree)
        if mat.name.startswith("Water"):
            core.animate(body.inputs[7], "default_value", f0, f1, tuple(hex_rgba(a["water_crest"])),
                         tuple(hex_rgba(b["water_crest"])), curve=curve, step=4, owner=mat.node_tree)
        else:
            core.animate(body.inputs[7], "default_value", f0, f1, tuple(hex_rgba(a["water_deep"])),
                         tuple(hex_rgba(b["water_deep"])), curve=curve, step=4, owner=mat.node_tree)


def lightning(scene, env, frames, strength=6.0):
    """Storm flashes: the sun and sky spike for 2-4 frames at the given frames."""
    sun = env["sun"]
    w = env["world"]
    bg = w.node_tree.nodes[w["bg"]]
    base_e, base_b = sun.data.energy, bg.inputs["Strength"].default_value
    for f in frames:
        for df, k in ((-1, 0), (0, 1), (1, 0.4), (2, 0.9), (4, 0)):
            sun.data.energy = base_e + strength * k
            sun.data.keyframe_insert("energy", frame=f + df)
            bg.inputs["Strength"].default_value = base_b * (1 + 5 * k)
            bg.inputs["Strength"].keyframe_insert("default_value", frame=f + df)

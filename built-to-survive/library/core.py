"""Blender-side helpers shared by every library item (run inside Blender's Python).

Scene reset and render settings, Poly Haven PBR materials, the shared distance fog,
and keyframe/easing helpers. Everything is built by code; no .blend files are needed.
"""
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
POLYHAVEN = ROOT / "assets" / "cache" / "polyhaven"


# ---------------------------------------------------------------- scene ----
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "BTS"
    return scene


def setup_render(scene, width=1080, height=1920, fps=30, frames=150, samples=16, preview=False):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 25 if preview else 100
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = frames
    ee = scene.eevee
    ee.taa_render_samples = 4 if preview else samples
    ee.use_shadows = True
    ee.shadow_ray_count = 1
    ee.shadow_step_count = 4
    ee.use_raytracing = False
    ee.use_gtao = True
    ee.gtao_distance = 1.5
    ee.fast_gi_method = "GLOBAL_ILLUMINATION"
    scene.render.film_transparent = False
    vs = scene.view_settings
    scene.display_settings.display_device = "sRGB"
    vs.view_transform = "AgX"
    vs.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    return scene


def add_glare(scene, threshold=1.0, size=7, mix=0.0, strength=1.0):
    """Soft bloom in the compositor (Eevee Next has no built-in bloom)."""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "BLOOM" if "BLOOM" in [i.identifier for i in glare.bl_rna.properties["glare_type"].enum_items] else "FOG_GLOW"
    glare.quality = "MEDIUM"
    glare.threshold = threshold
    glare.size = size
    glare.mix = mix
    if hasattr(glare, "strength"):
        glare.strength = strength
    out = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], out.inputs["Image"])


# ------------------------------------------------------------ materials ----
def _n(nt, kind, loc=(0, 0), **props):
    node = nt.nodes.new(kind)
    node.location = loc
    for k, v in props.items():
        setattr(node, k, v)
    return node


def fog_group():
    """Node group 'BTS_Fog': mixes a shader towards an emissive fog colour with camera distance.

    Fog colour/density come from the scene's custom properties (set by the environment), via
    Attribute nodes of type VIEW_LAYER, so every material follows the environment's fog.
    """
    if "BTS_Fog" in bpy.data.node_groups:
        return bpy.data.node_groups["BTS_Fog"]
    g = bpy.data.node_groups.new("BTS_Fog", "ShaderNodeTree")
    g.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
    g.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    gi = _n(g, "NodeGroupInput", (-900, 0))
    go = _n(g, "NodeGroupOutput", (400, 0))
    cam = _n(g, "ShaderNodeCameraData", (-900, -200))
    col = _n(g, "ShaderNodeAttribute", (-500, -400), attribute_type="VIEW_LAYER", attribute_name="fog_color")
    dens = _n(g, "ShaderNodeAttribute", (-900, -400), attribute_type="VIEW_LAYER", attribute_name="fog_density")
    start = _n(g, "ShaderNodeAttribute", (-900, -550), attribute_type="VIEW_LAYER", attribute_name="fog_start")
    sub = _n(g, "ShaderNodeMath", (-700, -200), operation="SUBTRACT", use_clamp=True)
    mul = _n(g, "ShaderNodeMath", (-550, -200), operation="MULTIPLY")
    neg = _n(g, "ShaderNodeMath", (-400, -200), operation="MULTIPLY")
    neg.inputs[1].default_value = -1.0
    ex = _n(g, "ShaderNodeMath", (-250, -200), operation="EXPONENT")
    inv = _n(g, "ShaderNodeMath", (-100, -200), operation="SUBTRACT", use_clamp=True)
    inv.inputs[0].default_value = 1.0
    emit = _n(g, "ShaderNodeEmission", (-100, -400))
    mix = _n(g, "ShaderNodeMixShader", (200, 0))
    L = g.links.new
    L(cam.outputs["View Distance"], sub.inputs[0])
    L(start.outputs["Fac"], sub.inputs[1])
    L(sub.outputs[0], mul.inputs[0])
    L(dens.outputs["Fac"], mul.inputs[1])
    L(mul.outputs[0], neg.inputs[0])
    L(neg.outputs[0], ex.inputs[0])
    L(ex.outputs[0], inv.inputs[1])
    L(col.outputs["Color"], emit.inputs["Color"])
    L(inv.outputs[0], mix.inputs["Fac"])
    L(gi.outputs[0], mix.inputs[1])
    L(emit.outputs[0], mix.inputs[2])
    L(mix.outputs[0], go.inputs[0])
    return g


def set_fog(scene, color, density, start=0.0):
    vl = bpy.context.view_layer
    vl["fog_color"] = list(color) + ([1.0] if len(color) == 3 else [])
    vl["fog_density"] = float(density)
    vl["fog_start"] = float(start)


def finish_with_fog(mat, shader_socket, loc=(400, 0)):
    """Route a material's final shader through BTS_Fog into the output."""
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or _n(nt, "ShaderNodeOutputMaterial")
    out.location = (loc[0] + 250, loc[1])
    fg = _n(nt, "ShaderNodeGroup", loc)
    fg.node_tree = fog_group()
    nt.links.new(shader_socket, fg.inputs[0])
    nt.links.new(fg.outputs[0], out.inputs["Surface"])
    return fg


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    return mat


def pbr_material(name, tex, scale=1.0, tint=(1, 1, 1, 1), rough_mult=1.0, normal_strength=1.0,
                 box=True, rotate_z=0.0, bump_from_diffuse=0.0, fog=True):
    """Principled material from a Poly Haven texture set (diff/nor_gl/rough), box-projected."""
    mat = new_material(name)
    nt = mat.node_tree
    d = POLYHAVEN / tex
    tc = _n(nt, "ShaderNodeTexCoord", (-1300, 0))
    mp = _n(nt, "ShaderNodeMapping", (-1100, 0))
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (0, 0, rotate_z)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def img(kind, loc, non_color):
        f = next(d.glob(f"{tex}_{kind}_*"))
        node = _n(nt, "ShaderNodeTexImage", loc)
        node.image = bpy.data.images.load(str(f), check_existing=True)
        if non_color:
            node.image.colorspace_settings.name = "Non-Color"
        if box:
            node.projection = "BOX"
            node.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], node.inputs["Vector"])
        return node

    diff = img("diff", (-800, 300), False)
    rough = img("rough", (-800, 0), True)
    nor = img("nor_gl", (-800, -300), True)
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", (-200, 0))
    tintn = _n(nt, "ShaderNodeMix", (-500, 300), data_type="RGBA", blend_type="MULTIPLY")
    tintn.inputs["Factor"].default_value = 1.0
    tintn.inputs[7].default_value = tint
    nt.links.new(diff.outputs["Color"], tintn.inputs[6])
    nt.links.new(tintn.outputs[2], bsdf.inputs["Base Color"])
    rm = _n(nt, "ShaderNodeMath", (-500, 0), operation="MULTIPLY", use_clamp=True)
    rm.inputs[1].default_value = rough_mult
    nt.links.new(rough.outputs["Color"], rm.inputs[0])
    nt.links.new(rm.outputs[0], bsdf.inputs["Roughness"])
    nm = _n(nt, "ShaderNodeNormalMap", (-500, -300))
    nm.inputs["Strength"].default_value = normal_strength
    nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if fog:
        finish_with_fog(mat, bsdf.outputs[0], (100, 0))
    else:
        out = _n(nt, "ShaderNodeOutputMaterial", (200, 0))
        nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    mat["bsdf"] = bsdf.name
    return mat


def flat_material(name, color, roughness=0.6, emission=None, emission_strength=0.0, fog=True,
                  two_sided_translucency=0.0):
    mat = new_material(name)
    nt = mat.node_tree
    bsdf = _n(nt, "ShaderNodeBsdfPrincipled", (-200, 0))
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    shader = bsdf.outputs[0]
    if two_sided_translucency > 0:
        tr = _n(nt, "ShaderNodeBsdfTranslucent", (-200, -300))
        tr.inputs["Color"].default_value = color
        mx = _n(nt, "ShaderNodeMixShader", (100, -100))
        mx.inputs["Fac"].default_value = two_sided_translucency
        nt.links.new(bsdf.outputs[0], mx.inputs[1])
        nt.links.new(tr.outputs[0], mx.inputs[2])
        shader = mx.outputs[0]
    if fog:
        finish_with_fog(mat, shader, (300, 0))
    else:
        out = _n(nt, "ShaderNodeOutputMaterial", (400, 0))
        nt.links.new(shader, out.inputs["Surface"])
    return mat


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


# ------------------------------------------------------------ animation ----
def key(obj, path, frame, value, interp="BEZIER", easing="EASE_IN_OUT", index=-1):
    """Insert one keyframe; BEZIER + EASE_IN_OUT gives the ease-in-out every move must have."""
    target = obj
    if "." in path:
        *parts, path = path.split(".")
        for p in parts:
            target = getattr(target, p)
    setattr(target, path, value)
    target.keyframe_insert(data_path=path, frame=frame, index=index)
    ad = obj.animation_data if hasattr(obj, "animation_data") else None
    action = ad.action if ad else None
    if action:
        for fc in _fcurves(action):
            for kp in fc.keyframe_points:
                if int(round(kp.co[0])) == frame:
                    kp.interpolation = interp
                    kp.easing = easing
                    kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"


def _fcurves(action):
    if hasattr(action, "fcurves") and len(action.fcurves):
        return action.fcurves
    out = []
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def fcurves(obj):
    ad = obj.animation_data
    return _fcurves(ad.action) if ad and ad.action else []


def add_noise(obj, data_path, index, strength, scale, phase=0.0, offset=0.0):
    """Organic drift (bobbing ships, camera breathing) with an F-curve Noise modifier."""
    fc = next((f for f in fcurves(obj) if f.data_path == data_path and f.array_index == index), None)
    if fc is None:
        prop = getattr(obj, data_path)
        obj.keyframe_insert(data_path=data_path, index=index, frame=bpy.context.scene.frame_start)
        fc = next(f for f in fcurves(obj) if f.data_path == data_path and f.array_index == index)
    m = fc.modifiers.new("NOISE")
    m.strength = strength
    m.scale = scale
    m.phase = phase
    m.offset = offset
    m.blend_in = 0
    return m


def look_at(obj, target):
    from mathutils import Vector
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def deg(v):
    return math.radians(v)

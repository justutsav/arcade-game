"""Render every rider skin, lean frame and size through the sprite camera. Runs inside Blender.

    blender -b --factory-startup -P tools/blender/render_sprite.py -- --job JOB.json --out DIR

The job file is written by tools/render_riders.py (sprite camera from assets/source3d/poses.json, canvas
and sizes, poses, skins with their colour roles and dims). Writes:

    DIR/<skin>/<size>/k<k>/<frame>.png      colour render, canvas x k (tread pattern A)
    DIR/<skin>/<size>/kb<k>/<frame>.png     the same with tread pattern B (wheels turned by half a band)
    DIR/<skin>/<size>/id_k<k>/<frame>.png   R = part index, G = view depth over depth_range_m
    DIR/<skin>/<size>/k<k>/crash_*.png      crash frames (rider alone, bike alone; colour + id pass, crash canvas)
    DIR/shadow/<frame>.png                  ground shadow: vertical projection of bike + rider, flat colour, full size, canvas x k
    DIR/pole/pole_k<k>.png, road_k<k>.png   1 m vertical pole on the anchor, 1 m line on the road pointing forward
    DIR/render_info.json                    camera, anchors, palettes, part ids, per-frame checks, timings
    job["blend_path"]                       the player's bike + rider, upright, PBR materials (optional)

Camera (CONTRACT.md section 2, poses.json sprite_camera): orthographic, behind the bike, looking forward
and down by elevation_deg, exactly ppm (x size scale) pixels per metre everywhere; lens shift puts the
rear contact on the canvas point contact_px.

Toon look: every material is emission only; its colour comes from a constant ColorRamp driven by
dot(normal, light), so each material renders in at most three flat tones. Decals (stripes,
chevron, panels, plate number) switch to a second tone set by a mask on Generated coordinates.
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moto_rig  # noqa: E402
from palette_tones import build_palette, hex_to_rgb, tones_for  # noqa: E402


def srgb_to_linear(c8):
    out = []
    for c in c8:
        c = c / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def enum_ids(rna_type, prop):
    return [i.identifier for i in rna_type.bl_rna.properties[prop].enum_items]


def setup_scene():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    scene = bpy.context.scene
    scene.render.engine = next(e for e in enum_ids(bpy.types.RenderSettings, "engine") if "EEVEE" in e)
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filter_size = bpy.types.RenderSettings.bl_rna.properties["filter_size"].hard_min
    scene.render.dither_intensity = 0.0
    scene.eevee.taa_render_samples = 1
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    img = scene.render.image_settings
    img.file_format = "PNG"
    img.color_mode = "RGBA"
    img.color_depth = "8"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("world")
    scene.world.color = (0, 0, 0)
    return scene


# ---------------------------------------------------------------- materials

class Nodes:
    """Tiny helper to wire math nodes."""

    def __init__(self, nt):
        self.nt = nt
        self.gen = None

    def math(self, op, a, b=None):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.nt.links.new(v, n.inputs[i])
        return n.outputs[0]

    def g(self, axis):
        if self.gen is None:
            tc = self.nt.nodes.new("ShaderNodeTexCoord")
            sep = self.nt.nodes.new("ShaderNodeSeparateXYZ")
            self.nt.links.new(tc.outputs["Generated"], sep.inputs[0])
            self.gen = sep
        return self.gen.outputs["XYZ".index(axis.upper())]

    def mask(self, m, name):
        if "all" in m:
            out = None
            for sub in m["all"]:
                s = self.mask(sub, name)
                out = s if out is None else self.math("MULTIPLY", out, s)
            return out
        if "stripe" in m:
            return self.math("LESS_THAN", self.math("ABSOLUTE", self.math("SUBTRACT", self.g(m["stripe"]), m["c"])), m["half"])
        if "band" in m:
            g = self.g(m["band"])
            return self.math("MULTIPLY", self.math("GREATER_THAN", g, m["lo"]), self.math("LESS_THAN", g, m["hi"]))
        if "chevron" in m:
            z0, slope, half = m["chevron"]
            gx, gy, gz = self.g("x"), self.g("y"), self.g("z")
            arm = self.math("SUBTRACT", self.math("ABSOLUTE", self.math("SUBTRACT", gx, 0.5)),
                            self.math("MULTIPLY", self.math("SUBTRACT", gz, z0), slope))
            on = self.math("LESS_THAN", self.math("ABSOLUTE", arm), half)
            return self.math("MULTIPLY", self.math("MULTIPLY", on, self.math("GREATER_THAN", gz, z0 - half)),
                             self.math("LESS_THAN", gy, 0.5))
        if "ring" in m:  # lo < distance from the local box centre in the y-z plane < hi (tyre sidewall band)
            dy, dz = self.math("SUBTRACT", self.g("y"), 0.5), self.math("SUBTRACT", self.g("z"), 0.5)
            r = self.math("SQRT", self.math("ADD", self.math("MULTIPLY", dy, dy), self.math("MULTIPLY", dz, dz)))
            return self.math("MULTIPLY", self.math("GREATER_THAN", r, m["ring"][0]), self.math("LESS_THAN", r, m["ring"][1]))
        if "tread" in m:  # n regular grooves around the wheel axle (local X): angle from the Generated y, z
            n_grooves, duty, lo, hi = m["tread"]
            ph = self.nt.nodes.new("ShaderNodeValue")
            ph.name = ph.label = "tread_phase"  # in pitches: 0 = pattern A, 0.5 = pattern B (render_sprite main)
            nn = self.nt.nodes.new("ShaderNodeValue")
            nn.name = nn.label = "tread_n"  # bands per turn (whole number: no seam), set per size by render_sprite main
            nn.outputs[0].default_value = n_grooves
            ang = self.math("ARCTAN2", self.math("SUBTRACT", self.g("z"), 0.5), self.math("SUBTRACT", self.g("y"), 0.5))
            t = self.math("ADD", self.math("MULTIPLY", self.math("MULTIPLY", ang, 1 / (2 * math.pi)), nn.outputs[0]), ph.outputs[0])
            on = self.math("LESS_THAN", self.math("FLOORED_MODULO", t, 1.0), duty)
            # phi: radians round the wheel from the contact (bottom, ang -90 deg) towards the rear (-Y, ang +-180 deg)
            phi = self.math("FLOORED_MODULO", self.math("SUBTRACT", -math.pi / 2, ang), 2 * math.pi)
            win = self.math("MULTIPLY", self.math("GREATER_THAN", phi, math.radians(lo)), self.math("LESS_THAN", phi, math.radians(hi)))
            return self.math("MULTIPLY", on, win)
        if "bitmap" in m:
            rows = m["bitmap"]
            w, h = len(rows[0]), len(rows)
            key = f"bitmap_{name}_{w}x{h}"  # per size: skins with 1- and 2-digit numbers need different images
            img = bpy.data.images.get(key) or bpy.data.images.new(key, w, h, alpha=True)
            px = []
            for r in reversed(rows):  # image row 0 is the bottom
                for c in r:
                    v = 1.0 if c == "1" else 0.0
                    px += [v, v, v, 1.0]
            img.pixels[:] = px
            x0, x1, z0, z1 = m["box"]
            tex = self.nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.interpolation = "Closest"
            tex.extension = "CLIP"
            uv = self.nt.nodes.new("ShaderNodeCombineXYZ")
            self.nt.links.new(self.math("DIVIDE", self.math("SUBTRACT", self.g("x"), x0), x1 - x0), uv.inputs[0])
            self.nt.links.new(self.math("DIVIDE", self.math("SUBTRACT", self.g("z"), z0), z1 - z0), uv.inputs[1])
            self.nt.links.new(uv.outputs[0], tex.inputs["Vector"])
            return self.math("GREATER_THAN", tex.outputs["Color"], 0.5)
        raise ValueError(f"unknown mask {m}")


def toon_material(mat, layers, light):
    """layers: [(tones [shadow, mid, high] as RGB tuples, mask or None)]; the first is the base."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N = Nodes(nt)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector(light["to_light"]).normalized()
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    shader = None
    for tones, mask in layers:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        els = ramp.color_ramp.elements
        els[0].position = 0.0
        els[1].position = light["mid_from"]
        els.new(light["highlight_from"])
        for el, rgb in zip(els, tones):
            el.color = (*srgb_to_linear(rgb), 1.0)
        nt.links.new(dot.outputs["Value"], ramp.inputs["Fac"])
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
        if shader is None:
            shader = emit.outputs[0]
            continue
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(N.mask(mask, mat.name), mix.inputs["Fac"])
        nt.links.new(shader, mix.inputs[1])
        nt.links.new(emit.outputs[0], mix.inputs[2])
        shader = mix.outputs[0]
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(shader, out.inputs["Surface"])


def pbr_material(mat, layers, roughness):
    """Principled BSDF for the 3-D game: base colour = mid tone, decals mixed in by the same masks."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N = Nodes(nt)
    col = None
    for tones, mask in layers:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*srgb_to_linear(tones[1]), 1.0)
        if col is None:
            col = rgb.outputs[0]
            continue
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(N.mask(mask, mat.name), mix.inputs["Factor"])
        nt.links.new(col, mix.inputs[6])
        nt.links.new(rgb.outputs[0], mix.inputs[7])
        col = mix.outputs[2]
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    nt.links.new(col, bsdf.inputs["Base Color"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    mat.diffuse_color = (*srgb_to_linear(layers[0][0][1]), 1.0)


def material_layers(skin, for_3d=False):
    """{material name: [(tones, mask)]} for one skin; tones resolved from its colour roles."""
    roles = dict(skin["roles"], **(skin.get("roles_3d", {}) if for_3d else {}))
    out = {}
    for name, (base, decals) in moto_rig.material_specs(skin["number"]).items():
        out[name] = [(tones_for(roles[base], None), None)] + [(tones_for(roles[r], None), m) for r, m in decals]
    return out


def id_material(depth_range):
    """Override material: R = object pass_index / 255, G = view depth mapped to 0..1 over depth_range."""
    mat = bpy.data.materials.new("id_pass")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    info = nt.nodes.new("ShaderNodeObjectInfo")
    camd = nt.nodes.new("ShaderNodeCameraData")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = 255.0
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs[1].default_value, rng.inputs[2].default_value = depth_range
    xyz = nt.nodes.new("ShaderNodeCombineXYZ")
    emit = nt.nodes.new("ShaderNodeEmission")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(info.outputs["Object Index"], div.inputs[0])
    nt.links.new(camd.outputs["View Z Depth"], rng.inputs[0])
    nt.links.new(div.outputs[0], xyz.inputs[0])
    nt.links.new(rng.outputs[0], xyz.inputs[1])
    nt.links.new(xyz.outputs[0], emit.inputs["Color"])
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


def flat_material(name, hexcol):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (*srgb_to_linear(hex_to_rgb(hexcol)), 1.0)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(emit.outputs[0], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------- camera

CAM_DIST_M = 10.0  # orthographic: the distance only sets the depth pass range


def make_camera(scene, cam):
    data = bpy.data.cameras.new("sprite_camera")
    ob = bpy.data.objects.new("sprite_camera", data)
    scene.collection.objects.link(ob)
    scene.camera = ob
    data.type = "ORTHO"
    data.sensor_fit = "HORIZONTAL"
    data.clip_start, data.clip_end = 0.05, 100.0
    el = math.radians(cam["elevation_deg"])
    ob.rotation_euler = (math.pi / 2 - el, 0.0, 0.0)  # looking along +Y, pitched down by the elevation
    ob.location = -Vector((0.0, math.cos(el), -math.sin(el))) * CAM_DIST_M  # view axis through the rear contact
    return ob


def aim_camera(scene, ob, cam, width, height, contact_xy, scale):
    """Frame `width` x `height` px at cam['ppm'] * scale px per metre so that the rear contact (world origin,
    on the view axis) lands on the continuous pixel position contact_xy."""
    scene.render.resolution_x, scene.render.resolution_y = width, height
    ob.data.ortho_scale = width / (cam["ppm"] * scale)
    ob.data.shift_x = (width / 2 - contact_xy[0]) / width
    ob.data.shift_y = (contact_xy[1] - height / 2) / width  # horizontal fit: shift unit is the frame width
    bpy.context.view_layer.update()


def to_pixel(scene, cam, point):
    p = world_to_camera_view(scene, cam, point)
    return (p.x * scene.render.resolution_x, (1 - p.y) * scene.render.resolution_y)


def render(scene, path, k, w, h):
    scene.render.resolution_x, scene.render.resolution_y = w * k, h * k
    scene.render.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    scene.render.resolution_x, scene.render.resolution_y = w, h
    return time.perf_counter() - t0


def render_ids(scene, mat, path, k, w, h):
    vs = scene.view_settings
    old = vs.view_transform
    vs.view_transform = "Raw"
    bpy.context.view_layer.material_override = mat
    try:
        return render(scene, path, k, w, h)
    finally:
        bpy.context.view_layer.material_override = None
        vs.view_transform = old


def set_tread_phase(v, n=None):
    for mat in bpy.data.materials:
        if mat.node_tree is not None and "tread_phase" in mat.node_tree.nodes:
            mat.node_tree.nodes["tread_phase"].outputs[0].default_value = v
            if n is not None:
                mat.node_tree.nodes["tread_n"].outputs[0].default_value = n


# ---------------------------------------------------------------- shadow, pole

def flat_shadow(name, mat):
    """Vertical projection of every rig part onto the road (z = 2 mm): one flat mesh."""
    old = bpy.data.objects.get(name)
    if old is not None:
        me = old.data
        bpy.data.objects.remove(old)
        bpy.data.meshes.remove(me)
    verts, faces = [], []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "part" in ob:
            mw, n = ob.matrix_world, len(verts)
            verts += [((mw @ v.co).x, (mw @ v.co).y, 0.002) for v in ob.data.vertices]
            faces += [[n + i for i in p.vertices] for p in ob.data.polygons]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def view_matrix(view_deg, contact):
    """Side view (CONTRACT 3.1 '#y'): turn the rig about the vertical axis through the contact point so the
    bike's LEFT side shows for positive angles (as for a rider right of the camera axis), i.e. nose to the left."""
    from mathutils import Matrix
    c = Vector((contact.x, contact.y, 0.0))
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(view_deg), 4, "Z") @ Matrix.Translation(-c)


# ---------------------------------------------------------------- per-frame checks

def frame_checks(root, joints):
    meshes = [ob for ob in bpy.data.objects if ob.type == "MESH" and "part" in ob]
    low = {ob.name: moto_rig.lowest_z(ob.name) for ob in meshes}
    M = root.matrix_world
    pts = {"helmet": M @ joints["helmet"], "hip_c": M @ joints["hip_c"], "shoulder_c": M @ joints["shoulder_c"]}
    for s in "LR":
        for k in ("knee", "ankle", "elbow", "wrist"):
            pts[f"{k}_{s}"] = M @ joints[s][k]
    return {"lowest_z_m": min(low.values()), "lowest_part": min(low, key=low.get),
            "tyre_lowest_z_m": {t: low[t] for t in ("rear_tyre", "front_tyre")},
            "collisions": moto_rig.collisions(joints, root),
            "attach_error_m": moto_rig.attach_errors(joints),
            "joints_world": {k: list(v) for k, v in pts.items()}}


# ---------------------------------------------------------------- main

def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="render_sprite.py")
    ap.add_argument("--job", required=True)
    ap.add_argument("--out", required=True)
    return ap.parse_args(argv)


def main():
    args = parse_args()
    with open(args.job) as f:
        job = json.load(f)
    cam = job["camera"]
    k = job["k"]
    scene = setup_scene()
    cam_ob = make_camera(scene, cam)
    depth_range = (CAM_DIST_M - 1.0, CAM_DIST_M + 4.0)
    id_mat = id_material(depth_range)
    info = {"camera": cam, "k": k, "outline": job["outline"], "depth_range_m": depth_range, "sizes": job["sizes"], "skins": {}, "timing": {}}
    t_all = time.perf_counter()

    # 1. camera proof (CONTRACT 2): a 1 m vertical pole and a 1 m line on the road pointing forward, both on the anchor
    if job.get("pole_test"):
        os.makedirs(os.path.join(args.out, "pole"), exist_ok=True)
        sz = job["sizes"][0]
        aim_camera(scene, cam_ob, cam, sz["width_px"], sz["height_px"], sz["contact_px"], sz["scale"])
        info["pole"] = {}
        for name, quad, tip in (("pole", [(-0.02, 0, 0), (0.02, 0, 0), (0.02, 0, 1.0), (-0.02, 0, 1.0)], (0, 0, 1)),
                                ("road", [(-0.02, 0, 0), (0.02, 0, 0), (0.02, 1.0, 0), (-0.02, 1.0, 0)], (0, 1, 0))):
            me = bpy.data.meshes.new(name)
            me.from_pydata(quad, [], [(0, 1, 2, 3)])
            me.materials.append(flat_material("pole", "#ffffff"))
            ob = bpy.data.objects.new(name, me)
            scene.collection.objects.link(ob)
            info["pole"][name] = {"tip_px": to_pixel(scene, cam_ob, Vector(tip)), "foot_px": to_pixel(scene, cam_ob, Vector((0, 0, 0)))}
            render(scene, os.path.join(args.out, "pole", f"{name}_k{k}.png"), k, sz["width_px"], sz["height_px"])
            bpy.data.objects.remove(ob)

    # 2. every skin x frame x size
    base_dims = job["dims"]
    for skin in job["skins"]:
        t_skin = time.perf_counter()
        moto_rig.clear_rig()
        dims = moto_rig.to_dims(dict(base_dims, **skin.get("dims", {})))
        root = moto_rig.build(dims)
        layers = material_layers(skin)
        for name, ls in layers.items():  # per-material band thresholds override the global ones
            light = dict(job["light"], **job["light"].get("per_material", {}).get(name, {}))
            toon_material(bpy.data.materials.get(name) or bpy.data.materials.new(name), ls, light)
        moto_rig.set_pose(root, dims, job["poses"][0][1])  # creates the rider objects, so part ids cover them
        part_names = sorted(ob.name for ob in scene.objects if ob.type == "MESH" and "part" in ob)
        part_ids = {n: i + 1 for i, n in enumerate(part_names)}
        _, palette, darkest, _ = build_palette({"colours": {f"{m}#{i}": ["#%02x%02x%02x" % tuple(t) for t in tones]
                                                            for m, ls in layers.items() for i, (tones, _) in enumerate(ls)},
                                                "tones": {"min_distance_rgb": 0}, "outline": job["outline"]})
        sk = {"palette": palette, "darkest": darkest, "part_ids": part_ids,
              "part_type": {n: bpy.data.objects[n]["part"] for n in part_names},
              "part_groups": {n: moto_rig.part_group(n) for n in part_names}, "frames": []}
        for (base_name, pose), view in ((fp, v) for fp in job["poses"] for v in [0] + job.get("views", [])):
            fname = base_name + (f"#y{view}" if view else "")
            pose = dict(pose, **skin.get("poses", {}).get(base_name, {}))
            joints = moto_rig.set_pose(root, dims, pose)
            lean = root.matrix_world.copy()
            for ob in scene.objects:
                if ob.name in part_ids:
                    ob.pass_index = part_ids[ob.name]
            crown = Vector((0, 0, dims["rear_tyre_crown_radius"]))
            contact = lean @ crown - crown  # true contact: straight below the posed crown centre
            checks = frame_checks(root, joints)  # yaw is rigid: checks are the same in every view
            root.matrix_world = view_matrix(view, contact) @ lean
            bpy.context.view_layer.update()
            fr = {"name": fname, "view_deg": view, "pose": pose, **checks, "anchor_measured_px": {}, "render_s": {}}
            for sz in job["sizes"]:
                aim_camera(scene, cam_ob, cam, sz["width_px"], sz["height_px"], sz["contact_px"], sz["scale"])
                set_tread_phase(0.0, moto_rig.TREAD_N.get(sz["name"], moto_rig.TREAD[0]))
                fr["anchor_measured_px"][sz["name"]] = to_pixel(scene, cam_ob, contact)
                d = os.path.join(args.out, skin["id"], sz["name"])
                fr["render_s"][sz["name"]] = render(scene, os.path.join(d, f"k{k}", fname + ".png"), k, sz["width_px"], sz["height_px"])
                set_tread_phase(0.5)
                render(scene, os.path.join(d, f"kb{k}", fname + ".png"), k, sz["width_px"], sz["height_px"])
                set_tread_phase(0.0)
                render_ids(scene, id_mat, os.path.join(d, f"id_k{k}", fname + ".png"), k, sz["width_px"], sz["height_px"])
            sk["frames"].append(fr)
        for kind, cname, cp in job.get("crash", []):  # CONTRACT 3.1 "Crash frames": rider alone, bike alone
            shown = moto_rig.set_crash(root, dims, kind, cp, cam["elevation_deg"])
            for ob in scene.objects:
                if ob.name in part_ids:
                    ob.pass_index = part_ids[ob.name]
            for sz in job["crash_sizes"]:
                aim_camera(scene, cam_ob, cam, sz["width_px"], sz["height_px"], sz["contact_px"], sz["scale"])
                set_tread_phase(0.0, moto_rig.TREAD_N.get(sz["name"], moto_rig.TREAD[0]))
                d = os.path.join(args.out, skin["id"], sz["name"])
                render(scene, os.path.join(d, f"k{k}", cname + ".png"), k, sz["width_px"], sz["height_px"])
                render_ids(scene, id_mat, os.path.join(d, f"id_k{k}", cname + ".png"), k, sz["width_px"], sz["height_px"])
            sk["frames"].append({"name": cname, "crash": kind, "pose": cp, "parts_shown": len(shown)})
        for ob in scene.objects:
            ob.hide_render = False
        info["skins"][skin["id"]] = sk
        info["timing"][skin["id"]] = time.perf_counter() - t_skin
        print(f"[render_sprite] {skin['id']}: {time.perf_counter() - t_skin:.2f} s", flush=True)

    # 3. ground shadows (first skin's rig), full size only
    sh = job.get("shadow")
    if sh:
        skin = job["skins"][0]
        moto_rig.clear_rig()
        dims = moto_rig.to_dims(dict(base_dims, **skin.get("dims", {})))
        root = moto_rig.build(dims)
        sz = job["sizes"][0]
        aim_camera(scene, cam_ob, cam, sz["width_px"], sz["height_px"], sz["contact_px"], sz["scale"])
        smat = flat_material("shadow", sh["colour"])
        info["shadow"] = {}
        for (base_name, pose), view in ((fp, v) for fp in job["poses"] for v in [0] + job.get("views", [])):
            fname = base_name + (f"#y{view}" if view else "")
            moto_rig.set_pose(root, dims, pose)
            root.matrix_world = view_matrix(view, Vector((0, 0, 0))) @ root.matrix_world
            bpy.context.view_layer.update()
            ob = flat_shadow("shadow", smat)
            rig = [o for o in scene.objects if o.type == "MESH" and o is not ob]
            for o in rig:
                o.hide_render = True
            render(scene, os.path.join(args.out, "shadow", fname + ".png"), k, sz["width_px"], sz["height_px"])
            for o in rig:
                o.hide_render = False
            xs = [v.co.x for v in ob.data.vertices]
            info["shadow"][fname] = {"x_m": [min(xs), max(xs)]}
            bpy.data.objects.remove(ob)

    # 4. the player's model for the 3-D game: upright, PBR materials, camera kept
    if job.get("blend_path"):
        skin = job["skins"][0]
        moto_rig.clear_rig()
        dims = moto_rig.to_dims(dict(base_dims, **skin.get("dims", {})))
        root = moto_rig.build(dims)
        moto_rig.set_pose(root, dims, job["poses"][len(job["poses"]) // 2][1])
        rough = job["roughness"]
        for name, ls in material_layers(skin, for_3d=True).items():
            pbr_material(bpy.data.materials[name], ls, rough.get(name, rough["default"]))
        for m in list(bpy.data.materials):
            if m.users == 0:
                bpy.data.materials.remove(m)
        sz = job["sizes"][0]
        aim_camera(scene, cam_ob, cam, sz["width_px"], sz["height_px"], sz["contact_px"], sz["scale"])
        set_tread_phase(0.0, moto_rig.TREAD[0])  # the .blend keeps the full-size bands, not the last size rendered
        bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backup next to the asset
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(job["blend_path"]), compress=True)

    info["timing"]["total_s"] = time.perf_counter() - t_all
    with open(os.path.join(args.out, "render_info.json"), "w") as f:
        json.dump(info, f, indent=1)


if __name__ == "__main__":
    main()

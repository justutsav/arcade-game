"""Parametric racing motorcycle + rider (Comet RS-7 and rival variants), for sprite rendering.

Runs inside Blender (bpy, mathutils). Import it from another Blender script:

    import moto_rig
    dims = moto_rig.load_dims()                # assets/source3d/dims.json (+ a skin's variant)
    root = moto_rig.build(dims)                # bike once per skin
    joints = moto_rig.set_pose(root, dims, pose)   # rider + lean, per frame

Coordinates (bike frame): origin = rear tyre ground contact, +Y forward,
+Z up, +X = rider's right (screen right from the chase camera). Metres.
Positive roll = lean to the right.

Every mesh is built in its own local frame and placed with its object matrix, so a
material can draw decals (helmet stripe, back chevron, tail panel, plate number) from
the mesh's Generated (0..1 bounding box) coordinates and the decal stays on the part
whatever the pose. Material specs live in MATERIALS; the skin colours fill the roles.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
DIMS_PATH = os.path.normpath(os.path.join(HERE, "..", "..", "assets", "source3d", "dims.json"))

# Material name -> (base colour role, [(decal colour role, mask), ...]). Later decals win.
# Masks work on Generated coordinates (gx, gy, gz in 0..1 over the part's local box):
#   {"stripe": axis, "c": centre, "half": half width}        |g_axis - c| < half
#   {"band": axis, "lo": a, "hi": b}                          a < g_axis < b
#   {"chevron": [z0, slope, half]}                             V on the back (gy < 0.5), point at gz = z0
#   {"bitmap": [rows...], "box": [x0, x1, z0, z1]}             '1' cells of a pixel pattern (gx, gz)
#   {"ring": [lo, hi]}                                         lo < radius from the box centre in the y-z plane < hi
#   {"tread": [n, duty, lo, hi]}                               n grooves around the local X axis, each duty x the pitch,
#                                                              only lo..hi degrees round from the bottom towards the rear
#   {"all": [mask, ...]}                                       every mask true
DIGITS = {  # 3x5 pixel digits for the plate number (own design)
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "011", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
}


def number_rows(number):
    """'27' -> 5 bitmap rows (top first), digits 3 px wide with a 1-px gap."""
    digs = [DIGITS[c] for c in str(number)]
    return ["0".join(d[r] for d in digs) for r in range(5)]


# Tread bands (owner point 14): 15 per turn = a 24 deg pitch, about 6 rows on the rear crown at full size; duty 0.36
# = about 2 rows each; only 82..138 deg round from the contact (about 10..24 rows up at C0, computed from
# U = 47.166 * R * (cos10 (1 - cos phi) - sin10 sin phi), R 0.318 m), so the lowest rows stay plain dark.
TREAD = [15, 0.36, 82, 138]
TREAD_N = {"@2": 10, "@4": 6}  # per size: smaller sprites need coarser bands (15 per turn is 3 rows at @2, 1.5 at @4), or they vanish


def material_specs(number):
    back = {"band": "y", "lo": -1, "hi": 0.10}
    return {
        "tyre": ("tyre", [("tread", {"tread": TREAD}), ("tyre_side", {"ring": [-1, 0.385]})]),  # sidewall over the tread: bands on the crown only
        "rim": ("metal", []),
        "chassis": ("metal", []),
        "engine": ("seat", []),
        "tank": ("body_main", []),
        "seat": ("seat", []),
        "tail": ("body_main", [("body_panel", {"all": [back, {"band": "z", "lo": -1, "hi": 0.80}]}),
                               ("body_accent", {"all": [back, {"band": "z", "lo": 0.80, "hi": 0.90}]})]),
        "horn": ("body_panel", []),
        "tail_light": ("tail_light", []),
        "plate": ("plate", [("plate_number", {"bitmap": number_rows(number), "box": [0.14, 0.86, 0.16, 0.84]})]),
        "exhaust": ("exhaust", []),
        "exhaust_cap": ("exhaust_cap", []),
        "fairing": ("body_main", [("body_panel", {"band": "z", "lo": -1, "hi": 0.42}),
                                  ("body_accent", {"band": "z", "lo": -1, "hi": 0.16})]),
        "screen": ("screen", []),
        "suit": ("suit_main", []),
        "torso": ("suit_main", [("suit_trim", {"chevron": [0.10, 0.62, 0.11]})]),
        "hump": ("suit_trim", [("helmet_stripe", {"stripe": "x", "c": 0.5, "half": 0.16})]),
        "helmet": ("helmet_main", [("helmet_stripe", {"stripe": "x", "c": 0.5, "half": 0.13}),
                                   ("helmet_ring", {"band": "z", "lo": -1, "hi": 0.48}),  # high enough to show above the hump
                                   ("visor", {"all": [{"band": "y", "lo": 0.62, "hi": 2},
                                                      {"band": "z", "lo": 0.33, "hi": 0.62}]})]),
        "trim": ("suit_trim", []),
        "glove": ("gloves", []),
        "boot": ("boots", [("boot_slider", {"band": "z", "lo": 0.80, "hi": 2})]),
    }


# Part (object name, side suffix stripped) -> material name.
PART_MATERIAL = {
    "rear_tyre": "tyre", "front_tyre": "tyre", "rear_rim": "rim", "front_rim": "rim",
    "swingarm": "chassis", "engine": "engine", "footpeg": "chassis", "fork": "chassis", "clipon": "chassis",
    "tank": "tank", "seat": "seat", "tail_unit": "tail", "tail_horn": "horn", "tail_hump": "tank", "tail_fin": "plate",
    "tail_light": "tail_light", "number_plate": "plate", "plate_hanger": "engine",
    "exhaust": "exhaust", "exhaust_cap": "exhaust_cap", "fairing": "fairing", "screen": "screen",
    "pelvis": "suit", "torso": "torso", "hump": "hump", "neck": "suit", "helmet": "helmet",
    "shoulder": "trim", "upper_arm": "suit", "elbow": "trim", "forearm": "suit", "glove": "glove",
    "thigh": "suit", "knee": "trim", "shin": "suit", "boot": "boot",
}
RIDER_PARTS = {"pelvis", "torso", "hump", "neck", "helmet", "shoulder", "upper_arm", "elbow", "forearm", "glove",
               "thigh", "knee", "shin", "boot"}

# Part group per part; interior lines are drawn where two different groups meet with a depth jump.
PART_GROUPS = {
    "helmet": "helmet", "neck": "helmet", "torso": "torso", "hump": "torso", "pelvis": "torso",
    "shoulder": "arm_*", "upper_arm": "arm_*", "elbow": "arm_*", "forearm": "arm_*", "glove": "arm_*",
    "thigh": "leg_*", "knee": "leg_*", "shin": "leg_*", "boot": "leg_*",
    "rear_tyre": "rear_wheel", "rear_rim": "rear_wheel", "front_tyre": "front_wheel", "front_rim": "front_wheel",
    "fork": "front_wheel", "exhaust": "exhaust_*", "exhaust_cap": "exhaust_*",
    "swingarm": "chassis", "engine": "chassis", "footpeg": "chassis", "plate_hanger": "chassis",
    "tank": "body", "seat": "body", "tail_unit": "body", "tail_horn": "body", "tail_hump": "body", "tail_fin": "body",
    "tail_light": "body", "number_plate": "body", "fairing": "body", "screen": "body", "clipon": "body",
}
# Rider part / bike part pairs that may touch or overlap (sitting, holding, standing on pegs, knee on tank).
ALLOWED_CONTACT = {
    ("torso", "tank"), ("torso", "seat"), ("pelvis", "seat"), ("pelvis", "tail_unit"), ("pelvis", "tank"),
    ("pelvis", "tail_hump"), ("thigh", "seat"), ("thigh", "tail_unit"), ("thigh", "tank"), ("thigh", "tail_hump"),
    ("knee", "tank"), ("upper_arm", "tank"), ("forearm", "tank"), ("forearm", "clipon"), ("glove", "clipon"), ("boot", "footpeg"),
    ("shin", "tank"),  # the outside leg clamps the tank at full lean
    ("elbow", "tank"),  # the outside arm lies along the top of the tank (reference/05)
    ("glove", "fairing"), ("forearm", "fairing"),  # the low clip-ons sit just behind the fairing's upper edge
}
# Joints tested for lying inside a bike part, and the rider part each one belongs to.
JOINT_PARTS = {"elbow": "elbow", "knee": "knee", "ankle": "boot", "hip": "thigh"}

# Mesh resolution. Even counts keep left/right exact mirrors.
SEGMENTS = {"tyre_around": 48, "tyre_arc": 12, "blob_u": 24, "blob_v": 14, "tube": 16}

POSE_KEYS = ("roll_deg", "hip_shift_m", "hip_drop_m", "hip_fwd_m", "torso_pitch_deg", "torso_roll_deg", "torso_yaw_deg",
             "head_roll_deg", "head_yaw_deg", "knee_out_in_m", "knee_out_out_m", "knee_drop_in_m", "elbow_out_m", "elbow_up_out_m", "elbow_out_in_m",
             "ankle_out_in_m", "ankle_drop_in_m", "ankle_back_in_m", "foot_yaw_in_deg", "grip_in_out_m", "leg_girth_in")
SIGNED_KEYS = ("roll_deg", "hip_shift_m", "torso_roll_deg", "torso_yaw_deg", "head_roll_deg", "head_yaw_deg")


# ---------------------------------------------------------------- dims, poses

def load_dims(path=DIMS_PATH):
    """Read dims.json -> {name: value}. 3-lists become Vectors. Every entry needs 'value' and 'label'."""
    with open(path) as f:
        raw = json.load(f)
    return to_dims(raw)


def to_dims(raw):
    dims = {}
    for name, entry in raw.items():
        if name.startswith("_"):
            continue
        if not isinstance(entry, dict) or "value" not in entry or "label" not in entry:
            raise ValueError(f"dims.json: '{name}' needs 'value' and 'label'")
        v = entry["value"]
        dims[name] = Vector(v) if isinstance(v, list) and len(v) == 3 and all(isinstance(c, (int, float)) for c in v) else v
    return dims


def mirror_pose(pose):
    return {k: (-v if k in SIGNED_KEYS else v) for k, v in pose.items()}


def check_pose(pose):
    missing = set(POSE_KEYS) - set(pose)
    if missing:
        raise KeyError(f"pose is missing {sorted(missing)}")


# ---------------------------------------------------------------- mesh builders

def _material(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)


def _frame(axes, origin):
    """4x4 matrix with the given orthonormal axes as columns and origin as translation."""
    m = Matrix.Identity(4)
    for c, a in enumerate(axes):
        for r in range(3):
            m[r][c] = a[r]
    m.translation = origin
    return m


def _object(name, verts, faces, part, parent, matrix):
    old = bpy.data.objects.get(name)
    if old is not None:
        old_mesh = old.data
        bpy.data.objects.remove(old)
        bpy.data.meshes.remove(old_mesh)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # outward normals: the toon shading reads them
    bm.to_mesh(me)
    bm.free()
    me.update()
    me.shade_smooth()
    me.materials.append(_material(PART_MATERIAL[part]))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.matrix_basis = matrix
    ob["part"] = part
    return ob


def _ring_faces(n_rings, n_around, offset=0):
    faces = []
    for r in range(n_rings - 1):
        for i in range(n_around):
            a = offset + r * n_around + i
            b = offset + r * n_around + (i + 1) % n_around
            faces.append((a, b, b + n_around, a + n_around))
    return faces


def blob(name, part, parent, centre, radii, axes=None, p=2.0, taper=1.0, top_flat=1.0):
    """Superellipsoid: p=2 ellipsoid, larger p = boxier. axes: (side, forward, up) unit Vectors.
    taper: scale of side/up radii at the -forward end. top_flat < 1 squashes the upper half."""
    ax = axes or (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    nu, nv = SEGMENTS["blob_u"], SEGMENTS["blob_v"]
    e = 2.0 / p

    def f(c):
        return math.copysign(abs(c) ** e, c)

    verts = [Vector((0, 0, -radii[2]))]
    for j in range(1, nv):
        v = -math.pi / 2 + math.pi * j / nv
        for i in range(nu):
            u = -math.pi + 2 * math.pi * i / nu
            y = f(math.cos(v)) * f(math.sin(u))
            t = taper + (1 - taper) * (y + 1) / 2
            x = f(math.cos(v)) * f(math.cos(u)) * t
            z = f(math.sin(v)) * t
            if z > 0:
                z *= top_flat
            verts.append(Vector((radii[0] * x, radii[1] * y, radii[2] * z)))
    verts.append(Vector((0, 0, radii[2] * top_flat)))
    top = len(verts) - 1
    faces = [(0, 1 + (i + 1) % nu, 1 + i) for i in range(nu)]
    faces += _ring_faces(nv - 1, nu, offset=1)
    last = 1 + (nv - 2) * nu
    faces += [(last + i, last + (i + 1) % nu, top) for i in range(nu)]
    return _object(name, verts, faces, part, parent, _frame(ax, centre))


def tube(name, part, parent, p0, p1, r0, r1, side=None, aspect=1.0):
    """Capped (tapered, optionally elliptical) cylinder from p0 to p1; local Z runs along it."""
    n = SEGMENTS["tube"]
    length = (p1 - p0).length
    u = (p1 - p0).normalized()
    if side is None:
        ref = Vector((0, 1, 0)) if abs(u.z) > 0.99 else Vector((0, 0, 1))
        side = u.cross(ref).normalized()
    side = (side - u * side.dot(u)).normalized()
    up = u.cross(side).normalized()
    verts = []
    for z, r in ((0.0, r0), (length, r1)):
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append(Vector((r * math.cos(a), r * aspect * math.sin(a), z)))
    verts += [Vector((0, 0, 0)), Vector((0, 0, length))]
    faces = _ring_faces(2, n)
    faces += [(2 * n, (i + 1) % n, i) for i in range(n)]
    faces += [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]
    return _object(name, verts, faces, part, parent, _frame((side, up, u), p0))


def tyre(name, part, parent, axle, wheel_radius, crown_radius, half_width, rim_radius, bulge=0.0):
    """Tyre around the X axis: a crown arc (radius crown_radius, centre on the tyre's mid plane)
    plus sidewalls that bulge out by `bulge` at mid height (a fat, rounded slick).

    The crown arc spans +-asin(half_width / crown_radius); rolled about the arc centre line the
    contact stays straight below it up to that angle. Lowest point exactly at axle.z - wheel_radius."""
    na = SEGMENTS["tyre_around"]
    n_arc = SEGMENTS["tyre_arc"]
    theta = math.asin(min(half_width / crown_radius, 1.0))
    hw = crown_radius * math.sin(theta)
    major = wheel_radius - crown_radius
    inner = rim_radius * 0.92
    shoulder_r = major + crown_radius * math.cos(theta)  # radial distance where the arc ends
    prof = [(crown_radius * math.sin(b), major + crown_radius * math.cos(b))
            for b in (-theta + 2 * theta * i / n_arc for i in range(n_arc + 1))]
    side = [(hw + bulge * math.sin(math.pi * t), shoulder_r + (inner - shoulder_r) * t) for t in (0.25, 0.5, 0.75)]
    prof += side + [(hw * 0.95, inner), (-hw * 0.95, inner)] + [(-x, r) for x, r in reversed(side)]
    nt = len(prof)
    verts = []
    for i in range(na):
        t = -math.pi / 2 + 2 * math.pi * i / na  # i = 0 is the ground contact
        d = Vector((0, math.cos(t), math.sin(t)))
        verts += [d * r + Vector((x, 0, 0)) for x, r in prof]
    faces = []
    for i in range(na):
        for j in range(nt):
            a = i * nt + j
            b = i * nt + (j + 1) % nt
            c = ((i + 1) % na) * nt + (j + 1) % nt
            d_ = ((i + 1) % na) * nt + j
            faces.append((a, d_, c, b))
    ob = _object(name, verts, faces, part, parent, Matrix.Translation(axle))
    ob["crown_half_angle_deg"] = math.degrees(theta)
    return ob


def _mx(v):
    return Vector((-v.x, v.y, v.z))


def _box_axes(pitch_deg=0.0):
    """(side, forward, up) for a part pitched nose-up by pitch_deg about X."""
    t = math.radians(pitch_deg)
    return (Vector((1, 0, 0)), Vector((0, math.cos(t), math.sin(t))), Vector((0, -math.sin(t), math.cos(t))))


# ---------------------------------------------------------------- bike

def clear_rig():
    for ob in list(bpy.data.objects):
        if ob.type == "MESH" or ob.name == "bike_root":
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob)
            if me is not None:
                bpy.data.meshes.remove(me)


def build(d):
    """Create the bike (with the skin's variant in d['variant']) under an empty 'bike_root'."""
    root = bpy.data.objects.get("bike_root")
    if root is None:
        root = bpy.data.objects.new("bike_root", None)
        bpy.context.scene.collection.objects.link(root)
    var = d["variant"]
    rear_axle = Vector((0, 0, d["rear_wheel_radius"]))
    front_axle = Vector((0, d["wheelbase"], d["front_wheel_radius"]))

    for t, axle in (("rear", rear_axle), ("front", front_axle)):
        tyre(f"{t}_tyre", f"{t}_tyre", root, axle, d[f"{t}_wheel_radius"], d[f"{t}_tyre_crown_radius"],
             d[f"{t}_tyre_half_width"], d[f"{t}_rim_radius"], d[f"{t}_tyre_bulge"])
        half = Vector((d[f"{t}_tyre_half_width"] * 0.9, 0, 0))
        tube(f"{t}_rim", f"{t}_rim", root, axle - half, axle + half, d[f"{t}_rim_radius"], d[f"{t}_rim_radius"])

    pivot = d["swingarm_pivot"]
    hw = d["swingarm_half_width"]
    for side, sx in (("R", 1), ("L", -1)):
        a = Vector((sx * hw, -0.03, rear_axle.z))
        b = Vector((sx * hw, pivot.y, pivot.z))
        tube(f"swingarm_{side}", "swingarm", root, a, b, d["swingarm_radius"], d["swingarm_radius"] * 1.4, aspect=1.6)

    blob("engine", "engine", root, d["engine_centre"], d["engine_radii"], p=4.0)
    blob("tank", "tank", root, d["tank_centre"], d["tank_radii"], p=2.6)
    blob("seat", "seat", root, d["seat_centre"], d["seat_radii"], p=3.0)

    tail = var["tail"]
    tc, tr = Vector(d["tail_centre"]), Vector(d["tail_radii"])
    tail_pitch = 0.0
    if tail == "stubby":  # short tail, no horns
        tr = Vector((tr.x, tr.y * 0.62, tr.z))
        tc = tc + Vector((0, d["tail_radii"].y * 0.38, 0))
    elif tail == "upswept":  # rear end kicked up
        tail_pitch = d["tail_upsweep_deg"]
        tc = tc + Vector((0, 0, 0.03))
    rear_y = tc.y - tr.y * math.cos(math.radians(tail_pitch))
    rear_z = tc.z + tr.y * math.sin(math.radians(tail_pitch))
    blob("tail_unit", "tail_unit", root, tc, tr, axes=_box_axes(tail_pitch), p=d["tail_boxiness"], taper=d["tail_taper"])
    top_z = rear_z + tr.z * d["tail_taper"]
    if tail in ("shelf", "upswept"):  # the horns: a 1-px upward kick at each outer rear corner
        hr = Vector(d["tail_horn_radii"])
        for side, sx in (("R", 1), ("L", -1)):
            c = Vector((sx * (tr.x * d["tail_taper"] - hr.x * 0.6), rear_y + hr.y * 1.4, top_z + hr.z * 0.4))
            blob(f"tail_horn_{side}", "tail_horn", root, c, hr, axes=_box_axes(tail_pitch), p=3.0)
    if tail == "wide_hump":  # wide flat seat hump in front of the tail
        blob("tail_hump", "tail_hump", root, Vector(d["hump_centre"]), Vector(d["hump_radii"]), p=3.5, top_flat=0.7)
    if tail == "upswept":  # fin-shaped number board standing on the tail
        fc = Vector((0, rear_y + 0.10, top_z + d["fin_radii"][2] * 0.8))
        blob("tail_fin", "tail_fin", root, fc, Vector(d["fin_radii"]), axes=_box_axes(-28.0), p=3.0, taper=0.55)

    # tail light(s) on the rear face, plate below on a hanger
    tl_z = rear_z + d["tail_light_dz"]
    tl_y = rear_y - 0.004
    if var["tail_light"] == "twin_round":
        r = d["tail_light_round_r"]
        for side, sx in (("R", 1), ("L", -1)):
            blob(f"tail_light_{side}", "tail_light", root, Vector((sx * d["tail_light_round_dx"], tl_y, tl_z)),
                 Vector((r, 0.016, r)), p=2.0)
    else:
        blob("tail_light", "tail_light", root, Vector((0, tl_y, tl_z)), Vector(d["tail_light_radii"]), p=4.0)
    if tail != "upswept":
        pc = Vector((0, rear_y + d["plate_dy"], tl_z + d["plate_dz"]))
        blob("number_plate", "number_plate", root, pc, Vector(d["number_plate_radii"]),
             axes=_box_axes(d["number_plate_tilt_deg"]), p=8.0)
        tube("plate_hanger", "plate_hanger", root, pc + Vector((0, 0.03, 0.02)), Vector((0, rear_y + tr.y, tc.z - tr.z * 0.6)),
             0.02, 0.02)

    ex = var["exhaust"]
    sides = {"right": [("R", 1)], "left": [("L", -1)], "twin_high": [("R", 1), ("L", -1)]}[ex]
    for side, sx in sides:
        flip = (lambda v: v) if sx > 0 else _mx
        if ex == "twin_high":
            e0, e1, r = flip(d["exhaust_twin_front"]), flip(d["exhaust_twin_exit"]), d["exhaust_twin_radius"]
        else:
            e0, e1, r = flip(d["exhaust_front"]), flip(d["exhaust_exit"]), d["exhaust_radius"]
        u = (e1 - e0).normalized()
        tube(f"exhaust_{side}", "exhaust", root, e0, e1, r * 0.75, r, side=Vector((1, 0, 0)), aspect=d["exhaust_aspect"])
        tube(f"exhaust_cap_{side}", "exhaust_cap", root, e1 - u * 0.01, e1 + u * 0.008, r * 0.62, r * 0.62,
             side=Vector((1, 0, 0)), aspect=d["exhaust_aspect"])

    for side, flip in (("R", lambda v: v), ("L", _mx)):
        fork_bottom = Vector((d["fork_top"].x, front_axle.y - 0.02, front_axle.z))
        tube(f"fork_{side}", "fork", root, flip(d["fork_top"]), flip(fork_bottom), d["fork_radius"], d["fork_radius"])
        tube(f"clipon_{side}", "clipon", root, flip(d["clipon_inner"]), flip(d["grip"]), d["clipon_radius"], d["clipon_radius"])
        peg = d["footpeg"]
        tube(f"footpeg_{side}", "footpeg", root, flip(peg - Vector((d["footpeg_length"] / 2, 0, 0))),
             flip(peg + Vector((d["footpeg_length"] / 2, 0, 0))), 0.014, 0.014)

    blob("fairing", "fairing", root, d["fairing_centre"], d["fairing_radii"], p=2.4, taper=0.75)
    sc, sr = Vector(d["screen_centre"]), Vector(d["screen_radii"])
    if var["screen"] == "tall_square":
        sr = Vector((sr.x * 1.15, sr.y, d["screen_tall_half_h"]))
        sc = sc + Vector((0, 0, d["screen_tall_half_h"] - d["screen_radii"].z))
        blob("screen", "screen", root, sc, sr, axes=_box_axes(-20.0), p=5.0)
    else:
        blob("screen", "screen", root, sc, sr, axes=_box_axes(-25.0), p=2.2)
    return root


# ---------------------------------------------------------------- rider

def two_bone_ik(root, target, len1, len2, pole):
    """Analytic two-bone IK. Returns (joint, end); end == target when reachable."""
    to_t = target - root
    dist = to_t.length
    reach = min(max(dist, abs(len1 - len2) + 1e-6), len1 + len2 - 1e-6)
    u = to_t / dist
    a = (len1 * len1 - len2 * len2 + reach * reach) / (2 * reach)
    h = math.sqrt(max(len1 * len1 - a * a, 0.0))
    w = pole - root
    w = (w - u * w.dot(u)).normalized()
    return root + u * a + w * h, root + u * reach


def _rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def rider_joints(d, pose):
    """All rider joint positions in the bike frame (before the lean)."""
    inside = math.copysign(1.0, pose["roll_deg"]) if pose["roll_deg"] else 0.0
    R = _rot("Z", -pose["torso_yaw_deg"]) @ _rot("Y", pose["torso_roll_deg"]) @ _rot("X", -pose["torso_pitch_deg"])
    X, Y, Z = R.col[0].copy(), R.col[1].copy(), R.col[2].copy()
    j = {"axes": (X, Y, Z)}
    off = Vector(d["rider_offset"])
    hip_c = d["hip_centre"] + off + Vector((pose["hip_shift_m"], pose["hip_fwd_m"], -pose["hip_drop_m"]))
    j["hip_c"] = hip_c
    j["shoulder_c"] = hip_c + Z * d["torso_length"]
    head_R = (_rot("Z", -pose["head_yaw_deg"]) @ _rot("Y", pose["torso_roll_deg"] + pose["head_roll_deg"])
              @ _rot("X", -(pose["torso_pitch_deg"] - d["head_lift_deg"])))
    HX, HY, HZ = head_R.col[0].copy(), head_R.col[1].copy(), head_R.col[2].copy()
    j["head_axes"] = (HX, HY, HZ)
    ho = d["helmet_offset"]  # from the neck base (shoulder centre): side, chest, up in head axes
    j["neck"] = j["shoulder_c"] + Z * d["neck_base"]
    j["helmet"] = j["neck"] + HX * ho.x + HY * ho.y + HZ * ho.z

    hip_side = _rot("Z", -pose["torso_yaw_deg"]) @ Vector((d["hip_half_width"], 0, 0))
    for side, sx in (("R", 1.0), ("L", -1.0)):
        flip = (lambda v: v) if sx > 0 else _mx
        shoulder = j["shoulder_c"] + X * (sx * d["shoulder_half_width"]) + Y * d["shoulder_fwd"]
        grip = flip(d["grip"])
        outside = bool(inside) and sx != inside  # the outside arm reaches across the tank: its elbow goes out and up
        if outside:  # the outside hand holds the inner end of its grip rubber (lower on screen at full lean)
            grip = grip + (flip(d["clipon_inner"]) - grip).normalized() * pose["grip_in_out_m"]
        if outside:
            lift = Vector((pose["elbow_out_m"], 0, pose["elbow_up_out_m"]))
        else:  # the inside elbow drops out and down toward the road (technique note 05, section 2)
            lift = Vector((pose["elbow_out_in_m"], 0, -pose["elbow_out_in_m"])) if inside else Vector((0, 0, 0))
        elbow, wrist = two_bone_ik(shoulder, grip, d["upper_arm_length"], d["forearm_length"],
                                   shoulder + flip(d["elbow_pole"] + lift))
        hip = hip_c + hip_side * sx
        ankle_t = flip(d["footpeg"] + d["ankle_from_peg"])
        toe = flip(d["footpeg"] + Vector((-0.01, d["boot_length"] * 0.55, -0.015)))
        if sx == inside:  # inside foot off the peg, down toward the road (owner's points 5, 11): the boot moves
            # with the ankle and turns its toes in toward the bike by foot_yaw_in_deg
            ankle_t = ankle_t + flip(Vector((pose["ankle_out_in_m"], -pose["ankle_back_in_m"], -pose["ankle_drop_in_m"])))
            foot = Vector((-0.01, d["boot_length"] * 0.55, -0.015)) - d["ankle_from_peg"]  # ankle -> toe on the peg
            toe = ankle_t + flip(_rot("Z", pose["foot_yaw_in_deg"]) @ foot)
        knee_out = pose["knee_out_in_m"] if sx == inside else pose["knee_out_out_m"]
        knee_drop = pose["knee_drop_in_m"] if sx == inside else 0.0
        pole = hip + flip(d["knee_pole"] + Vector((knee_out, 0, -knee_drop)))
        knee, ankle = two_bone_ik(hip, ankle_t, d["thigh_length"], d["shin_length"], pole)
        j[side] = {"shoulder": shoulder, "elbow": elbow, "wrist": wrist, "grip": grip,
                   "hip": hip, "knee": knee, "ankle": ankle, "ankle_target": ankle_t, "toe": toe,
                   "heel": ankle + Vector((0, -0.05, 0.03))}
    return j


def crash_joints(d, cp):
    """Free pose (crash): joints in the rider's own frame (hip centre at the origin, X right, Y forward = the way
    the chest faces, Z up). cp: spine_deg (forward bend of the torso), head_deg (head pitched up against the torso),
    hand_L/R [x, y, z] (wrist target from the shoulder, torso axes, metres), foot_L/R (ankle target from the hip
    joint, body axes). Elbows bend back and out, knees forward (two-bone IK, limb lengths from dims)."""
    R = _rot("X", -cp["spine_deg"])
    X, Y, Z = R.col[0].copy(), R.col[1].copy(), R.col[2].copy()
    j = {"axes": (X, Y, Z), "hip_c": Vector((0, 0, 0)), "shoulder_c": Z * d["torso_length"]}
    head_R = _rot("X", -(cp["spine_deg"] - cp["head_deg"]))
    HX, HY, HZ = head_R.col[0].copy(), head_R.col[1].copy(), head_R.col[2].copy()
    j["head_axes"] = (HX, HY, HZ)
    ho = d["helmet_offset"]
    j["neck"] = j["shoulder_c"] + Z * d["neck_base"]
    j["helmet"] = j["neck"] + HX * ho.x + HY * ho.y + HZ * ho.z
    by = Vector((0, 1, 0))
    for side, sx in (("R", 1.0), ("L", -1.0)):
        shoulder = j["shoulder_c"] + X * (sx * d["shoulder_half_width"]) + Y * d["shoulder_fwd"]
        h = cp["hand_" + side]
        elbow, wrist = two_bone_ik(shoulder, shoulder + X * h[0] + Y * h[1] + Z * h[2], d["upper_arm_length"],
                                   d["forearm_length"], shoulder + X * (sx * 0.3) - Y * 0.25)
        hip = X * (sx * d["hip_half_width"])
        knee, ankle = two_bone_ik(hip, hip + Vector(cp["foot_" + side]), d["thigh_length"], d["shin_length"],
                                  hip + Vector((sx * 0.1, 0.5, 0)))
        s_ = (ankle - knee).normalized()
        f = (by - s_ * by.dot(s_)).normalized()  # the foot points forward, square to the shin
        j[side] = {"shoulder": shoulder, "elbow": elbow, "wrist": wrist, "hip": hip, "knee": knee, "ankle": ankle,
                   "toe": ankle + f * d["boot_length"] * 0.75, "heel": ankle - f * 0.05 - s_ * 0.03}
    return j


def build_rider(d, pose, parent, j=None):
    j = j or rider_joints(d, pose)
    X, Y, Z = j["axes"]
    tr = d["torso_radii"]
    tl = d["torso_length"]
    # pelvis stays inside the torso's back surface, so the back (and its chevron) reads down to the seat
    blob("pelvis", "pelvis", parent, j["hip_c"] + Z * 0.04 + Y * 0.03, Vector((d["hip_half_width"] + 0.05, 0.09, 0.11)),
         axes=(X, Y, Z), p=2.4)
    torso_c = j["hip_c"] + Z * (tl * 0.55)
    blob("torso", "torso", parent, torso_c, Vector((tr[0], tr[1], tl * 0.56)), axes=(X, Y, Z), p=3.2, taper=1.0)
    hump = d["hump"]  # aero hump high on the back, between the shoulder blades
    blob("hump", "hump", parent, j["hip_c"] + Z * (tl * hump[3]) - Y * (tr[1] * hump[4]), Vector(hump[:3]),
         axes=(X, Y, Z), p=2.3)
    tube("neck", "neck", parent, j["shoulder_c"], j["helmet"], 0.055, 0.05)
    blob("helmet", "helmet", parent, j["helmet"], d["helmet_radii"], axes=j["head_axes"], p=2.15)
    ar = d["arm_radius"]
    inside = math.copysign(1.0, pose["roll_deg"]) if pose["roll_deg"] else 0.0
    for s in ("L", "R"):
        L = j[s]
        g = pose["leg_girth_in"] if inside == (1.0 if s == "R" else -1.0) else 1.0  # inside leg seen along its length at lean
        lr = d["thigh_radius"] * g
        blob(f"shoulder_{s}", "shoulder", parent, L["shoulder"], Vector((ar * 1.45,) * 3), p=2.0)
        tube(f"upper_arm_{s}", "upper_arm", parent, L["shoulder"], L["elbow"], ar * 1.05, ar * 0.95)
        blob(f"elbow_{s}", "elbow", parent, L["elbow"], Vector((ar,) * 3), p=2.0)
        tube(f"forearm_{s}", "forearm", parent, L["elbow"], L["wrist"], ar * 0.95, ar * 0.78)
        blob(f"glove_{s}", "glove", parent, L["wrist"], Vector((d["glove_radius"],) * 3), p=2.0)
        tube(f"thigh_{s}", "thigh", parent, L["hip"], L["knee"], lr, lr * 0.78)
        blob(f"knee_{s}", "knee", parent, L["knee"], Vector((lr * 0.8,) * 3), p=2.0)
        tube(f"shin_{s}", "shin", parent, L["knee"], L["ankle"], d["shin_radius"] * g, d["shin_radius"] * 0.8 * g)
        tube(f"boot_{s}", "boot", parent, L["heel"], L["toe"], d["boot_radius"], d["boot_radius"] * 0.7)
    return j


# ---------------------------------------------------------------- lean

def lean_matrix(d, roll_deg):
    """Roll about the line through both tyre crown centres: the contacts stay on the road at x = 0."""
    a = Vector((0, 0, d["rear_tyre_crown_radius"]))
    b = Vector((0, d["wheelbase"], d["front_tyre_crown_radius"]))
    rot = Matrix.Rotation(math.radians(roll_deg), 4, (b - a).normalized())
    return Matrix.Translation(a) @ rot @ Matrix.Translation(-a)


def set_pose(root, dims, pose):
    """Rebuild the rider for this pose and roll the whole rig. Returns joints."""
    check_pose(pose)
    root.matrix_world = Matrix.Identity(4)
    joints = build_rider(dims, pose, root)
    for t in ("rear_tyre", "front_tyre"):
        if abs(pose["roll_deg"]) > bpy.data.objects[t]["crown_half_angle_deg"] + 1e-6:
            raise ValueError(f"roll {pose['roll_deg']} deg is past the {t} crown arc "
                             f"({bpy.data.objects[t]['crown_half_angle_deg']:.1f} deg): widen the crown radius")
    root.matrix_world = lean_matrix(dims, pose["roll_deg"])
    bpy.context.view_layer.update()
    return joints


CRASH_RIDER_POSE = {k: 0.0 for k in POSE_KEYS} | {"leg_girth_in": 1.0}  # build_rider's pose keys for a free pose


def set_crash(root, dims, kind, cp, elevation_deg):
    """Crash frame: the rider alone ('rider', free pose cp) or the bike alone ('bike'), turned by cp['body']
    ([x, y, z] degrees, XYZ Euler, about the rider's hip centre / the bike's middle) and moved so the middle of its
    screen box (flat camera, elevation_deg down) sits on the world origin. The other half is hidden."""
    from mathutils import Euler
    root.matrix_world = Matrix.Identity(4)
    if kind == "rider":
        build_rider(dims, CRASH_RIDER_POSE, root, crash_joints(dims, cp))
        pivot = Vector((0, 0, 0))
    else:
        pivot = Vector((0, dims["wheelbase"] / 2, dims["rear_wheel_radius"] + 0.1))
    rot = Euler([math.radians(a) for a in cp["body"]], "XYZ").to_matrix().to_4x4()
    root.matrix_world = rot @ Matrix.Translation(-pivot)
    bpy.context.view_layer.update()
    shown = []
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "part" in ob:
            ob.hide_render = (ob["part"] in RIDER_PARTS) != (kind == "rider")
            if not ob.hide_render:
                shown.append(ob)
    el = math.radians(elevation_deg)
    pts = [ob.matrix_world @ v.co for ob in shown for v in ob.data.vertices]
    xs = [p.x for p in pts]
    us = [p.z * math.cos(el) + p.y * math.sin(el) for p in pts]
    shift = Vector(((min(xs) + max(xs)) / -2, 0, (min(us) + max(us)) / -2 / math.cos(el)))
    root.matrix_world = Matrix.Translation(shift) @ root.matrix_world
    bpy.context.view_layer.update()
    return shown


def attach_errors(joints):
    return {f"{part}_{s}": (joints[s][a] - joints[s][b]).length
            for s in ("L", "R") for part, a, b in (("hand", "wrist", "grip"), ("foot", "ankle", "ankle_target"))}


def lowest_z(name):
    ob = bpy.data.objects[name]
    mw = ob.matrix_world
    return min((mw @ v.co).z for v in ob.data.vertices)


def part_of(name):
    return bpy.data.objects[name]["part"]


def part_group(name):
    g = PART_GROUPS[part_of(name)]
    return g.replace("*", name[-1]) if g.endswith("*") else g


def collisions(joints, root):
    """Rider/bike interpenetration in the posed rig: list of strings (empty = none)."""
    from mathutils.bvhtree import BVHTree
    trees, part = {}, {}
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "part" in ob:
            mw = ob.matrix_world
            trees[ob.name] = BVHTree.FromPolygons([mw @ v.co for v in ob.data.vertices], [p.vertices for p in ob.data.polygons])
            part[ob.name] = ob["part"]
    r_names = [n for n in trees if part[n] in RIDER_PARTS]
    b_names = [n for n in trees if part[n] not in RIDER_PARTS]
    hits = []
    for r in r_names:
        for b in b_names:
            if (part[r], part[b]) not in ALLOWED_CONTACT and trees[r].overlap(trees[b]):
                hits.append(f"{r} x {b}")
    M = root.matrix_world
    for s in ("L", "R"):
        for joint, jp in JOINT_PARTS.items():
            p = M @ joints[s][joint]
            for b in b_names:
                if (jp, part[b]) in ALLOWED_CONTACT:
                    continue
                loc, normal, _, dist = trees[b].find_nearest(p)
                # shortcut: sign of the nearest face normal decides "inside"; only trusted near the surface
                # (a far point can see a cap face from behind). Parts are < 0.2 m thick, so deeper is impossible.
                if loc is not None and dist < 0.2 and (p - loc).dot(normal) < 0:
                    hits.append(f"{joint}_{s} inside {b} ({dist:.3f} m deep)")
    return hits

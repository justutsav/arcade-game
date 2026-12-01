#!/usr/bin/env python3
"""Build every rider sprite, sheet and check with one command.

    python3 tools/render_riders.py [--work DIR] [--skins player,r1] [--only-full] [--skip-render] [--no-publish]

1. Builds the job: sprite camera from assets/source3d/poses.json, canvas / sizes / poses / skins from
   assets/source3d/sprite_config.json, dims from dims.json, colours from design/palette.json
   (art-direction tone rule), frame names from poses.json. Checks each skin's colour budget.
2. One headless Blender call renders every skin x frame x size (colour + part-id pass), the
   tread pattern B, the ground shadows, the camera proof, and saves assets/source3d/comet_rs7.blend.
3. Pixelises (8x mode downscale, skin palette, interior lines, 1-px outline), makes the small-size
   LOD tones, the brake (_b) frames, the shadow sprites and the tread overlays (fx/tread_*).
4. Checks: camera proof, every frame (+ its tread overlay) (binary alpha, <= 15 colours, closed 1-px outline, anchor pixel),
   rider/bike collisions, nothing under the road, hands and feet on grips and pegs, and the
   proportion gate (tools/measure_riders.py) on the player.
5. Publishes (unless --no-publish): assets/sprites/player/, assets/sprites/rivals/<id>/,
   assets/sprites/fx/ (PNGs, _contact.png, _lean.gif), assets/sheets/riders.png + riders.json,
   assets/sprites/character-sheet.png + .md.
Exit code 1 if any check fails. Intermediate files go to --work (default: a folder in the system
temp dir), never into the project.
"""
import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "blender"))
import pixelize as px  # noqa: E402
import measure_riders  # noqa: E402
from palette_tones import art_ramp, hex_to_rgb, mix, rgb_to_hex  # noqa: E402

RIDER_PARTS = {"pelvis", "torso", "hump", "neck", "helmet", "shoulder", "upper_arm", "elbow", "forearm", "glove",
               "thigh", "knee", "shin", "boot"}  # copy of moto_rig.RIDER_PARTS (moto_rig imports bpy)

BLENDER = shutil.which("blender") or "/snap/bin/blender"
RENDER_SCRIPT = os.path.join(HERE, "blender", "render_sprite.py")
P = {k: os.path.join(ROOT, v) for k, v in {
    "poses": "assets/source3d/poses.json", "config": "assets/source3d/sprite_config.json",
    "dims": "assets/source3d/dims.json", "palette": "design/palette.json", "blend": "assets/source3d/comet_rs7.blend",
    "sprites": "assets/sprites", "atlas_png": "assets/sheets/riders.png", "atlas_json": "assets/sheets/riders.json"}.items()}
WORK_DEFAULT = os.path.join(tempfile.gettempdir(), "tarmac-comet-riders")
ATTACH_TOL_M = 1e-3       # hand-to-grip / ankle-to-peg IK error above this is a problem
BELOW_ROAD_M = 1e-3       # a part this far under the road is a problem
POLE_TOL_PX = 0.5
SIDE_LIFT_ROWS = 3        # side views: tyre bottom at the anchor columns may sit this many rows above ay
SHEET_ROAD = "#a2a098"    # coral-causeway road_light, background of the contact sheets
SHEET_BG = (30, 28, 40)


def load_valued(path):
    with open(path) as f:
        raw = json.load(f)
    for k, v in raw.items():
        if not k.startswith("_") and (not isinstance(v, dict) or "value" not in v or "label" not in v):
            sys.exit(f"{path}: '{k}' needs 'value' and 'label'")
    return {k: v["value"] for k, v in raw.items() if not k.startswith("_")}


def load_json(path):
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------- skins

def skin_roles(cfg, pal, sid):
    """Colour role -> [shadow, mid, highlight] hex tones for one rider (design/palette.json)."""
    P0 = pal["player"]
    e = P0 if sid == "player" else next(r for r in pal["rivals"] if r["id"] == sid)
    d0, d1 = cfg["dark_tones"]
    dark = [d0, d0, d1]

    def ramp(h):
        c = hex_to_rgb(h)
        return dark if (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255 < cfg["dark_lum_max"] else art_ramp(h)
    roles = {
        "suit_main": ramp(e["suit_primary"]), "suit_trim": ramp(e["suit_secondary"]),
        "helmet_main": ramp(e["helmet_primary"]), "helmet_stripe": ramp(e["helmet_secondary"]),
        "helmet_ring": ramp(e["suit_primary"]), "visor": dark, "gloves": ramp(e.get("gloves", e["helmet_secondary"])),
        "boots": dark, "boot_slider": ramp(e["suit_secondary"]),
        "body_main": ramp(e["bike_primary"]), "body_panel": ramp(e["bike_secondary"]), "body_accent": ramp(e["bike_accent"]),
        "seat": dark, "exhaust_cap": dark,
        "tyre": [d0, d1, d1],  # lifted band, no grey sheen: the light tread bands are the only light marks on the tyre (point 14)
        "tyre_side": [d0, d1, d1],  # sidewall (a lit sidewall would read as a white-wall tyre in side views)
        "tread": [art_ramp(pal["global"]["white"])[0]],  # tread bands (turning tyre, CONTRACT 3.1): white-ramp shadow grey, luminance ratio >= 2 on the dark crown
        "metal": [art_ramp(pal["global"]["white"])[0]],  # white-ramp shadow grey (art direction 3: swingarm)
        "exhaust": [P0["exhaust"]], "tail_light": [P0["tail_light"]],
    }
    roles["screen"] = [roles["body_main"][0]]
    plate = hex_to_rgb(P0["plate"])  # reuse a close existing tone to save a slot
    near = min({t for ts in roles.values() for t in ts}, key=lambda t: math.dist(hex_to_rgb(t), plate))
    roles["plate"] = [near if math.dist(hex_to_rgb(near), plate) < cfg["plate_reuse_dist"] else P0["plate"]]
    roles["plate_number"] = roles["plate"]  # 3x5 digits on a 10 x 6 px plate turn to noise: number only on the 3-D model
    return roles, e


def skin_palette(roles):
    pal = []
    for ts in roles.values():
        for t in ts:
            if t not in pal:
                pal.append(t)
    return pal


def lod_map(roles, drop):
    """{tone: replacement} snapping the dropped bands ('highlight', 'shadow') of every 3-tone ramp to its mid."""
    m = {}
    for ts in roles.values():
        if len(ts) == 3:
            for band, i in (("shadow", 0), ("highlight", 2)):
                if band in drop and ts[i] != ts[1]:
                    m.setdefault(ts[i], ts[1])
    return m


def brake_tone(cfg, roles):
    b = cfg["brake"]
    return rgb_to_hex(mix(hex_to_rgb(roles["tail_light"][0]), hex_to_rgb(b["to"]), b["mix"]))


# ---------------------------------------------------------------- job

def frame_poses(cfg, frames):
    """[(name, pose)] in poses.json order; L poses mirror the R ones."""
    sys.path.insert(0, os.path.join(HERE, "blender"))
    signed = ("roll_deg", "hip_shift_m", "torso_roll_deg", "torso_yaw_deg", "head_roll_deg", "head_yaw_deg")
    out = []
    for n in frames:
        src = n.replace("_L", "_R")
        if src not in cfg["poses"]:
            sys.exit(f"sprite_config.json poses lacks {src}")
        p = dict(cfg["poses"][src])
        if n.startswith("lean_L"):
            p = {k: (-v if k in signed else v) for k, v in p.items()}
            p.update(cfg["poses"].get(n, {}))  # optional left-only tweaks (the bike is asymmetric: exhaust side)
        out.append((n, p))
    return out


def build_job(cfg, poses, pal, skins, only_full, blend, views=True):
    cam = poses["sprite_camera"]
    if cam["projection"] != "orthographic":
        sys.exit("poses.json sprite_camera: only an orthographic camera is supported")
    can = cfg["canvas"]
    sizes = [{"name": "full", "scale": 1.0, **can}] + ([] if only_full else cfg["sizes"])
    for s in sizes:
        ax, ay = s["anchor_px"]
        s["contact_px"] = [ax, ay + 1 - s["lift_px"]]
        s["ppm"] = cam["ppm"] * s["scale"]
    dims_raw = load_json(P["dims"])
    job_skins = []
    for sid in skins:
        roles, e = skin_roles(cfg, pal, sid)
        job_skins.append({"id": sid, "number": e["number"], "roles": roles, "dims": cfg["skins"][sid]["dims"],
                          "poses": cfg["skins"][sid].get("poses", {}),  # per-skin pose tweaks (part swaps change the leg gap)
                          "roles_3d": {"plate_number": [pal["global"]["outline"]]}})
    cc = cfg["crash"]
    crash_sizes = [{"name": s["name"], "scale": s["scale"], "width_px": math.ceil(cc["canvas"]["width_px"] * s["scale"]),
                    "height_px": math.ceil(cc["canvas"]["height_px"] * s["scale"])} for s in sizes]
    for s in crash_sizes:
        s["contact_px"] = [s["width_px"] / 2, s["height_px"] / 2]  # the rig's screen box is centred here
    crash = [("rider", n, p) for n, p in cc["rider"].items()] + [("bike", n, p) for n, p in cc["bike"].items()]
    return {"camera": cam, "k": cfg["supersample"], "sizes": sizes, "crash": crash, "crash_sizes": crash_sizes,
            "outline": pal["global"]["outline"], "light": cfg["light"], "poses": frame_poses(cfg, poses["frames"]),
            "dims": dims_raw, "skins": job_skins, "pole_test": True, "views": cfg["views"] if views else [],
            "shadow": dict(cfg["shadow"], colour=pal["global"]["shadow"]),
            "roughness": cfg["roughness"], "blend_path": blend}


def run_blender(job, raw):
    if os.path.isdir(raw):
        shutil.rmtree(raw)  # an old render can never pass the checks
    os.makedirs(raw)
    jp = os.path.join(raw, "job.json")
    with open(jp, "w") as f:
        json.dump(job, f, indent=1)
    t0 = time.perf_counter()
    res = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", RENDER_SCRIPT, "--", "--job", jp, "--out", raw],
                         capture_output=True, text=True, timeout=3600)
    log = res.stdout + res.stderr
    with open(os.path.join(raw, "blender.log"), "w") as f:
        f.write(log)
    if res.returncode != 0 or "Traceback" in log or not os.path.exists(os.path.join(raw, "render_info.json")):
        sys.exit(f"Blender failed (exit {res.returncode}); see {raw}/blender.log\n" + log[-3000:])
    return time.perf_counter() - t0


# ---------------------------------------------------------------- pixelise

def line_inputs(sk, lines_cfg, depth_range):
    groups = sorted(set(sk["part_groups"].values()))
    group_of = np.full(max(sk["part_ids"].values()) + 1, -1)
    for name, i in sk["part_ids"].items():
        group_of[i] = groups.index(sk["part_groups"][name])
    darkest = {px.parse_hex_list(a)[0]: px.parse_hex_list(b)[0] for a, b in sk["darkest"].items()}
    near, far = depth_range
    rider = {g for n, g in sk["part_groups"].items() if sk["part_type"][n] in RIDER_PARTS}
    return {"group_of": group_of, "darkest": darkest, "min_jump": lines_cfg["min_depth_jump_m"] / (far - near) * 255,
            "front": [g in rider for g in groups]}  # owner's point 7: an outline where the rider overlaps the bike


CRASH_MIN_ISLAND_PX = {"full": 20, "@2": 8, "@4": 4}  # a loose bike part (footpeg) floating off the body is noise


def drop_islands(a, min_px):
    """Remove 4-connected opaque pieces (outline included) smaller than min_px."""
    from collections import deque
    solid = a[..., 3] == 255
    seen = np.zeros_like(solid)
    out = a.copy()
    h, w = solid.shape
    for y0, x0 in zip(*np.nonzero(solid)):
        if seen[y0, x0]:
            continue
        q, reg = deque([(y0, x0)]), []
        seen[y0, x0] = True
        while q:
            y, x = q.popleft()
            reg.append((y, x))
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= v < h and 0 <= u < w and solid[v, u] and not seen[v, u]:
                    seen[v, u] = True
                    q.append((v, u))
        if len(reg) < min_px:
            ys, xs = zip(*reg)
            out[list(ys), list(xs)] = 0
    return out


def recolour(a, mapping):
    out = a.copy()
    code = px._codes(a)
    for src, dst in mapping.items():
        s = px.parse_hex_list(src)[0]
        hit = code == ((s[0] << 16) | (s[1] << 8) | s[2])
        out[hit, :3] = px.parse_hex_list(dst)[0]
    return out


def make_brake(a, tl_hex, bright_hex, hot_hex, hot_px):
    """Tail-light pixels -> the bright tone; the hot_px most central ones -> hot_hex."""
    out = recolour(a, {tl_hex: bright_hex})
    tl = px._codes(a) == int(tl_hex[1:], 16)
    ys, xs = np.nonzero(tl)
    if len(ys) and hot_px:
        cy, cx = ys.mean(), xs.mean()
        order = np.argsort((ys - cy) ** 2 * 4 + (xs - cx) ** 2, kind="stable")[:hot_px]
        out[ys[order], xs[order], :3] = px.parse_hex_list(hot_hex)[0]
    return out


def pixelize_all(work, info, job, cfg):
    """frames/<skin>/<size>/<frame>.png (+ _b at full size); fx/shadow_<frame>.png; fx/tread_<frame><size>.png.
    Returns ({skin: {size: {frame: rgba}}}, {frame: shadow rgba}, {frame + size suffix: tread overlay rgba}, tread report)."""
    k = info["k"]
    outline = px.parse_hex_list(info["outline"])[0]
    raw = os.path.join(work, "raw")
    out, tread_b = {}, {}
    for skin in job["skins"]:
        sid = skin["id"]
        sk = info["skins"][sid]
        palette = [px.parse_hex_list(h)[0] for h in sk["palette"]]
        lines = line_inputs(sk, cfg["lines"], info["depth_range_m"])
        out[sid] = {}
        for sz in info["sizes"]:
            lod = lod_map(skin["roles"], cfg["lod"].get(sz["name"], []))
            d = os.path.join(work, "frames", sid, sz["name"])
            os.makedirs(d, exist_ok=True)
            out[sid][sz["name"]] = {}
            for fr in sk["frames"]:
                n = fr["name"]
                src = Image.open(os.path.join(raw, sid, sz["name"], f"k{k}", n + ".png"))
                ids = Image.open(os.path.join(raw, sid, sz["name"], f"id_k{k}", n + ".png"))
                mo = cfg["min_open_px"][sz["name"]]
                a = np.asarray(px.pixelize(src, k, "mode", palette, outline, lines=dict(lines, ids=ids), min_open=mo))
                if fr.get("crash"):  # crash frame: no tread pattern B, no brake frame
                    a = drop_islands(recolour(a, lod) if lod else a, CRASH_MIN_ISLAND_PX[sz["name"]])
                    Image.fromarray(a).save(os.path.join(d, n + ".png"))
                    out[sid][sz["name"]][n] = a
                    continue
                src_b = Image.open(os.path.join(raw, sid, sz["name"], f"kb{k}", n + ".png"))
                b = np.asarray(px.pixelize(src_b, k, "mode", palette, outline, lines=dict(lines, ids=ids), min_open=mo))
                if lod:
                    a, b = recolour(a, lod), recolour(b, lod)
                Image.fromarray(a).save(os.path.join(d, n + ".png"))
                out[sid][sz["name"]][n] = a
                tread_b.setdefault(sz["name"], {}).setdefault(n, {})[sid] = (a, b)
                if sz["name"] == "full" and "#" not in n:  # no _b for side views (CONTRACT 3.1)
                    hot = max(sk["palette"], key=lambda h: sum(hex_to_rgb(h)))
                    b = make_brake(a, skin["roles"]["tail_light"][0], brake_tone(cfg, skin["roles"]), hot, cfg["brake"]["hot_px"])
                    Image.fromarray(b).save(os.path.join(d, n + "_b.png"))
                    out[sid][sz["name"]][n + "_b"] = b
    treads, tread_report = tread_overlays(tread_b, work)
    shadows = {}
    sdir = os.path.join(raw, "shadow")
    if os.path.isdir(sdir):
        col = hex_to_rgb(job["shadow"]["colour"])
        for n in sorted(f[:-4] for f in os.listdir(sdir)):
            s = np.asarray(Image.open(os.path.join(sdir, n + ".png")).convert("RGBA"))
            m = px.binarize_alpha(px.downscale(s, k, "mode"))[..., 3] == 255
            a = np.zeros(m.shape + (4,), np.uint8)
            a[m] = (*col, 255)
            shadows[n] = a
            os.makedirs(os.path.join(work, "frames", "fx"), exist_ok=True)
            Image.fromarray(a).save(os.path.join(work, "frames", "fx", f"shadow_{n}.png"))
    return out, shadows, treads, tread_report


def tread_overlays(tread_b, work):
    """One overlay per frame and size, shared by all skins (CONTRACT 3.1 'Turning tyre'): the player's pattern-B
    pixels that differ from pattern A, kept only where every other skin's pattern B differs from its pattern A
    too (a rival part covering the tyre there would otherwise be painted over). Not colour-equal: at @4 the LOD
    snaps the band grey to the white mid only on skins with a white ramp. Returns ({key: rgba}, report)."""
    treads, report = {}, {}
    for sname, by_frame in tread_b.items():
        suffix = "" if sname == "full" else sname
        for n, by_skin in by_frame.items():
            ref = by_skin.get("player") or next(iter(by_skin.values()))
            a0, b0 = ref
            m = (a0 != b0).any(-1)
            for a, b in by_skin.values():
                m &= (a != b).any(-1)
            lost = {sid: int(((a != b).any(-1) & ~m).sum()) for sid, (a, b) in by_skin.items()}
            report[n + suffix] = {"px": int(m.sum()), "lost_px": {s: v for s, v in lost.items() if v}}
            if not m.any():
                continue  # nothing turns at this size (all tyre tones merged): no overlay, the engine skips it
            o = np.zeros_like(b0)
            o[m] = b0[m]
            treads[n + suffix] = o
            os.makedirs(os.path.join(work, "frames", "fx"), exist_ok=True)
            Image.fromarray(o).save(os.path.join(work, "frames", "fx", f"tread_{n}{suffix}.png"))
    return treads, report


# ---------------------------------------------------------------- checks

def pole_check(work, info):
    """Measure the 1 m vertical pole and the 1 m road line on the canvas (k x supersampled renders)."""
    k = info["k"]
    res = {}
    for name in ("pole", "road"):
        a = np.asarray(Image.open(os.path.join(work, "raw", "pole", f"{name}_k{k}.png")).convert("RGBA"))
        rows = np.nonzero((a[..., 3] >= 128).any(1))[0]
        cols = np.nonzero((a[..., 3] >= 128).any(0))[0]
        res[name] = {"top_px": rows.min() / k, "foot_px": (rows.max() + 1) / k, "height_px": (rows.max() + 1 - rows.min()) / k,
                     "x_centre_px": (cols.min() + cols.max() + 1) / 2 / k}
    return res


def frame_problems(a, anchor, outline, side_view=False):
    """Sprite checks + the anchor rule. Side views keep the rear view's anchor (the contact renders on the same
    canvas point, checked from the render); seen at an angle the tyre's rear arc hangs less far under the contact,
    so their lowest row at the anchor columns may sit up to SIDE_LIFT_ROWS above ay."""
    probs = px.check_sprite(Image.fromarray(a), outline)
    ax, ay = anchor
    opaque = a[..., 3] == 255
    rows = np.nonzero(opaque[:, ax - 1:ax + 1].any(1))[0]
    low = rows.max() if len(rows) else None
    if low is None or not (ay - (SIDE_LIFT_ROWS if side_view else 0) <= low <= ay):
        probs.append(f"lowest opaque row at the anchor columns is {low}, not ay {ay}")
    if not side_view and not opaque[ay, ax - 1:ax + 1].any():
        probs.append("anchor pixel not opaque")
    return probs


TREAD_BARS_MIN = {"full": 2, "@2": 1}  # rear views: light tread bands per pattern that must show (owner's point 14)


def tread_bars(a, t, dark_hex):
    """(bars in pattern A, bars in pattern B): a bar = a 4-connected patch of >= 3 light pixels (luminance ratio
    >= 2 against the dark tyre tone) among the pixels the tread overlay t changes (bars tilt with the lean)."""
    def lum(rgb):
        c = np.asarray(rgb, float) / 255
        c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return c @ [0.2126, 0.7152, 0.0722]
    on = t[..., 3] == 255
    d = lum(hex_to_rgb(dark_hex))
    out = []
    for im in (a, t):
        light = np.pad(on & ((lum(im[..., :3]) + 0.05) / (d + 0.05) >= 2), 1)
        patches = measure_riders.holes(np.where(light[..., None], 0, 255).astype(np.uint8).repeat(4, -1))
        out.append(sum(1 for n_px, _, _ in patches if n_px >= 3))
    return tuple(out)


def anchored(a, h, w):
    """Silhouette of a sprite placed with its trimmed box's bottom-centre on (h - 1, w // 2) of an h x w grid."""
    ys, xs = np.nonzero(a[..., 3] == 255)
    out = np.zeros((h, w), bool)
    cx = xs.min() + (xs.max() - xs.min() + 1) // 2
    out[ys - ys.max() + h - 1, xs - cx + w // 2] = True
    return out


def step_diff(a, b):
    """Share of differing silhouette pixels between two sprites anchored bottom-centre: |A xor B| / |A or B|."""
    h, w = max(a.shape[0], b.shape[0]) * 2, max(a.shape[1], b.shape[1]) * 2
    A, B = anchored(a, h, w), anchored(b, h, w)
    return float((A ^ B).sum() / (A | B).sum())


def crash_checks(frames, job, cc):
    """Crash frames (CONTRACT 3.1): every skin x pose x size present, the lying rider's box, and the silhouette change
    between consecutive poses (rider 1-8, bike 1-6) at full size and @2. Returns (problems, report)."""
    problems, rep = [], {"lying_px": {}, "step_diff": {}}
    want_w, want_h, tol = cc["lying_px"]
    names = [n for _, n, _ in job["crash"]]
    for sid, by_size in frames.items():
        for sname, fr in by_size.items():
            missing = [n for n in names if n not in fr]
            if missing:
                problems.append(f"{sid}@{sname}: crash frames missing {missing}")
        a = by_size["full"].get("crash_rider_8")
        if a is not None:
            ys, xs = np.nonzero(a[..., 3] == 255)
            w, h = int(np.ptp(xs) + 1), int(np.ptp(ys) + 1)
            rep["lying_px"][sid] = [w, h]
            if abs(w - want_w) > tol or abs(h - want_h) > tol:
                problems.append(f"{sid}/crash_rider_8: lying box {w} x {h} px, want {want_w} x {want_h} +-{tol}")
        for sname in ("full", "@2"):
            if sname not in by_size:
                continue
            for kind in ("rider", "bike"):
                seq = [n for k, n, _ in job["crash"] if k == kind]
                for p, q in zip(seq, seq[1:]):
                    d = round(step_diff(by_size[sname][p], by_size[sname][q]), 3)
                    rep["step_diff"][f"{sid}/{p[6:]}>{q[-1]} {sname}"] = d
                    if sname == "full" and d < cc["min_step_diff"]:
                        problems.append(f"{sid}/{p}->{q}: silhouettes differ by {d:.2f}, want >= {cc['min_step_diff']}")
    return problems, rep


def run_checks(work, info, job, frames, cfg, poses, treads):
    problems, report = [], {}
    outline = px.parse_hex_list(info["outline"])[0]
    # camera proof (CONTRACT 2): pole PPM cos(el) tall, road line PPM sin(el) tall, both standing on the contact
    pole = pole_check(work, info)
    cam = info["camera"]
    el = math.radians(cam["elevation_deg"])
    full = info["sizes"][0]
    report["pole"] = pole
    for name, want in (("pole", cam["ppm"] * math.cos(el)), ("road", cam["ppm"] * math.sin(el))):
        m = pole[name]
        m["want_height_px"] = round(want, 3)
        if (abs(m["height_px"] - want) > POLE_TOL_PX or abs(m["foot_px"] - full["contact_px"][1]) > POLE_TOL_PX
                or abs(m["x_centre_px"] - full["contact_px"][0]) > POLE_TOL_PX):
            problems.append(f"camera proof {name}: {m} (want height {want:.2f}, foot {full['contact_px']})")
    # frames
    report["colours"], report["rig"] = {}, {}
    for sid, by_size in frames.items():
        sk = info["skins"][sid]
        anchors = {}
        for sz in info["sizes"]:
            for n, a in by_size[sz["name"]].items():
                if n.startswith("crash_"):  # anchor = bottom-centre of the trimmed box (set on publish)
                    for p in px.check_sprite(Image.fromarray(a), outline):
                        problems.append(f"{sid}/{n}@{sz['name']}: {p}")
                    report["colours"][f"{sid}/{n}@{sz['name']}"] = int(len(np.unique(a[a[..., 3] == 255][:, :3], axis=0)))
                    continue
                for p in frame_problems(a, sz["anchor_px"], outline, "#" in n):
                    problems.append(f"{sid}/{n}@{sz['name']}: {p}")
                t = treads.get(n.removesuffix("_b") + ("" if sz["name"] == "full" else sz["name"]))
                if t is not None:  # pattern B = the frame with its tread overlay: the same sprite rules hold
                    b = a.copy()
                    b[t[..., 3] == 255] = t[t[..., 3] == 255]
                    for p in px.check_sprite(Image.fromarray(b), outline):
                        problems.append(f"{sid}/{n}@{sz['name']} + tread: {p}")
                    want = TREAD_BARS_MIN.get(sz["name"], 0) if "#" not in n else 0
                    bars = tread_bars(a, t, cfg["dark_tones"][0])
                    report.setdefault("tread_bars", {})[f"{sid}/{n}@{sz['name']}"] = bars
                    if min(bars) < want:
                        problems.append(f"{sid}/{n}@{sz['name']}: tread bars A/B {bars}, want >= {want} each (point 14)")
                report["colours"][f"{sid}/{n}@{sz['name']}"] = int(len(np.unique(a[a[..., 3] == 255][:, :3], axis=0)))
            for fr in (f for f in sk["frames"] if not f.get("crash")):
                m = fr["anchor_measured_px"][sz["name"]]
                anchors.setdefault(sz["name"], set()).add(tuple(round(v, 3) for v in m))
                if any(abs(v - t) > 0.01 for v, t in zip(m, sz["contact_px"])):
                    problems.append(f"{sid}/{fr['name']}@{sz['name']}: contact rendered at {m}, want {sz['contact_px']}")
        for fr in (f for f in sk["frames"] if not f.get("crash")):
            tag = f"{sid}/{fr['name']}"
            if fr["collisions"]:
                problems.append(f"{tag}: rider/bike collisions {fr['collisions']}")
            if fr["lowest_z_m"] < -BELOW_ROAD_M:
                problems.append(f"{tag}: {fr['lowest_part']} {fr['lowest_z_m']:.4f} m under the road")
            err = max(fr["attach_error_m"].values())
            if err > ATTACH_TOL_M:
                problems.append(f"{tag}: hand/foot {err:.4f} m off its grip/peg (out of reach)")
            report["rig"][tag] = {"lowest_z_m": round(fr["lowest_z_m"], 5), "lowest_part": fr["lowest_part"], "attach_max_m": err}
        report.setdefault("anchors", {})[sid] = {k: sorted(v) for k, v in anchors.items()}
    # silhouette openings on every skin (owner's points 9, 11, 13): in LAN play any skin can be the local rider
    for sid, by_size in frames.items():
        for n, a in by_size["full"].items():
            if "#" not in n and not n.startswith("crash_"):
                p = measure_riders.holes_problem(n, a)
                if p:
                    problems.append(f"{sid}/{n}: {p}")
    crash_problems, report["crash"] = crash_checks(frames, job, cfg["crash"])
    problems += crash_problems
    # proportion gate on the player
    figs = measure_riders.measure_skin(work, "player") if "player" in frames else {}
    rows, failed = measure_riders.gate(figs, poses, cfg["gate_waivers"])
    report["gate"] = {"rows": rows, "failed": failed, "figures": figs}
    problems += [f"gate: {f}" for f in failed]
    return problems, report


# ---------------------------------------------------------------- sheets

def on_road(a, shadow=None, bg=SHEET_ROAD):
    img = Image.new("RGBA", (a.shape[1], a.shape[0]), bg)
    if shadow is not None:
        s = Image.fromarray(shadow)
        img.alpha_composite(s)
    img.alpha_composite(Image.fromarray(a))
    return img


def bbox_union(arrays, pad=2):
    box = None
    for a in arrays:
        ys, xs = np.nonzero(a[..., 3])
        b = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    h, w = arrays[0].shape[:2]
    return (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad))


def rows_sheet(title, rows, scale):
    """rows: [(row label, [(cell label, PIL image)])] -> one labelled sheet, cells scaled by `scale`."""
    gap, lh = 6, 14
    cells = [c for _, r in rows for c in r]
    cw = max(c.width for _, c in cells) * scale
    width = gap + max(len(r) for _, r in rows) * (cw + gap)
    height = lh + sum(lh + max(c.height for _, c in r) * scale + lh + gap for _, r in rows) + gap
    sheet = Image.new("RGB", (width, height), SHEET_BG)
    d = ImageDraw.Draw(sheet)
    d.text((gap, 2), title, fill=(240, 236, 226))
    y = lh
    for label, r in rows:
        d.text((gap, y + 1), label, fill=(200, 196, 186))
        y += lh
        rh = max(c.height for _, c in r) * scale
        for i, (cl, c) in enumerate(r):
            x = gap + i * (cw + gap)
            big = c.resize((c.width * scale, c.height * scale), Image.NEAREST)
            sheet.paste(big, (x + (cw - big.width) // 2, y + rh - big.height))
            d.text((x + 2, y + rh + 1), cl, fill=(240, 236, 226))
        y += rh + lh + gap
    return sheet


def with_tread(a, t):
    if t is None:
        return a
    b = a.copy()
    b[t[..., 3] == 255] = t[t[..., 3] == 255]
    return b


def rider_sheets(folder, sid, by_size, shadows, names, treads):
    full = by_size["full"]
    box = bbox_union([full[n] for n in names] + [shadows[n] for n in names if n in shadows])
    lean = [(n[5:], on_road(full[n], shadows.get(n)).crop(box)) for n in names]
    brake = [(n[5:] + "_b", on_road(full[n + "_b"], shadows.get(n)).crop(box)) for n in names]
    rows = [("lean frames (full size, on the road with the shadow)", lean), ("brake: _b", brake)]
    for s in ("@2", "@4"):
        if s in by_size:
            b = bbox_union([by_size[s][n] for n in names])
            rows.append((f"small size {s} (own render)", [(n[5:] + s, on_road(by_size[s][n]).crop(b)) for n in names]))
    rows_sheet(f"{sid}: rider frames at 4x (nearest)", rows, 4).save(os.path.join(folder, "_contact.png"))
    seq = names + names[-2:0:-1]  # L3 .. R3 .. L2, then loops
    big = [on_road(with_tread(full[n], treads.get(n) if i % 2 else None), shadows.get(n)).crop(box)
           for i, n in enumerate(seq)]  # the tread alternates every frame: the wheel turns while the bike leans
    big = [im.convert("RGB").resize((im.width * 4, im.height * 4), Image.NEAREST) for im in big]
    pal_img = big[0].quantize(colors=64, method=Image.MEDIANCUT, dither=0)
    frames = [im.quantize(palette=pal_img, dither=0) for im in big]
    frames[0].save(os.path.join(folder, "_lean.gif"), save_all=True, append_images=frames[1:], duration=80, loop=0, optimize=False)


def pack_atlas(entries):
    """entries: [(key, rgba, (ax, ay), ppm)] -> (sheet RGBA, frames dict). Trimmed shelf packing."""
    items = []
    for key, a, (ax, ay), ppm in entries:
        ys, xs = np.nonzero(a[..., 3])
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        items.append((key, a[y0:y1, x0:x1], int(ax - x0), int(ay - y0), ppm))
    width = 1024
    order = sorted(range(len(items)), key=lambda i: -items[i][1].shape[0])
    x = y = shelf = 0
    pos = {}
    for i in order:
        h, w = items[i][1].shape[:2]
        if x + w > width:
            x, y, shelf = 0, y + shelf + 1, 0
        pos[i] = (x, y)
        x += w + 1
        shelf = max(shelf, h)
    sheet = np.zeros((y + shelf, width, 4), np.uint8)
    frames = {}
    for i, (key, a, ax, ay, ppm) in enumerate(items):
        x, y = pos[i]
        sheet[y:y + a.shape[0], x:x + a.shape[1]] = a
        frames[key] = {"x": int(x), "y": int(y), "w": int(a.shape[1]), "h": int(a.shape[0]), "ax": ax, "ay": ay, "ppm": round(ppm, 3)}
    return sheet, frames


def crash_anchor(a):
    """CONTRACT 3.1 crash frames: bottom row, centre column of the trimmed box (canvas coordinates)."""
    ys, xs = np.nonzero(a[..., 3])
    return int(xs.min() + (xs.max() - xs.min() + 1) // 2), int(ys.max())


def crash_shadow(cc, colour):
    """fx/shadow_crash: a flat oval w x h px in the shadow colour (drawn on the road under a flying sprite)."""
    w, h = cc["shadow_px"]
    yy, xx = np.mgrid[0:h, 0:w]
    m = ((xx + 0.5 - w / 2) / (w / 2)) ** 2 + ((yy + 0.5 - h / 2) / (h / 2)) ** 2 <= 1.0
    a = np.zeros((h, w, 4), np.uint8)
    a[m] = (*hex_to_rgb(colour), 255)
    return a


def crash_sheets(folder, sid, by_size, crash_names):
    """_crash.png (labelled, 4x: full and @2 rows) and _crash.gif (4x, rider 1-8 beside bike 1-6, 100 ms)."""
    riders = [n for n in crash_names if "rider" in n]
    bikes = [n for n in crash_names if "bike" in n]

    def cells(size, ns):
        h, w = trimmed_hw([by_size[size][n] for n in ns])
        return [(n[6:] + ("" if size == "full" else size), on_road(trim_pad(by_size[size][n], h, w))) for n in ns]
    rows = [(f"crash: rider alone ({s})", cells(s, riders)) for s in ("full", "@2") if s in by_size]
    rows += [(f"crash: bike alone ({s})", cells(s, bikes)) for s in ("full", "@2") if s in by_size]
    rows_sheet(f"{sid}: crash frames at 4x (nearest, anchored bottom-centre)", rows, 4).save(os.path.join(folder, "_crash.png"))
    full = by_size["full"]
    h, w = trimmed_hw([full[n] for n in crash_names])
    big = []
    for i in range(len(riders)):
        im = Image.new("RGBA", (2 * w + 4, h), SHEET_ROAD)
        im.alpha_composite(Image.fromarray(trim_pad(full[riders[i]], h, w)), (0, 0))
        im.alpha_composite(Image.fromarray(trim_pad(full[bikes[min(i, len(bikes) - 1)]], h, w)), (w + 4, 0))
        big.append(im.convert("RGB").resize((im.width * 4, im.height * 4), Image.NEAREST))
    pal_img = big[0].quantize(colors=64, method=Image.MEDIANCUT, dither=0)
    gif = [im.quantize(palette=pal_img, dither=0) for im in big]
    gif[0].save(os.path.join(folder, "_crash.gif"), save_all=True, append_images=gif[1:], duration=100, loop=0, optimize=False)


def trimmed_hw(arrays):
    """Largest trimmed (h, w) over the sprites."""
    boxes = [(np.ptp(ys) + 1, np.ptp(xs) + 1) for ys, xs in (np.nonzero(a[..., 3]) for a in arrays)]
    return int(max(b[0] for b in boxes)), int(max(b[1] for b in boxes))


def trim_pad(a, h, w):
    """The sprite's trimmed box placed bottom-centre on an h x w transparent canvas (shared anchor)."""
    ys, xs = np.nonzero(a[..., 3])
    t = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    out = np.zeros((h, w, 4), np.uint8)
    x0 = w // 2 - t.shape[1] // 2
    out[h - t.shape[0]:, x0:x0 + t.shape[1]] = t
    return out


def publish(frames, shadows, info, names, treads, crash_names=(), crash_shadow_a=None):
    """Write the sprites, sheets and atlas into the project."""
    sizes = {s["name"]: s for s in info["sizes"]}
    entries = []
    fx = os.path.join(P["sprites"], "fx")
    for d in [os.path.join(P["sprites"], "player"), fx] + [os.path.join(P["sprites"], "rivals", s) for s in frames if s != "player"]:
        os.makedirs(d, exist_ok=True)
        for old in glob.glob(os.path.join(d, "*.png")) + glob.glob(os.path.join(d, "*.gif")):
            os.remove(old)
    for sid, by_size in frames.items():
        folder = os.path.join(P["sprites"], "player" if sid == "player" else os.path.join("rivals", sid))
        for sname, fr in by_size.items():
            suffix = "" if sname == "full" else sname
            for n, a in fr.items():
                Image.fromarray(a).save(os.path.join(folder, n + suffix + ".png"))
                entries.append((f"{sid}/{n}{suffix}", a, crash_anchor(a) if n.startswith("crash_") else sizes[sname]["anchor_px"],
                                sizes[sname]["ppm"]))
        rider_sheets(folder, sid, by_size, shadows, names, treads)
        crash_sheets(folder, sid, by_size, crash_names)
    for n, a in shadows.items():
        Image.fromarray(a).save(os.path.join(fx, f"shadow_{n}.png"))
        entries.append((f"fx/shadow_{n}", a, sizes["full"]["anchor_px"], sizes["full"]["ppm"]))
    if crash_shadow_a is not None:
        Image.fromarray(crash_shadow_a).save(os.path.join(fx, "shadow_crash.png"))
        entries.append(("fx/shadow_crash", crash_shadow_a, crash_anchor(crash_shadow_a), sizes["full"]["ppm"]))
    for n, a in treads.items():
        sname = next((s for s in sizes if s != "full" and n.endswith(s)), "full")
        Image.fromarray(a).save(os.path.join(fx, f"tread_{n}.png"))
        entries.append((f"fx/tread_{n}", a, sizes[sname]["anchor_px"], sizes[sname]["ppm"]))
    sheet, atlas = pack_atlas(entries)
    Image.fromarray(sheet).save(P["atlas_png"])
    with open(P["atlas_json"], "w") as f:
        json.dump({"image": "riders.png", "frames": atlas}, f, indent=1)
    return len(atlas), sheet.shape


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="render + pixelise + check + publish every rider sprite")
    ap.add_argument("--work", default=WORK_DEFAULT, help="intermediate files (default %(default)s)")
    ap.add_argument("--skins", default="", help="comma separated skin ids (default: all 7); a subset never publishes")
    ap.add_argument("--only-full", action="store_true", help="skip the @2/@4 renders (iteration; never publishes)")
    ap.add_argument("--skip-render", action="store_true", help="reuse WORK/raw from an earlier run")
    ap.add_argument("--no-publish", action="store_true", help="do not write into assets/")
    ap.add_argument("--no-views", action="store_true", help="skip the side views (iteration; never publishes)")
    args = ap.parse_args()
    t0 = time.perf_counter()
    cfg, poses, pal = load_valued(P["config"]), load_json(P["poses"]), load_json(P["palette"])
    all_skins = ["player"] + [r["id"] for r in pal["rivals"]]
    skins = [s for s in args.skins.split(",") if s] or all_skins
    unknown = set(skins) - set(all_skins) or set(skins) - set(cfg["skins"])
    if unknown:
        sys.exit(f"unknown skins {sorted(unknown)}")
    partial = skins != all_skins or args.only_full or args.no_views
    job = build_job(cfg, poses, pal, skins, args.only_full, None if partial else P["blend"], not args.no_views)
    budget = {}
    for s in job["skins"]:  # colour budget before Blender: body tones + outline <= 15
        n = len(set(skin_palette(s["roles"])) | {pal["global"]["outline"]})
        budget[s["id"]] = n
        if n > px.MAX_COLOURS:
            sys.exit(f"skin {s['id']}: {n} colours > {px.MAX_COLOURS}: {s['roles']}")
    raw = os.path.join(args.work, "raw")
    blender_s = None if args.skip_render else run_blender(job, raw)
    info = load_json(os.path.join(raw, "render_info.json"))
    if [s["id"] for s in job["skins"]] != list(info["skins"]) or [s["name"] for s in job["sizes"]] != [s["name"] for s in info["sizes"]]:
        sys.exit("WORK/raw was rendered for other skins or sizes: render again (drop --skip-render)")
    frames, shadows, treads, tread_report = pixelize_all(args.work, info, job, cfg)
    problems, report = run_checks(args.work, info, job, frames, cfg, poses, treads)
    report["tread"] = tread_report
    names = [n for n, _ in job["poses"]]
    crash_names = [n for _, n, _ in job["crash"]]
    shadow_crash = crash_shadow(cfg["crash"], pal["global"]["shadow"])
    published = None
    if not args.no_publish and not partial:
        published = publish(frames, shadows, info, names, treads, crash_names, shadow_crash)
        keys = set(load_json(P["atlas_json"])["frames"])
        want = {f"{s}/{n}{'' if z == 'full' else z}" for s in frames for n in crash_names for z in frames[s]} | {"fx/shadow_crash"}
        if want - keys:
            problems.append(f"atlas lacks crash keys {sorted(want - keys)[:5]}... ({len(want - keys)})")
        report["crash"]["atlas_keys"] = len(want & keys)
    report.update({"budget": budget, "blender_s": blender_s, "total_s": time.perf_counter() - t0, "problems": problems,
                   "published": published, "shadow_info": info.get("shadow")})
    with open(os.path.join(args.work, "checks.json"), "w") as f:
        json.dump(report, f, indent=1, default=str)
    if not args.no_publish and not partial:
        import character_sheet
        character_sheet.build(args.work, report)
    print(measure_riders.format_table(report["gate"]["rows"]))
    print("camera proof:", json.dumps(report["pole"]))
    tr = [v["px"] for v in tread_report.values()]
    print(f"tread overlays: {len(treads)} of {len(tread_report)} frames, {min(tr)}..{max(tr)} px changed;",
          "skipped (empty):", sorted(k for k, v in tread_report.items() if not v["px"]) or "none")
    print("colours per skin palette:", budget, "max per frame:", max(report["colours"].values()))
    print(f"blender {blender_s and round(blender_s, 1)} s, total {report['total_s']:.1f} s, published: {published}")
    cr = report["crash"]
    print("crash: lying rider box", cr["lying_px"], "| step diff min full",
          min(v for k, v in cr["step_diff"].items() if k.endswith(" full")), "@2",
          min((v for k, v in cr["step_diff"].items() if k.endswith(" @2")), default=None), "| atlas crash keys", cr.get("atlas_keys"))
    print("PROBLEMS:", *problems, sep="\n  ")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

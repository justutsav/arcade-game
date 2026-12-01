#!/usr/bin/env python3
"""Proportion gate: measure rendered rider frames against assets/source3d/poses.json.

    python3 tools/measure_riders.py [--work DIR] [--skin player]

Reads the build tree of tools/render_riders.py (DIR/frames/<skin>/full/<frame>.png and the raw
colour + part-id renders in DIR/raw). Prints "ours / target / diff" for every target and exits 1
when a figure is outside tolerance (poses.json tolerance_px for every figure), unless sprite_config.json
'gate_waivers' names it with a reason.

Definitions (screen pixels at the full size; anchor (ax, ay) = contact line x and the outline
row under the tyre, from render_info.json):
- box: bounding box of every opaque pixel (bike + rider + outline; the shadow is a separate sprite).
- x_in: (pixel centre x - ax) toward the inside of the turn (screen right for R frames and C0);
  up: ay - pixel row.
- tail light: centroid of the tail-light part pixels (part-id pass). Size: their bounding box.
- helmet: centroid of the opaque pixels in the top 8 rows of the sprite (the poses.json definition).
  helmet_part: the same over the top 8 rows of the helmet part's own pixels (part-id pass), against the
  same target. Both are gated; they differ only when something else (the leaned bike's screen or the
  outside hand) stands higher than the helmet.
- tail_sweep (lean frames): tail_light_x_in - contact_shift_px (poses.json), i.e. the tail light's x when the
  game draws the frame with its contact shift, against the upright frame's tail_light_x_in; tolerance 4 px.
- spine_in (owner's point 6, steps 1-3): helmet part centroid x_in minus hump part centroid x_in: the visible
  centre line (helmet over the upper back) must tilt INTO the bend by at least SPINE_MIN_PX.
- holes (owner's points 9, 11, 13): transparent regions not connected to the canvas edge (4-neighbour). Steps 0-1
  must have none; steps 2-3 exactly one, the road strip between the inside leg and the bike: leg_gap_px = its
  widest row run (transparent pixels, after the outline), at least LEG_GAP_MIN_PX; leg_gap_rows = its height.
- upright bands (rows counted from the top opaque row): helmet ends on the last row with helmet
  pixels; torso and arms end on the last row with torso / hump / pelvis / arm pixels; the tyre
  band starts on the first row with rear-tyre pixels. Widths: helmet, torso ("elbows"), tail
  ("with knees") = widest opaque row inside the band; shoulders, hands, tail unit and tyre = span of the
  shoulder / glove / tail / rear-tyre parts + 2 outline px.
- upright legs (poses.json upright_legs, owner's points 12 and 15): w_lower_legs = widest opaque row in the
  lower-leg rows (boots beside the tyre), target 2 x the outer distance + 1; boot_sole_row = last row with
  boot pixels.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POSES = os.path.join(ROOT, "assets", "source3d", "poses.json")
CONFIG = os.path.join(ROOT, "assets", "source3d", "sprite_config.json")
sys.path.insert(0, HERE)
import pixelize as px  # noqa: E402

TORSO_PARTS = ("torso", "hump", "pelvis", "shoulder", "upper_arm", "elbow", "forearm", "glove")
TAIL_PARTS = ("tail_unit", "tail_horn", "tail_hump", "tail_fin")
SWEEP_TOL_PX = 4  # lean sweep: tail light x minus the contact shift, against the upright frame (lead's brief)
LEG_GAP_MIN_PX = 2  # owner's point 11: the road strip between the inside leg and the bike at steps 2-3
SPINE_MIN_PX = 1  # owner's point 6: helmet at least this far inside the upper back at steps 1-3 (lead's critic, M3)


def holes(a):
    """Transparent 4-connected regions that do not touch the canvas edge: [(n_px, widest row run, rows)]."""
    from collections import deque
    free = a[..., 3] == 0
    seen = np.zeros_like(free)
    h, w = free.shape
    out = []
    for y0, x0 in zip(*np.nonzero(free)):
        if seen[y0, x0]:
            continue
        q, region, edge = deque([(y0, x0)]), [], False
        seen[y0, x0] = True
        while q:
            y, x = q.popleft()
            region.append((y, x))
            edge |= y in (0, h - 1) or x in (0, w - 1)
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= v < h and 0 <= u < w and free[v, u] and not seen[v, u]:
                    seen[v, u] = True
                    q.append((v, u))
        if not edge:
            ys = np.array([p[0] for p in region])
            out.append((len(region), int(np.bincount(ys).max()), int(np.ptp(ys) + 1)))
    return sorted(out, reverse=True)


def holes_problem(name, a):
    """Owner's points 9, 11, 13 for one rear-view lean frame: None when it has the openings it should."""
    hs = holes(a)
    if int(name.removesuffix("_b")[-1]) < 2:
        return None if not hs else f"{len(hs)} opening(s) {hs}, want none"
    if len(hs) != 1 or hs[0][1] < LEG_GAP_MIN_PX:
        return f"openings {hs}, want exactly the leg gap (widest row >= {LEG_GAP_MIN_PX} px)"
    return None


def _centroid(mask, ax, ay, side):
    ys, xs = np.nonzero(mask)
    return round(side * (xs.mean() + 0.5 - ax), 2), round(ay - ys.mean(), 2)


def _span(mask):
    xs = np.nonzero(mask.any(0))[0]
    return int(xs.max() - xs.min() + 1) if len(xs) else 0


def frame_figures(a, ptype, anchor, side, upright, legs=None):
    """a: final RGBA sprite; ptype: (H, W) array of part type names ('' = none); anchor (ax, ay);
    side: +1 when the inside of the turn is screen right; legs: poses.json upright_legs (upright frame).
    Returns {figure: value}."""
    ax, ay = anchor
    mask = a[..., 3] == 255
    ys, xs = np.nonzero(mask)
    top = int(ys.min())
    f = {"box_w": int(xs.max() - xs.min() + 1), "box_h": int(ys.max() - top + 1)}
    hs = holes(a)
    f["holes"] = len(hs)
    if hs:
        f["leg_gap_px"], f["leg_gap_rows"] = hs[0][1], hs[0][2]
    tl = ptype == "tail_light"
    if tl.any():
        f["tail_light_x_in"], f["tail_light_up"] = _centroid(tl, ax, ay, side)
        tys, txs = np.nonzero(tl)
        f["tail_light_w"], f["tail_light_h"] = int(np.ptp(txs) + 1), int(np.ptp(tys) + 1)
    top8 = np.zeros_like(mask)
    top8[top:top + 8] = mask[top:top + 8]
    f["helmet_x_in"], f["helmet_up"] = _centroid(top8, ax, ay, side)
    hm = ptype == "helmet"
    if hm.any():  # the helmet part itself: the same target when the top 8 rows are not the helmet (deep lean)
        hys = np.nonzero(hm.any(1))[0]
        top8h = hm & (np.arange(hm.shape[0])[:, None] < hys.min() + 8)
        f["helmet_part_x_in"], f["helmet_part_up"] = _centroid(top8h, ax, ay, side)
        hu = ptype == "hump"
        if hu.any() and not upright:
            f["spine_in"] = round(_centroid(hm, ax, ay, side)[0] - _centroid(hu, ax, ay, side)[0], 2)
    if upright:
        def last_row(parts):
            r = np.nonzero(np.isin(ptype, parts).any(1))[0]
            return int(r.max()) if len(r) else top

        def widest(r0, r1):
            return int(max(_span(mask[r:r + 1]) for r in range(r0, r1 + 1)))
        h_end, t_end = last_row(["helmet"]), last_row(TORSO_PARTS)
        tyre_rows = np.nonzero((ptype == "rear_tyre").any(1))[0]
        y_start = int(tyre_rows.min()) if len(tyre_rows) else int(ys.max())
        bottom = int(ys.max())
        f.update({"band_helmet_end": h_end - top, "band_torso_end": t_end - top, "band_tyre_start": y_start - top,
                  "w_helmet": widest(top, h_end), "w_elbows": widest(h_end + 1, t_end),
                  "w_shoulders": _span(ptype == "shoulder") + 2, "w_hands": _span(ptype == "glove") + 2,
                  "w_tail_unit": _span(np.isin(ptype, TAIL_PARTS)) + 2,
                  "w_with_knees": widest(t_end + 1, y_start - 1) if y_start - 1 > t_end else 0,
                  "w_tyre": _span(ptype == "rear_tyre") + 2})
        if legs is not None:
            r0, r1 = legs["lower_leg_and_boot_rows_from_top"]
            f["w_lower_legs"] = widest(top + r0, top + r1)
            boot = np.nonzero((ptype == "boot").any(1))[0]
            f["boot_sole_row"] = int(boot.max()) - top if len(boot) else None
    return f


def targets(poses):
    """{(step, figure): (target, tolerance)} from poses.json."""
    t = poses["targets"]
    tol = t["tolerance_px"]
    out = {}
    for s in t["steps"]:
        i = s["step"]
        out[(i, "box_w")] = (s["bbox_w"], tol)
        out[(i, "box_h")] = (s["bbox_h"], tol)
        out[(i, "tail_light_x_in")], out[(i, "tail_light_up")] = (s["tail_light"][0], tol), (s["tail_light"][1], tol)
        out[(i, "helmet_x_in")], out[(i, "helmet_up")] = (s["helmet"][0], tol), (s["helmet"][1], tol)
        out[(i, "helmet_part_x_in")], out[(i, "helmet_part_up")] = (s["helmet"][0], tol), (s["helmet"][1], tol)
    bands = {b["part"]: b for b in t["upright_bands_rows_from_top"]}
    out[(0, "band_helmet_end")] = (bands["helmet"]["rows"][1], tol)
    out[(0, "band_torso_end")] = (bands["torso and arms"]["rows"][1], tol)
    out[(0, "band_tyre_start")] = (bands["rear tyre"]["rows"][0], tol)
    out[(0, "w_helmet")] = (bands["helmet"]["width_px"], tol)
    w = bands["torso and arms"]["width_px"]
    out[(0, "w_shoulders")], out[(0, "w_elbows")], out[(0, "w_hands")] = (w["shoulders"], tol), (w["elbows"], tol), (w["hands"], tol)
    w = bands["tail and seat"]["width_px"]
    out[(0, "w_tail_unit")], out[(0, "w_with_knees")] = (w["tail_unit"], tol), (w["with_knees"], tol)
    out[(0, "w_tyre")] = (bands["rear tyre"]["width_px"], tol)
    out[(0, "tail_light_w")], out[(0, "tail_light_h")] = (t["tail_light_px"][0], tol), (t["tail_light_px"][1], tol)
    legs = t["upright_legs"]
    out[(0, "w_lower_legs")] = (round(2 * legs["lower_leg_distance_from_centre_px"][1] + 1), tol)
    out[(0, "boot_sole_row")] = (legs["boot_sole_row_from_top"], tol)
    return out


def gate(figs, poses, waivers):
    """figs: {frame name: figures}. Returns (rows, failed): rows (label, ours, target, diff, tol, status)."""
    rows, failed = [], []
    for (step, key), (target, tol) in targets(poses).items():
        names = ["lean_C0"] if step == 0 else [f"lean_L{step}", f"lean_R{step}"]
        for n in names:
            if n not in figs:
                continue
            label = f"{n[5:]} {key}"
            ours = figs[n].get(key)
            if ours is None:
                rows.append((label, None, target, None, tol, "MISSING"))
                failed.append(label)
                continue
            diff = round(ours - target, 2)
            ok = abs(diff) <= tol
            status = "ok" if ok else ("WAIVED" if label in waivers else "FAIL")
            if status == "FAIL":
                failed.append(label)
            rows.append((label, ours, target, diff, tol, status))
    # silhouette openings (owner's points 9, 11, 13): none at steps 0-1; at steps 2-3 exactly the leg gap
    for n in sorted(figs):
        step = int(n[-1])
        want = 1 if step >= 2 else 0
        f = figs[n]
        label = f"{n[5:]} holes"
        ok = f.get("holes") == want and (not want or f.get("leg_gap_px", 0) >= LEG_GAP_MIN_PX)
        shown = f.get("holes") if not want else f"{f.get('holes')}:{f.get('leg_gap_px', 0)}px"
        status = "ok" if ok else ("WAIVED" if label in waivers else "FAIL")
        if status == "FAIL":
            failed.append(label)
        rows.append((label, shown, f"{want}" + (f":>={LEG_GAP_MIN_PX}px" if want else ""), None, 0, status))
    # centre line into the bend (owner's point 6): helmet inside the upper back at steps 1-3
    for n in sorted(figs):
        if int(n[-1]) == 0:
            continue
        label = f"{n[5:]} spine_in"
        ours = figs[n].get("spine_in")
        ok = ours is not None and ours >= SPINE_MIN_PX
        status = "ok" if ok else ("WAIVED" if label in waivers else "FAIL")
        if status == "FAIL":
            failed.append(label)
        rows.append((label, ours, f">={SPINE_MIN_PX}", None, 0, status))
    # lean sweep (owner's point 9): drawn with its contact shift (CONTRACT 3.1), the tail light of every
    # lean frame stays on the upright frame's vertical line within SWEEP_TOL_PX
    shifts = poses["targets"]["steps"]
    base = figs.get("lean_C0", {}).get("tail_light_x_in")
    for n in sorted(figs):
        step = int(n[-1])
        if step == 0 or base is None or "tail_light_x_in" not in figs[n]:
            continue
        label = f"{n[5:]} tail_sweep"
        ours = round(figs[n]["tail_light_x_in"] - shifts[step]["contact_shift_px"], 2)
        diff = round(ours - base, 2)
        status = "ok" if abs(diff) <= SWEEP_TOL_PX else ("WAIVED" if label in waivers else "FAIL")
        if status == "FAIL":
            failed.append(label)
        rows.append((label, ours, base, diff, SWEEP_TOL_PX, status))
    return rows, failed


def format_table(rows):
    out = [f"{'figure':28s} {'ours':>7s} {'target':>7s} {'diff':>7s} {'tol':>4s}  status"]
    for label, ours, target, diff, tol, status in rows:
        out.append(f"{label:28s} {'' if ours is None else ours:>7} {target:>7} {'' if diff is None else diff:>7} {tol:>4}  {status}")
    return "\n".join(out)


def part_type_map(work, info, skin, frame, size="full"):
    """Part type name per pixel of a final frame, from the raw colour + id renders."""
    sk = info["skins"][skin]
    k = info["k"]
    raw = os.path.join(work, "raw", skin, size)
    ids = np.asarray(Image.open(os.path.join(raw, f"id_k{k}", frame + ".png")).convert("RGBA"))
    col = np.asarray(Image.open(os.path.join(raw, f"k{k}", frame + ".png")).convert("RGBA"))
    part, _ = px.downscale_ids(ids, k, "mode", col)
    names = np.array([""] * (max(sk["part_ids"].values()) + 1), dtype=object)
    for n, i in sk["part_ids"].items():
        names[i] = sk["part_type"][n]
    return names[part]


def measure_skin(work, skin="player"):
    with open(os.path.join(work, "raw", "render_info.json")) as f:
        info = json.load(f)
    full = next(s for s in info["sizes"] if s["name"] == "full")
    with open(POSES) as f:
        legs = json.load(f)["targets"]["upright_legs"]
    figs = {}
    for fr in info["skins"][skin]["frames"]:
        n = fr["name"]
        if "#" in n or fr.get("crash"):  # side views and crash frames have no targets
            continue
        a = np.asarray(Image.open(os.path.join(work, "frames", skin, "full", n + ".png")).convert("RGBA"))
        pt = part_type_map(work, info, skin, n)
        body = (a[..., 3] == 255) & ~(a[..., :3] == px.parse_hex_list(info["outline"])[0]).all(2)
        pt = np.where(body, pt, "")
        side = -1 if n.startswith("lean_L") else 1
        figs[n] = frame_figures(a, pt, full["anchor_px"], side, fr["pose"]["roll_deg"] == 0, legs)
    return figs


def main():
    ap = argparse.ArgumentParser(description="proportion gate for the rider frames")
    ap.add_argument("--work", default=None, help="render_riders work dir (default: its default)")
    ap.add_argument("--skin", default="player")
    args = ap.parse_args()
    if args.work is None:
        import render_riders
        args.work = render_riders.WORK_DEFAULT
    with open(POSES) as f:
        poses = json.load(f)
    with open(CONFIG) as f:
        waivers = json.load(f)["gate_waivers"]["value"]
    rows, failed = gate(measure_skin(args.work, args.skin), poses, waivers)
    print(format_table(rows))
    print(f"{len(rows)} figures, {len(failed)} outside tolerance" + (f": {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Rebuild every scenery asset, then run the checks. Exit code 1 if any check fails.

    python3 tools/scenery/build_all.py

Writes assets/sprites/roadside/<theme>/<object>.png (+ _contact.png), assets/sprites/roadside/common/*.png,
assets/backgrounds/<theme>_far.png / _near.png / _preview.png, assets/sheets/roadside.png + .json.
"""
import json
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lib import MAX_SIDE, OUTLINE, PALETTE_HEXES, ROAD, ROOT, THEMES, Sprite, bands, rgb, sprite_problems
import backgrounds
import objects as O

PPM_MAX = ROAD["camera"]["ppm"]           # never finer than the rider sprites (pixels per metre at the player)
GANTRY_PPM = math.floor(MAX_SIDE / O.GANTRY_W * 2) / 2   # 8.5: widest that keeps the gantry <= 160 px
MIRRORED = {"chevron_board", "wood_fence_sign"}         # arrow signs also get a left-pointing "_l" copy
SPR = ROOT / "assets/sprites/roadside"
BG = ROOT / "assets/backgrounds"
SHEETS = ROOT / "assets/sheets"
HORIZON_ROW = 126                          # screen row of the layers' bottom row (scenery brief)
problems = []
# every pixel colour must be a palette colour or one of its art-direction shading bands
ALLOWED = {rgb(h) for h in PALETTE_HEXES} | {c for h in PALETTE_HEXES for c in bands(h)}


def foreign_colours(a):
    cols = {tuple(c) for c in np.unique(a[a[..., 3] == 255][:, :3], axis=0)}
    return sorted("#%02x%02x%02x" % c for c in cols - ALLOWED)


def object_ppm(w_m, h_m):
    """Largest ppm <= the rider ppm that keeps both sides <= 160 px, lowered so the width is an odd pixel count
    (then the anchor column is the true centre line and the art stays symmetric)."""
    ppm = min(PPM_MAX, MAX_SIDE / max(w_m, h_m))
    if round(w_m * ppm) % 2 == 0:
        ppm = (round(w_m * ppm) - 1) / w_m
    return round(ppm, 3)


def build_sprites():
    """Returns {key: (img, ax, ay, ppm, w_m, h_m, label)}."""
    out = {}
    for th, t in THEMES.items():
        spec = {o["id"]: o for o in t["objects"]}
        missing = set(spec) ^ set(O.OBJECTS[th])
        if missing:
            problems.append(f"{th}: objects in palette.json and objects.py differ: {sorted(missing)}")
        for oid, fn in O.OBJECTS[th].items():
            o = spec[oid]
            ppm = object_ppm(o["w_m"], o["h_m"])
            s = Sprite(o["w_m"], o["h_m"], ppm)
            fn(s, t)
            img, ax, ay = s.finish()
            out[f"{th}/{oid}"] = (img, ax, ay, ppm, o["w_m"], o["h_m"], o["name"])
            if oid in MIRRORED:
                m = img.transpose(Image.FLIP_LEFT_RIGHT)
                out[f"{th}/{oid}_l"] = (m, m.width - 1 - ax, ay, ppm, o["w_m"], o["h_m"], o["name"] + ", pointing left")
        for gid, (word, lamps, h_m) in O.COMMON.items():   # themed gantry: theme accent stripes + sponsor banners
            s = Sprite(O.GANTRY_W, h_m, GANTRY_PPM)
            O.gantry(s, th, word, lamps)
            img, ax, ay = s.finish()
            out[f"{th}/{gid}"] = (img, ax, ay, GANTRY_PPM, O.GANTRY_W, s.h_m, f"{word} gantry, {t['name']}")
    for gid, (word, lamps, h_m) in O.COMMON.items():
        s = Sprite(O.GANTRY_W, h_m, GANTRY_PPM)
        O.gantry(s, None, word, lamps)
        img, ax, ay = s.finish()
        out[f"common/{gid}"] = (img, ax, ay, GANTRY_PPM, O.GANTRY_W, s.h_m, f"{word} gantry (theme-neutral)")
    return out


def check_gantry_opening(img, ax, ppm, key):
    """The clear opening (>= 11.5 m wide, >= 4.5 m high, centred) must be fully transparent."""
    a = np.asarray(img)[..., 3]
    half = 11.5 / 2 * ppm
    x0, x1 = math.floor(ax + 0.5 - half), math.ceil(ax + 0.5 + half)
    y0 = img.height - 1 - math.ceil(4.5 * ppm)
    box = a[y0:img.height - 1, x0:x1]
    if box.any():
        problems.append(f"{key}: opening 11.5 x 4.5 m not clear ({int((box > 0).sum())} opaque px)")
    return x1 - x0, img.height - 1 - y0


def label_font():
    return ImageFont.load_default()


def contact_sheet(items, bg, path, scale=2):
    """Labelled sheet at `scale`x: each sprite on a cell with its name and size."""
    font = label_font()
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    cells = []
    for key, (img, ax, ay, ppm, w_m, h_m, name) in items:
        big = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        lines = [key.split("/")[1], f"{w_m:g} x {h_m:g} m", f"{img.width}x{img.height} px @ {ppm:g} px/m"]
        tw = max(d0.textlength(s, font=font) for s in lines) + 8
        cells.append((big, lines, max(big.width + 8, tw)))
    W, x, y, rowh, pos = 1400, 8, 8, 0, []
    for big, lines, cw in cells:
        ch = big.height + 44
        if x + cw > W:
            x, y, rowh = 8, y + rowh + 8, 0
        pos.append((x, y, ch))
        x += cw + 8
        rowh = max(rowh, ch)
    sheet = Image.new("RGB", (W, y + rowh + 8), bg)
    d = ImageDraw.Draw(sheet)
    rowtops = {}
    for (x, y, ch) in pos:
        rowtops[y] = max(rowtops.get(y, 0), ch)
    for (big, lines, cw), (x, y, ch) in zip(cells, pos):
        base = y + rowtops[y] - 44
        sheet.paste(big, (x, base - big.height), big)
        for i, s in enumerate(lines):
            d.text((x, base + 4 + 12 * i), s, fill=(20, 18, 28), font=font)
    sheet.save(path)


def pack(frames, width=1024):
    """Shelf packer, tallest first, 1 px gap. Returns {key: (x, y)}, sheet height."""
    order = sorted(frames, key=lambda k: (-frames[k].height, k))
    x = y = shelf = 0
    pos = {}
    for k in order:
        im = frames[k]
        if x + im.width > width:
            x, y, shelf = 0, y + shelf + 1, 0
        pos[k] = (x, y)
        x += im.width + 1
        shelf = max(shelf, im.height)
    return pos, y + shelf


def sky_bands(stops, rows=HORIZON_ROW, n=10):
    """Flat horizontal bands from the theme's colour stops (art direction 7: 8-12 hard bands, linear)."""
    c = [np.array(rgb(h), float) for h in stops]
    img = np.zeros((rows, 320, 3), np.uint8)
    for b in range(n):
        f = (b + 0.5) / n * (len(c) - 1)
        i = min(int(f), len(c) - 2)
        col = c[i] + (c[i + 1] - c[i]) * (f - i)
        img[b * rows // n:(b + 1) * rows // n] = np.round(col)
    return img


def preview(layers):
    """Per theme: sky + far + near at 320 px wide, twice side by side (scroll 0 and a window across the seam), 2x."""
    rows = []
    for th, (far, near) in layers.items():
        t = THEMES[th]
        panels = []
        for x0 in (0, 480):                         # 480..799 wraps through the seam at 640
            base = np.zeros((HORIZON_ROW + 20, 320, 4), np.uint8)
            base[:HORIZON_ROW, :, :3] = sky_bands(t["sky"])
            base[HORIZON_ROW:, :, :3] = rgb(t["ground_light"])
            base[..., 3] = 255
            img = Image.fromarray(base, "RGBA")
            for lay in (far, near):
                cols = np.take(lay, np.arange(x0, x0 + 320) % 640, axis=1)
                im = Image.fromarray(np.ascontiguousarray(cols), "RGBA")
                img.alpha_composite(im, (0, HORIZON_ROW + 1 - im.height))
            panels.append(img)
        row = Image.new("RGBA", (644, HORIZON_ROW + 20), (20, 18, 28, 255))
        row.paste(panels[0], (0, 0))
        row.paste(panels[1], (324, 0))
        rows.append(row)
    out = Image.new("RGBA", (644, sum(r.height + 4 for r in rows)), (20, 18, 28, 255))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + 4
    return out.resize((out.width * 2, out.height * 2), Image.NEAREST)


def check_layer(a, name, hmax):
    info = {}
    if a.shape[1] != 640:
        problems.append(f"{name}: width {a.shape[1]} != 640")
    if a.shape[0] > hmax:
        problems.append(f"{name}: height {a.shape[0]} > {hmax}")
    if not set(np.unique(a[..., 3]).tolist()) <= {0, 255}:
        problems.append(f"{name}: alpha not binary")
    # seam: colour step between the last and first column (wrapped) vs. steps between neighbouring columns
    f = a.astype(int)
    def step(c0, c1):
        """(largest RGB step over the rows, mean RGB step per row with transparent = black, alpha flips)."""
        both = (c0[:, 3] == 255) & (c1[:, 3] == 255)
        d = np.sqrt(((c0[:, :3] - c1[:, :3]) ** 2).sum(1))
        p0, p1 = c0[:, :3] * (c0[:, 3:] > 0), c1[:, :3] * (c1[:, 3:] > 0)
        mean = float(np.sqrt(((p0 - p1) ** 2).sum(1)).mean())
        return (float(d[both].max()) if both.any() else 0.0), mean, int((c0[:, 3] != c1[:, 3]).sum())
    seam = step(f[:, -1], f[:, 0])                      # column 639 next to column 0 after wrapping
    inner = np.array([step(f[:, i], f[:, i + 1]) for i in range(639)])
    p99 = float(np.percentile(inner[:, 1], 99))
    info.update(seam_max_rgb_step=round(seam[0], 1), seam_mean_step=round(seam[1], 1), seam_alpha_flips=seam[2],
                inner_max_rgb_step=round(float(inner[:, 0].max()), 1),
                inner_mean_step_p50=round(float(np.percentile(inner[:, 1], 50)), 1), inner_mean_step_p99=round(p99, 1),
                h=a.shape[0], bottom_row_opaque=int((a[-1, :, 3] == 255).sum()))
    if seam[1] > p99:
        problems.append(f"{name}: seam mean step {seam[1]:.1f} above the 99th percentile of inner column steps ({p99:.1f})")
    return info


def main():
    sprites = build_sprites()
    report = {"sprites": {}, "backgrounds": {}, "atlas": {}}
    # ---- write sprites + checks
    for key, (img, ax, ay, ppm, w_m, h_m, name) in sprites.items():
        folder, oid = key.split("/")
        (SPR / folder).mkdir(parents=True, exist_ok=True)
        img.save(SPR / folder / f"{oid}.png")
        p = sprite_problems(img, w_m, h_m, ppm)
        if foreign_colours(np.asarray(img)):
            p.append(f"colours outside the palette rule: {foreign_colours(np.asarray(img))}")
        problems.extend(f"{key}: {x}" for x in p)
        a = np.asarray(img)
        ncol = len(np.unique(a[a[..., 3] == 255][:, :3], axis=0))
        rec = {"px": list(img.size), "ppm": ppm, "w_m": w_m, "h_m": h_m, "colours": ncol,
               "size_err": [round(img.width / (w_m * ppm) - 1, 4), round(img.height / (h_m * ppm) - 1, 4)]}
        if oid in O.COMMON:
            rec["clear_opening_px"] = check_gantry_opening(img, ax, ppm, key)
        report["sprites"][key] = rec
    # ice arch spans the road too: same clear-opening rule
    for key in [k for k in sprites if k.endswith("/ice_arch")]:
        img, ax = sprites[key][0], sprites[key][1]
        report["sprites"][key]["clear_opening_px"] = check_gantry_opening(img, ax, sprites[key][3], key)
    # ---- contact sheets
    for folder in list(THEMES) + ["common"]:
        items = [(k, v) for k, v in sprites.items() if k.startswith(folder + "/")]
        bg = rgb(THEMES[folder]["fog"]) if folder in THEMES else (200, 200, 200)
        if folder == "aurora-pass":
            bg = rgb("#7a8ab0")                     # night fog is too dark to read dark outlines against
        contact_sheet(items, bg, SPR / folder / "_contact.png")
    # ---- atlas
    frames = {k: v[0] for k, v in sprites.items()}
    pos, h = pack(frames)
    sheet = Image.new("RGBA", (1024, h), (0, 0, 0, 0))
    atlas = {"image": "roadside.png", "frames": {}}
    for k in sorted(frames):
        img, ax, ay, ppm = sprites[k][:4]
        x, y = pos[k]
        sheet.paste(img, (x, y))
        atlas["frames"][k] = {"x": x, "y": y, "w": img.width, "h": img.height, "ax": ax, "ay": ay, "ppm": ppm}
    sheet.save(SHEETS / "roadside.png")
    (SHEETS / "roadside.json").write_text(json.dumps(atlas, indent=1) + "\n")
    # atlas checks: inside the sheet, no overlap, pixels identical to the sprite files
    rects = [(k, f["x"], f["y"], f["w"], f["h"]) for k, f in atlas["frames"].items()]
    occ = np.zeros((h, 1024), np.int32)
    for k, x, y, w, hh in rects:
        if x < 0 or y < 0 or x + w > 1024 or y + hh > h:
            problems.append(f"atlas {k}: outside the sheet")
        occ[y:y + hh, x:x + w] += 1
        if not np.array_equal(np.asarray(sheet)[y:y + hh, x:x + w], np.asarray(frames[k])):
            problems.append(f"atlas {k}: pixels differ from the sprite")
    if occ.max() > 1:
        problems.append("atlas: rectangles overlap")
    report["atlas"] = {"sheet": [1024, h], "frames": len(rects), "max_cover": int(occ.max())}
    # ---- backgrounds
    layers = {}
    for th in THEMES:
        far, near = backgrounds.build(th)
        layers[th] = (far, near)
        for a, nm, hmax in ((far, "far", backgrounds.FAR_H), (near, "near", backgrounds.NEAR_H)):
            Image.fromarray(a, "RGBA").save(BG / f"{th}_{nm}.png")
            report["backgrounds"][f"{th}_{nm}"] = check_layer(a, f"{th}_{nm}", hmax)
            if foreign_colours(a):
                problems.append(f"{th}_{nm}: colours outside the palette rule: {foreign_colours(a)}")
    preview(layers).save(BG / "_preview.png")
    # ---- data bundle must not report scenery problems
    r = subprocess.run([sys.executable, str(ROOT / "tools/build_data.py"), "--partial"], capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines()
    scenery_lines = [l for l in lines if any(w in l for w in ("roadside", "scenery", "background"))
                     and ("warning" in l or "error" in l)]
    problems.extend(f"build_data: {l}" for l in scenery_lines)
    report["build_data"] = lines

    print(json.dumps(report, indent=1))
    print(f"{len(sprites)} sprites, atlas {report['atlas']['sheet']}, {len(layers) * 2} background layers")
    for p in problems:
        print("PROBLEM:", p)
    print("checks:", "FAIL" if problems else "all passed")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

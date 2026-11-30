#!/usr/bin/env python3
"""Draws assets/maps/<course id>_map.png (1280x896 = 320x224 at 4x) and assets/maps/_all_maps.png.

Style: design/art-direction.md section 8. The route comes from Track.path (demo/js/track.js) through node, so the map
always matches the data. The route is drawn with 45-degree steps only, no anti-aliasing.
Usage: python3 tools/render_maps.py
"""
import json
import math
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H, SCALE = 320, 224, 4
PANEL, OUTLINE, WHITE = "#1e1a2c", "#14121c", "#f6f2e6"
NODE = """
const fs = require('fs'), T = require('./demo/js/track.js');
const road = JSON.parse(fs.readFileSync('assets/roads/road.json')).road, out = [];
for (const f of fs.readdirSync('assets/maps').sort()) {
  if (!f.endsWith('.json') || f.startsWith('_')) continue;
  const t = JSON.parse(fs.readFileSync('assets/maps/' + f)), { segments, length_m } = T.expand(t, road);
  out.push({ id: t.id, name: t.name, theme: t.theme, order: t.order, length_m, checkpoints: t.checkpoints,
             curve: segments.map((s) => s.curve), path: T.path(segments, road.segment_m) });
}
console.log(JSON.stringify(out));
"""
FONT = ImageFont.load_default()  # shortcut: assets/ui/font8.png does not exist yet; switch to it when the engine ships it


def courses():
    out = subprocess.run(["node", "-e", NODE], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return sorted(json.loads(out), key=lambda c: c["order"])


def snap(points, step=4):
    """Follow the route with king moves (8 directions, `step` px each axis) so the line has 45-degree steps only."""
    cur, out = points[0], [points[0]]
    dirs = [(dx * step, dy * step) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
    for tx, ty in points[1:]:
        d = min(dirs, key=lambda d: math.hypot(cur[0] + d[0] - tx, cur[1] + d[1] - ty))
        cur = (cur[0] + d[0], cur[1] + d[1])
        out.append(cur)
    return out


def pixels(pts):
    """Every pixel on the king-move polyline (each leg is horizontal, vertical or diagonal)."""
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        sx, sy = (x1 - x0) // n if n else 0, (y1 - y0) // n if n else 0
        out += [(x0 + sx * i, y0 + sy * i) for i in range(1, n + 1)]
    return out


def diamond(d, cx, cy, r, fill, outline):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill, outline=outline)


def text(d, xy, s, fill=WHITE):
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # dark edge so labels read on the light terrain fill
        d.text((xy[0] + dx, xy[1] + dy), s, fill=OUTLINE, font=FONT)
    d.text(xy, s, fill=fill, font=FONT)


def render(c, theme):
    img = Image.new("RGB", (W, H), "#0c0a12")
    d = ImageDraw.Draw(img)
    accent, ground, fog = theme["accent"], theme["ground_dark"], theme["fog"]
    d.rectangle([8, 8, W - 9, H - 9], fill=PANEL, outline=accent)  # panel with a 1 px accent border, inset 8 px
    mx0, my0, mx1, my1 = 14, 40, W - 15, H - 28  # terrain window
    d.rectangle([mx0, my0, mx1, my1], fill=ground)

    # fit the route into the window (north up: image y grows downwards)
    xs, ys = [p[0] for p in c["path"]], [p[1] for p in c["path"]]
    pad = 14
    k = min((mx1 - mx0 - 2 * pad) / (max(xs) - min(xs) or 1), (my1 - my0 - 2 * pad) / (max(ys) - min(ys) or 1))
    ox = (mx0 + mx1) / 2 - k * (max(xs) + min(xs)) / 2
    oy = (my0 + my1) / 2 + k * (max(ys) + min(ys)) / 2
    n = len(c["path"]) - 1
    to_px = lambda i: (ox + k * c["path"][i][0], oy - k * c["path"][i][1])
    stride = max(1, round(4 / (k * 0.9194)))  # about one king step per 4 px of route
    idx = list(range(0, n, stride)) + [n]
    line = snap([to_px(i) for i in idx])
    px = pixels([(round(x), round(y)) for x, y in line])
    at = dict(zip(idx, line))  # route index -> snapped position

    for x, y in px:  # terrain hint: a broad corridor in the fog colour under the line
        d.rectangle([x - 16, y - 16, x + 16, y + 16], fill=fog)
    for x, y in px:
        d.rectangle([x - 2, y - 2, x + 2, y + 2], fill=OUTLINE)  # 3 px line + 1 px outline each side
    for x, y in px:
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=WHITE)
    # re-draw the panel edge so the corridor cannot spill over it
    d.rectangle([8, 8, W - 9, my0 - 1], fill=PANEL)
    d.rectangle([8, my1 + 1, W - 9, H - 9], fill=PANEL)
    d.rectangle([8, 8, 13, H - 9], fill=PANEL)
    d.rectangle([W - 14, 8, W - 9, H - 9], fill=PANEL)
    d.rectangle([8, 8, W - 9, H - 9], outline=accent)

    def pos(i):  # snapped position of route index i (nearest drawn point)
        j = min(idx, key=lambda q: abs(q - i))
        return at[j]

    def heading(i):  # direction of travel at route index i, image coordinates
        a, b = pos(max(0, i - stride * 3)), pos(min(n, i + stride * 3))
        return math.atan2(b[1] - a[1], b[0] - a[0])

    # hairpin arrowheads: runs of same-sign curve that turn the heading by 60 degrees or more
    run, turn, sign = 0, 0.0, 0
    for i, cv in enumerate(c["curve"] + [0.0]):
        if cv * sign > 0 or (sign == 0 and cv):
            sign = sign or (1 if cv > 0 else -1)
            turn += cv
            run += 1
            continue
        if abs(turn) >= math.radians(60):
            mid = i - run // 2
            hd = heading(mid)
            nx, ny = (-math.sin(hd), math.cos(hd))  # right-hand normal in image coordinates
            out = -sign * 9  # outside of the bend
            ax, ay = pos(mid)[0] + nx * out, pos(mid)[1] + ny * out
            d.polygon([(ax + math.cos(hd) * 4, ay + math.sin(hd) * 4), (ax - math.cos(hd) * 3 + nx * 3, ay - math.sin(hd) * 3 + ny * 3),
                       (ax - math.cos(hd) * 3 - nx * 3, ay - math.sin(hd) * 3 - ny * 3)], fill=accent, outline=OUTLINE)
        run, turn, sign = 0, 0.0, 0
        if cv:
            sign, turn, run = (1 if cv > 0 else -1), cv, 1

    # markers
    sx, sy = pos(0)
    hd = heading(0)
    for j in range(-3, 4):  # start bar, 7 px across the line, hazard stripes
        for t in range(-1, 2):
            qx, qy = round(sx - math.sin(hd) * j + math.cos(hd) * t), round(sy + math.cos(hd) * j + math.sin(hd) * t)
            d.point((qx, qy), fill=accent if (j + 3) % 2 == 0 else WHITE)
    text(d, (sx + 7, sy - 5), "S")
    for num, ci in enumerate(c["checkpoints"], 1):
        cx, cy = map(round, pos(ci))
        diamond(d, cx, cy, 3, OUTLINE, WHITE)
        text(d, (cx + 7, cy - 5), str(num))
    gx, gy = map(round, pos(n))
    diamond(d, gx, gy, 5, accent, OUTLINE)
    d.rectangle([gx - 1, gy - 1, gx + 1, gy + 1], fill=WHITE)

    # header: name and length from the data; compass top-right; legend bottom-left
    text(d, (14, 13), c["name"].upper())
    text(d, (14, 25), f"{c['length_m'] / 1000:.2f} KM")
    cx, cy = W - 26, 22
    d.polygon([(cx, cy - 8), (cx + 4, cy + 4), (cx, cy + 1), (cx - 4, cy + 4)], fill=accent, outline=WHITE)
    text(d, (cx - 3, cy + 6), "N")
    lx, ly = 16, H - 22
    for j in range(7):
        d.point((lx + j, ly + 3), fill=accent if j % 2 == 0 else WHITE)
        d.point((lx + j, ly + 4), fill=accent if j % 2 == 0 else WHITE)
    text(d, (lx + 10, ly - 1), "START")
    diamond(d, lx + 62, ly + 3, 3, OUTLINE, WHITE)
    text(d, (lx + 69, ly - 1), "GATE")
    diamond(d, lx + 112, ly + 3, 3, accent, OUTLINE)
    d.point((lx + 112, ly + 3), fill=WHITE)
    text(d, (lx + 119, ly - 1), "GOAL")
    return img


def main():
    themes = {t["id"]: t for t in json.load(open(ROOT / "design/palette.json"))["themes"]}
    maps = []
    for c in courses():
        img = render(c, themes[c["theme"]])
        img.resize((W * SCALE, H * SCALE), Image.NEAREST).save(ROOT / f"assets/maps/{c['id']}_map.png")
        maps.append(img)
        print(f"{c['id']}: {c['length_m'] / 1000:.3f} km -> assets/maps/{c['id']}_map.png")
    gap = 8
    sheet = Image.new("RGB", (len(maps) * (W * 2 + gap) - gap, H * 2), "#0c0a12")
    for i, m in enumerate(maps):
        sheet.paste(m.resize((W * 2, H * 2), Image.NEAREST), (i * (W * 2 + gap), 0))
    sheet.save(ROOT / "assets/maps/_all_maps.png")
    print("assets/maps/_all_maps.png", sheet.size)


if __name__ == "__main__":
    main()

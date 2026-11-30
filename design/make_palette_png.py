#!/usr/bin/env python3
"""Draw design/palette.png (swatch sheet) from design/palette.json. Usage: python3 design/make_palette_png.py"""
import json, pathlib
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).parent
p = json.loads((HERE / "palette.json").read_text())
SW, SH, LBL, COLS, PAD = 96, 44, 26, 10, 12

groups = [("global", list(p["global"].items()))]
groups.append((f"player: {p['player']['name']} #{p['player']['number']}",
               [(k, v) for k, v in p["player"].items() if isinstance(v, str) and v.startswith("#")]))
for r in p["rivals"]:
    groups.append((f"{r['id']}: {r['name']} #{r['number']} ({r['style']})",
                   [(k, v) for k, v in r.items() if isinstance(v, str) and v.startswith("#")]))
for t in p["themes"]:
    sw = [(f"sky{i}", c) for i, c in enumerate(t["sky"])] + [(f"far{i}", c) for i, c in enumerate(t["bg_far_colors"])]
    sw += [(f"near{i}", c) for i, c in enumerate(t["bg_near_colors"])]
    sw += [(k, t[k]) for k in ("road_light", "road_dark", "rumble_light", "rumble_dark", "ground_light",
                               "ground_dark", "lane", "fog", "accent")]
    groups.append((f"theme {t['id']}: {t['name']} ({t['time_of_day']})", sw))
groups.append(("hud", list(p["hud"].items())))

font = ImageFont.load_default()
H = PAD * 2 + 30 + sum(18 + -(-len(s) // COLS) * (SH + LBL) + 8 for _, s in groups)
img = Image.new("RGB", (PAD * 2 + COLS * SW, H), "#202024")
d = ImageDraw.Draw(img)
d.text((PAD, PAD), f"{p['title']} - palette (generated from palette.json)", fill="#ffffff", font=font)
y = PAD + 30
for title, sw in groups:
    d.text((PAD, y), title, fill="#ffd43a", font=font)
    y += 18
    for i, (name, hexv) in enumerate(sw):
        x, yy = PAD + (i % COLS) * SW, y + (i // COLS) * (SH + LBL)
        d.rectangle([x + 2, yy, x + SW - 4, yy + SH], fill=hexv, outline="#000000")
        d.text((x + 2, yy + SH + 2), name[:15], fill="#e0e0e0", font=font)
        d.text((x + 2, yy + SH + 13), hexv, fill="#a0a0a0", font=font)
    y += -(-len(sw) // COLS) * (SH + LBL) + 8
img.save(HERE / "palette.png")
print("wrote", HERE / "palette.png", img.size)

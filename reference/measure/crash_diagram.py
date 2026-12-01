#!/usr/bin/env python3
"""Draw diagrams/crash-timeline.png: crash phases against frames (1/60 s ticks from impact).
Boxes, lines and labels only, drawn from the numbers in 08-crash.md (no game pixels).
Usage: python3 -I crash_diagram.py
"""
import os

from PIL import Image, ImageDraw

# (label, [(phase, start, end)]) ; frames after impact; see 08-crash.md section 3 for sources
ROWS = [
    ("A1 thrown, MAME, 231 km/h", [("airborne", 1, 35), ("tumble/slide", 35, 145), ("lying still", 145, 241),
                                   ("pan back", 241, 302)]),
    ("A1 speed readout", [("231 -> 0 km/h", 0, 78)]),
    ("A2 thrown, MAME, 211 km/h", [("airborne", 1, 35), ("tumble", 35, 101), ("lying still", 101, 210),
                                   ("pan back", 210, 269)]),
    ("A2 speed readout", [("211 -> 0", 0, 75)]),
    ("B1 slide, port 30 fps", [("upright", 1, 39), ("fall", 39, 53), ("slide", 53, 119), ("lying still", 119, 163),
                               ("pan back", 163, 225)]),
    ("B1 speed readout", [("292 -> 0", 0, 92)]),
]
RESTART = {0: 302, 2: 269, 4: 225}
SHADE = {"airborne": 200, "tumble/slide": 170, "tumble": 170, "fall": 170, "slide": 170, "upright": 215, "lying still": 235, "pan back": 140}

W, H, L, S = 1100, 60 + 46 * len(ROWS) + 60, 230, 2.6  # S = px per frame
im = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(im)
x = lambda f: L + f * S
d.text((10, 10), "Crash timeline: frames after impact (60 per second). Restart = player back upright (readout 1-2 km/h on that frame).", fill="black")
for f in range(0, 331, 30):
    d.line([(x(f), 40), (x(f), H - 40)], fill=(225, 225, 225))
    d.text((x(f) - 8, H - 34), str(f), fill="black")
d.text((L, H - 18), "frames (60 = 1 s)", fill="black")
for r, (label, phases) in enumerate(ROWS):
    y = 50 + 46 * r
    d.text((10, y + 12), label, fill="black")
    for name, a, b in phases:
        g = SHADE.get(name, 215)
        d.rectangle([x(a), y + 4, x(b), y + 34], fill=(g, g, g), outline="black")
        d.text((x(a) + 3, y + 13), name, fill="black")
    if r in RESTART:
        xr = x(RESTART[r])
        d.line([(xr, y), (xr, y + 38)], fill="black", width=3)
        d.text((xr + 4, y + 13), f"restart +{RESTART[r]}", fill="black")
d.line([(x(0), 40), (x(0), H - 40)], fill="black", width=2)
d.text((x(0) + 3, 40), "impact", fill="black")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "diagrams", "crash-timeline.png")
im.save(out)
print(os.path.realpath(out), im.size)

#!/usr/bin/env python3
"""Draws assets/roads/<theme id>_road_preview.png: a flat straight road, 320x224 at 4x, in each theme's colours.

Uses the camera model of CONTRACT.md section 2 and the road fractions of assets/roads/road.json: row y shows the
ground at depth z = f * cam_h / (y + 0.5 - horizon_y). Usage: python3 tools/render_road_previews.py
"""
import json
import pathlib

import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H, SCALE, SKY_BANDS = 320, 224, 4, 10  # art direction section 7: 8-12 hard sky bands
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.uint8)


def sky_band_colour(stops, t):  # linear interpolation between the stops, t = 0 top .. 1 horizon
    p = t * (len(stops) - 1)
    i = min(int(p), len(stops) - 2)
    return (rgb(stops[i]) * (1 - (p - i)) + rgb(stops[i + 1]) * (p - i)).round().astype(np.uint8)


def render(theme, road, cam):
    img = np.zeros((H, W, 3), dtype=np.uint8)
    hz = cam["horizon_y"]
    top = int(np.ceil(hz))  # first row below the horizon
    edges = np.linspace(0, top, SKY_BANDS + 1).round().astype(int)
    for b in range(SKY_BANDS):
        img[edges[b]:edges[b + 1]] = sky_band_colour(theme["sky"], (b + 0.5) / SKY_BANDS)
    hw = road["half_width_m"]
    width = 2 * hw  # the road incl. rumble; the fractions of road.json are of this width
    rumble = road["rumble_frac"] * width
    edge_in = rumble + road["edge_line_inset_frac"] * width  # edge line starts this far inside the road edge
    edge_w, centre_w = road["edge_line_frac"] * width, road["centre_line_frac"] * width
    max_z = road["draw_segments"] * road["segment_m"]
    xs = (np.arange(W) + 0.5 - W / 2) / cam["f_px"]  # lateral metres per metre of depth
    for y in range(top, H):
        z = cam["f_px"] * cam["cam_h_m"] / (y + 0.5 - hz)
        band = int(z / road["segment_m"] // road["band_segments"]) % 2  # 0 light, 1 dark
        pick = lambda k: rgb(theme[f"{k}_{'light' if band == 0 else 'dark'}"])
        row = np.tile(pick("ground"), (W, 1))
        if z <= max_z:
            a = np.abs(xs * z)  # lateral distance of each pixel column in metres
            row[a < hw] = pick("rumble")
            row[a < hw - rumble] = pick("road")
            e = (a >= hw - edge_in - edge_w) & (a < hw - edge_in)
            row[e] = rgb(theme["lane"])
            if band == 0:  # dashed centre line: on for one colour band, off for the next
                row[a < centre_w / 2] = rgb(theme["lane"])
        img[y] = row
    return Image.fromarray(img)


def main():
    road_json = json.load(open(ROOT / "assets/roads/road.json"))
    for theme in json.load(open(ROOT / "design/palette.json"))["themes"]:
        out = ROOT / f"assets/roads/{theme['id']}_road_preview.png"
        render(theme, road_json["road"], road_json["camera"]).resize((W * SCALE, H * SCALE), Image.NEAREST).save(out)
        print(out.relative_to(ROOT))


if __name__ == "__main__":
    main()

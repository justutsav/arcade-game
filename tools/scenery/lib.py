"""Shared drawing kit for the scenery sprites and backgrounds.

Coordinates: object code works in metres (x from the object's centre line, + right; y up from the ground).
Masks are evaluated on pixel centres, so nothing is anti-aliased. Colours: every base colour must exist in
design/palette.json; shading bands are derived with the art-direction section 2 rule (bands()).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from pixelize import add_outline, check_sprite  # noqa: E402  (shared with the rider toolchain)

PALETTE = json.loads((ROOT / "design/palette.json").read_text())
ROAD = json.loads((ROOT / "assets/roads/road.json").read_text())
THEMES = {t["id"]: t for t in PALETTE["themes"]}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexs(c):
    return "#%02x%02x%02x" % tuple(c)


def _palette_hexes(o, out):
    if isinstance(o, dict):
        for v in o.values():
            _palette_hexes(v, out)
    elif isinstance(o, list):
        for v in o:
            _palette_hexes(v, out)
    elif isinstance(o, str) and len(o) == 7 and o.startswith("#"):
        out.add(o.lower())
    return out


PALETTE_HEXES = _palette_hexes(PALETTE, set())
OUTLINE = rgb(PALETTE["global"]["outline"])
SHADOW = rgb(PALETTE["global"]["shadow"])
BLACK = rgb(PALETTE["global"]["black"])
HILITE = rgb("#fffbe8")  # highlight target of the band rule (art direction section 2)
MAX_SIDE = 160


def mix(a, b, t):
    return tuple(int(x + (y - x) * t + 0.5) for x, y in zip(a, b))


def bands(h):
    """(shadow, mid, highlight) RGB for palette colour h, art-direction section 2 rule."""
    if h.lower() not in PALETTE_HEXES:
        raise ValueError(f"colour {h} is not in design/palette.json")
    c = rgb(h)
    lum = (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255
    if lum > 0.7:
        return mix(c, SHADOW, 0.35), mix(c, SHADOW, 0.12), c
    return mix(c, SHADOW, 0.45), c, mix(c, HILITE, 0.40)


def P(h):
    """A plain palette colour (checked)."""
    if h.lower() not in PALETTE_HEXES:
        raise ValueError(f"colour {h} is not in design/palette.json")
    return rgb(h)


# Key light: high, upper left, slightly in front of the camera (art direction section 2). n = (right, up, to camera).
LIGHT = np.array([-0.45, 0.65, 0.60]) / np.linalg.norm([-0.45, 0.65, 0.60])
T_MID, T_HI = 0.33, 0.66  # toon thresholds on the light term (art direction section 2)


def band_index(nx, ny, nz):
    d = nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]
    return np.where(d < T_MID, 0, np.where(d < T_HI, 1, 2))


# ------------------------------------------------------------------ 5x7 lettering (own design, 45-degree cuts)
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "G": [".####", "#....", "#....", "#..##", "#...#", "#...#", ".####"],
    "I": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", ".#.#.", ".#.#.", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    " ": ["...", "...", "...", "...", "...", "...", "..."],
}


def text_width(text, scale, gap=1):
    return sum((len(GLYPHS[ch][0]) + gap) * scale for ch in text) - gap * scale


# ------------------------------------------------------------------ sprite canvas
class Sprite:
    """Canvas of round(w_m*ppm) x round(h_m*ppm) px. The outline ring is added outside the body by finish(),
    so the body must stay 1 px inside the canvas: use hw (inner half width) and ht (inner height), metres."""

    def __init__(self, w_m, h_m, ppm):
        self.w_m, self.h_m, self.ppm = w_m, h_m, ppm
        self.W, self.H = round(w_m * ppm), round(h_m * ppm)
        self.a = np.zeros((self.H, self.W, 4), np.uint8)
        self.cx = self.W // 2 + 0.5  # centre of the anchor column, so the anchor pixel sits exactly on x = 0
        self.gy = self.H - 1  # ground line = top edge of the bottom (outline) row
        self.hw = (self.W - 2) / 2 / ppm
        self.ht = (self.H - 2) / ppm
        self.py, self.px = np.mgrid[0:self.H, 0:self.W] + 0.5

    # metres -> continuous px
    def X(self, xm):
        return self.cx + xm * self.ppm

    def Y(self, ym):
        return self.gy - ym * self.ppm

    # ---- masks (metres)
    def m_rect(self, x0, y0, x1, y1):
        X0, X1 = sorted((self.X(x0), self.X(x1)))
        Y0, Y1 = sorted((self.Y(y0), self.Y(y1)))
        return (self.px >= X0) & (self.px < X1) & (self.py >= Y0) & (self.py < Y1)

    def m_ell(self, cx, cy, rx, ry):
        return ((self.px - self.X(cx)) / (rx * self.ppm)) ** 2 + ((self.py - self.Y(cy)) / (ry * self.ppm)) ** 2 <= 1

    def m_sq(self, cx, cy, rx, ry, p=4):
        """Superellipse (rounded box) of half sizes rx, ry."""
        return np.abs((self.px - self.X(cx)) / (rx * self.ppm)) ** p + np.abs((self.py - self.Y(cy)) / (ry * self.ppm)) ** p <= 1

    def m_poly(self, pts):
        """Even-odd point-in-polygon on pixel centres."""
        P_ = [(self.X(x), self.Y(y)) for x, y in pts]
        inside = np.zeros(self.px.shape, bool)
        for (x0, y0), (x1, y1) in zip(P_, P_[1:] + P_[:1]):
            cond = (y0 > self.py) != (y1 > self.py)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = x0 + (self.py - y0) * (x1 - x0) / (y1 - y0)
            inside ^= cond & (self.px < xc)
        return inside

    def m_line(self, x0, y0, x1, y1, wpx=1):
        im = Image.new("L", (self.W, self.H))
        ImageDraw.Draw(im).line([(self.X(x0) - .5, self.Y(y0) - .5), (self.X(x1) - .5, self.Y(y1) - .5)],
                                fill=255, width=wpx)
        return np.asarray(im) > 0

    # ---- painting
    def put(self, mask, col):
        # shortcut: anything drawn on the 1-px border is dropped (the outline needs it), so sloppy extents clip silently
        self.a[1:-1, 1:-1][mask[1:-1, 1:-1]] = (*col, 255)

    def rect(self, x0, y0, x1, y1, col):
        self.put(self.m_rect(x0, y0, x1, y1), col)

    def poly(self, pts, col):
        self.put(self.m_poly(pts), col)

    def ell(self, cx, cy, rx, ry, col):
        self.put(self.m_ell(cx, cy, rx, ry), col)

    def line(self, x0, y0, x1, y1, col, wpx=1):
        self.put(self.m_line(x0, y0, x1, y1, wpx), col)

    def shade(self, mask, b, idx):
        """Paint mask with band colours b=(shadow, mid, hi) by band index array idx."""
        for i in range(3):
            self.put(mask & (idx == i), b[i])

    def cyl(self, x0, x1, y0, y1, b, mask=None, bias=0.0):
        """Upright cylinder seen side-on: bands across its width. bias shifts toward lit (+) or shade (-)."""
        m = self.m_rect(x0, y0, x1, y1) if mask is None else mask
        cxp, r = self.X((x0 + x1) / 2), (x1 - x0) / 2 * self.ppm
        u = np.clip((self.px - cxp) / r, -1, 1)
        self.shade(m, b, band_index(u, 0, np.sqrt(1 - u * u) + bias))
        return m

    def ball(self, cx, cy, rx, ry, b, mask=None, bias=0.0):
        """Ellipsoid lit by the key light; mask limits where it paints (default: its own ellipse)."""
        m = self.m_ell(cx, cy, rx, ry) if mask is None else mask
        u = (self.px - self.X(cx)) / (rx * self.ppm)
        v = (self.Y(cy) - self.py) / (ry * self.ppm)
        w = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        self.shade(m, b, band_index(u, v, w + bias))
        return m

    def text(self, x_px, y_px, s, col, scale=1, gap=1):
        """Pixel lettering, top-left at integer px (x_px, y_px)."""
        x = int(x_px)
        for ch in s:
            g = GLYPHS[ch]
            for j, row in enumerate(g):
                for i, c in enumerate(row):
                    if c == "#":
                        self.a[int(y_px) + j * scale:int(y_px) + (j + 1) * scale, x + i * scale:x + (i + 1) * scale] = (*col, 255)
            x += (len(g[0]) + gap) * scale

    def text_c(self, xm, y_px, s, col, scale=1, gap=1):
        """Lettering centred on x metre xm."""
        self.text(round(self.X(xm) - text_width(s, scale, gap) / 2), y_px, s, col, scale, gap)

    def finish(self):
        """Add the outline ring, trim to the opaque box; returns (PIL image, ax, ay): the anchor is the pixel
        on x = 0 in the bottom (ground) row, kept through the trim."""
        out, _ = add_outline(self.a, OUTLINE)
        ys, xs = np.nonzero(out[..., 3])
        out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        img = Image.fromarray(out, "RGBA")
        return img, int(self.cx - xs.min()), int(self.H - 1 - ys.min())


def sprite_problems(img, w_m, h_m, ppm, tol=0.05):
    """Contract checks for one scenery sprite: alpha, colours, outline, size."""
    probs = check_sprite(img, outline=OUTLINE)
    if max(img.size) > MAX_SIDE:
        probs.append(f"{img.size} exceeds {MAX_SIDE} px")
    for got, want, name in ((img.width, w_m * ppm, "width"), (img.height, h_m * ppm, "height")):
        if abs(got / want - 1) > tol:
            probs.append(f"{name} {got} px vs {want:.1f} px wanted ({got / want - 1:+.1%})")
    return probs

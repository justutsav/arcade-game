"""Parallax background layers (CONTRACT.md 3.3): 640 px wide, seamless horizontally, binary alpha, bottom row on the
horizon. Far layer <= 64 px tall, near layer <= 40 px (the HUD covers the top of the screen). Every shape is drawn
three times (x - 640, x, x + 640) or from functions periodic in 640 px, so the wrap has no seam."""
import math
import random

import numpy as np

from lib import THEMES, bands, rgb

W = 640
FAR_H, NEAR_H = 64, 40


class Layer:
    def __init__(self, h):
        self.h = h
        self.a = np.zeros((h, W, 4), np.uint8)
        self.y, self.x = np.mgrid[0:h, 0:W]
        self.up = h - 1 - self.y              # rows above the horizon (bottom row = 0)

    def put(self, mask, col):
        self.a[mask] = (*col, 255)

    def dx(self, x0):
        """Wrapped horizontal distance from x0, in -320..320."""
        return (self.x - x0 + W / 2) % W - W / 2

    def ell(self, cx, cy, rx, ry):
        return (self.dx(cx) / rx) ** 2 + ((self.up - cy) / ry) ** 2 <= 1

    def poly(self, pts):
        """Even-odd fill on pixel centres; pts in (x, up) layer px, drawn wrapped."""
        out = np.zeros(self.x.shape, bool)
        for k in (-W, 0, W):
            ins = np.zeros(self.x.shape, bool)
            P = [(x + k, y) for x, y in pts]
            px, py = self.x + 0.5, self.up + 0.5
            for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
                cond = (y0 > py) != (y1 > py)
                with np.errstate(divide="ignore", invalid="ignore"):
                    xc = x0 + (py - y0) * (x1 - x0) / (y1 - y0)
                ins ^= cond & (px < xc)
            out |= ins
        return out


def periodic(rnd, terms):
    """Profile over x = 0..639 from sines with whole cycles per 640 px (seamless). terms: [(cycles, amp)]."""
    x = np.arange(W)
    return sum(a * np.sin(2 * math.pi * c * x / W + rnd.uniform(0, 2 * math.pi)) for c, a in terms)


def fill_profile(L, top, col):
    """Fill everything below a per-column height profile (layer px above the horizon)."""
    m = L.up <= np.round(top)[None, :]
    L.put(m, col)
    return m


# ------------------------------------------------------------------ coral-causeway
def coral_far(t, rnd):
    L = Layer(FAR_H)
    isl = bands(t["bg_far_colors"][0])
    pale, white = rgb(t["bg_far_colors"][1]), rgb(t["bg_far_colors"][2])
    # flat-bottomed cumulus
    for k in range(9):
        cx, base = k * W / 9 + rnd.uniform(-20, 20), rnd.uniform(22, 44)
        w = rnd.uniform(36, 80)
        for j in range(6):
            bx = cx + rnd.uniform(-w / 2, w / 2)
            r = rnd.uniform(5, 11) * (1 - abs(bx - cx) / w)
            m = L.ell(bx, base, r * 1.5, r * 1.2) & (L.up >= base)
            L.put(m, white)
        L.put(L.ell(cx, base, w * 0.55, 2.5) & (L.up >= base) & (L.up < base + 2), white)
        L.put((L.up == round(base)) & (np.abs(L.dx(cx)) < w * 0.5), pale)              # shaded flat base
    # volcanic islets: cones with blunt tops, lit left slope
    for cx, w, h in ((40, 110, 22), (210, 60, 11), (300, 150, 30), (470, 46, 8), (560, 90, 16)):
        cx += rnd.uniform(-6, 6)
        d = np.abs(L.dx(cx)[0]) / (w / 2)
        prof = h * np.clip(1 - d, 0, 1) ** 1.6                       # concave volcanic flanks
        prof = np.minimum(prof, h * 0.9) + 2 * np.clip(1 - d, 0, 1)   # blunt crater top, low skirt
        m = L.up <= prof[None, :]
        m &= L.up >= 2
        L.put(m, isl[1])
        L.put(m & (L.dx(cx) < -1) & (L.up > 3) & (L.up >= prof[None, :] - 3), isl[2])    # sunlit left ridge line
        L.put(m & (L.dx(cx) > w * 0.08) & (L.up > 2), isl[0])
    # distant water and the pale horizon line
    L.put(L.up <= 1, pale)
    L.put(L.up == 2, white)
    return L


def coral_near(t, rnd):
    L = Layer(NEAR_H)
    water, palm, sand = (bands(c) for c in t["bg_near_colors"])
    L.put(L.up <= 3, water[1])
    L.put((L.up <= 3) & (np.mod(L.x + 3 * L.up, 10) == 0), water[2])
    # stilt huts
    for cx in (60, 250, 430, 590):
        cx += rnd.randint(-8, 8)
        for sx in (-6, -2, 3, 7):
            L.put((L.dx(cx) == sx) & (L.up >= 3) & (L.up <= 9), palm[0])
        L.put((np.abs(L.dx(cx)) <= 8) & (L.up >= 9) & (L.up <= 10), sand[0])
        L.put((np.abs(L.dx(cx)) <= 6) & (L.up >= 11) & (L.up <= 16), sand[0])
        L.put((L.dx(cx) >= -1) & (L.dx(cx) <= 1) & (L.up >= 11) & (L.up <= 14), palm[0])
        roof = L.poly([(cx - 10, 16), (cx, 23), (cx + 10, 16)])
        L.put(roof, sand[1])
        L.put(roof & (L.dx(cx) < 0), sand[2])
    # leaning palms
    for k in range(11):
        bx, h, lean = rnd.uniform(0, W), rnd.uniform(20, 36), rnd.choice((-1, 1)) * rnd.uniform(4, 10)
        for j in range(int(h)):
            f = j / h
            x = bx + lean * f * f
            L.put((np.abs(L.dx(x)) < 1.0) & (L.up == 4 + j), sand[0])
        tx, ty = bx + lean, 4 + h
        for a in (150, 30, 200, -20, 100, 70, 235, -55):
            for r in np.arange(0, 9, 0.5):
                ar = math.radians(a)
                x, y = tx + math.cos(ar) * r, ty + math.sin(ar) * r - 0.04 * r * r
                L.put((np.abs(L.dx(x)) < 1.0) & (np.abs(L.up - y) < 1.0), palm[1] if math.sin(ar) > 0 else palm[0])
    # long low sea wall along the water
    L.put((L.up >= 3) & (L.up <= 5), sand[1])
    L.put(L.up == 6, sand[2])
    L.put((L.up >= 3) & (L.up <= 5) & (np.mod(L.x, 16) == 0), sand[0])
    L.put(L.up == 3, sand[0])
    return L


# ------------------------------------------------------------------ maple-ridge
def maple_far(t, rnd):
    L = Layer(FAR_H)
    back, mid, front = (bands(c) for c in t["bg_far_colors"][::-1])
    for b, base, terms in ((back, 42, [(2, 9), (5, 6), (11, 3)]), (mid, 28, [(3, 7), (7, 4), (13, 2)]),
                           (front, 14, [(4, 5), (9, 3), (19, 1.5)])):
        prof = base + periodic(rnd, terms)
        m = fill_profile(L, prof, b[1])
        slope = np.gradient(prof)
        L.put(m & (slope[None, :] > 0.35) & (L.up > np.round(prof)[None, :] - 2), b[2])   # sunlit left-facing slopes
    return L


def maple_near(t, rnd):
    L = Layer(NEAR_H)
    red, org, brown = (bands(c) for c in t["bg_near_colors"])
    slate = bands("#8a88b0")
    stone = bands("#b4a2b8")
    prof = 22 + periodic(rnd, [(2, 6), (5, 4), (9, 2)])
    hill = fill_profile(L, prof, brown[0])
    # tree crowns packed over the hill in rows, back (high) to front (low): red, some orange, sunlit tops
    for row_y in np.arange(prof.max() + 2, 1, -3.5):
        x = rnd.uniform(0, 6)
        while x < W:
            top = prof[int(x) % W]
            if row_y <= top + 1:
                r = rnd.uniform(4.0, 6.0)
                y = row_y + rnd.uniform(-1, 1)
                m = L.ell(x, y, r, r * 0.8)
                b = org if rnd.random() < 0.25 else red
                L.put(m, b[0])
                L.put(m & L.ell(x - 1.0, y + 1.0, r * 0.85, r * 0.7), b[1])
                if row_y > 6:
                    L.put(m & L.ell(x - 2.0, y + 2.2, r * 0.35, r * 0.25), b[2])
            x += rnd.uniform(5.0, 7.5)
    # timber barns in clearings
    for cx in (140, 400, 560):
        cx += rnd.randint(-10, 10)
        base = 3
        L.put((np.abs(L.dx(cx)) <= 7) & (L.up >= base) & (L.up <= base + 7), brown[1])
        L.put((np.abs(L.dx(cx) + 1) <= 2) & (L.up >= base) & (L.up <= base + 4), brown[0])
        roof = L.poly([(cx - 9, base + 7), (cx - 5, base + 12), (cx + 5, base + 12), (cx + 9, base + 7)])
        L.put(roof, slate[0])
        L.put(roof & (L.up >= base + 11), slate[1])
    # dry stone wall along the foot
    L.put(L.up <= 2, stone[1])
    L.put((L.up <= 2) & (np.mod(L.x + 2 * L.up, 5) == 0), stone[0])
    L.put(L.up == 2, stone[2])
    return L


# ------------------------------------------------------------------ aurora-pass
def aurora_far(t, rnd):
    L = Layer(FAR_H)
    snow, rock = bands(t["bg_far_colors"][0]), bands(t["bg_far_colors"][1])
    green, violet = bands(t["bg_far_colors"][2]), bands(t["bg_far_colors"][3])
    # aurora curtains: smooth bright lower edge, vertical rays with a ragged top, darker striations, violet tips
    for b, base, amp, cyc, thick in ((green, 36, 9, 2, 9), (green, 24, 4, 3, 5), (violet, 52, 4, 3, 4)):
        edge = np.round(base + periodic(rnd, [(cyc, amp), (cyc * 2 + 1, amp * 0.3)]))
        jitter = np.array([rnd.choice((0, 0, 1, 2, 3)) for _ in range(W)])
        ray = np.round(thick * (0.7 + 0.3 * np.sin(np.linspace(0, 2 * math.pi * 5, W, endpoint=False) + rnd.uniform(0, 6)))) + jitter
        stri = periodic(rnd, [(53, 1.0), (89, 0.7)]) > 0.6
        e, r = edge[None, :], ray[None, :]
        body = (L.up >= e) & (L.up < e + r)
        L.put(body, b[1])
        L.put(body & stri[None, :] & (L.up >= e + 2), b[0])
        L.put(body & (L.up >= e + r - 2), violet[1] if b is green else violet[2])
        L.put(L.up == e, b[2])
    # snow-capped peaks
    for base, terms in ((30, [(3, 10), (7, 6), (17, 2)]), (18, [(5, 7), (11, 4), (23, 1.5)])):
        prof = base + periodic(rnd, terms)
        prof = prof - 0.5 * np.abs(periodic(rnd, [(29, 3)]))
        m = fill_profile(L, prof, rock[1])
        slope = np.gradient(prof)
        L.put(m & (slope[None, :] < -0.2), rock[0])                                  # shaded right-facing slopes
        cap = m & (L.up > np.round(prof)[None, :] - 4 - 0.25 * (prof[None, :] - base))
        L.put(cap, snow[1])
        L.put(cap & (slope[None, :] > 0.0), snow[2])
    return L


def aurora_near(t, rnd):
    L = Layer(NEAR_H)
    dark, green, glow = (bands(c) for c in t["bg_near_colors"])
    steel = bands("#7a8ab0")
    prof = 14 + periodic(rnd, [(2, 6), (5, 3)])
    # pine tips along the ridge line
    tips = np.zeros(W)
    x = 0.0
    while x < W:
        h, w = rnd.uniform(4, 10), rnd.uniform(2.5, 4)
        d = np.abs((np.arange(W) - x + W / 2) % W - W / 2)
        tips = np.maximum(tips, h * np.clip(1 - d / w, 0, 1))
        x += rnd.uniform(2.5, 5)
    ridge = fill_profile(L, prof + tips, dark[1])
    L.put(ridge & (L.up <= np.round(prof - 3)[None, :]), green[0])
    # ski-lift line: pylons and a sagging cable crossing the ridge, a few chairs
    pyl = [(70, 0), (190, 0), (310, 0), (430, 0), (550, 0)]
    heights = [prof[x] + 12 for x, _ in pyl]
    for (x, _), h in zip(pyl, heights):
        L.put((L.dx(x) == 0) & (L.up >= prof[x] - 2) & (L.up <= h), steel[2])
        L.put((np.abs(L.dx(x)) <= 2) & (L.up == round(h)), steel[2])
    for i in range(len(pyl)):
        x0, h0 = pyl[i][0], heights[i]
        x1, h1 = pyl[(i + 1) % len(pyl)][0] + (W if i == len(pyl) - 1 else 0), heights[(i + 1) % len(pyl)]
        for xx in range(int(x0), int(x1) + 1):
            f = (xx - x0) / (x1 - x0)
            y = h0 + (h1 - h0) * f - 4 * math.sin(math.pi * f)
            L.put((L.x == xx % W) & (L.up == round(y)), steel[2])
            if (xx - x0) % 30 == 15:
                L.put((np.abs(L.dx(xx % W)) <= 1) & (L.up >= round(y) - 3) & (L.up <= round(y) - 2), steel[1])
    # chalets with lit windows in the trees
    for cx in (120, 260, 380, 505, 610):
        cx += rnd.randint(-6, 6)
        base = rnd.randint(2, 6)
        L.put((np.abs(L.dx(cx)) <= 5) & (L.up >= base) & (L.up <= base + 4), dark[0])
        L.put(L.poly([(cx - 7, base + 4), (cx, base + 9), (cx + 7, base + 4)]), bands("#c6d2e8")[1])  # snowy roof
        for wx in (-3, 2):
            L.put((L.dx(cx) >= wx) & (L.dx(cx) <= wx + 1) & (L.up >= base + 1) & (L.up <= base + 2), glow[1])
    return L


LAYERS = {"coral-causeway": (coral_far, coral_near), "maple-ridge": (maple_far, maple_near),
          "aurora-pass": (aurora_far, aurora_near)}


def build(theme_id, seed=1):
    t = THEMES[theme_id]
    far, near = LAYERS[theme_id]
    return far(t, random.Random(seed)).a, near(t, random.Random(seed + 1)).a

"""Roadside objects, one function per object (palette.json ids). Each takes a Sprite already sized to the
object's w_m x h_m at its ppm and paints the body; build_all.py adds the outline and checks.
Drawn front-on as seen from the chase camera; key light from the upper left (art direction section 2)."""
import math
import random

import numpy as np

from lib import PALETTE, ROAD, THEMES, P, band_index, bands, rgb

G = PALETTE["global"]
WHITE, SHADOW, BLACK, OUT = rgb(G["white"]), rgb(G["shadow"]), rgb(G["black"]), rgb(G["outline"])
METAL = bands("#9aa4b0")
WOOD = bands("#5e3424")        # dark timber (maple near-layer colour)
WOOD_L = bands("#c9a86a")      # light timber / weathered wood
CREAM = bands("#f6f2e6")


def post(s, x, w, y0, y1, b, bias=0.0):
    return s.cyl(x - w / 2, x + w / 2, y0, y1, b, bias=bias)


# ============================================================== coral-causeway
def beacon_bollard(s, t):
    acc = bands(t["accent"])
    hw = s.hw
    post(s, 0, hw * 1.5, 0.06, s.ht - 0.25, CREAM)                     # white post
    s.rect(-hw * 0.75, 0.62, hw * 0.75, 0.72, rgb("#2f86d6"))         # blue reflective band (rumble blue)
    s.rect(-hw, 0, hw, 0.12, SHADOW)                                  # dark foot ring
    s.rect(-hw, 0.10, hw, 0.13, METAL[0])
    s.ball(0, s.ht - 0.18, hw * 0.92, 0.17, acc)                      # coral glass cap
    s.rect(-hw * 0.9, s.ht - 0.24, hw * 0.9, s.ht - 0.20, METAL[1])   # cap rim
    s.rect(-hw * 0.4, s.ht - 0.12, -hw * 0.1, s.ht - 0.07, acc[2])                 # glint


def chevron_board(s, t, left=False):
    acc = bands(t["accent"])
    hw = s.hw
    for x in (-hw * 0.62, hw * 0.62):
        post(s, x, 0.09, 0, 0.62, METAL)
    y0, y1 = 0.55, s.ht
    s.rect(-hw, y0, hw, y1, BLACK)                                     # board edge (reads as a frame)
    s.rect(-hw + 0.05, y0 + 0.05, hw - 0.05, y1 - 0.05, acc[1])
    s.rect(-hw + 0.05, y1 - 0.09, hw - 0.05, y1 - 0.05, acc[2])        # lit top lip
    s.rect(-hw + 0.05, y0 + 0.05, hw - 0.05, y0 + 0.09, acc[0])        # shaded bottom lip
    # three white chevrons pointing right (mirrored for the _l variant by the caller)
    cy, hh, th = (y0 + y1) / 2, (y1 - y0) / 2 - 0.16, 0.20
    for k in range(3):
        x0 = -0.72 + k * 0.52
        pts = [(x0, cy + hh), (x0 + th, cy + hh), (x0 + th + 0.34, cy), (x0 + th, cy - hh), (x0, cy - hh), (x0 + 0.34, cy)]
        s.poly(pts, WHITE)


def nav_buoy(s, t):
    red, w = bands("#d8242e"), CREAM
    hw = s.hw
    water = bands(t["ground_dark"])
    # hull: wide flattened drum sitting in the water
    hull = s.m_ell(0, 0.30, hw, 0.32) & (s.py <= s.Y(0.0))
    s.ball(0, 0.30, hw, 0.32, red, mask=hull)
    s.rect(-hw * 0.95, 0.30, hw * 0.95, 0.36, red[0])                # deck edge line
    # pillar: tapered, vertical red/white stripes, shaded as a cylinder
    y0, y1 = 0.36, 1.95
    pil = s.m_poly([(-0.34, y0), (0.34, y0), (0.2, y1), (-0.2, y1)])
    cxp = s.X(0)
    halfw = (0.34 - (0.14 * (s.Y(y0) - s.py) / (s.Y(y0) - s.Y(y1)))) * s.ppm
    u = np.clip((s.px - cxp) / np.maximum(halfw, 1e-3), -1, 1)
    idx = band_index(u, 0, np.sqrt(1 - u * u))
    stripe = (np.floor((u + 1) * 2.5).astype(int) % 2 == 0)
    for i in range(3):
        s.put(pil & stripe & (idx == i), red[i])
        s.put(pil & ~stripe & (idx == i), w[i])
    s.rect(-0.24, y1 - 0.02, 0.24, y1 + 0.06, METAL[0])              # cap plate
    post(s, 0, 0.06, y1 + 0.06, 2.12, METAL)                          # topmark mast
    s.ball(0, s.ht - 0.17, 0.17, 0.17, red)                           # red ball topmark
    # water lapping at the waterline
    s.rect(-hw, 0, hw, 0.07, water[1])
    s.rect(-hw * 0.6, 0.07, -hw * 0.2, 0.1, water[2])


def flag_pole(s, t):
    acc = bands(t["accent"])
    x = -s.hw + 0.07
    post(s, x, 0.1, 0, s.ht - 0.08, METAL)
    s.ball(x, s.ht - 0.06, 0.07, 0.06, METAL)                         # finial
    s.rect(x - 0.12, 0, x + 0.12, 0.12, METAL[0])                     # foot plate
    # swallow-tail pennant flying right, slight wave
    top, bot, tip = s.ht - 0.18, s.ht - 1.55, s.hw
    mid = (top + bot) / 2
    pts = [(x + 0.05, top), (tip * 0.2, top - 0.05), (tip, top - 0.18), (tip * 0.55, mid + 0.02),
           (tip, bot + 0.18), (tip * 0.2, bot + 0.05), (x + 0.05, bot)]
    m = s.m_poly(pts)
    s.put(m, acc[1])
    s.put(m & (s.py < s.Y(top - 0.22)), acc[2])                       # lit upper hem
    s.put(m & (s.py > s.Y(bot + 0.30)), acc[0])                       # shaded lower hem
    s.put(m & (s.px > s.X(tip * 0.2)) & (s.px < s.X(tip * 0.2) + 1.2) & (s.py > s.Y(mid + 0.3)), acc[0])  # fold
    s.rect(x + 0.05, top, x + 0.14, bot, WHITE)                       # white hoist strip


# ============================================================== maple-ridge
def stone_wall(s, t, seed=7):
    rnd = random.Random(seed)
    stones = [bands("#9aa4b0"), bands("#b4a2b8")]
    grass = bands(t["ground_dark"])
    hw, ht = s.hw, s.ht
    cap_h = 0.26
    body = s.m_poly([(-hw, 0), (hw, 0), (hw - 0.06, ht - cap_h), (-hw + 0.06, ht - cap_h)])
    s.put(body, BLACK)  # joints between stones

    def stone(cx, cy, rx, ry, b, clip):
        m = s.m_sq(cx, cy, rx, ry, 3) & clip
        s.put(m, b[1])
        s.put(m & ~s.m_sq(cx + 0.04, cy - 0.04, rx, ry, 3), b[2])       # lit upper-left rim
        s.put(m & ~s.m_sq(cx - 0.035, cy + 0.035, rx, ry, 3), b[0])     # shaded lower-right rim

    # irregular courses: big stones low, smaller higher
    y = 0.0
    while y < ht - cap_h - 0.05:
        h = rnd.uniform(0.2, 0.3) * (1.1 - 0.4 * y / ht)
        x = -hw - rnd.uniform(0.0, 0.25)
        while x < hw:
            w = rnd.uniform(0.28, 0.6)
            hh = h * rnd.uniform(0.85, 1.05)
            stone(x + w / 2, y + hh / 2, w / 2 - 0.02, hh / 2 - 0.015, stones[rnd.random() < 0.35], body)
            x += w
        y += h
    # coping: upright slabs with rounded tops make the ragged skyline
    x = -hw + 0.06
    while x < hw - 0.1:
        w = rnd.uniform(0.12, 0.19)
        h = cap_h + rnd.uniform(-0.04, 0.0)
        clip = s.m_rect(-hw, ht - cap_h - 0.04, hw, ht)
        stone(x + w / 2, ht - cap_h + h / 2 - 0.02, w / 2 - 0.015, h / 2 + 0.02, stones[rnd.random() < 0.5], clip)
        x += w
    # grass tufts at the foot
    for k in range(20):
        x = -hw + (k + rnd.random()) * (2 * hw / 20)
        s.poly([(x - 0.1, 0), (x - 0.02, rnd.uniform(0.12, 0.22)), (x + 0.1, 0)], grass[1] if k % 3 else grass[2])


def hay_bale(s, t):
    straw = bands("#f8d890")
    straw2 = bands("#e4a468")
    hw, ht = s.hw, s.ht
    r = ht / 2
    fx = -hw + r * 0.92                       # centre of the round face (face is a slightly narrow ellipse)
    # drum side visible to the right, in shade
    side = s.m_rect(fx, 0, hw - 0.12, ht) & ~s.m_ell(fx, r, r * 0.92, r)
    side |= s.m_ell(hw - 0.12 - 0.0, r, 0.12, r)
    side &= s.m_rect(fx, 0, hw, ht)
    s.cyl(fx, hw, 0, ht, straw2, mask=side, bias=-0.4)
    face = s.m_ell(fx, r, r * 0.92, r)
    s.ball(fx, r, r * 0.92, r, straw, mask=face, bias=0.1)
    # spiral wrap rings on the face
    for k, rr in enumerate((0.78, 0.55, 0.32)):
        ring = s.m_ell(fx, r, r * 0.92 * rr, r * rr) & ~s.m_ell(fx, r, r * 0.92 * rr - 1 / s.ppm, r * rr - 1 / s.ppm)
        s.put(ring & (s.px > s.X(fx - 0.25 * k)), straw2[0])
    s.put(s.m_ell(fx, r, 0.06, 0.06), straw2[0])
    # straw wisps on the drum top
    for x in np.arange(fx + 0.12, hw - 0.1, 0.16):
        s.put(s.m_rect(x, ht - 0.08, x + 0.04, ht - 0.03), straw[2])


def wood_fence_sign(s, t, left=False):
    acc = bands(t["accent"])
    cream = bands(t["lane"])
    hw, ht = s.hw, s.ht
    for x in (-hw * 0.6, hw * 0.6):
        post(s, x, 0.14, 0, 0.75, WOOD)
    y0, y1 = 0.6, ht
    # three horizontal planks
    ph = (y1 - y0) / 3
    for k in range(3):
        b = WOOD_L
        m = s.m_rect(-hw + 0.02 * k, y0 + k * ph + 0.03, hw - 0.02 * (2 - k), y0 + (k + 1) * ph)
        s.put(m, b[1])
        s.put(m & (s.py < s.Y(y0 + (k + 1) * ph) + 1.2), b[2])
        s.put(m & (s.py > s.Y(y0 + k * ph + 0.03) - 1.2), b[0])
        for xn in (-hw * 0.6, hw * 0.6):                       # nail heads
            s.put(s.m_rect(xn - 0.03, y0 + (k + 0.45) * ph, xn + 0.03, y0 + (k + 0.6) * ph), WOOD[0])
    # big painted arrow pointing right: cream with red border
    cy = (y0 + y1) / 2
    hh = (y1 - y0) / 2 - 0.08
    arrow = [(-0.78, cy + 0.17), (0.2, cy + 0.17), (0.2, cy + hh), (0.82, cy), (0.2, cy - hh),
             (0.2, cy - 0.17), (-0.78, cy - 0.17)]
    s.poly(arrow, acc[1])
    inner = [(-0.72, cy + 0.11), (0.26, cy + 0.11), (0.26, cy + hh - 0.14), (0.71, cy), (0.26, cy - hh + 0.14),
             (0.26, cy - 0.11), (-0.72, cy - 0.11)]
    s.poly(inner, cream[2])


# ============================================================== aurora-pass
def snow_pole(s, t):
    org, blk = bands("#ff6a1a"), bands("#24202e")
    snow = bands(t["ground_light"])
    hw, ht = s.hw, s.ht
    pole = post(s, 0, hw * 1.3, 0.1, ht - 0.05, org)
    # black bands on the upper half
    y = ht - 0.2
    while y > ht * 0.45:
        m = pole & s.m_rect(-hw, y - 0.17, hw, y)
        s.cyl(-hw * 0.65, hw * 0.65, y - 0.17, y, blk, mask=m)
        y -= 0.34
    s.rect(-hw * 0.65, ht - 0.12, hw * 0.65, ht - 0.05, rgb("#ff2a3c"))  # red reflector on the tip
    s.ball(0, ht - 0.04, hw * 0.6, 0.04, blk)
    # small snow drift around the foot
    s.ball(0, 0.0, hw, 0.14, snow, mask=s.m_ell(0, 0, hw, 0.14) & (s.py < s.Y(0)), bias=0.5)


def snow_bank(s, t, seed=3):
    rnd = random.Random(seed)
    snow = bands(t["ground_light"])
    grit = bands("#7a8ab0")
    hw, ht = s.hw, s.ht
    # mound profile: sum of a few lumps, ends rounded down to the ground
    xs = (s.px[0] - s.cx) / s.ppm
    prof = np.zeros_like(xs)
    for _ in range(9):
        c, w, h = rnd.uniform(-hw + 0.6, hw - 0.6), rnd.uniform(0.6, 1.4), rnd.uniform(0.6, 1.0)
        prof = np.maximum(prof, h * ht * np.sqrt(np.clip(1 - ((xs - c) / w) ** 2, 0, 1)))
    prof = np.minimum(prof, ht * np.sqrt(np.clip(1 - (xs / hw) ** 8, 0, 1)))
    prof = np.maximum(prof, 0.55 * ht * np.sqrt(np.clip(1 - (xs / (hw - 0.05)) ** 6, 0, 1)))
    prof *= ht / prof.max()                                                    # crest reaches the full height
    top = s.Y(prof)[None, :]
    m = (s.py >= top) & (s.py < s.Y(0))
    v = np.clip((s.Y(0) - s.py) / np.maximum(s.Y(0) - top, 1e-3), 0, 1)       # 0 at foot, 1 at crest
    slope = np.gradient(prof)[None, :] * s.ppm * 0.6                          # left-facing slopes catch light
    s.shade(m, snow, band_index(np.clip(slope, -0.9, 0.9), v, np.sqrt(np.clip(1 - v * v, 0.05, 1))))
    # plowed chunks and grit along the foot
    x = -hw + 0.35
    while x < hw - 0.3:
        r = rnd.uniform(0.15, 0.26)
        c = s.m_ell(x, r * 0.6, r * 1.3, r) & m
        s.ball(x, r * 0.6, r * 1.3, r, snow, mask=c, bias=-0.15)
        x += rnd.uniform(0.4, 0.7)
    for _ in range(26):
        gx, gy = rnd.uniform(-hw + 0.3, hw - 0.3), rnd.uniform(0.04, 0.5)
        s.put(s.m_rect(gx, gy, gx + 2 / s.ppm, gy + 1 / s.ppm) & m, grit[1] if gy > 0.2 else grit[0])


def lantern_post(s, t):
    iron = bands("#24202e")
    glow = bands(t["bg_near_colors"][2])    # warm window/lamp colour
    snow = bands(t["ground_light"])
    hw, ht = s.hw, s.ht
    # base plinth and tapered column
    s.cyl(-0.18, 0.18, 0, 0.35, iron)
    s.rect(-0.2, 0.32, 0.2, 0.38, iron[2])
    s.cyl(-0.08, 0.08, 0.38, ht - 1.05, iron)
    s.rect(-0.12, 1.6, 0.12, 1.66, iron[2])                         # collar
    # scroll brackets either side under the lantern
    for sgn in (-1, 1):
        s.line(0, ht - 1.4, sgn * 0.26, ht - 1.05, iron[1], 2)
    # lantern: tapered glass box with frame, glowing
    y0, y1 = ht - 1.05, ht - 0.35
    s.poly([(-0.27, y1), (0.27, y1), (0.2, y0), (-0.2, y0)], iron[0])
    s.poly([(-0.22, y1 - 0.06), (0.22, y1 - 0.06), (0.16, y0 + 0.06), (-0.16, y0 + 0.06)], glow[1])
    s.rect(-0.03, y0 + 0.06, 0.03, y1 - 0.06, iron[1])               # centre mullion
    s.rect(-0.18, y1 - 0.2, -0.08, y1 - 0.08, glow[2])               # hot spot
    # roof cap with snow
    s.poly([(-hw, y1), (hw, y1), (0, ht - 0.12)], iron[1])
    s.ball(0, y1 + 0.08, hw + 0.03, 0.13, snow, mask=s.m_ell(0, y1 + 0.08, hw + 0.03, 0.13) & (s.py < s.Y(y1)), bias=0.4)
    s.ball(0, ht - 0.07, 0.07, 0.07, iron)


# ============================================================== trees (all themes)
def _clumps(s, rnd, cx, cy, rx, ry, n, rmin, rmax, ramps, weights=None, back=None):
    """Crown of round leaf clumps. Each clump is shaded by a blend of its own normal and the crown's normal,
    so the whole crown reads lit upper-left / dark lower-right and each clump keeps a shaded rim."""
    pts = []
    while len(pts) < n:
        a, d = rnd.uniform(0, 2 * math.pi), math.sqrt(rnd.random())
        x, y = cx + d * (rx - rmax * 0.8) * math.cos(a), cy + d * (ry - rmax * 0.8) * math.sin(a)
        pts.append((x, y, rnd.uniform(rmin, rmax), rnd.choices(range(len(ramps)), weights)[0]))
    ex, ey = rx - rmax, ry - rmax                                  # pin the crown's extents so it fills its box
    for fx, fy in ((-1, 0), (1, 0), (0, 1), (-0.7, 0.7), (0.7, 0.7), (-0.6, -0.6), (0.6, -0.6)):
        pts.append((cx + fx * ex, cy + fy * ey, rmax, rnd.choices(range(len(ramps)), weights)[0]))
    pts.sort(key=lambda p: -p[1] + 0.3 * p[0])                      # top/right clumps first: front ones overlap
    U = (s.px - s.X(cx)) / (rx * s.ppm)
    V = (s.Y(cy) - s.py) / (ry * s.ppm)
    crown = np.stack([U, V, np.sqrt(np.clip(1 - U * U - V * V, 0, 1))])
    for x, y, r, k in pts:
        m = s.m_ell(x, y, r, r * 0.92)
        u = (s.px - s.X(x)) / (r * s.ppm)
        v = (s.Y(y) - s.py) / (r * 0.92 * s.ppm)
        own = np.stack([u, v, np.sqrt(np.clip(1 - u * u - v * v, 0, 1))])
        n = 0.45 * own + 0.55 * crown
        n /= np.linalg.norm(n, axis=0) + 1e-9
        s.shade(m, ramps[k], band_index(*n))
    return pts


def _bezier(p0, p1, p2, t):
    return tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(p0, p1, p2))


def _trunk(s, p0, p1, p2, w0, w1, b, rings=None, ring_step=0.35):
    """Curved trunk along a quadratic bezier, shaded across its width; optional ring marks."""
    n = 60
    pts = [_bezier(p0, p1, p2, i / n) for i in range(n + 1)]
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        j0, j1 = max(i - 1, 0), min(i + 1, n)
        dx, dy = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]
        L = math.hypot(dx, dy)
        nx, ny = dy / L, -dx / L
        w = (w0 + (w1 - w0) * i / n) / 2
        left.append((x - nx * w, y - ny * w))
        right.append((x + nx * w, y + ny * w))
    m = s.m_poly(left + right[::-1])
    # shade by lateral position: project onto the local normal using the nearest centre point
    cxs = np.array([s.X(x) for x, _ in pts]); cys = np.array([s.Y(y) for _, y in pts])
    flat = np.nonzero(m)
    d2 = (s.px[flat][:, None] - cxs[None]) ** 2 + (s.py[flat][:, None] - cys[None]) ** 2
    k = d2.argmin(1)
    u = (s.px[flat] - cxs[k]) / (((w0 + (w1 - w0) * k / n) / 2) * s.ppm)
    u = np.clip(u, -1, 1)
    idx = np.zeros(m.shape, int)
    idx[flat] = band_index(u, 0, np.sqrt(1 - u * u))
    s.shade(m, b, idx)
    if rings is not None:
        acc = 0.0
        for i in range(1, n + 1):
            acc += math.dist(pts[i], pts[i - 1])
            if acc >= ring_step:
                acc = 0.0
                s.put(m & (np.abs(s.py - s.Y(pts[i][1])) < 0.5) & (s.px > s.X(pts[i][0]) - 0.0), rings)
    return m


def palm_lean(s, t, seed=11):
    rnd = random.Random(seed)
    sand = bands(t["bg_near_colors"][2])
    green = bands(t["bg_near_colors"][1])
    hw, ht = s.hw, s.ht
    # sand islet with a foam line at the water
    isl = s.m_ell(-0.2, 0.0, 1.75, 0.62) & (s.py < s.Y(0))
    s.ball(-0.2, 0.0, 1.75, 0.62, sand, mask=isl, bias=0.2)
    s.put(isl & (s.py >= s.Y(0.09)), WHITE)
    # leaning trunk, ringed
    top = (0.15, ht - 1.15)
    _trunk(s, (-0.8, 0.3), (-1.1, ht * 0.5), top, 0.46, 0.3, WOOD_L, rings=WOOD_L[0], ring_step=0.42)
    # fronds: back ones first (darker), then front
    fronds = [(150, 2.1, 1.3, 0), (30, 2.0, 1.3, 0), (115, 1.5, 0.5, 1), (65, 1.5, 0.5, 1),
              (200, 1.9, 1.6, 1), (-20, 1.9, 1.7, 1), (92, 1.0, 0.15, 2), (245, 1.4, 1.2, 2), (-65, 1.4, 1.2, 2),
              (172, 2.2, 2.2, 2), (8, 2.2, 2.2, 2), (135, 2.0, 1.4, 2), (45, 1.9, 1.4, 2)]
    cx, cy = top
    for ang, L, droop, layer in fronds:
        a = math.radians(ang)
        spine = []
        for i in range(17):
            u = i / 16
            spine.append((cx + math.cos(a) * L * u, cy + math.sin(a) * L * u - droop * u * u))
        upper, lower = [], []
        for i, (x, y) in enumerate(spine):
            j0, j1 = max(i - 1, 0), min(i + 1, 16)
            dx, dy = spine[j1][0] - spine[j0][0], spine[j1][1] - spine[j0][1]
            Ln = math.hypot(dx, dy)
            nx, ny = -dy / Ln, dx / Ln
            if ny < 0:
                nx, ny = -nx, -ny
            u = i / 16
            taper = math.sin(math.pi * min(u * 1.15, 1.0)) ** 0.6
            wu = 0.13 * taper
            wl = 0.42 * taper * (1.0 if i % 2 else 0.5)              # leaflets: jagged lower edge
            upper.append((x + nx * wu, y + ny * wu))
            lower.append((x - nx * wl, y - ny * wl))
        m = s.m_poly(upper + lower[::-1])
        ramp = green
        lit = math.cos(a) < 0.3 and math.sin(a) > -0.2                # fronds reaching up/left face the light
        top_b, low_b = (ramp[2], ramp[1]) if lit else (ramp[1], ramp[0])
        if layer == 0:
            top_b, low_b = ramp[1], ramp[0]
        sp = s.m_poly(upper + spine[::-1])
        s.put(m, low_b)
        s.put(m & sp, top_b)
    # coconuts
    for dx, dy in ((-0.15, -0.25), (0.12, -0.3), (0.0, -0.12)):
        s.ball(cx + dx, cy + dy, 0.16, 0.16, WOOD)


def maple_tree(s, t, seed=5):
    rnd = random.Random(seed)
    red = bands(t["bg_near_colors"][0])
    acc = bands(t["accent"])
    org = bands(t["bg_near_colors"][1])
    grass = bands(t["ground_dark"])
    hw, ht = s.hw, s.ht
    # trunk and main branches
    _trunk(s, (0.0, 0.0), (0.05, 1.5), (-0.1, 4.2), 0.7, 0.4, WOOD)
    for ex, ey in ((-1.6, 5.6), (1.5, 5.9), (0.3, 6.8)):
        _trunk(s, (-0.05, 3.0), ((ex - 0.05) / 2, 3.9), (ex, ey), 0.32, 0.14, WOOD)
    s.poly([(-0.6, 0), (0.6, 0), (0.25, 0.25), (-0.25, 0.25)], WOOD[1])          # root flare
    # crown: dark red mass behind, then clumps in red / accent / orange
    ramps = [(red[0], red[1], acc[1]), (acc[0], acc[1], org[1]), (red[0], org[1], org[2])]
    _clumps(s, rnd, 0.0, ht - 3.0, hw, 3.0, 80, 0.5, 0.85, ramps, [5, 4, 2])
    # gaps letting branches show through at the bottom of the crown
    for k in range(10):
        x = rnd.uniform(-1.0, 1.0)
        s.poly([(x - 0.18, 0), (x, rnd.uniform(0.2, 0.35)), (x + 0.18, 0)], grass[2 if k % 2 else 1])


def birch_pair(s, t, seed=9):
    rnd = random.Random(seed)
    yel = bands("#f2c41a")
    org = bands(t["bg_near_colors"][1])
    hw, ht = s.hw, s.ht
    birch = bands("#f6f2e6")
    for (x0, x2, h, w) in ((-0.55, -0.85, ht - 1.0, 0.36), (0.5, 0.75, ht - 1.6, 0.32)):
        m = _trunk(s, (x0, 0.0), ((x0 + x2) / 2, h / 2), (x2, h), w, w * 0.5, birch)
        # dark lenticel dashes and a dark foot
        y = 0.4
        while y < h - 0.3:
            xc = x0 + (x2 - x0) * y / h
            ww = rnd.uniform(0.08, 0.2)
            s.put(m & s.m_rect(xc - ww + rnd.uniform(-0.05, 0.1), y, xc + ww * 0.3, y + 0.1), BLACK)
            y += rnd.uniform(0.35, 0.7)
        s.put(m & s.m_rect(-hw, 0, hw, 0.25), WOOD[0])
    # tall narrow yellow crowns
    _clumps(s, rnd, -0.5, ht - 2.4, 1.0, 2.4, 34, 0.35, 0.55, [yel, (yel[0], yel[1], org[1])], [4, 1])
    _clumps(s, rnd, 0.55, ht - 2.9, 0.9, 2.3, 28, 0.33, 0.5, [yel, (yel[0], yel[1], org[1])], [4, 1])


def pine(s, t, seed=4):
    rnd = random.Random(seed)
    green = bands(t["bg_near_colors"][1])
    snow = bands(t["ground_light"])
    hw, ht = s.hw, s.ht
    post(s, 0, 0.5, 0, 1.4, WOOD)
    tiers, base, apex = 6, 0.9, ht
    owner = np.full(s.px.shape, -1)
    for k in range(tiers):
        f = k / tiers
        yb = base + (apex - base) * f * 0.9
        yt = min(apex, yb + (apex - base) * 0.34)
        half = (hw - 0.05) * (1 - f) ** 0.9 + 0.25
        pts, nsc = [(0, yt)], 5                            # triangle with a drooping scalloped skirt
        for i in range(nsc * 2 + 1):
            x = half - 2 * half * i / (nsc * 2)
            pts.append((x, yb - (0.25 if i % 2 else 0.0) + 0.1 * abs(x) / half))
        tier = s.m_poly(pts)
        u = np.clip((s.px - s.X(0)) / (half * s.ppm), -1, 1)
        s.shade(tier, green, band_index(u, 0.0, np.sqrt(1 - u * u) - 0.15))
        owner[tier] = k
    # snow lying on each visible tier: its top rows, just under the skirt of the tier above
    d = 3 + (np.sin(s.px[0] * 0.9) > 0.3).astype(int)
    rows = np.arange(s.H)[:, None]
    snowm = np.zeros(owner.shape, bool)
    for k in range(tiers):
        vis = owner == k
        above = np.zeros_like(vis)
        for j in range(s.W):
            dj = d[j]
            above[dj:, j] = vis[:-dj, j]
        snowm |= vis & ~above
    u = np.clip((s.px - s.X(0)) / (hw * s.ppm), -1, 1)
    s.shade(snowm & (rows >= 0), snow, band_index(u, 0.6, 0.6))
    for k in range(tiers):                                  # lumps hanging on the skirt tips
        f = k / tiers
        yb = base + (apex - base) * f * 0.9
        half = (hw - 0.05) * (1 - f) ** 0.9 + 0.25
        for i in range(0, 11, 2):
            if rnd.random() < 0.6:
                s.ball((half - 2 * half * i / 10) * 0.9, yb + 0.12, 0.22, 0.12, snow, bias=0.3)

# ============================================================== billboards (invented sponsors, art direction 7.x)
def _panel(s, x0, y0, x1, y1, frame, fill):
    """Billboard panel: lit frame (top/left light, bottom/right shade) around a flat fill. Returns the fill's px box."""
    s.rect(x0, y0, x1, y1, frame[1])
    s.rect(x0, y1 - 2 / s.ppm, x1, y1, frame[2])
    s.rect(x0, y0, x1, y0 + 2 / s.ppm, frame[0])
    f = 3 / s.ppm
    s.rect(x0 + f, y0 + f, x1 - f, y1 - f, BLACK)
    s.rect(x0 + f + 1 / s.ppm, y0 + f + 1 / s.ppm, x1 - f - 1 / s.ppm, y1 - f - 1 / s.ppm, fill)
    return (round(s.X(x0 + f + 1 / s.ppm)), round(s.Y(y1 - f - 1 / s.ppm)),
            round(s.X(x1 - f - 1 / s.ppm)), round(s.Y(y0 + f + 1 / s.ppm)))


def billboard_kestrel(s, t):
    navy, yel, acc = P("#1e2a62"), bands("#f2c41a"), bands(t["accent"])
    hw, ht = s.hw, s.ht
    for x in (-hw + 0.6, 0.0, hw - 0.6):                          # pilings standing in the lagoon
        post(s, x, 0.36, 0, 2.0, WOOD)
        s.rect(x - 0.3, 0, x + 0.3, 0.06, WHITE)                  # foam ring
    for xa, xb in ((-hw + 0.6, 0.0), (0.0, hw - 0.6)):           # cross braces
        s.line(xa, 0.45, xb, 1.75, WOOD[0], 2)
        s.line(xa, 1.75, xb, 0.45, WOOD[0], 2)
    x0, y0, x1, y1 = _panel(s, -hw, 1.75, hw, ht, CREAM, navy)
    h = y1 - y0
    top = y0 + (h - (21 + 5 + 3 + 4 + 14)) // 2
    s.text_c(0, top + 1, "KESTREL", yel[0], 3)                    # drop shadow
    s.text_c(0, top, "KESTREL", yel[1], 3)
    # coral wing swoosh between the lines
    sw = s.m_poly([(-3.0, (s.gy - (top + 21 + 3)) / s.ppm), (3.3, (s.gy - (top + 21 + 1.5)) / s.ppm),
                   (2.4, (s.gy - (top + 21 + 7)) / s.ppm), (-2.7, (s.gy - (top + 21 + 6)) / s.ppm)])
    s.put(sw, acc[1])
    s.text_c(0, top + 21 + 10, "LUBRICANTS", WHITE, 2)


def billboard_novabrake(s, t):
    dark, acc, cream, purple = P("#1c1a24"), bands(t["accent"]), bands(t["lane"]), P(t["rumble_dark"])
    hw, ht = s.hw, s.ht
    for x in (-hw + 1.4, hw - 1.4):                               # steel legs with a foot plate
        s.cyl(x - 0.18, x + 0.18, 0, 1.8, METAL)
        s.rect(x - 0.3, 0, x + 0.3, 0.1, METAL[0])
    s.rect(-hw + 1.4, 0.9, hw - 1.4, 1.0, METAL[0])               # tie bar
    x0, y0, x1, y1 = _panel(s, -hw, 1.7, hw, ht, METAL, dark)
    s.rect(-hw + 0.2, 1.88, hw - 0.2, 2.02, purple)               # rumble-purple stripe at the foot
    # brake disc emblem: drilled rotor with a red caliper
    dcx, dcy, r = -hw + 1.35, (1.7 + ht) / 2 + 0.08, 1.05
    s.ball(dcx, dcy, r, r, METAL)
    s.ell(dcx, dcy, r * 0.42, r * 0.42, BLACK)
    s.ell(dcx, dcy, r * 0.3, r * 0.3, METAL[1])
    for k in range(8):
        a = k * math.pi / 4 + 0.3
        s.ell(dcx + 0.68 * r * math.cos(a), dcy + 0.68 * r * math.sin(a), 0.07, 0.07, BLACK)
    cal = s.m_ell(dcx, dcy, r * 1.07, r * 1.07) & ~s.m_ell(dcx, dcy, r * 0.62, r * 0.62) & \
        (s.px > s.X(dcx) + 0.25 * s.ppm) & (s.py < s.Y(dcy) - 0.1 * s.ppm)
    s.put(cal, acc[1])
    s.put(cal & (s.py < s.Y(dcy + 0.75)), acc[2])
    # lettering, two lines, right of the disc
    tx = (dcx + r + (hw - 0.25)) / 2
    top = y0 + (y1 - y0 - (21 + 5 + 21) - 4) // 2
    s.text_c(tx, top + 1, "NOVA", acc[0], 3)
    s.text_c(tx, top, "NOVA", acc[1], 3)
    s.text_c(tx, top + 26, "BRAKE", cream[2], 3)


def billboard_arcwire(s, t):
    navy, green, yel = P("#1e2a62"), bands(t["accent"]), bands("#ffd43a")
    snow = bands(t["ground_light"])
    hw, ht = s.hw, s.ht
    for x in (-hw + 1.0, hw - 1.0):
        s.cyl(x - 0.14, x + 0.14, 0, 1.5, METAL)
        s.ball(x, 0.0, 0.35, 0.2, snow, mask=s.m_ell(x, 0, 0.35, 0.2) & (s.py < s.Y(0)), bias=0.4)
    top_b = ht - 0.3
    x0, y0, x1, y1 = _panel(s, -hw, 1.35, hw, top_b, METAL, navy)
    # lightning-bolt spark emblem + wordmark
    tw = 117
    bx = round(s.cx - (tw + 20) / 2)
    by = y0 + 5
    bolt = [(0, 0), (9, 0), (6, 8), (12, 8), (2, 22), (4, 12), (-1, 12)]
    sp = s.m_poly([((bx + 3 + px_ - s.cx) / s.ppm, (s.gy - by - py_) / s.ppm) for px_, py_ in bolt])
    s.put(sp, yel[1])
    s.put(sp & (s.px < bx + 3 + 5), yel[2])
    s.text(bx + 20, by + 1, "ARCWIRE", green[0], 3)
    s.text(bx + 20, by, "ARCWIRE", green[1], 3)
    s.text_c(0, by + 21 + 6, "SPARK PLUGS", snow[2], 2)
    # frost: snow cap on top with icicles, rime on the lower corners
    s.ball(0, top_b + 0.02, hw + 0.05, 0.3, snow, mask=s.m_ell(0, top_b + 0.02, hw + 0.05, 0.3) & (s.py < s.Y(top_b - 0.06)) & s.m_rect(-hw, top_b - 0.1, hw, ht), bias=0.5)
    rnd = random.Random(2)
    x = -hw + 0.2
    while x < hw - 0.2:
        L = rnd.uniform(0.12, 0.38)
        s.poly([(x - 0.07, top_b - 0.05), (x + 0.07, top_b - 0.05), (x, top_b - 0.05 - L)], snow[1])
        x += rnd.uniform(0.25, 0.6)
    for sgn in (-1, 1):
        s.poly([(sgn * hw, 1.35), (sgn * (hw - 0.8), 1.35), (sgn * hw, 1.8)], snow[1])

# ============================================================== landmarks
CAM_H = ROAD["camera"]["cam_h_m"]


def recede(y, k):
    """Height of a point on a receding flank: lines converge on the horizon (camera height), k = far/near scale."""
    return CAM_H + (y - CAM_H) * k


def _planks(s, m, b, step, vertical=True, x0=0.0):
    """Flat face in band b[1] with 1-px plank joints in b[0] every `step` metres."""
    s.put(m, b[1])
    coord = s.px if vertical else s.py
    s.put(m & (np.mod(coord - s.X(x0) if vertical else coord, step * s.ppm) < 1), b[0])


def stilt_hut(s, t, seed=1):
    rnd = random.Random(seed)
    sand, wl, wd = bands(t["bg_near_colors"][2]), WOOD_L, WOOD
    hw, ht = s.hw, s.ht
    fx0, fx1 = -hw + 0.15, 1.35                    # front face; flank recedes to the right (hut stands left of the road)
    k = 0.86
    # stilts with foam rings
    for x in (fx0 + 0.25, -0.75, fx1 - 0.25, hw - 0.35):
        top = 1.55 if x < fx1 else recede(1.55, k)
        post(s, x, 0.2, 0.0, top, wd)
        s.rect(x - 0.22, 0, x + 0.22, 0.05, WHITE)
    s.line(fx0 + 0.25, 0.3, -0.75, 1.4, wd[0], 2)
    s.line(fx1 - 0.25, 0.3, -0.75, 1.4, wd[0], 2)
    # deck
    s.rect(fx0 - 0.1, 1.45, fx1, 1.72, wl[2])
    s.rect(fx0 - 0.1, 1.45, fx1, 1.53, wl[0])
    s.poly([(fx1, 1.45), (hw, recede(1.45, k)), (hw, recede(1.72, k)), (fx1, 1.72)], wl[0])
    # walls
    wall_t = 3.35
    _planks(s, s.m_rect(fx0 + 0.15, 1.72, fx1 - 0.1, wall_t), wl, 0.3, x0=fx0)
    flank = s.m_poly([(fx1 - 0.1, 1.72), (hw - 0.15, recede(1.72, k)), (hw - 0.15, recede(wall_t, k)), (fx1 - 0.1, wall_t)])
    s.put(flank, wl[0])
    s.put(flank & (np.mod(s.px, 0.3 * s.ppm) < 1), wd[1])
    # door and window
    s.rect(-1.05, 1.72, -0.15, 3.0, BLACK)
    s.rect(-0.95, 1.72, -0.25, 2.9, wd[0])
    s.rect(-0.45, 2.25, -0.35, 2.35, wl[2])                         # door knob
    s.rect(-2.35, 2.3, -1.55, 2.95, BLACK)
    s.rect(-2.3, 2.35, -1.6, 2.9, wd[0])
    s.rect(-2.0, 2.35, -1.95, 2.9, wl[1])
    s.rect(0.35, 2.3, 1.0, 2.95, BLACK)
    # ladder down to the water
    for x in (-1.0, -0.6):
        s.rect(x, 0.0, x + 0.07, 1.5, wd[1])
    for y in np.arange(0.25, 1.45, 0.3):
        s.rect(-1.0, y, -0.53, y + 0.06, wd[1])
    # thatched roof: gable to the camera, flank plane to the right
    rx0, rx1, rc = fx0 - 0.15, fx1 + 0.2, (fx0 + fx1) / 2
    eave, ridge = wall_t - 0.25, ht
    s.poly([(rc, ridge), (rx1, eave), (hw, recede(eave, k)), (hw - 0.05, recede(ridge, k) - 0.05), (rc + (hw - rx1), recede(ridge, k))],
           sand[0])
    gable = s.m_poly([(rx0, eave), (rc, ridge), (rx1, eave)])
    s.put(gable, sand[1])
    s.put(gable & (s.px < s.X(rc)) & (s.py < s.Y(eave + 0.5)) , sand[2])
    s.put(gable & (s.px < s.X(rc) - 2) & (np.mod(s.py, 4) < 1), sand[2])
    # gable inner triangle (shaded wood) and thatch fringe
    s.poly([(rc - 1.1, wall_t), (rc, ridge - 0.65), (rc + 1.1, wall_t)], wl[0])
    s.rect(rc - 0.06, wall_t, rc + 0.06, ridge - 0.65, wd[1])
    for x in np.arange(rx0, hw, 0.17):
        y = eave if x <= rx1 else recede(eave, k) + (eave - recede(eave, k)) * (hw - x) / (hw - rx1)
        s.poly([(x, y + 0.05), (x + 0.17, y + 0.05), (x + 0.085, y - rnd.uniform(0.12, 0.25))], sand[0] if x > rc else sand[1])


def lighthouse(s, t):
    wh, acc = CREAM, bands(t["accent"])
    rock = bands("#9aa4b0")
    hw, ht = s.hw, s.ht
    # rocks
    for x, r in ((-1.2, 0.75), (1.1, 0.8), (0.0, 0.9)):
        s.ball(x, 0.0, r, r, rock, mask=s.m_ell(x, 0.0, r, r) & (s.py < s.Y(0)))
    # tapered tower
    yb, yt, rb, rt = 0.5, 13.3, 1.4, 0.95
    tower = s.m_poly([(-rb, yb), (rb, yb), (rt, yt), (-rt, yt)])
    halfw = (rb + (rt - rb) * np.clip((s.Y(yb) - s.py) / ((yt - yb) * s.ppm), 0, 1)) * s.ppm
    u = np.clip((s.px - s.X(0)) / halfw, -1, 1)
    idx = band_index(u, 0, np.sqrt(1 - u * u))
    band = tower & (s.py < s.Y(7.2)) & (s.py >= s.Y(9.4))
    s.shade(tower & ~band, wh, idx)
    s.shade(band, acc, idx)
    s.shade(tower & (s.py < s.Y(1.9)) & (s.py >= s.Y(2.3)), acc, idx)          # thin base band
    s.rect(-0.25, yb, 0.25, 2.0, BLACK)                                         # door
    for y in (4.5, 11.0):
        s.rect(-0.2, y, 0.2, y + 0.65, BLACK)                                   # windows
    # gallery deck with railing
    s.rect(-1.45, yt - 0.25, 1.45, yt + 0.15, METAL[0])
    s.rect(-1.35, yt + 0.15, 1.35, yt + 0.25, METAL[1])
    for x in np.arange(-1.3, 1.31, 0.45):
        s.rect(x - 0.05, yt + 0.15, x + 0.06, yt + 0.95, METAL[1])
    s.rect(-1.35, yt + 0.85, 1.35, yt + 0.97, METAL[2])
    # lantern room: glass panes between mullions, warm lamp
    gy0, gy1 = yt + 0.25, yt + 2.35
    s.rect(-0.75, gy0, 0.75, gy1, BLACK)
    s.rect(-0.62, gy0 + 0.1, 0.62, gy1 - 0.1, P("#2f86d6"))
    s.rect(-0.62, gy0 + 0.1, -0.25, gy1 - 0.1, P("#7ccbe8"))
    s.rect(-0.22, gy0 + 0.45, 0.22, gy0 + 1.4, P("#ffd27a"))
    s.rect(-0.05, gy0, 0.05, gy1, BLACK)
    # coral dome and finial
    s.ball(0, gy1, 0.95, 1.05, acc, mask=s.m_ell(0, gy1, 0.95, 1.05) & (s.py < s.Y(gy1)))
    post(s, 0, 0.12, gy1 + 0.9, ht, METAL)


def red_barn(s, t):
    red, roof, trim = bands(t["bg_near_colors"][0]), bands("#3a2a5a"), bands(t["lane"])
    hay = bands("#f8d890")
    hw, ht = s.hw, s.ht
    x0, x1 = -hw, 2.7                                 # gable face; flank recedes right (barn stands left of the road)
    xc, hf = (x0 + x1) / 2, (x1 - x0) / 2
    k, wall = 0.8, 4.2
    knee = (xc + hf * 0.72, 6.7)
    # flank wall and roof planes (behind the gable)
    s.poly([(x1, 0), (hw, recede(0, k)), (hw, recede(wall, k)), (x1, wall)], red[0])
    s.put(s.m_poly([(x1, 0), (hw, recede(0, k)), (hw, recede(wall, k)), (x1, wall)]) & (np.mod(s.px, 0.55 * s.ppm) < 1), BLACK)
    d = hw - x1
    s.poly([(x1 + 0.25, wall - 0.15), knee, (knee[0] + d, recede(knee[1], k)), (hw, recede(wall - 0.15, k))], roof[0])
    s.poly([knee, (xc, ht), (xc + d, recede(ht, k)), (knee[0] + d, recede(knee[1], k))], roof[1])
    # gable face, vertical boards
    gable = s.m_poly([(x0, 0), (x1, 0), (x1, wall), knee, (xc, ht - 0.2), (2 * xc - knee[0], knee[1]), (x0, wall)])
    _planks(s, gable, red, 0.55, x0=x0)
    s.put(gable & (s.px < s.X(x0) + 2), red[2])
    # roof edge (gambrel trim) in roof colour + white fascia
    for (ax, ay), (bx, by) in (((x0 - 0.2, wall - 0.25), (2 * xc - knee[0], knee[1])),
                               ((2 * xc - knee[0], knee[1]), (xc, ht)), ((xc, ht), knee), (knee, (x1 + 0.25, wall - 0.25))):
        s.line(ax, ay, bx, by, roof[2] if ax < xc else roof[1], 4)
        s.line(ax, ay - 0.3, bx, by - 0.3, trim[2], 1)
    # big doors with white X bracing
    dx0, dx1, dy1 = xc - 1.9, xc + 1.9, 3.5
    s.rect(dx0 - 0.15, 0, dx1 + 0.15, dy1 + 0.15, trim[2])
    for a, b in ((dx0, xc), (xc, dx1)):
        s.rect(a + 0.12, 0, b - 0.06, dy1, red[0])
        s.line(a + 0.12, 0.1, b - 0.1, dy1 - 0.1, trim[1], 2)
        s.line(a + 0.12, dy1 - 0.1, b - 0.1, 0.1, trim[1], 2)
        s.rect(a + 0.12, dy1 / 2 - 0.08, b - 0.06, dy1 / 2 + 0.08, trim[1])
    s.rect(xc - 0.06, 0, xc + 0.06, dy1, trim[0])
    # hay loft door with hay
    s.rect(xc - 0.95, 5.0, xc + 0.95, 6.6, trim[2])
    s.rect(xc - 0.8, 5.1, xc + 0.8, 6.45, BLACK)
    s.poly([(xc - 0.8, 5.1), (xc + 0.8, 5.1), (xc + 0.5, 5.6), (xc - 0.2, 5.75), (xc - 0.6, 5.45)], hay[1])
    # small side windows
    for x in (x0 + 1.0, x1 - 1.6):
        s.rect(x, 2.2, x + 0.6, 3.0, trim[2])
        s.rect(x + 0.1, 2.3, x + 0.5, 2.9, BLACK)
    # corner trim
    s.rect(x0, 0, x0 + 0.15, wall, trim[2])
    s.rect(x1 - 0.15, 0, x1, wall, trim[1])


def water_tower(s, t):
    wl, wd = WOOD_L, WOOD
    hw, ht = s.hw, s.ht
    deck = 9.0
    # legs (splayed) and bracing
    for xb, xt in ((-2.15, -1.45), (2.15, 1.45)):
        s.line(xb, 0.0, xt, deck, wd[1], 3)
    for xb, xt in ((-1.0, -0.75), (1.0, 0.75)):                       # back legs, darker
        s.line(xb, 0.0, xt, deck, wd[0], 2)
    for y0, y1 in ((0.4, 3.2), (3.2, 6.1), (6.1, deck)):
        f0, f1 = 2.15 - 0.7 * y0 / deck, 2.15 - 0.7 * y1 / deck
        s.line(-f0, y0, f1, y1, wd[0], 1)
        s.line(f0, y0, -f1, y1, wd[0], 1)
        s.line(-f1, y1, f1, y1, wd[1], 2)
    # ladder on the right leg
    s.line(1.15, 0.0, 1.15, deck, METAL[0], 1)
    s.line(1.55, 0.0, 1.55, deck, METAL[0], 1)
    for y in np.arange(0.4, deck, 0.45):
        s.line(1.15, y, 1.55, y, METAL[0], 1)
    # catwalk with railing
    s.rect(-2.25, deck, 2.25, deck + 0.3, wd[1])
    s.rect(-2.25, deck + 0.22, 2.25, deck + 0.3, wd[2])
    for x in np.arange(-2.2, 2.21, 0.55):
        s.rect(x - 0.05, deck + 0.3, x + 0.05, deck + 1.05, wd[1])
    # tank: staved barrel with iron hoops
    ty0, ty1 = deck + 0.3, 13.2
    tank = s.cyl(-1.95, 1.95, ty0, ty1, wl)
    s.put(tank & (np.mod(s.px - s.X(0), 0.45 * s.ppm) < 1), wl[0])
    for y in (ty0 + 0.6, (ty0 + ty1) / 2, ty1 - 0.6):
        s.cyl(-1.95, 1.95, y - 0.08, y + 0.1, METAL)
    s.rect(-2.25, deck + 0.95, 2.25, deck + 1.05, wd[2])           # rail top in front of the tank
    # conical roof
    roof = s.m_poly([(-2.3, ty1 - 0.05), (2.3, ty1 - 0.05), (0, ht - 0.25)])
    u = np.clip((s.px - s.X(0)) / (2.3 * s.ppm), -1, 1)
    s.shade(roof, wd, band_index(u, 0.4, np.sqrt(1 - u * u)))
    post(s, 0, 0.12, ht - 0.4, ht, METAL)


def chalet(s, t):
    wd, wl, snow = WOOD, WOOD_L, bands(t["ground_light"])
    stone, glow = bands("#9aa4b0"), bands(t["bg_near_colors"][2])
    hw, ht = s.hw, s.ht
    x0, x1 = -hw + 2.4, hw                      # gable face; lit flank on the left (chalet stands right of the road)
    xc = (x0 + x1) / 2
    k, wall = 0.85, 4.6
    fl = -hw
    # left flank (lit), receding
    fm = s.m_poly([(fl, recede(0, k)), (x0, 0), (x0, wall), (fl, recede(wall, k))])
    s.put(fm, wd[1])
    s.put(fm & (np.mod(s.py, 0.4 * s.ppm) < 1), wd[0])
    s.put(fm & (s.py > s.Y(1.0) + (s.px - s.X(x0)) * 0.08), stone[1])
    for wx in (fl + 0.6, fl + 1.5):                                     # flank windows
        s.poly([(wx, recede(1.9, k)), (wx + 0.6, recede(1.9, k) + 0.02), (wx + 0.6, recede(3.1, k)), (wx, recede(3.1, k))], glow[1])
    # gable face: stone base, log walls
    base = s.m_rect(x0, 0, x1, 1.0)
    s.put(base, stone[1])
    s.put(base & ((np.mod(s.py, 5) < 1) | (np.mod(s.px + 3 * (np.mod(s.py // 5, 2)), 7) < 1)), stone[0])
    s.put(base & (s.py < s.Y(1.0) + 1), stone[2])
    logs = s.m_poly([(x0, 1.0), (x1, 1.0), (x1, wall), (xc, ht - 0.9), (x0, wall)])
    s.put(logs, wd[1])
    s.put(logs & (np.mod(s.py, 0.4 * s.ppm) < 1), wd[0])
    # lit windows with cross mullions
    def window(x, y, w, h):
        s.rect(x - 0.08, y - 0.08, x + w + 0.08, y + h + 0.08, wl[1])
        s.rect(x, y, x + w, y + h, glow[1])
        s.rect(x, y + h * 0.55, x + w * 0.45, y + h, glow[2])
        s.rect(x + w / 2 - 0.05, y, x + w / 2 + 0.05, y + h, wd[0])
        s.rect(x, y + h / 2 - 0.05, x + w, y + h / 2 + 0.05, wd[0])
    window(x0 + 0.6, 1.6, 1.2, 1.3)
    window(x1 - 1.8, 1.6, 1.2, 1.3)
    s.rect(xc - 0.55, 1.0, xc + 0.55, 3.2, wd[0])                     # door
    s.rect(xc - 0.4, 1.0, xc + 0.4, 3.05, BLACK)
    s.rect(xc - 0.3, 2.5, xc + 0.3, 2.95, glow[1])
    window(xc - 0.7, 5.3, 1.4, 1.2)
    # balcony across the gable
    s.rect(x0 - 0.2, wall - 0.05, x1, wall + 0.2, wl[2])
    s.rect(x0 - 0.2, wall + 0.85, x1, wall + 1.0, wl[2])
    for x in np.arange(x0 - 0.1, x1, 0.35):
        s.rect(x, wall + 0.2, x + 0.12, wall + 0.85, wl[1])
    # roof: deep overhang, thick snow on top of the slopes, flank roof plane lit
    eave = wall + 0.2
    s.poly([(fl, recede(eave, k)), (x0 - 0.5, eave), (xc, ht - 0.3), (fl + (xc - x0) * 0.0 + 0.3, recede(ht - 0.3, k))], snow[2])
    s.put(s.m_poly([(fl, recede(eave, k)), (x0 - 0.5, eave), (xc, ht - 0.3), (fl + 0.3, recede(ht - 0.3, k))]) &
          (np.mod(s.px - s.py * 0.7, 9) < 1), snow[1])
    for side in (-1, 1):
        ex = x0 - 0.5 if side < 0 else x1
        pts = [(ex, eave - 0.1), (xc, ht - 0.75), (xc, ht - 0.45), (ex, eave + 0.2)]
        s.poly(pts, wd[0])                                              # fascia board
        sn = [(ex - side * 0.0, eave + 0.15), (xc, ht - 0.5), (xc, ht), (ex, eave + 0.75)]
        m = s.m_poly(sn)
        s.put(m, snow[2] if side < 0 else snow[1])
        s.put(m & (s.py > s.Y(0) - 1e9) & ~s.m_poly([(ex, eave + 0.3), (xc, ht - 0.35), (xc, ht), (ex, eave + 0.75)]), snow[0])
    # icicles under the eaves
    rnd = random.Random(8)
    for x in np.arange(x0 - 0.4, x1, 0.3):
        y = eave - 0.05 + (ht - 0.75 - eave) * (1 - abs(x - xc) / (xc - x0 + 0.5))
        L = rnd.uniform(0.15, 0.45)
        s.poly([(x - 0.07, y), (x + 0.07, y), (x, y - L)], snow[1])
    # chimney
    s.rect(xc + 1.4, ht - 1.9, xc + 2.0, ht - 0.35, stone[0])
    s.rect(xc + 1.3, ht - 0.45, xc + 2.1, ht - 0.15, snow[2])


def lift_pylon(s, t):
    st, snow = bands("#9aa4b0"), bands(t["ground_light"])
    hw, ht = s.hw, s.ht
    s.rect(-0.95, 0, 0.95, 0.5, P("#c8d0dc"))                           # concrete foot
    s.rect(-0.95, 0, 0.95, 0.12, st[0])
    yb, yt, rb, rt = 0.5, 11.6, 0.8, 0.35
    for sgn in (-1, 1):
        s.line(sgn * rb, yb, sgn * rt, yt, st[2] if sgn < 0 else st[0], 2)
    # zig-zag lattice
    n = 9
    for i in range(n):
        y0, y1 = yb + (yt - yb) * i / n, yb + (yt - yb) * (i + 1) / n
        w0, w1 = rb + (rt - rb) * i / n, rb + (rt - rb) * (i + 1) / n
        s.line(-w0, y0, w1, y1, st[1], 1)
        s.line(w0, y0, -w1, y1, st[1], 1)
        s.line(-w1, y1, w1, y1, st[1], 1)
    # cross arm with sheave trains at both ends
    s.rect(-hw, yt, hw, yt + 0.45, st[1])
    s.rect(-hw, yt + 0.35, hw, yt + 0.45, st[2])
    s.rect(-0.5, yt + 0.45, 0.5, yt + 0.9, st[0])
    for sgn in (-1, 1):
        x = sgn * (hw - 0.35)
        s.rect(x - 0.32, yt - 0.55, x + 0.32, yt, st[0])
        s.ell(x - 0.15, yt - 0.55, 0.13, 0.13, BLACK)
        s.ell(x + 0.15, yt - 0.55, 0.13, 0.13, BLACK)
        s.rect(x - 0.05, yt - 0.9, x + 0.05, yt - 0.55, P("#24202e"))    # cable seen end-on
    s.rect(-hw, yt + 0.45, hw, yt + 0.6, snow[2])                     # snow on the arm
    post(s, 0, 0.1, yt + 0.9, ht, st)                                 # lightning rod
    s.rect(-0.15, yt + 2.0, 0.15, yt + 2.25, P("#ff2a3c"))            # aviation light


def ice_arch(s, t):
    ice = bands("#c6d2e8")
    snow, glint = bands(t["ground_light"]), P(t["accent"])
    hw, ht = s.hw, s.ht
    spring, inner_half = 4.7, 5.9                   # clear opening >= 11.5 m x 4.5 m incl. the outline ring (scenery brief)
    outer = s.m_rect(-hw, 0, hw, spring) | (s.m_ell(0, spring, hw, ht - spring) & (s.py <= s.Y(spring)))
    hole = s.m_rect(-inner_half, -1, inner_half, spring) | (s.m_ell(0, spring, inner_half, 1.25) & (s.py <= s.Y(spring)))
    body = outer & ~hole
    # blocks: legs in courses, arch in radial voussoirs
    ang = np.arctan2((s.Y(spring) - s.py) * hw / (ht - spring), s.px - s.X(0))   # angle on the arch ellipse
    legs = body & (s.py > s.Y(spring))
    arch = body & ~legs
    s.put(body, BLACK)
    course = 0.9 * s.ppm
    rowi = np.floor((s.Y(0) - s.py) / course).astype(int)
    hjoint = np.mod(s.Y(0) - s.py, course) < 1
    vjoint = np.abs(np.mod(s.px - s.X(0) + (rowi % 2) * 0.45 * s.ppm, 0.9 * s.ppm)) < 1
    blk_leg = legs & ~hjoint & ~(vjoint & (np.abs(s.px - s.X(0)) < (hw - 0.1) * s.ppm))
    N = 15                                             # voussoirs: radial joints 1 px wide at any radius
    rad = np.hypot(s.px - s.X(0), (s.py - s.Y(spring)) * hw / (ht - spring))
    f = np.mod(ang * N / math.pi, 1.0)
    blk_arch = arch & (np.minimum(f, 1 - f) * math.pi / N * rad * (0.35 + 0.65 * np.abs(np.sin(ang))) >= 0.6)
    u = np.clip((s.px - s.X(0)) / (hw * s.ppm), -1, 1)
    s.put(blk_leg, ice[1])
    s.put(blk_leg & (np.mod(s.Y(0) - s.py, course) >= course - 2), ice[2])          # lit top of each block
    s.put(blk_leg & (u > 0) & (np.abs(s.px - s.X(0)) > (inner_half + 0.25) * s.ppm), ice[0])
    s.put(blk_arch, ice[1])
    s.put(blk_arch & (f > 0.62) & (u < 0.2), ice[2])                                # lit flank of each voussoir
    s.put(blk_arch & (u > 0.45), ice[0])
    # soffit: the arch's underside seen from below, a shaded strip along the inner edge
    soff = s.m_ell(0, spring, inner_half + 0.0, 1.25 + 0.35) & hole & (s.py <= s.Y(spring)) & \
        ~s.m_ell(0, spring, inner_half - 0.05, 1.25 - 0.05)
    s.put(soff, ice[0])
    # inner faces of the legs, shaded
    s.put(s.m_rect(-inner_half - 0.2, 0, -inner_half, spring) & body, ice[0])
    s.put(s.m_rect(inner_half, 0, inner_half + 0.2, spring) & body, ice[0])
    # aurora glints and snow on the crown
    rnd = random.Random(6)
    for _ in range(10):
        a = rnd.uniform(0.15, math.pi - 0.15)
        r = rnd.uniform(0.3, 0.8)
        x = (inner_half + r) * math.cos(a)
        y = spring + (1.25 + r * 0.8) * math.sin(a)
        s.put(s.m_rect(x, y, x + 2 / s.ppm, y + 1 / s.ppm) & blk_arch, glint)
    cap = s.m_ell(0, spring, hw, ht - spring) & ~s.m_ell(0, spring - 0.25, hw - 0.1, ht - spring) & (s.py < s.Y(spring + 0.8))
    s.put(cap, snow[2])

# ============================================================== start / checkpoint / goal gantry (art direction 7.4)
ROAD_HALF = ROAD["road"]["half_width_m"]                      # includes the rumble strip
TOWER_GAP, TOWER_W, TOWER_H = 2.0, 2.0, 9.0                   # towers stand 2 m outside each rumble strip
BEAM_LOW, BEAM_TOP, LAMP_H = 6.5, 9.0, 1.0
GANTRY_W = 2 * (ROAD_HALF + TOWER_GAP + TOWER_W)              # 18.656 m (computed from road.json)
GANTRY_H = BEAM_TOP + LAMP_H
OPENING_W = 2 * (ROAD_HALF + TOWER_GAP)                       # clear width between the towers
LAMP_X = (-2.4, -1.2, 0.0, 1.2, 2.4)                          # lamp pod centres (m from the road centre)

# sponsor banner per theme: (letter, banner colour, letter colour, sponsor of the art direction)
SPONSOR = {"coral-causeway": ("K", "#1e2a62", "#f2c41a"), "maple-ridge": ("N", "#1c1a24", "#e04a2a"),
           "aurora-pass": ("A", "#1e2a62", "#5ae0a0"), None: ("C", "#12a6b8", "#f6f2e6")}
COMMON_ACCENT = "#ff6a1a"                                     # neutral accent for the theme-free common/* sprites


def gantry(s, theme, word, lamps):
    acc = bands(THEMES[theme]["accent"] if theme else COMMON_ACCENT)
    letter, ban_c, let_c = SPONSOR[theme]
    truss, panel = CREAM, P(G["shadow"])
    hw = s.hw
    xi = OPENING_W / 2
    # lattice towers: off-white posts, dark-filled gaps, X bracing
    for sgn in (-1, 1):
        a, b = sgn * xi, sgn * (hw)
        lo, hi = min(a, b), max(a, b)
        s.rect(lo, 0, hi, BEAM_LOW, BLACK)
        s.rect(lo, 0, lo + 0.25, BEAM_LOW, truss[2])
        s.rect(hi - 0.25, 0, hi, BEAM_LOW, truss[0])
        y = 0.0
        while y < BEAM_LOW - 0.1:
            y1 = min(y + 1.3, BEAM_LOW)
            s.line(lo + 0.15, y, hi - 0.15, y1, truss[1], 1)
            s.line(hi - 0.15, y, lo + 0.15, y1, truss[1], 1)
            s.rect(lo, y, hi, y + 0.13, truss[1])
            y = y1
        s.rect(lo - 0.1, 0, hi + 0.1, 0.25, METAL[0])                 # foot plate
        # sponsor banner hanging on the tower face
        bx0, bx1, by0, by1 = lo + 0.12, hi - 0.12, 2.3, 5.6
        s.rect(bx0, by0, bx1, by1, BLACK)
        s.rect(bx0 + 1 / s.ppm, by0 + 1 / s.ppm, bx1 - 1 / s.ppm, by1 - 1 / s.ppm, P(ban_c))
        s.text_c((bx0 + bx1) / 2, round(s.Y(by1)) + 4, letter, P(let_c), 2)
        s.rect(bx0 + 2 / s.ppm, by0 + 2 / s.ppm, bx1 - 2 / s.ppm, by0 + 3.5 / s.ppm, acc[1])
    # beam: off-white chords and end trusses, dark panel with hazard stripes and the word
    s.rect(-hw, BEAM_LOW, hw, BEAM_TOP, truss[1])
    s.rect(-hw, BEAM_TOP - 1 / s.ppm, hw, BEAM_TOP, truss[2])
    s.rect(-hw, BEAM_LOW, hw, BEAM_LOW + 1 / s.ppm, truss[0])
    for sgn in (-1, 1):
        lo, hi = sorted((sgn * xi, sgn * hw))
        s.rect(lo + 0.12, BEAM_LOW + 1 / s.ppm, hi - 0.12, BEAM_TOP - 1 / s.ppm, BLACK)
        s.line(lo + 0.12, BEAM_LOW + 0.15, hi - 0.12, BEAM_TOP - 0.15, truss[1], 1)
        s.line(hi - 0.12, BEAM_LOW + 0.15, lo + 0.12, BEAM_TOP - 0.15, truss[1], 1)
    px0, px1 = round(s.X(-xi)), round(s.X(xi))
    py0, py1 = round(s.Y(BEAM_TOP)) + 1, round(s.Y(BEAM_LOW)) - 1        # panel rows [py0, py1)
    s.a[py0:py1, px0:px1] = (*panel, 255)
    # hazard stripes along the lower edge: 45-degree, accent and white, 3 rows
    yy, xx = np.mgrid[py1 - 3:py1, px0:px1]
    st = np.mod(xx + yy, 6) < 3
    s.a[py1 - 3:py1, px0:px1][st] = (*acc[1], 255)
    s.a[py1 - 3:py1, px0:px1][~st] = (*WHITE, 255)
    s.text_c(0, py0 + 1, word, WHITE, 2)
    if lamps:                                                     # five unlit pods; the engine lights them
        for x in LAMP_X:
            s.rect(x - 0.45, BEAM_TOP, x + 0.45, BEAM_TOP + 0.85, METAL[1])     # pod housing
            s.rect(x - 0.45, BEAM_TOP + 0.7, x + 0.45, BEAM_TOP + 0.85, METAL[2])
            s.ell(x, BEAM_TOP + 0.4, 0.3, 0.3, BLACK)                          # unlit lens
            s.ell(x - 0.05, BEAM_TOP + 0.45, 0.12, 0.12, panel)


# id: (beam word, start lamps, sprite height m; the lamp-less ones stop just above the beam)
COMMON = {"gantry": ("START", True, GANTRY_H), "checkpoint": ("GATE", False, BEAM_TOP + 0.25),
          "goal": ("GOAL", False, BEAM_TOP + 0.25)}


# ============================================================== registry
OBJECTS = {
    "coral-causeway": {"beacon_bollard": beacon_bollard, "chevron_board": chevron_board, "nav_buoy": nav_buoy,
                       "flag_pole": flag_pole, "palm_lean": palm_lean,
                       "billboard_kestrel": billboard_kestrel, "stilt_hut": stilt_hut, "lighthouse": lighthouse},
    "maple-ridge": {"stone_wall": stone_wall, "hay_bale": hay_bale, "wood_fence_sign": wood_fence_sign,
                    "maple_tree": maple_tree, "birch_pair": birch_pair,
                    "billboard_novabrake": billboard_novabrake, "red_barn": red_barn, "water_tower": water_tower},
    "aurora-pass": {"snow_pole": snow_pole, "snow_bank": snow_bank, "lantern_post": lantern_post, "pine": pine, "billboard_arcwire": billboard_arcwire,
                    "chalet": chalet, "lift_pylon": lift_pylon, "ice_arch": ice_arch},
}

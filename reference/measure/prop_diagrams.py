#!/usr/bin/env python3
"""Draw the two proportion diagrams from measured numbers (no game pixels).

Usage: python3 prop_diagrams.py OUTDIR
Writes OUTDIR/screen-layout.png and OUTDIR/lean-poses.png and prints every
derived ratio it labels (these printed ratios are the "computed" figures in
03-proportions.md).

All inputs below were measured with prop_measure.py / prop_road.py on the
reference video (see 03-proportions.md for timestamps and sample counts).
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

NW, NH = 320, 224
# --- measured inputs (native px, inclusive pixel indices) ---
HUD_BOTTOM = 55                      # last row above 80 with >3 px differing >40 from sky colour, frames 1001 and 1800
VANISH = (168.1, 126.4)              # road edge-line intersection, median of 4 straight frames (prop_road.py)
ROAD_AT_221 = (-78.9, 418.0)         # fitted road edges at row 221, frame 15635 (prop_road.py)
ROAD_W221 = 496.9                    # median of 496.36, 496.74, 497.01, 497.25
ROAD_TOP = 130                       # first road row at x=160 (prop_road.py, 3 of 4 frames)
POSES = {  # name: (x0, x1, y0, y1, contact_x, tail(x,y), helmet(x,y), axis_deg, pca_deg)
    'L4': (140, 199, 170, 221, 193.0, (174.4, 195.2), None, 35.9, None),
    'L3': (139, 196, 169, 221, 190.5, (165.5, 193.2), (153.8, 173.7), 41.9, 53.0),
    'L2': (146, 190, 161, 221, 185.0, (165.3, 192.9), (159.0, 165.5), 35.1, 40.6),
    'L1': (151, 185, 153, 221, 177.0, (163.7, 189.4), (164.1, 157.3), 22.9, 25.6),
    'L0': (153, 183, 151, 221, 167.5, (167.2, 186.4), (168.1, 155.0), 0.5, -0.2),
    'U':  (152, 182, 151, 221, 167.5, (166.3, 185.7), (167.0, 154.9), 1.9, -0.2),
    'R1': (150, 184, 153, 221, 158.0, (171.1, 190.0), (171.0, 157.4), -22.8, -26.8),
    'R2': (145, 189, 161, 221, 150.0, (167.7, 192.4), (176.1, 165.5), -31.7, -39.5),
    'R3': (139, 196, 169, 221, 144.5, (169.7, 193.6), (181.1, 173.7), -42.6, -53.8),
    'R4': (137, 196, 170, 221, 143.2, (162.6, 194.9), None, -36.6, -52.6),
}
NOTE = {'L0': 'mirrored U, 1-2 frames\nbefore/after L1 only', 'U': 'straight riding',
        'L4': 'rare (11 frames)\nby ink+fill mask', 'R4': 'rare (32 frames)\nby ink+fill mask'}
BG, INK, GRID, ACC, ACC2, MUTED = (250, 250, 247), (30, 30, 34), (215, 215, 210), (200, 60, 40), (40, 90, 200), (120, 120, 120)


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/TTF/DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def screen_layout(out):
    S, M = 3, 40
    W, H = NW * S + 2 * M + 360, NH * S + 2 * M
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); f, fs = font(15), font(13)
    X = lambda x: M + x * S
    Y = lambda y: M + y * S
    d.rectangle([X(0), Y(0), X(NW), Y(NH)], outline=INK, width=2)
    d.rectangle([X(0), Y(0), X(NW), Y(HUD_BOTTOM + 1)], fill=(232, 232, 226))
    d.text((X(6), Y(4)), f'HUD band rows 0-{HUD_BOTTOM}', fill=MUTED, font=fs)
    # road trapezoid: edge lines through vanishing point and the row-221 edges, clipped to the screen
    vx, vy = VANISH
    def edge_x(xb, y):
        return vx + (xb - vx) * (y - vy) / (221 - vy)
    poly = [(X(edge_x(ROAD_AT_221[0], y)), Y(y)) for y in (ROAD_TOP, NH)] + \
           [(X(edge_x(ROAD_AT_221[1], y)), Y(y)) for y in (NH, ROAD_TOP)]
    d.polygon(poly, fill=(205, 205, 200))
    # clip: repaint everything outside the screen box
    d.rectangle([0, 0, X(0) - 1, H], fill=BG); d.rectangle([X(NW) + 1, 0, W, H], fill=BG)
    d.rectangle([0, Y(NH) + 1, W, H], fill=BG)
    d.rectangle([X(0), Y(0), X(NW), Y(NH)], outline=INK, width=2)
    d.line([X(0), Y(vy), X(NW), Y(vy)], fill=ACC2, width=2)
    d.text((X(4), Y(vy) - 18), f'horizon / vanishing row y = {vy} ({vy / NH:.1%} of H)', fill=ACC2, font=fs)
    # player bbox and shadow
    x0, x1, y0, y1 = POSES['U'][:4]
    d.rectangle([X(x0), Y(y0), X(x1 + 1), Y(y1 + 1)], outline=ACC, width=3)
    d.rectangle([X(153), Y(206), X(182), Y(222)], outline=(90, 90, 90), width=1)
    d.line([X(160), Y(0), X(160), Y(NH)], fill=GRID, width=1)
    d.line([X(167.5), Y(y0 - 6), X(167.5), Y(NH)], fill=ACC, width=1)
    # right-hand labels
    w, h = x1 - x0 + 1, y1 - y0 + 1
    rh = NH - vy
    lines = [
        ('Native screen 320 x 224 px', INK),
        ('', INK),
        (f'Player, upright: {w} x {h} px', ACC),
        (f'  = {w / NW:.1%} of W, {h / NH:.1%} of H', ACC),
        (f'  centre x 167.5 ({167.5 / NW:.1%} of W)', ACC),
        (f'  bottom edge y 222 ({222 / NH:.1%} of H)', ACC),
        (f'  top y 151 ({151 / NH:.1%} of H)', ACC),
        ('', INK),
        (f'Road width at row 221: {ROAD_W221} px', INK),
        (f'  bike width / road width = {w / ROAD_W221:.1%}', INK),
        (f'  road = {ROAD_W221 / w:.1f} bike widths', INK),
        ('', INK),
        (f'Bottom edge to horizon: {rh:.1f} px', ACC2),
        (f'  bike height / that = {h / rh:.1%}', ACC2),
        ('', INK),
        ('Grey box: shadow 29 x 16 px', MUTED),
        ('Thin grey line: screen centre x=160', MUTED),
        ('Road drawn from fitted edge lines', MUTED),
        ('(straight flat road; edges leave', MUTED),
        (' the screen below row ~180)', MUTED),
    ]
    tx = X(NW) + 24
    for i, (t, c) in enumerate(lines):
        d.text((tx, M + i * 22), t, fill=c, font=f)
    im.save(out)
    return dict(w_pct=w / NW, h_pct=h / NH, cx_pct=167.5 / NW, bottom_pct=222 / NH, top_pct=151 / NH,
                bike_road=w / ROAD_W221, road_bikes=ROAD_W221 / w, bottom_to_horizon=rh, h_over=h / rh, vanish_pct=vy / NH)


def lean_poses(out):
    S, PW, PH, TOP = 3, 76, 78, 146  # panel size and top row in native px
    order = ['L4', 'L3', 'L2', 'L1', 'L0', 'U', 'R1', 'R2', 'R3', 'R4']
    cols = 5
    W, H = cols * PW * S, 2 * (PH * S + 112) + 26
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); f, fs = font(15), font(12)
    for i, n in enumerate(order):
        x0, x1, y0, y1, cx, tail, helm, ang, pca = POSES[n]
        ox, oy = (i % cols) * PW * S, (i // cols) * (PH * S + 112)
        X = lambda x: ox + (x - 130) * S
        Y = lambda y: oy + 24 + (y - TOP) * S
        d.rectangle([ox + 2, oy + 2, ox + PW * S - 2, oy + PH * S + 108], outline=GRID)
        d.text((ox + 8, oy + 4), n, fill=INK, font=f)
        d.line([X(130), Y(222), X(206), Y(222)], fill=MUTED, width=1)       # ground row
        d.rectangle([X(x0), Y(y0), X(x1 + 1), Y(y1 + 1)], outline=ACC, width=2)
        # axis: contact -> tail, extended to the bbox top
        cy = 221.5
        tx, ty = tail
        k = (tx - cx) / (ty - cy)
        top_y = y0
        d.line([X(cx), Y(cy), X(cx + k * (top_y - cy)), Y(top_y)], fill=ACC2, width=2)
        d.ellipse([X(cx) - 4, Y(cy) - 4, X(cx) + 4, Y(cy) + 4], fill=ACC2)
        d.ellipse([X(tx) - 4, Y(ty) - 4, X(tx) + 4, Y(ty) + 4], outline=ACC2, width=2)
        if helm:
            hx, hy = helm
            d.ellipse([X(hx) - 6, Y(hy) - 6, X(hx) + 6, Y(hy) + 6], outline=INK, width=2)
        base = oy + 24 + PH * S + 4
        lab = f'{x1 - x0 + 1} x {y1 - y0 + 1} px   axis {abs(ang):.1f} deg'
        d.text((ox + 8, base), lab, fill=INK, font=fs)
        d.text((ox + 8, base + 16), f'contact x {cx}   tail x {tx}', fill=MUTED, font=fs)
        if pca is not None:
            d.text((ox + 8, base + 32), f'tyre PCA {abs(pca):.1f} deg', fill=MUTED, font=fs)
        for j, t in enumerate(NOTE.get(n, '').split('\n')):
            d.text((ox + 8, base + 48 + 14 * j), t, fill=MUTED, font=fs)
    d.text((8, H - 18), 'Blue line: rear-tyre contact (dot) -> tail-light centre (ring), extended. Red: bbox. Black ring: helmet centre. Grey: ground row 221.', fill=MUTED, font=fs)
    im.save(out)


if __name__ == '__main__':
    r = screen_layout(sys.argv[1] + '/screen-layout.png')
    lean_poses(sys.argv[1] + '/lean-poses.png')
    for k, v in r.items():
        print(k, round(v, 4))
    # mean |axis| per lean step from both sides
    for a, b in (('L1', 'R1'), ('L2', 'R2'), ('L3', 'R3'), ('L4', 'R4')):
        print(f'{a}/{b} axis mean {(abs(POSES[a][7]) + abs(POSES[b][7])) / 2:.1f} deg;',
              f'contact shift from 167.5: {POSES[a][4] - 167.5:+.1f} / {POSES[b][4] - 167.5:+.1f} px')

#!/usr/bin/env python3
"""Road edges, vanishing point and road width per row on a straight, flat road.

Usage: python3 -I prop_road.py f_XXXXXX.png [...]   (native 320x224 frames from prop_frame.py)

Per row y (from 6 rows below the first road row down to 221), "road" = grey
pixels (max-min channel < 30, i.e. unsaturated asphalt, lane paint and the dark
edge stripe); the player sprite box x 140..195, y >= 145 counts as road so the
scan can pass it.  Left/right edge = ends of the grey run that contains x=160.
Rows where an edge touches the screen border are dropped for that edge.
Fit x = a*y + b to each edge (least squares), report RMS residual (straight
and flat road -> < 1 px), the vanishing point (edge-line intersection) and the
road width at chosen rows from the fitted lines.
"""
import sys

import numpy as np
from PIL import Image

GREY = 30


def edges(f):
    c = f.astype(int)
    grey = (c.max(-1) - c.min(-1)) < GREY
    grey[145:, 140:196] = True
    out = []
    for y in range(224):
        g = grey[y]
        if not g[160]:
            out.append((y, None, None)); continue
        l = 160
        while l > 0 and g[l - 1]:
            l -= 1
        r = 160
        while r < 319 and g[r + 1]:
            r += 1
        out.append((y, l, r))
    return out


def fit(ys, xs):
    # robust: refit 3 times without rows > 2 px off (roadside objects break the edge run)
    keep = np.ones(len(ys), bool)
    A = np.stack([ys, np.ones_like(ys)], 1).astype(float)
    for _ in range(4):
        (a, b), *_ = np.linalg.lstsq(A[keep], xs[keep].astype(float), rcond=None)
        res = np.abs(A @ (a, b) - xs)
        keep = res <= max(2.0, np.median(res[keep]) * 3)
    return a, b, float(np.sqrt(np.mean(res[keep] ** 2))), int(keep.sum())


def analyse(f):
    e = edges(f)
    # first road row: walk up from row 221 while x=160 stays on grey road
    top = 221
    while top > 0 and e[top - 1][1] is not None:
        top -= 1
    rows = [(y, l, r) for y, l, r in e if l is not None and y >= top + 6 and y <= 221]
    L = np.array([(y, l) for y, l, r in rows if l > 0])
    Rr = np.array([(y, r) for y, l, r in rows if r < 319])
    aL, bL, rmsL, kL = fit(L[:, 0], L[:, 1])
    aR, bR, rmsR, kR = fit(Rr[:, 0], Rr[:, 1])
    yv = (bR - bL) / (aL - aR)
    xv = aL * yv + bL
    w = lambda y: (aR - aL) * y + (bR - bL)
    return dict(top=top, nL=f'{kL}/{len(L)}', nR=f'{kR}/{len(Rr)}', rmsL=rmsL, rmsR=rmsR, yv=yv, xv=xv,
                w221=w(221), w200=w(200), w187=w(187), w151=w(151), xL221=aL * 221 + bL, xR221=aR * 221 + bR)


if __name__ == '__main__':
    # self-check on a synthetic trapezoid road: edges x = 160 -/+ 1.5*(y-120)
    syn = np.zeros((224, 320, 3), np.uint8); syn[...] = (230, 200, 120)
    for y in range(120, 224):
        h = 1.5 * (y - 120)
        syn[y, max(0, int(round(160 - h))):min(320, int(round(160 + h)) + 1)] = (200, 200, 200)
    s = analyse(syn)
    assert abs(s['yv'] - 120) < 1 and abs(s['w200'] - 240) < 2, s
    for p in sys.argv[1:]:
        try:
            r = analyse(np.asarray(Image.open(p).convert('RGB')))
            assert np.isfinite(r['yv']) and r['rmsL'] < 1.5 and r['rmsR'] < 1.5
        except (AssertionError, IndexError, ValueError, StopIteration):
            # road not grey, curved, or edges hidden: not usable for this measurement
            print(p.rsplit('/', 1)[-1], 'skipped'); continue
        print(p.rsplit('/', 1)[-1], ' '.join(f'{k}={v:.2f}' if isinstance(v, float) else f'{k}={v}' for k, v in r.items()))

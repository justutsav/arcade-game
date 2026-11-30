#!/usr/bin/env python3
"""Measure each player pose from the per-pose medians made by prop_poses.py.

Usage: python3 -I prop_measure.py POSEDIR NAME[=npz|=frame:F] ...
  NAME        reads POSEDIR/pose_NAME.npz (keys med, mask; window origin x0,y0)
  NAME=frame:F  no stable median exists (pose seen < 50 frames): use video
              frame F of STRIP (env STRIP) and build the mask as
              ink + enclosed pixels (see ink_fill); checked against the
              stable masks of U and L3 by the --check flag.

Definitions (native px; x right, y down; window origin = native (90,120)):
  bbox        min/max x, y of the sprite mask (inclusive), w = x1-x0+1.
  tyre        near-black pixels (max RGB < 0x30) 4-connected to the lowest
              near-black pixel of the sprite.
  contact     mean x of tyre pixels in the lowest tyre row, at that row.
  tail        centroid of the dark-red tail-light pixels (r > 0x60,
              r > g+0x40, r > b+0x40, r <= 0x90).
  axis angle  angle of the line contact -> tail vs vertical, + = top leans
              to screen-left.
  tyre PCA    principal axis of tyre pixels, same sign convention (2nd method).
  helmet      mask pixels in the top 8 rows; hang-off = helmet centre x minus
              the axis line's x at the helmet centre row (+ = right of axis).
  shadow      dark-grey pixels (max < 0x50, max-min < 0x20, not near-black)
              in the sprite's bottom 17 rows (the shadow is drawn there;
              higher up the same grey is bike detail).
  colours     distinct colours after greedy clustering at tolerance 24 and 40
              (max channel diff), and clusters (tol 32) holding >= 4 px -
              video compression adds edge-blend colours, so read it as a range.
"""
import os
import sys
from collections import deque

import numpy as np

X0, Y0, H, W = 90, 120, 104, 140


def ink_fill(img):
    """ink pixels plus everything not reachable from the window border through non-ink."""
    c = img.astype(np.int16)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    ink = (c.max(-1) < 70) | ((r > g + 60) & (r > b + 60)) | ((b > r + 60) & (b > g + 20))
    seen = np.zeros_like(ink)
    q = deque((y, x) for y in range(H) for x in (0, W - 1)) + deque((y, x) for y in (0,) for x in range(W))
    for y, x in q:
        seen[y, x] = not ink[y, x]
    q = deque(p for p in q if seen[p])
    while q:
        y, x = q.popleft()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < H and 0 <= xx < W and not seen[yy, xx] and not ink[yy, xx]:
                seen[yy, xx] = True
                q.append((yy, xx))
    m = ~seen
    # keep the largest 8-connected blob (drops stray ink from the background)
    return largest(m)


def comp(mask, seed):
    out = np.zeros_like(mask)
    out[seed] = True
    q = deque([seed])
    while q:
        y, x = q.popleft()
        for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and not out[yy, xx]:
                out[yy, xx] = True
                q.append((yy, xx))
    return out


def largest(m):
    left = m.copy()
    best = np.zeros_like(m)
    while left.any():
        s = tuple(np.argwhere(left)[0])
        c = comp(left, s)
        left &= ~c
        if c.sum() > best.sum():
            best = c
    return best


def ncolours(cols, tol):
    pal = []
    for c in cols:
        if not any(np.abs(c - p).max() < tol for p in pal):
            pal.append(c)
    return len(pal)


def big_clusters(cols, tol, minpx):
    pal, cnt = [], []
    for c in cols:
        for i, p in enumerate(pal):
            if np.abs(c - p).max() < tol:
                cnt[i] += 1; break
        else:
            pal.append(c); cnt.append(1)
    return sum(1 for n in cnt if n >= minpx)


def measure(med, m):
    med = med.astype(int)
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    mx, mn = med.max(-1), med.min(-1)
    r, g, b = med[..., 0], med[..., 1], med[..., 2]
    black = m & (mx < 0x30)
    low = np.argwhere(black)
    seed = tuple(low[low[:, 0].argmax()])
    tyre = comp(black, seed)
    ty, tx = np.nonzero(tyre)
    cy = ty.max()
    cx = tx[ty == cy].mean()
    tail = m & (r > 0x60) & (r > g + 0x40) & (r > b + 0x40) & (r <= 0x90)
    tly, tlx = np.nonzero(tail)
    tcx, tcy = tlx.mean(), tly.mean()
    ang = np.degrees(np.arctan2(cx - tcx, cy - tcy))  # + when top is left of contact
    # PCA on tyre pixels
    P = np.stack([tx - tx.mean(), ty - ty.mean()], 1).astype(float)
    w, v = np.linalg.eigh(P.T @ P)
    ax = v[:, w.argmax()]
    if ax[1] > 0:
        ax = -ax  # point up
    pca = np.degrees(np.arctan2(-ax[0], -ax[1]))  # + when top leans left
    hm = m.copy(); hm[y0 + 8:] = False
    hy, hx = np.nonzero(hm)
    hcx, hcy = hx.mean(), hy.mean()
    axis_x = cx + (hcy - cy) * (tcx - cx) / (tcy - cy)
    grey = m & (mx < 0x50) & (mx - mn < 0x20) & ~black
    shadow = grey.copy()
    shadow[:y1 - 16] = False
    sy, sx = np.nonzero(shadow)
    cols = med[m]
    rows = {y: (xs[ys == y].min(), xs[ys == y].max()) for y in range(y0, y1 + 1) if (ys == y).any()}
    lrow = [y for y, (a, _) in rows.items() if a == x0]
    rrow = [y for y, (_, bb) in rows.items() if bb == x1]
    hw = max(rows[y][1] - rows[y][0] + 1 for y in range(y0, y0 + 8) if y in rows)
    return dict(
        bbox=(x0 + X0, x1 + X0, y0 + Y0, y1 + Y0), w=x1 - x0 + 1, h=y1 - y0 + 1, px=int(m.sum()),
        contact=(round(cx + X0, 1), cy + Y0), tail=(round(tcx + X0, 1), round(tcy + Y0, 1)), tail_px=len(tlx),
        axis_deg=round(float(ang), 1), tyre_pca_deg=round(float(pca), 1), tyre_px=len(tx),
        tyre_rows=(ty.min() + Y0, ty.max() + Y0), tyre_cols=(tx.min() + X0, tx.max() + X0),
        helmet_c=(round(hcx + X0, 1), round(hcy + Y0, 1)), helmet_w8=hw, hang_off=round(float(hcx - axis_x), 1),
        left_extreme=(x0 + X0, [y + Y0 for y in lrow]), right_extreme=(x1 + X0, [y + Y0 for y in rrow]),
        shadow_bbox=(sx.min() + X0, sx.max() + X0, sy.min() + Y0, sy.max() + Y0) if len(sx) else None,
        shadow_px=len(sx), colours_tol24=ncolours(cols, 24), colours_tol40=ncolours(cols, 40),
        colours_tol32_ge4px=big_clusters(cols, 32, 4),
        rows={y + Y0: (a + X0, bb + X0) for y, (a, bb) in rows.items()})


if __name__ == '__main__':
    # self-check: synthetic upright bar sprite -> axis 0, tilted bar -> positive angle
    syn = np.full((H, W, 3), 200, np.uint8); sm = np.zeros((H, W), bool)
    syn[60:100, 70:74] = 10; sm[60:100, 70:74] = True         # tyre
    syn[50:56, 69:75] = (0x80, 0x10, 0x10); sm[50:56, 69:75] = True  # tail light
    sm[40:50, 68:76] = True                                   # body
    d = measure(syn, sm)
    assert abs(d['axis_deg']) < 1 and abs(d['tyre_pca_deg']) < 1, d
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    posedir = sys.argv[1]
    strip = os.environ.get('STRIP')
    for arg in [x for x in sys.argv[2:] if not x.startswith('--')]:
        name, _, src = arg.partition('=')
        if src.startswith('frame:'):
            a = np.memmap(strip, np.uint8, 'r', shape=(os.path.getsize(strip) // (H * W * 3), H, W, 3))
            med = np.array(a[int(src[6:])]); m = ink_fill(med)
        else:
            z = np.load(f'{posedir}/pose_{name}.npz'); med, m = z['med'], z['mask']
            if name in ('U', 'A3') and '--check' in sys.argv:
                f = ink_fill(med)
                print(f'check ink_fill vs stable mask {name}: IoU {(f & m).sum() / (f | m).sum():.3f}',
                      'bbox stable', measure(med, m)['bbox'], 'ink_fill', measure(med, f)['bbox'])
        d = measure(med, m)
        rows = d.pop('rows')
        print(name, d)
        np.save(f'{posedir}/rows_{name}.npy', np.array([(y, a, b) for y, (a, b) in rows.items()]))

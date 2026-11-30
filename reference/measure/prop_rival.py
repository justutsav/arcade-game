#!/usr/bin/env python3
"""Bounding box of one sprite (e.g. a rival) inside a hand-given search box.

Usage: python3 -I prop_rival.py f_XXXXXX.png x0 y0 x1 y1 [debug.png]
  (native frame from prop_frame.py; box inclusive-exclusive, native px)

Background colours = colours on the box border, clustered at tolerance 28.
Sprite mask = pixels farther than 28 (max channel diff) from every border
cluster, then the largest 8-connected blob.  So the box must be drawn on
plain road/grass around one sprite, not cutting through another sprite.
Prints bbox (x0, x1, y0, y1 inclusive), w, h, blob px.  The debug PNG (keep it
outside the project: it contains game pixels) shows the blob tinted, 4x.
"""
import sys
from collections import deque

import numpy as np
from PIL import Image

TOL = 28


def blob_bbox(crop):
    c = crop.astype(int)
    border = np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]])
    pal = []
    for p in border:
        if not any(np.abs(p - q).max() < TOL for q in pal):
            pal.append(p)
    far = np.ones(c.shape[:2], bool)
    for q in pal:
        far &= np.abs(c - q).max(-1) >= TOL
    best, seen = None, np.zeros_like(far)
    for s in map(tuple, np.argwhere(far)):
        if seen[s]:
            continue
        comp, q = [s], deque([s]); seen[s] = True
        while q:
            y, x = q.popleft()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < far.shape[0] and 0 <= xx < far.shape[1] and far[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True; comp.append((yy, xx)); q.append((yy, xx))
        if best is None or len(comp) > len(best):
            best = comp
    b = np.array(best)
    m = np.zeros_like(far); m[b[:, 0], b[:, 1]] = True
    return (b[:, 1].min(), b[:, 1].max(), b[:, 0].min(), b[:, 0].max()), m, len(pal)


if __name__ == '__main__':
    syn = np.full((40, 40, 3), 120, np.uint8); syn[10:30, 15:22] = (200, 30, 30)
    assert blob_bbox(syn)[0] == (15, 21, 10, 29)
    if len(sys.argv) < 6:
        sys.exit(__doc__)
    f = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
    x0, y0, x1, y1 = map(int, sys.argv[2:6])
    (a, b, c, d), m, npal = blob_bbox(f[y0:y1, x0:x1])
    print(f'{sys.argv[1].rsplit("/", 1)[-1]} box {x0},{y0},{x1},{y1}: bbox x {a + x0}-{b + x0} y {c + y0}-{d + y0}'
          f' w {b - a + 1} h {d - c + 1} px {m.sum()} bg_colours {npal}')
    if len(sys.argv) > 6:
        v = f[y0:y1, x0:x1].copy(); v[m] = (v[m] * 0.5 + np.array([0, 128, 0])).astype(np.uint8)
        Image.fromarray(np.concatenate([f[y0:y1, x0:x1], v], 1)).resize((2 * (x1 - x0) * 4, (y1 - y0) * 4), Image.NEAREST).save(sys.argv[6])

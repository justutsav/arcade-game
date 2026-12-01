#!/usr/bin/env python3
"""Bounding boxes of sprite blobs in native frames (crash sequences), from colour alone.

Usage: python3 -I crash_boxes.py NATIVE.npy X0 Y0 X1 Y1 FRAME [FRAME ...]
  NATIVE.npy  stack written by crash_native.py (scratch only)
  X0 Y0 X1 Y1 search window in native px (exclusive end); keep it clear of billboards and rivals
  FRAME       index inside the stack

A pixel is "sprite" when it is saturated (max - min channel > 70) or near-white (min channel > 215): the
rider's suit and the bike are saturated or white, the road and the sand/grass in the measured scenes are not.
Blobs are 8-connected; blobs closer than 2 px are merged (outlines break up sprites); blobs under 6 px are dropped.
Prints per frame: blob boxes as x0-x1 y0-y1 (inclusive) and w x h. Measured boxes are +-1 px (resampled video).
"""
import sys

import numpy as np


def blobs(mask, gap=2, min_px=6):
    # dilate by `gap` so nearby parts join, label 8-connected, then box the ORIGINAL pixels per label
    h, w = mask.shape
    dil = mask.copy()
    for dy in range(-gap, gap + 1):
        for dx in range(-gap, gap + 1):
            sh = np.zeros_like(mask)
            sh[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = mask[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
            dil |= sh
    lab = np.zeros((h, w), int)
    n = 0
    for y, x in zip(*np.nonzero(dil)):
        if lab[y, x]:
            continue
        n += 1
        stack = [(y, x)]
        lab[y, x] = n
        while stack:
            cy, cx = stack.pop()
            for ny in (cy - 1, cy, cy + 1):
                for nx in (cx - 1, cx, cx + 1):
                    if 0 <= ny < h and 0 <= nx < w and dil[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n
                        stack.append((ny, nx))
    out = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero((lab == k) & mask)
        if len(ys) >= min_px:
            out.append((xs.min(), xs.max(), ys.min(), ys.max(), len(ys)))
    return sorted(out)


def sprite_mask(fr):
    f = fr.astype(int)
    return ((f.max(2) - f.min(2)) > 70) | (f.min(2) > 215)


if __name__ == "__main__":
    # self-check: two separated rectangles on grey give two exact boxes
    t = np.full((40, 60, 3), 120, np.uint8)
    t[5:15, 4:20] = (220, 30, 30)
    t[20:31, 30:41] = (250, 250, 250)
    assert [b[:4] for b in blobs(sprite_mask(t))] == [(4, 19, 5, 14), (30, 40, 20, 30)]
    if len(sys.argv) < 7:
        sys.exit(__doc__)
    a = np.load(sys.argv[1], mmap_mode="r")
    x0, y0, x1, y1 = map(int, sys.argv[2:6])
    for i in map(int, sys.argv[6:]):
        bs = blobs(sprite_mask(a[i, y0:y1, x0:x1]))
        print(i, "  ".join(f"x{b[0] + x0}-{b[1] + x0} y{b[2] + y0}-{b[3] + y0} ({b[1] - b[0] + 1}x{b[3] - b[2] + 1}, {b[4]}px)" for b in bs))

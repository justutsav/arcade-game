#!/usr/bin/env python3
"""Label every video frame with the player pose by template matching.

Usage: python3 -I prop_poses.py STRIP.u8 OUTDIR NAME=FRAME [NAME=FRAME ...]

STRIP.u8   output of prop_strip.py (native window x 90..229, y 120..223)
NAME=FRAME a hand-picked frame showing pose NAME on plain road (seed).

Stage 1  seed mask = "ink" pixels of the seed frame (dark: max(RGB) < 70, or
         saturated red/blue) - these are sprite pixels on a plain grey road.
         Each seed is its own template and gets its own pose_<NAME>.npz
         (U.b turned out to be the mirrored upright, see 03-proportions.md).
Stage 2  every frame, every template, x shift dx in -2..2, y shift dy in -1..0:
         score = share of mask pixels whose colour is within 40 (max channel
         diff) of the template.  Best template wins if score >= 0.80.
         (A first run with dx -24..24, dy -3..3 on frames 0-3699 only ever
         picked dx=0, dy=0 for real seeds: the player sprite does not move,
         except off-road, where it jumps up 1 px for 2 of every 4 frames.)
Stage 3  per pose: median colour over up to 3000 matched frames spread over
         the whole video, and per-pixel stability = share of those frames
         within 30 of the median.  Final sprite mask = stability >= 0.85.
         Backgrounds differ between courses, so road pixels are not stable.

Writes OUTDIR/labels.npy (frame -> pose index, -1 none), OUTDIR/shift.npy
(dx, dy per frame), OUTDIR/score.npy, OUTDIR/pose_<NAME>.npz (median RGB,
stability, mask, window origin) and prints per-pose counts.
Everything written is derived from game frames: keep OUTDIR outside the project.
"""
import os
import sys

import numpy as np

H, W, X0, Y0 = 104, 140, 90, 120
TOL, THR = 40, 0.80


def ink(img):
    c = img.astype(np.int16)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return (c.max(-1) < 70) | ((r > g + 60) & (r > b + 60)) | ((b > r + 60) & (b > g + 20))


def shifted(img, dx, dy):
    """img moved by (dx, dy) pixels inside the same window, edges filled with 0."""
    out = np.zeros_like(img)
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    out[yd, xd] = img[ys, xs]
    return out


def main():
    strip, outdir = sys.argv[1], sys.argv[2]
    seeds = [s.split('=') for s in sys.argv[3:] if '=' in s]
    os.makedirs(outdir, exist_ok=True)
    N = os.path.getsize(strip) // (H * W * 3)
    a = np.memmap(strip, np.uint8, 'r', shape=(N, H, W, 3))
    temps = []  # (name, rgb, mask)
    for name, f in seeds:
        img = np.array(a[int(f)])
        m = ink(img)
        temps.append((name, img, m))
    # precompute shifted templates: list of (ti, dx, dy, idx_y, idx_x, rgb)
    cands = []
    for ti, (name, img, m) in enumerate(temps):
        for dy in (-1, 0):
            for dx in range(-2, 3):
                sm = shifted(m, dx, dy)
                if sm.sum() < 0.97 * m.sum():  # template slid off the window
                    continue
                yy, xx = np.nonzero(sm)
                cands.append((ti, dx, dy, yy, xx, shifted(img, dx, dy)[yy, xx].astype(np.int16)))
    labels = np.full(N, -1, np.int16)
    score = np.zeros(N, np.float32)
    shift = np.zeros((N, 2), np.int8)
    B = 500
    for s in range(0, N, B):
        blk = np.asarray(a[s:s + B]).astype(np.int16)
        best = np.zeros(len(blk), np.float32)
        for ti, dx, dy, yy, xx, rgb in cands:
            sc = (np.abs(blk[:, yy, xx] - rgb).max(-1) < TOL).mean(1)
            upd = sc > best
            best[upd] = sc[upd]
            labels[s:s + B][upd] = ti
            shift[s:s + B][upd] = (dx, dy)
        score[s:s + B] = best
    labels[score < THR] = -1
    np.save(f'{outdir}/labels.npy', labels)
    np.save(f'{outdir}/score.npy', score)
    np.save(f'{outdir}/shift.npy', shift)
    for ti, (name, _, m) in enumerate(temps):
        idx = np.nonzero(labels == ti)[0]
        print(f'{name}: {len(idx)} frames, seed ink px {m.sum()}, dx values {np.unique(shift[idx, 0]).tolist()[:12]}')
        if len(idx) < 5:
            continue
        # ponytail: one representative shift per pose (the most common); frames at other shifts are skipped
        dxs, dys = shift[idx, 0], shift[idx, 1]
        vals, cnts = np.unique(np.stack([dxs, dys], 1), axis=0, return_counts=True)
        dx, dy = vals[cnts.argmax()]
        idx = idx[(dxs == dx) & (dys == dy)]
        pick = idx[np.linspace(0, len(idx) - 1, min(3000, len(idx))).astype(int)]
        stack = np.asarray(a[np.sort(pick)])
        med = np.median(stack, axis=0).astype(np.uint8)
        stab = (np.abs(stack.astype(np.int16) - med).max(-1) < 30).mean(0)
        np.savez(f'{outdir}/pose_{name}.npz', med=med, stab=stab, mask=stab >= 0.85,
                 n=len(pick), dx=dx, dy=dy, x0=X0, y0=Y0, frames=pick)


if __name__ == '__main__':
    # self-check for shifted(): moving right by 2 then left by 2 restores the interior
    t = np.arange(H * W).reshape(H, W)
    assert (shifted(shifted(t, 2, 1), -2, -1)[1:-1, 2:-2] == t[1:-1, 2:-2]).all()
    main()

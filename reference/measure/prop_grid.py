#!/usr/bin/env python3
"""Fit the native pixel grid inside a 1028x720 video frame.

Usage: python3 -I prop_grid.py v_XXXXXX.png [more full-size frames]

For each axis, tries cell sizes s and offsets o and scores how much of the
gradient energy (|v[k+1]-v[k]|, summed over the other axis) falls on predicted
cell boundaries o + i*s (nearest integer gap). The best (s, o) gives the native
resolution = video_size / s. A grid that fills the whole frame has o ~ 0 and
s ~ 1028/320, 720/224.
"""
import sys

import numpy as np
from PIL import Image


def fit(energy, sizes, n_off=40):
    best = None
    tot = energy.sum()
    for s in sizes:
        for o in np.linspace(0, s, n_off, endpoint=False):
            b = np.round(o + np.arange(-1, len(energy) / s + 1) * s).astype(int) - 1
            b = b[(b >= 0) & (b < len(energy))]
            score = energy[np.unique(b)].sum() / tot / (len(np.unique(b)) / len(energy))
            if best is None or score > best[0]:
                best = (score, s, o)
    return best


if __name__ == "__main__":
    # self-check: synthetic 320x224 noise upscaled to 1028x720 must fit s=3.2125
    rng = np.random.default_rng(1)
    syn = np.array(Image.fromarray(rng.integers(0, 256, (224, 320), dtype=np.uint8)).resize((1028, 720), Image.NEAREST), float)
    sc, s, o = fit(np.abs(np.diff(syn, axis=1)).sum(0), np.arange(3.0, 3.4, 0.0025))
    assert abs(s - 1028 / 320) < 0.003, s
    for p in sys.argv[1:]:
        v = np.asarray(Image.open(p).convert("L"), float)
        ex = np.abs(np.diff(v, axis=1)).sum(0)  # energy between column k and k+1
        ey = np.abs(np.diff(v, axis=0)).sum(1)
        sx = fit(ex, np.arange(3.0, 3.4, 0.0025))
        sy = fit(ey, np.arange(3.0, 3.4, 0.0025))
        print(f"{p}: x cell {sx[1]:.4f} off {sx[2]:.2f} (score {sx[0]:.2f}) -> native W {1028 / sx[1]:.1f};"
              f" y cell {sy[1]:.4f} off {sy[2]:.2f} (score {sy[0]:.2f}) -> native H {720 / sy[1]:.1f}")

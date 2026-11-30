"""Background parallax: for each 8-row band between y=64 and the flat horizon (128), estimate the
horizontal scroll between consecutive sampled frames by 1-D cross-correlation of the band's
column profile (mean RGB per column, horizontal gradient), then sum it over the window.
Bands of one layer move together; different totals = different layers.
usage: python3 -I road_parallax.py VIDEO START DUR FPS"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402

video, start, dur, fps = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
BANDS = [(y, y + 8) for y in range(64, 128, 8)]
MAXS = 24  # max shift per step (px)
tot = np.zeros(len(BANDS))
conf = np.zeros(len(BANDS))
prev = None
n = 0
for _, a in frames(video, start, dur, fps):
    prof = [np.diff(a[y0:y1].astype(float).mean(axis=(0, 2))) for y0, y1 in BANDS]
    if prev is not None:
        for i, (p, q) in enumerate(zip(prev, prof)):
            if p.std() < 1 or q.std() < 1:
                continue  # flat band (plain sky): no texture to track
            best, bs = -1e9, 0
            for s in range(-MAXS, MAXS + 1):
                a1 = p[max(0, -s): len(p) - max(0, s)]
                b1 = q[max(0, s): len(q) - max(0, -s)]
                c = np.corrcoef(a1, b1)[0, 1]
                if c > best:
                    best, bs = c, s
            tot[i] += bs
            conf[i] += best
    prev = prof
    n += 1
assert n > 1
for (y0, y1), t, c in zip(BANDS, tot, conf):
    print(f"rows {y0}-{y1 - 1}: total shift {t:+.0f} px over {dur:.1f}s, mean corr {c / (n - 1):.2f}")

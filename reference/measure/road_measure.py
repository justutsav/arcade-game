"""Per-frame road geometry from native 320x224 frames of the reference video.

Streams the video through road_grab.frames (centre-of-native-pixel sampling) and writes one CSV
row per frame:
  t            video time (s)
  hz           horizon row = top row of the ground layer (see horizon())
  tipx         road centre x in the first rows below the horizon (vanishing-point x; centre = 160)
  slope,y0     straight-line fit of road width w(y) = slope * (y - y0) over every row where both
               road edges (rumble included) are on screen; y0 = row where the width reaches 0.
               Width, not edge position, is fitted: in this road model curves shift each row
               sideways but do not change its width, so curves do not spoil the fit (hills do).
  w223         fitted width at the bottom row y=223 (native px; the screen is 320 px wide)
  res, n       RMS residual (px) and inlier rows of that fit
  wmax_seen    widest row actually measured (both edges on screen)
  bands        ground light/dark runs between hz and 223 (screen-edge column)
  band_near, band_far   height (rows) of the lowest and highest complete band

Edge rule: walk in from each screen side; the edge is the first pixel that differs from the row's
ground colour (the colour at that screen side, if it belongs to the ground palette) by > 30 (sum of
RGB abs diff) for 4 pixels in a row. Sprites standing beside the road break single rows; the robust
fit drops them.

usage: python3 -I road_measure.py VIDEO START DUR FPS OUT.csv
"""
import csv, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402

Y0 = 80  # the HUD sits above this row in every frame checked


def palette(ai):
    """Ground colours: >= 10% of the screen-edge pixels (x=0, x=319) in rows 150..223.
    shortcut: when the road reaches the screen edge its colour joins the palette; frames hit by
    that give bad fits and are dropped by the residual filter in road_stats.py."""
    edge = np.concatenate([ai[150:224, 0], ai[150:224, 319]]) // 8
    vals, counts = np.unique(edge, axis=0, return_counts=True)
    return vals[counts >= 0.1 * len(edge)] * 8 + 4


def is_ground(pal, c):
    return bool((np.abs(pal - c).sum(1) <= 36).any())


def horizon(ai, pal):
    """First row from Y0 where 4 rows in a row show a ground-palette colour at either screen edge."""
    for y in range(Y0, 220):
        if all(is_ground(pal, ai[yy, 0]) or is_ground(pal, ai[yy, 319]) for yy in range(y, y + 4)):
            return y
    return None


def edge_from(row, g, side):
    d = np.abs(row - g).sum(1) > 30
    if side == "R":
        d = d[::-1]
    run = np.convolve(d.astype(int), np.ones(4, int), "valid") == 4
    idx = np.flatnonzero(run)
    if idx.size == 0 or idx[0] == 0:
        return None
    return int(idx[0]) if side == "L" else 319 - int(idx[0])


def robust_fit(pts, tol=2.5):
    """Theil-Sen line (median of pairwise slopes, robust to ~29% outliers such as sprite rows),
    then least-squares refits on the points within 4*tol, 2*tol, tol px of the current line."""
    if len(pts) < 10:
        return None
    y, x = np.array(pts, float).T
    dy = y[None, :] - y[:, None]
    m = dy > 0
    slope = np.median(((x[None, :] - x[:, None])[m]) / dy[m])
    icpt = np.median(x - slope * y)
    p = (slope, icpt)
    for t in (4 * tol, 2 * tol, tol):  # tighten step by step: sprite pairs bias the first slope
        keep = np.abs(x - np.polyval(p, y)) <= t
        if keep.sum() < 10:
            return None
        p = np.polyfit(y[keep], x[keep], 1)
    rms = float(np.sqrt(np.mean((np.polyval(p, y[keep]) - x[keep]) ** 2)))
    return p, rms, int(keep.sum())


def measure(a):
    ai = a.astype(int)
    pal = palette(ai)
    hz = horizon(ai, pal)
    out = dict(hz=hz, tipx=None, slope=None, y0=None, w223=None, res=None, n=0, wmax_seen=None,
               bands=None, band_near=None, band_far=None)
    if hz is None:
        return out
    W, tips = [], []
    for y in range(hz, 224):
        row = ai[y]
        if not (is_ground(pal, row[0]) and is_ground(pal, row[319])):
            continue
        xl, xr = edge_from(row, row[0], "L"), edge_from(row, row[319], "R")
        if xl is None or xr is None or xr < xl:
            continue
        if y <= hz + 3:
            tips.append((xl + xr) / 2)
        W.append((y, xr - xl + 1))
    if tips:
        out["tipx"] = round(float(np.median(tips)), 1)
    f = robust_fit(W)
    if f:
        p, rms, n = f
        out.update(slope=round(p[0], 3), y0=round(-p[1] / p[0], 1) if p[0] else None,
                   w223=round(np.polyval(p, 223), 1), res=round(rms, 2), n=n,
                   wmax_seen=max(w for _, w in W))
    col = 0 if sum(is_ground(pal, ai[y, 0]) for y in range(hz, 224)) >= sum(
        is_ground(pal, ai[y, 319]) for y in range(hz, 224)) else 319
    g = ai[hz:224, col, :]
    change = np.flatnonzero(np.abs(np.diff(g, axis=0)).sum(1) > 24) + 1
    runs = np.diff(np.concatenate(([0], change, [len(g)])))
    out["bands"] = len(runs)
    if len(runs) >= 3:  # first and last run can be cut by the horizon / screen bottom
        out["band_far"], out["band_near"] = int(runs[1]), int(runs[-2])
    return out


if __name__ == "__main__":
    video, start, dur, fps, outp = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    keys = ["t", "hz", "tipx", "slope", "y0", "w223", "res", "n", "wmax_seen",
            "bands", "band_near", "band_far"]
    n = 0
    with open(outp, "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        for t, a in frames(video, start, dur, fps):
            r = measure(a)
            r["t"] = round(t, 2)
            w.writerow(r)
            n += 1
    assert n > 0
    print(n, "rows ->", outp)

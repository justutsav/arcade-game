"""Where do the painted lines sit across the road, and how wide are they?
Uses only the clean straight/flat frames from road_measure.py output (racing time, horizon 128,
width fit residual < 1.5 px over >= 30 rows, zero-width row within 3 px of 126, bottom width > 480).
For rows 140..185 with both road edges found, marks pixels inside the road that differ from the
road colour (mode of the middle half) by > 40 and are low-saturation, and histograms the centre
of each such run (<= 10% of the road width) as a fraction of the road width (0 = left edge).
usage: python3 -I road_lanes.py VIDEO scan.csv stages.json"""
import csv, json, os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import road_measure as rm  # noqa: E402
from road_grab import frames  # noqa: E402

video, scan, stp = sys.argv[1], sys.argv[2], sys.argv[3]
st = json.load(open(stp))
rows = [r for r in csv.DictReader(open(scan))
        if any(a <= float(r["t"]) < b for _, _, a, b in st) and r["res"] and float(r["res"]) < 1.5
        and int(r["n"]) >= 30 and r["hz"] == "128" and abs(float(r["y0"]) - 126) <= 3 and float(r["w223"]) > 480]
hist, runs, nrow = np.zeros(40, int), [], 0
for r in rows:
    a = next(iter(frames(video, float(r["t"]), 1 / 60, 60)))[1].astype(int)
    pal = rm.palette(a)
    for y in range(140, 186):
        row = a[y]
        if not (rm.is_ground(pal, row[0]) and rm.is_ground(pal, row[319])):
            continue
        xl, xr = rm.edge_from(row, row[0], "L"), rm.edge_from(row, row[319], "R")
        if xl is None or xr is None or xr - xl < 80:
            continue
        w = xr - xl + 1
        seg = row[xl:xr + 1]
        rc = np.array(Counter(map(tuple, seg[w // 4:-w // 4] // 4 * 4)).most_common(1)[0][0])
        mark = (np.abs(seg - rc).sum(1) > 40) & ((seg.max(1) - seg.min(1)) < 48)
        d = np.diff(np.concatenate(([0], mark.astype(int), [0])))
        for s0, e0 in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            if e0 - s0 <= 0.1 * w:
                c = (s0 + e0) / 2 / w
                hist[min(39, int(c * 40))] += 1
                runs.append((c, (e0 - s0) / w))
        nrow += 1
tot = hist.sum()
print("frames", len(rows), "rows", nrow)
print("run centres (2.5% bins, share >= 1%):", " ".join(f"{i * 2.5:.1f}:{v / tot:.3f}" for i, v in enumerate(hist) if v / tot >= 0.01))
for lo, hi in [(0, 0.1), (0.1, 0.2), (0.2, 0.45), (0.45, 0.55), (0.55, 0.8), (0.8, 0.9), (0.9, 1.0)]:
    ws = [wd for c, wd in runs if lo <= c < hi]
    if ws:
        print(f"centre in [{lo},{hi}): n={len(ws)} width/road median {np.median(ws):.4f}")

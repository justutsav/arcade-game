"""Theme colours and road-marking proportions for one time window of the reference video,
aggregated over every sampled frame so passing sprites average out.

For each frame and each row y in hz+8 .. 175 (below the horizon, above the player bike) where both
screen edges show ground and both road edges are found (road_measure.edge_from):
  ground  = colour at the screen edges
  road    = most common colour of the middle half of the road span
  rumble  = run of one colour starting 1 px inside each road edge, if it differs from the road
            colour and is <= 20% of the road width (its length / road width is collected)
  line    = brighter, low-saturation runs inside the middle half (centre / lane lines)
Prints the top colours of each class with their share, the median rumble and line width as a
fraction of the road width, the most common number of line runs per row, and the sky colours.
usage: python3 -I road_theme.py VIDEO START DUR FPS LABEL
"""
import os, sys
from collections import Counter
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402
import road_measure as rm  # noqa: E402


def q(c):
    return "#%02x%02x%02x" % tuple(int(v) // 4 * 4 for v in c)


def run_len(row, x, step, c):
    n = 0
    while 0 <= x < 320 and np.abs(row[x] - c).sum() <= 24:
        n += 1
        x += step
    return n


def main():
    video, start, dur, fps, label = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    C = {k: Counter() for k in ("ground", "rumble", "road", "line", "sky_top", "sky_low")}
    rum_f, line_f, nlines, hzs = [], [], Counter(), []
    nf = 0
    for _, a in frames(video, start, dur, fps):
        ai = a.astype(int)
        pal = rm.palette(ai)
        hz = rm.horizon(ai, pal)
        nf += 1
        if hz is None:
            continue
        hzs.append(hz)
        C["sky_top"][q(ai[62, 160])] += 1
        C["sky_low"][q(ai[hz - 12, 5])] += 1
        for y in range(hz + 8, 176):
            row = ai[y]
            if not (rm.is_ground(pal, row[0]) and rm.is_ground(pal, row[319])):
                continue
            xl, xr = rm.edge_from(row, row[0], "L"), rm.edge_from(row, row[319], "R")
            if xl is None or xr is None or xr - xl < 40:
                continue
            w = xr - xl + 1
            C["ground"][q(row[0])] += 1
            C["ground"][q(row[319])] += 1
            mid = row[xl + w // 4: xr - w // 4]
            mq = Counter(q(c) for c in mid)
            road_c = mq.most_common(1)[0][0]
            C["road"][road_c] += 1
            rc = np.array([int(road_c[i:i + 2], 16) for i in (1, 3, 5)])
            for x0, step in ((xl, 1), (xr, -1)):
                n = run_len(row, x0, step, row[x0 + step])  # edge pixel may be a blend: start 1 in
                if np.abs(row[x0 + step] - rc).sum() > 40 and 1 <= n <= 0.2 * w:
                    C["rumble"][q(row[x0 + step])] += 1
                    rum_f.append((n + 1) / w)
            bright = (np.abs(mid - rc).sum(1) > 60) & ((mid.max(1) - mid.min(1)) < 48) & (mid.mean(1) > rc.mean())
            runs = np.diff(np.concatenate(([0], bright.astype(int), [0])))
            starts, ends = np.flatnonzero(runs == 1), np.flatnonzero(runs == -1)
            k = 0
            for s0, e0 in zip(starts, ends):
                if 1 <= e0 - s0 <= 0.12 * w:
                    C["line"][q(mid[s0])] += 1
                    line_f.append((e0 - s0) / w)
                    k += 1
            nlines[k] += 1
    assert nf > 0

    def top(c, n):
        tot = sum(c.values()) or 1
        return ", ".join(f"{k} {v / tot:.2f}" for k, v in c.most_common(n))
    print(f"[{label}] t={start:.0f}+{dur:.0f}s frames={nf} hz median={np.median(hzs) if hzs else None}")
    print("  sky_top:", top(C["sky_top"], 2), "| sky_low:", top(C["sky_low"], 2))
    print("  ground:", top(C["ground"], 3))
    print("  road:", top(C["road"], 3))
    print("  rumble:", top(C["rumble"], 3), "| rumble/road width median",
          f"{np.median(rum_f):.3f}" if rum_f else None, f"(n={len(rum_f)})")
    print("  line:", top(C["line"], 2), "| line/road width median",
          f"{np.median(line_f):.3f}" if line_f else None, f"(n={len(line_f)})",
          "| line runs in middle half per row:", dict(nlines.most_common(4)))


if __name__ == "__main__":
    main()

"""Band spacing in perspective terms: for each listed time, find ground colour-run boundaries in
column x=2 between rows 140 and 185 and collect the step of 1/(y - Y0) between neighbouring
boundaries (Y0 = 125.9, the zero-width row from road_measure fits). With y - Y0 = d*H/z, equal
steps of 1/(y - Y0) mean equal world lengths per colour run: step = run_length / (d*H).
usage: python3 -I road_bandstep.py VIDEO t1 [t2 ...]"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402

Y0 = 125.9
video, times = sys.argv[1], [float(t) for t in sys.argv[2:]]
steps = []
for t0 in times:
    a = next(iter(frames(video, t0, 1 / 60, 60)))[1]  # one frame per time
    g = a[140:186, 2].astype(int)
    b = np.flatnonzero(np.abs(np.diff(g, axis=0)).sum(1) > 24) + 141
    steps += list(-np.diff(1 / (b - Y0)))
s = np.array(steps)
print(f"frames={len(times)} steps={len(s)} min {s.min():.4f} p25 {np.percentile(s, 25):.4f} "
      f"median {np.median(s):.4f} p75 {np.percentile(s, 75):.4f} max {s.max():.4f}")

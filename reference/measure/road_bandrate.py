"""How fast do the light/dark ground bands stream past? Reads every video frame (60 fps) of a
window, takes the colour of one ground pixel (x, y) and counts colour flips (> 24 RGB-sum change).
flips per second = bands passing per second = speed / band world length.
usage: python3 -I road_bandrate.py VIDEO START DUR X Y"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402

video, start, dur, x, y = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
prev, flips, n = None, 0, 0
for _, a in frames(video, start, dur, 60):
    c = a[y, x].astype(int)
    if prev is not None and np.abs(c - prev).sum() > 24:
        flips += 1
    prev, n = c, n + 1
print(f"t={start}+{dur}s frames={n} pixel=({x},{y}) flips={flips} -> {flips / ((n - 1) / 60):.2f} flips/s")

"""Print run-length colour profiles of chosen rows of a native frame, e.g.
  y=166: #4ca44c x0-61(62) | #fcfcfc x62-67(6) | #707074 ...
Neighbouring pixels within 24 (sum of RGB abs diff) join one run; runs shorter than MINRUN px
are dropped (sprite noise). Used to read ground / rumble / road / line colours and widths by eye.
usage: python3 -I road_rle.py frame.png y1 [y2 ...]"""
import sys
import numpy as np
from PIL import Image

MINRUN = 2
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
for y in map(int, sys.argv[2:]):
    row, runs, s = a[y], [], 0
    for x in range(1, 321):
        if x == 320 or np.abs(row[x] - row[x - 1]).sum() > 24:
            if x - s >= MINRUN:
                c = row[s:x].mean(0).astype(int)
                runs.append("#%02x%02x%02x x%d-%d(%d)" % (*c, s, x - 1, x - s))
            s = x
    print(f"y={y}: " + " | ".join(runs))

"""Debug view (scratch only): native frame x2 with the horizon, the raw edge points and the
width-fit numbers from road_measure.py drawn on top, to check the measurement by eye.
usage: python3 -I road_overlay.py native.png out.png"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import road_measure as rm  # noqa: E402

a = np.asarray(Image.open(sys.argv[1]).convert("RGB"))
r = rm.measure(a)
ai = a.astype(int)
pal = rm.palette(ai)
im = Image.fromarray(a).resize((640, 448), Image.NEAREST)
d = ImageDraw.Draw(im)
if r["hz"] is not None:
    d.line([(0, 2 * r["hz"]), (639, 2 * r["hz"])], fill="yellow")
    for y in range(r["hz"], 224):
        for side, x0 in (("L", 0), ("R", 319)):
            if rm.is_ground(pal, ai[y, x0]):
                x = rm.edge_from(ai[y], ai[y, x0], side)
                if x is not None:
                    d.point([(2 * x, 2 * y), (2 * x + 1, 2 * y)], fill="magenta")
im.save(sys.argv[2])
print(sys.argv[1], r)

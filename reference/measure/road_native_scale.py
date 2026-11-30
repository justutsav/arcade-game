"""Find the native pixel grid of the game inside a video frame.
For each candidate native size (W,H) resize frame down (box) then back up (nearest) and measure
the mean abs error; the true native grid gives a clear minimum.
usage: python3 -I road_native_scale.py frame.png [frame2.png ...]"""
import sys
import numpy as np
from PIL import Image

def err(im, w, h):
    small = im.resize((w, h), Image.BOX)
    back = small.resize(im.size, Image.NEAREST)
    return np.abs(np.asarray(im, float) - np.asarray(back, float)).mean()

for f in sys.argv[1:]:
    im = Image.open(f).convert("L")
    ws = sorted(((err(im, w, 224), w) for w in range(300, 341)))[:3]
    hs = sorted(((err(im, 320, h), h) for h in range(204, 245)))[:3]
    print(f, "best widths (err,w):", [(round(e, 2), w) for e, w in ws], "best heights:", [(round(e, 2), h) for e, h in hs])

#!/usr/bin/env python3
"""Dump the player region of EVERY video frame, at native resolution, to a raw file.

Usage: python3 -I prop_strip.py VIDEO OUT.u8 [T0 T1]
  Native window: x 90..229, y 120..223 (140 x 104 native px, RGB), same
  centre-of-cell 2x2 median sampling as prop_frame.py.
  OUT.u8 is a flat uint8 array, shape (frames, 104, 140, 3); frame k of the
  file = video frame round(T0*60)+k.  Keep it OUTSIDE the project folder.
"""
import subprocess
import sys

import numpy as np

NW, NH, VW, VH = 320, 224, 1028, 720
X0, X1, Y0, Y1 = 90, 230, 120, 224          # native window [X0,X1) x [Y0,Y1)
SX, SY = VW / NW, VH / NH
cx = ((np.arange(X0, X1) + 0.5) * SX).astype(int)
cy = ((np.arange(Y0, Y1) + 0.5) * SY).astype(int)
VX0, VY0 = int(cx.min()) - 2, int(cy.min()) - 2    # video crop origin
VX1, VY1 = int(cx.max()) + 1, int(cy.max()) + 1
CW, CH = VX1 - VX0, VY1 - VY0
lx, ly = cx - VX0, cy - VY0

if __name__ == "__main__":
    video, out = sys.argv[1], sys.argv[2]
    rng = ["-ss", sys.argv[3], "-to", sys.argv[4]] if len(sys.argv) > 4 else []
    # rgb first: a crop on yuv420 silently rounds odd offsets to even (1 px shift)
    cmd = ["ffmpeg", "-v", "error", *rng, "-i", video, "-vf", f"format=rgb24,crop={CW}:{CH}:{VX0}:{VY0}",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    fs = CW * CH * 3
    n = 0
    with open(out, "wb") as f:
        while True:
            b = p.stdout.read(fs)
            if len(b) < fs:
                break
            v = np.frombuffer(b, np.uint8).reshape(CH, CW, 3)
            s = np.stack([v[np.ix_(ly + dy, lx + dx)] for dy in (-1, 0) for dx in (-1, 0)])
            f.write(np.median(s, axis=0).round().astype(np.uint8).tobytes())
            n += 1
    assert p.wait() == 0
    print(n, "frames", (n, Y1 - Y0, X1 - X0, 3))

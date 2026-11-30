#!/usr/bin/env python3
"""Extract frame(s) from the reference video and rescale to native 320x224 px.

Usage:
  python3 -I prop_frame.py VIDEO T OUTDIR [N]
    VIDEO  local copy of https://youtu.be/VtP_3ENHFVY (1028x720, 60 fps)
    T      start time in seconds (float) - frames are exact: ffmpeg decodes from
           the previous keyframe and drops frames before T
    OUTDIR where PNGs go (must be OUTSIDE the project folder: frames are game art)
    N      number of consecutive frames (default 1)

Writes OUTDIR/f_<frameindex>.png  (native 320x224, centre-sampled)
and     OUTDIR/v_<frameindex>.png  (full 1028x720 video frame, for checks).
frameindex = round(T*60) + k, i.e. the 60 fps video frame number.

Native mapping (see 03-proportions.md, section 1): the full 1028x720 frame is
the active game area; native pixel (i, j) covers video x in [i*SX, (i+1)*SX),
y in [j*SY, (j+1)*SY) with SX = 1028/320 = 3.2125, SY = 720/224 = 3.2143.
We take the median of the central 2x2 video pixels of each native cell, which
avoids the blurred cell borders left by scaling + AV1 compression.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

NW, NH = 320, 224
VW, VH = 1028, 720
FPS = 60


def native(v):
    """v: HxWx3 uint8 video frame (720x1028) -> 224x320x3 uint8 native frame."""
    assert v.shape[:2] == (VH, VW), v.shape
    sx, sy = VW / NW, VH / NH
    cx = ((np.arange(NW) + 0.5) * sx).astype(int)  # centre column of each cell
    cy = ((np.arange(NH) + 0.5) * sy).astype(int)
    # central 2x2 core: columns cx-1,cx ; rows cy-1,cy
    s = np.stack([v[np.ix_(cy + dy, cx + dx)] for dy in (-1, 0) for dx in (-1, 0)])
    return np.median(s, axis=0).round().astype(np.uint8)


def grab(video, t, outdir, n=1):
    os.makedirs(outdir, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", video,
           "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    fs = VW * VH * 3
    assert len(raw) == fs * n, f"got {len(raw) / fs} frames, wanted {n}"
    f0 = round(t * FPS)
    out = []
    for k in range(n):
        v = np.frombuffer(raw[k * fs:(k + 1) * fs], np.uint8).reshape(VH, VW, 3)
        Image.fromarray(v).save(os.path.join(outdir, f"v_{f0 + k:06d}.png"))
        p = os.path.join(outdir, f"f_{f0 + k:06d}.png")
        Image.fromarray(native(v)).save(p)
        out.append(p)
    return out


if __name__ == "__main__":
    # self-check: a synthetic native image upscaled like the video maps back exactly
    rng = np.random.default_rng(0)
    nat = rng.integers(0, 256, (NH, NW, 3), dtype=np.uint8)
    up = np.array(Image.fromarray(nat).resize((VW, VH), Image.NEAREST))
    assert (native(up) == nat).all(), "native() round-trip failed"
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    video, t, outdir = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    proj = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if os.path.realpath(outdir).startswith(proj):
        sys.exit("refusing: frames are game art and must not go into the project folder")
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    for p in grab(video, t, outdir, n):
        print(p)

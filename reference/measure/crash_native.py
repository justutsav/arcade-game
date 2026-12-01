#!/usr/bin/env python3
"""Extract a run of frames from ANY reference video and resample them to native 320x224 px.

Generalises prop_frame.py (which is fixed to the 1028x720 longplay) to other uploads.

Usage:
  python3 -I crash_native.py VIDEO T N OUTDIR [X0 Y0 AW AH] [--png STEP]
    VIDEO   local video file (an upload of the reference game; see 08-crash.md for ids)
    T       start time in seconds; N consecutive frames are decoded (exact, ffmpeg -ss before -i)
    OUTDIR  output folder; must be OUTSIDE the project (frames are game art)
    X0 Y0 AW AH  active game area inside the video frame in video px (default: the whole frame)
    --png STEP   also write every STEP-th native frame as n_<frame>.png

Writes OUTDIR/native_<f0>_<N>.npy  (N x 224 x 320 x 3 uint8), f0 = round(T * fps).
Native pixel (i, j) = median of the central 2x2 video pixels of its cell, as in prop_frame.py.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

NW, NH = 320, 224


def native(v, x0, y0, aw, ah):
    sx, sy = aw / NW, ah / NH
    cx = (x0 + (np.arange(NW) + 0.5) * sx).astype(int)
    cy = (y0 + (np.arange(NH) + 0.5) * sy).astype(int)
    s = np.stack([v[np.ix_(cy + dy, cx + dx)] for dy in (-1, 0) for dx in (-1, 0)])
    return np.median(s, axis=0).round().astype(np.uint8)


def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "json", video],
                         check=True, capture_output=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = map(int, s["r_frame_rate"].split("/"))
    return s["width"], s["height"], num / den


def grab(video, t, n, area=None):
    vw, vh, fps = probe(video)
    x0, y0, aw, ah = area or (0, 0, vw, vh)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", video, "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    fs = vw * vh * 3
    assert len(raw) == fs * n, f"got {len(raw) / fs} frames, wanted {n}"
    frames = np.stack([native(np.frombuffer(raw[k * fs:(k + 1) * fs], np.uint8).reshape(vh, vw, 3), x0, y0, aw, ah)
                       for k in range(n)])
    return frames, round(t * fps)


if __name__ == "__main__":
    # self-check: native noise upscaled nearest-neighbour into a bordered 1032x720 frame maps back exactly
    rng = np.random.default_rng(0)
    nat = rng.integers(0, 256, (NH, NW, 3), dtype=np.uint8)
    big = np.zeros((740, 1060, 3), np.uint8)
    big[10:730, 14:1046] = np.array(Image.fromarray(nat).resize((1032, 720), Image.NEAREST))
    assert (native(big, 14, 10, 1032, 720) == nat).all(), "native() round-trip failed"
    a = sys.argv[1:]
    step = None
    if "--png" in a:
        i = a.index("--png"); step = int(a[i + 1]); del a[i:i + 2]
    if len(a) < 4:
        sys.exit(__doc__)
    video, t, n, outdir = a[0], float(a[1]), int(a[2]), a[3]
    area = tuple(int(x) for x in a[4:8]) if len(a) >= 8 else None
    proj = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    if os.path.realpath(outdir).startswith(proj):
        sys.exit("refusing: frames are game art and must not go into the project folder")
    os.makedirs(outdir, exist_ok=True)
    frames, f0 = grab(video, t, n, area)
    np.save(os.path.join(outdir, f"native_{f0}_{n}.npy"), frames)
    if step:
        for k in range(0, n, step):
            Image.fromarray(frames[k]).save(os.path.join(outdir, f"n_{f0 + k:06d}.png"))
    print(os.path.join(outdir, f"native_{f0}_{n}.npy"), frames.shape)

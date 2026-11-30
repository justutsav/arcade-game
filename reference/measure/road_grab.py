"""Pull frames from the reference video and rescale them to the game's native 320x224 grid
by sampling the centre of each native pixel (video is 1028x720 = 3.2125 x 3.2143 per native px,
found with road_native_scale.py).
usage: python3 -I road_grab.py VIDEO START_S DUR_S FPS OUTDIR
writes OUTDIR/n_<time in centiseconds>.png (scratch only: these are game pixels, never put them in the project)."""
import os, subprocess, sys
import numpy as np
from PIL import Image

W, H, NW, NH = 1028, 720, 320, 224
XS = ((np.arange(NW) + 0.5) * W / NW).astype(int)
YS = ((np.arange(NH) + 0.5) * H / NH).astype(int)

def frames(video, start, dur, fps):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", video,
           "-vf", f"fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    k = 0
    while True:
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        a = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        yield start + k / fps, a[YS][:, XS]
        k += 1
    p.wait()

if __name__ == "__main__":
    video, start, dur, fps, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    os.makedirs(out, exist_ok=True)
    n = 0
    for t, a in frames(video, start, dur, fps):
        Image.fromarray(a).save(os.path.join(out, f"n_{round(t*100):06d}.png"))
        n += 1
    assert n > 0, "no frames decoded"
    print(n, "frames ->", out)

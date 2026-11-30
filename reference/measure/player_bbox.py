"""Measure the player rider+bike sprite in the reference longplay, at native 320x224.
Reads the video through ffmpeg (box-downscaled from 1028x720 to 320x224), finds the sprite as the
largest blob of non-road pixels in the bottom-centre box, and prints one CSV row per sampled frame:
t, x0, y0, x1, y1, w, h, n_pixels, mask_hash, dx (helmet-centre minus tyre-centre, px; <0 = leaning left).
Usage: python3 -I player_bbox.py VIDEO START_S DUR_S FPS > out.csv
Prints nothing about the art itself; the mask is only reduced to a bbox and a small hash."""
import subprocess, sys, hashlib
import numpy as np
from collections import deque

W, H = 320, 224
ROI = (96, 104, 224, 224)  # x0, y0, x1, y1 box the player sprite lives in

def frames(video, start, dur, fps):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", video,
           "-vf", f"fps={fps},scale={W}:{H}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    i = 0
    while True:
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield start + i / fps, np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(int)
        i += 1

def largest_blob(mask):
    seen = np.zeros_like(mask, bool)
    best = []
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        if seen[y, x]:
            continue
        q, blob = deque([(y, x)]), []
        seen[y, x] = True
        while q:
            cy, cx = q.popleft(); blob.append((cy, cx))
            for ny, nx in ((cy+1, cx), (cy-1, cx), (cy, cx+1), (cy, cx-1)):
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True; q.append((ny, nx))
        if len(blob) > len(best):
            best = blob
    return best

def measure(img):
    x0, y0, x1, y1 = ROI
    roi = img[y0:y1, x0:x1]
    # per-row road colour = median of the ROI row (the sprite covers under half of the 128-px row)
    bg = np.median(roi, axis=1)[:, None, :]
    mask = np.abs(roi - bg).sum(axis=2) > 60
    blob = largest_blob(mask)
    if not blob:
        return None
    b = np.array(blob)
    m = np.zeros_like(mask); m[b[:, 0], b[:, 1]] = True
    by0, bx0 = b.min(0); by1, bx1 = b.max(0)
    crop = m[by0:by1+1, bx0:bx1+1]
    # lean direction: centre of the top 10 rows (helmet) minus centre of the bottom 10 rows (tyre/shadow);
    # negative = top of the bike is left of its base = leaning/turning left
    cols = np.arange(crop.shape[1])
    head = (crop[:10] * cols).sum() / max(crop[:10].sum(), 1)
    base = (crop[-10:] * cols).sum() / max(crop[-10:].sum(), 1)
    return (bx0 + x0, by0 + y0, bx1 + x0, by1 + y0, bx1 - bx0 + 1, by1 - by0 + 1, len(blob),
            hashlib.md5(crop.tobytes()).hexdigest()[:8], round(head - base, 1))

if __name__ == "__main__":
    video, start, dur, fps = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
    print("t,x0,y0,x1,y1,w,h,n,hash,dx")
    for t, img in frames(video, start, dur, fps):
        r = measure(img)
        if r:
            print("%.3f,%s" % (t, ",".join(map(str, r))))

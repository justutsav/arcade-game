"""Check whether the left-lean player frames are pixel mirrors of the right-lean ones.
For each (left_time, right_time) pair: grab both frames at native 320x224, cut the player bbox found by
player_bbox.measure, flip the left one horizontally and compare with the right one.
Prints mask IoU (shape match) and mean RGB difference inside the shared mask (colour/livery match).
Usage: python3 -I mirror_check.py VIDEO tA1 tB1 [tA2 tB2 ...]  (pair a left-lean and a right-lean time;
a same-side pair gives the noise baseline)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import player_bbox as pb

def grab(video, t):
    img = next(pb.frames(video, float(t), 0.1, 10))[1]  # same 10 fps grid as player_bbox runs
    x0, y0, x1, y1 = pb.measure(img)[:4]
    crop = img[y0:y1 + 1, x0:x1 + 1]
    roi = img[y0:y1 + 1, pb.ROI[0]:pb.ROI[2]]
    bg = np.median(roi, axis=1)[:, None, :]
    return crop, np.abs(crop - bg).sum(axis=2) > 60

if __name__ == "__main__":
    v, ts = sys.argv[1], sys.argv[2:]
    for tl, tr in zip(ts[::2], ts[1::2]):
        cl, ml = grab(v, tl); cr, mr = grab(v, tr)
        if cl.shape != cr.shape:
            print(tl, tr, "different bbox", cl.shape, cr.shape); continue
        for name, a, ma in (("as-is", cl, ml), ("flipped", cl[:, ::-1], ml[:, ::-1])):
            both = ma & mr
            iou = both.sum() / (ma | mr).sum()
            diff = np.abs(a - cr)[both].mean()
            print(f"{tl} vs {tr} bbox {cr.shape[1]}x{cr.shape[0]} first frame {name:7s}: mask IoU {iou:.3f}, mean |RGB diff| in shared mask {diff:.1f}")

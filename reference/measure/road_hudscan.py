"""Store the HUD timer digits patch, the STAGE number patch and the SPEED value patch for every
sampled frame (native px boxes found by measuring HUD text bounding boxes: timer x138..165 y30..47,
stage number x76..103 y39..47, speed digits x248..271 y30..47), for reading them over time.
usage: python3 -I road_hudscan.py VIDEO START DUR FPS OUT.npz   (scratch only)"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from road_grab import frames  # noqa: E402

video, start, dur, fps, outp = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
T, TM, ST, SP = [], [], [], []
for t, a in frames(video, start, dur, fps):
    T.append(t); TM.append(a[30:48, 138:166].copy()); ST.append(a[39:48, 76:104].copy()); SP.append(a[30:48, 248:272].copy())
assert T
np.savez_compressed(outp, t=np.array(T), timer=np.array(TM), stage=np.array(ST), speed=np.array(SP))
print(len(T), "->", outp)

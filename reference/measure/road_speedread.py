"""Read the HUD speed value (km/h) from road_hudscan.py output. Like road_hudread.py, templates are
built at run time from the most frequent binarised glyph patterns (white text, min channel > 170)
and the label order below was assigned by eye from ASCII dumps for THIS video; the 10th most
frequent pattern is background noise and is skipped. Prints max speed and a value histogram.
usage: python3 -I road_speedread.py stages.json hud_0.npz [hud_1.npz ...]"""
import json, sys
from collections import Counter
import numpy as np

stages = json.load(open(sys.argv[1]))
T = np.concatenate([np.load(f)["t"] for f in sys.argv[2:]])
SP = np.concatenate([np.load(f)["speed"] for f in sys.argv[2:]]).astype(int)
m = SP.min(3) > 170
cells = [k[2:10, a:a + 8] for k in m for a in (0, 8, 16)]
c = Counter(g.tobytes() for g in cells if g.sum() > 3)
order = [2, 0, 1, 8, 7, 6, 5, 3, 9, None, 4]
tpl = [(lab, np.frombuffer(k, dtype=bool).reshape(8, 8)) for lab, (k, _) in zip(order, c.most_common(11)) if lab is not None]


def digit(g):
    if g.sum() <= 3:
        return None
    d, lab = min((int(np.sum(g != t)), lab) for lab, t in tpl)
    return lab if d <= 4 else -1


vals = []
for t, k in zip(T, m):
    if not any(a <= t < b for _, _, a, b in stages):
        continue
    ds = [digit(k[2:10, a:a + 8]) for a in (0, 8, 16)]
    if -1 in ds or ds[2] is None:
        continue
    v = int("".join(str(d) for d in ds if d is not None))
    vals.append((v, round(float(t), 2)))
vals.sort()
print("frames read:", len(vals), "max speed:", vals[-1], "top 5:", vals[-5:])
h = Counter(v // 10 * 10 for v, _ in vals)
print("histogram (10 km/h bins):", dict(sorted(h.items())))
print("share of racing frames >= 280:", round(sum(v >= 280 for v, _ in vals) / len(vals), 3),
      ">= 300:", round(sum(v >= 300 for v, _ in vals) / len(vals), 3))

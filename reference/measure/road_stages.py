"""Stage table from hud.csv (road_hudread.py output): checkpoints are found as upward jumps of
the HUD timer (>= +10 between samples 0.25 s apart), the race start as the first timer decrement,
the finish as the last timer change before the timer freezes. Prints one line per stage.
usage: python3 -I road_stages.py hud.csv"""
import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
t = [float(r["t"]) for r in rows]
tm = [int(r["timer"]) if r["timer"] else None for r in rows]
COURSES = [("Africa", 0, 240), ("Asia", 240, 610), ("Americas", 610, 1120), ("Europe", 1100, 1759)]
for name, lo, hi in COURSES:
    idx = [i for i in range(len(t)) if lo <= t[i] < hi and tm[i] is not None]
    first = idx[0]
    dec = next(i for i in idx if tm[i] < tm[first])
    last = max(j for k, j in enumerate(idx[1:], 1) if tm[j] != tm[idx[k - 1]])
    jumps = []
    for k in range(1, len(idx)):
        a, b = idx[k - 1], idx[k]
        if t[b] - t[a] <= 0.5 and tm[b] - tm[a] >= 10:
            jumps.append((t[b], tm[a], tm[b]))
    print(f"{name}: start timer {tm[first]}, first decrement at {t[dec]:.2f}s, finish (timer freezes) ~{t[last]:.2f}s at {tm[last]}")
    bounds = [t[dec]] + [j[0] for j in jumps] + [t[last]]
    for s in range(len(bounds) - 1):
        extra = f" | checkpoint: timer {jumps[s][1]} -> {jumps[s][2]} (+{jumps[s][2]-jumps[s][1]})" if s < len(jumps) else ""
        print(f"  stage {s+1:2d}: {bounds[s]:7.2f} -> {bounds[s+1]:7.2f}  dur {bounds[s+1]-bounds[s]:5.2f}s{extra}")

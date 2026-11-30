"""Summaries of road_measure.py output over racing time only (stage windows from road_stages.py).
usage: python3 -I road_stats.py scan.csv stages.json
stages.json = [[course, stage, t_start, t_end], ...] (made from road_stages.py output)."""
import csv, json, sys
import numpy as np

rows = list(csv.DictReader(open(sys.argv[1])))
stages = json.load(open(sys.argv[2]))


def where(t):
    for c, s, a, b in stages:
        if a <= t < b:
            return c, s
    return None


race = [r for r in rows if where(float(r["t"]))]
print("racing frames:", len(race), "of", len(rows))


def stat(name, v, ts=None):
    v = np.asarray(v, float)
    s = f"{name}: n={len(v)} min {v.min():.1f} p5 {np.percentile(v, 5):.1f} median {np.median(v):.1f} p95 {np.percentile(v, 95):.1f} max {v.max():.1f}"
    if ts is not None:
        s += f" | t(min)={ts[int(v.argmin())]} t(max)={ts[int(v.argmax())]}"
    print(s)


hz = [(float(r["t"]), int(r["hz"])) for r in race if r["hz"]]
stat("horizon row hz (all racing frames)", [h for _, h in hz], [t for t, _ in hz])
vals, cnt = np.unique([h for _, h in hz], return_counts=True)
print("  most common hz:", [(int(v), int(c)) for v, c in sorted(zip(vals, cnt), key=lambda x: -x[1])[:5]])

flat = [r for r in race if r["hz"] == "128" and r["res"] and float(r["res"]) < 1.5 and int(r["n"]) >= 30]
ts = [r["t"] for r in flat]
print("flat-road width fits (hz == 128, res < 1.5 px, >= 30 rows):", len(flat))
stat("  width at y=223 (px)", [float(r["w223"]) for r in flat], ts)
stat("  zero-width row y0", [float(r["y0"]) for r in flat], ts)
stat("  width slope (px per row)", [float(r["slope"]) for r in flat], ts)
stat("  widest row actually seen (px)", [float(r["wmax_seen"]) for r in flat], ts)

tip = [(r["t"], float(r["tipx"])) for r in race if r["tipx"]]
stat("road tip x (vanishing point x, all racing frames)", [x for _, x in tip], [t for t, _ in tip])
stat("|tip x - 160|", [abs(x - 160) for _, x in tip], [t for t, _ in tip])

fb = [r for r in race if r["hz"] == "128" and r["band_near"] and r["band_far"]]
stat("bands visible between horizon and bottom (flat)", [int(r["bands"]) for r in fb])

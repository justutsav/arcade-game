#!/usr/bin/env python3
"""Rider body dimensions from the ANSUR II (2012) public male data set.

Source data: Gordon et al. 2014, "2012 Anthropometric Survey of U.S. Army Personnel:
Methods and Summary Statistics", NATICK/TR-15/007. Public CSV:
https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv  (values in mm; weightkg in 0.1 kg)

Usage:  python3 -I anthro_ansur2.py /path/to/ANSUR_II_MALE_Public.csv
Prints mean / P5 / P50 / P95 in metres for the measures the bike+rider model uses,
plus derived segment lengths (differences of landmark heights, computed per subject).
"""
import csv
import statistics as st
import sys

RAW = [  # (csv column, meaning)
    ("stature", "stature (standing height)"),
    ("acromialheight", "shoulder (acromion) height, standing"),
    ("trochanterionheight", "hip (greater trochanter) height, standing"),
    ("lateralfemoralepicondyleheight", "knee (lateral femoral epicondyle) height"),
    ("lateralmalleolusheight", "ankle (lateral malleolus) height"),
    ("cervicaleheight", "C7 neck-base height, standing"),
    ("tragiontopofhead", "ear (tragion) to top of head, vertical"),
    ("acromionradialelength", "upper arm: acromion to radiale (elbow)"),
    ("radialestylionlength", "forearm: radiale to stylion (wrist)"),
    ("forearmcenterofgriplength", "elbow to centre of grip (fist)"),
    ("handlength", "hand length"),
    ("footlength", "foot length"),
    ("sittingheight", "sitting height (seat to top of head)"),
    ("eyeheightsitting", "eye height, sitting"),
    ("buttockkneelength", "buttock to front of knee, sitting"),
    ("kneeheightsitting", "knee height, sitting"),
    ("biacromialbreadth", "shoulder joint breadth (acromion to acromion)"),
    ("bideltoidbreadth", "shoulder breadth over deltoids (widest)"),
    ("hipbreadthsitting", "hip breadth, sitting"),
    ("chestdepth", "chest depth"),
    ("headlength", "head length (glabella to back of head)"),
    ("headbreadth", "head breadth"),
    ("headcircumference", "head circumference"),
]
DERIVED = [  # name, function of row (mm)
    ("thigh  = trochanterion - knee epicondyle", lambda r: r["trochanterionheight"] - r["lateralfemoralepicondyleheight"]),
    ("shank  = knee epicondyle - lateral malleolus", lambda r: r["lateralfemoralepicondyleheight"] - r["lateralmalleolusheight"]),
    ("trunk  = acromion - trochanterion (hip-to-shoulder)", lambda r: r["acromialheight"] - r["trochanterionheight"]),
    ("neck+head = stature - acromion (shoulder to crown)", lambda r: r["stature"] - r["acromialheight"]),
    ("hip-to-ear = stature - tragiontopofhead - trochanterion", lambda r: r["stature"] - r["tragiontopofhead"] - r["trochanterionheight"]),
]


def pct(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def main(path):
    with open(path, newline="", encoding="latin-1") as f:
        rows = [{k: float(r[k]) for k, _ in RAW + [("weightkg", "")]} for r in csv.DictReader(f)]
    assert len(rows) > 4000, f"expected ~4082 male subjects, got {len(rows)}"
    print(f"ANSUR II male public data, n = {len(rows)}  (metres)")
    print(f"{'measure':58s} {'mean':>7s} {'P5':>7s} {'P50':>7s} {'P95':>7s}")
    for name, fn in [(c, (lambda c: lambda r: r[c])(c)) for c, _ in RAW] + DERIVED:
        xs = [fn(r) / 1000.0 for r in rows]
        print(f"{name:58s} {st.mean(xs):7.3f} {pct(xs,5):7.3f} {pct(xs,50):7.3f} {pct(xs,95):7.3f}")
    w = [r["weightkg"] / 10.0 for r in rows]
    print(f"{'body mass (kg)':58s} {st.mean(w):7.1f} {pct(w,5):7.1f} {pct(w,50):7.1f} {pct(w,95):7.1f}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

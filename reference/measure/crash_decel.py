#!/usr/bin/env python3
"""Crash speed decay and distances, from HUD speed readouts read by eye (see 08-crash.md, section 3).

Readouts (km/h) are keyed by frame offset from the impact frame (first frame of the hard speed drop).
Usage: python3 -I crash_decel.py      (prints the figures quoted in 08-crash.md; self-checks run first)
"""
# MAME video flPaIeHwNLI, crash A1, impact = video frame 6807 (t 113.45 s); readouts every 5 frames by eye
A1 = {-1: 231, 2: 209, 7: 175, 12: 146, 17: 123, 22: 102, 27: 84, 32: 69, 37: 58, 42: 46, 47: 36, 52: 30,
      57: 24, 62: 18, 67: 12, 72: 6, 77: 1, 78: 0}  # 0 first shown on frame 6885 (+78)
# MAME video flPaIeHwNLI, crash A2, impact = video frame 9693 (t 161.55 s); readouts every 10 frames by eye
A2 = {-1: 211, 5: 172, 15: 120, 25: 83, 35: 56, 45: 34, 55: 23, 65: 11, 75: 0}
PPM = 47.17          # px per metre at the player's depth (06-targets.md)
HZ, HORIZON, F_CAMH = 60, 125.9, 317.0  # 06-targets.md: row = horizon + f*cam_h/depth


def interp(tab, f):
    ks = sorted(tab)
    if f <= ks[0]:
        return tab[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= f <= b:
            return tab[a] + (tab[b] - tab[a]) * (f - a) / (b - a)
    return tab[ks[-1]]


def travel_m(tab):
    """metres covered from the impact frame until the readout reaches 0 (1 frame = 1/60 s)."""
    return sum(interp(tab, f) / 3.6 / HZ for f in range(0, max(tab) + 1))


def depth_m(row):
    return F_CAMH / (row - HORIZON)


if __name__ == "__main__":
    assert abs(travel_m({0: 36, 60: 36}) - 10.17) < 0.01  # 36 km/h = 10 m/s, 61 frames
    assert abs(depth_m(222) - 3.299) < 0.001
    for name, t in (("A1", A1), ("A2", A2)):
        zero = min(f for f, v in t.items() if v == 0)
        first10 = (t[-1] - interp(t, 10)) / 11
        print(f"{name}: impact {t[-1]} km/h -> 0 at +{zero} frames ({zero / HZ:.2f} s); "
              f"mean drop over first 10 frames {first10:.1f} km/h per frame; camera travel {travel_m(t):.1f} m")
    # rider at rest in A1: box rows 154-166 (crash_boxes.py, frame 6974); bike at rest rows 131-135
    for what, row in (("A1 rider rest, bottom row 166", 166), ("A1 bike rest, bottom row 135", 135)):
        z = depth_m(row)
        print(f"{what}: depth {z:.2f} m, {z - depth_m(222):.2f} m ahead of the player's usual spot; "
              f"screen scale vs player depth {(row - HORIZON) / (222 - HORIZON):.3f}")

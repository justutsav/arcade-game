#!/usr/bin/env python3
"""Derive the demo's camera, road and lean targets from the measured reference figures.

Run:  python3 reference/measure/targets.py            (prints the derivation)
      python3 reference/measure/targets.py --check    (also asserts assets/roads/road.json matches)

Inputs are the audited figures of reference/02-road-and-course.md and reference/03-proportions.md.
Everything printed here is "computed" from those inputs plus the two modelling choices marked below.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ---- measured inputs (reference video, native 320 x 224) -------------------------------------------------
W, H = 320, 224
VANISH_ROW = 125.9        # row where the road width reaches zero (02, A1; lead recheck 125.95)
WIDTH_SLOPE = 5.23        # road width grows 5.23 px per row below VANISH_ROW (02, A1; lead recheck 5.227)
BAND_STEP = 0.0087        # colour-run boundaries step by this much in 1/(row - VANISH_ROW) (02, A4)
BAND_RATE = 28.2          # colour runs per second passing a fixed pixel at 280 km/h (02, A4; lead recheck 26.6)
CONTACT_EDGE = 222.0      # bottom edge of the player's tyre: sprite rows 151..221 (03, section 2)
SPRITE_TOP = 151.0        # top edge of the upright sprite
TYRE_TOP_ROW = 192.0      # first row of the visible rear tyre in the upright sprite (03, section 2)
TOP_SPEED_KMH, BOOST_KMH = 280, 324   # (02, C1)
TIP_SHIFT_PX = 98         # p95 sideways shift of the road tip in the hardest curves (02, A5)
FAR_ROW = 128             # first ground row: the road tip is cut there (02, A1)

# ---- modelling choices -------------------------------------------------------------------------------
# 1. The HUD speed is taken as real world speed. That fixes the depth scale.
# 2. Our bike is real-size: rear tyre outer diameter 0.636 m (04, sheet row 10). That fixes the focal length.
TYRE_OD = 0.636
HELMET_AHEAD = 1.00       # helmet top sits about 1.0 m ahead of the rear contact patch (04, sheet row 27)

v = TOP_SPEED_KMH / 3.6
band_m = v / BAND_RATE                               # length of one colour run
fH = band_m / BAND_STEP                              # focal length (px) x camera height (m)
player_z = fH / (CONTACT_EDGE - VANISH_ROW)          # camera to rear contact patch
# tyre top at depth player_z must land on TYRE_TOP_ROW:  VANISH + f*(camH - OD)/z = row, with f*camH = fH
f = (fH - (TYRE_TOP_ROW - VANISH_ROW) * player_z) / TYRE_OD
cam_h = fH / f
ppm = f / player_z
hfov = 2 * math.degrees(math.atan(W / 2 / f))
helmet_top = (fH - (SPRITE_TOP - VANISH_ROW) * (player_z + HELMET_AHEAD)) / f
road_w = WIDTH_SLOPE * cam_h
seg = band_m / 3
far_z = fH / (FAR_ROW - VANISH_ROW)
curve_max = 2 * TIP_SHIFT_PX / (f * far_z)           # rad per metre for the tip to move TIP_SHIFT_PX at far_z

out = {
    "band_m": band_m, "fH_px_m": fH, "player_z_m": player_z, "f_px": f, "cam_h_m": cam_h, "ppm": ppm,
    "hfov_deg": hfov, "helmet_top_m": helmet_top, "road_width_m": road_w, "segment_m": seg,
    "draw_distance_m": far_z, "draw_segments": far_z / seg,
    "curve_max_rad_per_m": curve_max, "curve_max_deg_per_segment": math.degrees(curve_max * seg),
    "top_speed_m_s": v, "boost_m_s": BOOST_KMH / 3.6,
}
for k, val in out.items():
    print(f"{k:28s} {val:.4f}")

# Sensitivity: with the lead's own band-rate recount (26.6 runs/s) instead of 28.2
band2 = v / 26.6
print(f"\nsensitivity, band rate 26.6: band {band2:.3f} m, player_z {band2 / BAND_STEP / (CONTACT_EDGE - VANISH_ROW):.3f} m "
      f"(depth scale +{(band2 / band_m - 1) * 100:.1f} %; screen-space figures unchanged)")

# ---- 3-D reading of the lean targets (modelled: rigid point rolled about the contact line) ---------------
# A point h metres above the road and y_a metres ahead of the contact, rolled by t: sideways h*sin(t), height h*cos(t).
def roll_from_point(x_in, up, h, y_a):
    depth = player_z + y_a
    from_x = math.degrees(math.asin(min(1.0, x_in * depth / (f * h))))
    cos_t = (up - fH / player_z + f * cam_h / depth) * depth / (f * h)
    from_up = math.degrees(math.acos(max(-1.0, min(1.0, cos_t))))
    return from_x, from_up

poses = json.loads((ROOT / "assets/source3d/poses.json").read_text())["targets"]["steps"]
print("\nstep  tail light -> roll (from x, from up, mean)   helmet -> lean (from x, from up, mean)")
for s_ in poses[1:]:
    tx, tu = roll_from_point(*s_["tail_light"], h=0.87, y_a=-0.30)
    hx, hu = roll_from_point(*s_["helmet"], h=1.25, y_a=1.00)
    print(f"{s_['step']}     {tx:5.1f} {tu:5.1f} {(tx + tu) / 2:5.1f}                     {hx:5.1f} {hu:5.1f} {(hx + hu) / 2:5.1f}")

# ---- sprite camera: the rider art is a flat (orthographic) view, not the road camera's close perspective -----------
# Evidence (all from the measured upright sprite, note 03): the shadow is 16 rows tall for a bike about 2.05 m long
# (note 04 sheet row 2); the widths in pixels divided by ppm give real-life sizes without any shrink with depth.
BIKE_LEN, SHADOW_ROWS, OUTLINE = 2.05, 16, 2
elev_from_shadow = math.degrees(math.asin(SHADOW_ROWS / (BIKE_LEN * ppm)))
ELEV = math.radians(10.0)                                  # chosen: rounds the shadow figure, fits the sprite height
print(f"\nsprite camera: elevation from the shadow {elev_from_shadow:.1f} deg; using {math.degrees(ELEV):.0f} deg, orthographic, {ppm:.2f} px/m")
rows = lambda h, y: ppm * (h * math.cos(ELEV) + y * math.sin(ELEV))    # rows above the contact for height h, y ahead
print(f"  upright sprite height with helmet top 1.34 m, 1.0 m ahead: {rows(1.34, 1.0):.1f} rows (target 71)")
print(f"  rear tyre top (0.636 m): {rows(TYRE_OD, 0):.1f} rows (target 30)")
print(f"  tail light height implied by 35.3 rows, 0.3 m behind the contact: {(35.3 / ppm + 0.3 * math.sin(ELEV)) / math.cos(ELEV):.3f} m")
print(f"  helmet centre height implied by 66.1 rows, 1.0 m ahead: {(66.1 / ppm - 1.0 * math.sin(ELEV)) / math.cos(ELEV):.3f} m")
for name, px in (("helmet", 13), ("shoulders", 24), ("elbows", 31), ("knees", 30), ("tail unit", 21), ("rear tyre", 12)):
    print(f"  {name:10s} {px:2d} px -> {(px - OUTLINE) / ppm:.3f} m without the 2 outline pixels")

def roll_ortho(x_in, up, h, y_a):
    from_x = math.degrees(math.asin(min(1.0, x_in / (ppm * h))))
    cos_t = (up / ppm - y_a * math.sin(ELEV)) / (h * math.cos(ELEV))
    return from_x, math.degrees(math.acos(max(-1.0, min(1.0, cos_t))))

print("step  tail light -> bike roll (from x, from up, mean)   helmet -> body lean (from x, from up, mean)   [orthographic]")
for s_ in poses[1:]:
    tx, tu = roll_ortho(*s_["tail_light"], h=0.813, y_a=-0.30)
    hx, hu = roll_ortho(*s_["helmet"], h=1.247, y_a=1.00)
    print(f"{s_['step']}     {tx:5.1f} {tu:5.1f} {(tx + tu) / 2:5.1f}                     {hx:5.1f} {hu:5.1f} {(hx + hu) / 2:5.1f}")

# ---- crash: speed after impact (reference/08-crash.md: 0 after 75-78 ticks; 6-7 km/h lost per tick at first; the
# camera travels 24-26.5 m from 211-231 km/h). Fit: v(t) = v0 * (1 - t/T)^n.
T_STOP, N_STOP = 78, 2.33
for v0_kmh in (231, 211):
    v0 = v0_kmh / 3.6
    dist = sum(v0 * (1 - t / T_STOP) ** N_STOP / 60 for t in range(T_STOP))
    first = v0_kmh * (1 - (1 - 1 / T_STOP) ** N_STOP)
    print(f"crash stop law from {v0_kmh} km/h: travel {dist:.1f} m (measured 26.5 / 24.0), first tick loses {first:.1f} km/h (measured 6.7 / 5.9)")

if "--check" in sys.argv:
    road = json.loads((ROOT / "assets/roads/road.json").read_text())
    cam, rd = road["camera"], road["road"]
    def close(a, b, tol): assert abs(a - b) <= tol, (a, b)
    close(cam["f_px"], f, 0.5); close(cam["cam_h_m"], cam_h, 0.01); close(cam["player_z_m"], player_z, 0.01)
    close(cam["ppm"], cam["f_px"] / cam["player_z_m"], 0.01); close(cam["horizon_y"], VANISH_ROW, 0.01)
    close(cam["horizon_y"] + cam["ppm"] * cam["cam_h_m"], CONTACT_EDGE, 0.2)        # contact edge lands on row 222
    close(2 * rd["half_width_m"], WIDTH_SLOPE * cam["cam_h_m"], 0.02)                 # road width law
    close(rd["segment_m"] * rd["band_segments"], band_m, 0.01)
    print("road.json matches the derivation")

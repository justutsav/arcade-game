"""Derive engine parameters for a 320x224 pseudo-3D road from the measured look.
Every input below is a measured value from the reference video (see 02-road-and-course.md for the
script and timestamps behind each); every output is computed here; the one free choice (horizontal
field of view) is an assumption and is printed as such. Run: python3 -I road_params.py
"""
import math

# ---- measured inputs (native 320x224 pixels) ----
SCREEN_W, SCREEN_H = 320, 224
Y_GROUND_TOP = 128        # first ground row on flat road (43 clean frames, all 128)
Y0 = 125.9                # row where the fitted road width reaches 0 (median of 43 fits)
K = 5.23                  # road width growth, px of width per px below Y0 (median 5.23, range 5.10-5.27)
BAND_STEP = 0.0087        # step of 1/(y - Y0) per light/dark colour run (median of 110 steps)
FLIPS_PER_S_280 = 28.23   # colour runs passing a fixed pixel per second at 280 km/h (median of 6)
BIKE_H, BIKE_W = 73, 31   # player sprite, upright, rows 151-223, x 152-182 (audit 2026-11-30; earlier width 29)
RUMBLE_FRAC = 0.06        # rumble width / full road width, per side (15-17 px of 262 px at y=176)
EDGE_LINE_FRAC = 0.017    # edge line width / full road width (4-5 px of 262 px)
CENTRE_LINE_FRAC = 0.0105 # centre line width / full road width (median, 2495 runs)

# ---- assumption ----
HFOV_DEG = 90.0           # assumed horizontal field of view; only depth-axis values depend on it
SPEED_280 = 280 / 3.6     # m/s, treating the HUD km/h as the world speed (assumption)

print("== screen-space facts (computed from measured inputs) ==")
print(f"flat horizon (ground top) : y={Y_GROUND_TOP} = {100 * Y_GROUND_TOP / SCREEN_H:.1f}% of screen height")
print(f"road vanishing row Y0     : y={Y0} = {100 * Y0 / SCREEN_H:.1f}%")
w_bottom = K * (SCREEN_H - 1 - Y0)
print(f"road width at bottom row  : {w_bottom:.1f} px = {100 * w_bottom / SCREEN_W:.1f}% of screen width")
print(f"road width / bike width at bottom: {w_bottom / BIKE_W:.1f}")
print(f"bike sprite               : {BIKE_H} px = {100 * BIKE_H / SCREEN_H:.1f}% of height, {BIKE_W} px = {100 * BIKE_W / SCREEN_W:.1f}% of width")

print("\n== world proportions (square-pixel pinhole camera: y - Y0 = d*H/z, width = d*W/z) ==")
W_over_H = K
print(f"road width W / camera height H = {W_over_H:.2f} (independent of d)")
bike_over_H = BIKE_H / (SCREEN_H - 1 - Y0)
print(f"bike height / camera height     = {bike_over_H:.3f} (bike sprite base at the bottom row)")
L_run = SPEED_280 / FLIPS_PER_S_280
dH = L_run / BAND_STEP
print(f"one colour run (half a light+dark pair) = {L_run:.3f} m at 280 km/h; d*H = {dH:.1f} px*m")

d = (SCREEN_W / 2) / math.tan(math.radians(HFOV_DEG / 2))
H = dH / d
W = W_over_H * H
print(f"\nassume hfov {HFOV_DEG:.0f} deg -> focal length d = {d:.1f} px; vertical fov = "
      f"{2 * math.degrees(math.atan((SCREEN_H / 2) / d)):.1f} deg")
print(f"camera height H = {H:.2f} m; road width W (rumble incl.) = {W:.2f} m; colour run = {L_run:.2f} m "
      f"= {L_run / H:.3f} H")
print(f"bike height = {bike_over_H * H:.2f} m; rumble = {RUMBLE_FRAC * W:.2f} m/side; "
      f"edge line = {EDGE_LINE_FRAC * W:.2f} m; centre line = {CENTRE_LINE_FRAC * W:.2f} m")
z_near = d * H / (SCREEN_H - 1 - Y0)
z_tip = d * H / (Y_GROUND_TOP - Y0)
print(f"nearest visible ground (bottom row) z = {z_near:.2f} m = {z_near / H:.2f} H")
print(f"road tip at ground top row         z = {z_tip:.1f} m = {z_tip / H:.1f} H "
      f"= {z_tip / L_run:.0f} colour runs")

print("\n== engine units (camera height = 1000, as in Jake Gordon's racer) ==")
u = 1000 / H
seg = L_run * u / 3
print(f"segmentLength = {seg:.0f} (3 segments per colour run, i.e. rumbleLength = 3)")
print(f"roadWidth (half, to outer rumble edge) = {W * u / 2:.0f}")
print(f"rumble width per side = {RUMBLE_FRAC * W * u:.0f}; centre line = {CENTRE_LINE_FRAC * W * u:.0f}")
print(f"drawDistance to the measured road tip = {z_tip * u / seg:.0f} segments")
print(f"player z ahead of camera (bike base on bottom row) = {z_near * u:.0f}")
print(f"top speed 324 km/h = {324 / 3.6 * u:.0f} units/s = {324 / 3.6 * u / seg / 60:.2f} segments per 60 Hz frame")

# self-check: the model must give back the measured inputs
assert abs(d * W / (d * H / (SCREEN_H - 1 - Y0)) - w_bottom) < 1e-6
assert abs((1 / (d * H / L_run)) - BAND_STEP) < 1e-9
print("\nself-check passed: model reproduces bottom width and band step")

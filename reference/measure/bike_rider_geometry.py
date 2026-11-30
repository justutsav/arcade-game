#!/usr/bin/env python3
"""Bike + rider geometry for the original late-1980s racer (reference/04-bike-rider-dimensions.md).

Run:  python3 -I bike_rider_geometry.py            (stdlib only, prints every table used in the doc)

Frame (Blender-style, metres): origin = rear tyre contact patch, +Y forward, +Z up, +X to the rider's right.
Every input below is MODELLED (chosen inside the sourced ranges in the doc) unless the comment says otherwise.
"""
import math

G = 9.81

# ---------------------------------------------------------------- tyres
def tyre_od(width_mm, aspect_pct, rim_in):
    """Outer diameter in metres from a metric tyre code like 170/60-17."""
    return (rim_in * 25.4 + 2 * width_mm * aspect_pct / 100.0) / 1000.0


# ---------------------------------------------------------------- rider (ANSUR II male P50, from anthro_ansur2.py)
THIGH, SHANK = 0.408, 0.418          # trochanterion-knee, knee-malleolus
TRUNK = 0.541                         # trochanterion -> acromion (hip-to-shoulder)
UPPER_ARM, FORE_GRIP = 0.335, 0.348   # acromion-radiale, elbow-to-grip-centre
SHOULDER_TO_EAR = 1.755 - 0.131 - 1.439  # stature - tragion-to-top - acromion height = 0.185
HEAD_L, HEAD_B = 0.200, 0.154
BIACROMIAL = 0.415

# ---------------------------------------------------------------- helmet (modelled: head + liner/shell, see doc)
HELMET_L, HELMET_W, HELMET_H = 0.30, 0.25, 0.29

# ---------------------------------------------------------------- bike contact points (modelled)
WHEELBASE = 1.40
SEAT = (0.0, 0.40, 0.78)        # seat surface under the rider (x, y, z): just ahead of the rear tyre
HIP_ABOVE_SEAT = 0.09           # hip joint above seat surface (guessed, not confirmed)
HIP_X = 0.09                    # half the hip-joint spacing (guessed, not confirmed)
PEG = (0.17, 0.45, 0.38)        # footpeg (right side), ball of foot on it; 0.05 m ahead of the seat point
ANKLE_FROM_PEG = (-0.12, 0.10)  # ankle relative to peg in (y, z): toes on peg, heel up (guessed)
KNEE_X = 0.19                   # knee against the tank side
GRIP = (0.25, 1.10, 0.85)       # clip-on grip centre (right side), 0.30 m behind the front contact patch
ELBOW_X = 0.31                  # elbow lateral position in the tuck (modelled)
SCREEN_TOP_Z = 1.10


def two_link(a, b, l1, l2, bend_sign):
    """2-D two-link IK in the (y, z) plane. Returns the middle joint; bend_sign picks the side."""
    dy, dz = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dy, dz)
    assert abs(l1 - l2) < d < l1 + l2, f"unreachable: d={d:.3f}, links {l1:.3f}+{l2:.3f}"
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    perp = math.sqrt(max(l1 * l1 - along * along, 0.0))
    uy, uz = dy / d, dz / d
    return (a[0] + uy * along - bend_sign * uz * perp, a[1] + uz * along + bend_sign * uy * perp)


def angle3(p, q, r):
    """Interior angle at q (degrees), 3-D points."""
    v1 = [a - b for a, b in zip(p, q)]
    v2 = [a - b for a, b in zip(r, q)]
    c = sum(a * b for a, b in zip(v1, v2)) / (math.sqrt(sum(a * a for a in v1)) * math.sqrt(sum(a * a for a in v2)))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def lateral_reach(full, side):
    """Side-plane length of a limb of 3-D length `full` whose ends differ laterally by `side`."""
    return math.sqrt(full * full - side * side)


def posture(trunk_deg, neck_ext_deg=40.0):
    """Tucked pose, right half of the body, 3-D points (x, y, z). trunk_deg = back angle above horizontal."""
    hip = (HIP_X, SEAT[1], SEAT[2] + HIP_ABOVE_SEAT)
    ankle = (PEG[0], PEG[1] + ANKLE_FROM_PEG[0], PEG[2] + ANKLE_FROM_PEG[1])
    ky, kz = max((two_link(hip[1:], ankle[1:], lateral_reach(THIGH, KNEE_X - HIP_X),
                           lateral_reach(SHANK, PEG[0] - KNEE_X), s) for s in (1, -1)), key=lambda p: p[0])
    knee = (KNEE_X, ky, kz)                                   # knee forward of the hip-ankle line
    t = math.radians(trunk_deg)
    shoulder = (BIACROMIAL / 2, hip[1] + TRUNK * math.cos(t), hip[2] + TRUNK * math.sin(t))
    ey, ez = min((two_link(shoulder[1:], GRIP[1:], lateral_reach(UPPER_ARM, ELBOW_X - shoulder[0]),
                           lateral_reach(FORE_GRIP, ELBOW_X - GRIP[0]), s) for s in (1, -1)), key=lambda p: p[1])
    elbow = (ELBOW_X, ey, ez)                                 # elbow below the shoulder-grip line
    n = math.radians(trunk_deg + neck_ext_deg)
    ear = (0.0, shoulder[1] + SHOULDER_TO_EAR * math.cos(n), shoulder[2] + SHOULDER_TO_EAR * math.sin(n))
    helmet_top = ear[2] + 0.131 + 0.05      # crown above ear (ANSUR tragion-to-top) + liner/shell on top (modelled)
    return dict(hip=hip, knee=knee, ankle=ankle, shoulder=shoulder, elbow=elbow, grip=GRIP, ear=ear,
                helmet_top=helmet_top,
                knee_angle=angle3(hip, knee, ankle),
                hip_angle=angle3(shoulder, hip, knee),
                elbow_angle=angle3(shoulder, elbow, GRIP),
                back_angle=trunk_deg)


# ---------------------------------------------------------------- cornering
def lean_ideal(v_kmh, r_m):
    v = v_kmh / 3.6
    return math.degrees(math.atan(v * v / (r_m * G)))


def lean_bike(a_over_g, t_crown, h_bike, m_bike, h_rider, m_rider, s_rider):
    """Bike roll (deg) that balances lateral accel a/g, with tyre crown radius t_crown and the rider's
    centre of mass shifted s_rider metres to the inside of the bike's centre plane (hang-off).
    Point masses. Round-section tyre: the bike rolls about the crown centre (height t), and the contact
    point stays directly below that centre, so the lever arm is measured from there."""
    want = a_over_g

    def ratio(phi):
        # combined CoM relative to contact point, in the road frame
        def com(h, s):
            # point at height h on centre plane, s inside, bike rolled by phi about the crown centre
            y = (h - t_crown) * math.sin(phi) + s * math.cos(phi)
            z = t_crown + (h - t_crown) * math.cos(phi) - s * math.sin(phi)
            return y, z
        yb, zb = com(h_bike, 0.0)
        yr, zr = com(h_rider, s_rider)
        m = m_bike + m_rider
        return ((m_bike * yb + m_rider * yr) / m) / ((m_bike * zb + m_rider * zr) / m)

    lo, hi = -0.5, 1.4
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ratio(mid) < want else (lo, mid)
    return math.degrees((lo + hi) / 2)


def rear_view(points, roll_deg, t_crown):
    """Rotate bike-frame points (x lateral, z up; inside = -x for a left turn) by the roll about the
    tyre crown centre (0, t). Returns road-frame (x, z) measured from the contact patch, which stays
    directly below the crown centre."""
    p = math.radians(roll_deg)
    out = {}
    for k, (x, z) in points.items():
        # roll to the left (inside = -x): rotate by +p about the crown centre (0, t)
        zx, zz = x, z - t_crown
        rx = zx * math.cos(p) - zz * math.sin(p)
        rz = zx * math.sin(p) + zz * math.cos(p) + t_crown
        out[k] = (rx, rz)
    return out


# ---------------------------------------------------------------- chase camera
def focal_px(vfov_deg, screen_h):
    return (screen_h / 2) / math.tan(math.radians(vfov_deg) / 2)


def sprite_px_level(d, h, vfov_deg, screen_h, z_top, dy_top=0.0):
    """Level camera (pitch 0, horizon placed with lens shift). Bottom = rear contact patch at depth d,
    top = point z_top high and dy_top further forward. Returns projected height in px."""
    f = focal_px(vfov_deg, screen_h)
    return h * f / d - (h - z_top) * f / (d + dy_top)


def solve_d_level(target_px, h, vfov_deg, screen_h, z_top, dy_top):
    lo, hi = 0.3, 200.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if sprite_px_level(mid, h, vfov_deg, screen_h, z_top, dy_top) > target_px else (lo, mid)
    return (lo + hi) / 2


def sprite_px_pitched(d, h, vfov_deg, screen_h, z_top, dy_top, look_y, look_z):
    """Camera at (0, -d, h) aimed at (look_y, look_z). Returns (height_px, top_row, bottom_row) rows from top."""
    f = focal_px(vfov_deg, screen_h)
    pitch = math.atan2(h - look_z, d + look_y)       # down angle of the optical axis

    def row(y, z):
        ang = math.atan2(h - z, d + y)                  # down angle of the ray to the point
        return screen_h / 2 + f * math.tan(ang - pitch)
    top, bot = row(dy_top, z_top), row(0.0, 0.0)
    return bot - top, top, bot


# ---------------------------------------------------------------- self-checks
def _checks():
    assert abs(tyre_od(120, 70, 17) - 0.5998) < 1e-4
    assert abs(tyre_od(170, 60, 18) - 0.6612) < 1e-4
    assert abs(lean_ideal(100, 100) - 38.2) < 0.1          # v=27.78 m/s: atan(771.6/981)=38.19
    f = focal_px(90, 224)
    assert abs(f - 112) < 1e-9
    assert abs(sprite_px_level(5, 2, 90, 224, 1.0) - 1.0 * 112 / 5) < 1e-9
    # pitched camera aimed level at the horizon reduces to the level case
    hpx, _, _ = sprite_px_pitched(5, 1.0, 90, 224, 1.0, 0.0, 1e9, 1.0)
    assert abs(hpx - 22.4) < 1e-3
    # no hang-off, zero-width tyre -> bike lean equals ideal lean
    assert abs(lean_bike(math.tan(math.radians(40)), 0.0, 0.55, 155, 0.9, 75, 0.0) - 40) < 0.01
    # by hand: one CoM at h=0.68, t=0.085, phi=45 -> 0.595 sin45 / (0.595 cos45 + 0.085) = 0.832 ~ tan 39.8
    assert abs(lean_bike(math.tan(math.radians(39.76)), 0.085, 0.68, 100, 0.68, 100, 0.0) - 45.0) < 0.1


def main():
    _checks()
    print("== Tyre outer diameters (m) ==")
    for code in [(110, 90, 16), (120, 70, 17), (110, 80, 18), (120, 90, 17), (130, 80, 17), (130, 80, 18),
                 (140, 70, 18), (160, 60, 17), (170, 60, 17), (170, 60, 18)]:
        print(f"  {code[0]}/{code[1]}-{code[2]}: OD {tyre_od(*code):.4f}  section height {code[0]*code[1]/100000:.4f}")

    print("\n== Ideal lean atan(v^2/(r g)) deg  [mu needed = v^2/(r g)] ==")
    radii = [20, 50, 100, 200, 400]
    print("  km/h " + "".join(f"{r:>14d}m" for r in radii))
    for v in [40, 60, 80, 100, 130, 160, 200, 250]:
        cells = []
        for r in radii:
            a = (v / 3.6) ** 2 / (r * G)
            cells.append(f"{math.degrees(math.atan(a)):6.1f} ({a:4.2f})" if a <= 1.6 else "      >58 (>1.6)")
        print(f"  {v:4d} " + "".join(f"{c:>15s}" for c in cells))

    print("\n== Bike roll needed vs ideal lean (tyre crown t=0.085, bike CoM 0.55 m/155 kg, rider CoM 0.95 m/75 kg) ==")
    for ideal in [20, 30, 40, 45, 50]:
        a = math.tan(math.radians(ideal))
        row = [lean_bike(a, 0.085, 0.55, 155, 0.95, 75, s) for s in (0.0, 0.10, 0.20, 0.30)]
        print(f"  ideal {ideal:2d}: rider shift 0/0.10/0.20/0.30 m -> bike roll " + " / ".join(f"{x:5.1f}" for x in row))

    print("\n== Tucked posture (right side, x lateral / y forward / z up) ==")
    for trunk in (10, 15, 20, 25, 30):
        p = posture(trunk)
        print(f"  back {trunk:2d} deg above horiz: knee {p['knee_angle']:5.1f}  hip {p['hip_angle']:5.1f}  "
              f"elbow {p['elbow_angle']:5.1f}  helmet top z {p['helmet_top']:.3f}")
    for name, back in (("riding", 20), ("full tuck", 10)):
        p = posture(back)
        print(f"  {name} pose (back {back}): " + ", ".join(f"{k}=({v[0]:.3f},{v[1]:.3f},{v[2]:.3f})"
                                                     for k, v in p.items() if isinstance(v, tuple)))
    p = posture(20)

    print("\n== Rear view at each lean stage (left turn; x<0 = inside; metres from the upright contact patch) ==")
    hc_z = p["helmet_top"] - HELMET_H / 2

    def rear_points(roll, shift, knee_out, k_upper):
        """Road-frame rear-view points. Lower body + bike roll with the bike (hips shifted `shift` m inside,
        inside knee pushed `knee_out` m further out and down); the upper body leans only k_upper*roll
        from vertical (Cycle World 1981: upper body 'relatively upright', eyes level)."""
        lower = rear_view({
            "hip_c": (-shift, p["hip"][2]),
            "in_knee": (-KNEE_X - knee_out, p["knee"][2] - 0.6 * knee_out),
            "out_knee": (KNEE_X - shift, p["knee"][2]),
            "tail_top": (0.0, 0.92),
            "rear_tyre_top": (0.0, tyre_od(170, 60, 17)),
        }, roll, 0.085)
        hx, hz = lower["hip_c"]
        u = math.radians(k_upper * roll)
        up, side = (math.sin(-u), math.cos(u)), (math.cos(u), math.sin(u))   # trunk axis, shoulder line
        sh_rise, head_rise = p["shoulder"][2] - p["hip"][2], hc_z - p["hip"][2]
        pts = {"helmet_c": (hx + up[0] * head_rise, hz + up[1] * head_rise),
               "in_shoulder": (hx + up[0] * sh_rise - side[0] * BIACROMIAL / 2, hz + up[1] * sh_rise - side[1] * BIACROMIAL / 2),
               "out_shoulder": (hx + up[0] * sh_rise + side[0] * BIACROMIAL / 2, hz + up[1] * sh_rise + side[1] * BIACROMIAL / 2)}
        pts.update(lower)
        return pts
    stages = [("steady", 0, 0.00, 0.00, 1.0), ("turn-in", 15, 0.12, 0.10, 0.8), ("mid", 30, 0.20, 0.22, 0.7),
              ("deep", 40, 0.22, 0.28, 0.65), ("knee-down", 47, 0.22, 0.28, 0.65)]
    for name, roll, shift, knee, k in stages:
        pts = rear_points(roll, shift, knee, k)
        print(f"  {name:9s} roll {roll:2d} (hip shift {shift:.2f}, knee out {knee:.2f}, upper body lean {k*roll:4.1f}):")
        print("      " + "  ".join(f"{n} ({x:+.2f},{z:.2f})" for n, (x, z) in pts.items()))
    lo, hi = 0.0, 80.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if rear_points(mid, 0.22, 0.28, 0.65)["in_knee"][1] > 0.0 else (lo, mid)
    print(f"  inside knee reaches the road at bike roll {lo:.1f} deg (modelled full hang-off pose)")

    print("\n== Chase camera, level camera + lens shift, screen 224 px tall ==")
    z_top, dy_top = p["helmet_top"], p["ear"][1]   # helmet top of the riding pose and how far ahead of the rear contact it is
    print(f"  object: rear contact patch (z=0) to helmet top z={z_top:.3f} m, {dy_top:.3f} m ahead of the contact patch")
    targets = [0.20, 0.25, 0.30, 0.35]
    print("  vfov  " + "".join(f"{int(t*100)}% ({t*224:.1f}px)".rjust(20) for t in targets) + "   [d metres; h for bottom row 208 with horizon row 72]")
    for vfov in (20, 25, 30, 40, 50, 60):
        f = focal_px(vfov, 224)
        cells = []
        for t in targets:
            # h depends on d; solve jointly: h = (208-72)*d/f  (contact patch at row 208, horizon at row 72)
            d = 5.0
            for _ in range(50):
                h = (208 - 72) * d / f
                d = solve_d_level(t * 224, h, vfov, 224, z_top, dy_top)
            h = (208 - 72) * d / f
            cells.append(f"d={d:5.2f} h={h:4.2f}")
        hfov = math.degrees(2 * math.atan(320 / 224 * math.tan(math.radians(vfov) / 2)))
        print(f"  {vfov:3d}   " + "".join(c.rjust(20) for c in cells) + f"   (hfov at 320x224: {hfov:4.1f})")
    print("  same targets, camera height fixed instead (h = 1.2 m), vfov 30: " + ", ".join(
        f"{int(t*100)}% d={solve_d_level(t*224, 1.2, 30, 224, z_top, dy_top):.2f}" for t in targets))

    print("\n== Chase camera, pitched look-at camera (aim at y=0.6, z=0.6), vfov 30 ==")
    print("  h\\d   " + "".join(f"{d:>16.1f}" for d in (3, 4, 5, 6, 8)))
    for h in (1.0, 1.5, 2.0, 2.5):
        cells = []
        for d in (3, 4, 5, 6, 8):
            px, top, bot = sprite_px_pitched(d, h, 30, 224, z_top, dy_top, 0.6, 0.6)
            cells.append(f"{px:5.1f}px {100*px/224:4.1f}%")
        print(f"  {h:3.1f}  " + "".join(c.rjust(16) for c in cells))


if __name__ == "__main__":
    main()

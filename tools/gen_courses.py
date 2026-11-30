#!/usr/bin/env python3
"""Writes assets/maps/<course id>.json for the three courses (CONTRACT.md section 4).

The road layout is a hand-written list of sections per course; scenery rules, checkpoints, time limit and bonus are
derived from it. Run `node tools/track_check.js` afterwards. Re-running overwrites the three files.
"""
import json
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEG = json.load(open(ROOT / "assets/roads/road.json"))["road"]["segment_m"]
M = lambda m: max(1, round(m / SEG))  # metres -> segments


# ---- road sections -------------------------------------------------------------------------------------------
def st(n, hill=0):
    return {"len": [0, n, 0], "hill": hill}


def bd(c, hold, hill=0, ent=None, lv=None):
    e = ent or max(15, round(abs(c) * 130))
    return {"len": [e, hold, lv or e], "curve": c, "hill": hill}


def sw(c, hold, hill=0):  # long sweeper: slow ease in and out
    return bd(c, hold, hill, ent=60, lv=60)


COURSES = {}

# Every course follows the reference figures of note 02 A5 (reference/06-targets.md section 2): long hard bends whose
# hold outlasts the draw distance (164 segments) so the road tip swings up to about 98 px, flat stretches longer than
# the draw distance (ground top on row 128), and a few long climbs and drops that move the ground top to rows 86-159.
# Bends alternate so the heading stays within about +-80 degrees (the route never crosses itself). Stages ~2.3 km.

# Easy: wide-open causeway, slightly gentler bends (0.40 at most to the left), longer straights.
COURSES["coral-causeway"] = dict(
    order=1, name="Coral Causeway", theme="coral-causeway", slack=1.30, seed=11,
    sections=[
        st(200), bd(-0.36, 150), st(200), bd(0.44, 320, 72), st(220, -10), bd(-0.40, 340, 8),
        st(150, -20), sw(0.25, 160, -20), bd(-0.30, 140), st(160, 12), bd(0.44, 300, 8),
        st(120, 15), bd(-0.36, 300, 15), sw(-0.2, 30, -10), sw(0.2, 30), bd(0.30, 150, -44), st(100),
        bd(-0.36, 170), bd(0.44, 310, 10), st(250, -12), bd(-0.40, 320, 20), st(150, 20), bd(0.30, 140),
        bd(-0.30, 140), sw(0.2, 30, 10), sw(-0.2, 30), bd(0.44, 300), st(150, -20), bd(-0.36, 150, -26), st(250),
    ])

# Medium: rolling ridge road, hard bends both ways, a long climb and a long drop.
COURSES["maple-ridge"] = dict(
    order=2, name="Maple Ridge", theme="maple-ridge", slack=1.25, seed=22,
    sections=[
        st(200), bd(-0.40, 140), st(150), bd(0.44, 330, 72), st(180, -10), bd(-0.40, 350, 8),
        st(120, -15), bd(0.30, 130, -20), bd(-0.33, 130), st(160, 12), bd(0.44, 320, 8),
        st(100, 20), bd(-0.40, 340, 20), sw(-0.2, 20, -10), sw(0.2, 20), bd(0.33, 140, -44), bd(-0.36, 150),
        bd(0.44, 330, 10), st(200, -12), bd(-0.40, 330, 25), st(120, 20), bd(0.33, 130), bd(-0.33, 130),
        sw(0.2, 20, 10), sw(-0.2, 20), bd(0.44, 320), st(140, -20), bd(-0.36, 160, -26), st(250),
    ])

# Hard: night mountain pass, the hardest bends both ways back to back, steep climbs and drops, short straights.
COURSES["aurora-pass"] = dict(
    order=3, name="Aurora Pass", theme="aurora-pass", slack=1.20, seed=33,
    sections=[
        st(200), bd(-0.40, 150), st(120), bd(0.44, 340, 64), st(150, -10), bd(-0.44, 330, 8),
        st(100, -15), bd(0.36, 130, -22), bd(-0.36, 130), st(150, 12), bd(0.44, 340, 8),
        st(100, 25), bd(-0.44, 330, 20), sw(-0.2, 10, -10), sw(0.2, 10), bd(0.36, 140, -44), bd(-0.40, 140),
        bd(0.44, 340, 10), st(180, -12), bd(-0.44, 320, 25), st(100, 20), bd(0.36, 130), bd(-0.36, 130),
        sw(0.2, 10, 10), sw(-0.2, 10), bd(0.44, 330), st(120, -18), bd(-0.40, 160, -28), st(250),
    ])


# ---- scenery -------------------------------------------------------------------------------------------------
class Scenery:
    def __init__(self, theme, sections, n, seed):
        self.theme, self.n, self.rnd, self.rules = theme, n, random.Random(seed), []
        self.start, self.corners, self.straights, p = [], [], [], 0
        for s in sections:
            e, h, l = s["len"]
            self.start.append(p)
            if abs(s.get("curve", 0)) >= 0.2:
                self.corners.append((p, e, h, l, 1 if s["curve"] > 0 else -1))
            if "curve" not in s and h >= 150:
                self.straights.append((p, p + h))
            p += e + h + l
        self.holes = []  # (lo, hi) segment ranges kept clear of rows (gantries)

    def add(self, obj, side, off, every, a, b):
        a, b = max(0, a), min(self.n - 1, b)
        if a <= b:
            r = {"object": f"{self.theme}/{obj}", "side": side, "offset_m": off, "every": every, "from": a, "to": b}
            self.rules.append(r)

    def one(self, obj, side, off, at):
        self.add(obj, side, off, 1, at, at)

    def row(self, obj, side, off, every, a, b, holes=()):
        """A regular row from a to b, split around the holes so no object sits under a gantry."""
        cuts, lo = sorted(list(self.holes) + list(holes)), a
        for h0, h1 in cuts + [(b + 1, b + 1)]:
            if h0 > lo:
                self.add(obj, side, off, every, lo, min(b, h0 - 1))
            lo = max(lo, h1 + 1)

    def cluster(self, obj, at, count, offs, spread, sides=("left", "right")):
        for i in range(count):
            self.one(obj, self.rnd.choice(sides), self.rnd.choice(offs), at + i * spread + self.rnd.randint(0, 2))

    def scatter(self, obj, a, b, gap, count, offs, spread=4, sides=("left", "right")):
        at = a
        while at < b:
            self.cluster(obj, at, self.rnd.randint(*count), offs, spread, sides)
            at += self.rnd.randint(*gap)

    def outside(self, sign):  # outside of a bend: left for a right turn
        return "left" if sign > 0 else "right"

    def corner_rows(self, obj, count, every, off):
        for p, e, h, l, sg in self.corners:
            a = p + e // 2
            while a < p + e + h:
                # the sign's arrow points into the turn: the "_l" sprite is the left-pointing one
                self.add(obj + ("_l" if sg < 0 else ""), self.outside(sg), off, every, a, a + every * (count - 1))
                a += 100


def build(c, sections):
    n = sum(sum(s["len"]) for s in sections)
    # checkpoints: middle of the straight nearest to 1/3 and 2/3 of the course
    straights, p = [], 0
    for s in sections:
        e, h, l = s["len"]
        if "curve" not in s and h >= 100:
            straights.append((p + 20, p + e + h + l - 20))
        p += e + h + l
    # checkpoints: the point of a straight nearest to 1/3 and 2/3 of the course
    cps = [min((min(max(n * k // 3, a), b) for a, b in straights), key=lambda m: abs(m - n * k / 3)) for k in (1, 2)]
    sc = Scenery(c["theme"], sections, n, c["seed"])
    sc.holes = [(g - 3, g + 3) for g in [12, *cps, n - 1]]
    t = c["theme"]
    if t == "coral-causeway":
        coral(sc, n, cps)
    elif t == "maple-ridge":
        maple(sc, n, cps)
    else:
        aurora(sc, n, cps)
    # themed gates (art direction 7.4): START at the grid, CHECK at each checkpoint, GOAL on the last segment
    common = [{"object": f"{t}/gantry", "x_m": 0, "every": 1, "from": 12, "to": 12},
              {"object": f"{t}/goal", "x_m": 0, "every": 1, "from": n - 1, "to": n - 1}]
    common += [{"object": f"{t}/checkpoint", "x_m": 0, "every": 1, "from": k, "to": k} for k in cps]
    # time limit: stage 1 at an average 230 km/h with slack; the bonus is stage 2 the same way
    v = 230 / 3.6
    stage = lambda a, b: (b - a) * SEG / v * c["slack"]
    return n, cps, common + sc.rules, round(stage(0, cps[0])), round(stage(cps[0], cps[1]))


def billboards(sc, obj, side, off, n, cps):
    sc.row(obj, side, off, M(500), M(300), n - 40, holes=[(k - 30, k + 30) for k in cps])
    for k in cps:  # doubled before checkpoints
        sc.one(obj, side, off, k - M(60))
        sc.one(obj, side, off, k - M(130))


def coral(sc, n, cps):
    sc.row("beacon_bollard", "both", 2.0, M(20), 0, n - 1)
    sc.scatter("palm_lean", 30, n - 200, (M(60), M(120)), (2, 3), (6, 9, 13), spread=6)
    for a in range(M(150), n - 200, M(150)):
        sc.one("nav_buoy", "left" if (a // M(150)) % 2 else "right", 12, a)
    for a in range(M(180), n - 200, M(330)):
        sc.one("stilt_hut", "left", 20, a)
    sc.corner_rows("chevron_board", 5, 9, 3.0)
    billboards(sc, "billboard_kestrel", "right", 8.0, n, cps)
    sc.one("lighthouse", "left", 25, cps[1] - M(250))
    for g in [12, *cps]:  # pennant rows: six poles for the 60 m after the start and each checkpoint
        sc.add("flag_pole", "both", 1.2, M(10), g + 8, g + 8 + 5 * M(10))


def maple(sc, n, cps):
    sc.scatter("maple_tree", 20, n - 150, (M(50), M(90)), (2, 4), (8, 11, 15, 19), spread=5)
    for a in range(M(80), n - 150, M(75)):  # single pairs between the maple clusters
        sc.one("birch_pair", sc.rnd.choice(["left", "right"]), sc.rnd.choice([6, 9, 12]), a + sc.rnd.randint(0, 20))
    for lo, hi in sc.straights:  # dry stone wall runs of 12 pieces on straights, on one side then the other
        side = "left"
        a = lo + 20
        while a + 12 * 6 < hi - 10:
            sc.row("stone_wall", side, 6.0, 6, a, a + 11 * 6)
            side = "right" if side == "left" else "left"
            a += 12 * 6 + 40
    for a in range(M(400), n - 150, M(700)):
        sc.one("red_barn", "left", 30, a)
    for a in range(M(150), n - 150, M(200)):
        sc.add("hay_bale", "right", 12, 3, a, a + 3 * sc.rnd.randint(2, 4))
    sc.corner_rows("wood_fence_sign", 4, 9, 3.0)
    billboards(sc, "billboard_novabrake", "right", 9.0, n, cps)
    sc.one("water_tower", "left", 25, n // 2)


def aurora(sc, n, cps):
    # tunnel on a straight of the middle stage, village on the last stage's longest straight
    mid = [s for s in sc.straights if cps[0] < s[0] < cps[1] and s[1] - s[0] >= 140] or sc.straights
    t0 = mid[len(mid) // 2][0] + 5
    tunnel = (t0, t0 + M(120))
    last = [s for s in sc.straights if s[0] > cps[1]]
    v0, v1 = max(last, key=lambda s: s[1] - s[0])
    sc.row("snow_pole", "both", 1.0, M(25), 0, n - 1, holes=[tunnel])
    sc.scatter("pine", 30, n - 150, (M(60), M(100)), (3, 6), (10, 14, 18, 22, 25), spread=4)
    for a in range(M(300), n - 150, M(600)):
        sc.one("chalet", "right", 22, a)
    p0 = cps[0] - M(300)  # the lift line: 7 pylons every 90 m, one 600 m stretch
    sc.add("lift_pylon", "left", 14, M(90), p0, p0 + 6 * M(90))
    for p, e, h, l, sg in sc.corners:  # snow bank runs of 10 on the outside of each corner
        sc.add("snow_bank", sc.outside(sg), 5.0, 7, p + e // 2, p + e // 2 + 9 * 7)
    sc.row("lantern_post", "both", 2.0, M(60), v0, v1)
    billboards(sc, "billboard_arcwire", "left", 8.0, n, cps)
    # the arch spans the road, so it is one centred object per 12 m, not a pair
    sc.rules.append({"object": "aurora-pass/ice_arch", "x_m": 0, "every": M(12), "from": tunnel[0], "to": tunnel[1]})


# ---- output --------------------------------------------------------------------------------------------------
def fmt_rule(r):
    return json.dumps({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()}, separators=(", ", ": "))


def clean(s):
    o = {"len": s["len"]}
    if s.get("curve"):
        o["curve"] = s["curve"]
    if s.get("hill"):
        o["hill"] = s["hill"]
    return o


def write(cid, c):
    n, cps, rules, limit, bonus = build(c, c["sections"])
    lines = ['{', f'  "id": "{cid}", "order": {c["order"]}, "name": "{c["name"]}", "theme": "{c["theme"]}",',
             f'  "time_limit_s": {limit}, "checkpoint_bonus_s": {bonus},',
             '  "sections": [', ",\n".join("    " + json.dumps(clean(s), separators=(", ", ": ")) for s in c["sections"]),
             '  ],', '  "scenery": [', ",\n".join("    " + fmt_rule(r) for r in rules), '  ],',
             f'  "checkpoints": {json.dumps(cps)},',
             '  "rivals": {"count": %d, "min_kmh": %d, "max_kmh": %d}' % ((10, 170, 235), (12, 180, 245), (14, 190, 255))[c["order"] - 1],
             '}']
    (ROOT / f"assets/maps/{cid}.json").write_text("\n".join(lines) + "\n")
    print(f"{cid}: {n} segments, checkpoints {cps}, time_limit {limit}, bonus {bonus}, {len(rules)} rules")


if __name__ == "__main__":
    for cid, c in COURSES.items():
        write(cid, c)

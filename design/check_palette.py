#!/usr/bin/env python3
"""Validate design/palette.json and run the colour-contrast check.

Usage: python3 design/check_palette.py [path/to/palette.json]
Exit code 1 if a key is missing, a hex is malformed, or a pair is flagged as blending.

Metrics (both computed here, no outside data):
- redmean: weighted RGB distance (https://www.compuphase.com/cmetric.htm), 0..~765.
- lum ratio: WCAG relative-luminance contrast ratio, 1..21.
A pair "blends" when redmean < BLEND_RM and lum ratio < BLEND_LR (both low = same hue family
and same brightness). Thresholds are a design choice, not a standard.
"""
import json, re, sys, itertools, pathlib

BLEND_RM, BLEND_LR = 120.0, 1.5
HEX = re.compile(r"^#[0-9a-f]{6}$")
SHAPE = {
    "global": ["outline", "shadow", "white", "black"],
    "player": ["name", "number", "suit_primary", "suit_secondary", "helmet_primary", "helmet_secondary", "gloves",
               "boots", "bike_primary", "bike_secondary", "bike_accent", "tyre", "metal", "exhaust", "tail_light",
               "plate", "plate_number"],
    "rival": ["id", "name", "number", "style", "suit_primary", "suit_secondary", "helmet_primary",
              "helmet_secondary", "bike_primary", "bike_secondary", "bike_accent", "silhouette_note"],
    "theme": ["id", "name", "time_of_day", "sky", "bg_far", "bg_near", "bg_far_colors", "bg_near_colors",
              "road_light", "road_dark", "rumble_light", "rumble_dark", "ground_light", "ground_dark", "lane", "fog",
              "accent", "objects"],
    "object": ["id", "name", "w_m", "h_m", "side", "pattern"],
    "hud": ["text", "text_shadow", "accent", "warning", "panel"],
}
NON_HEX = {"name", "number", "id", "style", "silhouette_note", "time_of_day", "bg_far", "bg_near", "objects",
           "pattern", "w_m", "h_m", "side"}


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def redmean(a, b):
    (r1, g1, b1), (r2, g2, b2) = rgb(a), rgb(b)
    rm = (r1 + r2) / 2
    return ((2 + rm / 256) * (r1 - r2) ** 2 + 4 * (g1 - g2) ** 2 + (2 + (255 - rm) / 256) * (b1 - b2) ** 2) ** 0.5


def lum(h):
    c = [v / 255 for v in rgb(h)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mix(cols_weights):  # what a 16-24 px sprite averages to when it shrinks
    tot = sum(w for _, w in cols_weights)
    return "#" + "".join(f"{round(sum(rgb(c)[i] * w for c, w in cols_weights) / tot):02x}" for i in range(3))


def validate(p):
    errs = []

    def need(obj, keys, where):
        for k in keys:
            if k not in obj:
                errs.append(f"missing {where}.{k}")
                continue
            v = obj[k]
            if k in NON_HEX:
                continue
            for h in (v if isinstance(v, list) else [v]):
                if not (isinstance(h, str) and HEX.match(h)):
                    errs.append(f"bad hex {where}.{k}={h!r}")

    errs += [f"missing root.{k}" for k in ("title", "global", "player", "rivals", "themes", "hud") if k not in p]
    need(p.get("global", {}), SHAPE["global"], "global")
    need(p.get("player", {}), SHAPE["player"], "player")
    need(p.get("hud", {}), SHAPE["hud"], "hud")
    for r in p.get("rivals", []):
        need(r, SHAPE["rival"], f"rivals[{r.get('id')}]")
        if r.get("style") not in ("aggressive", "steady", "weaver"):
            errs.append(f"bad style {r.get('id')}")
    for t in p.get("themes", []):
        need(t, SHAPE["theme"], f"themes[{t.get('id')}]")
        if not re.match(r"^[a-z0-9-]+$", str(t.get("id"))):
            errs.append(f"theme id not lowercase: {t.get('id')}")
        for o in t.get("objects", []):
            need(o, SHAPE["object"], f"themes[{t.get('id')}].objects[{o.get('id')}]")
            if o.get("side") not in ("left", "right", "both"):
                errs.append(f"bad side {o.get('id')}")
            if not (isinstance(o.get("w_m"), (int, float)) and isinstance(o.get("h_m"), (int, float))):
                errs.append(f"size not numeric {o.get('id')}")
    if len(p.get("rivals", [])) != 6: errs.append("need 6 rivals")
    if len(p.get("themes", [])) != 3: errs.append("need 3 themes")
    if any(len(t.get("objects", [])) != 8 for t in p.get("themes", [])): errs.append("need 8 objects per theme")
    return errs


def sprite_mix(r):
    # ponytail: area weights are modelled from the rear-view block-out (suit+bike dominate), not measured
    return mix([(r["suit_primary"], 30), (r["suit_secondary"], 10), (r["helmet_primary"], 12),
                (r["bike_primary"], 25), (r["bike_secondary"], 8)])


def contrast(p):
    groups = {"player over road": [], "rivals vs player": [], "rivals vs rivals": [], "rivals over road": []}
    pl = p["player"]
    rows = groups["player over road"]
    for t in p["themes"]:
        for road in ("road_light", "road_dark"):
            for k in ("suit_primary", "suit_secondary", "helmet_primary", "helmet_secondary"):
                rm, lr = redmean(pl[k], t[road]), ratio(pl[k], t[road])
                rows.append((rm, f"player.{k} {pl[k]} vs {t['id']}.{road} {t[road]}", lr))
    riders = [("player", pl)] + [(r["name"], r) for r in p["rivals"]]
    for (na, a), (nb, b) in itertools.combinations(riders, 2):
        rows = groups["rivals vs player" if na == "player" else "rivals vs rivals"]
        for k in ("suit_primary", "helmet_primary", "bike_primary"):
            rm, lr = redmean(a[k], b[k]), ratio(a[k], b[k])
            rows.append((rm, f"{na}.{k} {a[k]} vs {nb}.{k} {b[k]}", lr))
        ma, mb = sprite_mix(a), sprite_mix(b)
        rows.append((redmean(ma, mb), f"{na} mix {ma} vs {nb} mix {mb} (whole sprite at 16-24 px)", ratio(ma, mb)))
    rows = groups["rivals over road"]
    for t in p["themes"]:
        for road in ("road_light", "road_dark"):
            for n, r in riders[1:]:
                for k in ("suit_primary", "helmet_primary"):
                    rows.append((redmean(r[k], t[road]), f"{n}.{k} {r[k]} vs {t['id']}.{road} {t[road]}",
                                 ratio(r[k], t[road])))
    flags = []
    for name, rows in groups.items():
        rows.sort()
        print(f"\n== {name}: {len(rows)} pairs, weakest 5 by redmean (rm, lum ratio) ==")
        for rm, label, lr in rows[:5]:
            print(f"  {rm:6.1f}  {lr:4.2f}  {'BLEND ' if rm < BLEND_RM and lr < BLEND_LR else ''}{label}")
        flags += [label for rm, label, lr in rows if rm < BLEND_RM and lr < BLEND_LR]
    print(f"\nflagged as blending: {len(flags)}")
    return flags


if __name__ == "__main__":
    path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).with_name("palette.json"))
    pal = json.loads(path.read_text())
    errors = validate(pal)
    for e in errors: print("ERROR", e)
    print(f"schema: {'OK' if not errors else f'{len(errors)} errors'}")
    if errors: sys.exit(1)
    # self-check of the metrics on known values
    assert redmean("#000000", "#000000") == 0 and abs(ratio("#ffffff", "#000000") - 21) < 1e-9
    sys.exit(1 if contrast(pal) else 0)

"""Colour table -> palette tones. Pure Python, shared by render_sprite.py (inside Blender)
and render_riders.py (outside Blender, to check the colour budget before rendering)."""
import itertools
import math


def hex_to_rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"bad colour '{h}'")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(c):
    return "#%02x%02x%02x" % tuple(c)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def art_ramp(hexcol, shadow="#2a2438", light="#fffbe8"):
    """[shadow, mid, highlight] hex tones by the art-direction rule (design/art-direction.md section 2):
    saturated: lerp to the shadow colour 0.45 / base / lerp to the light colour 0.40; light colours
    (0.2126 R + 0.7152 G + 0.0722 B > 0.7 on a 0-1 scale): lerp to shadow 0.35 / 0.12 / base."""
    base, sh, li = hex_to_rgb(hexcol), hex_to_rgb(shadow), hex_to_rgb(light)
    lum = (0.2126 * base[0] + 0.7152 * base[1] + 0.0722 * base[2]) / 255
    if lum > 0.7:
        return [rgb_to_hex(mix(base, sh, 0.35)), rgb_to_hex(mix(base, sh, 0.12)), rgb_to_hex(base)]
    return [rgb_to_hex(mix(base, sh, 0.45)), rgb_to_hex(base), rgb_to_hex(mix(base, li, 0.40))]


def tones_for(spec, tones):
    """Colour spec -> [shadow, mid, highlight] band colours (sRGB tuples).

    spec: one hex (3 tones derived with tones' shadow_mul / highlight_mix) or a
    list of 1-3 hex tones, dark to light (1 = flat, 2 = shadow+mid share the first)."""
    if isinstance(spec, str):
        base = hex_to_rgb(spec)
        shadow = tuple(round(c * tones["shadow_mul"]) for c in base)
        high = tuple(round(c + (255 - c) * tones["highlight_mix"]) for c in base)
        return [shadow, base, high]
    t = [hex_to_rgb(h) for h in spec]
    if not 1 <= len(t) <= 3:
        raise ValueError(f"colour list {spec} must have 1-3 tones")
    return t if len(t) == 3 else [t[0], t[0], t[-1]]  # 1 tone: flat; 2: shadow+mid share the first


def check_contrast(material_tones, outline, min_dist):
    """Raise if two palette tones, or a tone and the outline, are closer than min_dist (RGB)."""
    owner = {}
    for mat, ts in material_tones.items():
        for t in ts:
            owner.setdefault(t, mat)
    pal = list(owner) + [outline]
    for a, b in itertools.combinations(pal, 2):
        d = math.dist(a, b)
        if d < min_dist:
            na = owner.get(a, "outline")
            nb = owner.get(b, "outline")
            raise ValueError(f"tones {rgb_to_hex(a)} ({na}) and {rgb_to_hex(b)} ({nb}) are {d:.1f} apart "
                             f"(< min_distance_rgb {min_dist}): change the colours in sprite_config.json")


def build_palette(cfg):
    """Config -> (material tones, palette hex list, {tone hex: darkest tone hex of its material},
    {material: tone hexes it adds to the palette}). Raises on low contrast. A tone in two ramps takes the
    darker of their darkest tones as its line tone."""
    mat_tones = {name: tones_for(spec, cfg["tones"]) for name, spec in cfg["colours"].items()}
    check_contrast(mat_tones, hex_to_rgb(cfg["outline"]), cfg["tones"]["min_distance_rgb"])
    palette, darkest, added = [], {}, {}
    for name, tones in mat_tones.items():
        for t in tones:
            h = rgb_to_hex(t)
            if h not in palette:
                palette.append(h)
                added.setdefault(name, []).append(h)
            d = rgb_to_hex(tones[0])
            if darkest.setdefault(h, d) != d:  # a tone shared by two ramps (e.g. the grey tyre sheen = white-ramp shadow)
                darkest[h] = min(darkest[h], d, key=lambda c: sum(hex_to_rgb(c)))  # the darker line tone wins
    return mat_tones, palette, darkest, added

#!/usr/bin/env python3
"""Turn a (supersampled) RGBA render into a retro sprite.

Steps: downscale by k (nearest | box | mode), threshold alpha to 0/255, trim
1-px silhouette spurs, snap to at most 15 colours (given palette, or derived by
clustering then merging near duplicates), clean lone pixels, optionally draw
interior lines from a part-id/depth pass, draw a 1-px outline around the
outside, write PNG. The canvas size is the input size divided by k.

    python3 tools/pixelize.py IN.png OUT.png --k 8 --method mode [--palette '#aabbcc,...'] [--outline '#14141c']
    python3 tools/pixelize.py --selfcheck
"""
import argparse
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MAX_COLOURS = 15          # outline included; transparent not counted
OUTLINE = (20, 20, 28)    # placeholder outline colour
ALPHA_CUT = 128           # alpha >= this is opaque
MERGE_DIST = 10.0         # derived palette: merge colours closer than this (RGB distance)
METHODS = ("nearest", "box", "mode")


# ---------------------------------------------------------------- steps

def downscale(rgba, k, method):
    """(H*k, W*k, 4) uint8 -> (H, W, 4) uint8."""
    hk, wk, _ = rgba.shape
    if hk % k or wk % k:
        raise ValueError(f"image {wk}x{hk} is not a multiple of k={k}")
    h, w = hk // k, wk // k
    blocks = rgba.reshape(h, k, w, k, 4).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, 4)
    if method == "nearest":
        return rgba[k // 2::k, k // 2::k].copy()
    if method == "box":
        a = blocks[..., 3:4].astype(np.float64)
        rgb = (blocks[..., :3] * a).sum(2) / np.maximum(a.sum(2), 1e-9)
        return np.dstack([rgb, a.mean(2)]).round().astype(np.uint8)
    if method == "mode":
        return _mode_downscale(blocks)
    raise ValueError(f"method must be one of {METHODS}")


def _mode_downscale(blocks):
    """Opaque if at least half the block is opaque; colour = most common opaque colour.

    Ties go to the smallest packed RGB value, so a mirrored block gives the same answer."""
    h, w, n, _ = blocks.shape
    out = np.zeros((h, w, 4), np.uint8)
    opaque = blocks[..., 3] >= ALPHA_CUT
    codes = (blocks[..., 0].astype(np.int64) << 16) | (blocks[..., 1].astype(np.int64) << 8) | blocks[..., 2]
    for y, x in zip(*np.nonzero(opaque.sum(2) * 2 >= n)):
        vals, counts = np.unique(codes[y, x][opaque[y, x]], return_counts=True)
        c = int(vals[np.argmax(counts)])
        out[y, x] = (c >> 16, (c >> 8) & 255, c & 255, 255)
    return out


def binarize_alpha(rgba):
    out = rgba.copy()
    opaque = out[..., 3] >= ALPHA_CUT
    out[..., 3] = np.where(opaque, 255, 0)
    out[~opaque, :3] = 0
    return out


def derive_palette(rgba, n):
    """Cluster the opaque colours to at most n (PIL median cut), then merge near duplicates."""
    px = rgba[rgba[..., 3] == 255][:, :3]
    uniq = np.unique(px, axis=0)
    if len(uniq) <= n:
        return [tuple(int(v) for v in c) for c in uniq]
    strip = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8), "RGB")
    q = strip.quantize(colors=n, method=Image.MEDIANCUT, dither=0)
    pal = np.array(q.getpalette()[:3 * n], np.float64).reshape(-1, 3)
    used = np.unique(np.asarray(q))
    merged = []
    for c in pal[used]:
        if all(np.linalg.norm(c - m) >= MERGE_DIST for m in merged):
            merged.append(c)
    return [tuple(int(round(v)) for v in c) for c in merged]


def snap(rgba, palette):
    """Replace every opaque colour with the nearest palette colour (RGB distance)."""
    out = rgba.copy()
    pal = np.array(palette, np.float64)
    mask = out[..., 3] == 255
    px = out[mask][:, :3].astype(np.float64)
    idx = ((px[:, None, :] - pal[None, :, :]) ** 2).sum(2).argmin(1)
    out[mask, :3] = pal[idx].astype(np.uint8)
    return out


def _codes(rgba):
    """Packed RGB per body pixel, -1 elsewhere."""
    body = rgba[..., 3] == 255
    return np.where(body, (rgba[..., 0].astype(np.int64) << 16) | (rgba[..., 1].astype(np.int64) << 8) | rgba[..., 2], -1)


def _nb4(a, fill):
    """(H, W, 4) stack of the up/down/left/right neighbours of a 2-D array."""
    p = np.pad(a, 1, constant_values=fill)
    h, w = a.shape
    return np.stack([p[0:h, 1:w + 1], p[2:h + 2, 1:w + 1], p[1:h + 1, 0:w], p[1:h + 1, 2:w + 2]], -1)


def despeckle(rgba, max_passes=8):
    """Recolour lone body pixels (no 4-neighbour of the same colour) to their most common
    body-neighbour colour (ties to the smallest packed RGB). Colours are handled one at a
    time in packed-RGB order and passes repeat until nothing changes, so a two-colour
    checkerboard collapses instead of flipping. Decisions use colour order and symmetric
    neighbourhoods only, so it is mirror-safe. Pixels with no body neighbour are kept."""
    out = rgba.copy()
    for _ in range(max_passes):
        changed = False
        for c in np.unique(_codes(out)):
            if c < 0:
                continue
            code = _codes(out)
            nb = _nb4(code, -1)
            lone = (code == c) & ~(nb == c).any(-1) & (nb >= 0).any(-1)
            for y, x in zip(*np.nonzero(lone)):
                vals, counts = np.unique(nb[y, x][nb[y, x] >= 0], return_counts=True)
                v = int(vals[np.argmax(counts)])
                out[y, x, :3] = (v >> 16, (v >> 8) & 255, v & 255)
                changed = True
        if not changed:
            break
    return out


def trim_spurs(rgba, max_passes=8):
    """Make transparent every opaque pixel with at most one opaque 4-neighbour (1-px horns
    and nubs on the silhouette), repeating until stable. Mirror-safe."""
    out = rgba.copy()
    for _ in range(max_passes):
        body = out[..., 3] == 255
        spur = body & (_nb4(body, False).sum(-1) <= 1)
        if not spur.any():
            break
        out[spur] = 0
    return out


def _blocks(a, k):
    h, w = a.shape[0] // k, a.shape[1] // k
    return a.reshape(h, k, w, k, -1).transpose(0, 2, 1, 3, 4).reshape(h, w, k * k, -1)


def downscale_ids(id_rgba, k, method, colour_rgba=None):
    """Part-id pass (R = part index, G = depth) -> (part (H, W) int, depth (H, W) int).

    'nearest' takes the block-centre sample; otherwise the most common part index among
    opaque samples (ties to the smallest) and the smallest depth of that part's samples.
    colour_rgba (the matching colour render): only samples whose colour won the colour
    downscale vote, so a pixel's part agrees with its colour (falls back to all samples)."""
    if method == "nearest":
        c = id_rgba[k // 2::k, k // 2::k]
        part = np.where(c[..., 3] >= ALPHA_CUT, c[..., 0].astype(int), 0)
        return part, c[..., 1].astype(int)
    blocks = _blocks(id_rgba, k)
    h, w = blocks.shape[:2]
    opaque = blocks[..., 3] >= ALPHA_CUT
    if colour_rgba is not None:
        won = _codes(binarize_alpha(downscale(colour_rgba, k, method)))
        cb = _blocks(_codes(binarize_alpha(colour_rgba))[..., None], k)[..., 0]
    part = np.zeros((h, w), int)
    depth = np.full((h, w), 255, int)
    for y, x in zip(*np.nonzero(opaque.any(2))):
        if colour_rgba is not None and (opaque[y, x] & (cb[y, x] == won[y, x])).any():
            opaque[y, x] &= cb[y, x] == won[y, x]
        ids = blocks[y, x, :, 0][opaque[y, x]]
        vals, counts = np.unique(ids, return_counts=True)
        pid = int(vals[np.argmax(counts)])
        part[y, x] = pid
        depth[y, x] = int(blocks[y, x, :, 1][opaque[y, x] & (blocks[y, x, :, 0] == pid)].min())
    return part, depth


def interior_lines(rgba, group, depth, darkest, min_jump):
    """Selective interior outline. A body pixel takes the darkest tone of its own material
    (darkest: {rgb: rgb}) where a 4-neighbour body pixel belongs to another part group
    (group: int array, < 0 = unknown) and lies farther by more than min_jump depth units.
    Returns (rgba, mask of changed-or-lined pixels)."""
    body = (rgba[..., 3] == 255) & (group >= 0)
    g_nb = _nb4(np.where(body, group, -1), -1)
    d_nb = _nb4(depth, -10 ** 6)
    line = body & ((g_nb >= 0) & (g_nb != group[..., None]) & (d_nb - depth[..., None] > min_jump)).any(-1)
    out = rgba.copy()
    for y, x in zip(*np.nonzero(line)):
        dark = darkest.get(tuple(int(v) for v in out[y, x, :3]))
        if dark is not None:
            out[y, x, :3] = dark
    return out, line


def front_seam(rgba, group, depth, front, colour, min_jump):
    """Outline-coloured seam where a 'front' part group (the rider) overlaps any other group (the bike):
    the farther pixel next to a front pixel that is nearer by more than min_jump takes `colour`, so the
    front shape keeps every pixel and stays parted from what is behind it. front: bool per group index.
    Returns (rgba, seam mask)."""
    body = (rgba[..., 3] == 255) & (group >= 0)
    is_front = body & np.asarray(front, bool)[np.maximum(group, 0)]
    near = _nb4(is_front, False) & (depth[..., None] - _nb4(depth, 10 ** 6) > min_jump)
    seam = body & ~is_front & near.any(-1) & ~neighbours4(rgba[..., 3] == 0)  # silhouette edge: the outline is there
    out = rgba.copy()
    out[seam, :3] = colour
    return out, seam


def close_gaps(rgba, part, depth):
    """Where exactly two transparent pixels separate two body pixels in a row or a column, the
    outline would fill both and draw a 2-px seam. The pixel next to the farther body pixel takes
    that pixel's colour, part and depth, so the seam becomes 1 px. Equal depths are left alone
    (mirror-safe). Returns (rgba, part, depth)."""
    out, part, depth = rgba.copy(), part.copy(), depth.copy()
    body = (rgba[..., 3] == 255) & (part > 0)
    gap = rgba[..., 3] == 0
    for t in (False, True):  # rows, then columns (via transpose)
        B, G = (body.T, gap.T) if t else (body, gap)
        D = depth.T if t else depth
        for y, x in zip(*np.nonzero(B[:, :-3] & G[:, 1:-2] & G[:, 2:-1] & B[:, 3:])):
            if D[y, x] == D[y, x + 3]:
                continue
            src, dst = ((y, x + 3), (y, x + 2)) if D[y, x + 3] > D[y, x] else ((y, x), (y, x + 1))
            if t:
                src, dst = src[::-1], dst[::-1]
            out[dst], part[dst], depth[dst] = rgba[src], part[src], depth[src]
    return out, part, depth


MIN_OPEN_PX = 4  # an enclosed opening that keeps fewer transparent pixels after the outline is an accident


def fill_small_holes(rgba, min_open=MIN_OPEN_PX):
    """Openings that would keep fewer than min_open transparent pixels once the outline takes their border
    (4-connected, not touching the canvas edge) are filled, with their would-be outline ring, from 4-neighbour
    body pixels (owner's point 9: no accidental hole). Deliberate openings (the leg gap) are larger and stay."""
    from collections import deque
    out = rgba.copy()
    free = out[..., 3] == 0
    h, w = free.shape
    open_px = free & ~neighbours4(~free)  # still transparent after the outline
    seen = np.zeros_like(free)
    fill = np.zeros_like(free)
    for y0, x0 in zip(*np.nonzero(open_px)):
        if seen[y0, x0]:
            continue
        q, comp, edge = deque([(y0, x0)]), [], False
        seen[y0, x0] = True
        while q:
            y, x = q.popleft()
            comp.append((y, x))
            edge |= y in (0, h - 1) or x in (0, w - 1)
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= v < h and 0 <= u < w and open_px[v, u] and not seen[v, u]:
                    seen[v, u] = True
                    q.append((v, u))
        if not edge and len(comp) < min_open:
            for y, x in comp:
                fill[y, x] = True
    for _ in range(2):  # the would-be outline ring, corners included
        fill = (fill | neighbours4(fill)) & free
    todo = list(zip(*np.nonzero(fill)))
    while todo:  # grow the fill inward from the surrounding body
        rest = []
        for y, x in todo:
            src = next(((v, u) for v, u in ((y, x - 1), (y, x + 1), (y - 1, x), (y + 1, x)) if out[v, u, 3] == 255), None)
            if src is None:
                rest.append((y, x))
            else:
                out[y, x] = out[src]
        if len(rest) == len(todo):
            break
        todo = rest
    return out


def neighbours4(mask):
    """True where any 4-neighbour is True (canvas edge counts as False)."""
    p = np.pad(mask, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def add_outline(rgba, colour):
    """1-px outline on transparent pixels that touch the sprite (4-neighbour)."""
    body = rgba[..., 3] == 255
    edge = np.zeros_like(body)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    if (body & edge).any():
        raise ValueError("sprite touches the canvas edge: no room for the outline (move the anchor or grow the canvas)")
    ring = neighbours4(body) & ~body
    out = rgba.copy()
    out[ring] = (*colour, 255)
    return out, ring


def pixelize(img, k, method="mode", palette=None, outline=OUTLINE, max_colours=MAX_COLOURS, clean=True,
             lines=None, stats=None, min_open=MIN_OPEN_PX):
    """PIL RGBA image -> PIL RGBA sprite (size / k). palette: list of RGB tuples or None.
    clean: trim silhouette spurs and despeckle lone pixels.
    lines: optional interior-line inputs {"ids": PIL RGBA id pass (same size as img),
    "group_of": int array part index -> group (-1 none), "darkest": {rgb: rgb}, "min_jump": int,
    optional "front": bool per group (front_seam: outline-coloured seam behind those groups)}.
    stats: optional dict; receives boolean masks "ring" (outline) and "lines" (interior lines).
    min_open: enclosed openings keeping fewer transparent pixels after the outline are filled (fill_small_holes)."""
    rgba = np.asarray(img.convert("RGBA"))
    small = binarize_alpha(downscale(rgba, k, method))
    if clean:
        small = trim_spurs(small)
    body_max = max_colours - 1  # one slot is the outline
    if palette is None:
        palette = derive_palette(small, body_max)
    palette = [tuple(c) for c in palette if tuple(c) != tuple(outline)]
    if len(palette) > body_max:
        raise ValueError(f"palette has {len(palette)} body colours; at most {body_max} fit with the outline")
    small = snap(small, palette)
    if clean:
        small = despeckle(small)
    line = np.zeros(small.shape[:2], bool)
    if lines is not None:
        part, depth = downscale_ids(np.asarray(lines["ids"].convert("RGBA")), k, method, rgba)
        small, part, depth = close_gaps(small, part, depth)
        group = np.asarray(lines["group_of"])[part]
        small, line = interior_lines(small, group, depth, lines["darkest"], lines["min_jump"])
        if lines.get("front") is not None:
            small, seam = front_seam(small, group, depth, lines["front"], outline, lines["min_jump"])
            line |= seam
    small = fill_small_holes(small, min_open)
    out, ring = add_outline(small, outline)
    if stats is not None:
        stats["ring"], stats["lines"] = ring, line
    return Image.fromarray(out, "RGBA")


# ---------------------------------------------------------------- checks

def check_sprite(img, outline=OUTLINE, max_colours=MAX_COLOURS):
    """Problems list (empty = ok): binary alpha, colour count, closed 1-px outline."""
    a = np.asarray(img.convert("RGBA"))
    problems = []
    alphas = set(np.unique(a[..., 3]).tolist())
    if not alphas <= {0, 255}:
        problems.append(f"alpha values {sorted(alphas)}")
    opaque = a[..., 3] == 255
    colours = np.unique(a[opaque][:, :3], axis=0)
    if len(colours) > max_colours:
        problems.append(f"{len(colours)} colours > {max_colours}")
    is_outline = opaque & (a[..., :3] == outline).all(2)
    body = opaque & ~is_outline
    if (neighbours4(~opaque) & body).any() or body[[0, -1], :].any() or body[:, [0, -1]].any():
        problems.append("outline not closed: a body pixel touches transparency")
    if (is_outline & ~neighbours4(body)).any():
        problems.append("outline thicker than 1 px: an outline pixel has no body neighbour")
    return problems


def _synthetic(k, mirror=False):
    """Anti-aliased, gradient-filled shapes with soft alpha: many colours, partial alpha."""
    w = h = 48 * k
    grad = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    grad[..., 0] = (xx * 255 // w)
    grad[..., 1] = (yy * 255 // h)
    grad[..., 2] = 120
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([8 * k, 6 * k, 30 * k, 40 * k], fill=255)
    d.rectangle([24 * k, 20 * k, 40 * k, 30 * k], fill=255)
    d.line([10 * k, 42 * k, 38 * k, 36 * k], fill=255, width=k)  # thin feature
    mask = mask.filter(ImageFilter.GaussianBlur(k))
    grad[..., 3] = np.asarray(mask)
    img = Image.fromarray(grad, "RGBA")
    return img.transpose(Image.FLIP_LEFT_RIGHT) if mirror else img


def _synthetic_ids(k):
    """Id pass for _synthetic: part 1 (ellipse, far) and part 2 (rectangle, near)."""
    w = h = 48 * k
    a = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    ell = ((xx - 19 * k) / (11 * k)) ** 2 + ((yy - 23 * k) / (17 * k)) ** 2 <= 1.1
    a[ell] = (1, 200, 0, 255)
    rect = (xx >= 23 * k) & (xx <= 41 * k) & (yy >= 19 * k) & (yy <= 31 * k)
    a[rect] = (2, 100, 0, 255)
    a[(yy >= 34 * k) & (yy <= 44 * k) & (xx >= 9 * k) & (xx <= 39 * k)] = (1, 200, 0, 255)
    return Image.fromarray(a, "RGBA")


def selfcheck():
    for k in (1, 4, 8):
        src = _synthetic(k)
        for method in METHODS:
            out = pixelize(src, k, method)
            assert out.size == (src.width // k, src.height // k), f"{method} k={k}: canvas size changed"
            problems = check_sprite(out)
            assert not problems, f"{method} k={k}: {problems}"
            # the ring added by add_outline is exactly the outside 4-neighbourhood of the body
            a = np.asarray(out)
            body = (a[..., 3] == 255) & ~(a[..., :3] == OUTLINE).all(2)
            ring = (a[..., 3] == 255) & (a[..., :3] == OUTLINE).all(2)
            assert (ring == (neighbours4(body) & ~body)).all(), f"{method} k={k}: ring is not the 1-px outside border"
            if method != "nearest" or k == 1:  # nearest with even k samples off-centre, so it is not mirror-safe
                mirrored = pixelize(_synthetic(k, mirror=True), k, method)
                assert (np.asarray(mirrored) == a[:, ::-1]).all(), f"{method} k={k}: mirror input gave a non-mirror output"
            n = len(np.unique(a[a[..., 3] == 255][:, :3], axis=0))
            print(f"ok  k={k} {method:7s} colours={n:2d} size={out.size}")
    # despeckle: a lone centre pixel takes its neighbours' colour; a lone island pixel stays
    tile = np.zeros((5, 5, 4), np.uint8)
    tile[1:4, 1:4] = (10, 200, 10, 255)
    tile[2, 2] = (200, 10, 10, 255)
    assert tuple(despeckle(tile)[2, 2]) == (10, 200, 10, 255), "lone pixel not recoloured"
    tile[1:4, 1:4, 3] = 0
    tile[2, 2, 3] = 255
    assert tuple(despeckle(tile)[2, 2]) == (200, 10, 10, 255), "island pixel changed"
    # despeckle: a two-colour checkerboard collapses to one colour (the old one-pass version flipped it)
    cb = np.zeros((6, 6, 4), np.uint8)
    cb[1:5, 1:5] = (10, 200, 10, 255)
    cb[1:5, 1:5][(np.indices((4, 4)).sum(0) % 2) == 1] = (200, 10, 10, 255)
    assert len(np.unique(despeckle(cb)[1:5, 1:5].reshape(-1, 4), axis=0)) == 1, "checkerboard not collapsed"
    # trim_spurs: a 2-px horn on a block is removed, the block stays
    horn = np.zeros((8, 8, 4), np.uint8)
    horn[2:6, 1:5] = 255
    horn[3, 5:7] = 255
    t = trim_spurs(horn)
    assert t[3, 5:7, 3].max() == 0 and (t[2:6, 1:5, 3] == 255).all(), "spur not trimmed"
    # interior lines: the nearer part (group 1, depth 10) gets its darkest tone where it meets the
    # farther part (group 2, depth 90); the farther part and the inside of the nearer part are untouched
    il = np.zeros((6, 8, 4), np.uint8)
    il[1:5, 1:7] = (200, 200, 200, 255)
    grp = np.full((6, 8), -1)
    grp[1:5, 1:4], grp[1:5, 4:7] = 1, 2
    dep = np.where(grp == 1, 10, 90)
    lined, mask = interior_lines(il, grp, dep, {(200, 200, 200): (50, 50, 50)}, 20)
    assert mask[1:5, 3].all() and mask.sum() == 4, "interior line not on the near side of the boundary"
    assert (lined[1:5, 3, :3] == 50).all() and (lined[1:5, 4, :3] == 200).all(), "interior line colour wrong"
    _, mask2 = interior_lines(il, grp, np.where(grp == 1, 10, 25), {}, 20)
    assert not mask2.any(), "interior line drawn without a depth jump"
    # front_seam: the far part (group 2) gets the outline colour next to the near front part (group 1);
    # nothing when the front part is the farther one, nor on the silhouette edge (rows 1 and 4)
    fs, fm = front_seam(il, grp, dep, [False, True, False], (1, 2, 3), 20)
    assert fm[2:4, 4].all() and fm.sum() == 2 and (fs[2:4, 4, :3] == (1, 2, 3)).all() and (fs[1:5, 3, :3] == 200).all(), \
        "front seam not on the far side"
    assert not front_seam(il, grp, np.where(grp == 1, 90, 10), [False, True, False], (1, 2, 3), 20)[1].any(), \
        "front seam drawn behind the front part"
    # close_gaps: a 2-px gap between a near part (depth 10) and a far part (depth 90) becomes 1 px,
    # filled from the far side; equal depths are left alone; mirrored input gives mirrored output
    g = np.zeros((3, 8, 4), np.uint8)
    g[1, 1:3], g[1, 5:7] = (200, 10, 10, 255), (10, 200, 10, 255)
    gp, gd = np.zeros((3, 8), int), np.full((3, 8), 255)
    gp[1, 1:3], gp[1, 5:7], gd[1, 1:3], gd[1, 5:7] = 1, 2, 10, 90
    cg, cp, cd = close_gaps(g, gp, gd)
    assert tuple(cg[1, 4]) == (10, 200, 10, 255) and cp[1, 4] == 2 and cd[1, 4] == 90 and cg[1, 3, 3] == 0, "gap not closed from the far side"
    assert (close_gaps(g[:, ::-1], gp[:, ::-1], gd[:, ::-1])[0] == cg[:, ::-1]).all(), "close_gaps not mirror-safe"
    assert (close_gaps(g, gp, np.where(gp > 0, 10, 255))[0] == g).all(), "equal-depth gap was closed"
    assert (close_gaps(g.transpose(1, 0, 2), gp.T, gd.T)[0] == cg.transpose(1, 0, 2)).all(), "column gap not closed"
    # downscale_ids with the colour render: the part comes from the samples of the winning colour
    cid = np.zeros((3, 3, 4), np.uint8)
    cid[..., 3] = 255
    cid[..., 0].flat[:] = [1, 1, 1, 2, 2, 2, 2, 2, 2]   # part 2 wins over all samples
    col = np.zeros((3, 3, 4), np.uint8)
    col[..., 3] = 255
    col[..., 0].flat[:] = [9, 9, 9, 9, 9, 5, 5, 5, 5]   # colour 9 wins; its samples are parts 1,1,1,2,2
    assert downscale_ids(cid, 3, "mode")[0][0, 0] == 2 and downscale_ids(cid, 3, "mode", col)[0][0, 0] == 1, \
        "part id does not follow the winning colour"
    # with lines, mirrored colour + id input still gives a mirrored sprite
    src, ids = _synthetic(4), _synthetic_ids(4)
    class _AnyDark(dict):  # every colour's darkest tone is one fixed colour
        def get(self, key, default=None):
            return (5, 5, 60)
    li = {"group_of": np.array([-1, 0, 1]), "darkest": _AnyDark(), "min_jump": 20}
    st = {}
    a1 = np.asarray(pixelize(src, 4, "mode", lines=dict(li, ids=ids), stats=st))
    assert st["lines"].sum() > 5, "no interior line drawn on the synthetic overlap"
    a2 = np.asarray(pixelize(_synthetic(4, mirror=True), 4, "mode", lines=dict(li, ids=ids.transpose(Image.FLIP_LEFT_RIGHT))))
    assert (a1[:, ::-1] == a2).all(), "lines broke mirror symmetry"
    # fill_small_holes: a 3x3 hole (1 px left open after the outline) is filled, a 5x5 hole stays
    hb = np.zeros((11, 11, 4), np.uint8)
    hb[1:10, 1:10] = (10, 200, 10, 255)
    hb[4:7, 4:7, 3] = 0
    assert (fill_small_holes(hb)[..., 3][1:10, 1:10] == 255).all(), "small hole not filled"
    hb[3:8, 3:8, 3] = 0
    assert (fill_small_holes(hb)[3:8, 3:8, 3] == 0).all(), "deliberate opening was filled"
    # the checker itself must catch broken sprites
    good = np.asarray(pixelize(_synthetic(4), 4, "mode")).copy()
    holed = good.copy()
    ys, xs = np.nonzero((holed[..., 3] == 255) & (holed[..., :3] == OUTLINE).all(2))
    holed[ys[0], xs[0]] = 0
    assert any("not closed" in p for p in check_sprite(Image.fromarray(holed))), "gap in outline not detected"
    soft = good.copy()
    soft[ys[0], xs[0], 3] = 100
    assert any("alpha" in p for p in check_sprite(Image.fromarray(soft))), "partial alpha not detected"
    try:
        add_outline(np.full((4, 4, 4), 255, np.uint8), OUTLINE)
        raise AssertionError("edge-touching sprite was not refused")
    except ValueError:
        pass
    print("selfcheck passed")


def parse_hex_list(s):
    return [tuple(int(h.strip().lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) for h in s.split(",") if h.strip()]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", nargs="?")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--k", type=int, default=1, help="supersample factor of the input")
    ap.add_argument("--method", choices=METHODS, default="mode")
    ap.add_argument("--palette", help="comma separated hex colours (body); default: derived")
    ap.add_argument("--outline", default="#14141c")
    ap.add_argument("--no-clean", action="store_true", help="skip the spur trim and lone-pixel despeckle")
    ap.add_argument("--selfcheck", action="store_true")
    args = ap.parse_args(argv)
    if args.selfcheck:
        selfcheck()
        return 0
    if not args.input or not args.output:
        ap.error("input and output are required")
    palette = parse_hex_list(args.palette) if args.palette else None
    out = pixelize(Image.open(args.input), args.k, args.method, palette, parse_hex_list(args.outline)[0],
                   clean=not args.no_clean)
    out.save(args.output)
    problems = check_sprite(out, parse_hex_list(args.outline)[0])
    if problems:
        print("WARNING:", "; ".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

# tools

## Rider sprite toolchain (3-D blockout to retro pixel sprites)

Pipeline: a parametric bike + rider built in Blender (`blender/moto_rig.py`) is rendered from
a rear chase camera with flat toon bands, plus a part-index/depth pass (`blender/render_sprite.py`).
Then `pixelize.py` turns each render into a sprite with binary alpha, at most 15 colours
(outline included), interior lines where parts overlap, and a 1-px dark outline.
`render_riders.py` drives the whole thing and checks the result.

All dimensions, colours, camera values and poses are placeholders (guessed, not confirmed).
They live in two data files, so they can be replaced without touching the code:

- `assets/source3d/dims.json`: real-world sizes in metres (bike and rider).
- `assets/source3d/sprite_config.json`: colours, tones, light, camera, canvas, sizes, lean steps, poses,
  pose easing, stylisation, interior lines, check thresholds, shadow blob.

Every entry in both files has a `value` and a `label` (all `guessed` now), and the loaders refuse an
entry without them.

### Run

```sh
# everything: one Blender call for all poses, then pixelise, check, contact sheets (exit 1 if a check fails)
python3 tools/render_riders.py --out OUT [--steps N] [--config PATH] [--dims PATH] [--ortho] [--winner C_mode8x] [--sizes all|48,32]
# re-pixelise / re-check / re-sheet without rendering again
python3 tools/render_riders.py --out OUT --skip-render

# pixelizer on its own (no interior lines: those need the id pass)
python3 tools/pixelize.py IN.png OUT.png --k 8 --method mode [--palette '#aabbcc,...'] [--outline '#14141c'] [--no-clean]
python3 tools/pixelize.py --selfcheck

# renderer on its own (headless only; never in the live Blender session)
blender -b --factory-startup -P tools/blender/render_sprite.py -- --out DIR [--ks 1,4,8] [--steps N] [--config PATH] [--dims PATH] [--ortho] [--no-shadow]
```

`--steps` defaults to `lean_steps` in the config. `--sizes all` renders every height in the config's
`sizes` list as its own render (same camera, canvas and anchor scaled), not a shrink of the 64-px frames.

Output of `render_riders.py`:

| Path | What |
|---|---|
| `OUT/raw/k<k>/<frame>.png` | colour renders at supersample factor k (canvas x k) |
| `OUT/raw/id_k<k>/<frame>.png` | id pass: R = part index (`render_info.json` `part_ids`), G = view depth over `depth_range_m` |
| `OUT/raw/shadow/<frame>.png` | soft ground blob, separate from the sprite |
| `OUT/raw/render_info.json` | anchor, px per metre, solved lens, palette, darkest tone per tone, part ids and groups, ground / collision / IK / pose numbers per frame, render seconds |
| `OUT/frames/<method>/lean_L3.png ... lean_C0.png ... lean_R3.png` | final sprites |
| `OUT/frames/<method>/frames.json` | frame list with anchor `(ax, ay)` and `px_per_m` |
| `OUT/checks.json` | `problems` (fail), `warnings`, and every number below, per method and frame |
| `OUT/sheets/compare_<method>.png` | labelled 4x nearest-neighbour contact sheets |
| `OUT/sheets/final_1x.png`, `final_4x.png` | winning method: 7 frames, then one row per extra size, on road grey |
| `OUT/size_<px>/...` | the same tree for each extra size (winning method only) |

Before calling Blender the driver checks the colour budget and contrast from the config, deletes the
old `raw/` output, and afterwards checks that `render_info.json` and every expected PNG were written by
this run, with 2 x steps + 1 frames. An old render cannot pass the checks, and `--skip-render` refuses
a `raw/` written by an older toolchain version. Old `lean_*.png` files in `frames/<method>/` are removed
first, so a run with fewer steps leaves no stale frames.

Frame names: `lean_C0` is upright, `lean_R1..R<n>` lean right (rider's right = screen right
from the chase camera). With `mirror_left: true` (the default), `lean_L<i>` is `lean_R<i>` flipped,
so left and right frames are exact mirrors and only C0 and the right poses are rendered.

Anchor: the rear tyre ground contact is at continuous pixel coordinate `(ax, ay)` = (48, 88)
in every frame (origin at the canvas top-left corner, so the contact sits on the top-left
corner of pixel (48, 88)). The camera never moves; the lean pivots about the tyres' crown-arc
centre line, so the contact stays at the world origin. `anchor_measured_px` in `render_info.json`
is (48.0, 88.0) to 4 decimals in every frame of the current run. `mirror_left` needs `ax` on the
canvas centre line (the driver refuses otherwise).

Sprite size: `camera.target_upright_px` (64) fixes the size. Blender solves the field of view (or the
ortho scale) so that the upright rider + bike spans 64 rows, so changing `distance_m` or `height_m`
does not change the sprite height. Current solve: fov 25.11 deg, 41.74 px/m at the anchor; the
upright body is 64 px tall in the final sprite (computed, `checks.json`, run `build/fix2`).

Light: `light.to_light` x is 0 (light from behind and above), so the upright frame is lit
symmetrically and the flipped left frames match it. A side light with `mirror_left` makes the
highlight jump sides between C0 and L1. The raw upright render is still not exactly symmetric
(probably because every quad is split along the same diagonal on both sides; not proven): 16 px of
the 8x-mode C0 sprite differ from its own mirror (A 4, B 14, D 18, E 106; computed, `checks.json`
`c0_mirror_fixed_px`). With `mirror_left` the driver therefore keeps the right half of C0 and
mirrors it, and an upright frame that differs from its mirror by more than `checks.c0_mirror_max_px`
(4) is a problem.

### Pose (fix round 2)

All values are placeholders (guessed, not confirmed). The numbers below are computed from the
current run (`checks.json` `hang_px`, `visible_px`; `render_info.json` per frame).

- **Tucked upright.** `elbow_pole` points back with a small inward x, so the elbows sit beside the
  tank inside the grips: elbow x 0.267 m at C0 (grip x 0.33 m; round 1: 0.434 m, arms akimbo).
  `knee_pole` points forward with a small inward x (the hip-to-peg line already runs outward), so the
  knees grip the tank: knee x 0.204 m at C0 (limit: tank half width 0.18 m + margin 0.05 m; round 1:
  0.379 m). Forward knees sit low (z about 0.55 m, set by the hip and peg positions), so the engine
  blob is narrower (half width 0.13 m, was 0.17 m) to clear them.
- **Helmet.** `helmet_offset` [0, 0.03, 0.21] (was [0, 0.05, 0.27]): the helmet sits partly behind
  the back and the neck is hidden. The neck joins the helmet's line group. Helmet 68 px at C0.
- **Hang-off.** `pose_full_right`: hip shift 0.20 m, torso roll +5 deg (adds to the lean),
  head roll -10 deg, inside knee pole out 0.5 m and down 0.4 m, outside knee pole out 0.15 m (keeps
  the outside shin off the silencer). `pose_ease` 1.5 on the two inside-knee keys: the knee's screen
  offset is its bike-frame x times cos(roll), so a linear blend flattens out after R2; the eased blend
  keeps it growing until the road stops it (knee about 11 mm above the road at R3, modelled with a
  numpy copy of the IK, which matches the render at C0 and R3).

  | Frame | inside knee px from bike plane | helmet px inside bike plane | hip px | arm px L / R | inside knee+shin px |
  |---|---|---|---|---|---|
  | C0 | 7.6 | 0.0 | 0.0 | 41 / 41 | 16 |
  | R1 | 9.4 | 4.1 | 2.5 | 49 / 23 | 24 |
  | R2 | 12.2 | 7.3 | 4.5 | 63 / 5 | 30 |
  | R3 | 12.9 | 8.8 | 5.4 | 71 / 3 | 36 |

  Screen px. "arm" = upper arm + elbow + forearm + glove; at lean L is the outside arm, reaching
  across the tank. Round 1 had knee 14.1 / 18.7 / 18.4 / 15.7 and helmet 0 / 2.2 / 4.0 / 4.9 (critic).
  The R2 to R3 knee step is only 0.7 px: at 45 deg the road limits it.
- **Exhaust.** Exits at x 0.15 m, z 0.68 m, so the silencers clear the rear tyre top on screen. The
  outlet uses the metal shadow tone (`#545962`), not the tyre's dark tone. Exhaust 21-22 px per side
  at C0; no outlet pixel touches a tyre pixel of the same colour in any frame (computed,
  `exhaust_cap_tyre_px`).

### Pixel cleanup

- **Interior lines.** The id pass gives each pixel a part and a depth. A pixel takes the darkest tone
  of its own material where it touches a different part group (`moto_rig.PART_GROUPS`) that is more
  than `lines.min_depth_jump_m` (0.08 m) farther away. 132-150 line px per frame (computed). Tests at
  0.04 and 0.02 m changed little on C0, so 0.08 stays.
- **Part ids follow the colour.** `downscale_ids` takes the part from the supersamples that have the
  winning colour of the colour downscale, so a pixel's part (and its interior-line tone) agrees with
  its colour.
- **2-px gaps.** Where exactly two transparent pixels separate two parts, the outline would fill
  both. `close_gaps` gives the pixel next to the farther part that part's colour, so the seam is 1 px
  (equal depths are left alone, mirror-safe). Outline runs of 2+ px between body pixels,
  C0/R1/R2/R3: 2/7/8/6, round 1: 24/22/30/19 (computed, scratchpad `fix2/seams.py`).
- **Collisions and ground.** Every frame is checked for rider/bike mesh overlap (BVH triangle test,
  except the contacts in `moto_rig.ALLOWED_CONTACT`) and for elbow, knee, ankle and hip joints inside
  a bike part. Every part's lowest point must be above `-allow_below_ground_m` (1 mm). Current run: no
  collisions; lowest point 0 to 1e-5 m (the tyres); IK error 3e-8 m.
- **Palette.** Each colour is one hex (3 tones derived) or a list of 1-3 tones. The palette is
  built by `blender/palette_tones.py`, which the Blender script and the driver share. The driver
  checks the colour budget and contrast from the config before Blender starts and lists the tones
  each material adds (a helmet-only colour change now fails in 0.11 s instead of after the render;
  measured). Palette now: 12 tones + outline = 13 of 15; closest pair 38.7 (`#2a2a33` vs outline),
  computed.

### Method decision: C (8x supersample, "mode" downscale), tie with B

Same pose set, palette snap, spur trim, despeckle, gap close, interior lines and outline for every
method. Noise is counted on body pixels only (outline and interior-line pixels excluded):

| Method | Stray px, 7 frames | Thin px, 7 frames | Pixelise s/frame |
|---|---|---|---|
| A: 1x direct | 46 | 1192 | 0.013 |
| B: 4x + mode | 44 | 1072 | 0.068 |
| C: 8x + mode | 40 | 1078 | 0.097 |
| D: 8x + box | 90 | 1368 | 0.093 |
| E: 8x + nearest | 46 | 1210 | 0.020 |

Computed by `render_riders.py` (`checks.json`, run `build/fix2`, 2026-11-30). "Stray" = body pixel
matching none of its 4 neighbours. "Thin" = body pixel 1 px wide across x or across y. L frames are
flips of R frames, so each R count appears twice in the 7-frame sums. B and C are within 4 stray px
and 6 thin px: a tie. C stays the default; B is the cheaper choice (k4 render 0.034 s vs k8 0.069 s
per frame). Box blends colours across band edges (most noise). Nearest at even k samples off-centre
(upright body 63 px, contact rows 87 and 88). Pixelise is slower than in round 1 (C 0.097 vs 0.061 s)
because the part-id downscale now runs the colour downscale a second time.

Despeckle works colour by colour, in packed-RGB order, and repeats until stable, so a two-colour
checkerboard collapses. Silhouette spurs (opaque pixels with at most one opaque neighbour) are
trimmed before the outline.

### Speed (measured 2026-11-30, `checks.json` timing; laptop shared, load average 0.39 at start)

- Blender call: 4 rendered poses x (colour k = 1, 4, 8 + id k = 1, 4, 8 + shadow) = 28 renders in
  3.70 s wall clock, including start-up and the first shader compile (first render 0.82 s).
- Render per frame after the first (median): colour k1 0.027 s, k4 0.034 s, k8 0.069 s; id k8 0.053 s;
  shadow 0.047 s.
- `--sizes all` adds one Blender call per extra size; the whole run with 48, 32 and 24 px took
  15.3 s (measured once with `/usr/bin/time`).

### Checks

- `python3 tools/pixelize.py --selfcheck`: synthetic soft-edged, gradient-filled input at k = 1,
  4 and 8 for every method. It asserts alpha is only 0/255, at most 15 colours, the canvas size
  is kept, the outline is exactly the closed 1-px 4-neighbour border, and mirrored input gives
  mirrored output (mode, box; also with interior lines). It also checks that the checkerboard
  collapses, a 2-px spur is trimmed, interior lines land on the near side only and need a depth jump,
  a 2-px gap closes from the far side (rows and columns, mirror-safe, not at equal depth), part ids
  follow the winning colour, and that the checker catches a gap and partial alpha.
- `render_riders.py` writes `checks.json`:
  - **problems** (exit code 1): colour budget or contrast (before Blender), sprite check per frame
    (binary alpha, colour count, closed 1-px outline), anchor off by more than 0.01 px, rider/bike
    collision, any part below the road, IK error over 1 mm, a left frame that is not an exact mirror,
    and an upright frame that differs from its own mirror by more than `c0_mirror_max_px` (both with
    `mirror_left`).
  - **warnings** (targets in `checks`, all guessed): at C0 the arm (upper arm to glove) >= 30 px and
    the exhaust >= 12 px per side, elbow x <= grip x, knee x <= tank half width + 0.05 m; the inside
    knee's screen distance from the bike centre plane grows at every step; the helmet sits >= 8 px
    inside the bike plane at full lean; the inside knee+shin >= 30 px at |roll| >= 25 deg; no exhaust
    outlet pixel touches a tyre pixel of the same colour; frame-to-frame stability (a part that pops
    in, or reverses, by more than 8 px). Extra sizes scale the px targets.
  - numbers: stray / thin / interior-line px per method and frame, mirror diff, tyre contact row,
    visible px per part and per group, `hang_px`, lowest point per frame, solved camera, upright px.
- Current run (OUT = scratchpad `build/fix2`): 0 problems for all 5 methods and all 3 extra sizes.
  Warnings at 64 px: inside knee+shin 22 px at R2 and 28 px at R3 (< 30; the tucked leg shows less);
  the tank, rear rim and front tyre come into view as the bike leans (front tyre 0, 0, 0, 14 px from
  C0 to R3), and the inside upper arm and swingarm go out of view. This is real geometry, left for
  the designer.

### Parameters a designer can change

| Where | What |
|---|---|
| `dims.json` | every bike and rider dimension in metres: wheel and tyre radii, tyre half widths and crown-arc radii, wheelbase, part centres and sizes, tail taper, exhaust ends, grip and footpeg points, torso length and pitch, limb lengths and radii, helmet size and offset, elbow and knee pole offsets |
| `sprite_config.json` `colours` | per material: one hex (3 derived tones) or a list of 1-3 hex tones; materials sharing a colour share palette slots |
| `sprite_config.json` `tones`, `outline` | `shadow_mul`, `highlight_mix`, `min_distance_rgb` contrast guard; outline colour |
| `sprite_config.json` `light` | `to_light` (world axes; keep x = 0 with `mirror_left`), `mid_from`, `highlight_from` band thresholds on dot(normal, light) |
| `sprite_config.json` `mirror_left` | left frames = flipped right frames (exact mirrors) or rendered mirrored poses |
| `sprite_config.json` `camera`, `canvas`, `sizes` | `type` (PERSP/ORTHO), `distance_m`, `height_m`, `look_at`, `target_upright_px`; `width_px`, `height_px`, `anchor_px`; extra upright heights for `--sizes all` |
| `sprite_config.json` `lean_steps`, `pose_upright`, `pose_full_right`, `pose_ease` | steps per side; pose keys `roll_deg, hip_shift_m, hip_drop_m, torso_yaw_deg, torso_roll_deg, head_roll_deg, knee_out_in_m, knee_out_out_m, knee_drop_in_m, tuck`; steps blend from upright to full lean, linearly or by (i/n) ** `pose_ease[key]` |
| `sprite_config.json` `style` | `helmet_scale`, `tyre_width_scale` (1 = real size) |
| `sprite_config.json` `lines`, `checks`, `shadow` | interior-line depth jump; check thresholds; shadow blob |
| `moto_rig.py` `BIKE_PARTS`, `RIDER_PARTS`, `PART_GROUPS`, `ALLOWED_CONTACT` | material per part; part groups for interior lines; allowed rider/bike contacts |
| `moto_rig.py` `SEGMENTS` | mesh resolution (keep counts even for exact mirrors) |
| `blender/palette_tones.py` | colour spec to tones, contrast guard, palette build (shared by the renderer and the driver) |
| `pixelize.py` | `MAX_COLOURS`, `OUTLINE` (CLI default), `ALPHA_CUT`, `MERGE_DIST` |
| `render_riders.py` | `METHODS`, `SHEET`, `ROAD`, `ATTACH_TOL_M` |

Colour budget: a single-hex colour costs 3 palette slots, a list costs its length, and a hex that
another material already uses costs nothing. Current livery: red 3 + metal 3 + cream 3 + dark 2 +
tail light 1 + outline 1 = 13 of 15. If the palette goes over 15, the driver stops before Blender and
lists the tones each material adds. For a rival livery, swap a shared hex everywhere it appears (for
example every `#d0302a` to one blue) instead of giving one material a new colour.

### Notes and known limits

- Shading is dot(world normal, light direction) through a constant ColorRamp into an Emission
  shader, not lights + Shader to RGB. No lights to calibrate and no cast shadows.
- Hands stay on the grips and feet on the pegs through analytic two-bone IK (error 3e-8 m now). If a
  dimension or pose change puts a grip out of reach (for example more hip shift or torso roll), the
  arm straightens and the IK check fails. The outside arm is at 0.559 of 0.58 m reach at R3 (modelled).
- The crown arc must reach the full lean: asin(half_width / crown_radius) >= roll, or `set_pose`
  stops. With half width 0.105 m and 45 deg, the crown radius can be at most 0.148 m. A wider tyre
  (`tyre_width_scale`) is the way to get a fatter tyre bottom.
- The round-1 knee check (inside knee outside the inside hip line) is gone: with a 0.20 m hip shift
  the hip moves past the knee on screen (`knee_out_px` R3 -5.9, still recorded). The hang-off check
  (knee distance from the bike centre plane) replaces it.
- The 3 lean steps are linear in roll; the front tyre pops in at R3 (14 px) and the tank grows
  0, 11, 25, 35 px. More steps (pending research) would smooth it. The screen is now 0, 4, 10, 15 px.
- At 45 degrees the leaned sprite spans most of the 96-px canvas: a larger lean or a wider rider
  needs a wider canvas.
- The 48-px size comes out 47 px tall (rounding of the scaled lens solve); 32 and 24 px are exact.
  At 24 px the arm is 4 px per side and the R2 inside knee+shin 2 px (warnings): small sizes may want
  their own simpler poses.
- `visible_px` comes from the id pass, which is not symmetrised for C0, so L and R counts can differ
  by 1 px (exhaust 22 / 21 at C0).
- The back stripe is still a 3-D part, so its width can change by 1 px between frames.
- Not done: dropping parts with fewer than 4 visible px (clip-ons and footpegs show 2 px each at C0).

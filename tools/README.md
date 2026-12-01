# tools

## Rider sprite toolchain (3-D model to retro pixel sprites)

A parametric bike + rider built in Blender (`blender/moto_rig.py`) is rendered through the flat sprite camera
(`blender/render_sprite.py`, headless), pixelised (`pixelize.py`), checked against the measured targets
(`measure_riders.py`) and published as sprites, sheets and the `riders` atlas. `render_riders.py` drives all of it.

Inputs (nothing is hardcoded in the tools):

- `assets/source3d/poses.json`: the sprite camera (`sprite_camera`: orthographic, 10 degrees down, 47.166 px/m;
  CONTRACT.md section 2), frame names, measured targets and tolerances, contact shift per lean step.
- `assets/source3d/dims.json`: bike and rider sizes in metres, each with a label (modelled / chosen) and a note.
- `assets/source3d/sprite_config.json`: light, tone rules, canvas and sizes, side-view angles, the lean poses
  (right side; left = mirror, rendered separately because the bike is asymmetric), skins and their variants,
  brake tones, interior lines, PBR roughness for the .blend, and `gate_waivers` (figures allowed
  outside tolerance, each with its reason).
  Pose overrides: `poses.lean_L2` / `lean_L3` (left-only tweaks after mirroring) and `skins.<id>.poses`
  (per skin, for part swaps such as r1's twin and r3's left silencer that change the leg gap).
- `design/palette.json`: colours; ramps follow the art-direction rule (`blender/palette_tones.py`).

### Run

```
python3 tools/render_riders.py                       # everything: render, pixelise, check, publish (exit 1 on any failed check)
python3 tools/render_riders.py --work DIR --skins player --only-full --no-views      # iteration (player, full size, rear views; never publishes)
python3 tools/render_riders.py --work DIR --skip-render                             # re-pixelise / re-check an earlier render
python3 tools/measure_riders.py --work DIR            # proportion gate on its own
python3 tools/character_sheet.py --work DIR           # character sheet on its own
python3 tools/pixelize.py --selfcheck                 # pixeliser unit checks
python3 tools/build_data.py --partial                 # then regenerate demo/data.js
```

Intermediate files go to `--work` (default: a folder in the system temp dir), never into the project.
A full build (7 skins x 7 lean frames x 5 view angles x 3 sizes; colour pass, tread-B colour pass and part-id
pass each) takes about 250 s on the owner's laptop (measured 2026-12-01).

### Output

- `assets/sprites/player/`, `assets/sprites/rivals/<id>/`: `<frame>.png`, `<frame>_b.png` (brake, rear view
  only), `<frame>#y<deg>.png` (side views -40, -20, 20, 40), `@2` / `@4` small sizes rendered through the same
  camera at 1/2 and 1/4 size; `_contact.png` (labelled sheet, 4x) and `_lean.gif` (L3 to R3 and back, 4x, 80 ms).
- Crash frames (CONTRACT.md 3.1, owner's point 16): `<skin>/crash_rider_1..8` (the rider alone: thrown up, three
  steps of a forward turn in the air, landing low, two steps of a roll, lying still face down and spread) and
  `<skin>/crash_bike_1..6` (the bike alone: tipping over, three steps of a flip, sliding on its side, lying at rest),
  full, `@2` and `@4`, no side views and no `_b`; atlas anchor = bottom row, centre column of the trimmed box.
  Per rider folder: `_crash.png` (labelled, 4x, full and @2) and `_crash.gif` (4x, rider 1-8 beside bike 1-6,
  100 ms per frame; the bike holds pose 6 for the last two frames).
- `assets/sprites/fx/shadow_crash.png`: one flat oval ground shadow (64 x 9 px, `global.shadow`) for every flying or
  tumbling crash sprite.
- `assets/sprites/fx/shadow_<frame>[#y<deg>].png`: the ground shadow shared by all riders.
- `assets/sprites/fx/tread_<frame>[#y<deg>][@2|@4].png`: turning tyre (CONTRACT.md 3.1). The frames carry tread
  pattern A; the overlay holds the tyre pixels of pattern B (bands turned by half a pitch) that differ, shared by
  all skins (kept only where every skin's pattern B differs from its pattern A, so a rival part over the tyre is
  never painted over): 105 overlays, 3654 px; a size where nothing changes would get no overlay (none at present).
- `assets/sheets/riders.png` + `.json`: trimmed atlas, anchors per CONTRACT.md 3.2, ppm 47.166 / 23.583 / 11.791.
- `assets/sprites/character-sheet.png` + `.md`: lean frames, side views, the 7-rider line-up, small sizes and the
  measured-vs-target table.
- `assets/source3d/comet_rs7.blend`: the player's bike + rider, upright, PBR materials (full builds only).

### How a frame is made

1. Camera: orthographic, behind the bike, looking forward and down by 10 degrees, exactly 47.166 px per metre
   (x size scale) everywhere; lens shift puts the rear contact on a fixed canvas point. Camera proof on every
   build: a 1 m vertical pole on the anchor renders 46.45 px tall (PPM cos 10) and a 1 m line on the road
   pointing forward renders 8.19 px tall (PPM sin 10), both standing on the contact (tolerance 0.5 px).
2. Pose: hips, torso (pitch, roll, yaw), head, knee and elbow pole offsets per lean step; arms and legs by
   two-bone IK onto grips and pegs (at lean steps 2-3 the inside heel drops out and down off its place over the
   peg, ball of the foot on the peg, so the inside leg closes the leg gap below); the bike rolls about the line through both tyre crown centres, so the
   contact stays put. Side views turn the whole rig about the vertical axis through the contact
   (+ angle = the bike's left side shows).
3. Toon shading: emission materials with a constant colour ramp on dot(normal, light), at most three flat tones
   per material; decals (helmet stripe, back chevron, tail panel, plate number) from Generated coordinates.
   The tyre is lit from the upper left so its tones run down its length (dark base, lifted band, no sheen).
   Tread (owner's point 14, `moto_rig.TREAD` = [15, 0.36, 82, 138]): 15 light bands per turn in the white-ramp
   shadow grey #afaaa9 (luminance ratio 7.65 against #1a1820), each 0.36 of the 24-degree pitch, across the whole
   crown but only 82..138 degrees round from the contact towards the rear, i.e. about 10..24 rows up at full size,
   so the lowest rows stay plain dark. Pattern B is the same render with the bands turned by half a pitch
   (3 rows). Upright: pattern A bands at rows 14-16 and 20-22 up, pattern B at 12-13, 17-19 and 22-24; the
   overlay changes 96 px. Smaller sizes use coarser bands (`moto_rig.TREAD_N`: 10 per turn at @2, 6 at @4),
   because 15 per turn is a 3-row pitch at @2 and 1.5 rows at @4 and the bands vanish.
4. Pixelise: 8x supersample, "mode" downscale, snap to the skin palette (15 colours with the outline), interior
   lines in each material's darkest tone where part groups meet with a depth jump, an outline-coloured seam where
   the rider overlaps the bike (`pixelize.front_seam`), accidental openings filled (`pixelize.fill_small_holes`;
   fewer than `min_open_px` transparent pixels after the outline: full 8, @2 6, @4 4), 1-px outline.
5. Crash frames: `sprite_config.json` `crash` holds a small pose table. A rider pose is a free pose
   (`moto_rig.crash_joints`): a whole-body turn (`body`, XYZ Euler degrees about the hip centre; 0 = upright with the
   back to the camera, x -90 = face down along the road), `spine_deg`, `head_deg`, and wrist / ankle targets from the
   shoulders / hips; two-bone IK with the dimension sheet's limb lengths, elbows bending back and out, knees forward,
   feet square to the shins. A bike pose is the same turn of the bike about its middle. `moto_rig.set_crash` hides
   the other half (rider or bike), and centres the screen box on the crash canvas (176 x 128 at full size); the
   frames then go through the same pixeliser and palette; loose pieces under 20 px (a footpeg off the body) are
   dropped (`render_riders.drop_islands`). The riding poses are unchanged.
6. Shadow: the vertical projection of every part onto the road, rendered by the sprite camera in `global.shadow`,
   nothing clipped (upright about 28 x 16 px around the tyre; at lean it stretches under the rider to the inside).

### Checks (all in one run; any failure gives exit 1)

- Camera proof; every frame (and every frame with its tread overlay) binary alpha, at most 15 colours, closed 1-px outline; contact rendered on the canvas
  anchor; lowest tyre row on `ay` (side views: up to 3 rows above it, the tyre seen at an angle).
- Tread bands (`render_riders.tread_bars`, owner's point 14): in every rear frame of every skin, each pattern shows
  at least 2 light bands at full size and 1 at @2 (a band = a 4-connected patch of >= 3 light pixels, luminance
  ratio >= 2 against the dark tyre, among the overlay's pixels). @4 is not gated (the bands are 1-2 px there).
- Rig: no rider/bike interpenetration outside the allowed contacts (`moto_rig.ALLOWED_CONTACT`), no joint inside
  a bike part, nothing under the road, hands on the grips and feet on the pegs within 1 mm.
- Silhouette openings on every skin, rear view, full size (`measure_riders.holes_problem`): none at steps 0-1,
  exactly the leg gap at steps 2-3 (any skin can be the local rider in LAN play).
- Crash frames (`render_riders.crash_checks`): every crash frame binary alpha, at most 15 colours, closed 1-px
  outline; 7 skins x 14 poses x 3 sizes present (294 atlas keys) plus `fx/shadow_crash`; the lying rider's box
  (`crash.lying_px`: 65 x 31 px, +-6, every skin); each step differs clearly from the one before (share of
  differing silhouette pixels, anchored bottom-centre, at least `crash.min_step_diff` = 0.25 at full size; @2 is
  reported).
- Proportion gate on the player (`measure_riders.py`, every tolerance = poses.json `tolerance_px`, 2 px): box,
  tail light, helmet (top 8 rows and the helmet part), upright bands and widths (tyre = the tyre part), upright
  legs (`w_lower_legs`, `boot_sole_row` from poses.json `upright_legs`), `spine_in` at steps 1-3 (helmet part
  at least 1 px inside the hump part: the centre line tilts into the bend, owner's point 6), the lean sweep (tail light x minus the contact shift stays within 4 px of the
  upright value), and silhouette openings (none at steps 0-1; at steps 2-3 exactly one, the road strip between
  the inside leg and the bike, at least 2 px wide). Waived figures are listed with their reasons in
  `sprite_config.json`.

### Known limits

- The sprite's lowest row (the outline under the tyre) is the anchor row `ay`; the true contact sits 0.4 px above
  it (`canvas.lift_px` 1.4), so "up" figures include that 0.4 px.
- Step 3 keeps the outside glove out of the top 8 rows only by a little: the grips are 8 cm lower than the
  dimension sheet, the outside hand holds the inner end of its grip (`grip_in_out_m` 0.07) and the screen and
  fairing sit 2 cm lower; the top-8-row helmet x passes by 0.03 px (34.73 against 36.7, tolerance 2).
- Bike roll is 23.5 / 34 / 46 degrees, not the 23 / 32 / 39 of the rigid-point estimate: the bike rolls about
  the tyre crown centre (0.10 m up), which needs more roll to put the tail light at the measured x.
- Step 3 box width is 56 px against 58 (in tolerance): the inside knee is pushed into the bend and the inside leg
  is 1.5 x thicker (`leg_girth_in`), with the hips and torso where the helmet target puts them.
- The leg gap and the boot on the road pull against each other (fixed limb lengths, foot on the peg): a small
  gap (at most 9 px wide) needs the shin folded back under the thigh, so the inside boot sits on the peg and the
  shin's lowest pixel is 6-8 px above the contact row at steps 2-3 (it was 3 with a 17-px-wide gap).
- Rider-to-tank and rider-to-exhaust clearances are a few centimetres: after any pose or dims change, build all
  skins, not only the player.

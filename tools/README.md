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
- `assets/sprites/fx/shadow_<frame>[#y<deg>].png`: the ground shadow shared by all riders.
- `assets/sprites/fx/tread_<frame>[#y<deg>][@2|@4].png`: turning tyre (CONTRACT.md 3.1). The frames carry tread
  pattern A; the overlay holds the tyre pixels of pattern B (wheels turned by half a band) that differ, shared by
  all skins (kept only where every skin's pattern B agrees). A size where nothing changes gets no overlay.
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
   The tyre is lit from the upper left so its bands run down its length (dark base, lifted band, grey sheen on
   the crown; the sidewall has no sheen); 12 tread bands around the wheel (`moto_rig.TREAD_BANDS`) break the
   sheen and the face into dashes; pattern B is the same render with the bands turned by half a band.
4. Pixelise: 8x supersample, "mode" downscale, snap to the skin palette (15 colours with the outline), interior
   lines in each material's darkest tone where part groups meet with a depth jump, an outline-coloured seam where
   the rider overlaps the bike (`pixelize.front_seam`), accidental openings under 4 px filled
   (`pixelize.fill_small_holes`), 1-px outline.
5. Shadow: the vertical projection of every part onto the road, rendered by the sprite camera in `global.shadow`,
   nothing clipped (upright about 28 x 16 px around the tyre; at lean it stretches under the rider to the inside).

### Checks (all in one run; any failure gives exit 1)

- Camera proof; every frame (and every frame with its tread overlay) binary alpha, at most 15 colours, closed 1-px outline; contact rendered on the canvas
  anchor; lowest tyre row on `ay` (side views: up to 3 rows above it, the tyre seen at an angle).
- Rig: no rider/bike interpenetration outside the allowed contacts (`moto_rig.ALLOWED_CONTACT`), no joint inside
  a bike part, nothing under the road, hands on the grips and feet on the pegs within 1 mm.
- Proportion gate on the player (`measure_riders.py`): box, tail light, helmet (top 8 rows and the helmet part),
  upright bands and widths, and the lean sweep (tail light x minus the contact shift stays within 4 px of the
  upright value), and silhouette openings (none at steps 0-1; at steps 2-3 exactly one, the road strip between
  the inside leg and the bike, at least 2 px wide). Waived figures are listed with their reasons in
  `sprite_config.json`.

### Known limits

- The sprite's lowest row (the outline under the tyre) is the anchor row `ay`; the true contact sits 0.4 px above
  it (`canvas.lift_px` 1.4), so "up" figures include that 0.4 px.
- At full lean the outside glove on its grip and the outside arm stand inside the top 8 rows next to the helmet,
  so the top-8-row helmet x figure at step 3 is waived (the helmet part's own figures are gated and pass).
- Bike roll at step 3 is 43 degrees, not the 39 of the rigid-point estimate: the bike rolls about the tyre crown
  centre (0.10 m up), which needs more roll to put the tail light at the measured x.
- Rider-to-tank and rider-to-exhaust clearances are a few centimetres: after any pose or dims change, build all
  skins, not only the player.

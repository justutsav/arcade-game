# tools/scenery

Roadside sprites, the start / checkpoint / goal gantry, the parallax backgrounds and the `roadside` atlas
(CONTRACT.md 3.2, 3.3; look: `design/art-direction.md` sections 2 and 7).

```sh
python3 tools/scenery/build_all.py      # rebuild everything, then run every check (exit 1 on a problem)
```

All art is drawn procedurally in Python (PIL + numpy), directly in palette colours. No Blender step.

| File | What |
|---|---|
| `lib.py` | `Sprite` canvas in metres (x from the centre line, y up from the ground), masks on pixel centres (no anti-aliasing), shading bands (`bands()`: the art-direction section 2 rule), key light (upper left, slightly toward the camera, toon thresholds 0.33 / 0.66), own 5x7 lettering, contract checks (`sprite_problems`, reusing `tools/pixelize.py` `add_outline` / `check_sprite`) |
| `objects.py` | one function per object id of `design/palette.json`, plus `gantry()` (art direction 7.4) |
| `backgrounds.py` | far and near layer per theme, seamless by construction (periodic profiles, wrapped shapes) |
| `build_all.py` | sizes, files, contact sheets, atlas, preview, checks, `tools/build_data.py --partial` |

## Outputs

- `assets/sprites/roadside/<theme>/<object>.png` (24 objects) and `_contact.png` (2x, labelled with metres, px and ppm)
- `<theme>/chevron_board_l`, `<theme>/wood_fence_sign_l`: the arrow signs pointing left (mirror copies)
- `<theme>/gantry` (START, with five lamp pods), `<theme>/checkpoint` (GATE), `<theme>/goal` (GOAL): theme accent
  hazard stripes and the theme sponsor's banner (K = KESTREL, N = NOVABRAKE, A = ARCWIRE)
- `assets/sprites/roadside/common/{gantry,checkpoint,goal}.png`: the same gantries with a neutral orange accent
  (`#ff6a1a`) and COMET CUP ("C") banners, for tracks that use the `common/` keys
- `assets/backgrounds/<theme>_far.png` (640 x 64), `<theme>_near.png` (640 x 40), `_preview.png`
  (sky bands + far + near at 320 px, scroll 0 and a window across the wrap, 2x)
- `assets/sheets/roadside.png` + `.json` (keys `<theme>/<object>`, `common/<id>`; 1024 px wide shelf pack)

## Sizes and anchors

- `ppm` per object = min(rider `PPM` from `road.json`, 160 / longest side in metres), then lowered so the width is an
  odd number of pixels. Odd widths put the anchor column exactly on the centre line, so symmetric art stays
  symmetric. Every sprite is within 5 % of `w_m x h_m` at its ppm (checked).
- The body is drawn 1 px inside the canvas; the outline ring fills that border. Anchor = the bottom (outline) row,
  the centre column, kept through the trim.
- Gantry geometry comes from `road.json` and art direction 7.4: towers 2 m wide, 2 m outside each rumble strip,
  beam underside 6.5 m, top 9.0 m, lamp pods to 10.0 m. Width 2 x (5.328 + 2 + 2) = 18.656 m, at 8.5 px/m = 159 px.
  Clear opening between the towers 14.656 m wide and 6.5 m high (checked: the centred 11.5 x 4.5 m box is empty).
- The ice arch (14 x 7 m) also spans the road: legs from 5.9 m off the centre line, spring line 4.7 m; same
  opening check.
- Start lamps (`gantry` only): five 5 x 5 px lenses at sprite rows 2-6, columns 57-61, 67-71, 77-81, 87-91, 97-101
  (anchor column 79, so lamp centres at -20, -10, 0, +10, +20 px). They are drawn unlit; the engine draws the lit
  state over them.

## Checks (all in `build_all.py`)

Per sprite: binary alpha, <= 15 colours incl. outline, closed 1-px outline, <= 160 px per side, size within 5 % of
`w_m x h_m` at its ppm, every colour a palette colour or one of its bands. Gantries and ice arch: clear opening.
Per background: width 640, height (far <= 64, near <= 40), binary alpha, palette colours, seam test (column 639
against column 0: largest RGB step, mean step per row, alpha flips, compared with the 639 inner column pairs; fails
if the mean step is above their 99th percentile). Atlas: every rectangle inside the sheet, no overlap, pixels equal
to the sprite files. Finally `tools/build_data.py --partial` must print no roadside / scenery / background problem.

## Notes

- Objects are drawn front-on for the chase camera. Buildings that stand on one side only show the flank facing the
  road (barn, hut: right flank in shade; chalet: left flank, lit), receding toward the camera height.
- Lettering is our own 5x7 glyph set at 2x / 3x (2-px stems), not the HUD font.
- Random detail (stones, clumps, palms in the backgrounds) uses fixed seeds, so a rebuild gives identical files.

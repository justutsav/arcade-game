# 06 - Targets: what the demo must match, and where each number comes from

This note turns the measurements of notes 02 and 03 into the numbers the demo is built to:
`assets/roads/road.json` (camera, road, handling) and `assets/source3d/poses.json` (lean frames).
Re-derive at any time: `python3 reference/measure/targets.py --check`.

Labels: **measured** (read off the reference video), **sourced** (a cited document says it), **computed** (script
named), **modelled** (assumption named), **guessed** (not confirmed).

## 1. Lead's own rechecks of the key measurements (2026-12-01)

| Figure | Research value | Lead recheck | How |
|---|---|---|---|
| Upright sprite box | 31 x 71 px, x 152-182, y 151-221 | fits exactly | measured by eye: box lines drawn on frame 1800 (t = 30.000 s) at 6x |
| Full-lean sprite box | 58 x 53 px, x 139-196, y 169-221 | fits; shadow tip goes about 3 px past the box | measured by eye: frame 1348 (t = 22.467 s) at 6x |
| Road width law | w(y) = 5.23 x (y - 125.9) px | slope 5.227, zero row 125.95 | measured: road edges on rows 138 (x 137-199) and 182 (x 24-316), frame at 19.0 s; computed from those 2 rows |
| Colour runs per second at 280 km/h | 28.2 (median of 6 windows) | 26.6 (one window, 29.5-34.5 s, pixel (2, 150)) | measured: 133 colour changes in 300 frames; my count is 6 % lower |
| 0 to 280 km/h | not in the notes | about 8.5 s | measured by eye: speed readout every 0.5 s from t = 13.0 s: 5, 40, 72, 99, 124, 146, 166, 183, 199, 212, 225, 235, 246, 254, 262, 268, 275, 280 |

## 2. Camera and road (all in `road.json`)

Model: level pinhole camera, `row = horizon_y + f * (cam_h - height) / depth` (CONTRACT.md section 2).

| Value | Number | Label | Derivation |
|---|---|---|---|
| Screen | 320 x 224, 60 Hz | sourced | MAME `segaorun.cpp` screen config (note 01) |
| `horizon_y` | 125.9 | measured | row where the road width reaches zero (note 02, A1) |
| Length of one colour band | 2.758 m | computed, modelled | 280 km/h / 28.2 runs per second; assumes the speed readout is real world speed |
| `f * cam_h` | 317.0 px m | computed | band length / 0.0087 (band step in 1/(row - 125.9), note 02, A4) |
| `player_z_m` | 3.299 m | computed | 317.0 / (222 - 125.9): the tyre's bottom edge is on row 222 |
| `f_px` | 155.6 px (horizontal field of view 91.6 degrees) | computed, modelled | the top of a real-size rear tyre (outer diameter 0.636 m, note 04) must land on row 192, where the reference tyre starts |
| `cam_h_m` | 2.037 m | computed | 317.0 / 155.6 |
| `ppm` (pixels per metre at the player) | 47.17 | computed | 155.6 / 3.299 |
| Helmet top of our rider | about 1.34 m | computed | needed for the upright sprite to reach row 151; lies between note 04's full tuck (1.287 m) and riding pose (1.396 m) |
| Road width incl. rumble | 10.66 m (`half_width_m` 5.328) | computed | 5.23 x cam_h |
| Lanes | 2, one dashed centre line | measured | note 02, A3 |
| Rumble / edge line / centre line | 6 % / 1.7 % / 1.05 % of road width | measured | note 02, A3 |
| `segment_m` | 0.9194 m, 3 segments per colour band | computed, modelled | band / 3 (3 per band is a free choice for smooth curves) |
| `draw_segments` | 164 (151 m) | computed | 317.0 / (128 - 125.9): the reference road tip is cut at row 128 |
| Fog | none | measured | note 02, A3 |
| Hardest curve | 0.44 degrees per segment | computed | road tip moves 98 px (p95) at 151 m: 2 x 98 / (155.6 x 151) rad per metre |
| Hill range | ground top between rows 86 and 159 (flat: 128) | measured | note 02, A5 |
| Near background layer | scrolls 1.33 x the far layer | measured (one curve) | note 02, A6 |
| Top speed / boost | 280 / 324 km/h | sourced | note 02, C1 |
| Acceleration | dv/dt = (324 - v) / 4.28 s, capped at 280 (0-280 km/h in 8.5 s) | modelled | least-squares fit to the lead's readout in section 1 (rms 0.36 km/h, demo critic 2026-12-01); was 320 / 4.3 s (rms 2.84 km/h, 8.87 s) |
| Lean entry | steps held 2 then 3 frames (straight to full lean in 5 frames) | measured | note 03, section 3.4 |
| Lean exit | steps held 3 then 2 frames | modelled | the reference shows two exit rhythms (6+3 and 3+2 frames); the faster one is used |
| Off-road shake | sprite moves 1 px vertically, 2 frames on, 2 off | measured | note 03, section 4 |
| Tyre tread | 2 patterns, each held 5 ticks at 280 km/h (`tread_phase_m` 6.5 m), slower at lower speed | measured (2 patterns, 4-6 frames each), modelled (tied to distance) | note 03, section 4 |

Depth-scale uncertainty: with my own band count (26.6) every depth (band length, `player_z`, camera height, road
width in metres) grows by 6.0 % (computed). Screen-space figures (rows, pixel sizes, the width law) do not change.

## 3. Lean frames (all in `poses.json`)

Three lean steps per side plus upright; left frames are mirror images of right frames (measured, note 03).
Targets are in screen pixels, measured from the tyre contact point: `x_in` towards the inside of the turn, `up`
above the contact row. Mean of the left and right poses of note 03, section 3.3.

| Step | Box w x h | Tail light (x_in, up) | Helmet (x_in, up) | Contact shift | Apparent axis |
|---|---|---|---|---|---|
| 0 upright | 31 x 71 | (0, 35.3) | (0, 66.1) | 0 | 0 |
| 1 | 35 x 69 | (13.2, 31.3) | (13.0, 63.7) | 9.5 px = 0.201 m | 23 degrees |
| 2 | 45 x 61 | (18.7, 28.4) | (26.1, 55.5) | 17.5 px = 0.371 m | 35 degrees |
| 3 full lean | 58 x 53 | (25.1, 27.6) | (36.7, 47.3) | 23.0 px = 0.488 m | 43 degrees |

All measured (note 03); the metre values are computed (px / 47.166). Tolerance for our frames: 2 px.

### 3a. The sprite is a flat view, not the road camera's perspective (corrected 2026-12-01)

First reading (wrong, kept here as a warning): the sprite as seen by the road camera of section 2, 2.04 m up and
3.30 m behind. That camera looks down on the bike by 32 degrees at the tyre and shrinks everything ahead of it. Sprites
rendered that way had a small rider on a large rear tyre, hidden legs, and needed contorted poses to reach the targets.
The owner saw it at once on the first rebuilt frames.

The measured upright sprite fits an **orthographic view from behind, about 10 degrees above the horizontal, at
47.17 px per metre** (all computed by `targets.py`, section "sprite camera"; real sizes from note 04):

| Evidence | Measured | Flat view at 10 degrees gives |
|---|---|---|
| Shadow height | 16 rows | a bike about 2.05 m long: 2.05 x 47.17 x sin(elevation) = 16 at 9.5 degrees |
| Sprite height | 71 rows | 70.4 rows with the helmet top at 1.34 m, 1.0 m ahead of the rear contact |
| Rear tyre, visible | 30 rows | 29.5 rows for a 0.636 m tyre |
| Tail light | 35.3 rows up | a light 0.81 m above the road, 0.3 m behind the contact |
| Helmet centre | 66.1 rows up | 1.25 m above the road, 1.0 m ahead (note 04 gives 1.251 m) |
| Widths without the 2 outline pixels | helmet 13, shoulders 24, elbows 31, knees 30, tail unit 21, tyre 12 px | 0.23, 0.47, 0.62, 0.59, 0.40, 0.21 m: real sizes, with no shrink for parts further ahead |

So rider sprites are rendered with the flat sprite camera (`poses.json`, `sprite_camera`). The road keeps the
perspective camera of section 2.

Lean targets read through the flat view (computed, `targets.py`; rigid point, tail light 0.813 m up and 0.3 m behind
the contact, helmet centre 1.247 m up and 1.0 m ahead; mean of the angle from the sideways offset and from the height):

- **Bike roll about 23 / 32 / 39 degrees** (23.4 / 32.2 / 39.1) from the tail light.
- Body lean about 15 / 31 / 43 degrees (14.7 / 30.8 / 43.1) from the helmet: at step 1 the rider stays more upright
  than the bike, at step 2 in line with it, at step 3 a little further in and lower.
- These agree with the on-screen "apparent axis" of 23 / 35 / 43 degrees, as they should in a flat view.
- "Contact shift": on screen the seat stays near the centre and the tyre contact swings to the outside of the turn.
  The engine therefore draws each lean frame with its anchor moved outward by `contact_shift_m`.

Upright silhouette, rows from the top of the 71-row sprite (measured, note 03, section 2): helmet rows 0-7
(13 px wide), torso and arms rows 8-31 (shoulders 24, elbows 31, hands 30 px), tail and seat rows 32-40 (tail unit
21 px, 30 px with the knees), rear tyre rows 41-70 (12 px wide). Tail light 8 x 4 px. Shadow 29 x 16 px on the
road around the tyre.

## 4. Not matched on purpose, or open

- Art, colours, names, courses, HUD arrangement: original (design/art-direction.md). Only proportions, pose geometry,
  road geometry and timing follow the reference.
- The reference draws far rivals larger than true perspective (26 px tall where perspective gives 24, measured; a
  further one about 19 px against 14, not confirmed). The demo uses true perspective.
- Crash, tumble and remount frames: the reference video contains no crash, so there is nothing to measure.
- Brake light: the reference tail light never changes in 197 sampled frames (measured). Ours lights up when braking:
  a design choice.

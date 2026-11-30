# 07 - Match report: the playable demo against the reference figures

Written by the demo critic, 2026-12-01. Nothing in the demo was changed. Every number is labelled:
**measured** (read from frames or game state captured from our demo, method named), **computed** (calculation named),
**modelled** (assumption named) or **guessed** (not confirmed). Reference figures come from notes 02, 03 and 06.

## How the demo was measured

- All measurements drive `demo/index.html?capture=1` through the capture API (`demo.step`) in headless Chromium
  (Playwright) on the project's server at http://127.0.0.1:8765/. Scripts (in the session scratchpad,
  `build/demo-critic/`): `runs.py` (whole-course runs), `analyse.py` (statistics), `oneoff.py` (single checks),
  `collide.js` (collision and curve probes on the real `sim.js` in node).
- Whole-course runs: autoplay, seeds 1 and 7, all three courses (coral-causeway, maple-ridge, aurora-pass), from the
  start signal to the goal: 6 runs, 29,833 race frames. For every race frame the same game state was drawn a second time
  without sprites, riders and HUD, and the ground-top row and the road tip were read from those pixels.
- "Clumsy" run (modelled): the same autoplay with the rider's speed capped at 85 % of the autoplay mean speed of that
  course (seed 1). Steering stays the autoplay's own, so this is a generous model of a weaker player.
- Single checks use measurement rigs, named where used: "flat rig" = every curve and hill of the loaded course set to
  zero, rider upright and centred.
- Gates (run 2026-12-01): `python3 tools/engine_check.py` 19 of 19 PASS; `node tools/track_check.js` OK (3 courses);
  `node tools/track_selfcheck.js` OK.

## Match table

| # | Figure | Reference | Ours | Difference | Verdict (tolerance) |
|---|---|---|---|---|---|
| 1 | Vanishing row (flat straight) | 125.9 | 125.9 (computed from our measured widths 74 px at row 140 and 284 px at row 180) | 0 | match (+-0.5) |
| 1 | First ground row | 128 | 128 (measured, flat rig) | 0 | match (+-1) |
| 1 | Road width rows 140 / 160 / 180 / 200 | 73.7 / 178.3 / 282.9 / 387.5 px (law 5.23 x (row - 125.9)) | 74 / 178 / 284 / 388 px (measured pixels; row 200 from the renderer's row width, both edges are off screen there) | +0.3 / -0.3 / +1.1 / +0.5 | match (+-3 px) |
| 1 | Rumble per side | 6 % (15-17 px of 262 at row 176) | 16 of 262 px = 6.1 % at row 176; 11 of 178 = 6.2 % at row 160 (measured) | +0.1 pt | match (5.7-6.5 %) |
| 1 | Edge line | 1.7 % (4-6 px at row 176), 4 px gap after the rumble | 4 px = 1.5 % at row 176, 3 px = 1.7 % at row 160; gap 4 px (measured) | -0.2 pt | match (reference range 1.5-2.3 %) |
| 1 | Centre line | 1.05 %, dashed | 3 of 262 px = 1.15 % at row 176, dashed on light bands (measured) | +0.1 pt | match (1-px rounding) |
| 2 | Colour bands past a ground pixel at 280 km/h | 28.2 per s (lead's recount 26.6) | 28.0 per s (measured: 140 colour changes in 300 frames at pixel (2, 150), flat rig, 280.0 km/h held) | -0.7 % (+5.3 % against 26.6) | match against 28.2 (+-3 %) |
| 2 | 0 to 280 km/h | about 8.5 s | 8.87 s from 5 km/h on throttle only (measured trace); 8.47 s in autoplay, where boost cuts in above 270 km/h | +0.37 s (+4.4 %) | minor defect (+-0.2 s) |
| 2 | Speed readout every 0.5 s from 5 km/h | 5, 40, 72, 99, 124, 146, 166, 183, 199, 212, 225, 235, 246, 254, 262, 268, 275, 280 | 5, 40, 70, 98, 122, 144, 163, 181, 196, 210, 222, 233, 242, 251, 258, 265, 271, 277 (measured) | 0 to -4 km/h, rms 2.84 km/h (computed) | minor defect (+-2 km/h) |
| 2 | Top speed / boost | 280 / 324 km/h | 280.0 / 324.0 km/h (measured); 280 to 324 takes 2.18 s (measured; no reference) | 0 | match |
| 3 | Road tip x over whole courses | p5 78 / median 162.5 / p95 257.5, extremes about 61 and 261 | p5 120 / median 160 / p95 201, min 61, max 256 (measured, 29,833 frames); per course p5/p95: coral 137/187, maple 118.5/201, aurora 110/214 | p5 +42 px, p95 -56.5 px | **defect, major**: the hardest curve exists but is rare |
| 4 | Ground-top row over whole courses | p1 86 / median 128 / p99 159 (min 81); 27.9 % of frames at row 128 (computed, 1694 / 6074) | p1 110 / median 127 / p99 143, min 105, max 155; 8.8 % at row 128 (measured) | p1 +24 rows, p99 -16 rows | **defect, major**: hills too gentle |
| 5 | Lean pose share (race frames) | upright 33 %, step 1 5 %, step 2 10 %, step 3 52 % | autoplay: 39.9 / 33.7 / 13.7 / 12.7 % (measured, 6 runs) | step 1 +28.7 pt, step 3 -39.3 pt | **defect, major** |
| 5 | Pose run length (median frames) | upright 11, step 1 2, step 2 3, step 3 16-17 | upright 1, step 1 3, step 2 3, step 3 1 (measured) | upright and full lean flicker | **defect, major** (chatter) |
| 5 | Lean entry hold | 2 then 3 frames (429 of 438) | 2 then 3 (gate exact; 40 of 65 full entries in autoplay) | 0 | match |
| 5 | Lean exit hold | 3 + 2 (modelled, reference also 6 + 3) | 3 + 2 (gate exact) | 0 | match |
| 6 | Near / far background scroll | 1.33 | 1.325 (measured: rows 95-124 shift 53 px while rows 70-94 shift 40 px between two headings) | -0.4 % | match (+-3 %) |
| 7 | Stage duration | median 31.25 s, range 27.75-39.75 (expert) | autoplay median 27.6 s, range 24.05-31.33 (measured, 18 stages) | -3.6 s (-12 %) | minor defect (+-1.5 s) |
| 7 | Seconds left at each checkpoint (before bonus) | 4-30 s (expert) | autoplay: coral 11.3-11.5 / 23.2-27.2 / goal 37.9-39.7; maple 8.0-8.6 / 15.6-18.5 / goal 24.9-27.1; aurora 2.8-3.3 / 10.0-10.7 / goal 19.7-21.7 (measured) | aurora checkpoint 1 below the reference range | **defect, major** (aurora) |
| 7 | Clumsy run (85 % of autoplay speed) | course must be winnable | coral goal (5.7 / 14.2 / 22.6 s left); maple goal (1.4 / 4.8 / 8.3 s left); aurora TIME UP in stage 1: with the limit lifted stage 1 took 32.95 s against 31 s (measured, modelled player) | aurora -1.95 s | **defect, major** |
| 7 | Start timer / checkpoint bonus | 45 or 50 s / +24-25 first, then +29-35 (median 32) | 39, 36, 31 s / 40, 36, 38 s every time (read from the course files) | start 9-19 s lower | see defect T2 |
| 8 | Rival height against base row | reference larger than perspective: 26 px at row 157 (perspective 24) | true perspective of our 74 px sprite: 24 px at row 156 (depth 10.19 m), 55 px at depth 4.5 m, 12 px at 20 m (measured, single rival rig) | -2 px at row 157 | match to our rule (true perspective, note 06 section 4) |
| 8 | Far rivals | visible to the horizon (19 px at about 41 m, not confirmed) | 3 px at 60 m, 0 px at 90 m where 2.7 px is expected (measured) | rivals vanish beyond about 75 m | minor defect |
| 8 | Rivals on screen at once | 7 + player on the start grid; racing not measured | mean 1.4-2.2, max 4-8 per run (measured); 8 at once for 8 s before the coral goal | - | no reference for racing |
| 8 | Time of a pass (base row 157 to level) | about 0.5 s (one pass, player 235-249 km/h) | median 0.23-1.07 s per run (measured, 92 passes) | within the spread | match (one reference sample) |
| 8 | How often the player meets a rival | not measured | 8.2-15.9 passes per minute (measured) | - | no reference |
| 9 | Scenery height alongside / 73 px bike | leafy tree 2.7x, street lamp 2.9x, billboard 1.8-1.9x, palm more than 3x (guessed) | maple tree 6.4x, birch 5.8x, pine 7.8x, palm 5.6x, lantern post 2.9x, flag pole 3.9x, billboard 3.2x (kestrel, novabrake) and 2.6x (arcwire) (computed: frame h x 47.166 / ppm, the renderer's scale) | trees and billboards 1.4-2.9 x the reference | **design decision, major** |
| 9 | Scenery density | most 8-s samples show 0-3 objects; long empty stretches | 10.6-16.7 objects of 4 px or more on screen (mean); 0-3 in only 0.4-2.3 % of frames; longest empty stretch 0.12-1.38 s; 9.6-12.6 objects pass per second, left and right about equal (measured) | about 4-5x denser | **design decision, major** |
| 10 | HUD rows | rows 0-55, top 25 % | rows 6-51 in the race (top 23.2 %); messages rows 68-82; results panel rows 64-127 (measured: HUD on/off pixel difference) | inside the zone | match |
| 10 | Sky / ground split (flat) | ground top row 128 = 57.1 % | row 128 = 57.1 % (measured) | 0 | match |

## Play-test (by script)

- Steering: full lean is reached in 5 frames (2 + 3, gate). Full lean holds the hardest curve (0.44 degrees per segment)
  at 280 km/h with +0.62 m inward drift in 2 s; step 2 does not (-3.53 m) (gate). At 324 km/h full lean on the hardest
  curve drifts 0.71 m outward per second (measured, `collide.js`): boost makes sharp bends harder, as in the reference.
- Centrifugal pull: upright on the hardest curve the bike is pushed 5.90 m outward in 1 s at 280 km/h and 6.68 m at
  324 km/h (measured): off the road in under a second. Strong but consistent with "full lean is needed".
- Off-road: speed falls to 100 km/h in 3 s (gate); 1-px shake 2 on / 2 off in the code (`render.js` drawRider).
- Collisions: rear-ending a 200 km/h rival at 280 km/h drops the speed to 170 km/h and pushes the rider 0.5 m aside
  (measured). Riding along a tree line at 200 km/h: 2-3 hits in 4 s, each cuts speed to 35 % (measured). No scenery
  collision box reaches onto the asphalt (computed from the course files and atlas). Autoplay itself collides 0-2 times
  per course and never leaves the road (measured).
- Flow: title, countdown (3 s), race, goal, results, next course, and after the last course back to the title with
  `demo.done` set: all seen in a full autoplay run (node, seed 3). Idle player: time up at 39 s, results, title (node).
- Pause: P stops the simulation (tick stays 400 across `step(60)`), shows PAUSED, does not end autoplay (measured).
- URL parameters: `rider=zz` warns and uses the player; `course=nope` and `seed=abc` fall back silently (measured).
- file://: the page loads, becomes ready and races (tick 900, mode race) with no console message (measured). Canvas
  pixels cannot be read back on file:// (browser rule), so tools need the server; the debug box falls back as designed.
- Time limits: see table row 7. Coral and maple are winnable at 85 % speed (maple only by 1.4 s at checkpoint 1);
  aurora-pass is not.

## Picture defects (frames looked at)

Frames are in the scratchpad `build/demo-critic/` (`frames/`, `pick_*.png`, `sheet1.png`, `sheet2.png`).

- Lean flicker: in autoplay the rider changes pose 3.7-6.4 times per second, with 43-172 single-frame upright frames per
  course between lean frames (measured). The reference holds upright for a median 11 frames and full lean for 16-17.
- Far rivals disappear past about 75 m (0 opaque pixels at 90 m, measured), so rivals pop in at about 60 m as 3-px
  specks. The rider atlas has no `@2` / `@4` frames yet (14 frames per skin, read from `riders.json`).
- Tall scenery pops in at the draw distance (150.8 m) already 8-19 px tall: pine 12.4, lighthouse 18.6, water tower 15.5,
  lift pylon 14.4, gantry 10.3 px (computed: height x 155.6 / 150.8).
- Background tiles: no seam (difference across the wrap is below the 99th percentile of neighbouring columns in all six
  layers, computed). Background stays on the ground top over hills (crest frame aurora t = 23.3 s, climb frame maple
  t = 62.1 s): no sky gap seen.
- Sprite order: rivals ahead are drawn under the player, scenery sorted by depth; nothing wrong seen in the sampled
  frames. Clipping at crests: objects behind the aurora crest are cut at the crest line as expected.
- HUD: the race HUD stays above row 52. Tall trees reach into the HUD rows when near (maple frames), with score text
  over tree crowns; readable in the frames seen.
- Shimmer of far road rows: not measured; far bands are 1-row tall like the reference (note 02 A4).

## Defects to fix (summary; details in the critic's structured report)

1. Lean chatter and pose share (engine, `sim.js` autopilot and leanFor): digital steering with hysteresis.
2. Curve distribution (tracks, `tools/gen_courses.py`): more and longer hard bends.
3. Hill range (tracks): steeper climbs and drops.
4. Aurora-pass time limit (tracks): 31 s is not winnable at 85 % speed.
5. Scenery size and density (design decision): both options listed.
6. Minor: acceleration fit (`accel_v_inf_kmh` 324 gives rms 0.36 km/h, computed), stage length, far rivals,
   HUD course/stage label, silent URL fallbacks, no start grid, pop-in of tall objects, screen centring.

## After the fix (demo fixer, 2026-12-01)

Measured the same way as above: the critic's `runs.py` + `analyse.py` (copied to the scratchpad `build/demo-fixer/`),
capture API, 6 whole-course autoplay runs (3 courses x seeds 1, 7) = 33,563 race frames, plus the 3 clumsy runs.

| Figure | Reference | Before | After | Verdict |
|---|---|---|---|---|
| Road tip x p5 / median / p95 | 78 / 162.5 / 257.5 | 120 / 160 / 201 | 79 / 159 / 248 (min 59, max 260) | match (+-10 px) |
| Ground top p1 / median / p99 | 86 / 128 / 159 (min 81) | 110 / 127 / 143 | 89 / 128 / 157 (min 77) | match (+-6 rows) |
| Ground top at row 128 | 27.9 % | 8.8 % | 28.0 % | match |
| Lean share upright / 1 / 2 / 3 | 33 / 5 / 10 / 52 % | 39.9 / 33.7 / 13.7 / 12.7 % | 34.6 / 3.7 / 5.3 / 56.3 % | match (+-5 pt) |
| Run length median upright / 1 / 2 / 3 | 11 / 2 / 3 / 16-17 frames | 1 / 3 / 3 / 1 | 9.5 / 2 / 3 / 29 | no flicker; full lean held longer than the reference |
| Entry / exit holds | 2+3 / 3+2 | 2+3 / 3+2 | 2+3 (289 of 289) / 3+2 (289 of 289) | match |
| Stage duration (autoplay) | median 31.25 s (27.75-39.75) | 27.6 s | median 30.84 s (29.35-33.97, 18 stages, computed) | match |
| Seconds left at checkpoint 1 / 2 / goal (autoplay) | 4-30 | aurora 2.8-3.3 at CP 1 | coral 12.1-14.2 / 26.9-29.4 / 43.1-45.1; maple 8.7-10.2 / 21.0-22.3 / 33.0-34.7; aurora 8.2-8.8 / 19.2 / 30.0-30.8 | inside |
| Clumsy run (85 % of autoplay mean speed) | must win | aurora TIME UP in stage 1 | coral 6.2 / 15.0 / 22.6 s left; maple 3.8 / 10.1 / 16.5; aurora 3.0 / 7.8 / 13.0 | all win with >= 2 s |
| Start timer / checkpoint bonus | 45 / 50 s; +24-25 then +29-35 | 39 / 36 / 31; 40 / 36 / 38 | 46 / 42 / 40; 46 / 43 / 41 | closer (start 4-10 s under the reference) |
| 0-280 km/h | about 8.5 s | 8.87 s, rms 2.84 km/h | 8.53 s, readout rms 0.41 km/h (computed: node, Euler at 60 Hz from 5 km/h, rounded readout as the HUD; before: rms 2.66 the same way) | match |

What changed:

- Engine (`demo/js/sim.js`): the autopilot steers like a keyboard player: full lean or upright, with hysteresis (full
  lean when the need reaches 0.45, release under 0.3) and at least 10 ticks per state. AI riders keep their lean step
  until the need is 0.35 step past a rounding boundary. Start card says `COURSE n`.
- Courses (`tools/gen_courses.py`): rewritten. Hard bends of 0.40-0.44 degrees per segment held 300-380 segments
  (longer than the 164-segment draw distance), alternating so the route never crosses itself (closest approach 166 m);
  47-54 % of segments have |curve| >= 0.3 (computed by `track_check`); a long climb (+64 to +72 m), long drops (-44 to
  -46 m), rolling hills and long flats. Courses 6.44-6.81 km, stages 2.1-2.3 km. Time limit and bonus from the stage
  length at 230 km/h with slack 1.30 / 1.25 / 1.20.
- `tools/track_check.js` requires the far road tip row p1 within 86 +- 6 and p99 within 159 +- 6 on every course and
  prints the curve and flat shares.
- `assets/roads/road.json`: acceleration 324 km/h / 4.28 s (the critic's fit; `06-targets.md` section 2 updated).
- `demo/js/render.js`: HUD shows `COURSE n/3 STAGE k/3` (k = checkpoints passed + 1). Riders whose frame would be under
  6 px tall are drawn as a suit-coloured dot (the rider atlas has no `@4` frames yet), so far rivals no longer vanish.
- `demo/js/main.js`: warns on an unknown course id and an invalid seed.
- `tools/engine_check.py`: the boost test now runs on a straight road (it used the first course's layout and ran off
  the road in the new opening bend).

Gates: `engine_check` 19/19 PASS, `track_check` OK, `track_selfcheck` OK, `build_data --partial` 0 problems, maps
re-rendered. Full autoplay flow (title, 3 courses, `demo.done`) clears every course on seeds 1, 7, 42, 99 (node), done at
306-323 s.

Still open: scenery size and density (S1, S2) and screen centring (D1) are design decisions; tall scenery pop-in (S3);
no start grid (E6, a design choice; the bunching before the coral goal no longer happens: at most 4 rivals drawn at once
on coral, 5 on maple, 7 on aurora). Full-lean runs are longer than the reference (median 29 frames against 16-17):
our hard bends need full lean for their whole length at 280 km/h.

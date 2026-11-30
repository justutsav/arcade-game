# 02 — Road, scenery and course structure

Reference: Super Hang-On (Sega, arcade, 1987), studied from the owner's longplay video
https://youtu.be/VtP_3ENHFVY ("Super Hang-On Longplay (Arcade) [60 FPS]", 1758.8 s, 1028x720, 60 fps: measured with ffprobe),
plus the web sources listed at the end. This note measures the reference so we can build our own
original road, scenery and course maps. Nothing here is copied art: no frames, sprites, maps or
palettes-as-files live in the project. Colours are given as sampled hex values for mood reference only.

**How to read the numbers.** Every figure carries a label:
- **measured**: read off the video by a script (named) or by eye (with a ± tolerance), with timestamps.
- **sourced**: a document states it (URL + quoted words).
- **computed**: arithmetic on measured/sourced inputs (script named).
- **modelled**: depends on a named assumption.
- **guessed**: not confirmed.

Timestamps are video time (s or m:ss). "Native px" = the game's 320x224 pixel grid.

All scripts are in `reference/measure/` (prefix `road_`). Scratch frames lived only in the session
scratchpad and were never copied into the project.

---

## 0. Native resolution and how the video was rescaled

| Fact | Value | Label / source |
|---|---|---|
| Native screen | 320 x 224 | **sourced**: MAME `src/mame/sega/segaorun.cpp` line 1607, in `segaorun_state::shangon()`: `m_screen->set_raw(25.1748_MHz_XTAL / 4, 400, 0, 320, 262, 0, 224);` (earlier cited line 1527; checked: 1527 is the same call in `outrun_base()`, the Super Hang-On config line is 1607) (320 visible of 400 total columns, 224 visible of 262 lines). Lou's page also: "the game's display resolution is only 320x224". |
| Refresh | 60.05 Hz | **computed**: 25.1748e6 / 4 / 400 / 262 |
| Game area inside the video frame | the whole 1028 x 720 frame (no borders) | **measured**: non-black bounding box = rows 0–719, cols 0–1027 on frames at 15, 40, 60, 500, 1235 s |
| Scale video px per native px | 3.2125 (x), 3.2143 (y) | **computed**: 1028/320, 720/224 |
| Check that 320x224 is the true grid | resample error is lowest at exactly 320 wide and 224 high (2.31 / 1.88 / 2.79 mean abs error vs ≥2.99 for any other width 300–340 or height 204–244) | **measured**: `road_native_scale.py` on frames at 40, 500, 1235 s |

All measurements below use native frames made by `road_grab.py`, which samples the centre of
each native pixel (x_video = (x + 0.5) * 1028/320, same for y).

---

## A. Road look

### A1. Horizon and road width (flat, straight road)

Method: `road_measure.py` streamed the whole video at 4 fps (7036 frames). For each frame it finds
the ground top ("horizon": first row where the screen edges show the ground palette), walks in from
both screen sides to the outer road edge on every row, and fits a straight line to the **road width
w(y)** (not to the edges: in this road model a curve shifts each row sideways but keeps its width,
so curves do not spoil the fit; hills do). Clean fits = racing time, horizon row 128, fit RMS
< 1.5 px over ≥ 30 rows, zero-width row within 3 px of 126, bottom width > 480 px. That leaves
**43 frames** spread over 18 stages of all four courses (frames: Africa 23, Asia 9, Europe 8, Americas 3).
Sample timestamps: 15.0, 15.25, 15.5, 19.25, 37.75, 66.0, 103.0, 258.75, 423.5, 628.25, 1221.25, 1265.5 s.
Overlays were checked by eye on 15.0–20.0, 259 and 423.5 s.

| Figure | min / median / max | Label |
|---|---|---|
| Ground top (horizon) on flat road, native row | 128 / 128 / 128 (43 frames) → **57.1 %** of screen height from the top | measured (`road_measure.py`, `road_stats.py`) |
| Most common horizon row over all racing frames | 128 (1694 of 6074 racing frames) | measured |
| Row where the road width reaches zero (vanishing row) | 124.9 / **125.9** / 126.1 → 56.2 % | measured (width fit) |
| Width growth per row below the vanishing row | 5.10 / **5.23** / 5.27 px per px | measured |
| Road width (outer rumble edge to outer rumble edge) at the bottom row y = 223 | 500.0 / **508.1** / 511.3 px → 156.3 % / **158.8 %** / 159.8 % of screen width | measured (extrapolated from the fit; the road runs off both screen sides near the bottom) |
| Widest row actually seen with both edges on screen | 246 / 300 / 318 px | measured |
| Row where both road edges leave the screen (centred bike) | y 182 (right) – 190 (left) at 19.0 s | measured by eye ±2 px on 19 s, 259 s |
| Road width law to reproduce | **w(y) = 5.23 × (y − 125.9) px** | computed from the medians |

Cross-check by hand (frame 19.0 s, Africa stage 1): edges at row 138 = 137 / 199 (width 62), row
182 = 22 / 316 (width 294) → 5.27 px per row, zero at row 126.2 (computed). Matches the fit.

Artefact noted and excluded: a second cluster of fits at ~258 px bottom width (20 frames) is half
the road: when the road touches the screen edge its colour enters the "ground" palette and the
walk stops at the centre line. Checked by eye on 298.5, 966.0, 1244.0, 1528.25 s.

### A2. Player bike size (for scale; full pose work belongs to the sprite note)

| Figure | Value | Label |
|---|---|---|
| Upright player sprite height | **73 px** (top of helmet y = 151, bottom y = 223) = 32.6 % of screen height | measured by eye ±1 px, 4x zoom of 19.0 s and 259.0 s (earlier top "≈ 150"; checked: 151, which gives the 73 px) |
| Upright player sprite width | **31 px** (x 152–182) = 9.7 % of screen width | measured (audit script mask + by eye at 8x, 19.0 s and 259.0 s; video-res check 31.4 native px). Earlier value 29 px (x 151–180); checked: 31 |
| Sprite centre x | ≈ 167 (7.5 px right of screen centre 159.5) | measured by eye ±1 px (earlier ≈ 165.5; checked: 167) |
| Road width ÷ bike width at the bottom row | 16.4 | computed (`road_params.py`, 507.8 / 31; earlier 17.5 from the 29 px width) |

### A3. Lanes, lines, rumble strips

Method: `road_lanes.py` on the 43 clean frames, rows 140–185 (1691 rows): every thin run that
differs from the road colour is histogrammed by its centre as a fraction of road width. Plus
run-length dumps of rows 150/165/176 (`road_rle.py`) on 19.0 s (Africa), 259.0 s (Asia),
1240.5 s (Europe).

| Figure | Value | Label |
|---|---|---|
| Painted lines across the road | peaks at 2.5 % and 7.5 % (left rumble + left edge line), 42.5–57.5 % (centre line), 90 % and 95 % (right edge line + rumble); no peaks at 25/33/67/75 % | measured (`road_lanes.py`) |
| Lane count | **2 lanes** (one centre line) | measured (from the histogram above) |
| Centre line | dashed; width **1.05 %** of road width (median, n = 2495) | measured (dashing by eye) |
| Edge line (inside each rumble, separated by a thin strip of road colour) | 4–6 px of 262 px at row 176 → **≈1.7 %** (1.5–2.3 %) of road width; gap rumble→edge line ≈ 4 px → 1.5 % | measured (`road_rle.py`, 3 frames; earlier "4–5 px", checked: 4–6 px) |
| Rumble strip, per side | 15–17 px of 262 px at row 176 → **5.7–6.5 %** of road width (use 6 %) | measured (`road_rle.py`, 3 frames) |
| Rumble width, per side, theme-window medians | 2.6–6.8 % (24 themes) | measured (`road_theme.py`; noisier, the rumble alternates colour and sometimes matches the road) |
| Road and rumble alternate light/dark with the ground bands | yes, two road shades per theme (table A6) | measured (`road_theme.py`) |
| Distance fog | none: road colour is the same near the horizon and at the bottom (Asia, 259 s: #737073 at row 150, #737074 at row 176) | measured |

### A4. Light/dark ground bands

| Figure | Value | Label |
|---|---|---|
| Ground colour runs between horizon and the row where the road reaches the screen edge | ≈ 15–18 runs (e.g. 259.0 s: rows 128,129,130,131,132–133,134–136,137,138,139,140–141,142–143,144–147,148–152,153–161,162–181,182–188, then the road at 190) | measured (column x = 2; earlier "≈ 15–16" with a list 1 row off; checked on 19.0, 20.0, 259.0 s: 17–18 runs, list depends on the exact frame) |
| Runs visible horizon→bottom (all flat frames, edge column) | 3 / 16 / 44 (n = 1604; sprites and rumble at the edge inflate the max) | measured (`road_stats.py`) |
| Nearest complete band / farthest band height | 13–20 rows (depends on band phase) / 1 row (far bands alias to 1-px rows) | measured (19.0, 20.0, 259.0 s; earlier "≈ 21 rows", checked: 17, 13, 20) |
| Band spacing in perspective terms | boundaries step by **0.0087** in 1/(y − 125.9) (p25 0.0077, p75 0.0093, n = 110 steps, 22 frames) → equal world length per colour run | measured (`road_bandstep.py`) |
| Bands passing a fixed pixel at 280 km/h | 27.1 / **28.2** / 29.2 colour runs per second (6 samples: 29.5–34.5, 35.5–39.5, 63.75–68.25 s, rows 150 and 170) | measured (`road_bandrate.py`, 60 fps; boundaries move ≈ 2.5 rows/frame at row 150, below half a band, so not aliased) |

### A5. Curves and hills

| Figure | Value | Label |
|---|---|---|
| Road tip (vanishing point) x on curves | p5 **78** / median 162.5 / p95 **257.5** (n = 4688) → shift p95 ≈ **±80–98 px = 25–31 % of screen width** | measured (`road_stats.py`) |
| By-eye check of curve extremes | tip at 61.8, 67.5, 72.8 (left curves) and 255.5, 260.8, 261.5 (right curves) at 389.25, 34.25, 1394.25, 1292.0, 781.25, 296.25 s | measured (overlay sheet, ±3 px) |
| Extreme detections beyond that (4.5 and 313) | not verified | — |
| Horizon range on hills | p1 **86** / median 128 / p99 **159** (min 81) → 38 %–71 % of height | measured (`road_stats.py`, horizon row ≠ 80) |
| By-eye check of hill horizons | ≈ 152–155 on crests at 48.5, 426.25, 701.0, 1309.0 s; ≈ 96–100 on climbs at 72.0, 456.5, 470.25 s; ≈ 81 at 386.5 s | measured by eye ±3 px |
| Detections of 80 or > 160 | artefacts (night and salmon-sky themes; a few crash frames) | measured (checked 147.75 s and 1018.0 s by eye) |
| Sega Retro on hills | "the road is not completely flat, with gradual inclines and declines to both vary the scenery and hide transitions that occur every 2 stages" | sourced: https://segaretro.org/Super_Hang-On |

### A6. Background layers and parallax

| Figure | Value | Label |
|---|---|---|
| Layers above the horizon | sky (row-wise colour gradient) + background scenery drawn by **two scrolling tilemap layers** (plus the text layer for the HUD) | sourced: MAME `segaorun.cpp` `screen_update_shangon` draws `TILEMAP_BACKGROUND` and `TILEMAP_FOREGROUND`, then `TILEMAP_TEXT` |
| Sky gradient | saturated colour at the top, pale haze band just above the horizon (e.g. 40 s: #d1f0f7 at row 104 → #e4f0f9 at row 110–112) | measured (column print) |
| Parallax in a curve (Americas stage 13, 1004–1012 s) | rows 96–111 scrolled **386 px** in 8 s (corr 0.98); rows 112–127 scrolled **515 px** (corr 0.73) → near layer moves **1.33 x** the far layer | measured (`road_parallax.py`, 30 fps); ratio computed |
| Other windows tried (80.5, 269.5, 292, 386, 945.75, 1200 s) | inconclusive (low correlation: sprites, flat sky, horizon movement) | measured |
| Lou's page on the horizon in curves | "the horizon doesn't change (or scrolls only slightly). Then when the curve is completely drawn ... the horizon scrolls quickly in the opposite direction that the curve is pointing" | sourced |

### A7. Theme colours (24 themes = one per pair of stages)

Measured with `road_theme.py` at 2 fps over each 2-stage window (start + 3 s to end − 3 s),
aggregating every row between horizon + 8 and row 175 where both road edges were found. Values
are the most common colours, quantised to steps of 4; video compression adds about ±8 per channel.
"Rumble" is the least reliable column (it alternates and sometimes matches the road); entries marked
(eye) were read off zoomed frames. These are mood references for our own palette, not a palette to copy.

| Course, stages | Sky (top) | Ground light / dark | Road light / dark | Rumble | Lines |
|---|---|---|---|---|---|
| Africa 1–2 | #00d8f8 cyan | #fcf4c0 / #f0e4b0 pale sand | #dcd8cc / #d4d0c4 pale grey | grey #aca8ac / #e4e0e4 | darker grey on light road (eye) |
| Africa 3–4 | #9094f8 lavender | #e8cc48 / #d8bc3c ochre | #a0aca0 / #909c90 grey-green | #fc9000 orange | #fcfcfc |
| Africa 5–6 | #0078fc blue | #f8e0a0 / #e8d090 sand | #f8c080 / #fcb06c sandy orange | #c89800 ochre / #f8f0d4 cream | #fcfcfc |
| Asia 1–2 | #00d8e8 cyan | #48a04c / #38903c green | #78787c / #707074 grey | #a4a0a4 / #e4e0e4 grey-white | #fcfcfc |
| Asia 3–4 | #c89cf8 lilac | #b4b0c4 / #a4a0b4 grey-lilac | #68688c / #606084 blue-grey | #fcfcfc white | #fcfcfc |
| Asia 5–6 | #64e0c4 aqua | #80a000 / #709000 olive | #ac9888 / #a49080 tan | white (low confidence) | #fcfcfc |
| Asia 7–8 | #fc7c00 orange | #ecb080 / #d8a070 dust | #d8a070 / #c89060 (same tones as ground) | #e8cc90 pale | #fcfcfc |
| Asia 9–10 | #a844fc purple | #fcd498 / #f8d098 sand | #ccc8cc / #bcb8bc light grey | white (low confidence) | #fcfcfc |
| Americas 1–2 | #005cfc blue | #ecd8c4 / #dcc8b4 beige | #787888 / #707080 grey | #fcfcfc white | #fcfcfc |
| Americas 3–4 | #00bcd8 cyan | #acac00 / #9c9c00 olive-yellow | #78787c / #707074 grey | white (low confidence) | #fcfcfc |
| Americas 5–6 | #e4e0e4 white-grey | #b0c86c / #a0b85c pale green | #88888c / #808084 grey | red and white (eye) | #fcfcfc |
| Americas 7–8 | #fc8c80 salmon | #fcb480 / #fca480 peach | #9c8888 / #948080 mauve-grey | #e4e0e4 | #fcfcfc |
| Americas 9–10 | #6ca0f8 blue + clouds | #fcf8dc / #f8f0d4 cream | #ccc8cc / #bcb8bc light grey | #ece8ec | #fcfcfc |
| Americas 11–12 | #a844fc purple | #fc9c00 / #f09000 orange | #a0acc4 / #90a0b4 blue-grey | pale pink #fcd4d4 (low) | #fcfcfc |
| Americas 13–14 | #6ca0f8 blue | #c8a07c / #b8906c tan | #dcd8cc / #d4d0c4 pale grey | low confidence | #fcfcfc |
| Europe 1–2 | #e4e0e4 grey-white | #b4b0b4 / #a4a0a4 grey | #78787c / #707074 grey | #908c90 / #e4e0e4 | #fcfcfc |
| Europe 3–4 | #0078fc blue + clouds | #fcd898 / #f8d098 sand | #dcd8cc / #d4d0c4 pale grey | white #e4e0e4 (eye) | dark grey on light road (eye) |
| Europe 5–6 | #fc7c00 orange | #fc9c00 / #f09000 orange | #78787c / #707074 grey | #845c00 dark brown | #fcfcfc |
| Europe 7–8 | #00d8e8 cyan | #00b870 / #00a860 green | #78787c / #707074 grey | white (low confidence) | #fcfcfc |
| Europe 9–10 | #d4e0f8 pale blue | #dcd85c / #ccc848 yellow-green | #a49090 / #948080 mauve-grey | #f8e4fc | #fcfcfc |
| Europe 11–12 (night) | #000454 navy | #040c6c / #000464 navy | #040c90 / #000488 dark blue | dark navy (low) | #fcfcfc |
| Europe 13–14 | #00d8d4 cyan | #b0c0d4 / #a0acc4 blue-grey | #ccc8cc / #bcb8bc light grey | #e4e4e8 / #b8b8bc | #fcfcfc |
| Europe 15–16 | #6ca0f8 blue | #d4cca0 / #c4bc90 khaki | #9c9478 / #8c8468 olive-grey | orange #f09000 / white (eye) | #fcfcfc |
| Europe 17–18 | #00d8e8 cyan | #f8c090 / #ecb080 peach | #a4a0a4 / #88888c grey | #fcfcfc white | #fcfcfc |

### A8. Palette change between stages

| Figure | Value | Label |
|---|---|---|
| How often the theme changes | every 2 stages (24 themes over 48 stages; checked on mid-stage frames of all 48 stages) | measured |
| Fade length | sky colour cross-fades in ~1.0–1.1 s (73.7–74.8 s, 135.1–136.1 s, 314.8–315.8 s) | measured (10 fps colour trace) |
| When | 3–4 s before the checkpoint that ends the 2nd stage of the pair (checkpoints at 78.5, 140.0, 318.75 s) | measured |

---

## B. Scenery inventory (by category and function only)

Read by eye (not re-measured by the audit except where B1 says so; 5 of the 24 B2 rows spot-checked by eye) from contact sheets every 8 s of racing (24 + 39 + 57 + 72 frames) and the 3 mid-stage
frames of each stage. Heights "vs bike" are scaled to the player's row with the measured width law
(an object whose base stands on row y is drawn at (223 − 125.9)/(y − 125.9) of its size when
alongside); this scaling is **modelled** (assumes sprites scale like the road), the raw top/base
rows are **measured by eye ±2 px**.

### B1. Object sizes measured

| Object (frame) | Top–base rows, width | Size when alongside, vs 73-px bike | Label |
|---|---|---|---|
| Leafy tree, left of road (Europe st. 8, 1357.75 / 1357.83 / 1357.9 s) | y 107–143, 100–150, 89–161 (top–trunk base) | ≈ 200 px tall → **≈ 2.7x** bike | measured by eye ±2 px + modelled (earlier y 100–141 → 3.6x; checked on 3 frames: height/(base − 125.9) = 2.02–2.07 every frame → 196–201 px → 2.7x) |
| Street lamp, both sides (Americas st. 2, 674.1 s) | y 108–142 (lamp head and arm included); stands ≈ 0.14–0.20 road widths outside the road edge | ≈ 211 px → **≈ 2.9x** | measured (pixel dump) + modelled (earlier y 114–142 → 2.3x and 0.37 road widths: the top missed the curved arm; checked: 2.9x, offsets 12 and 18 px of an 88 px road at row 142) |
| Billboard on two legs, right side (Europe st. 4, 1235.0 s) | two boards: y 118–145 (31 px wide) and y 123–135 (≈ 14 px wide) | ≈ 132–137 px → **≈ 1.8–1.9x**; board ≈ 0.3 road width | measured by eye ±2 px + modelled (earlier y 122–143 → 1.6x and 0.25 road width; checked: 1.8–1.9x, 0.29–0.31) |
| Start gantry (Africa st. 1, 12.0 s) | banner y ≈ 75–102; leg base hidden behind the grid bikes | ≈ 2.9x — **guessed, not confirmed** (the audit could not see a leg base; earlier: legs ≈ y 165, span ≈ 1.2x road width) | guessed, not confirmed |
| Palm trees, close to the road (Americas st. 10, Europe st. 3–4) | tops leave the screen when near | **> 3x** (top cut off) | guessed, not confirmed (by eye, not re-checked) |

### B2. Inventory per course and stage pair

| Course, stages (video time) | Background layer | Roadside objects (category, side, density) |
|---|---|---|
| Africa 1–2 (0:14–1:18) | low brown desert hills | sparse bare/dead trees both sides, an occasional boulder; red chevron arrow signs before curves; **start gantry** at the grid (0:12), checkpoint gantry at stage end |
| Africa 3–4 (1:18–2:20) | lavender-grey mountain range | flat-topped savanna trees, a round sign board, very sparse; long empty stretches |
| Africa 5–6 (2:20–3:22) | sand dunes | palm trees singly or in pairs, both sides; chevrons; **goal gantry** (3:22) |
| Asia 1–2 (4:18–5:18) | blue-green mountains with a temple-like building | tall conifers singly, billboards (left/right), chevrons |
| Asia 3–4 (5:18–6:20) | city skyline | curved street lamps in rows on both sides, billboards incl. portrait boards |
| Asia 5–6 (6:20–7:24) | mountains | round bushy trees and small rocks, both sides; small signs |
| Asia 7–8 (7:24–8:31) | flat mesas | boulders, dry shrubs, chevrons; very sparse |
| Asia 9–10 (8:31–9:30) | clouds layer + low hills | round trees, yellow arrow signs, chevrons; goal gantry |
| Americas 1–2 (10:27–11:28) | dense city skyline | street lamps both sides, portrait billboards |
| Americas 3–4 (11:28–12:28) | green rolling hills | conifers, billboards, chevrons |
| Americas 5–6 (12:28–13:29) | snowy mountains | round trees, black-and-yellow sign boards, red/white rumble |
| Americas 7–8 (13:29–14:35) | mesas / buttes | cacti, small shrubs, chevrons |
| Americas 9–10 (14:35–15:36) | clouds + distant shore | palm trees close to the road, chevrons |
| Americas 11–12 (15:36–16:39) | low hills, a building | round trees, billboards (logo boards) |
| Americas 13–14 (16:39–17:56) | rocky pink mountains | billboards, dead trees, sign boards; checkpoint and goal gantries |
| Europe 1–2 (18:53–19:53) | grey city skyline | old-style lamp posts both sides, billboards, black-and-yellow sign boards |
| Europe 3–4 (19:53–20:52) | clouds | palm trees, large billboards |
| Europe 5–6 (20:52–21:52) | low hills | round trees, a windmill, billboards |
| Europe 7–8 (21:52–22:53) | snowy alpine range | conifers, a tall pole, chevrons, checkpoint gantry |
| Europe 9–10 (22:53–23:55) | hills | conifers and round trees, telegraph poles |
| Europe 11–12 (23:55–24:58, night) | lit city skyline | billboards incl. portrait boards, chevrons |
| Europe 13–14 (24:58–26:08) | low distant hills | lamp posts, billboards, small signs |
| Europe 15–16 (26:08–27:14) | rocky ridges | dead trees, chevrons, orange/white rumble |
| Europe 17–18 (27:14–28:23) | desert mountains | rocks, chevrons; goal gantry |

Patterns (by eye): objects come singly or in short runs on one or both sides; chevron arrow signs
mark the outside of most curves; each 2-stage theme has its own object set; long stretches have no
roadside objects at all (most 8-s samples show 0–3 objects). Exact spacing in world units was not
measured.

---

## C. Course structure

### C1. Facts from sources

| Fact | Source (quoted) |
|---|---|
| 4 courses on 4 continents | **sourced** Wikipedia: "there is a choice of four tracks to race on which are based on continents, each containing a different number of stages" |
| Stage counts | **sourced** Wikipedia: "Africa is the easiest and shortest out of the four courses (six stages). Asia ... ten stages long. The Americas ... containing 14 stages, and Europe is the hardest course, being 18 stages long." |
| Speeds / turbo | **sourced** Wikipedia: "if the player reaches the normal maximum speed of 280 km/h (174.2 mph), a turbo mode is enabled ... reach an even higher top speed of 324 km/h". Sega Retro: "a dedicated turbo button ... that can be held when the motorcycle has reached its maximum speed of 280km/h to go even faster to 324km/h, though at the risk of being harder to steer around sharper turns." |
| Checkpoints | **sourced** Sega Retro: "to race passing checkpoints and not letting the time run out" |
| Stage length | **sourced** Wikipedia: "Each stage is roughly half the length of a stage in the original Hang-On." |
| Music select | **sourced** Wikipedia: "they can choose from four songs to play during gameplay" |
| Hardware | **sourced** Wikipedia infobox: arcade system "Sega Super Scaler"; MAME runs it in the Out Run driver (`segaorun.cpp`, `GAME( 1987, shangon, ...`). |

### C2. Measured from the video (HUD timer and stage number read by script)

Method: `road_hudscan.py` stored the HUD timer and stage-number patches at 4 fps; `road_hudread.py`
classifies the digits (templates built at run time from the most frequent glyph patterns, label order
checked by eye; reading at 40 s = "19" matches the frame); `road_stages.py` finds checkpoints as
timer jumps of ≥ +10 s. The stage counts it finds (6 / 10 / 14 / 18) match the sources.

| Figure | Value | Label |
|---|---|---|
| Courses played in the video | Africa 0:14–3:22, Asia 4:18–9:30, Americas 10:27–17:56, Europe 18:53–28:23 | measured |
| Starting timer | Africa **45**, Asia / Americas / Europe **50** | measured |
| Time added at a checkpoint | first checkpoint of each course **+24 / +25 s**; all later ones **+29 to +35 s** (median +32, 44 checkpoints) | measured (±1 s: timer read every 0.25 s) |
| Stage duration in this longplay | min **27.75** / median **31.25** / max **39.75** s (48 stages, mean 31.65) | measured (expert play; depends on the player) |
| Race time per course in this longplay | Africa 188.0 s, Asia 312.0 s, Americas 449.0 s, Europe 570.0 s | computed (sum of stages) |
| Timer left at each checkpoint before the bonus | 4–30 s | measured |
| Top speed shown on the HUD | **324 km/h** (at 1478.5 and 1478.75 s, by eye) | measured by eye (earlier 323 from `road_speedread.py`; checked: the HUD shows 324 — the reader misreads the orange turbo digits) |
| Speed plateau | 25 % of readable racing frames at ≥ 280 km/h, 2.8 % at ≥ 300 km/h; the 280–289 bin is the most common (625 frames) | guessed, not confirmed (`road_speedread.py` reproduces these, but it misread 324 as 323, so its readings at high speed are not trusted) |
| Stage transition | checkpoint gantry with the word CHECK over the road; on crossing: "EXTENDED PLAY", "LAPTIME", "BEST LAPTIME" text in mid-screen (≈ rows 64–104) for a few seconds; the timer jumps up; HUD stage number +1; theme changes every 2 stages (A8) | measured by eye |
| End of course | GOAL gantry; timer freezes; then a bonus-points screen and the name-entry table | measured by eye (3:22, 17:56, 28:23) |

### C3. Course-select screen (layout only)

Measured by eye at 5 s and 616 s (earlier "613 s and 1118 s"; checked: those frames show the attract screen): title line "SELECT YOUR CLASS WITH THE BRAKE" across the top;
a flat world map fills the screen, the four continents tinted in four distinct colours; each
continent carries a two-line label: class name and stage count (Beginner 6 = Africa, Junior 10 =
Asia, Senior 14 = Americas, Expert 18 = Europe); a countdown number sits mid-screen; credit count
bottom-left. Before the race a separate music-select screen lists four tracks (8 s and 620 s; earlier "0:05", checked: 0:05 is the course select).

### C4. HUD progress bar encodes course length

| Course | Bar x span (native) | Label |
|---|---|---|
| Africa (6) | 8–119 | measured |
| Asia (10) | 8–183 | measured |
| Americas (14) | 8–247 | measured |
| Europe (18) | 8–311 | measured |
| Rule | right end = 16 × stages + 23 (16 px per stage) | computed |

---

## D. Technique and recommended parameters

### D1. Standard methods (with sources)

1. **Per-line road (raster) method**, what the Sega hardware does. MAME `segaic16_road.cpp`
   (Out Run / X-Board road chip, used by Super Hang-On through `segaorun.cpp`): "First, the scanline
   is used to index into the tables ... The horizontal scroll value is looked up ... The color
   information is looked up". Each scanline picks a line of a pre-drawn road graphic, an x offset
   (curves) and colours (stripes). Lou's page: "the road is up to 512x256 resolution while the game's
   display resolution is only 320x224 ... It is the job of the program to select the correct lines
   out of this large graphic for each line of the screen." and "The hardware supports two roads at a
   time".
2. **Z-map** (Lou): precompute the depth of every screen line: `Z = Y_world / (Y_screen - (height_screen / 2))`;
   project with `y_screen = (y_world*scaling)/z_world + (y_resolution/2)` and
   `scaling = (x_resolution/2) / tan(fov_angle/2)`.
3. **Curves by accumulation** (Lou): per line `ddx += dx; current_x += ddx`, with road "segments"
   whose curve amount changes when the segment line passes; the background "scrolls quickly in the
   opposite direction that the curve is pointing".
4. **3-D projected segments** (Jake Gordon, javascript-racer): the road is a list of segments; each
   segment end is projected with `scale = cameraDepth/camera.z`,
   `screen.x = width/2 + scale*camera.x*width/2`, `screen.y = height/2 - scale*camera.y*height/2`,
   `screen.w = scale*roadWidth*width/2`, and `d = 1/tan(fov/2)`. Rumble width
   `projectedRoadWidth/Math.max(6, 2*lanes)`, lane marker `projectedRoadWidth/Math.max(32, 8*lanes)`,
   fog `1 / (Math.pow(Math.E, (distance * distance * density)))`. Defaults in `v4.final.html`:
   `roadWidth = 2000` (half width), `segmentLength = 200`, `rumbleLength = 3`, `lanes = 3`,
   `fieldOfView = 100`, `cameraHeight = 1000`, `drawDistance = 300`, `fogDensity = 5`,
   `maxSpeed = segmentLength/step`, background `skySpeed 0.001`, `hillSpeed 0.002`, `treeSpeed 0.003`.
   **Licence: MIT** ("Copyright (c) 2012, 2013, 2014, 2015, 2016 Jake Gordon and contributors /
   Permission is hereby granted, free of charge ..."), so the code may be reused with the notice kept.
   Note: Jake scales x by width/2 and y by height/2, so pixels are not square unless you correct for it.
   Lou's page states no licence that I found: use it for ideas, not code.

Recommendation: use Jake's segment method (it gives hills, curves and sprite placement in one
model and its code is MIT) with **square-pixel projection** and the measured numbers below.

### D2. Projection to use (square pixels, 320x224)

```
z  = world distance ahead of the camera
d  = focal length in px = 160 / tan(hfov/2)
y  = 125.9 + d * (H_cam - y_world) / z        (screen row; 125.9 = measured vanishing row)
x  = 160 + d * (x_world - x_cam) / z           (+ accumulated curve offset)
w  = d * W_road / z                            (full road width incl. rumble)
sprite scale = d / z  (world size -> px)
```
On flat road this gives w(y) = (W_road / H_cam) * (y − 125.9), so the measured slope fixes
**W_road / H_cam = 5.23** whatever d is (computed). Ground is drawn from row 128 down.

### D3. Recommended parameter table (320x224)

All derived by `road_params.py` (run it: it prints every value below and self-checks that the
model gives back the measured bottom width and band step). Free choice: hfov = 90° (assumption).
With it the world comes out in believable sizes (road 10.35 m, bike 1.49 m, camera 1.98 m), which
is a sanity check on the assumption, not a proof.

| Parameter | Value | Derivation | Label |
|---|---|---|---|
| Internal resolution | 320 x 224, 60 Hz | MAME screen config | sourced |
| Vanishing row / ground top | 125.9 / 128 (56.2 % / 57.1 %) | A1 | measured |
| Horizontal FOV | 90° → d = 160 px (vertical fov 70.0°) | assumption | modelled |
| Camera height H | 1000 units (= 1.98 m) | d·H = 316.7 px·m from band step + band rate | modelled |
| Road width, full incl. rumble | 5230 units (half = **2615**) | W/H = 5.23 | computed |
| Lanes | 2 (one dashed centre line) | A3 | measured |
| Rumble width per side | 6 % of road width = **314** units | A3 | measured → computed |
| Edge line | 1.7 % of road width, 1.5 % in from the rumble | A3 | measured |
| Centre line width | 1.05 % = **55** units | A3 | measured → computed |
| Colour run (one light or dark band) | 1.392 H = 1392 units | 77.78 m/s ÷ 28.23 runs/s = 2.755 m | computed, modelled (HUD km/h taken as world speed) |
| Segment length / rumble length | **464** units, **3** segments per colour run | Jake's 3-per-stripe kept | computed |
| Player z ahead of camera | **1648** units (bike base on the bottom row) | d·H / (223 − 125.9) | computed |
| Draw distance | **≈164** segments to reach the measured road tip at row 128 (76 H) | d·H / (128 − 125.9) | computed |
| Top speed | 324 km/h = 45 471 units/s = **1.63 segments per frame** at 60 Hz (Jake's collision assumes ≤ 1: use sub-steps or longer segments) | sourced speed, computed | computed |
| Normal max / turbo | 280 / 324 km/h; turbo only while held at 280 | C1 | sourced |
| Fog | **none** (density 0) | A3 | measured |
| Curve strength | tune so the road tip moves up to ≈ ±100 px (31 % of width) on the hardest bends | A5 | measured target |
| Hill strength | tune so the ground top moves between ≈ row 86 and 159 | A5 | measured target |
| Background layers | 2 scrolling layers + sky gradient; near layer ≈ 1.33x the far layer's scroll | A6 | sourced + measured (1 case) |
| Theme change | every 2 stages, 1 s colour cross-fade, 3–4 s before the checkpoint, hidden by a hill | A8 | measured + sourced |

---

## E. HUD zones (layout facts)

Bounding boxes of HUD text measured at native px on frames at 40 s and 1235 s (`road_*` box scan
in the session; values reproduced in `road_diagram.py`). Percentages computed as first and last pixel index / 320 (x) or / 224 (y).

| Zone | Native box | % of screen (x; y) | Content |
|---|---|---|---|
| Row 1 | y 14–25 | y 6.3–11.2 % | "TOP" label x 22–51 (6.9–15.9 %), best score x 65–119 (20.3–37.2 %), "TIME" label x 134–170 (41.9–53.1 %), "SCORE" label x 190–237 (59.4–74.1 %), score x 248–303 (77.5–94.7 %) |
| Row 2 | y 32–46 | y 14.3–20.5 % | "COURSE" / "STAGE" labels x 24–71 (7.5–22.2 %), course name x 80–127 (25.0–39.7 %; the stage number sits under it, two-digit stages start at x ≈ 74), large timer digits x 144–159 (45.0–49.7 %), "SPEED" label x 200–239 (62.5–74.7 %), speed value + "KM" x 248–287 (77.5–89.7 %) |
| Row 3 | y 48–55 | y 21.4–24.6 % | course progress bar from S to G, x 8 to (16 × stages + 23) (earlier y 47–59; checked: S glyph rows 48–55, bar line 50–53 at 40, 1129.5, 1478.75 s) |
| Messages | y ≈ 64–104 (by eye ±4) | y ≈ 29–46 % | "EXTENDED PLAY", "LAPTIME", "BEST LAPTIME", centred |
| Play view | y 56–223 | bottom 75 % | no HUD over the road |

The whole HUD fits in the top 25.0 % of the screen (rows 0–55; earlier 26.3 %, rows 0–59), all over the sky.

![Road layout](diagrams/road-layout.png)

`diagrams/road-layout.png` is drawn from scratch by `road_diagram.py` (no game pixels).

---

## Scripts (reference/measure/)

| Script | What it does |
|---|---|
| `road_native_scale.py` | finds the native grid inside a video frame |
| `road_grab.py` | streams video frames rescaled to native 320x224 (scratch output only) |
| `road_contact.py` | contact sheets with time labels (scratch output only) |
| `road_measure.py` | per-frame horizon, road tip, width-fit, bands → CSV |
| `road_overlay.py` | debug overlay of `road_measure.py` on one frame (scratch only) |
| `road_stats.py` | summaries of the scan over racing time |
| `road_rle.py` | run-length colour profile of chosen rows |
| `road_lanes.py` | line positions/widths across the road on clean frames |
| `road_theme.py` | theme colours + rumble/line fractions over a time window |
| `road_bandstep.py`, `road_bandrate.py` | band spacing in 1/(y − Y0) and bands per second |
| `road_parallax.py` | per-band background scroll in a time window |
| `road_hudscan.py`, `road_hudread.py`, `road_stages.py`, `road_speedread.py` | HUD timer / stage / speed reading, stage table |
| `road_params.py` | derives the parameter table in D3 (self-checking) |
| `road_diagram.py` | draws `diagrams/road-layout.png` |

Re-run order: `road_measure.py VIDEO 0 1760 4 scan.csv` → `road_hudscan.py` → `road_hudread.py` →
`road_stages.py` (make `stages.json` from its output: [course, stage, start, end]) →
`road_stats.py`, `road_lanes.py`, `road_speedread.py`; `road_params.py` and `road_diagram.py` need no input.

## Sources

- Reference video: https://youtu.be/VtP_3ENHFVY (timestamps above).
- Lou's Pseudo 3d Page: http://www.extentofthejam.com/pseudo/
- Jake Gordon, "How to build a racing game" series: https://codeincomplete.com/articles/javascript-racer/ ,
  https://codeincomplete.com/articles/javascript-racer-v1-straight/ , https://codeincomplete.com/articles/javascript-racer-v2-curves/ ,
  https://codeincomplete.com/articles/javascript-racer-v3-hills/ , https://codeincomplete.com/articles/javascript-racer-v4-final/
- Jake Gordon code + MIT licence: https://github.com/jakesgordon/javascript-racer (LICENSE, common.js, v4.final.html)
- MAME road chip: https://github.com/mamedev/mame/blob/master/src/mame/sega/segaic16_road.cpp
- MAME Out Run / Super Hang-On driver: https://github.com/mamedev/mame/blob/master/src/mame/sega/segaorun.cpp
- Wikipedia: https://en.wikipedia.org/wiki/Super_Hang-On
- Sega Retro: https://segaretro.org/Super_Hang-On (live page is behind a bot check; quotes re-read 2026-11-30 in the Wayback copy https://web.archive.org/web/20260709180227/https://segaretro.org/Super_Hang-On)

## Open questions

- Exact world spacing of roadside objects (only categories and rough sizes measured).
- Parallax ratio from one clean case only (Americas stage 13); other windows inconclusive.
- Time bonus per checkpoint read from a 4 fps timer (±1 s); not confirmed by a written source.
- Rumble colours for several themes are low-confidence (alternating colours; see A7).
- The hfov = 90° choice is an assumption; depth-axis values in D3 scale with it.

## Verification

Audit of 2026-11-30 (second agent). Each figure was re-derived from its source: web pages re-fetched and the
quoted words found; scripts re-run on the same inputs; frames re-extracted with ffmpeg at the stated time and
re-measured with an independent native-grid sampler (pixel centres, same as `road_grab.py`) or by eye on 3–8x
crops. Audit frames and crops live only in the session scratchpad. Frame times from `ffmpeg -ss` can land a few
frames away from the first author's, so moving objects were compared through size ratios, not raw rows.

| Figure | Status | How checked |
|---|---|---|
| Native 320 x 224, 60.05 Hz | confirmed; line cite corrected (1527 → 1607) | `segaorun.cpp` re-fetched from GitHub master: `shangon()` line 1607 `set_raw(25.1748_MHz_XTAL / 4, 400, 0, 320, 262, 0, 224)`; 25.1748e6/4/400/262 = 60.054 |
| Whole 1028 x 720 frame is the game; scale 3.2125 / 3.2143 | confirmed | ffprobe 1028x720, 60/1, 1758.77 s; non-black bbox rows 0–719, cols 0–1027 at 15, 40, 60, 500, 1235 s; 1028/320, 720/224 |
| Resample error 2.31 / 1.88 / 2.79 at 320x224 | confirmed | re-ran `road_native_scale.py` on my own frames at 40, 500, 1235 s: same values, next best ≥ 2.99 |
| Flat horizon 128 (57.1 %), 43 clean frames, 18 stages, 23/9/8/3 per course | confirmed | re-filtered `scan.csv` with the stated rules; row 128 first ground row at 19.0 s by pixel dump |
| Most common horizon 128 (1694 of 6074) | confirmed | `road_stats.py` re-run |
| Vanishing row 124.9 / 125.9 / 126.1; slope 5.10 / 5.23 / 5.27 | confirmed | `scan.csv` re-filtered; 19.0 s hand check: edges 137–199 (row 138) and 22–315 (row 182) → 5.27 |
| Bottom width 500.0 / 508.1 / 511.3 px (156.3 / 158.8 / 159.8 %) | confirmed | `scan.csv` re-filtered; `road_params.py` 507.8 from the median law |
| Widest row seen 246 / 300 / 318 | confirmed | `scan.csv` re-filtered |
| Road leaves screen y 182–190 | confirmed (±2) | columns x = 2 and 317 at 19.0 s: right edge reaches x 317 at row 183, left at 190 |
| Half-width artefact cluster (20 frames) | confirmed | same filters without the width cut: 19 fits at 256–261 px + 1 at 164 px |
| Bike height 73 px (32.6 %) | confirmed; top row corrected (150 → 151) | audit mask + 8x crop at 19.0 and 259.0 s: rows 151–223 |
| Bike width 29 px (9.1 %) | corrected → 31 px (9.7 %), x 152–182 | audit mask at 19.0 and 259.0 s; full-res check 31.4 native px; 01-sprite-system note also has ≈ 32 |
| Road ÷ bike width 17.5 | corrected → 16.4 | `road_params.py` re-run with width 31 (script input fixed) |
| Lane peaks, 1691 rows, centre line 1.05 % (n = 2495) | confirmed | `road_lanes.py` re-run: identical histogram and medians |
| Rumble 15–17 px of 262 | confirmed | `road_rle.py` on my native frames at row 176: 16/15 (259.0 s), 17/15 (19.0 s), 17 (1240.5 s); road 261 px |
| Edge line 4–5 px (≈ 1.7 %) | corrected → 4–6 px (1.5–2.3 %) | same dumps: 5/5, 6/5, 4 px |
| Rumble medians 2.6–6.8 % over 24 themes | confirmed | parsed `themes_all.txt`: 0.026–0.068 |
| Theme colour table A7 (sky, ground, road) | confirmed | every hex in A7 sky/ground/road columns found in `themes_all.txt` top colours (Asia 9–10 dark ground #f8d098 vs script #fcd898: within the stated ±8); `road_theme.py` re-run on Americas 7–8 gives the same colours; Africa 1–2 and Asia 1–2 pixel dumps agree within ±8 |
| No fog (#737073 / #737074) | confirmed | 259.0 s pixel: #737074 at rows 150 and 176 |
| Sky haze #d1f0f7 row 104 → #e4f0f9 rows 110–112 | confirmed (±8) | 40 s column dump: #d1f0f7 at 104, #e4f1f7 at 110–112 |
| Ground runs ≈ 15–16; nearest band ≈ 21 rows | corrected → 15–18 runs; nearest band 13–20 rows | column x = 2 at 19.0, 20.0, 259.0 s |
| Runs visible 3 / 16 / 44 (n = 1604) | confirmed | `road_stats.py` re-run |
| Band step 0.0087 (p25 0.0077, p75 0.0093) | confirmed | `road_bandstep.py` re-run on 5 of the clean frames: median 0.0087, p25 0.0077, p75 0.0094 |
| Band rate 27.1 / 28.2 / 29.2 runs/s | confirmed | `road_bandrate.py` re-run 29.5 s + 5 s at (2, 150): 27.91 |
| Road tip p5 78 / median 162.5 / p95 257.5 (n = 4688) | confirmed | `road_stats.py` re-run; by eye at 34.25 s (tip ≈ 65–70) and 296.25 s (≈ 250–260) |
| Hill horizon p1 86 / median 128 / p99 159, min 81 | confirmed | `scan.csv` racing frames without row 80: n = 5588; by eye 48.5 s ground top 150–151 (within ±3 of 152), 72.0 s 100 |
| Parallax 386 vs 515 px → 1.33x | confirmed | `road_parallax.py` re-run 1004 s + 8 s at 30 fps: identical, corr 0.98 / 0.73 |
| Two tilemap layers + text | confirmed | `screen_update_shangon` lines 507–521 draw TILEMAP_BACKGROUND, TILEMAP_FOREGROUND, TILEMAP_TEXT |
| Theme fade 1.0–1.1 s, 3–4 s before the checkpoint | confirmed | own 10 fps sky trace: 73.7–74.8, 135.1–136.1, 314.9–315.8 s; fade ends 3.0–3.9 s and starts 3.9–4.9 s before checkpoints 78.5, 140.0, 318.75 s |
| Every 2 stages, 24 themes | confirmed | 24 distinct windows in `themes_all.txt`; sky colour changes at the three traced pairs |
| Scenery: tree 3.6x | corrected → 2.7x | 3 frames 1357.75–1357.9 s, height/(base − 125.9) = 2.02–2.07 |
| Scenery: lamp 2.3x, 0.37 road widths out | corrected → 2.9x, 0.14–0.20 road widths | 674.1 s pixel dump (arm and head start at row 108) |
| Scenery: billboard 1.6x, 0.25 road width | corrected → 1.8–1.9x, ≈ 0.3 | two boards at 1235.0 s |
| Scenery: start gantry 2.9x, palms > 3x | unconfirmed → relabelled guessed | leg base hidden behind the grid bikes at 12.0 s; palms not re-checked |
| B2 inventory | partly confirmed | by eye at 34.25, 48.5, 296.25, 674.1, 1235.0, 1357.9 s; video times match the stage table |
| Stage counts 6/10/14/18, 280 / 324 km/h, stage length, four songs, Super Scaler | confirmed | Wikipedia wikitext re-fetched, quoted words found |
| Sega Retro quotes (turbo button, checkpoints, hills hide transitions every 2 stages) | confirmed | live page is a bot wall; Wayback copy 2026-07-09 contains all three quotes |
| Lou quotes, z-map, scaling, curve code, two roads, 320x224 / 512x256; no licence | confirmed | page re-fetched; no "licen"/"copyright" text found |
| MAME road chip quote | confirmed | `segaic16_road.cpp` re-fetched |
| Jake: projection, d = 1/tan(fov/2), rumble/lane/fog formulas, v4 defaults, MIT | confirmed | `common.js`, `v4.final.html` lines 99–127, LICENSE, v1 article re-fetched |
| Starting timer 45 / 50 | confirmed | by eye: 45 at 10.75 s; 50 at 256 s (Asia), 625 s (Americas), 1129.5 s (Europe) |
| Checkpoint bonus +24/+25 then +29..+35 (median +32, 44); timer left 4–30 s | confirmed (script) | `road_stages.py` re-run: identical `stages.txt`; my parse: first [25, 24, 25, 25], later 29–35, median 32; by eye 11 → 35 at 47.75/48.25 s, 30 → 62 at 1531.25/1531.75 s. Still no written source |
| Stage durations 27.75 / 31.25 / 39.75 (mean 31.65); course times 188 / 312 / 449 / 570 s | confirmed | parsed `stages.txt` and summed |
| Course spans 0:14–3:22, 4:18–9:30, 10:27–17:56, 18:53–28:23 | confirmed | `stages.txt` start/finish lines |
| Max HUD speed 323 | corrected → 324 | by eye at 1478.5 and 1478.75 s |
| Speed histogram shares | unconfirmed → relabelled guessed | the reader that produced them misread 324 |
| Course select at 613 / 1118 s; music select 0:05 | corrected → 5 s and 616 s; music select 8 s and 620 s | frames at 0.5, 2, 5, 8, 11, 613, 616, 620, 1115, 1118 s |
| Course-select labels (Beginner 6, Junior 10, Senior 14, Expert 18) | confirmed | by eye at 5 s |
| Progress bar x 8–119 / 183 / 247 / 311 | confirmed | bbox of HUD rows 47–59 at 10.75, 256, 625, 1129.5 s (Americas left end reads 6: sprite contamination) |
| HUD row 1 y 14–25 and x boxes; row 2 y 32–46 and x boxes | confirmed (±1) | bbox scan at 40 and 1129.5 s |
| HUD row 3 y 47–59; HUD top 26.3 %; play view 60–223 | corrected → y 48–55; top 25.0 %; play view 56–223 | bbox scan at 40, 1129.5, 1478.75 s |
| Message band y ≈ 64–104 | confirmed (±4) | crop at 49.0 s |
| D3 parameters (d 160, H 1000, 2615, 314, 55, 464, 3, 1648, 164, 1.63 seg/frame, 10.35 m, 1.49 m, 1.98 m) | confirmed (modelled, hfov 90° assumed) | `road_params.py` re-run, self-check passes; values unchanged by the bike-width fix |
| Image files under `reference/` | confirmed clean | only `diagrams/road-layout.png`, drawn by `road_diagram.py` with PIL shapes (no image loaded); re-rendered with the corrected bike width, bar rows and hill label |


# 03 - Proportions: player rider + bike, lean poses, rivals

Reference game: Super Hang-On (Sega, arcade, 1987; sourced: http://arcade.melchman.net/history/sho/index.html "Super
Hang-On was released several times by Sega. The first release was 1987."). Reference footage: "Super Hang-On Longplay (Arcade) [60 FPS]",
https://youtu.be/VtP_3ENHFVY (1758.77 s, 1028x720, 60 fps, AV1; 105,526 frames). Frame numbers below are 60 fps video
frames; time = frame / 60.

This document holds numbers, definitions and scripts only. No game pixels are stored in the project. All frames used for
measuring were extracted to a scratch folder outside the project.

**Labels.** Every figure carries one label:
**measured** (read off video frames by a named script, or "by eye +-N px"), **computed** (arithmetic on measured
figures, script named), **sourced** (a cited page states it), **modelled** (assumptions named), **guessed** (not confirmed).

**Coordinates.** Native pixels, x to the right (0..319), y down (0..223). Pixel spans are inclusive ("x 152-182" = 31 px).
"Edge" coordinates (for % of screen) put the right edge of pixel 182 at 183.

Diagrams (drawn from these numbers with PIL, no game pixels): `diagrams/screen-layout.png`, `diagrams/lean-poses.png`.

---

## 0. The numbers a builder needs first

| Item | Value | Label / source |
|---|---|---|
| Native screen | 320 x 224 px | sourced (ArcadeRTFM) + measured (pixel-grid fit, section 1) |
| Upright player sprite | 31 x 71 px (x 152-182, y 151-221) | measured, `prop_poses.py` + `prop_measure.py`, median of 3,000 frames |
| ... as % of screen | 9.7 % of W, 31.7 % of H | computed, `prop_diagrams.py` |
| Player centre x | 167.5 (52.3 % of W), i.e. 7.5 px right of screen centre | measured (mirror axis of left/right poses, section 3) |
| Player bottom edge | y 222 (99.1 % of H); 2 road rows below the tyre | measured |
| Lean poses per side | 3 regular (L1-L3 / R1-R3) + 1 rare (L4/R4) + upright; left set = mirror image of right set | measured, `prop_poses.py`; 91,499 of 92,185 gameplay frames (99.3 %, computed) carry a pose label |
| Pose sizes (w x h) | U 31x71, 1: 35x69, 2: 45x61, 3: 58x53, 4: 60x52 (ink-fill mask; 62-63 x 52-53 when the 3-px outer shadow tip is counted, by eye +-1) | measured (pose 4: 2-3 single frames) |
| Bike-axis lean (contact -> tail light) | 1: 22.9 deg, 2: 33.4 deg, 3: 42.2 deg (mean of both sides), +-3 deg | measured + computed; audit re-extraction gave 23.6 / 35.9 / 43.9 |
| Straight -> full lean | right: 5 frames (R1 2 f, R2 3 f); left: 6 frames (L0 1 f, L1 2 f, L2 3 f) | measured, `prop_timing.py`, 429 of 438 / 279 of 354 entries |
| Tyre contact point | NOT fixed: moves to the outside of the turn by 9.5 / 17.5 / 23.0 px; tail-light centroid stays within x 163-172 (earlier value "within 3 px of x 166"; checked: the table's own range is 163.7-171.1) | measured |
| Shadow | opaque #414141, drawn as part of the sprite; upright: 29 x 16 px, x 153-181, y 206-221 | measured |
| Road width at the bike's bottom row (y 221) | 496.9 px (median, 4 frames) -> bike = 6.2 % of road width; road = 16.0 bike widths | measured `prop_road.py` + computed |
| Horizon (road vanishing row) | y 126.4 (56.4 % of H); bottom edge to horizon 97.6 px | measured `prop_road.py` |
| Bike height / (bottom edge to horizon) | 71 / 97.6 = 72.7 % | computed |

---

## 1. Native frame

**Native resolution: 320 x 224.**
- sourced: ArcadeRTFM, https://arcadertfm.com/m/shangon : "Display ... Resolution: 320 x 224".
  Also http://arcade.melchman.net/history/sho/index.html : "standard resolution (320 x 224)".
- measured: `measure/prop_grid.py` fits the pixel-cell size inside the video frame from edge energy (search
  3.0-3.4 video px per cell). On 4 frames (t = 60, 120, 300, 600 s; frames 3600, 7200, 18000, 36000) it gives
  x cell 3.2125 video px, offset 0.00 -> native W 320.0; y cell 3.2150, offset 3.13 (= one cell, i.e. -0.08) ->
  native H 224.0. Identical on all 4 frames. The self-check inside the script (synthetic 320x224 noise scaled to
  1028x720) recovers 3.2125.
- So the whole 1028x720 video frame is the active game area: no border, no crop. Scale: 1028/320 = 3.2125 video px per
  native px horizontally, 720/224 = 3.2143 vertically (computed).

**Frame extraction to native size:** `measure/prop_frame.py VIDEO T OUTDIR [N]`
- ffmpeg decodes the exact frame at time T (and N-1 following frames) as RGB.
- Each native pixel (i, j) is sampled as the median of the central 2x2 video pixels of its cell
  (cell centre = ((i+0.5)*3.2125, (j+0.5)*3.2143)). This avoids the blurred cell borders left by the upscale and AV1.
- Writes `f_<frame>.png` (native 320x224) and `v_<frame>.png` (full video frame). Refuses to write inside the project.
- Self-check (runs every time): a random 320x224 image upscaled nearest-neighbour to 1028x720 maps back exactly.

`measure/prop_strip.py` does the same for every frame of the video at once, for the player window
x 90-229, y 120-223 (raw uint8 file, 4.6 GB, scratch only). Verified identical to `prop_frame.py` on frame 1800
(max difference 0). Gotcha found: an ffmpeg crop on yuv420 silently rounds odd offsets to even (1 px shift);
the script converts to RGB before cropping.

---

## 2. Upright (steady) player sprite

Method: `prop_poses.py` labels every frame by pose (section 3). For the upright pose, the per-pixel median of 3,000
labelled frames spread over the whole video (frames 639-102197, all 4 courses) gives the sprite; a pixel belongs to the
sprite if it stays within 30 (max RGB channel difference) of the median in >= 85 % of those frames. Backgrounds differ
between courses, so road pixels drop out. `prop_measure.py` then reads the numbers. Cross-check: the single frame
1800 (t = 30.000 s, plain grey road, by eye on a printed pixel map) gives the same top (151), bottom (221) and left
edge (152).

**Box and position** (measured unless marked)

| | value |
|---|---|
| bbox | x 152-182, y 151-221 -> **31 x 71 px** |
| % of screen | 31/320 = **9.7 % W**, 71/224 = **31.7 % H** (computed) |
| centre x | edges 152..183 -> **167.5** = **52.3 % of W** (computed). The screen centre is 160; see section 3 (mirror axis) and section 7 (road vanishing x 168) - the whole view is centred on x ~168. |
| bottom edge | **y 222 (99.1 % of H)**; rows 222-223 show road under the tyre |
| top | y 151 (67.4 % of H) |
| sprite pixels | 1,653 (stable mask; the tyre tread is animated and drops out of the mask, so true count is a little higher) |

**Silhouette, top to bottom** (row bands by eye on the class map of the median sprite, +-1 row; widths measured from
the mask row extents, `rows_U.npy`)

| band | rows | height | % of 71 | width |
|---|---|---|---|---|
| helmet (seen from behind) | 151-158 | 8 | 11.3 % | 13 px (rows 154-158) |
| rider torso + arms | 159-182 | 24 | 33.8 % | shoulders 23-25 px (rows 161-163); elbows 31 px (x 152-182, rows 168-170); hands/handlebar level 30 px (rows 172-182) |
| tail / seat unit (tail light rows 185-188) | 183-191 | 9 | 12.7 % | tail unit about 21 px (x 157-177, by eye +-1); with the knees on both sides 30 px (x 152-181, rows 183-187) |
| rear tyre, visible | 192-221 | 30 | 42.3 % | 12 px incl. outline (x 162-173) |

Percentages computed as rows / 71. Sum 8 + 24 + 9 + 30 = 71.

Other widths: knee span 30 px (rows 183-187), elbow span 31 px (rows 168-170). Helmet width / sprite width = 13/31
(computed 42 %). Tyre width / sprite width = 12/31 (computed 39 %).

**Colours:** 24 colour clusters at tolerance 40, 25 clusters with >= 4 px at tolerance 32, 52 at tolerance 24
(measured, `prop_measure.py`, greedy clustering, max-channel distance). Video compression adds blend colours at edges,
so the fine count is inflated. Audit note: the same clustering on a median built with a different pixel sampler (one
video pixel per native cell, 60 frames) gives 16 / 16 / 31, so the count depends on the extraction method. Read it as
"about 16-25 distinct colours" - guessed, not confirmed. The exact hardware palette size was not confirmed.

**Asymmetry:** the upright sprite is not left-right symmetric. Flipped about x 167.5 it matches itself only for 77 % of
pixel colours (measured), while its own mirror image (pose "L0", section 3) matches 90 %. Audit re-extraction
(colour match within 40 on the mask overlap): 82 % and 99 %; the exact percentages depend on the method, the
conclusion (U is asymmetric, L0 = mirrored U) holds.

---

## 3. Lean poses

### 3.1 How poses were found (method)

`measure/prop_poses.py` (seeds below) template-matches every one of the 105,526 frames:
- a seed frame per pose on plain road gives a template; its "ink" pixels (dark, max RGB < 70, or strongly
  saturated red/blue) are the match mask;
- score = share of mask pixels within 40 of the template colour, best over x shift -2..2 and y shift -1..0;
  best template wins if score >= 0.80;
- first exploratory run with x shift -24..24 and y shift -3..3 on frames 0-3699 only ever chose (0, 0): the player
  sprite does not move on screen;
- seeds were found by stepping frame by frame through curve entries (e.g. frames 3310-3329, t = 55.167-55.483 s) and
  by inspecting every unlabelled run that was left.

Seeds: U = frame 3310 (t 55.167), L0 = 3355 (55.917), L1 = 3316 (55.267), L2 = 3318 (55.300), L3 = 3321 (55.350),
L4 = 45720 (762.000), R1 = 3748 (62.467), R2 = 3751 (62.517), R3 = 1348 (22.467), R4 = 82680 (1378.000).

Side naming: in L poses the top of the bike and the rider are on screen-left and the road ahead bends left
(checked by eye on frames 3330 and 1348: the road ahead bends left in the L3 frame, right in the R3 frame).

Result: 91,499 of 105,526 frames labelled = 99.3 % of the 92,185 gameplay frames (gameplay = all frames minus the
intro 0-638 and the 4 goal/results sequences, 13,341 frames; computed). Unlabelled: the intro, 4 start grids (12 frames each,
player overlapped by rivals), 4 goal sequences (frames 12178-15282 etc.: rider rides off / results screens) and
short runs of 1-24 frames where a rival or a roadside sign overlaps the player or the off-road shake exceeds 1 px.

Frames per pose (measured, raw labels in `p5/labels.npy`): U 28,578; L0 1,463; L1 2,249; L2 4,392; L3 21,872; L4 10;
R1 2,467; R2 4,586; R3 25,850; R4 32 (sum 91,499). Earlier values U 28,579, L0 1,464, L3 21,874, L4 11, R1 2,468,
R3 25,857 (sum 91,512); checked: those are `prop_timing.py` totals after bridging 13 single unlabelled frames.

### 3.2 How many poses, and how sure

- **Per side: 3 regular lean poses (1, 2, 3) plus a rare 4th.** Plus the upright U, and on the left side an extra
  first step L0.
- **Left set = exact mirror of right set about x = 167.5** (measured): mask overlap / colour match / IoU after flipping
  L about x 167.5 onto R: pose 1 0.94 / 0.91 / 0.89, pose 2 0.97 / 0.94 / 0.94, pose 3 0.999 / 0.95 / 0.999. Flipping
  about 167.0 or 168.0 is clearly worse (pose 3 colour match 0.63 / 0.66). Audit re-extraction (own sampler, 60-frame
  medians): IoU 0.84 / 0.84 / 0.99, colour match 0.99 / 1.00 / 0.99 at 167.5, and clearly worse at 167.0 and 168.0
  (colour match 0.70-0.84) - the 167.5 mirror axis is confirmed; the exact IoU values depend on the mask method.
- **L0 is the upright sprite mirrored** (IoU 0.93, colour match 0.90 vs U). It sits between U and L1 in 868 of its
  913 runs: U > L0 > L1 occurs 433 times, U > L1 never; L1 > L0 > U 435 times, L1 > U never (the rest: L1 > L0 > L1
  31, U > L0 > U 5, next to unlabelled frames 9). L0 holds 1-2 frames in 888 of 913 runs. (Earlier values "354" and
  "353" and "only between U and L1"; checked with `prop_timing.py`'s bridging rule: 354 / 353 are the counts of the
  full 5-pose entry/exit sequences, not of U > L0 > L1.) So the art set
  is one upright + 3 (+1) lean frames, and the game mirrors the whole set for the other side, including the upright.
- Confidence: high for U, 1, 2, 3 on each side (thousands of frames each; template scores 0.9-1.0; mirror check).
  Medium for pose 4: only 42 labelled frames (43 with one bridged gap frame) in 4 runs (L4: frames 45713-45723;
  R4: 50974-50988, 62620-62625, 82660-82685; earlier value "62620-62630"; checked in labels.npy: last R4 frame 62625),
  seen with 1-2 px jitter. It may be a slide/skid state rather than a deeper lean (interpretation, not confirmed).

### 3.3 Measurements per pose

Definitions (`prop_measure.py`):
- **tyre** = near-black pixels (max RGB < 0x30) connected to the lowest near-black pixel;
- **contact** = mean x of tyre pixels in the lowest tyre row (always row 221);
- **tail** = centroid of the dark-red tail-light pixels;
- **axis angle** = line contact -> tail vs vertical (+ = top leans left). Second method: **tyre PCA** = principal axis of
  the tyre pixels. The two disagree by 3-11 deg because the tyre is seen as a tilted ellipse, not a line; the
  contact->tail line is the primary figure;
- **helmet** = centroid of the top 8 rows of the mask; **hang-off** = helmet x minus the axis line's x at the helmet
  row (+ = right of the line).

Poses 1-3 and U: stable median masks (n frames given). Pose 4: single frames, mask = ink pixels + everything they
enclose (method checked against the stable masks: it misses white helmet/suit at the outline, IoU 0.67-0.76, so the
pose-4 top row was read separately by a row scan: y 170 on frames 45720 and 50980).

| pose | n frames (median) | bbox x, y | w x h | % W x % H | contact x | tail (x, y) | axis deg | tyre PCA deg | helmet (x, y) | hang-off px |
|---|---|---|---|---|---|---|---|---|---|---|
| U | 3,000 | 152-182, 151-221 | 31 x 71 | 9.7 x 31.7 | 167.5 | 166.3, 185.7 | 1.9 | -0.2 | 167.0, 154.9 | +1.7 |
| L0 (mirrored U) | 1,447 | 153-183, 151-221 | 31 x 71 | 9.7 x 31.7 | 167.5 | 167.2, 186.4 | 0.5 | -0.2 | 168.1, 155.0 | +1.1 |
| L1 | 2,224 | 151-185, 153-221 | 35 x 69 | 10.9 x 30.8 | 177.0 | 163.7, 189.4 | 22.9 | 25.6 | 164.1, 157.3 | +14.0 |
| R1 | 2,433 | 150-184, 153-221 | 35 x 69 | 10.9 x 30.8 | 158.0 | 171.1, 190.0 | -22.8 | -26.8 | 171.0, 157.4 | -13.8 |
| L2 | 3,000 | 146-190, 161-221 | 45 x 61 | 14.1 x 27.2 | 185.0 | 165.3, 192.9 | 35.1 | 40.6 | 159.0, 165.5 | +13.0 |
| R2 | 3,000 | 145-189, 161-221 | 45 x 61 | 14.1 x 27.2 | 150.0 | 167.7, 192.4 | -31.7 | -39.5 | 176.1, 165.5 | -8.1 |
| L3 | 3,000 | 139-196, 169-221 | 58 x 53 | 18.1 x 23.7 | 190.5 | 165.5, 193.2 | 41.9 | 53.0 | 153.8, 173.7 | +5.7 |
| R3 | 3,000 | 139-196, 169-221 | 58 x 53 | 18.1 x 23.7 | 144.5 | 169.7, 193.6 | -42.6 | -53.8 | 181.1, 173.7 | -6.8 |
| L4 | frames 45716, 45720 | 140-199 / 141-200, 170-221 | 60 x 52 | 18.8 x 23.2 | 192.5 / 193.5 | 173.1-175.6, 195 | 37.6 / 34.2 | (failed) | - | - |
| R4 | frames 50980, 50984, 82680 | 137-196, 170-221 | 60 x 52 | 18.8 x 23.2 | 142.5-143.5 | 161.9-163.5, 195 | -36.5 / -37.1 / -36.2 | -52.4 to -52.7 | - | - |

% columns computed (w/320, h/224). Mean |axis| per step (computed, `prop_diagrams.py`): 1: 22.9 deg, 2: 33.4 deg,
3: 42.2 deg, 4: 36.2 deg. Treat +-3 deg as the measurement noise of the axis method: the tail-light centroid moves
by 1-3 px with the pixel sampler. Audit re-extraction (own sampler, 60-frame medians, same definitions):
L1 23.9 / R1 -23.3, L2 36.2 / R2 -35.6, L3 44.1 / R3 -43.7 (means 23.6 / 35.9 / 43.9); pose 4 on the same 5 frames
33.4 / 35.5 / -33.5 / -32.7 / -35.2 (mean 34.1). Earlier note "the L/R difference on pose 2 (35.1 vs 31.7) comes from
the tail-light centroid (165.3 vs 167.7)"; checked: in the re-extraction L2 and R2 agree (36.2 vs 35.6; tail 164.6 vs
170.6, mirror-consistent), so the pose-2 split is noise, not a real asymmetry. Pose 4 mean: about 34-36 deg +-3.
Box edges: +-1 px (stable-mask threshold; all U and pose 1-3 boxes reproduced exactly by the audit); pose 4: +-2 px
(jitter between frames). Pose-4 width: the ink-fill mask gives 60 px on both extractions, but it drops the 3-px outer
tip of the shadow; by eye that tip reaches x 137-138 (L4, frames 45716/45720) and x 199 (R4, frame 82680), so with the
shadow counted, as for the other poses, pose 4 is 62-63 px wide (measured by eye +-1); the top row reads 169-170.

**What moves when the bike leans** (measured, from the table):
- **The tyre contact point is NOT fixed.** It moves toward the outside of the turn: +9.5 px (pose 1), +17.5 (2),
  +23.0 (3), about +25 (4) from x 167.5. The bottom row stays at y 221 in every pose.
- **The tail light (seat area) is the near-fixed point:** x 163.7-171.1, y 185.7-193.6 over U and poses 1-3 (pose 4: x 162-176); it drops
  3.7 / 7.2 / 7.5 px (poses 1/2/3).
- **The helmet moves inward and down:** x 167.0 -> 164.1 / 159.0 / 153.8 (left side), y 154.9 -> 157.3 / 165.5 / 173.7.
- **Hang-off:** the helmet sits on the OUTSIDE of the contact->tail line (positive for L, negative for R),
  i.e. the rider's upper body is drawn less leaned than the bike, not hanging off to the inside of that line.
  Size: 6-14 px in the table above; audit re-extraction 8.5-15.8 px (L1 14.6, L2 14.8, L3 9.2, R1 -15.8, R2 -13.8,
  R3 -8.5). Earlier value "6-14 px"; checked: about 6-16 px, the value follows the noisy tail-light point (+-6 px).
  Relative to the tail light the helmet is 0.4 px to the outside (L1), then 6.3 and 11.7 px to the inside (L2, L3).
- Height shrinks 71 -> 69 -> 61 -> 53 (-> 52); width grows 31 -> 35 -> 45 -> 58 (-> 60 ink-fill, 62-63 with the
  shadow tip).

**Extremes (knee / elbow / tyre)** - leftmost and rightmost mask pixel and the rows where they occur (measured):
- U: left x 152 at rows 168-171 (elbow) and 183-187 (knee); right x 182 at rows 168-182.
- L1: left x 151 at rows 178-186 (rider's inside arm/knee); right x 185 at rows 199-202 (tyre).
- L2: left x 146 at rows 180-191; right x 190 at rows 215-220 (tyre).
- L3: left x 139 at rows 185-188 (rider's back/arm); right x 196 at rows 214-217 (tyre). By eye on the class map: the
  inside knee/boot (red) is lowest at rows 211-219, x 149-171.
- R poses: mirror image (x' = 335 - x).

### 3.4 Transition speed (frames held, 60 fps)

`measure/prop_timing.py` on the full label sequence (single unlabelled frames bridged):

| sequence | occurrences | most common hold (frames) |
|---|---|---|
| U > R1 > R2 > R3 | 438 | R1 2, R2 3 (429 of 438) -> **5 frames (83 ms) straight to full lean** |
| U > L0 > L1 > L2 > L3 | 354 | L0 1, L1 2, L2 3 (279 of 354); L0 2 frames in 64 -> **6 frames (100 ms)** |
| R3 > R2 > R1 > U | 423 | R2 6 & R1 3 (155), R2 3 & R1 2 (143) |
| L3 > L2 > L1 > L0 > U | 353 | L2 6, L1 3, L0 2 (147); L2 3, L1 2, L0 2 (81) |

Run lengths of all runs (min / median / max frames): pose 1: 1 / 2 / 5-6; pose 2: 1 / 3 / 10-14; pose 3: 1 / 16-17 /
358-408; U: 1 / 11 / 681. (Audit: re-running `prop_timing.py` on the same labels reproduces every count above; a
second bridging rule - any single unlabelled frame takes the previous label - gives 440 / 430, 355 / 280, 424, 355:
same holds.) Entry timing is nearly fixed (2 then 3 frames); exit timing varies (held longer in pose 2),
probably following the player's input (not confirmed).

---

## 4. Other states seen

- **Tyre tread animation** (measured, frames 941-1000, 15600-15659, 68000-68059, upright): the tread area alternates
  between 2 patterns, each held 4-6 frames in these samples (sequence e.g. 000111110000111110...). Probably
  speed-dependent (not confirmed). It is the only part of the upright sprite that changes: over 713 upright frames
  (every 40th of 28,506) no pixel of the stable mask deviates from the median in more than 10 % of frames.
  Audit: not reproduced. With another pixel sampler, 200 upright frames, 16 of the 1,653 mask pixels deviate (> 30) in
  more than 10 % of frames (max 19.5 %), likely edge noise of the sampler - so "only the tread changes" is
  guessed, not confirmed. (28,506 = upright frames with zero shift, confirmed in labels/shift.npy.)
- **Braking:** no sprite change found. The tail-light pixels keep the same colour (red channel 124-141) across 5,702
  sampled upright frames (every 5th of 28,506; measured); no braking-specific pose exists among the labelled frames.
  Audit re-sample (200 upright frames, other sampler): per-frame median red 137-148, also a narrow band; the exact
  range depends on the sampler.
- **Turbo / top speed:** no sprite change found. Frame 82600 (t = 1376.667 s, HUD "SPEED 324KM", read by eye) is
  labelled plain U.
- **Off-road shake (wobble):** on grass/sand the whole sprite jumps 1 px vertically for 2 frames, back for 2 frames
  (measured: y shift -1 on frames 12015-12016, 12019-12020 ... 12039 at t = 200.25-200.65 s; +1 on frames
  26061-26082, t = 434.35-434.70 s), plus 1-3 px x jitter (earlier value "1-2 px"; checked: the audit template fit
  finds dx +3 on frames 12039-12040). 5,746 frames carry the -1 shift.
- **Pose 4 (slide?)**: see 3.2; 42 labelled frames (43 with one bridged frame), with jitter.
- **Crash:** none in this video (measured: no long unlabelled gameplay run; the longest unexplained run is 24 frames,
  a rival overlapping the player at frames 50950-50973). Crash pose count and duration: **not measured** - needs
  other footage.
- **Restart:** none in this video (no crash, no continue screen seen).
- **Start grid / goal:** the player starts in the grid among rivals (frames ~639-651 and the 12-frame runs at 15283,
  37424, 67781); at each goal the player sprite rides away and shrinks toward the horizon (e.g. frames 12178-12345,
  t = 202.97-205.75 s, by eye on a contact sheet).

---

## 5. Rivals

Method: `measure/prop_rival.py FRAME x0 y0 x1 y1` - background colours = colours on a hand-drawn box border; sprite =
largest blob of pixels farther than 28 from all of them; prints the bbox (+-1 px). Each result was checked on a 4x
debug image; boxes that cut another sprite were redrawn or the value was read by eye.

| distance | time (frame) | rival colour | bbox (x, y) | w x h | bottom row | vs player upright (31 x 71) | label |
|---|---|---|---|---|---|---|---|
| far | 30.000 s (1800) | green | 149-159, 124-138 | 11 x 15 | 138 | 0.35 W, 0.21 H | measured |
| far | 1376.667 s (82600) | blue | about 183-197, 126-144 | about 13-15 x 19 | 144 | about 0.42-0.48, 0.27 | guessed, not confirmed (earlier value 186-200, 126-145, 15 x 20; audit by eye reads right edge 197 and bottom 144; left edge unclear against white road paint) |
| mid | 848.667 s (50920) | yellow/red | 178-193, 132-157 | 16 x 26 | 157 | 0.52, 0.37 | measured by eye +-1 (earlier value 132-159, 16 x 28; checked: rows 158-159 are road) |
| mid, leaning | 22.467 s (1348) | green | 231-263, 136-161 | 33 x 26 | 161 | (lean frame) | guessed, not confirmed (audit reads x ~236-262, y 136-158: the white bike blends into the white roadside stripes) |
| near, 3/4 view | 1377.000 s (82620) | blue | 214-243, 134-176 | 30 x 43 | 176 | 0.97, 0.61 | measured, auto blob + by eye +-1 (earlier value 214-242, 123-176, 29 x 54; checked: rows 118-133 above the rider are a roadside tree trunk, not the rival) |
| grid, 1 row ahead | 257.000 s (15420) | yellow/red | 107-139, 142-206 | 33 x 65 | 206 | 1.06, 0.92 | measured |
| grid, 1 row ahead | 257.000 s (15420) | blue | 192-222 (auto), top 142 by eye | 31 x 65 | 206 | 1.00, 0.92 | measured + by eye +-1 |
| alongside, side view | 848.333 s (50900) | green | 262-315, 157-222 | 54 x 66 | 222 | 1.74, 0.93 | measured |

Ratios computed (w/31, h/71).

- **Views:** rivals are not only scaled: near and alongside they show 3/4 and side views (frames 50900, 82620,
  and the grid at 11.667 s), and they lean in curves (frame 1348). How many lean frames rivals have: **not determined**.
- **Scaling:** rival size does not follow the road-width scale exactly. Example: grid rivals with bottom row 206 are
  31-33 px wide, while the road at row 206 is 0.84 x as wide as at the player's row 221 (computed from the fitted
  edge lines), so a road-proportional copy of the 31 px player would be about 26 px. Far rivals measure larger still
  relative to the road. Treat rival scaling as its own curve, not as "same as road" (measured samples above; the curve
  itself was not fitted).
- **Colour variants:** 4 rider/bike colour schemes seen (by eye on the 4 start grids, frames 700, 15420, 37440,
  67800 = 11.667, 257.000, 624.000, 1130.000 s): yellow + dark red, green + white, dark blue + white,
  white + light blue/lavender. Left/right grid positions look like mirrored copies (by eye).
- **Most on screen at once:** 7 rivals plus the player (by eye, start grid frame 700, t = 11.667 s). More may hide
  behind the player sprite.
- **Speed relative to the player:** at player HUD speeds 235-249 km/h (read by eye, frames 50900-50945) the yellow
  rival goes from 16 x 26 px (bottom row 157, frame 50920; earlier value 16 x 28 / row 159, see table) to level with the player at about frame 50950 (by eye
  +-3 frames), i.e. about 30 frames = 0.5 s. Rivals are slower than the player at full speed; their absolute speed is
  not shown on screen and was not measured.
- **Sideways movement:** not measured.
- **Draw order:** rivals behind the player are drawn under the player sprite (by eye, frame 82640 and 50945; audit checked 50945-50950 by eye, 82640 not re-checked).

---

## 6. Shadow under the bike

- **Present, opaque, part of the sprite** (measured): a dark grey #414141 area flanking the bottom of the tyre. Its
  colour stays 65/65/65 (+-2) on 13 frames sampled across the video while the road next to it ranges from 115 to 221 in
  brightness, so it is not transparent and not road-tinted.
- **Upright:** two lobes either side of the tyre, x 153-181 (29 px), rows 206-221 (16 px), 147 px area; the tyre
  (x 162-173) sits between the lobes. Width = 94 % of the sprite width; height = 23 % of the sprite height (computed).
  Offset: centred on x 167.0, i.e. under the sprite centre; bottom flush with the tyre bottom row 221.
- **Leaning:** the shadow moves to the inside of the turn while the tyre swings out. By eye on the class maps
  (+-1 px): L1 x 152-165, rows 207-221; L3 x 139-186, rows 209-221 (shadow under the rider's inside knee).
  R poses mirror these. (The automatic shadow box for lean poses also picks up dark tread pixels; use the by-eye
  values.) Audit: these by-eye boxes were not reproduced (a colour filter 65 +-8 on the audit medians gives
  L1 x 153-174, L3 x 140-194, both still including tread pixels), so the L1/L3 shadow boxes are guessed, not
  confirmed; only "the shadow shifts toward the inside of the turn" is supported.

---

## 7. Sprite-to-world ratios

Road geometry, `measure/prop_road.py` on 4 straight, flat road frames (frames 1001, 1800, 15635, 37646;
t = 16.683, 30.000, 260.583, 627.433 s): "road" = unsaturated grey run through x 160 (asphalt, lane paint and edge
stripes), edges fitted with robust straight lines (RMS residual 0.34-0.68 px).

| | 1001 | 1800 | 15635 | 37646 | median |
|---|---|---|---|---|---|
| vanishing row y | 126.34 | 126.38 | 126.45 | 126.26 | **126.4** |
| vanishing x | 167.92 | 169.31 | 168.27 | 168.00 | **168.1** |
| road width at row 221 (px) | 496.74 | 496.36 | 497.01 | 497.25 | **496.9** |
| road width at row 187 | 318.33 | 318.00 | 318.28 | 318.80 | 318.3 |
| road width at row 151 (helmet top) | 129.41 | 129.15 | 129.04 | 129.85 | 129.3 |

All measured. The road is wider than the screen at the bike's row: at row 221 the edges sit at x -79 and x 418
(frame 15635), and they leave the screen below rows ~184 (right edge) and ~191 (left edge) on frame 15635 (earlier
value "below row ~180"; checked: last on-screen edge rows 183 and 190 in the audit fit). First visible road row at
x 160: 130 (3 frames).

Computed (`prop_diagrams.py`):
- **Bike width / road width at the bike's bottom row (221):** 31 / 496.9 = **6.2 %** (road = **16.0 bike widths**).
  Full lean (58 px): 11.7 %.
- **Tyre width / road width:** 12 / 496.9 = 2.4 %.
- **Bike height / distance from bottom screen edge to horizon:** 71 / (224 - 126.4 = 97.6) = **72.7 %**.
  The helmet top (y 151) is 24.6 rows below the horizon.
- **Horizon row:** 126.4 / 224 = 56.4 % of screen height from the top. HUD occupies rows 0-55 (measured on frames
  1001 and 1800; HUD content rows 14-55, rows 0-13 empty; lap-time messages extend lower).
- **Horizontal centring:** sprite centre 167.5 and road vanishing x 168.1 both sit about 8 px right of the screen
  centre 160.

---

## 8. Scripts (all in `reference/measure/`, Python 3 + numpy + PIL + ffmpeg; run with `python3 -I`)

| script | does | self-check |
|---|---|---|
| `prop_grid.py` | fits the native pixel grid in full video frames | synthetic 320x224 -> 3.2125 |
| `prop_frame.py` | frame at time T -> native 320x224 PNG (+ full frame) | round-trip on synthetic image |
| `prop_strip.py` | native player window for every frame -> raw file | (checked vs prop_frame, diff 0) |
| `prop_poses.py` | per-frame pose labels + per-pose median sprite and stable mask | `shifted()` round-trip |
| `prop_measure.py` | bbox, contact, tail, axis, PCA, helmet, hang-off, shadow, colours | synthetic bar: 0 deg |
| `prop_timing.py` | pose hold times and entry/exit sequences | - |
| `prop_road.py` | road edges, vanishing point, road width per row | synthetic trapezoid |
| `prop_rival.py` | bbox of one sprite inside a hand-drawn box | synthetic block |
| `prop_diagrams.py` | draws the two diagrams and prints the computed ratios | - |

Reproduce (VIDEO = local copy of the YouTube video, SCR = a scratch folder outside the project):

```
python3 -I prop_strip.py VIDEO SCR/strip.u8
python3 -I prop_poses.py SCR/strip.u8 SCR/p5 U=3310 U.b=3355 A1=3316 A2=3318 A3=3321 A4=45720 B1=3748 B2=3751 B3=1348 B4=82680
STRIP=SCR/strip.u8 python3 -I prop_measure.py SCR/p5 U U.b A1 A2 A3 B1 B2 B3 B4=frame:82680 A4=frame:45720
python3 -I prop_timing.py SCR/p5/labels.npy U,U.b,A1,A2,A3,A4,B1,B2,B3,B4
python3 -I prop_frame.py VIDEO 260.583333 SCR/road && python3 -I prop_road.py SCR/road/f_015635.png
python3 prop_diagrams.py ../diagrams
```
(In the scripts A = left lean, B = right lean, U.b = L0.)

---

## 9. Limits and open questions

- Crash, restart and braking poses: not in this footage (or not visually distinct). Need a second video that shows a
  crash to measure crash pose count and duration.
- Pose 4: few frames, jittery, cause unknown (slide or deeper lean). Numbers +-2 px / +-3 deg.
- Rival lean-frame count, rival scaling curve and rival sideways movement were not measured.
- Colour counts are clustered from compressed video, so they are ranges, not palette facts.
- Tread animation speed vs bike speed: not measured.

## Links

- Reference video: https://youtu.be/VtP_3ENHFVY ; curve entry used for seeds: https://youtu.be/VtP_3ENHFVY?t=55 ;
  right-lean entry: https://youtu.be/VtP_3ENHFVY?t=62 ; pose 4: https://youtu.be/VtP_3ENHFVY?t=762 and
  https://youtu.be/VtP_3ENHFVY?t=1377 ; start grid: https://youtu.be/VtP_3ENHFVY?t=11 ; off-road shake:
  https://youtu.be/VtP_3ENHFVY?t=200 ; rival alongside: https://youtu.be/VtP_3ENHFVY?t=848
- Native resolution: https://arcadertfm.com/m/shangon ("Resolution: 320 x 224"),
  http://arcade.melchman.net/history/sho/index.html ("standard resolution (320 x 224)")

## Verification

Independent audit, 2026-11-30. Method: every key figure re-derived from the video (local copy of
https://youtu.be/VtP_3ENHFVY, ffprobe: AV1 1028x720, 60/1 fps, 1758.766667 s, 105,526 packets) with the auditor's own
frame decoder and a different native sampler (one video pixel nearest each cell centre instead of the 2x2 median), own
60-frame medians per pose (frames spread over 639-102197), own road fit, own char maps / 4-6x zoom crops read by eye,
and by re-running the document's scripts on the same inputs. Web sources re-fetched. Audit scripts and frames live in the
scratch folder only (`research/audit-proportions/`: aud.py, grid_chk.py, pose_chk.py, mirror_chk.py, timing_chk.py,
l0_chk.py, u_chk.py, shake2.py, road_chk.py, rival_chk.py, cmap.py, cmap2.py). No game pixels in the project.

| figure | status | how checked |
|---|---|---|
| Video: title, 1758.77 s, 1028x720, 60 fps, AV1, 105,526 frames | confirmed | yt-dlp title "Super Hang-On Longplay (Arcade) [60 FPS]"; ffprobe -count_packets |
| Sega, 1987 | confirmed (sourced) | melchman page: "released several times by Sega. The first release was 1987." |
| Native 320 x 224 | confirmed | arcadertfm.com/m/shangon: "Resolution: 320 x 224"; melchman: "standard resolution (320 x 224)"; own Fourier grid fit on frames 3600/7200/18000/36000/50000: x period 3.2125 (320.00 cells), y 3.2145 (223.99 cells) |
| Grid cell 3.2125 x 3.2150, offset 0, same on 4 frames | confirmed | re-ran prop_grid.py on own full frames: identical output on all 4 |
| prop_strip == prop_frame on frame 1800 | confirmed | strip.u8[1800] vs prop_frame.py output: max diff 0 |
| Upright bbox x 152-182, y 151-221, 31 x 71, 1,653 px | confirmed | own 60-frame median + stable mask: same box, same 1,653 px; char map of frame 1800 by eye |
| 9.7 % W, 31.7 % H, centre 167.5 (52.3 %), bottom edge 222 (99.1 %), top 67.4 % | confirmed | arithmetic re-done (31/320, 71/224, 167.5/320, 222/224, 151/224) |
| Upright bands and widths (helmet 13, shoulders 23-25, elbows 31, hands 30, knees 30, tyre 12) | confirmed (+-1 row) | row extents of own U mask; frame 1800 char map; band percentages re-computed (8/24/9/30 of 71) |
| Colour counts 24 / 25 / 52 | unconfirmed | own sampler gives 16 / 16 / 31: relabelled "about 16-25, guessed, not confirmed" |
| U self-mirror 77 %, L0 vs mirrored U 90 % | corrected (method-dependent) | own medians: 82 % and 99 % colour match; conclusion holds |
| Pose labels: 91,499 labelled, 13,341 excluded, 92,185 gameplay, 99.3 % | confirmed | own count on labels.npy: excluded = unlabelled runs > 30 frames (639+167+2909+3153+3145+3328); 91,499/92,185 = 99.26 % |
| Frames per pose | corrected | raw labels: U 28,578, L0 1,463, L3 21,872, L4 10, R1 2,467, R3 25,850 (doc had bridged totals) |
| Pose 4 count 43, runs | corrected | 42 labelled + 1 bridged; R4 run 62620-62625, not -62630 |
| Seeds (frame -> label) and frame -> time | confirmed | labels.npy at each seed frame; all frame/60 times re-computed |
| Mirror axis x 167.5 | confirmed | own masks flipped about 167.0/167.5/168.0: 167.5 best (colour match 0.99-1.00) |
| Mirror IoU 0.89 / 0.94 / 0.999 | corrected (method-dependent) | own masks: 0.84 / 0.84 / 0.99 |
| L0 between U and L1 (354 / 353 counts) | corrected | U>L0>L1 433, L1>L0>U 435; 868 of 913 L0 runs between U and L1 |
| Pose boxes 1-3 (35x69, 45x61, 58x53, exact x/y spans) and % of screen | confirmed | own 60-frame medians: identical spans for L1, R1, L2, R2, L3, R3, L0 |
| Pose 4 box 60 x 52 | corrected | prop_measure ink-fill on own frames: 60 x 44-52 as documented; by eye the shadow tip adds 2-3 px -> 62-63 wide, top 169-170 |
| Contact x per pose, shifts 9.5 / 17.5 / 23.0 | confirmed | own medians: 177.0 / 185.0 / 190.5 (L), 158.5 / 150.0 / 144.5 (R) |
| Axis means 22.9 / 33.4 / 42.2 deg (+-3) | confirmed within +-3 deg | own medians: 23.6 / 35.9 / 43.9 |
| Pose-2 L/R split explanation | corrected | own L2/R2 agree (36.2 / 35.6); split is noise |
| Pose 4 axis 34.2-37.6 (mean 36.2) | confirmed within +-3 deg | re-ran prop_measure on frames 45720 / 82680: 34.2 / -36.2; own sampler on 5 frames: 32.7-35.5 |
| Tyre PCA 26 / 40 / 53 deg | confirmed (+-1.5 deg) | own medians: 27.0/26.1, 39.5/39.5, 54.2/54.1 |
| Tail light "within 3 px of x 166" | corrected | doc's own table 163.7-171.1; own medians 163.1-172.0 -> "x 163-172" |
| Tail drop 3.7 / 7.2 / 7.5 px | confirmed (+-1) | own: 2.9 / 6.4 / 7.4 (L side) |
| Helmet path (x 167.0 -> 164.1 / 159.0 / 153.8, y 154.9 -> 157.3 / 165.5 / 173.7) | confirmed (+-1) | own: 167.0 -> 163.1 / 159.2 / 153.9; y 154.9 -> 156.7 / 165.5 / 173.7 |
| Hang-off 6-14 px outside the line | corrected | own: 8.5-15.8 px, outside the line confirmed; range widened to ~6-16 |
| Extremes rows (U, L1, L2, L3) | confirmed (+-2 rows) | row extents of own masks |
| Ink-fill check IoU 0.67-0.76 | confirmed | re-ran prop_measure.py --check: U 0.672, L3 0.757 |
| Transition table (438/429, 354/279, 64, 423/155/143, 353/147/81), 83 / 100 ms | confirmed | re-ran prop_timing.py on labels.npy: identical; own second bridging rule gives the same modes |
| Run-length stats per pose | confirmed | own run collapse on labels.npy |
| Tread: 2 phases, 4-6 frames | confirmed | own tyre-region 2-cluster on frames 941-1000, 15600-15659, 68000-68059: runs 4-6 (edge runs shorter) |
| "Only the tread changes" (no mask pixel > 10 %) | unconfirmed | own 200-frame sample: 16 px exceed 10 % (max 19.5 %); relabelled guessed |
| 28,506 / 713 / 5,702 | confirmed | 28,506 = U frames with zero shift in shift.npy; 28,506/40 and /5 rounded up |
| Tail-light red 124-141 | corrected (method-dependent) | own sampler, 200 frames: 137-148; "no braking change" still holds in sample |
| Frame 82600: SPEED 324KM, label U | confirmed | HUD read by eye on own frame; labels.npy[82600] = U |
| Off-road shake: dy -1 on 12015-16, 12019-20 ... ; +1 on 26061-26082; 2 on / 2 off | confirmed | own per-pose template fit on every frame 12008-12043 and 26058-26083 |
| Off-road x jitter 1-2 px | corrected | own fit: up to 3 px (frames 12039-12040) |
| 5,746 frames with -1 shift | confirmed | count of dy = -1 in shift.npy |
| Longest unexplained run 24 frames at 50950; grid runs 12 frames at 651/15283/37424/67781 | confirmed | own run list on labels.npy |
| Goal ride-off 12178-12345 | confirmed (by eye) | own frames 12178, 12260, 12345 |
| Side naming (L3 frame 3330 road bends left, R3 frame 1348 bends right) | confirmed (by eye) | own frames |
| Shadow #414141, opaque | confirmed | own 200 U frames: shadow median 62-66 per channel while road at (140,221) ranges 116-254 |
| Shadow upright x 153-181, y 206-221, 147 px, 94 % / 23 % | confirmed (own 145 px) | own U median, 65 +-8 colour filter: x 153-180/181, y 206-221 |
| Shadow lean boxes L1 / L3 | unconfirmed | not reproduced; relabelled guessed |
| Road: vanishing y 126.4, x 168.1, width 496.9 at row 221, 318.3 at 187, 129.3 at 151 | confirmed (+-0.2 / +-1 px) | re-ran prop_road.py on own frames: y 126.15-126.38 (median 126.36), x median 168.2, w221 496.6-497.7 (median 497.0); own simpler fit agrees within 1 px |
| Road edges x -79 / 418 at row 221 (frame 15635); first road row 130 | confirmed | own fit -79.0 / 418.0; top=130 on 3 frames |
| Road leaves screen "below row ~180" | corrected | own fit: rows ~184 (right) and ~191 (left) |
| 6.2 %, 16.0 widths, 11.7 %, 2.4 %, 72.7 %, 24.6 rows, 56.4 %, 0.84, 26 px | confirmed | arithmetic re-done (python) |
| HUD rows 0-55 | confirmed | own row scan on 1001 / 1800: HUD content rows 14-55 |
| Rival far 11 x 15 (frame 1800) | confirmed (+-1) | own blob: 149-159, 125-138 |
| Rival far 15 x 20 (frame 82600) | unconfirmed | by eye ~13-15 x 19, bottom 144; relabelled guessed |
| Rival mid 16 x 28 (frame 50920) | corrected | 16 x 26, bottom 157 (char map + zoom) |
| Rival leaning 33 x 26 (frame 1348) | unconfirmed | white bike on white stripes; relabelled guessed |
| Rival near 29 x 54 (frame 82620) | corrected | 30 x 43, top 134: box had included a tree trunk |
| Grid rivals 33 x 65 / 31 x 65 (frame 15420) | confirmed (+-1) | own blob 32 / 30 wide, bottom 206; top 142 by eye on char map |
| Side-view rival 54 x 66 (frame 50900) | confirmed (+-1) | own blob 262-315, 158-222 |
| 4 colour schemes, 7 rivals + player, mirrored grid | confirmed (by eye) | own frames 700, 15420, 37440, 67800 |
| HUD speed 235-249 km/h, level at ~50950, ~0.5 s | confirmed (by eye) | own HUD crops 50900 / 50920 / 50945 read 235 / 242 / 249 KM; contact sheet 50920-50960 |
| Diagrams screen-layout.png, lean-poses.png (and road-layout.png from another doc) | confirmed self-drawn | viewed: boxes, lines, labels only, no game pixels; lean-poses shows the ink-fill pose-4 width 60 and bridged pose-4 frame counts 11 / 32 |

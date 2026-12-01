# 08 - Crash: what happens when the rider falls, and a neutral structure for our own crash

Reference game: Super Hang-On (Sega, arcade, 1987). The owner's longplay (https://youtu.be/VtP_3ENHFVY) contains no
crash, so other footage was used. Conventions as in 03-proportions.md: native 320 x 224 px, x to the right, y down,
rows counted from the top, spans inclusive, time in 1/60 s frames ("ticks"). No game pixels are stored in the project:
every frame used was extracted to a scratch folder outside it.

**Labels.** **measured** (read off video frames: video id, frame, method), **computed** (script named),
**sourced** (a cited document states it), **modelled** (assumptions named), **guessed** (not confirmed).

Diagram: `diagrams/crash-timeline.png` (drawn by `measure/crash_diagram.py`, boxes and labels only).

---

## 0. The numbers a builder needs first

| Item | Value | Label / source |
|---|---|---|
| Crash kinds seen | 2: **thrown** (rider and bike launched into the air, then tumble) and **slide** (bike goes down and slides, no flight) | measured, by eye on contact sheets: 2 + 20 crashes in 2 videos (section 2). Earlier value 2 + 17; checked: the port list has 20 entries, each re-found by the audit's shadow scan |
| Impact to regained control, thrown | 302 and 269 ticks (5.03 s, 4.48 s) | measured, MAME video flPaIeHwNLI, crashes A1, A2 (section 3) |
| Impact to regained control, slide | 225 ticks (3.75 s), +-2 | measured, video 8y1WmEPFcU4 (30 fps content), crash B1, frames 45551-45776. Earlier value 211 (impact taken at 45564); checked: the hard speed drop starts at 45551 |
| Speed readout after impact | falls to 0 in 78 / 75 / 92 ticks (A1 / A2 / B1); 6-7 km/h per tick at first, about 1.2 km/h per tick below 30 km/h. Earlier values 82 / 75 / about 80; checked: A1 shows 0 from frame 6885 (+78), B1 from 45643 +-1 (+92 from the corrected impact) | measured (HUD read by eye) + computed (`crash_decel.py`) |
| Road during the fall | keeps scrolling while the speed readout falls, then stands still | measured by eye (A1 sheets). The earlier "change drops to about 0 from frame 6884, +77" is not confirmed: tumbling sprites and passing rivals keep changing the image after that |
| Camera distance covered after impact | 26.5 m (A1), 24.0 m (A2) | computed, `crash_decel.py` (integral of the readout; assumes readout = real speed) |
| Rider and bike | separate sprites from the first frames after impact; each has its own animation | measured, by eye (sheets of A1 every 2nd and 8th frame) |
| Distinct poses | rider at least 8, bike at least 6 (lower bounds) | measured, by eye; not counted frame by frame |
| Rider lying still (A1) | 27 x 13 px at rows 154-166 | measured, `crash_boxes.py`, flPaIeHwNLI frames 6928-7046 |
| Ground shadow while airborne | separate flat dark ellipse on the road at rows 204-214, about 61-66 x 7-10 px, under the flying sprites | measured, dark-pixel box, A1 frames 6818 and 6822; the size depends on the threshold (dark core, max channel < 70: 61-63 x 7-8; with the mixed edge, < 110: 66 x 9-10). Earlier value 61-62 x 8-9 |
| Restart | player reappears upright on the road centre after the camera has panned back to the road; readout 0 until the frame before, 1 km/h on the restart frame (A1, A2), 2 km/h (B1); no walking back, no remount animation | measured, A1 frame 7109, A2 frame 9962, B1 frame 45776 |
| Timer / score during the crash | timer keeps counting down; score frozen until the restart | measured, A2: TIME 7 at frame 9688, 3 at 9928, 2 at 9961 and 9988; SCORE 6412070 unchanged from 9688 to 9962. Earlier text "TIME 7 -> 2 over 9688-9928"; checked: 3 at 9928 |
| Written sources | none found (2 pages tried) | section 4 |

---

## 1. Footage

| Video | Version, and how known | Resolution / rate | Active area and scale | Crashes |
|---|---|---|---|---|
| flPaIeHwNLI "Super Hang-On (MAME) (Tubers High Score Challenge) FINAL", https://youtu.be/flPaIeHwNLI | **arcade** ROM in MAME: title says MAME; HUD has the course progress bar under the timer as in 02-road-and-course.md section E | 1032 x 720, 60 fps (ffprobe); a new image on every frame (frame-to-frame change never 0 while racing) | whole frame; the pixel-grid fit (`prop_grid.py`) gives 3.2150 x 3.2125-3.2150 video px per native px, offset 0, so the 320-px game spans 1029 px and the last 3 columns are encoder padding; used area x 0, y 0, 1029 x 720 | 2 (A1, A2) |
| Tf3ifK4JSJo "Super Hang-On (MAME) (Tubers High Score Challenge) extra run" | arcade in MAME (same channel, title) | 1032 x 720, 60 fps | same fit as above | 0 (shadow detector found no gap) |
| 8y1WmEPFcU4 "Super Hang-On Arcade Playthrough. Beginner to Expert" | arcade game in a **re-release / emulation of unknown make**: the game sits in a decorated pillarbox with a "(c)SEGA" mark in the corner; the HUD matches the arcade layout (progress bar). Not plain MAME, so every figure from it is labelled "port" | 1280 x 720, 59.94 fps container (60000/1001, ffprobe; earlier text said 60), but **only 30 new images per second** (every second frame is a copy: frame-to-frame change alternates with 0) | game area x 126-1154, y 0-719 (dark border columns at x 124-125 and 1154-1155); grid fit 3.2150 px per native px, offset 0.24 (offset not confirmed: the audit's fit gave about -0.4 px; sub-pixel); used area x 126, y 0, 1029 x 720 | 20 (earlier value 17; checked: 20 listed and re-found) |

Search queries used (yt-dlp, `ytsearch`): "Super Hang-On arcade crash", "... arcade gameplay beginner", "... arcade MAME",
"... arcade 60fps", "... arcade crashes compilation", "... arcade first time playing", "... arcade bad run crash game
over", "... arcade attempt". Expert and TAS runs were skipped (few or no crashes).

Crash finder (`measure/crash_*` plus a scratch scan): at 10 frames per second, count pixels of the player's opaque
shadow grey (#414141 +-14) in rows 200-221, x 120-215; a crash is a run of at least 1 s with fewer than 40 such pixels.
Checked on flPaIeHwNLI: it finds exactly the two crashes seen on the 1-frame-per-second overview sheet, and no false
run on Tf3ifK4JSJo. Its run starts when the shadow leaves the player's spot, which is up to about 0.5 s after impact
in a thrown crash (the ground shadow stays under the flying rider for a while), so impact frames below come from the
speed readout instead.

---

## 2. Every crash found

Times are video seconds (start of the shadow gap, 10 fps scan, +-0.1 s). Speed: the HUD readout about 0.67 s before
the gap starts, read by eye where read. "Hit" is what the contact sheets show, by eye.

| Id | Video | Time | Kind | Hit / what happened | Speed before |
|---|---|---|---|---|---|
| A1 | flPaIeHwNLI | 113.45 (impact, frame 6807) | thrown | roadside billboard, on a bend | 231 km/h at the last frame before impact (measured) |
| A2 | flPaIeHwNLI | 161.55 (impact, frame 9693) | thrown | left the road onto grass for about 0.5 s, then a tree | 211 km/h (measured) |
| P1 | 8y1WmEPFcU4 | 147.6 | thrown | roadside object (by eye) | not read |
| P2 | 8y1WmEPFcU4 | 376.8 | thrown | roadside post/sign (by eye) | 261 km/h 0.67 s before the gap (measured, 376.13 s); 324 at 375.8 s, so the drop had already begun. Earlier value 251 |
| P3 | 8y1WmEPFcU4 | 549.2 | thrown | rock at the roadside | not read |
| P4 | 8y1WmEPFcU4 | 612.8 | thrown | roadside object, beside a tree | not read |
| B1 | 8y1WmEPFcU4 | 760.8 (impact frame 45551 +-2) | slide | off the road on grass, a tree passes at the start of the hard drop, a second tree as the bike tips | 292 km/h at frame 45550 (measured). Earlier values 759.4 s and 216 km/h at frame 45564; checked: the shadow gap starts at 760.8 s (frame 45604) and the readout is already falling about 5 km/h per tick from 45551 |
| P5 | 8y1WmEPFcU4 | 790.1 | thrown | billboard | not read |
| P6 | 8y1WmEPFcU4 | 813.9 | slide | off the road on grass | not read |
| P7 | 8y1WmEPFcU4 | 918.1 | thrown | arrow sign at a bend | not read |
| P8 | 8y1WmEPFcU4 | 1001.5 | thrown | roadside object (by eye) | not read |
| P9 | 8y1WmEPFcU4 | 1044.5 | slide | off the road | not read |
| P10 | 8y1WmEPFcU4 | 1081.8 | thrown | tree | not read |
| P11 | 8y1WmEPFcU4 | 1099.9 | thrown | tree | not read |
| P12 | 8y1WmEPFcU4 | 1170.0 | thrown | rock | not read |
| P13 | 8y1WmEPFcU4 | 1425.4 | slide | off the road | not read |
| P14 | 8y1WmEPFcU4 | 1516.6 | thrown | tree | not read |
| P15 | 8y1WmEPFcU4 | 1588.2 | slide | off the road on grass | 188 km/h 0.67 s before the gap (measured, 1587.53 s; 242 at 1587.2 s, falling). Earlier value 196 |
| P16 | 8y1WmEPFcU4 | 1763.4 | thrown | billboard | not read |
| P17 | 8y1WmEPFcU4 | 1805.4 | thrown | arrow sign; rider in the air above the sign at 1805.2 s (by eye). Earlier kind "slide" | not read |
| P18 | 8y1WmEPFcU4 | 1896.7 | slide | off the road, rivals close by | 151 km/h (measured; audit read 149 at 1896.03 s) |
| P19 | 8y1WmEPFcU4 | 1941.1 | slide | off the road | not read |

Shadow-gap lengths (10 fps scan, +-0.2 s; measured): thrown 3.4-4.5 s (15 crashes; 4.0-4.5 s except P3 and P17 at 3.4 s),
slide 2.8-2.9 s (7 crashes). Earlier values thrown 4.0-4.9 s, slide 2.7-3.4 s; checked by re-scanning all 22. All 22 crashes were
against roadside objects or after running off the road; no crash against a rival was seen (rivals were close in P18
only). What decides thrown versus slide is **not confirmed**: both kinds happened at about 150-320 km/h (earlier text: 150-250; checked: B1 slide at 292, P2 thrown from 324); in the
sheets the slide kind tends to follow a run over the grass and a glancing contact (guessed, not confirmed).

No light touch without a crash was isolated. Riding on the grass before A2 slowed the readout from 263 to 218 km/h
in 30 ticks (frames 9658-9688; measured), against 6-7 km/h per tick after an impact.

---

## 3. Sequence structure, frame by frame

Frame numbers are video frames; "+n" is ticks after impact. Impact = first frame of the hard speed drop on the HUD
(readout read by eye per frame on 4x enlargements; A1: 238, 237, 234, 232, 231 then 223, 216, 209 ... on frames
6802-6809; A2: 218, 216, 215, 212, 211 then 204, 197 ... on frames 9688-9695).

### 3.1 A1: thrown, billboard, 231 km/h (MAME, true 60 fps)

| Phase | Ticks after impact | What the screen does | Label |
|---|---|---|---|
| Impact | 0 | billboard passes over the player sprite; readout starts to fall | measured, frame 6807 |
| Airborne | +1 to about +35 | rider rises off the bike, arms up, then rotates; bike flips separately; both are drawn larger than the upright sprite at first and shrink as they fly ahead of the camera; a flat ground shadow stays on the road below them (61-66 x 7-10 px, rows 204-214) | measured by eye (2-frame sheet), shadow box measured |
| Ground tumble | rider +35 to about +121, bike about +49 to +145 | rider lands sitting, then rolls several times; bike lands, rolls end over end, slides ahead and stops on its side | measured by eye (8-frame sheet, +-8 ticks) |
| Road stops | readout 0 at +78 (frame 6885; 1 km/h at 6884) | road scrolls on, ever slower, then stands still; rivals keep passing | measured. Earlier value +82; the earlier "image stops changing at +77" is not confirmed |
| Lying still | about +145 to +241 | rider lies face down, arms and legs spread, 27 x 13 px at rows 154-166 (x 194-220); bike on its side, 20 x 5 px at rows 131-135 (x 202-221), further ahead | measured, `crash_boxes.py`, frames 6928-7046 |
| Pan back | +241 to +301 (61 ticks) | the view slides sideways to the road centre; the fallen rider and bike leave the view | measured (steady frame-to-frame change, frames 7048-7108; the earlier "1600-2200 px" used an unstated metric and is not confirmed) |
| Restart | +302 (frame 7109) | player sprite appears upright on the road, readout 1 km/h (0 on frame 7108), rides off | measured |

### 3.2 A2: thrown, tree beside the road, 211 km/h (MAME, true 60 fps)

| Phase | Ticks after impact | What happens | Label |
|---|---|---|---|
| Impact | 0 (frame 9693) | rider and bike hit the tree on the grass left of the road | measured |
| Airborne | +1 to about +35 | rider and bike rise together (rider above the bike) and part at about +23; the ground shadow stays on the grass | measured by eye (4-frame sheet, +-4) |
| Tumble | about +35 to +101 | both slide and roll on the grass; the rider's last move is on frame 9794 | measured (change in the rider's area after the road stops). Earlier value +35 to +51 |
| Speed 0 | +75 | | measured |
| Lying still | about +101 to +210 | rider lies flat on the grass beyond the left road edge, bike on its side near him | measured by eye |
| Pan back | +210 to +268 (59 ticks) | view slides sideways from the grass back to the road | measured (frame-to-frame change, frames 9903-9961) |
| Restart | +269 (frame 9962) | upright at the road centre, leaning into the bend at once; readout 1 (0 on frame 9961), then 8 km/h at +275, 32 km/h at +295 | measured |

Timer: 7 at frame 9688, 3 at 9928, 2 at 9961 and 9988 (measured). Score: 6412070 from frame 9688 to 9962,
6412200 at frame 9988 (measured). The crash costs race time, not score.

### 3.3 B1: slide, grass and trees, 292 km/h (port, 30 new images per second: +-2 ticks)

Corrected by the audit (earlier version: impact about frame 45564 at 216 km/h, restart +211). Frames are video
frames of the 59.94 fps file; impact = first frame of the hard speed drop, as in A1 and A2.

| Phase | Ticks after impact | What happens | Label |
|---|---|---|---|
| Before | -13 to 0 | rider on the grass, readout falling 3 km/h per tick (322 at 45540, 292 at 45550) | measured |
| Impact | 0 (frame 45551, +-2) | a tree passes beside the rider; the drop steepens to 5-6 km/h per tick (280 at 45552, 216 at 45564, 183 at 45570, 118 at 45582) | measured |
| Upright, slowing | +1 to about +39 | still upright and leaning while the speed falls | measured by eye (sheets every 2-8 frames) |
| Fall | about +39 to +53 (frames 45590-45604) | a second tree touches the rider; the bike tips onto its side; the shadow at the player's spot is gone from 45604 | measured |
| Slide apart | about +53 to +119 (frame 45670) | bike and rider slide sideways across the grass; the bike slides further and stops ahead and to the left of the rider | measured (last change in the left half, rows 140-204) |
| Speed 0 | +92 (frame 45643, +-1: 2 at 45642, 0 at 45644) | | measured |
| Lying still | about +119 to +162 | rider face down, bike on its side | measured |
| Pan back | +163 to +224 (frames 45714-45775, 62 ticks) | view slides sideways back to the road, 6 px per new image (3 px per tick) | measured (shift by row-band correlation) |
| Restart | +225 (frame 45776) | upright at the road centre; readout 0 on 45775, 2 on 45776; 15, 29, 43 km/h on frames 45786, 45798, 45810 (about 1.2 km/h per tick) | measured |

### 3.4 Differences between crashes

- Thrown crashes last 269-302 ticks, the slide 225 (measured); the scan of all 22 crashes agrees (thrown 3.4-4.5 s,
  slide 2.8-2.9 s of shadow gap).
- Faster impact, longer crash: A1 at 231 km/h took 302 ticks, A2 at 211 km/h took 269 (measured, 2 cases only, so
  the link is not confirmed).
- On the road (A1) the fallen rider stays in view, ahead on the road; off the road (A2, B1) he lies on the grass and
  the camera must pan back sideways (measured by eye).
- No effect sprites (dust, sparks, smoke, fire, flash) were seen in A1, A2 or B1 on 2- to 8-frame sheets; the only
  extra sprite is the ground shadow. No screen shake was seen (measured by eye).

---

## 4. Written sources

- Sega Retro, https://segaretro.org/Super_Hang-On : not readable (the fetch returned an access-denied page).
- Killer List of Videogames, https://www.arcade-museum.com/game_detail.php?game_id=9853 : this link is wrong. Fetched
  again on 2026-12-01, it is the page of a different game ("Stroke & Match Golf"), so the earlier statement that the
  Super Hang-On entry says nothing about crashing is not confirmed.
- No manual text or MAME driver comment about crashes was found in this session. Every crash figure in this note is
  therefore measured from video, not sourced.

---

## 5. Neutral structure for an ORIGINAL crash

Built from the measured shape above, not from the reference art. Ticks are 1/60 s. Sizes are relative to the upright
rider sprite (31 x 71 px); metres use 47.17 px per metre at the player's depth (06-targets.md).

**Thrown crash** (solid roadside object at speed):

| Phase | Ticks | Notes |
|---|---|---|
| 1 Impact | 1 | speed starts to fall |
| 2 Airborne | 34 | rider and bike separate; a flat ground shadow stays on the road under them, about 2.0-2.1 x 0.10-0.14 of the upright sprite (61-66 x 7-10 px as drawn at rows 204-214; earlier "2.0 x 0.13, 61 x 9 px") |
| 3 Ground tumble | 66-85 (rider: A2 66, A1 85), 110 (bike, A1) | rider rolls, bike rolls and slides further |
| 4 Lying still | about 95-110 (A1 96 after the bike stops, A2 109) | rider face down, spread; bike on its side |
| 5 Pan back | 60 (A1 61, A2 59) | view slides sideways to the road centre |
| 6 Respawn | 0 | upright at the road centre, speed 0 (readout shows 1 on the first frame), control at once |
| Total, impact to control | 269-302 (4.5-5.0 s) | measured range of A2, A1 |

Speed while it happens: road keeps scrolling; speed falls about 6-7 km/h per tick at first, about 1.2 km/h per tick
below 30 km/h, reaching 0 in 75-78 ticks (MAME); the camera covers 24-26.5 m (computed). Timer keeps running; score frozen.

**Slide crash** (off-road or glancing contact): still upright while slowing 39, fall 14, slide 66, still 44, pan back 62,
respawn; 225 ticks (3.75 s) in all (measured on the port B1, +-2; one case). Earlier: 28 / 12 / 42 / 78 / 50, about 210
ticks, from an impact frame 13 ticks too late.

**Poses:** rider at least 8 (thrown up, rotating in the air several steps, sitting landing, rolling, lying spread);
bike at least 6 (tilted with rider, flipping several steps, lying on its side). Lower bounds, counted by eye.

**Sizes:** rider lying still measures 27 x 13 px at row 166, which is 65 x 31 px at the player's depth (computed:
scale 0.417 from the road-width law), i.e. **2.1 x 0.44 of the upright sprite**, 1.37 x 0.66 m. Flying sprites start
at about the upright size or larger and shrink as they fly ahead (by eye, not boxed: the background was too busy).

**Distances:** the A1 rider came to rest 4.6 m ahead of the player's usual spot after the camera had moved 26.5 m,
so about 31 m from impact (modelled: readout = real speed; depth from the camera law of 06-targets.md). The A1 bike
lay at row 135, 34.8 m deep by the camera law (computed); the reference draws far sprites larger than true perspective
(06-targets.md section 4), so this depth is not confirmed.

**Time cost:** 269-302 ticks for a thrown crash, about 225 for a slide, plus the time to accelerate again from 0
(0 to 280 km/h takes about 8.5 s, 06-targets.md).

---

## 6. Scripts (all in `reference/measure/`; run with `python3 -I`; frames stay in scratch)

- `crash_native.py VIDEO T N OUTDIR [X0 Y0 AW AH]`: any upload -> native 320 x 224 stack (self-check: bordered
  round trip).
- `crash_boxes.py NATIVE.npy X0 Y0 X1 Y1 FRAME...`: sprite blob boxes by colour (self-check: two rectangles).
- `crash_decel.py`: speed decay, camera distance and rest depths from the readouts above (self-checks inside).
- `crash_diagram.py`: draws `diagrams/crash-timeline.png`.

## 7. Limits and open questions

- Pose counts and flight sizes are by eye, lower bounds; per-frame pose labelling was not done.
- Only 2 crashes at true 60 fps; the port video has 30 images per second.
- Only 1 slide crash (B1) was timed phase by phase; the slide structure in section 5 rests on it alone.
- The port list (20 crashes) was re-checked at the listed times only; the whole 2075 s video was not re-scanned, so
  further crashes may exist.
- What chooses thrown versus slide is not confirmed.
- No crash against a rival and no "light touch" without a fall was found.

---

## Verification

Audit of 2026-12-01. Every figure was re-derived from the videos with the auditor's own scripts (scratch folder
`research/crashaudit/`: own pixel-grid fit, own native resample at 3.2145 px per native px, HUD crops read by eye at
3-4x, colour-mask boxes, shadow-pixel timelines, a fresh 10 fps shadow scan). No frames were stored in the project.

| Figure | Status | How checked |
|---|---|---|
| Video titles and versions (2 MAME, 1 re-release with pillarbox and (c)SEGA mark) | confirmed | titles from yt-dlp metadata; port frame at 700 s viewed |
| MAME videos 1032 x 720, 60 fps, a new image every frame | confirmed | ffprobe; frame-to-frame change never near 0 over frames 6700-6739 |
| Port 1280 x 720, 30 new images per second | confirmed | ffprobe; change alternates with about 0 at frames 45400 and 90000 |
| Port container 60 fps | corrected | earlier value 60; checked: 59.94 (60000/1001, ffprobe) |
| Scale 3.2150 px per native px (x and y), both videos | confirmed | own edge-grid fit: 3.2145 for x and y on both videos (step 0.0005) |
| Port game area x 126-1154, borders at 124-125 and 1154-1155 | confirmed | column means show the dark border columns |
| Port grid offset 0.24 | unconfirmed | own fit gave about -0.4 px; sub-pixel, nothing depends on it |
| Crash count: 2 + 17, "21 crashes" | corrected | earlier value 17 / 21; checked: 20 port crashes listed, all re-found by shadow scan; 22 in all |
| Tf3ifK4JSJo: 0 crashes | confirmed | own full 10 fps shadow scan: gaps only at 0-4.5 s and after 230.8 s |
| A1 impact frame 6807, readouts 238...231 then 223, 216, 209; +5-step table to +77 | confirmed | HUD crops, frames 6800-6884 |
| A1 readout 0 at +82 | corrected | earlier value +82; checked: 1 at 6884, 0 from 6885 (+78) |
| A1 pan back 7048-7108 (61 ticks), restart 7109 (+302, 5.03 s) | confirmed | own frame-change timeline; shadow back on 7109 |
| A1 airborne to about +35; rider tumble to about +121, bike to about +145 | confirmed | 6-frame sheets (rider lands about +36); change in the rest boxes ends at +109-125 (rider), +143 (bike) |
| A2 impact 9693, readouts 218...211 then 204, 197; 0 at +75; 263 -> 218 in 30 ticks before | confirmed | HUD crops, frames 9658-9768 |
| A2 pan back 9903-9961 (59 ticks), restart 9962 (+269, 4.48 s) | confirmed | own timeline; shadow back on 9962 |
| A2 tumble to +51, lying still from +51 | corrected | earlier value +51; checked: rider last moves on frame 9794 (+101) |
| Restart readout "0 km/h" | corrected | 1 km/h on frames 7109 and 9962 (0 the frame before); 2 on 45776 |
| A2 timer 7 -> 2 over 9688-9928 | corrected | TIME 3 at 9928, 2 at 9961 and 9988; score 6412070 to 9962, 6412200 at 9988 confirmed |
| B1 impact about 45564 at 216 km/h, restart +211 | corrected | readout falls 5-6 km/h per tick from 45551 (292 at 45550); restart 45776; total 225 ticks |
| B1 fall +28..+40, slide to +82, pan back +160..+210 | corrected | relative to 45551: fall +39..+53, slide to +119, pan back +163..+224 (62 ticks, by shift tracking) |
| B1 readout 0 at about +80 | corrected | 0 from 45643 +-1, which is +92 from the corrected impact |
| B1 gap start 759.4 s | corrected | 760.8 s (shadow gone from frame 45604) |
| B1 post-restart 15, 29, 43 km/h at 45786, 45798, 45810 | confirmed | HUD crops |
| Shadow-gap lengths thrown 4.0-4.9 s, slide 2.7-3.4 s | corrected | own scan of all 22: thrown 3.4-4.5 s, slide 2.8-2.9 s |
| P17 kind "slide" | corrected | rider in the air above the arrow sign at 1805.2 s: thrown |
| P2 251 km/h, P15 196 km/h | corrected | read 261 at 376.13 s and 188 at 1587.53 s; both readouts were already falling fast |
| P18 151 km/h | confirmed | read 149 at 1896.03 s (+-2) |
| Rider lying still 27 x 13 px, x 194-220, y 154-166 | confirmed | own colour mask (chroma >= 40 or white), frames 6974 and 7040 |
| Bike lying still 20 x 5 px, x 202-221, y 131-135 | confirmed | own colour mask, frame 6974: 20 x 5 (one stray pixel on row 136) |
| Ground shadow 61-62 x 8-9 px, rows 205-214 | corrected | 61-66 x 7-10 px, rows 204-214, depending on threshold (frames 6818, 6822) |
| Scale 0.417, 65 x 31 px, 2.1 x 0.44 of 31 x 71, 1.37 x 0.66 m | confirmed | computed: (166 - 125.9) / (222 - 125.9) = 0.417; 27 / 0.417 = 64.7; 13 / 0.417 = 31.2; / 47.17 |
| Early decay 6.7 (A1) and 5.9 (A2) km/h per tick; about 1.2 below 30 | confirmed | `crash_decel.py` re-run; A1 30 -> 1 over +52..+77 = 1.16 |
| Camera travel 26.5 m (A1), 24.0 m (A2) | confirmed | `crash_decel.py` re-run after setting A1 zero to +78: unchanged |
| A1 rider rest 4.6 m ahead, about 31 m from impact; bike depth 34.8 m | confirmed (modelled / computed) | `crash_decel.py`: 4.61 m + 26.5 m; 317 / (135 - 125.9) = 34.84 m |
| Road "stops changing at +77", pan "1600-2200 px" | unconfirmed | tumbling sprites and rivals keep changing the image; metric unstated |
| Pose counts rider >= 8, bike >= 6 | confirmed as lower bounds | by eye on own 6-frame A1 sheet |
| No dust, sparks, smoke, flash or shake | confirmed by eye | own A1 and A2 sheets |
| Sega Retro unreadable | confirmed | fetched 2026-12-01: Anubis access-denied page |
| arcade-museum page "nothing on crashes" | corrected | the cited game_id=9853 is a different game; claim about the Super Hang-On entry unconfirmed |
| Section 5 totals and phase ticks | corrected | recomputed from the figures above (thrown 269-302, readout 0 in 75-78, slide 39 / 14 / 66 / 44 / 62 = 225) |
| Images under `reference/` | confirmed | 4 PNGs, all self-drawn diagrams (crash-timeline, lean-poses, road-layout, screen-layout); none deleted. `crash-timeline.png` redrawn with the corrected phases |


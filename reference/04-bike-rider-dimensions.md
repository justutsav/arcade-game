# 04 · Bike + rider dimensions (late-1980s racer, for Blender)

Purpose: the numbers needed to model an **original** late-1980s-style racing motorcycle and rider in Blender
(metres), and to place a rear chase camera so the rendered sprite lands at a chosen height on a 224 px tall screen.

Written 2026-11-30. Research only; no game code or game art. Nothing from the reference game is used here.

## How to read this document

Every number carries one label:

| label | meaning |
|---|---|
| **sourced** | a cited document states it; URL and the quoted words are given |
| **computed** | I ran a calculation; the script and inputs are named |
| **modelled** | a design value chosen inside the sourced ranges; assumptions listed |
| **guessed** | not confirmed by any source; marked "guessed, not confirmed" |

Scripts (stdlib Python, both re-runnable):

- `reference/measure/anthro_ansur2.py`: rider body dimensions from the raw ANSUR II male data.
  Run: `python3 -I reference/measure/anthro_ansur2.py <ANSUR_II_MALE_Public.csv>`
- `reference/measure/bike_rider_geometry.py`: tyre diameters, lean tables, hang-off, posture IK, rear-view
  points, chase-camera tables. It has built-in `assert` self-checks. Run: `python3 -I reference/measure/bike_rider_geometry.py`

**Coordinate frame used everywhere below** (Blender-style, metres): origin = rear tyre contact patch on the road,
**+Y forward**, **+Z up**, **+X to the rider's right**. Left/right pairs are written ±X.

---

## 1. The motorcycle: real 1985-1989 machines

### 1.1 Spec table (sourced)

Seven machines: two 500 cc GP works racers, two 500 cc two-stroke GP-replica road bikes, three 750 cc
four-stroke race replicas. Source keys are listed under the table.

| machine (year) | wheelbase | length | width | height | seat ht | ground cl. | dry weight | front tyre | rear tyre | exhaust |
|---|---|---|---|---|---|---|---|---|---|---|
| Honda NSR500 (GP, 1984-) | 1.400 [W1] | — | — | — | — | — | 131 kg [W1] | — | — | 1984: 4 chambers over the engine [H1]; 1985: 4 chambers under the engine [H2] |
| Honda NSR500 (GP, **2001**, out of era) | 1.400 [H3] | 2.010 [H3] | 0.600 [H3] | 1.080 [H3] | — | 0.105 [H3] | "Over 131" [H3] | 17 in [H3] | 17 in [H3] | — |
| Yamaha YZR500 0W98 (GP, 1988) | — | — | — | — | — | — | — | — | — | both pipes under the engine, out on the right [W2][CW88] |
| Suzuki RG500Γ (road, 1985) | 1.425 [S1] | 2.100 [S1] | 0.695 [S1] | 1.185 [S1] | 0.770 [W3][M1] | 0.120 [M1] | 156 kg [S1] | 110/90-16 [S1] | 120/90-17 [S1] | "multi-stage expansion type muffler" [S1] |
| Yamaha RZV500R (road, 1984) | — | 2.085 [Y2] | 0.685 [Y2] | 1.145 [Y2] | — | — | 173 kg ("Weight") [Y2] | — | — | — |
| Suzuki GSX-R750 (road, 1985) | 1.430 [S2] (1.425 [M2]) | 2.110 [S2] | 0.745 [S2] | 1.205 [S2] | 0.755 [M2] | 0.140 [M2] | 179 kg [S2] (176 [M2]) | 110/80-18 [S2] | 140/70-18 [S2] | 4-into-1 stainless [M2] |
| Honda VFR750R RC30 (road, 1987) | 1.410 [W4][U1] | 2.045 [W4][U1] | 0.700 [W4][U1] | 1.100 [W4][U1] | 0.785 [M3] | 0.130 [M3] | 180 kg [W4] / 185 [M3] / 192 [U1] | 120/70-17 [W4][U1] | 170/60-18 [W4][U1] | 4-2-1, left side [U1][W4] |
| Yamaha FZR750R OW01 (road, 1989) | — | 2.100 [Y1] | 0.705 [Y1] | 1.160 [Y1] | — | — | 187 kg ("Weight") [Y1] | 120/70-ZR17 [M4][MS1] | 170/60-ZR17 [M4][MS1] | stainless 4-into-1 [MS1] |

All lengths in metres. "—" = not found in any source I opened.

Quoted evidence (exact words as returned from each page):

- [W1] Wikipedia, Honda NSR500 infobox: wheelbase "1,400 mm (55 in)", "131 kg (289 lb)" dry. The infobox gives no model year;
  the bike raced 1984-2002, so treat it as a family value.
- [H1] Honda RACERS, 1984 NSR500 NV0A: "Where the fuel tank would be on a bike with a regular layout, the NV0A has four exhaust
  chambers." / "The NV0A had the fuel tank placed below the engine to lower the center of gravity" / "the maximum bank angle assumed
  when designing the NV0A was 45 degrees, which was already quite deep." Chamber size [H1b]: "the diameter of the maximum expansion
  part is all φ110 mm."
- [H2] Honda RACERS, 1985 NSR500 NV0B: "we finally settled on a layout with four chambers passing under the engine." / "four chambers
  with a maximum expansion diameter of 100 mm" / "the goal was to secure a bike's lean angle over 60 degrees at the time."
- [H3] Honda 2001 race-machine spec table (NSR500): overall length 2,010, width 600, height 1,080, wheelbase 1,400, road clearance 105,
  weight "Over 131", tyres 17/17 in. **This is a 2001 bike, outside 1985-89.** I use it only as the one official set of GP-bike
  overall dimensions I could find, and label it so.
- [W2] Wikipedia, Yamaha YZR500, 0W98 (1988): "A new exhaust layout of both pipes going under the engine and out the right side
  required an asymmetrical swingarm." [CW88] Cycle World, July 1988, "Yamaha YZR500" (audit 2026-11-30: page title is
  "Yamaha Yzr500"; the series name "Inside the Works Bikes" was not found on the page, so it is dropped): the swingarm
  "makes room for two round, efficient expansion chambers to exit on the right side without compromising cornering clearance."
- [S1] Suzuki Global digital archive, 1985 RG500Γ: "Overall length: 2,100 mm", "Overall width: 695 mm", "Overall height: 1,185 mm",
  "Wheelbase: 1,425 mm", "Weight: 156 kg (Dry)", "Front tire size: 110/90-16 59H", "Rear tire size: 120/90-17 64H".
  (Wikipedia [W3] gives the rear as 130/80-17; I follow the maker.)
- [W3] Wikipedia, Suzuki RG500: seat height "770 mm (30 in)".
- [S2] Suzuki Global digital archive, 1985 GSX-R750: "2,110 mm", "745 mm", "1,205 mm", wheelbase "1,430 mm", "179 kg (Dry)",
  "110/80-18 58H", "140/70-18 66H".
- [Y1] Yamaha Communication Plaza, FZR750R (OW01): "Overall length × width × height: 2,100mm × 705mm × 1,160mm", "Weight: 187kg".
- [Y2] Yamaha Communication Plaza, RZV500R: "Overall length × width × height: 2,085mm × 685mm × 1,145mm", "Weight: 173kg".
- [W4] Wikipedia, Honda VFR750R: wheelbase "1,410 mm", "L: 2,045 mm", "W: 700 mm", "H: 1,100 mm", "180 kg (400 lb)" dry,
  "120/70-17", "170/60-18", "24 degrees / 91 mm" rake/trail, body text "full stainless steel 4-2-1 exhaust system".
- [U1] pages.cs.wisc.edu RC30 spec page (cites "owners manual, 1989"): same L/W/H/wheelbase, dry "192 kg", "3.0x17" front
  and "5.5x18" rear rims, "4/2/1 (left side) exhaust".
- [M1]-[M4] moto-data.net (secondary database): RG500Γ seat "770 mm", ground clearance "120 mm"; GSX-R750F seat "755 mm",
  clearance "140 mm", "4-into-1 Stainless-steel exhaust"; RC30 seat "785 mm", clearance "130 mm", rake "24°";
  OW01 tyres "120/70-ZR17" / "170/60-ZR17", dry "187 kg". Secondary source: use as range-fillers only.
- [MS1] motorcyclespecs.co.za, FZR750RR OW01: tyres "120/70-ZR17" / "170/60-ZR17"; text "stainless steel four-into-one exhaust system".

Era context, sourced:

- **Minimum weight of a 500 GP bike up to 1990: 115 kg** (sourced). Motor Sport: "an increase in minimum weight for the 500s, from 115 kilos
  to 130 kilos", and "42 kilos more than a 1990 500"; nsr-world.com: "In 1991 the FIM increased the minimum weight for the 500 class to 130kg."
  Audit note: neither source says from which year the 115 kg rule applied, nor whether it is a dry weight; earlier text said
  "before 1991", which the sources support only for 1990 itself.
- **Yamaha's GP bike had a 17-inch front wheel from 1983.** Yamaha "YZR500 30 years" exhibition brochure (2003), OW70 (1983): "the first to be
  designed for a 17-inch front wheel."

### 1.2 Ranges a builder can rely on

| item | range (m unless stated) | label | from |
|---|---|---|---|
| wheelbase | 1.400 - 1.430 | sourced | NSR500 [W1]/[H3], RC30, RG500Γ, GSX-R750 |
| overall length | 2.010 - 2.110 | sourced | NSR500 2001 [H3] (low end, out of era) to GSX-R750 |
| overall width | 0.600 (race bike, no mirrors) - 0.745 (road bike) | sourced | [H3] / [S2] |
| overall height (screen top on the race bike; the road-bike sheets do not say whether screen or mirrors set it) | 1.080 - 1.205 | sourced | [H3] / [S2] |
| seat height | 0.755 - 0.785 | sourced | [M2] / [M3] (secondary), 0.770 [W3] |
| ground clearance | 0.105 - 0.140 | sourced | [H3] / [M2] |
| weight | 115 kg (GP minimum weight up to 1990; dry or not is not stated) - 192 kg (RC30 dry per [U1]) | sourced | Motor Sport / [U1] |
| rake | 24° | sourced | RC30 [W4][M3] (one machine only) |

### 1.3 Tyres: outer diameter from the code (computed)

Formula: OD = rim_in × 25.4 mm + 2 × section_width × aspect / 100. Script: `bike_rider_geometry.py`, section "Tyre outer diameters"
(asserted: 120/70-17 = 599.8 mm, 170/60-18 = 661.2 mm).

| tyre code (machine) | section width | rim | OD (m) | section height (m) |
|---|---|---|---|---|
| 110/90-16 (RG500Γ front) | 0.110 | 16 in (0.4064) | 0.6044 | 0.0990 |
| 120/90-17 (RG500Γ rear) | 0.120 | 17 in (0.4318) | 0.6478 | 0.1080 |
| 110/80-18 (GSX-R750 front) | 0.110 | 18 in (0.4572) | 0.6332 | 0.0880 |
| 140/70-18 (GSX-R750 rear) | 0.140 | 18 in | 0.6532 | 0.0980 |
| 120/70-17 (RC30, OW01 front) | 0.120 | 17 in | 0.5998 | 0.0840 |
| 170/60-18 (RC30 rear) | 0.170 | 18 in | 0.6612 | 0.1020 |
| 170/60-17 (OW01 rear) | 0.170 | 17 in | 0.6358 | 0.1020 |

Range of real tyres: front OD 0.600 - 0.633, rear OD 0.636 - 0.661, rear section width 0.120 - 0.170 (computed from the sourced codes).
GP race-slick sizes of 1985-89 were **not found** (open question).

### 1.4 Exhaust layouts of the era (what the rear view shows)

| type | example (sourced) | what a rear chase camera sees |
|---|---|---|
| two-stroke GP, chambers under the engine | NSR500 1985 [H2]; YZR500 0W98 1988, both pipes out on the right [W2][CW88] | the chamber bodies are hidden under the bike; only the thin tail pipes ("stingers") show, low and near the rear tyre (inferred from the layout, not confirmed). Where each tail pipe exits differs by model: check period photos before drawing one |
| two-stroke GP, chambers over the engine | NSR500 1984 [H1] (tank under the engine) | chambers inside the bodywork above the engine; tail-pipe exits not described in the source |
| four-stroke 4-into-1 | GSX-R750 1985 [M2], OW01 [MS1] | one large silencer on one side, a strong left/right asymmetry from behind (inferred; the sources do not say which side) |
| four-stroke 4-2-1 | RC30, left side [U1] | one silencer, left side |

### 1.5 Items no source gave

Fairing width, clip-on span, tail-section width, tank width, footpeg and clip-on coordinates are **not published** in any spec
sheet I opened. Section 5 gives modelled values that stay inside the sourced overall width (0.600 m race bike).

---

## 2. The rider

### 2.1 Body dimensions (computed from a named published data set)

Data set: **ANSUR II**, Gordon et al. 2015 (year as cited by Penn State OpenLab; earlier value 2014; checked: 2015), *2012 Anthropometric Survey of U.S. Army Personnel: Methods and Summary Statistics*,
NATICK/TR-15/007. Public male file (n = 4,082) from Penn State OpenLab. Script: `anthro_ansur2.py`; segment lengths are
differences of landmark heights, computed per subject. Stature mean 1.756 m (re-run 2026-11-30).

| measure (m) | mean | P5 | P50 | P95 |
|---|---|---|---|---|
| stature | 1.756 | 1.648 | 1.755 | 1.870 |
| shoulder (acromion) height | 1.441 | 1.339 | 1.439 | 1.546 |
| hip (trochanterion) height | 0.901 | 0.824 | 0.899 | 0.985 |
| knee (lateral femoral epicondyle) height | 0.492 | 0.449 | 0.491 | 0.537 |
| ankle (lateral malleolus) height | 0.073 | 0.064 | 0.073 | 0.083 |
| **thigh** (hip - knee) | 0.409 | 0.364 | 0.408 | 0.458 |
| **shank** (knee - ankle) | 0.419 | 0.379 | 0.418 | 0.460 |
| **trunk** (hip - shoulder) | 0.540 | 0.482 | 0.541 | 0.593 |
| shoulder to crown (stature - acromion ht) | 0.315 | 0.287 | 0.315 | 0.345 |
| ear (tragion) to top of head | 0.131 | 0.121 | 0.131 | 0.141 |
| **upper arm** (acromion - radiale) | 0.335 | 0.307 | 0.335 | 0.365 |
| forearm (radiale - stylion) | 0.268 | 0.244 | 0.267 | 0.295 |
| **elbow to grip centre** | 0.349 | 0.320 | 0.348 | 0.379 |
| hand length | 0.193 | 0.177 | 0.193 | 0.210 |
| foot length | 0.271 | 0.250 | 0.271 | 0.293 |
| sitting height | 0.918 | 0.860 | 0.918 | 0.977 |
| buttock - knee (sitting) | 0.618 | 0.569 | 0.617 | 0.669 |
| shoulder breadth, joints (biacromial) | 0.416 | 0.384 | 0.415 | 0.447 |
| shoulder breadth, widest (bideltoid) | 0.510 | 0.459 | 0.509 | 0.567 |
| hip breadth, sitting | 0.379 | 0.333 | 0.378 | 0.431 |
| chest depth | 0.254 | 0.211 | 0.253 | 0.298 |
| head length | 0.200 | 0.188 | 0.200 | 0.211 |
| head breadth | 0.154 | 0.146 | 0.154 | 0.163 |
| head circumference | 0.574 | 0.548 | 0.574 | 0.601 |
| body mass (kg) | 85.5 | 64.4 | 84.6 | 110.7 |

Caveat: ANSUR II is a 2010-2011 US Army sample (OpenLab: "US Army and Marine Corps Anthropometric Surveys, 2010-2011";
earlier value 2010-2012; checked: 2010-2011), not 1980s racers. Racer stature and mass were not sourced.

### 2.2 Helmet outer dimensions (modelled)

No source with measured outer-shell dimensions was found. Modelled from the head plus sourced wall thicknesses:

- head length 0.200, head breadth 0.154 (ANSUR P50, computed above);
- shell "has a thickness of 3 mm"; EPS liner "varies from 20 mm to 50 mm", top mostly 40-50 mm, sides 20-40 mm
  (Fernandes et al. 2020, *Math. Comput. Appl.* 25(1) 12, sourced; one modern helmet);
- comfort padding about 10 mm (guessed, not confirmed).

| helmet (modelled) | value (m) | how |
|---|---|---|
| outer length (front of chin bar to back) | 0.30 | 0.200 + 2 × ~0.045 wall, chin bar adds a little (modelled) |
| outer width | 0.25 | 0.154 + 2 × (0.030 liner + 0.003 shell + 0.010 pad) = 0.240, rounded up (modelled) |
| outer height (chin to crown) | 0.29 | head chin-to-crown plus ~0.05 on top (modelled) |
| shell + liner above the crown | 0.05 | used for helmet top in the posture script (modelled) |

### 2.3 Tucked race posture (computed by inverse kinematics from modelled contact points)

No study with measured sport-bike or race-bike joint angles was found. The Chalmers 2024 posture study covers naked, scooter and
touring bikes only, and says "super sport (excessive forward lean), were not considered." Its spread is a useful warning:
"variability between volunteers in characteristic joint angles on the same PTW were on average more than twice as large ... (26 ± 11°)".

So the angles below are **computed** by `bike_rider_geometry.py` (function `posture`) from ANSUR P50 segment lengths and these
**modelled** contact points: hip joint 0.09 m above the seat at (±0.09, 0.40, 0.87); ball of foot on the peg at (±0.17, 0.45, 0.38),
ankle 0.12 m behind and 0.10 m above the peg; knee against the tank side at x = ±0.19; grip centre (±0.25, 1.10, 0.85); elbow at
x = ±0.31; neck extended 40° from the trunk line so the face looks forward. Joint angles are 3-D interior angles.

| pose | back angle above horizontal | knee | hip (trunk-thigh) | elbow | helmet top z |
|---|---|---|---|---|---|
| full tuck (straights) | 10° | 58.6° | 45.3° | 35.2° | 1.287 m |
| — | 15° | 58.6° | 50.1° | 41.6° | 1.343 m |
| **riding pose (recommended)** | **20°** | **58.6°** | **54.9°** | **49.1°** | **1.396 m** |
| — | 25° | 58.6° | 59.8° | 57.4° | 1.447 m |
| — | 30° | 58.6° | 64.6° | 66.3° | 1.495 m |

Where the body sits relative to the bike (riding pose, computed; right side, mirror X for the left):

| point | position (x, y, z) m | relative to bike parts |
|---|---|---|
| hip joint | (0.090, 0.400, 0.870) | 0.09 above the seat surface (0.78) |
| knee | (0.190, 0.718, 0.635) | against the tank side, 0.15 below the 0.78 seat line |
| ankle | (0.170, 0.330, 0.480) | heel up, ball of foot on the peg |
| shoulder | (0.207, 0.908, 1.055) | 0.19 behind the grips, 0.21 above them |
| elbow | (0.310, 0.767, 0.769) | below and behind the grip, outside the knee |
| grip | (0.250, 1.100, 0.850) | clip-on |
| ear / head centre | (0.000, 1.001, 1.215) | over the tank, behind the screen |
| helmet top | z = 1.396 | 0.30 above the 1.10 screen-top line |

Confidence: low for the exact angles. They depend on the modelled peg, seat and grip positions, and the planar IK ignores spine
curvature. In a curved spine the hip-to-shoulder distance is shorter than the standing 0.541 m (not quantified). Check one
side-view block-out in Blender against period photos before you lock the pose.

---

## 3. Cornering

### 3.1 Lean angles by era (sourced)

| context | figure | source (quoted) |
|---|---|---|
| 1960s GP | about 45° | Motor Sport, May 2015: "This was the 1960s, when lean angles reached 45 degrees." Box Repsol: classic style, "difficult to go beyond 45º of inclination" |
| 1984 GP bike design | 45° | Honda RACERS NV0A: "the maximum bank angle assumed when designing the NV0A was 45 degrees, which was already quite deep." |
| 1985 GP bike design | over 60° (a design target, not a measured lean) | Honda RACERS NV0B: "the goal was to secure a bike's lean angle over 60 degrees at the time." |
| 2003 on (Bridgestone era) | close to 60°, "unconceivable until then" | Box Repsol: "inclination angles unconceivable until then, close to 60º" |
| modern MotoGP | up to 65° | MotoGP.com: "extreme angles of up to 65˚ from vertical" |
| everyday road riding | 73 % (Würzburg) and about 65 % (Dresden) of the samples stayed at or below 20° | IFZ 2020, Pleß, Will, Neukum: "in 73% of the Würzburg sample and about 65% of the Dresden sample a roll angle of 20 degrees is not exceeded" |
| road riders' self-limit | 20° threshold hypothesis; up to 40° under normal conditions | same paper: Spiegel's 20° threshold; "even beginners may quickly be confident with riding at higher values of roll angle, sometimes even up to 40 degrees under normal conditions" |

So a late-1980s GP bike sat between the 45° design figure of 1984 and the "close to 60°" first reached after 2003. A sourced
measured 1980s GP lean angle was **not found**. Section 3.4 suggests 47° for knee-down (modelled).

### 3.2 Ideal lean table (computed)

lean = atan(v² / (r·g)), g = 9.81 m/s². Thin tyre, rider centred on the bike. The bracket shows the grip needed, μ = v²/(r·g).
Script: `bike_rider_geometry.py`, asserted case 100 km/h at 100 m = 38.2°.

| km/h \\ radius | 20 m | 50 m | 100 m | 200 m | 400 m |
|---|---|---|---|---|---|
| 40 | 32.2° (0.63) | 14.1° (0.25) | 7.2° (0.13) | 3.6° (0.06) | 1.8° (0.03) |
| 60 | 54.8° (1.42) | 29.5° (0.57) | 15.8° (0.28) | 8.1° (0.14) | 4.0° (0.07) |
| 80 | >58° | 45.2° (1.01) | 26.7° (0.50) | 14.1° (0.25) | 7.2° (0.13) |
| 100 | >58° | 57.6° (1.57) | 38.2° (0.79) | 21.5° (0.39) | 11.1° (0.20) |
| 130 | >58° | >58° | 53.0° (1.33) | 33.6° (0.66) | 18.4° (0.33) |
| 160 | >58° | >58° | >58° | 45.2° (1.01) | 26.7° (0.50) |
| 200 | >58° | >58° | >58° | 57.6° (1.57) | 38.2° (0.79) |
| 250 | >58° | >58° | >58° | >58° | 50.9° (1.23) |

### 3.3 Tyre width and hang-off change the bike's roll (computed with modelled inputs)

A wide tyre rolls on its round crown, so the bike must lean **more** than the ideal angle. Shifting the rider's mass inside lets the
bike lean **less**. Model: the bike rolls about the crown centre, which sits t = half the section width above the road, with the
contact point directly below it. Point masses: bike 155 kg with its centre of mass 0.55 m up, rider 75 kg with the centre of mass
0.95 m up (all modelled; centre-of-mass heights guessed, not confirmed). t = 0.085 m (half of a 170 mm rear). Function `lean_bike`,
which is checked against a hand-solved case (39.8° ideal at h = 0.68, t = 0.085 gives 45.0°).

| ideal lean | rider centred | 0.10 m inside | 0.20 m inside | 0.30 m inside |
|---|---|---|---|---|
| 20° | 22.8° | 19.7° | 16.5° | 13.4° |
| 30° | 34.1° | 31.0° | 27.8° | 24.7° |
| 40° | 45.3° | 42.1° | 39.0° | 35.9° |
| 45° | 50.8° | 47.7° | 44.5° | 41.4° |
| 50° | 56.3° | 53.1° | 50.0° | 46.9° |

### 3.4 The hang-off technique of the era

Sourced description (Cycle World, Sept 1981, "Riding fast", Steve Kimball on Superbike racer Ron Pierce):

- "He crouches on it. His weight is supported by his feet, which are carefully positioned on the footpegs."
- "while he slides off to the inside of a corner, his eyes level with the horizon and even his upper body relatively upright because
  his butt has shifted clear off the saddle."
- "This weight shift, when viewed from directly behind Pierce, is extreme." / "Viewed from the side there is little weight shift."
- "Look at pictures of great roadracers and all of them have their heads level with the horizon."

Knee down: Box Repsol says Kenny Roberts brought knee-down riding to the World Championship (1978), and that from 1981 knee plates in
the leathers became common. Motor Sport (May 2015) names Roberts and Saarinen in the 1970s, "using his knees as out-riggers".
Elbow dragging was new and rare in the era: Motor Sport names "1980s French star Jean-Philippe Ruggia" as "the first racer regularly to drag his elbows", a rider "who hunched over the front
of his bike, extending his elbows towards the road".

Modelled hang-off values (no source gives distances): hip shift up to 0.22 m inside, a little more than half of the 0.378 m sitting hip
breadth (ANSUR P50). Inside knee pushed 0.28 m further out and down. Upper body leans only 0.65 × the bike roll, following
"relatively upright". Head kept level ("eyes level with the horizon"), so **do not roll the helmet with the bike**.

### 3.5 What a rear view shows at each stage (computed, modelled pose)

The bike rolls about the rear tyre crown centre (0, 0, 0.085). Left turn, so x < 0 is the inside. Points are road-frame (x, z)
in metres from the contact patch. Script section "Rear view at each lean stage".

| stage | bike roll | hip shift / knee out | helmet centre | inside shoulder | outside shoulder | hip | inside knee | outside knee | tail top | rear tyre top |
|---|---|---|---|---|---|---|---|---|---|---|
| steady | 0° | 0 / 0 | (0.00, 1.25) | (-0.21, 1.06) | (+0.21, 1.06) | (0.00, 0.87) | (-0.19, 0.63) | (+0.19, 0.63) | (0.00, 0.92) | (0.00, 0.64) |
| turn-in | 15° | 0.12 / 0.10 | (-0.40, 1.19) | (-0.56, 0.95) | (-0.15, 1.04) | (-0.32, 0.81) | (-0.41, 0.48) | (-0.07, 0.63) | (-0.22, 0.89) | (-0.14, 0.62) |
| mid | 30° | 0.20 / 0.22 | (-0.70, 1.02) | (-0.83, 0.76) | (-0.44, 0.91) | (-0.57, 0.66) | (-0.56, 0.24) | (-0.28, 0.56) | (-0.42, 0.81) | (-0.28, 0.56) |
| deep | 40° | 0.22 / 0.28 | (-0.84, 0.89) | (-0.94, 0.62) | (-0.57, 0.80) | (-0.67, 0.54) | (-0.61, 0.08) | (-0.38, 0.49) | (-0.54, 0.72) | (-0.35, 0.51) |
| knee-down | 47.1° | 0.22 / 0.28 | (-0.92, 0.79) | (-1.00, 0.51) | (-0.64, 0.72) | (-0.72, 0.46) | (-0.60, 0.00) | (-0.42, 0.44) | (-0.61, 0.65) | (-0.40, 0.46) |

In words (what the camera behind sees):

1. **Steady**: rider centred over the tail. Helmet on the centre line above the tail hump, elbows and knees tucked symmetric, both
   tyres stacked on the centre line.
2. **Turn-in (about 15°)**: the hips are already off the seat to the inside. Behind, this is "extreme" (Cycle World), so the rider's
   mass jumps sideways more than the bike leans. The inside knee opens out. The helmet stays upright.
3. **Mid (about 30°)**: the helmet is about 0.70 m inside the contact patch, further in than the hip (0.57 m). The tail and tyre tilt
   clearly. The outside knee sits on the tank.
4. **Deep (about 40°)**: the inside knee is 0.08 m off the road. The upper body leans about 26°, much less than the bike.
5. **Knee-down (about 47°)**: the slider touches the road at 47.1° bike roll in this modelled pose. This is the deepest frame for a
   1980s look. Deeper lean would put the inside elbow near the road, which was rare in the era (section 3.4).

---

## 4. Chase-camera geometry

### 4.1 Formulas

Screen height S = 224 px (design input for our demo, modelled; frame 320×224). Vertical field of view = vfov. Focal length in pixels: **f = (S / 2) / tan(vfov / 2)**.

**A. Level camera (pitch 0), horizon placed by lens shift.** This suits a sprite racer, because vertical lines stay vertical and the
sprite scales with 1/distance only. The camera sits at height h, d metres behind the rear contact patch. A point at height z, Δy ahead
of the contact patch, lands on screen row

  row(z, Δy) = row_horizon + (h - z) · f / (d + Δy)

**Projected sprite height** from the contact patch (z = 0, Δy = 0) to the helmet top (z_top, Δy_top):

  **px = h·f/d − (h − z_top)·f/(d + Δy_top)**  ; when Δy_top = 0 this is just **px = z_top · f / d**.

Projected width of anything W wide at depth d: **W · f / d**.

**B. Pitched look-at camera** (no lens shift). Camera at (0, −d, h), aimed at a target (y_t, z_t). Pitch p = atan2(h − z_t, d + y_t).
A point's row is S/2 + f · tan(atan2(h − z, d + Δy) − p).

Blender notes (verify once with a test render):

- Set camera **Sensor Fit = Vertical**. Then the field of view you type is the vertical one. With Auto fit and a wide 320×224 frame,
  Blender's angle is the horizontal one (sourced: Blender manual, Cameras, "Auto: Calculates a square sensor size based on the larger
  of the Resolution dimensions"). Horizontal FOV at 320×224: hfov = 2·atan(320/224 · tan(vfov/2)) (computed column below).
- To put the horizon on row r_h (rows counted from the top) with a level camera and **Sensor Fit = Vertical**, use
  **Shift Y = (r_h − 112) / 224**; for row 72 that is −0.179 (computed). Earlier value: "(r_h − 112) / 320"; checked: /224.
  Basis (sourced, Blender source `source/blender/blenkernel/intern/camera.cc`, tag v4.2.0, `BKE_camera_params_compute_viewplane`):
  `viewfac = winx` for horizontal fit, else `viewfac = ycor * winy`, and `dy = shifty * viewfac`, so with vertical fit the shift unit
  is the frame height (224 px); /320 holds only for Auto or Horizontal fit on a 320-wide frame. Sign from the same code: positive
  Shift Y moves the view window up, so the horizon moves down the screen; row 72 needs a negative value. Not yet test-rendered:
  do one test render before relying on it.

### 4.2 Table: pick d, h and vfov for a target sprite height

Object: rear contact patch to the helmet top of the riding pose. z_top = 1.396 m, Δy_top = 1.001 m ahead of the contact patch
(computed in section 2.3). Layout example (modelled, a design choice): level camera, horizon on row 72, rear contact patch on row 208. h then follows from d
(h = (208 − 72)·d/f). Script section "Chase camera, level camera + lens shift" solves each cell by bisection (computed).

| vfov (hfov at 320×224) | 20 % = 44.8 px | 25 % = 56.0 px | 30 % = 67.2 px | 35 % = 78.4 px |
|---|---|---|---|---|
| 20° (28.3°) | d 21.83, h 4.67 | d 17.27, h 3.70 | d 14.22, h 3.05 | d 12.05, h 2.58 |
| 25° (35.1°) | d 17.78, h 4.79 | d 14.03, h 3.78 | d 11.52, h 3.10 | d 9.73, h 2.62 |
| 30° (41.9°) | d 15.06, h 4.90 | d 11.85, h 3.86 | d 9.71, h 3.16 | d 8.18, h 2.66 |
| 40° (54.9°) | d 11.63, h 5.14 | d 9.10, h 4.02 | d 7.42, h 3.28 | d 6.22, h 2.75 |
| 50° (67.3°) | d 9.52, h 5.39 | d 7.42, h 4.20 | d 6.02, h 3.41 | d 5.01, h 2.84 |
| 60° (79.0°) | d 8.08, h 5.67 | d 6.27, h 4.39 | d 5.06, h 3.54 | d 4.19, h 2.94 |

With the camera height fixed at h = 1.2 m and vfov 30° instead: 20 % at d = 12.90, 25 % at d = 10.29, 30 % at d = 8.56,
35 % at d = 7.32 (computed). Hand check of the 30 % cell: f = 112 / tan 15° = 417.99; 1.2·418/8.56 + 0.196·418/9.561 = 58.6 + 8.6 = 67.2 px.

Pitched camera, aimed at (y = 0.6, z = 0.6), vfov 30°: projected height in px and % of 224 (computed).

| h \\ d | 3 m | 4 m | 5 m | 6 m | 8 m |
|---|---|---|---|---|---|
| 1.0 m | 178.4 (79.6 %) | 136.6 (61.0 %) | 110.7 (49.4 %) | 93.0 (41.5 %) | 70.5 (31.5 %) |
| 1.5 m | 185.9 (83.0 %) | 142.7 (63.7 %) | 115.3 (51.5 %) | 96.6 (43.1 %) | 72.8 (32.5 %) |
| 2.0 m | 186.2 (83.1 %) | 145.0 (64.7 %) | 117.9 (52.6 %) | 99.0 (44.2 %) | 74.6 (33.3 %) |
| 2.5 m | 180.6 (80.6 %) | 144.1 (64.3 %) | 118.6 (52.9 %) | 100.1 (44.7 %) | 75.8 (33.8 %) |

For other values, edit the constants at the bottom of `bike_rider_geometry.py` and re-run it. A lower, closer camera shows more of the
bike's back. A higher, further camera with a narrow FOV flattens perspective and looks more like a scaled sprite.

---

## 5. Recommended dimension sheet: our original bike + rider

Frame: origin = rear contact patch, +Y forward, +Z up, +X right. All rows are **modelled**: chosen by me, inside the sourced range
shown, or computed from modelled inputs where the range column says so. ± means a mirrored left/right pair.

| # | item | value | sourced range / basis |
|---|---|---|---|
| 1 | wheelbase (rear to front contact patch) | 1.400 m; front contact at (0, 1.400, 0) | 1.400-1.430 |
| 2 | overall length | 2.050 m (tail end y ≈ -0.35, nose y ≈ 1.70) | 2.010-2.110 |
| 3 | overall width (clip-on bar ends) | 0.600 m | 0.600 (race) - 0.745 (road) |
| 4 | overall height (screen top) | 1.100 m | 1.080-1.205 |
| 5 | seat height (where the rider sits) | 0.780 m at y = 0.40 | 0.755-0.785 |
| 6 | ground clearance | 0.120 m | 0.105-0.140 |
| 7 | rake | 24° | 24° (RC30) |
| 8 | dry weight (for physics/CoM only) | 155 kg | 115 (GP minimum) - 192 |
| 9 | front tyre | 120/70-17: section width 0.120, OD 0.600, axle at (0, 1.400, 0.300) | codes of RC30/OW01; OD computed |
| 10 | rear tyre | 170/60-17: section width 0.170, OD 0.636, axle at (0, 0, 0.318) | code of OW01; OD computed |
| 11 | fairing max width | 0.50 m | no source; must stay under the 0.600 overall width |
| 12 | clip-on grip centres | (±0.25, 1.10, 0.85), span 0.50 m | no source; inside the 0.600 overall width |
| 13 | tail section width / top | 0.30 m wide, top at z = 0.92 | no source |
| 14 | footpegs (ball of foot) | (±0.17, 0.45, 0.38) | no source |
| 15 | exhaust | design choice: two-stroke GP style, chambers under the engine, tail pipes visible low near the rear tyre (NSR500 1985 / YZR500 1988 pattern) | layouts in section 1.4 |
| 16 | **lean pivot** | roll the whole bike + rider about the line through the two tyre **crown centres**: rear (0, 0, 0.085), front (0, 1.400, 0.060). The contact patches stay on the road. For a single-axis sprite rig, pivot at the rear contact patch (0, 0, 0) and add the crown offset | t = half the section width (computed) |
| 17 | rider stature | 1.755 m | ANSUR II P50 (computed) |
| 18 | rider mass (physics only) | 75 kg | ANSUR II P5-P95 64.4-110.7 kg |
| 19 | segment lengths | thigh 0.408, shank 0.418, trunk 0.541, upper arm 0.335, elbow-to-grip 0.348, shoulder breadth 0.415 | ANSUR II P50 (computed) |
| 20 | hip joints | (±0.090, 0.400, 0.870) | computed pose, riding (back 20°) |
| 21 | knees | (±0.190, 0.718, 0.635) | computed pose |
| 22 | ankles | (±0.170, 0.330, 0.480) | computed pose |
| 23 | shoulders | (±0.207, 0.908, 1.055) | computed pose |
| 24 | elbows | (±0.310, 0.767, 0.769) | computed pose |
| 25 | hands | on the grips (±0.25, 1.10, 0.85) | row 12 |
| 26 | head centre (ear) | (0, 1.001, 1.215) | computed pose |
| 27 | helmet | box 0.30 L × 0.25 W × 0.29 H, centre (0, ~1.00, 1.251), top z = 1.396 | section 2.2 (modelled) |
| 28 | joint angles, riding pose | back 20° above horizontal, knee 58.6°, hip 54.9°, elbow 49.1° | computed (section 2.3) |
| 29 | joint angles, full tuck | back 10°, knee 58.6°, hip 45.3°, elbow 35.2°, helmet top 1.287 | computed |
| 30 | lean frames | 0°, 15°, 30°, 40°, 47° (knee-down) bike roll, with hang-off per section 3.5 | 45° (1984) to <60° era bracket |
| 31 | hang-off at full lean | hips 0.22 m inside, inside knee 0.28 m further out, upper body leans 0.65 × the bike roll, helmet not rolled | Cycle World 1981 (qualitative) |
| 32 | chase-camera start point | vfov 30°, level camera, d ≈ 9.7 m, h ≈ 3.2 m, horizon row 72 → sprite about 67 px (30 % of 224) | section 4.2 (computed) |

---

## 6. Open questions

1. GP race-slick sizes (front and rear section width, rim diameter) for 1985-89: not found.
2. Measured 1980s GP lean angles: only design targets (45° in 1984, over 60° in 1985) and era brackets were found.
3. Real fairing width, clip-on span, tail width, and peg and clip-on coordinates of a 1980s race bike: not published. They could be
   measured from period side and rear photos, scaled by the sourced wheelbase.
4. Measured joint angles for a race tuck: none found. The angles here come from IK on modelled contact points.
5. Helmet outer dimensions: modelled from head size plus liner thickness. No measured helmet shell found.
6. Racer stature and mass of the era: not sourced. ANSUR P50 is a stand-in.
7. Blender lens shift for placing the horizon: formula and sign now derived from Blender's source code (section 4.1), but not yet
   confirmed with a test render.
8. Target sprite % of screen: section 4.2 covers 20-35 %. The value for our demo should come from the separate video measurement.

## 7. Sources

| key | source | URL |
|---|---|---|
| S1 | Suzuki Global digital archive: 1985 RG500Γ / RG400Γ | https://www.globalsuzuki.com/motorcycle/smgs/digital-archive/2_bike/ss2_007.php |
| S2 | Suzuki Global digital archive: 1985 GSX-R750 | https://www.globalsuzuki.com/motorcycle/smgs/digital-archive/2_bike/sports_081.php |
| Y1 | Yamaha Communication Plaza: FZR750R (OW01) | https://global.yamaha-motor.com/showroom/cp/collection/fzr750r_ow01/ |
| Y2 | Yamaha Communication Plaza: RZV500R | https://global.yamaha-motor.com/showroom/cp/collection/rzv500r/ |
| Y3 | Yamaha "YZR500 30 years" exhibition brochure (2003) | https://global.yamaha-motor.com/jp/showroom/cp/exhibition/archives/2003_3/pdf/yzr500_brochure-e.pdf |
| H1 | Honda RACERS: 1984 NSR500 NV0A (chambers, 45°) | https://global.honda/en/RACERS/NSR500_02/02.html |
| H1b | Honda RACERS: 1984 NSR500 NV0A (φ110 chambers, CoG) | https://global.honda/en/RACERS/NSR500_02/03.html |
| H2 | Honda RACERS: 1985 NSR500 NV0B (chambers under the engine, 60° target) | https://global.honda/en/RACERS/NSR500_NV0B_02/03.html |
| H3 | Honda 2001 race-machine spec table (NSR500) | https://global.honda/jp/news/2001/e010129d.html |
| W1 | Wikipedia: Honda NSR500 | https://en.wikipedia.org/wiki/Honda_NSR500 |
| W2 | Wikipedia: Yamaha YZR500 | https://en.wikipedia.org/wiki/Yamaha_YZR500 |
| W3 | Wikipedia: Suzuki RG500 | https://en.wikipedia.org/wiki/Suzuki_RG500 |
| W4 | Wikipedia: Honda VFR750R | https://en.wikipedia.org/wiki/Honda_VFR750R |
| U1 | RC30 spec page (owners manual 1989) | https://pages.cs.wisc.edu/~john/vfr/specs/87-vfr750r.html |
| M1 | moto-data: Suzuki RG500 Gamma 1985 | https://moto-data.net/suzuki/rg-500-gamma-1985 |
| M2 | moto-data: Suzuki GSX-R750F 1985 | https://www.moto-data.net/suzuki/gsx-r-750f-1985 |
| M3 | moto-data: Honda VFR750R RC30 1987 | https://moto-data.net/honda/vfr-750r-rc30-1987 |
| M4 | moto-data: Yamaha FZR750RR OW01 1989 | https://moto-data.net/yamaha/fzr-750rr-ow01-1989 |
| MS1 | motorcyclespecs.co.za: FZR750RR OW01 | https://motorcyclespecs.co.za/model/yamaha/yamaha_fzr750r%20OWO1%2089.htm |
| CW88 | Cycle World, July 1988, "Yamaha YZR500" | https://magazine.cycleworld.com/article/1988/7/1/yamaha-yzr500 |
| CW81 | Cycle World, Sept 1981, "Riding fast" (Ron Pierce hang-off) | https://magazine.cycleworld.com/article/1981/9/1/riding-fast |
| MS15 | Motor Sport, May 2015, "Toes, knees, elbows, head" | https://www.motorsportmagazine.com/archive/article/may-2015/42/toes-knees-elbows-head |
| MSW | Motor Sport, "The day MotoGP nearly died" (115 to 130 kg) | https://www.motorsportmagazine.com/articles/motorcycles/motogp/the-day-motogp-nearly-died/ |
| NSRW | nsr-world.com (1991 minimum weight 130 kg) | https://nsr-world.com/?p=5866 |
| BR | Box Repsol, "From foot to elbow: how MotoGP riding has changed" | https://www.boxrepsol.com/en/motogp-en/from-foot-to-elbow-how-motogp-riding-has-changed/ |
| MGP | MotoGP.com, elbow dragging article (up to 65°) | https://www.motogp.com/en/blog-articles/motogp-elbow-dragging-why-do-riders-touch-the-ground-with-their-elbows/753666 |
| IFZ | Pleß, Will, Neukum, IFZ 2020, roll-angle threshold | https://www.ifz.de/IMC/Session8/IMC2020-Session8-IFZ2020_RollAngleThreshold_Pless_Scherer.pdf |
| A2 | ANSUR II public data + report NATICK/TR-15/007 | https://www.openlab.psu.edu/ansur2/ ; https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv ; https://tools.openlab.psu.edu/publicData/ANSURII-TR15-007.pdf |
| FE | Fernandes et al. 2020, helmet FE model (shell 3 mm, EPS 20-50 mm) | https://mdpi.com/2297-8747/25/1/12 |
| CH | Chalmers 2024, rider posture variability (no supersport) | https://research.chalmers.se/publication/541710/file/541710_Fulltext.pdf |
| BL | Blender manual, Cameras (Sensor Fit, Shift) | https://docs.blender.org/manual/en/latest/render/cameras.html |
| BLS | Blender source, camera.cc v4.2.0 (`BKE_camera_params_compute_viewplane`) | https://raw.githubusercontent.com/blender/blender/v4.2.0/source/blender/blenkernel/intern/camera.cc |

## Verification

Audit 2026-11-30 by a second agent. Every cited URL was re-fetched (Jina Reader, or direct curl where rate-limited; PDFs through
`pdftotext`) and each quoted phrase was searched for in the fetched text. Both scripts were re-run: `anthro_ansur2.py` on a fresh
download of the ANSUR II male CSV (same md5 `97c30e4c9b67b57d2af186828b574f53` as the original agent's copy, n = 4,082), and
`bike_rider_geometry.py` (its asserts pass). Key computed figures were also recomputed in a separate stand-alone snippet.
No image files exist under `reference/`, so no reference-game art is in this folder. The document states no fact about the reference game.

| figure | status | how checked |
|---|---|---|
| RG500Γ L 2,100 / W 695 / H 1,185 / WB 1,425 mm, 156 kg dry, 110/90-16, 120/90-17, "multi-stage expansion type muffler" [S1] | confirmed | Suzuki archive page re-fetched; all strings in the RG500Γ spec block |
| GSX-R750 2,110 / 745 / 1,205 / WB 1,430 mm, 179 kg dry, 110/80-18, 140/70-18 [S2] | confirmed | Suzuki archive page re-fetched; first (1985) spec block |
| OW01 2,100 × 705 × 1,160 mm, 187 kg; RZV500R 2,085 × 685 × 1,145 mm, 173 kg [Y1][Y2] | confirmed | Yamaha CP pages re-fetched; page titles give 1989 and 1984 |
| NSR500 WB 1,400 mm, 131 kg dry [W1] | confirmed | Wikipedia infobox: "Wheelbase 1,400 mm (55 in) Weight 131 kg (289 lb) ( dry )"; production 1984-2002 |
| NSR500 2001: L 2,010, W 600, H 1,080, WB 1,400, clearance 105, "Over 131", tyres 17/17 in [H3] | confirmed | Honda 2001 spec table re-fetched; NSR500 column |
| RC30 1,410 / 2,045 / 700 / 1,100 mm, 180 kg dry, 120/70-17, 170/60-18, rake 24°, trail 91 mm, 4-2-1 [W4] | confirmed | Wikipedia infobox and body text re-fetched |
| RC30 192 kg dry, 3.0x17 / 5.5x18 rims, "4/2/1 (left side) exhaust", "owners manual, 1989" [U1] | confirmed | wisc.edu page re-fetched directly |
| moto-data: RG500Γ seat 770 / clearance 120; GSX-R750F seat 755 / clearance 140 / WB 1425 / 176 kg / 4-into-1; RC30 seat 785 / clearance 130 / rake 24° / 185 kg; OW01 120/70-ZR17, 170/60-ZR17, 187 kg [M1-M4] | confirmed | four moto-data pages re-fetched (secondary source, as the doc says) |
| OW01 tyres and "stainless steel four-into-one exhaust system" [MS1]; RG500 seat 770 and rear 130/80-17 [W3] | confirmed | pages re-fetched |
| NV0A 1984: chambers over the engine, tank under it, 45° design bank, φ110 mm chambers [H1][H1b] | confirmed | Honda RACERS pages re-fetched; quotes found verbatim |
| NV0B 1985: chambers under the engine, 100 mm, lean target over 60° [H2] | confirmed | Honda RACERS page re-fetched; quotes found verbatim |
| YZR500 0W98 both pipes under the engine, out on the right [W2][CW88] | confirmed | Wikipedia and Cycle World quotes found verbatim; CW88 series title not found, dropped |
| GP minimum weight 115 kg, 130 kg from 1991 | corrected | quotes found; earlier "before 1991"; checked: sources support 115 kg for 1990, start year and dry/wet not stated |
| OW70 (1983) first designed for a 17-inch front wheel [Y3] | confirmed | brochure PDF re-fetched; found with `pdftotext` (non-layout mode) |
| Tyre ODs 0.6044 / 0.6478 / 0.6332 / 0.6532 / 0.5998 / 0.6612 / 0.6358 m, section heights; ranges 0.600-0.633 front, 0.636-0.661 rear | confirmed | script re-run plus stand-alone recompute of rim × 25.4 + 2 × width × aspect |
| ANSUR II table (all 25 rows: stature 1.756 mean, P50 1.755, segments, head, mass 85.5 / 64.4 / 84.6 / 110.7 kg) | confirmed | `anthro_ansur2.py` re-run on fresh CSV; every value matches |
| ANSUR II report year | corrected | earlier 2014; checked: OpenLab cites "Gordon ... 2015 ... NATICK/TR-15/007" |
| ANSUR II survey years | corrected | earlier 2010-2012; checked: OpenLab "Anthropometric Surveys, 2010-2011" |
| Helmet shell 3 mm, EPS 20-50 mm, top 40-50, sides 20-40 [FE] | confirmed | MDPI page re-fetched; authors Fernandes, Alves de Sousa, Ptak, Wilhelm; Math. Comput. Appl. 25(1) 12, 2020 (page meta) |
| Helmet box 0.30 × 0.25 × 0.29, padding 10 mm | unconfirmed (labelled modelled / guessed in the text) | arithmetic re-checked: 0.154 + 2 × 0.043 = 0.240; no measured source exists |
| Chalmers quotes ("super sport ... were not considered", "26 ± 11°") [CH] | confirmed | PDF re-fetched; found (line break hyphenates "for- ward") |
| Posture: knee 58.6, hip 54.9 / 45.3, elbow 49.1 / 35.2, helmet top 1.396 / 1.287, all joint positions | confirmed (as computed from modelled inputs) | script re-run; values identical; input constants in the script match section 2.3 |
| Lean by era: 45° 1960s [MS15], 45° classic and close to 60° from 2003 [BR], up to 65° [MGP] | confirmed | pages re-fetched (MotoGP.com and nsr-world directly); quotes found |
| IFZ: 73 % / about 65 % at or below 20°; up to 40° [IFZ] | confirmed | PDF re-fetched; quotes found verbatim |
| Ideal lean table (all cells), 100 km/h at 100 m = 38.2° (μ 0.79); ">58°" = μ > 1.6 | confirmed | script re-run; stand-alone atan check 38.19°, atan(1.6) = 58.0° |
| Hang-off table; ideal 40° → 45.3° centred / 39.0° at 0.20 m | confirmed (computed from modelled masses and heights) | script re-run; stand-alone bisection gives 45.26° / 38.98° |
| Rear-view points; knee touches at 47.1° | confirmed (computed, modelled pose) | script re-run; values identical |
| Cycle World 1981 hang-off quotes [CW81]; Roberts 1978, knee plates 1981 [BR]; Ruggia [MS15] | confirmed; Ruggia wording corrected | quotes found; earlier "first to drag his elbows"; source says "first racer regularly to drag his elbows" |
| Chase cam: f = 417.99 at vfov 30; d 9.71 / h 3.16 → 67.2 px; h = 1.2 m: d 12.90 / 10.29 / 8.56 / 7.32; full d/h table; hfov column; pitched table | confirmed | script re-run; stand-alone: 67.19 px at (9.71, 3.16), 67.17 px at d 8.56, hfov 28.3 / 35.1 / 41.9 / 54.9 / 67.3 / 79.0 |
| Blender Shift Y divisor with Sensor Fit Vertical | corrected | earlier /320; checked: /224 from Blender source (vertical fit uses frame height); sign derived from code, not test-rendered |
| Screen 224 px, horizon row 72, contact row 208, pitched aim (0.6, 0.6) | relabelled modelled | design inputs, not sourced; labels added |
| Section 5 sheet values (WB 1.400 … tail 0.30, axle heights 0.300 / 0.318, crown centres 0.085 / 0.060) | confirmed as modelled; derived values recomputed | each sourced value lies in its sourced range; axle = OD/2, crown = width/2 recomputed |
| Fairing 0.50, clip-on span 0.50, tail 0.30, pegs, CoM heights, hip shift 0.22, knee out 0.28, upper body 0.65 × roll | unconfirmed (already labelled modelled / guessed) | no source exists; left as labelled |

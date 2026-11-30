# Tarmac Comet: art direction

Status: v1, 2026-11-30. Colour source of truth: `design/palette.json` (swatches in `design/palette.png`).
Checks: `python3 design/check_palette.py` (schema + contrast), `python3 design/make_palette_png.py` (swatch sheet).

Numbers: sizes in px and metres and all colours are **design specs** (chosen, not measured). **Computed** = a named script made it.
**By eye** = read off the reference video (frames kept only in the session scratchpad). Lean-step count and exact sprite
heights come later from the proportion research; px heights here are targets.

## 1. Title, world, look

**Working title: TARMAC COMET.** (A web search on 2026-11-30 for the exact phrase "Tarmac Comet" found no game with that name.)

**World.** The Comet Cup is an invented open-road series raced once a year on closed public roads. It runs over three
regions of a made-up coastal country, from sea level to the snowline. The roads are ordinary roads, closed off for one day.
Locals line the verges, and sponsor boards are bolted to whatever stands near the road. The riders ride heavy endurance-style
four-strokes in loud team colours. The fantasy is the dawn-to-midnight road trip, flat out: start on a causeway over a turquoise
lagoon in the morning, ride through autumn hills at golden hour, and finish over a frozen pass under an aurora.

**Five adjectives:** sunlit, chunky, saturated, clean-edged, nostalgic.

## 2. Sprite rendering rules

Fixed by the lead: 320x224 internal, shown at 4x nearest-neighbour. Rider and bike are rendered in Blender, then pixelised.
Binary alpha, a 1-px dark outline (`global.outline` #14121c), at most 15 colours + transparent per sprite. Decided here:

**Light direction.** Use one key light for every theme and time of day: high, from the upper left, and slightly in front of
the camera. The rear of the bike and the rider's back therefore face the light. The right flank of every rounded form
(helmet, hump, tail, tyre) falls into shadow. When the bike leans left, more of its lit top shows. When it leans right,
more of the shadow side shows. Keep this asymmetry: it helps the eye read the lean direction. Themes change only the
palette tint, never the light angle. In Blender, use one sun lamp (elevation 55 deg, azimuth 35 deg left of the camera
axis) and a flat world fill at 20 % (spec values; adjust them by eye after the first render).

**Shading bands per material** (computed with the rule below; recompute for any new colour, do not pick by hand):
- Each saturated colour gets 3 bands: shadow = lerp(base, `global.shadow` #2a2438, 0.45), mid = base,
  highlight = lerp(base, #fffbe8, 0.40).
- Light colours (0.2126R + 0.7152G + 0.0722B above 0.7, channels on a 0-1 scale) get: shadow = lerp(base, #2a2438, 0.35), mid = lerp(base, #2a2438, 0.12),
  highlight = base.
- Dark materials (tyre, boots, seat, visor) get 2 bands only: `player.tyre` #1a1820 as base and `player.boots` #24202e as the lifted edge.
- Computed values for the player (Python one-off with the rule above, run on palette.json 2026-11-30):
  - teal #12a6b8: shadow #1d6c7e / mid #12a6b8 / highlight #71c8cb
  - white #f6f2e6: shadow #afaaa9 / mid #ded9d1 / highlight #f6f2e6
  - orange #ff6a1a: shadow #9f4a28 / mid #ff6a1a / highlight #ffa46c

Band thresholds in Blender: use a toon (Shader-to-RGB + colour ramp, constant interpolation) at 0.33 / 0.66 of the light
term. The pixeliser then snaps each pixel to the nearest band colour of that material's ID.

**No dithering on sprites.** Dither patterns crawl when sprites scale every frame, and they break the 1-px outline.
Flat bands only. Skies also use hard horizontal bands, not dither (see section 7).

**Colour budget (player, 15 of 15):**

| Slot | Colours | Covers |
|---|---|---|
| Outline | 1 | #14121c everywhere, also the plate number |
| Teal ramp | 3 | suit and bike bodywork (shared on purpose) |
| White ramp | 3 | suit chevron, helmet, hump, bike tail panels; its grey shadow #afaaa9 also draws the swingarm and chain guard (metal) |
| Orange ramp | 3 | helmet band, gloves, bike accent |
| Dark | 2 | #1a1820 and #24202e: tyre, boots, seat, visor |
| Exhaust | 1 | #c9a86a titanium silencer |
| Tail light | 1 | #ff2a3c |
| Plate | 1 | #ffd43a |

That makes 15. Rivals use the same slot plan with their own colours. Sharing a ramp between suit and bike is the main trick
that keeps every rival inside the budget.

**Helmet and tank highlights at 30-70 px tall:**
- 60-70 px: helmet highlight is a 2x1 px block, upper left of the dome, one band lighter than the mid. Hump highlight is
  a 3-px horizontal line. Tank highlight is hidden by the rider from the rear, so it is not drawn.
- 40-59 px: helmet highlight is one pixel. The hump highlight goes.
- 30-39 px: no highlights. Every material drops to mid + shadow, and the helmet becomes a flat 2-colour dome
  (primary + the stripe).
- Below 30 px (rivals far away): mid colours only, plus the outline. The silhouette and the colour mass do all the work.
  Bake these as separate LOD sprite sets; do not let the scaler invent them.

## 3. Player bike: Comet RS-7

**Type and era.** An invented 1988-season 750 cc four-stroke endurance racer. It is heavier and wider at the back than a
two-stroke GP bike, and it carries lights because endurance races run into the night. That gives us a tail light, which
reads well, as an honest part of the design.

**Rear silhouette at about 60 px tall** (widths are spec targets at 60 px; scale them in proportion):

| Feature | Spec |
|---|---|
| Tail unit | Wide, flat-topped "shelf" tail, as wide as the rider's hips (about 16 px). Its top edge is straight, with a 1-px upward kick at each outer corner, so the tail reads as a short flat bar with two horns. |
| Number plate | Yellow (#ffd43a) rectangle with 1-px rounded corners on the rear face of the tail, about 10x6 px. It carries "27" in the HUD font, drawn in the outline colour. |
| Tail light | A horizontal red bar right under the plate, 8x1 px, with a 2-px brighter centre when braking (section 5). |
| Exhaust | One big oval silencer on the **right** side, angled up 20 deg, titanium #c9a86a. Its end cap shows as a dark oval of 3x2 px. Nothing on the left side. |
| Rear tyre | Wide slick, about 9 px wide and 12 px tall in the rear view, dark ramp. One lifted edge line on the lit (left) side. |
| Mirrors | None (race bike). |
| Fairing | Wide fairing shoulders show 2-3 px either side of the rider's knees when upright. The teal-tinted bubble screen is hidden when upright. In the tuck it shows as a thin arc each side of the helmet. |
| Swingarm | A grey (white-ramp shadow #afaaa9) diagonal at each side of the tyre, 1 px. It helps read roll. |

**Livery by part:**

| Part | Colour |
|---|---|
| Fairing and tail upper | teal #12a6b8 |
| Tail rear panel, fairing lower | white #f6f2e6 |
| Pinstripe along the tail edge, belly pan | orange #ff6a1a |
| Seat pad, tyre | #1a1820 |
| Swingarm, chain guard | sprite: grey #afaaa9 (white-ramp shadow); 3-D: metal #9aa4b0 |
| Silencer | #c9a86a |
| Tail light | #ff2a3c |
| Plate | #ffd43a with #14121c number |

**Race number:** 27.

**Decals (plain shapes only, no lettering on the sprite):**
- The "comet": a white disc with three trailing tapered bars, on each fairing flank. From the rear only the bar tips show,
  as 1-px white ticks.
- One sponsor block per side: a plain white rectangle with an orange underline. It stands for "KESTREL LUBRICANTS"
  (invented). The name is written only on the 3-D texture and on billboards, never on the small sprite.

**3-D modelling notes per part:**
- Tail: model the flat shelf and its horns as real geometry with a 2 mm bevel. Do not use a texture for them: the horns
  must cut the silhouette.
- Plate: a separate flat mesh 5 mm proud of the tail, emissive 0, its own material ID.
- Tail light: a separate mesh with its own material ID, so the pixeliser can swap it for the brake frame.
- Silencer: oval section, 12 segments. A dark end-cap disc as a separate material.
- Tyre: a real profile with a flat crown, not a torus. The flat crown is what makes the tyre look wide at 9 px.
- Fairing and screen: the screen is a separate mesh in a solid tinted material (no transparency: the pixeliser needs binary
  alpha). Use teal shadow #1d6c7e as its colour.
- Keep every material flat colour plus the toon ramp. No texture noise; it turns into pixel noise.

## 4. Player rider: Juno Vale

**Suit:**
- Teal one-piece.
- A large white downward chevron ("V") spans the back from the shoulder blades to the waist. The point sits at the belt line.
- White shoulder caps. Teal arms with a white band at the elbow.
- Teal legs with white knee sliders.
- No small patterns: anything under 3 px at 60 px is dropped.

**Helmet:**
- White dome.
- One broad orange band runs front to back over the crown. From behind it is a vertical orange stripe, 3 px wide at 60 px,
  dead centre.
- A teal ring at the helmet base, above the collar.
- Dark visor, seen from behind only as a sliver at the sides when the head turns into a lean.
- This "white helmet + orange centre stripe + teal collar ring" reads as the player at any size from 30 px up.

**Gloves:** orange #ff6a1a. They show as two orange dots at the bar ends in the rear view, a strong cue.

**Boots:** dark #24202e with a white toe slider (1 px), visible on the inside foot in deep leans.

**Back hump:** yes. A compact white aero hump between the shoulders, with the orange stripe continuing down from the
helmet. Helmet stripe and hump stripe together form one vertical orange line down the rider's centre. This line is the
roll axis the eye tracks during leans.

**Body language:**
- Steady: square, symmetric and calm. Elbows tucked, head level, the orange centre line exactly vertical.
- Leaning: committed. The hips move off the seat to the inside, the inside knee goes out, and the head moves inside
  of the bike's centre line. The rider never looks stiff or bolted onto the bike.

## 5. Player pose list

Every pose is a rear chase view. The silhouette notes say what must read when the pose is shown alone, as a solid fill.

| Pose | What changes | Silhouette must say |
|---|---|---|
| Steady, upright | Bike vertical. Rider sits up, head clear above the hump, fairing shoulders visible beside the knees. | "Cruising, in control." A symmetric T: wide tail at the bottom, narrow torso, round head. |
| Steady, tucked | Same bike. Torso flat, helmet drops into the hump, screen arcs appear each side of the helmet. The sprite is about 10 % shorter. | "Flat out." A low dome with no neck; height loss is the main cue. |
| Lean steps L and R (count TBD by research) | Per step, in order: (1) bike roll grows by an even angle step. (2) Hips shift one step to the inside, off the seat. (3) The inside knee opens out, first as a bump and later as a horizontal leg with the slider near the road. (4) Head and shoulders move inside of the bike's centre line and stay nearer to level than the bike. The head tilts at about half the bike's roll angle. (5) The outside leg tucks in tight to the tank. The tyre contact patch stays at the same screen spot; everything rolls around it. | Direction and depth of the lean at a glance. The orange centre line is the needle, and its angle reads as the lean amount. The last step must show the knee touching the road line. |
| Braking | Upright or light lean only. Rider sits up, elbows straight, and the head comes up by 1-2 px. Tail light at full red with the 2-px bright centre. The rear of the bike rises by 1 px (weight forward). | "Slowing." A taller sprite plus a bright red dot. |
| Acceleration / boost cue | Tucked pose. Add a 2-frame heat shimmer: alternate 1-px pale lines off the silencer, and the tail light off. Drawn as a separate small overlay sprite, so it stays inside the colour budget. | "Pulling away." Tucked shape plus the flicker at the right-hand exhaust. |
| Wobble (off-road or hit) | Alternate the two smallest lean frames each side, 2 frames each. Elbows splayed: add 1 px out at each glove. The head turns: the visor sliver shows. | "Losing it." A shaky, wider sprite. |
| Crash cue | Three key frames: (1) the bike snaps to the deepest lean frame with the rider lifted 3 px off the seat. (2) The rider separates as his own tumbling sprite: a curled ball, helmet first. (3) The bike slides on its side as a flat long shape with a spark overlay at the road. Rider and bike stay apart until the respawn. | "Down." The silhouette breaks into two pieces. No other pose splits the sprite, so this cannot be confused with anything. |

## 6. Rival roster

Six rivals. They share the player's pose set and model; only colours and one cheap geometry change differ. The geometry
change is chosen so the same rig works for all: swap a tail mesh, a silencer mesh or a screen mesh.

| ID | Name, number | Style | Suit (primary / secondary) | Helmet (primary / stripe) | Bike (primary / secondary / accent) | Silhouette difference |
|---|---|---|---|---|---|---|
| r1 | Vex Moreau, 8 | aggressive | red #d8242e / black #1c1a24 | red #d8242e / white #f6f2e6 | #d8242e / #1c1a24 / #f6f2e6 | Twin high exhausts, one on each side: two pale stubs above the tyre. |
| r2 | Ilse Brandt, 14 | steady | yellow #f2c41a / navy #1e2a62 | yellow #f2c41a / navy #1e2a62 | #f2c41a / #1e2a62 / #f6f2e6 | Tall square touring-race screen that shows above the helmet line. A navy shoulder yoke splits the yellow suit. |
| r3 | Dario Kett, 3 | weaver | green #5cc22a / black #1c1a24 | green #5cc22a / black #1c1a24 | #1c1a24 / #5cc22a / #5cc22a | Single fat exhaust on the LEFT (the player's is on the right). One vertical black helmet stripe. |
| r4 | Suki Arden, 61 | aggressive | pink #d83c9e / white #f6f2e6 | pink #d83c9e / white #f6f2e6 | white #f6f2e6 / #d83c9e / #3a2a5a | Short stubby tail with no horns. The rider sits lower and further back. White bike under a pink rider. |
| r5 | Tomas Hale, 45 | steady | blue #2c54d8 / silver #c8d0dc | blue #2c54d8 / silver #c8d0dc | #2c54d8 / #c8d0dc / #f2c41a | Wide flat seat hump. Twin round tail lights (two red dots instead of one bar). |
| r6 | Orrin Sable, 9 | weaver | purple #6a2aa8 / orange #ff8418 | orange #ff8418 / purple #6a2aa8 | #6a2aa8 / #ff8418 / #f6f2e6 | Upswept tall tail with a fin-shaped number board. An orange helmet on a purple rider and bike. |

Riding styles (behaviour notes for the game, art impact only):
- aggressive: holds the racing line and passes close. Uses the deeper lean frames more often.
- steady: keeps one lane and changes lanes rarely. Mostly upright and tucked frames.
- weaver: drifts left and right on straights. Uses the first one or two lean frames constantly, so it shimmers in the
  distance, which helps spot it.

**Tell-apart check at 16-24 px.** Run with `python3 design/check_palette.py` on 2026-11-30 (computed).
- Metrics: "redmean" weighted RGB distance and the WCAG luminance ratio.
- A pair counts as blending when redmean < 120 **and** lum ratio < 1.5. This threshold is a design choice, not a standard.
- The script also compares a "whole sprite mix". At 16-24 px a sprite reads as roughly one average colour. The mix is a
  weighted average with modelled weights: suit 30, suit secondary 10, helmet 12, bike 25, bike secondary 8.
  Those weights are assumptions, not measured.

Results: 180 pairs checked, 0 flagged as blending. Weakest pairs:

| Group | Weakest pair | redmean | lum ratio |
|---|---|---|---|
| player over road | suit #12a6b8 vs coral-causeway road_dark #929088 | 214.7 | 1.09 |
| rival vs player | whole-sprite mix, player #62c1c8 vs Tomas Hale #4d6ed9 | 171.3 | 2.19 |
| rival vs rival | helmet, Ilse Brandt #f2c41a vs Orrin Sable #ff8418 | 130.0 | 1.48 |
| rival vs rival | whole-sprite mix, Vex Moreau #b0222c vs Orrin Sable #9f4a75 | 140.2 | 1.19 |
| rival over road | Orrin Sable suit #6a2aa8 vs aurora-pass road_dark #4a505e | 150.6 | 1.04 |

Fixes made during the check (the first-draft colours were flagged):
- Tomas Hale's helmet was silver, which blended with the player's white helmet (redmean 104.5, ratio 1.39). It is now blue.
- Ilse Brandt's helmet was navy, which blended with Dario Kett's black helmet (redmean 110.1, ratio 1.28). It is now yellow.
- Orrin Sable went through four versions:
  - violet/gold: too close to Suki Arden at sprite-mix level (redmean 110.4);
  - orange rider on a dark bike: sprite mix blended with Vex Moreau (113.3), and the bike with Dario Kett's black bike (43.2);
  - orange rider on a white bike: sprite mix blended with Ilse Brandt (89.6);
  - purple/orange: the current version; gold was dropped because a gold helmet blended with Ilse's yellow one (42.8).
- Dario Kett's helmet went from black to green, so it does not vanish into the night road.

Watch items:
- The player's teal and the coral-causeway road have nearly the same brightness (ratio 1.09). Hue alone separates them
  there; the 1-px outline and the white chevron must stay.
- Orrin Sable's purple suit has the same brightness as the aurora-pass road (ratio 1.04). The orange helmet carries him at
  night. Never darken that helmet.

## 7. World: three course themes

All themes: road, rumble, ground and lane alternate light and dark bands to sell speed; the rumble uses a theme colour. The sky is
2-3 stops drawn as 8-12 hard horizontal bands (linear interpolation, no smooth gradient, no dither). Fog blends road and
objects toward the fog colour over the last 25 % of draw distance (spec).

### 7.1 Coral Causeway: early morning, about 08:00, clear

- Sky stops: #2f86d6 (top), #7ccbe8, #e4f4ec (horizon).
- Far layer: distant green volcanic islets on a pale horizon line, with flat-bottomed cumulus. Colours #5c9aa8, #a6d2d8, #f2f2ea.
- Near layer: the lagoon edge, with a long low sea wall, fishing huts on stilts and leaning palms. Colours #1e9a96, #2c6a48, #e6d8ac.
- The ground is the lagoon itself: shallow turquoise water either side of the causeway.

| | light band | dark band |
|---|---|---|
| Road (sun-bleached concrete) | #a2a098 | #929088 |
| Rumble | #f6f2e6 | #2f86d6 |
| Ground (shallow water) | #3cbcbc | #2fa8b0 |

- Lane line: #f6f2e6. Fog: #cfe8ee. Theme accent: coral #ff7a5c.

| Object | Size w x h (m) | Side | Placement |
|---|---|---|---|
| Leaning coconut palm on a sand islet | 4.0 x 9.0 | both | clusters of 2-3, every 60-120 m, alternate sides |
| Causeway beacon bollard (white post, coral glass cap) | 0.5 x 1.3 | both | unbroken rows every 20 m, 2 m off the rumble |
| Red-and-white striped navigation buoy | 1.2 x 2.5 | both | single, every 150 m, 12 m offset |
| Fishing hut on stilts | 6.0 x 5.0 | left | single, every 300-400 m, 20 m offset |
| Corner chevron board (white arrows on coral) | 2.0 x 1.5 | both | rows of 5 every 8 m on the outside of each corner |
| Billboard on pilings: KESTREL LUBRICANTS (invented) | 8.0 x 5.0 | right | every 500 m; doubled before checkpoints |
| White lighthouse with coral band | 4.0 x 18.0 | left | once per course, 25 m offset, before checkpoint 2 |
| Pennant pole, accent-colour flag | 1.0 x 6.0 | both | rows of 6 every 10 m, for 60 m after start and each checkpoint |

### 7.2 Maple Ridge: late-afternoon golden hour, about 17:30

- Sky stops: #4a64b0 (top), #e4a468, #f8d890 (horizon).
- Far layer: layered blue-grey mountain ridges fading into haze. Colours #5e6c9c, #8a88b0, #b4a2b8.
- Near layer: rolling hills of red and orange maple forest, with timber barns and a stone wall. Colours #c23c28, #e8802a, #5e3424.

| | light band | dark band |
|---|---|---|
| Road (warm asphalt) | #6e6a66 | #625e5a |
| Rumble | #f4e8c8 | #7a3a8c |
| Ground (late-summer grass) | #9aa83a | #8a9830 |

- Lane line: #f4e8c8. Fog: #e8b888. Theme accent: maple red #e04a2a.

| Object | Size w x h (m) | Side | Placement |
|---|---|---|---|
| Red maple tree | 7.0 x 10.0 | both | clusters of 2-4 every 50-90 m, 8-20 m offset |
| Pair of white birch trunks, yellow crowns | 3.0 x 9.0 | both | single pairs between maple clusters |
| Dry stone wall segment | 5.0 x 1.2 | both | continuous runs of 10-20 along straights, 6 m offset |
| Timber barn with dark roof | 12.0 x 9.0 | left | single, every 700 m, 30 m offset |
| Round hay bale | 1.6 x 1.4 | right | groups of 3-5 in fields, every 200 m |
| Wooden corner arrow sign | 2.0 x 1.6 | both | rows of 4 every 8 m on the outside of each corner |
| Billboard: NOVABRAKE (invented) | 8.0 x 5.0 | right | every 500 m; doubled before checkpoints |
| Wooden water tower on legs | 5.0 x 15.0 | left | once per course, 25 m offset, near the midpoint |

### 7.3 Aurora Pass: clear night, aurora overhead

- Sky stops: #07091c (top), #1b2a55, #2e6b62 (aurora glow at the horizon).
- Far layer: snow-capped peaks in a pale blue silhouette, with green and violet aurora ribbons above them. Colours #c6d2e8, #7a8ab0, #5ae0a0, #9a5ad8.
- Near layer: a dark pine ridge with a few lit chalet windows and a ski-lift line crossing it. Colours #10202a, #1e3a3a, #ffd27a.

| | light band | dark band |
|---|---|---|
| Road (cold asphalt) | #545a68 | #4a505e |
| Rumble | #e8f0ff | #5ae0a0 |
| Ground (snow) | #dfe6f0 | #cad4e4 |

- Lane line: #e8f0ff. Fog: #1b2a55, a night fog that darkens the distance. Theme accent: aurora green #5ae0a0. The bright snow ground against the darker road gives a strong road shape at night with no headlight effect.

| Object | Size w x h (m) | Side | Placement |
|---|---|---|---|
| Orange-and-black snow marker pole | 0.3 x 2.5 | both | every 25 m, both edges, unbroken (they draw the road in the dark) |
| Snow-laden pine | 5.0 x 12.0 | both | dense clusters of 3-6 every 80 m, 10-25 m offset |
| Timber chalet with lit windows | 10.0 x 8.0 | right | single, every 600 m, 22 m offset |
| Ski-lift pylon (steel lattice, cross arm) | 3.0 x 14.0 | left | every 90 m in one 600 m stretch per course |
| Plowed snow bank | 6.0 x 1.6 | both | runs of 8-12 on the outside of corners |
| Iron lantern post, warm light | 0.8 x 4.5 | both | every 60 m, village sections only |
| Frosted sign: ARCWIRE SPARK PLUGS (invented) | 7.0 x 4.0 | left | every 500 m; doubled before checkpoints |
| Ice-block tunnel arch over the road | 14.0 x 7.0 | both | once per course: a 120 m tunnel of arches every 12 m |

### 7.4 Shared start / finish / checkpoint gantry

**Structure:**
- Two square lattice towers, 2.0 m wide x 9.0 m tall each, standing 2 m outside each rumble strip.
- A box-truss beam spans between them, 2.5 m deep, with its underside at 6.5 m.
- Truss in off-white #f6f2e6, with the outline colour for the lattice gaps.

**Beam face:**
- A dark panel in `global.shadow` #2a2438, with a band of diagonal hazard stripes in the **theme accent** and white along
  its lower edge.
- Text in the HUD font, scaled: START, GATE (checkpoint) or GOAL.
- No chequered flag pattern anywhere: the hazard stripe is our "line" mark.

**Start lights:** five round lamp pods sit on top of the beam. In the countdown they light one by one in the theme accent,
and all five turn white on "go".

**Banners:** one invented sponsor banner hangs from each tower (KESTREL, ARCWIRE or NOVABRAKE, matching the theme's billboard).

## 8. Course map style

The route maps appear on the course-select and between-stage screens. They are drawn top-down at 320x224.

- **Panel:** HUD panel #1e1a2c with a 1-px theme-accent border, inset 8 px.
- **Route line:** 3 px wide in white #f6f2e6, with a 1-px #14121c outline each side, so the line is 5 px overall.
  Corners use 45 deg steps only; no anti-aliasing.
- **Terrain hint:** two flat fills only, the theme's ground_dark and the fog colour, used for water, snow or fields
  under the line. No relief shading.
- **Markers:**
  - Start: a hazard-striped bar (theme accent + white) across the line, 7 px long, labelled S.
  - Checkpoints: hollow white diamonds, 7x7 px, numbered 1, 2, 3 in the HUD font beside them.
  - Goal: a solid theme-accent diamond with a white centre.
  - Hairpins: a small arrowhead in the accent colour on the outside.
- **Progress:** the player is an orange #ff6a1a dot (3x3 px) moving along the line. Already-ridden line turns teal #12a6b8.
- **Legend:** one row in the bottom-left corner: the start, checkpoint and goal glyphs with the words START, GATE and GOAL.
  The course name and length go top-left, with the length in kilometres from the track data.
- **Unique mark:** every map shows a compass needle in the top-right corner (N up). It reads as a road atlas, not as an
  arcade map.

## 9. HUD

The aim: keep the centre and top of the screen open. The HUD sits in the corners and along the right edge, not in a
band across the top. The coordinates below are internal 320x224 pixels and are spec values.

| Zone | Box (x, y, w, h) | Content |
|---|---|---|
| Timer, top-left | 8, 8, 64, 28 | Hexagon-ended panel in #1e1a2c with a teal #12a6b8 border. The label "T" is small; the seconds are 2x-scaled digits (16x16) in #f6f2e6. Under 10 s the digits switch to warning #ff3a4a and the border blinks. |
| Score, top-right | 232, 8, 80, 18 | Two right-aligned 1x lines: SCORE, and BEST in teal. No panel, text with a 1-px #14121c drop shadow. |
| Course progress, right edge | 304, 40, 8, 136 | A vertical strip: start at the bottom, goal at the top. Checkpoint ticks are white, the player is an orange pip, rivals near the player are 1-px marks in their suit colour. |
| Speed, bottom-left | 8, 186, 88, 30 | 2x digits plus a small "KM/H", over a 12-segment horizontal bar. Segments are teal; the last 3 turn orange above 260 km/h. |
| Messages, centre | 60, 64, 200, 24 | Centred 2x text, for example GATE +25 or COMET BONUS, in the theme accent with a #14121c shadow, shown for 1.5 s. |
| Stage card | full width, y 96 | Shown only at the start of a stage, for 2 s: the theme name and stage number in a dark panel. It is not a permanent HUD item. |

**Own 8x8 bitmap font ("Comet Block"):**
- Uppercase A-Z, digits 0-9 and + - . : / %. Each glyph sits in 7x7 inside the 8x8 cell (1-px gap right and bottom).
- **2-px vertical stems, 1-px horizontals**, for a chunky, condensed look. Outer corners are cut by one pixel at 45 deg,
  except 0, 6, 8 and 9, which are cut only top-left so the digits lean forward. "1" has a flag and no foot; "7" has a cross-bar.
- 1-px drop shadow down-right in `hud.text_shadow` #14121c, no outline. Draw by hand on an 8x8 grid; trace no existing font.

**HUD colours:**

| Use | Colour |
|---|---|
| text | #f6f2e6 |
| text shadow | #14121c |
| accent | teal #12a6b8 |
| warning | #ff3a4a |
| panel | #1e1a2c |

## 10. Distinctness from the reference

Reference facts were read **by eye** from the owner's reference video (https://youtu.be/VtP_3ENHFVY): a contact sheet of
frames every 110 s from 0 s to 1650 s, plus one frame at 330 s. No frame is kept in this project.

| Area | Reference (by eye, video time) | Tarmac Comet |
|---|---|---|
| HUD | 330 s: all items in a band across the top: boxed TOP / TIME / SCORE labels in a row, course and stage lines, centred timer, speed at right, horizontal S-to-G bar | Nothing spans the top: timer panel top-left, vertical progress strip on the right edge, speed bottom-left, small score text top-right |
| Player colours | 330 s: rider and bike white with red and blue | Teal with a white chevron, orange accents, orange centre stripe, yellow plate |
| Bike | (shape not measured here) | Endurance four-stroke: flat horned tail, tail-light bar, yellow plate, single high right-side silencer |
| Course themes | Contact sheet: desert with sand ground, green grassland, city skyline, dark-blue night with city lights; skies mostly flat cyan, orange or purple with a lighter horizon band | Lagoon causeway with water as ground, autumn maple hills, snowy pass under an aurora; banded 3-stop skies |
| Road dressing | 330 s: grey road with white edge dashes; street lamps with a curved arm over the road | Coloured rumble strips per theme (blue, purple, green against white or cream); no arm lamps: the causeway uses low beacon bollards |
| Names, sponsors | Courses named after continents (course label on the HUD, 330 s); a real-world fuel-brand billboard at about 1430 s | Biome course names; invented sponsors only: KESTREL LUBRICANTS, ARCWIRE SPARK PLUGS, NOVABRAKE |
| Rivals | (not catalogued here) | Six named riders, each with one geometry change as well as colours |
| Type, start line | (font not traced or measured) | Hand-drawn 8x8 font with 2-px stems and 45 deg cuts; hazard-striped lattice gantry with five accent start lights, no chequered flag |

## 11. Notes for the 3-D game

| Topic | How it carries over |
|---|---|
| Materials | Toon shader with three bands per material at the same light-term thresholds (0.33 / 0.66). Band colours use the same rule (lerp to #2a2438 and #fffbe8), so 3-D matches the sprites side by side. Inverted-hull outline in #14121c, about 1.5 px at 1080p. |
| Light | Keep the fixed "upper left, in front of camera" key light as an art rule, even with a moving sun. Time of day changes the palette (sky, fog, ambient tint), not where the highlight sits on the rider. |
| Silhouettes | Every rear-view cue (horned shelf tail, plate, tail-light bar, single right silencer, flat tyre crown, orange centre line from helmet to hump) is real geometry or a material ID, so it survives unchanged. Rival swaps (twin exhausts, tall screen, left exhaust, stubby tail, twin round lights, fin tail) become modular parts on one bike rig. |
| Colours | palette.json stays the source of truth. Mid colour = albedo. Roughness 0.4 paint, 0.7 leather, 0.25 helmets and metal (metal #9aa4b0). No texture noise beyond the decal shapes. |
| Distance | The tell-apart check in section 6 holds in 3-D because the colour masses are the same. Same LOD idea: drop highlights first, outline last. |
| World | Far parallax layer becomes a skybox band; near layer becomes low-poly cards or meshes. Roadside objects keep their metre sizes, so placement data carries over. The sky can stay banded (posterised gradient shader). |
| Gantry, HUD | One modular gantry asset with an accent material slot. HUD zones anchor to the same corners and right edge at 16:9. Comet Block exports as a bitmap font at 4x. |

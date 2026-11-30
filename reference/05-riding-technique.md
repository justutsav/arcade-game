# 05 - Riding technique: body position for the lean poses

Researched 2026-12-01. Every claim carries its source URL and a short quote. Number labels:
**measured** (stated by the source), **computed** (command given), **modelled** (assumptions named),
**guessed, not confirmed**.

Sources (short names used below):
- [RED] Reddit r/motogp thread z8s0f7 (2022-11-30), read through Exa web_fetch because reddit.com returns 403 to
  scripts: https://www.reddit.com/r/motogp/comments/z8s0f7/why_do_motogp_racers_lean_the_opposite_way_of/
- [BARGY] Ed Bargy Racing School, "Body Position Basics": https://www.edbargy.net/training-tutorials-1/body-position-basics
- [RITZ] Ken Condon, Riding in the Zone, "Body Position Tips": https://www.ridinginthezone.com/body-position-tips-2/
- [MCN] Motorcycle News, "How to get your knee down": https://www.motorcyclenews.com/advice/riding-tips/how-to-get-your-knee-down-motorbike/
- [OXLEY] Mat Oxley, Motor Sport, "Toes, knees, elbows... head!" (2015): https://www.motorsportmagazine.com/archive/article/may-2015/42/toes-knees-elbows-head/
- [REPSOL] Box Repsol, "From foot to elbow" (2021): https://www.boxrepsol.com/en/motogp-en/from-foot-to-elbow-how-motogp-riding-has-changed/
- [CSS] California Superbike School forum, "Hanging Off Mathematically Quantified" (2012): https://forums.superbikeschool.com/topic/3324-hanging-off-mathematically-quantified/

## 1. Why the body goes to the inside

- The bike must lean so that gravity and the cornering force balance. [CSS]: "Tan[lean angle] = lateral g loading
  on the tire". So tan(lean) = v^2 / (g r): speed and radius set the lean of the combined bike + rider mass.
- Hanging off moves the rider's mass inside, so the *bike* can lean less for the same corner.
  [RITZ]: "the motorcycle does not have to lean as far for a given speed and turn radius."
  [RED] u/e111r: "More rider off the bike = less lean angle on the motorcycle needed to make the corner."
- What that buys: ground clearance and staying off the tyre edge. [BARGY]: "The only thing that Body Position
  accomplishes is a slight reduction in the lean angle of the bike's chassis", which gains clearance and gets
  "the tire up off of its shoulder". [RED] u/hoody13: it lets you "trail brake into corners for longer" and "apply
  the power earlier" because "you're basically trying to keep away from the very edges of the tyre".
- How much: small. [CSS] (rider 25% of total mass, shift 25% of CG height) says "reductions in lean angle on average
  of about 2.5 to 3 degrees" and "increases in corner speed of just over 4%" (measured = stated by source).
  My recompute of the forum's own formula, `python3 -c "import math; print(math.degrees(math.atan(0.0625+math.tan(math.radians(45)))))"`,
  gives 46.7 deg for 45 deg (computed; 30->32.6, 50->51.4, 55->56.1), so 1.1 to 2.6 deg, a bit less than the
  forum's own table (47.5 at 45). Either way: a few degrees, not tens.
- Why the motorbike rider moves and the cyclist hardly does (the thread's main point): mass ratio.
  [RED] u/dsswill: on a GP bike "the rider is the easier object to move, compared to the bike which acts like a gyro
  and weighs probably 3x the rider"; u/OreoGaborio: cyclists do it too, "just not as exaggerated ... because of
  weight ratios". u/Philippe-R: riders hang off "mainly to gain some clearance".
- Counter-steering starts the lean: push the inside bar. [RITZ]: hip shift "positions your arms perfectly to
  countersteer with your inside arm and shoulder pressuring on the inside handlebar". [RED] u/Falzon03: "leaning
  into the turn while turning your bars away from the turn". Body is set *before* turn-in: [RITZ] "be sure to get
  your body in position before you initiate lean (often while braking for the turn)".

## 2. Posture part by part (rider seen from behind, modern style)

| Part | What it does | Source |
|---|---|---|
| Hips / seat | One buttock off the seat on the inside; hips stay square to the bike, crotch 2-4 in (5-10 cm) off the tank | [MCN] "one bum cheek on the seat"; [RITZ] "Keep your hips perpendicular to the motorcycle", "2-4 inches between your crotch and the fuel tank" |
| Hips (why first) | Hips carry the most mass, so they move first and furthest | [BARGY] "moving the midsection (butt & hips) off center will give the biggest weight shift" |
| Torso | Forward and low over the tank, leaning to the inside; not twisted across the tank | [MCN] "upper body should be forward over the tank"; [RITZ] avoid "a 'crossed' body position where the upper body is positioned over the center of the bike"; [MCN] "riding 'twisted' it will never happen" |
| Shoulders | Inside shoulder low and forward; at full lean head and shoulders off the bike | [RITZ] "Keep your inside shoulder low and forward"; [MCN] "head and shoulders should be off the bike" |
| Head | Low, toward the inside hand, outside the screen ("kiss the mirror"); eyes kept as level as possible, looking through the corner | [MCN] "move head towards your inside hand, to the outside of the screen"; [RITZ] "kissing your mirror", "eyes look through the curve"; [BARGY] "keep your eyes as level as possible" |
| Inside arm | Bent and soft, elbow points down toward the road | [MCN] "Keep inside arm 'soft' and point elbow towards the floor"; [MCN] "inner arm bent" |
| Outside arm | Straighter, resting along the top of the tank | [MCN] "Outside arm straight, pushing the bike away from you"; [RITZ] "Rest your outside arm on the top of the tank" |
| Inside leg / knee | Knee out and pointing at the road; knee slider is the touch point | [BARGY] "hips as far off center as needed and knee out"; [MCN] reaching for the ground "isn't necessary if you get your body position correct" |
| Outside leg | Thigh/knee clamped into the tank cut-out, pointing forward | [MCN] "outside thigh gripping the tank and knee pointing forward"; [RITZ] "Rest the inner thigh of your outside leg against the tank" |
| Feet | Inside foot on its toes (ball of foot on peg); outside foot flat on the peg | [MCN] "Toe on inside peg, flat-footed on the outside"; [RITZ] "weight on the balls of your feet", inside foot carries "a little more than half of your weight" |

## 3. Build-up from upright to full lean (pose table for the rigger)

Stage order and what moves at each stage come from [BARGY] (hips first, then "some head and shoulders", then "the
last bit ... head and shoulders") and [RITZ] (basic: upper body only; intermediate: "rocking your hips"; full: butt
on the inside edge). **No source gives joint angles. Every angle below is modelled** (assumptions: bike lean from
[OXLEY]/[REPSOL] ranges; hip shift sized to "one bum cheek" off a ~28 cm wide seat, seat width guessed, not confirmed; head counter-rolled toward level
per [BARGY]). Roll and yaw are relative to the bike; positive = toward the inside of the bend.

| Stage | Bike lean (to ground) | Hip shift off seat centre | Torso roll vs bike | Torso yaw into bend | Head | Inside knee | Outside knee |
|---|---|---|---|---|---|---|---|
| Upright (straight) | 0 deg | 0 cm, centred | 0 deg, tucked | 0 deg | centred behind screen, eyes ahead | on tank | on tank |
| Turn-in (braking, body pre-set) | ~20-30 deg | ~10-12 cm (one cheek off) | ~5-10 deg | ~5 deg | moves to inside mirror, looks at apex | opens ~20-30 deg from tank | clamped in tank cut-out |
| Mid (apex approach) | ~40-45 deg | ~12-15 cm | ~15-20 deg | ~10 deg | beside inside hand, rolled back ~10-15 deg toward level | out ~40-50 deg, pointing at road | clamped, pointing forward |
| Full lean (apex) | ~55-63 deg | ~15-18 cm, hip hanging off | ~25-35 deg | ~10-15 deg (hips stay square) | off the bike, low, rolled back ~20-30 deg toward level | out ~50-60 deg, slider on road | clamped, foot flat on peg |

Hard limits that are sourced: full-lean bike angle "more than 60º" [REPSOL] and "63 degrees of lean" for Marquez
[OXLEY] (measured = stated); 1960s "lean angles reached 45 degrees" [OXLEY]. Hips square (yaw stays small): [RITZ].

## 4. What a camera behind and above sees (modelled from the geometry above; no source)

Assumptions: camera on the bike's centre line, behind and ~20-30 deg above it; sun straight overhead, so every
shadow is the vertical drop of the part onto the road.
- **Upright:** symmetric. Rear tyre, seat hump and rider's back and helmet fill the centre; both elbows and both
  knees just visible at the tank edges. Shadow: a thin dark blob right under the bike.
- **Turn-in:** bike starts to roll; the inside half of the rider's back and the inside knee appear beside the bike;
  the outside side of the fairing turns up toward the camera. Helmet moves inside the screen line. Shadow begins to
  slide to the inside of the tyre track.
- **Mid:** the bike's upper flank (top of tank, outside fairing) faces the camera more; the rider's whole back is
  inside the bike's centre line; inside knee and lower leg stick out low on the inside; the outside leg is hidden
  behind the tank. Shadow: bike + rider shadow clearly inside the tyre contact line, wider than upright.
- **Full lean:** the tilted bike shows its top surface and outside side; the rider is a block hanging off the
  inside, helmet near the inside bar-end, inside elbow and knee nearly on the road. Outside arm lies along the tank.
  The inside half of the bike (inside footpeg, inside fairing side) is hidden under the rider. Shadow: almost all on
  the inside of the tyre, the rider's shadow nearly touching the rider's knee and elbow.

## 5. 1980s style versus today

Knee-down began with Jarno Saarinen and spread when Kenny Roberts brought it to 500cc GPs in 1978 [REPSOL]: "It was
Kenny Roberts who started to introduce this technique in 1978". Purpose-made knee sliders arrived in 1981 [OXLEY].
Yet many riders of the early 1980s still sat with the bike: [RED] u/Philippe-R: "In the 70's or early 80's riders
were much more aligned with their bikes (tires are much much better now)", naming Christian Sarron as one "who kept
his old school form". So an 80s pose = body mostly over the bike, hip shift small, head behind the screen, knee out
but torso near the bike's centre line. Later Doohan dragged "his entire lower leg" (early 1990s) and today riders
"scrape their elbows, with their shoulders often kissing the kerb" [OXLEY]; [RED] u/Disposable_Canadian lists the
same order: "straight up n down, to hanging off a bit, to Knee dragging, to the leg dangle ... and now this current
full body off, and elbow dragging". 1980s peak lean angle: no source found; ~50 deg is guessed, not confirmed.

# 01 · Sprite system of the reference game (Super Hang-On, Sega arcade, 1987)

Research notes for the designer. Everything here is study and measurement of the reference.
No art from the reference game is stored in this project: no sprite rips, screenshots or video frames.
The measurement scripts in `reference/measure/` are ours. The frames they read live only in the
session scratchpad.

Written 2026-11-30. MAME source read from `mamedev/mame` master; the newest commit touching
`segaorun.cpp` and `sega16sp.cpp` was `1ddcb581` (2026-10-09).

## How to read the numbers

Every figure carries one label:

| Label | Meaning |
|---|---|
| **sourced** | A document I opened states it. The URL or file and line are given. |
| **computed** | I ran arithmetic or a script on sourced or measured input. The command is given. |
| **measured** | Read off the owner's reference video (`https://youtu.be/VtP_3ENHFVY`, 1028x720 at 60 fps), box-downscaled to the game's native 320x224. The timestamp and script are given. |
| **by eye** | Measured by looking at an enlarged native-resolution crop. Error is ±1 px unless stated. |
| **modelled** | Inferred from other facts. The assumptions are listed. |
| **guessed** | Not confirmed. |

The video is a clean upscale of the native picture: 1028/320 = 3.2125 and 720/224 = 3.214 (computed).
Box-downscaling to 320x224 gives native pixels back, with slight colour noise from video compression.

---

## 1. Hardware

Super Hang-On runs in MAME as two hardware families:

- The main sets (`shangon`, `shangon1`, `shangon2`, `shangon3`, `shangonle`) run on the Out Run CPU board.
  They use their own video board, which has the System 16B-style sprite chip.
  The Guru board notes say "The CPU board used on Outrun and Super Hang On is identical"
  (`segaorun.cpp`, header notes, line 31; earlier value "line ~29"; checked: 31).
- The "Hang-On conversion" sets (`shangonro`, `shangonho`, `shangonrb`, `shangonrb2`) run on 1985
  Hang-On hardware (`segahang.cpp` lines 2573-2576). They use the older Hang-On sprite chip
  (`SEGA_HANGON_SPRITES`, line 1035).

Sega Retro lists both: "Sega Hang-On hardware" and "Sega OutRun hardware".
Wikipedia's infobox calls the system "Sega Super Scaler".

The table describes the main sitdown/upright set (`shangon`):

| Item | Value | Label and source |
|---|---|---|
| Visible resolution | 320 x 224 | sourced: `segaorun.cpp` L1607 `m_screen->set_raw(25.1748_MHz_XTAL / 4, 400, 0, 320, 262, 0, 224)` |
| Pixel clock | 6.2937 MHz | computed: 25.1748 MHz / 4 |
| Refresh rate | 60.054 Hz | computed: 6.2937 MHz / (400 x 262) |
| Orientation | horizontal (ROT0) | sourced: `segaorun.cpp` L3462 `GAME( 1987, shangon, ... ROT0 ...)` |
| Sprite chip | System 16B-style sprites | sourced: `segaorun.cpp` L1610 `SEGA_SYS16B_SPRITES(config, m_sprites);` inside `shangon()` |
| Sprite pixel depth | 4 bits per pixel (16 values) | sourced: `sega16sp.cpp` L865, final bitmap `----llll  4-bit pixel data` |
| Visible colours per sprite | 14 | computed from `sega16sp.cpp` draw loop: a pixel is drawn only if `pix != 0 && pix != 15`. Value 0 is transparent; value 15 is never drawn and, when it is the last pixel of a 4-pixel word, ends the row (`sega16sp.cpp` "stop if the last pixel in the group was 0xf"). |
| Sprite palettes | 64 (16 entries each = 1,024 sprite colour entries) | sourced: `sega16sp.cpp` L855 `-------- --cccccc  Sprite color palette`; computed 64 x 16 |
| Sprite colour base | entries 0x400-0x7FF of the palette | sourced: `segaorun.cpp` L550 `dest[x] = 0x400 \| (pix & 0x3ff);` |
| Total palette | 4,096 entries, 15-bit RGB (5 bits per channel) | sourced: palette RAM `mapper.map_as_ram(0x00000, 0x02000, ..., "paletteram", ...)` (`segaorun.cpp` L801; 0x2000 bytes / 2 = 4,096, computed); format `sBGR BBBB GGGG RRRR` in `segaic16.cpp` L462 |
| Shadow / hilight | a second copy of every palette entry, darkened or brightened | sourced: `segaorun.cpp` L1524 `set_entries(4096*2)`; `segaic16.cpp` `paletteram_w` ("shadow / hilight toggle bit in palette RAM") |
| Sprite shadow mode | a sprite drawn with colour palette 0x3F darkens the pixels under it | sourced: `segaorun.cpp` L544-546 "if the color is set to maximum, shadow pixels underneath us" |
| Horizontal flip | per sprite, 1 bit | sourced: `sega16sp.cpp` L850 `-------f --------  Horizontal flip` |
| Sprite size | no fixed tile size. Each sprite has a top and bottom scanline (8 bits each) and a row pitch. A row ends after a 4-pixel word whose last pixel is 15 (earlier text: "at the first pixel of value 15"; checked: the code tests only the last pixel of each word). | sourced: `sega16sp.cpp` L844-855; row end at L970 and L991 ("stop if the last pixel in the group was 0xf") |
| Sprite list | 256 entries | computed: sprite RAM `mapper.map_as_ram(0x00000, 0x01000, ..., "sprites", ...)` (`segaorun.cpp` L797) = 4,096 bytes / 16 bytes per entry (`data += 8` words in `sega16sp.cpp`) |
| Sprite graphics ROM | 1 MB = 2,097,152 four-bit pixels | sourced: `segaorun.cpp` L2388 `ROM_REGION16_BE( 0x100000, "sprites", 0 )`; computed 0x100000 x 2 |
| Zoom | separate 5-bit horizontal and vertical shrink, 0 = full size. Shrink only: no enlarging. | sourced: `sega16sp.cpp` L856-857 |
| Zoom method | pixel and row dropping. No filtering or blending. | sourced: `sega16sp.cpp` L937 "if we carry into the high bit, skip an extra row"; L951 and the per-pixel `xacc` test |
| Tile layers | 2 scrolling tilemaps (background, foreground) + 1 fixed text layer; tiles 8x8 at 3 bits per pixel | sourced: `segaorun.cpp` `screen_update_shangon` (L495-557) draws `TILEMAP_BACKGROUND`, `TILEMAP_FOREGROUND`, `TILEMAP_TEXT`; L1480 `GFXDECODE_ENTRY( "gfx1", 0, gfx_8x8x3_planar, 0, 1024 )` |
| Road layer | Out Run road generator: 2 roads, each a 512-pixel-wide, 2-bit row from road ROM, chosen and scrolled per scanline. Also does per-scanline solid colour fill (sky and ground bands). | sourced: `segaic16_road.cpp` L229-270 ("Out Run/X-Board-style road chip"); 512-px, 2-bit rows decoded in `segaic16_road_outrun_decode` L322-347 (`for (int x = 0; x < 512; x++)`, two bit-planes); `segaorun.cpp` L477 `segaic16_road_init(0, ..., ROAD_OUTRUN, 0x7f6, 0x7c0, 0x7c0, 0)` |
| Draw order | road background, tilemaps, road foreground, text, then sprites mixed by priority | sourced: `segaorun.cpp` L495-557 |

### What the zoom range means in practice

I re-ran the zoom arithmetic from `sega16sp.cpp` (`sega_sys16b_sprite_device::draw`):

```
python3 -I reference/measure/sys16b_zoom.py 64
```

| Zoom value | Horizontal scale | Vertical scale |
|---|---|---|
| 0x00 | 1.000 | 1.000 |
| 0x10 | 0.750 | 0.667 |
| 0x1F (max) | 0.516 | 0.508 |

All values computed by that script.

- MAME's comment says "0x10 = half size". The code's arithmetic gives 0.75 horizontally and 0.667 vertically
  at 0x10. I report what the code does and flag the mismatch.
- The smallest a sprite can be drawn is about half its stored size (computed: 0.516 x 0.508).
- A distant rival in the video is about 4 px wide and 6 px tall (measured by eye, t = 17.5 s, ±1 px).
  The full-size rider art is 32 px wide (section 2), and half of 32 is 16 px.
  So the game must store smaller, separately drawn copies of the riders and switch between them by distance.
  **Modelled.** Assumption: the hardware cannot shrink below about 0.51, per the code above. I did not
  inspect the sprite ROM to confirm the size steps. Open question.
- Pixel dropping removes whole columns and rows in a regular pattern. At horizontal 0x10, the kept columns of a
  16-px row are 0,1,2,4,5,6,8,9,10,12,13,14 (computed, same script). Every 4th column vanishes. Thin
  1-px details, such as stripes or outlines, can disappear or double in thickness from one size step to the
  next. Design an original set so it still reads when every 2nd or 4th row and column is dropped.

---

## 2. The player's rider and bike

### Method

`reference/measure/player_bbox.py` decodes the video at 320x224 and takes, for each row, the road colour
(the median of a 128-px box around the bike). Pixels that differ from it by more than 60 (RGB sum) form a
mask. The script keeps the largest connected blob in the box x 96-223, y 104-223 and reports its bounding
box, plus `dx`: the helmet centre (top 10 rows) minus the tyre and shadow centre (bottom 10 rows).

Run: `python3 -I reference/measure/player_bbox.py ref.mp4 20 1720 10`, which gives 17,192 frames at 10 fps.
A second run with `dx` covered 20-832 s (8,121 frames).

### Frames found

| Pose | Native size (w x h) | Box on screen (x, y) | Helmet-over-tyre offset `dx` | Frames seen (10 fps, 20-1740 s) | Label |
|---|---|---|---|---|---|
| Upright (centre) | **32 x 71** | x 152-183, y 151-221 | 0 | 1,711 | measured |
| Lean 1 (slight), L and R | **36 x 69** | x 150-185 | ±4.6 px | 287 | measured |
| Lean 2 (medium), L and R | **45 x 61** (46 x 61 in some frames) | x 145/146-189/190 | ±9.8 px | 555 + 141 | measured |
| Lean 3 (full), L and R | **58 x 53** (59-60 x 53 when sand blends into the edge) | x 139-196, y 169-221 | ±14.4 px | 3,422 (+543 at 59-60 wide) | measured |

Notes on the table:

- The counts are frames in `bbox_all.csv` (17,192 frames) with exactly that box size.
  The `dx` values are medians from `bbox_dx.csv` (8,121 frames, 20-832 s).
- **Lean frames per side: 3** (slight, medium, full). With the shared upright frame, that is **7 player
  riding frames in total** (measured).
- The lean frame is chosen continuously from steering. Over the same transition, frames are held for a
  varying count. Example at 34.3-35.9 s, measured at 60 fps: full-left, then medium-left for 6 frames,
  slight-left for 3 frames, upright for 22 frames, then slight-right for 2 frames.
  Run: `python3 -I reference/measure/player_bbox.py ref.mp4 34.3 1.6 60`.
- The bottom of the sprite is at screen row 221 in 6,111 of the 6,116 frames with one of the five pose boxes
  above (computed from `bbox_all.csv`; the other 5 sit at row 220 or 222; earlier text said "always"). The bike stays anchored to the same
  ground line, and leaning makes the sprite lower and wider.
- Upright to full lean, the box width grows x1.81 and the height shrinks to x0.746 (computed: 58/32 and 53/71).
- The upright sprite fills 10.0% of the screen width and 31.7% of its height (computed: 32/320, 71/224).

### Left and right are hardware mirrors

`reference/measure/mirror_check.py` flips a left-lean frame and compares it with a right-lean frame of the same
size. A same-side pair gives the noise baseline.

| Pair (video seconds) | Mask overlap (IoU) after flipping | Mean RGB difference after flipping | Same-side baseline IoU / RGB difference |
|---|---|---|---|
| Full: 32.7 L vs 22.7 R | 0.993 | 3.0 | 22.7 vs 409.8: 0.915 / 4.4 |
| Medium: 34.7 L vs 23.3 R | 0.960 | 4.2 | 23.3 vs 309.0: 0.883 / 7.9 |
| Slight: 35.4 L vs 26.1 R | 0.980 | 4.7 | 26.1 vs 376.5: 0.885 / 7.2 |

All values measured with `python3 -I reference/measure/mirror_check.py ref.mp4 32.7 22.7 22.7 409.8 34.7 23.3 23.3 309.0 35.4 26.1 26.1 376.5`.

- A flipped left frame matches the right frame as well as two right frames match each other. Colours match
  too, so the livery is mirrored with the art. There is no separate left-side paint.
- This fits the hardware's per-sprite flip bit (section 1).
- The upright frame is **not** symmetric. Against its own mirror image it scores IoU 0.873 and RGB
  difference 17.9 (measured, t = 21.0 s). The art has left/right differences in the stripes and pipes.

### Proportions inside the upright frame

Measured by eye from a colour-class map of the upright frame at t = 21.0 s (rows are native screen rows; ±1 px):

| Band | Rows | Height | Width | What it is |
|---|---|---|---|---|
| Helmet | 150-158 | ~9 | ~12 | white shell, blue and red stripes |
| Shoulders, back, arms | 159-170 | ~12 | 24-28 | white suit with red stripes; red at the outer arms |
| Back, tank and fairing mass | 171-180 | ~10 | 28-32 (earlier value "up to 30"; checked: 32 on rows 176, 177, 180 by the script's mask) | mostly blue, white panel in the middle |
| Seat and tail unit | 178-183 | ~6 | ~14 | white |
| Tail light | 185-188 | 4 | 8 (x 164-171) on rows 186-187, 4 on rows 185 and 188 | dark red block (about RGB 131,14,2) (earlier value rows 184-188, 5 tall; checked: row 184 is near-black 39-45,33-40,31-39) |
| Pipes either side of the tail | 181-189 | ~9 | ~4 each | near-black and grey |
| Boots and legs | 184-198 | ~15 | ~5 each side | red and orange |
| Lower fairing | 189-192 | ~4 | ~16 | blue |
| Rear tyre | 192-221 | ~30 | ~12 | near-black (about RGB 31,31,31) with mid-grey bands |
| Shadow | 206-221 (outer lobes); the same grey shows inside the tyre outline from row 201 | ~16 | 29 overall (x 153-181, rows 211-213) | flat dark grey, RGB 63,63,63 ±3 (earlier value rows 202-221, ~20 tall; checked: the lobes outside the tyre start at row 206) |

Roughly: helmet 13%, rider and tail 35%, tyre and shadow 42% of the 71-row height (computed from the rows above).

### Other states

| State | Found in the reference video? | Notes |
|---|---|---|
| Start line | yes (t = 11-12.5 s, speed 0) | The player uses the normal upright frame. Mean difference of the 32 x 71 box at t = 11.5 s against the racing upright frame at t = 21.0 s is 19.3 (RGB-sum per pixel; 6.4 per channel) (measured in the audit; earlier value 21.4, method not stated, not reproduced); it comes from rivals overlapping behind the player, not from a new pose (checked by eye). |
| Turbo | yes (324 km/h at t ≈ 268-272 s; HUD by eye: "280KM" white at 266 s, "324KM" red at 270 s; sourced, Sega Retro: "maximum speed of 280km/h to go even faster to 324km/h") | The bike art does not change: no flame, and the tail light stays the same colour. Turbo shows on the HUD: the speed digits turn red/orange above 280 (by eye, t = 268-272 s). |
| Braking / brake light | not observed | The tail-light block stayed dark red (about 130,13,1) in all 197 upright frames sampled at 5 fps over 20-320 s (measured, `reference/measure/taillight.py`). Either the light never changes or the player never braked while upright. Unresolved. |
| Crash / tumble, rider running back, remount | not in this video | A scan for the HUD reading "0KM" (2 fps, whole video) found only race starts: 11.0-12.5 s, 254.5-256.5 s, 623.5-625.5 s (measured, scratch script `speed0.py`). The player in this longplay appears never to crash, so I could not count crash frames. Open question. |
| Wobble or slide off-road | not established | Upright boxes 1-4 px taller occur (221 of 1,966 frames with the upright width and x, 11%; computed from `bbox_all.csv`; earlier value "about 10%"), but they line up with other sprites or road marks touching the blob. They are not proven to be a bounce. Open question. |
| Victory / goal | seen in passing (bonus screens with crowds, t ≈ 205-245 s and 575-610 s, by eye from 6-s contact sheets; earlier value "about t = 200 s and 570 s"; checked: those two frames show racing) | Not measured. |

---

## 3. Rival riders

| Finding | Value | Label and source |
|---|---|---|
| Rivals on the start grid | 7, in a V level with and ahead of the player (outer riders nearest the camera, centre rider furthest; earlier text said "behind the player"; checked at t = 11.5 s) | measured by eye, t = 13.3 s (Africa), 257.0 s (Asia), 626.0 s (America) |
| Colourways on the grid | 4: red/yellow (x2, outer), green (x2), blue (x2), navy/white (x1, centre) | by eye, same three timestamps |
| Same art as the player? | Yes in shape: the grid's blue riders show the player's upright silhouette and panel layout in other colours. | by eye, t = 11.5 s; not pixel-tested |
| Angle frames | Riders off to the side are drawn turned (three-quarter rear views), not just shifted | by eye, start grids above |
| Lean frames | Rivals lean in corners. The navy/white rider is leaning at t = 117.7 s. | by eye |
| Size at distance | from near player size down to about 4 x 6 px at the horizon | by eye, t = 17.5 s |

The hardware has 64 sprite palettes (section 1), so a palette swap costs nothing.
Together with the matching silhouettes, the rivals are most likely the player's art set recoloured.
**Modelled**: the evidence is the by-eye shape match. I did not run a pixel comparison of a rival against
the player at equal scale.

Further colourways beyond these 4 may appear mid-course. I did not scan systematically for them (open question).

---

## 4. Bike design

### Seen from behind (the player's bike, measured and by eye)

- **Livery**: white, blue and red. Mainly blue fairing and lower panels, a white seat and tail unit, red
  accents. The rider's suit is white with red stripes on the shoulders and arms, and blue in the lower back.
  The helmet is white with blue and red stripes.
- **Tail**: a narrow white tail unit with a wide, low dark-red tail-light block (8 x 4 px; earlier value 8 x 5; checked: rows 185-188 at t = 21.0 s).
- **Exhausts**: dark pipe ends on both sides just under the tail (rows 181-189).
- **Tyre**: a wide rear tyre seen end-on, near-black with lighter grey bands. It is about 12 px wide in a 32-px-wide sprite.
- **Boots**: red/orange on both sides, low, next to the tyre. In the full-lean frames, the inside knee and
  boot become a large orange-red block at the low inside corner.
- **Not identifiable at this resolution**: number plate, mirrors, sponsor logos.

### Which real machine it resembles

- **Sourced (Wikipedia, Super Hang-On):** "The cover for this version has a bike and rider in the same colors
  as Shinichi Ito, who competed in the All-Japan 500 cc Championship on a Rothmans Honda NSR500."
  This speaks to the cover art colour scheme. The in-game white/blue/red livery is consistent with it
  (by eye), but no source I opened says the sprite copies a specific bike.
- **Hang-On (1985) inspiration (Wikipedia, Hang-On):** Yu Suzuki said "Freddie Spencer, he rode a Honda bike,
  and I loved the way he hung on!".
- A search snippet credited Carole Nash with saying the sprites resembled a Honda RC45. I could not open
  that page (fetch failed). The RC45 also post-dates the game (sourced: Wikipedia, Honda RC45: "It was
  manufactured from 1994 until 1995"). **Unverified; do not rely on it.**

### Hang-On (1985) vs Super Hang-On (1987)

| Aspect | Hang-On 1985 | Super Hang-On 1987 | Label and source |
|---|---|---|---|
| Sprite chip | Hang-On sprites: one 6-bit zoom value for both axes (`hzoom = vzoom << 1`), driven by a zoom lookup ROM | System 16B sprites: separate 5-bit horizontal and vertical zoom | sourced: `sega16sp.cpp` L108-200 vs L838-960; `segahang.cpp` L1304 `"sprites:zoom"` |
| Sprite ROM | 512 KB (0x80000) | 1 MB (0x100000) | sourced: `segahang.cpp` L1278; `segaorun.cpp` L2388 |
| Palette RAM | 2,048 entries | 4,096 entries | computed: `segahang.cpp` L615 `map(0xa00000, 0xa00fff)` = 0x1000 bytes / 2; `segaorun.cpp` 0x2000 / 2 |
| Rider and bike colours (one gameplay screenshot) | mostly red and white with some blue | white, blue, red; blue dominant on the bike | by eye: Wikipedia `File:Hang-on_arcade.png` (304x224) vs the reference video |
| Full-lean frame size | about 56 px wide, at least 54 px tall (cut off by the screen bottom) | 58 x 53 | by eye ±2 px from the Wikipedia screenshot; measured for 1987. Audit re-measure (same mask method as `player_bbox.py`): 58 x 54 at x 125-182, y 169-222; the bottom row 222 is one row above the image edge, so "cut off" is not confirmed |

One screenshot is thin evidence for the 1985 art. I could not get a Hang-On longplay: YouTube asked for
sign-in, and The Spriters Resource has no Hang-On rider sheet. Open question.

### Mega Drive port (1989; sourced, Sega Retro release table: Mega Drive JP "1989-10-06"): the bike-parts system ("a lot going on for the bike design")

The Mega Drive version adds **Original Mode**: a career built around buying, wearing out and repairing parts.

- **Structure.** Sega Retro: "the player will race against rivals with the objective of defeating the rivals
  to earn prize money". By beating rivals, the player rises in rank, "gain[s] a better sponsor as well as
  face[s] tougher rivals".
- **Size.** Freezenet: "In total, there are 7 levels for you to take on." You start with "a bike with the most
  basic parts, a mechanic and a bottom of the rung sponsor."
- **Wear.** Sega Retro: the bike "will gradually wear down over time or from collisions and accidents", so
  parts must be replaced with prize money.
- **Mechanic.** Sega Retro: "better mechanics can be hired using prize money". They differ in "mechanical skills,
  parts longevity and reliability of advice".
- **Sponsor.** Hackernoon: prize money depends on "the player's performance, the bike's condition ... and the
  sponsor's mood".
- **Menu.** Hackernoon: Parts / Mechanic / Race / End. Progress is saved as a password.
- **Turbo.** Hackernoon: "there is no native turbo feature when the player first begins - it is a part that
  will have to be purchased".

Parts and prices (all sourced from Sega Retro, Super Hang-On, Original Mode, "Parts"):

| Part | Effect (Sega Retro) | Tiers and prices |
|---|---|---|
| Frame | turning; damaged by falls and collisions; too much damage means retiring | Iron Cradle $1,200; Double Cradle $2,000; Aluminum Double Cradle $8,000; Aluminum Space $128,000; Titanium Space $500,000; Titanium Monocoque $8,000,000 |
| Engine | wears over time; can force retirement | OHC Normal $600; DOHC Normal $2,000; DOHC V-4 $8,000; Turbo V-4 $32,000; Ceramic Turbo $512,000; Twin Turbo $8,192,000 |
| Brakes | wear; crash damage reduces stopping | Drum $400; Disc $1,500; Ventilated Disc $6,000; Double Disc $24,000; Anti-skid $90,000 |
| Muffler | crash damage reduces acceleration | Normal $300; Cool $1,500; Works Original $6,000; Private Original $90,000 |
| Oil | smooth running, acceleration; can force retirement | Regular $100; Manual $200; Top $3,200; Private Original $14,000 |
| Tires | grip; wear; can force retirement | Normal $300; Radial $400; High Performance $1,500; Slick $6,000; Original Slick $24,000 |

- That is 6 part types and **30 tiers** (computed: Frame 6 + Engine 6 + Brakes 5 + Muffler 4 + Oil 4 + Tires 5).
- The Spriters Resource also hosts Mega Drive sheets named "Original Mode", "Original Mode Parts List" and
  "Mechanic Mugshots" (viewed in the browser only, not downloaded; not re-checked by the audit: the site
  answered with a bot check, HTTP 403).
- Not established: whether fitted parts change the bike's sprite in the race. Open question.

---

## 5. How it looks on screen

- **Scaling has no smoothing.** Shrinking drops whole source columns and rows (section 1). Objects get
  chunky and their stripes flicker as they cross size steps. Below about half size, the game switches to
  smaller hand-drawn art (modelled, section 1). An original set should include hand-made small sizes
  rather than relying on shrinking alone.
- **The player is not scaled.** The same four box sizes recur at the same screen positions thousands of
  times across 17,192 sampled frames (measured). The player always shows at one fixed size.
- **Shadow under the bike is painted, not a hardware shadow.** On every upright frame sampled, the shadow
  pixels are RGB 63,63,63 within ±3 per channel (video noise; the audit re-read 62-65 on 15 frames), whatever the road colour underneath (earlier text said "exactly"). Sampled road colours included warm
  grey 221,217,204, orange 251,179,109, green-grey 145,158,145 and dark grey 113,111,115 (measured, 15 frames
  between t = 21 and 808 s). A hardware shadow would tint with the road. It is flat dark-grey pixels in the
  sprite, in two lobes either side of the tyre.
  The hardware **can** do true shadows (colour palette 0x3F; `segaorun.cpp` L544), but the player bike does not use it.
- **Palette tricks seen:**
  - The HUD speed turns red/orange above 280 km/h when turbo is on (by eye).
  - No change of the bike's tail light was observed (section 2).
  - Rival colourways are recolours (section 3, modelled).
- **Mirroring saves art.** The left-lean frames are flipped copies of the right-lean ones, colours included (measured).

---

## 6. Neutral pose checklist for an ORIGINAL sprite set

This is the coverage an original rider-and-bike set needs to match the reference's range. It lists states
and counts only. Names, sizes and art are ours to design.

### Player

| # | State | Directions | Frames | Mirror OK? | Reference evidence |
|---|---|---|---|---|---|
| P1 | Upright, riding | centre | 1 (the reference uses 1, asymmetric) | no (draw it whole) | measured |
| P2 | Lean 1, slight | L, R | 1 per side | yes, draw R and flip | measured |
| P3 | Lean 2, medium | L, R | 1 per side | yes | measured |
| P4 | Lean 3, full (knee down) | L, R | 1 per side | yes | measured |
| P5 | Start line, stationary | centre | 0 extra (the reference reuses P1); optional foot-down frame | no | measured |
| P6 | Braking | centre (+ leans if wanted) | tail-light colour swap on P1-P4, done by palette | yes | not observed in the reference; recommended |
| P7 | Turbo | centre (+ leans) | the reference has none on the bike; optional exhaust glow by palette | yes | measured (none) |
| P8 | Off-road shake | all | 0 art: offset the sprite 1-2 px vertically | — | not established |
| P9 | Crash: bike sliding / tumbling | L, R | several (count unknown in the reference) | yes | not in the video |
| P10 | Crash: rider tumbling / sliding | L, R | several | yes | not in the video |
| P11 | Rider running back, remount | L, R | several | yes | not in the video |
| P12 | Shadow | per pose | painted inside each frame (as the reference does), or 1 shared shadow sprite | yes | measured |
| P13 | Goal / celebration | centre | optional | — | seen, not measured |

### Rivals

| # | State | Frames |
|---|---|---|
| R1 | Upright, rear | 1 |
| R2-R4 | Lean slight / medium / full | 1 per side, mirrored |
| R5 | Three-quarter views for riders off to the side (left and right of the camera) | 1-2 per side, mirrored |
| R6 | Smaller hand-drawn size steps for distance (below about 50% size) | count to be chosen; the reference must have several |
| R7 | Colourways | 4 on the reference grid; palette swaps of one art set |

### Size targets that carry over (from the reference, at 320x224)

| Item | Native px | Label |
|---|---|---|
| Upright box | 32 x 71 | measured |
| Lean slight / medium / full boxes | 36 x 69 / 45 x 61 / 58 x 53 | measured |
| Ground line (bottom of the sprite) | row 221 of 224 | measured |
| Upright centre | x 167.5 (screen centre is 160) | computed: (152+183)/2 |
| Tail light | 8 x 4 (earlier value 8 x 5; checked by pixel dump, t = 21.0 s) | measured |
| Tyre width (upright) | about 12 | by eye |
| Shadow width (upright) | 29 (earlier "about 30"; checked: x 153-181) | measured, t = 21.0 s |

---

## 7. Open questions

1. Crash, tumble, run-back and remount frames: not in this longplay. I need another arcade video with
   crashes; YouTube refused other downloads (sign-in check).
2. Brake light: does the tail-light block change colour? The player never seemed to brake while upright in
   the sampled frames.
3. How many size steps do the rivals have, and at what distances does the game switch? Needs a sprite-ROM
   viewer or a frame-by-frame count of a receding rival.
4. Are rivals exactly the player's art recoloured? Needs a pixel comparison at equal scale (a rival right
   next to the player at full size).
5. Are there rival colourways beyond the 4 on the start grid?
6. Hang-On 1985 rider art: only one screenshot was checked.
7. Mega Drive Original Mode: do purchased parts change the bike sprite?
8. The MAME comment "0x10 = half size" disagrees with the code's arithmetic (0.75 horizontal, 0.667 vertical).
   Only matters for exact emulation.

---

## 8. Sources (reference index)

| Source | What it gives | Opened |
|---|---|---|
| https://github.com/mamedev/mame/blob/master/src/mame/sega/segaorun.cpp | Super Hang-On machine config, screen timing, mixer, ROM sizes, Guru board notes | 2026-11-30 (newest commit touching it: 1ddcb581) |
| https://github.com/mamedev/mame/blob/master/src/mame/sega/sega16sp.cpp | Sprite chip formats; System 16B zoom (L838-960); Hang-On zoom (L108-260) | 2026-11-30 |
| https://github.com/mamedev/mame/blob/master/src/mame/sega/segaic16_road.cpp | Out Run road chip format (L229 on) | 2026-11-30 |
| https://github.com/mamedev/mame/blob/master/src/mame/sega/segaic16.cpp | Palette format and shadow/hilight (`paletteram_w`, L450) | 2026-11-30 |
| https://github.com/mamedev/mame/blob/master/src/mame/sega/segahang.cpp | Hang-On 1985 hardware; Super Hang-On "Hang-On conversion" sets | 2026-11-30 |
| https://segaretro.org/Super_Hang-On | Release data; Mega Drive Original Mode text and full parts price list | read via r.jina.ai (the site blocks direct fetch) |
| https://en.wikipedia.org/wiki/Super_Hang-On | Shinichi Ito / Rothmans Honda NSR500 cover; Original Mode summary | 2026-11-30 |
| https://en.wikipedia.org/wiki/Hang-On | Freddie Spencer quote; cabinet; Super Scaler naming | 2026-11-30 |
| https://en.wikipedia.org/wiki/File:Hang-on_arcade.png | The one Hang-On 1985 gameplay screenshot used for comparison (viewed in scratch only) | 2026-11-30 |
| https://www.freezenet.ca/?p=6405 | Mega Drive Original Mode: 7 levels, sponsor payouts, wear | 2026-11-30 |
| https://hackernoon.com/super-hang-on-review-sega-genesismega-drive | Mega Drive Original Mode menus, sponsor mood, turbo as a part | 2026-11-30 |
| https://www.spriters-resource.com/sega_genesis/suphangon/ | Mega Drive sheets only (Arcade Mode, Original Mode, Parts List, Mechanic Mugshots). No arcade Super Hang-On sheets exist there. | viewed in browser; not re-checked by the audit (bot check, HTTP 403) |
| https://www.spriters-resource.com/arcade/hangon/ | Arcade Hang-On: only Off-Road Obstacles and Title Screen; no rider | viewed in browser; not re-checked by the audit (bot check) |
| https://youtu.be/VtP_3ENHFVY | The owner's reference longplay. Timestamps used: 11-17.5 (start grid, distance), 21.0 (upright), 22.7 / 32.7 (full lean R / L), 23.3 / 34.7 (medium), 26.1 / 35.4 (slight), 34.3-35.9 (lean transition), 117.7 (rival near), 257.0 / 626.0 (later start grids), 268-272 (turbo) | local copy |
| https://www.system16.com/hardware.php?id=697 | Out Run hardware page | blocked by bot check, not used |
| https://en.wikipedia.org/wiki/Honda_RC45 | RC45 production years ("manufactured from 1994 until 1995"), added by the audit | 2026-11-30 (API extract) |

### Measurement scripts (in this project)

| Script | Purpose |
|---|---|
| `reference/measure/sys16b_zoom.py` | Re-runs the System 16B zoom arithmetic and prints the scale for each zoom value |
| `reference/measure/player_bbox.py` | Player sprite bounding box and lean direction per video frame |
| `reference/measure/mirror_check.py` | Tests whether left frames are flipped right frames |
| `reference/measure/taillight.py` | Tail-light colour histogram over upright frames |

---

## Verification

Independent audit, 2026-11-30. MAME files re-downloaded from `raw.githubusercontent.com/mamedev/mame/master`
(newest commit touching `segaorun.cpp` and `sega16sp.cpp`: `1ddcb581`, 2026-10-09, via `gh api`). Web pages
re-fetched (Wikipedia API, Sega Retro / Freezenet / Hackernoon via r.jina.ai). Video figures re-derived from the
same local copy of the reference longplay with the project scripts, plus an audit pixel-dump script kept in the
session scratchpad (`research/audit-sprite/pix_audit.py`). Status: **confirmed** = reproduced; **corrected** =
different value found, the text above now carries the checked value and the earlier one; **unconfirmed** = could
not re-check.

| Figure | Status | How checked |
|---|---|---|
| 320 x 224, 25.1748 MHz / 4, 400 x 262 | confirmed | `segaorun.cpp` L1607, exact text |
| Pixel clock 6.2937 MHz, refresh 60.054 Hz | confirmed | `python3 -c` 25.1748e6/4 = 6,293,700; /(400*262) = 60.0544 |
| Video scale 3.2125 / 3.214 | confirmed | 1028/320, 720/224 recomputed |
| ROT0, `shangon` 1987 | confirmed | `segaorun.cpp` L3462 |
| Guru note line | corrected | quote is on L31, not ~29 |
| System 16B sprites in `shangon()` | confirmed | `segaorun.cpp` L1610 |
| Hang-On conversion sets, `SEGA_HANGON_SPRITES` | confirmed | `segahang.cpp` L2573-2576, L1035 |
| 4 bpp, 14 visible colours | confirmed | `sega16sp.cpp` L865 and draw loop `pix != 0 && pix != 15` |
| Row-end rule for value 15 | corrected | code stops after a 4-pixel word whose last pixel is 15 (L970, L991), not at the first 15 |
| 64 sprite palettes, 1,024 entries, base 0x400-0x7FF | confirmed | L855 `--cccccc`; `segaorun.cpp` L550 `0x400 \| (pix & 0x3ff)` |
| 4,096-entry 15-bit palette, shadow/hilight copy | confirmed | L801 0x2000 bytes / 2; L1524 `4096*2`; `segaic16.cpp` L462 `sBGR BBBB GGGG RRRR`, 5 bits per channel |
| Shadow palette 0x3F | confirmed | `segaorun.cpp` L544-546 `(pix & 0x03f0) == 0x03f0` |
| Flip bit, zoom fields | confirmed | `sega16sp.cpp` L850, L856-857 |
| 256 sprite entries | confirmed | L797 0x1000 bytes / 16 (`data += 8` words) |
| Sprite ROM 1 MB / 512 KB, 2,097,152 pixels | confirmed | `segaorun.cpp` L2388 (inside `ROM_START( shangon )`); `segahang.cpp` L1278 (inside `ROM_START( hangon )`); 0x100000 x 2 |
| Zoom 0x10 = 0.750 / 0.667, 0x1F = 0.516 / 0.508; kept columns at 0x10 | confirmed | re-ran `sys16b_zoom.py 64`; script logic matches `sega16sp.cpp` L930-990 |
| Tilemaps 8x8x3, draw order | confirmed | `segaorun.cpp` L1480, L495-521 |
| Road: 2 roads, 512-px 2-bit rows, solid fill | confirmed | `segaic16_road.cpp` L229-270 and decode L322-347 |
| Hang-On zoom (6-bit, `hzoom = vzoom << 1`, zoom ROM) | confirmed | `sega16sp.cpp` L163-164; `segahang.cpp` L1304 |
| Hang-On palette 2,048 | confirmed | `segahang.cpp` L615 0x1000 bytes / 2 |
| Player box counts 1,711 / 287 / 555 + 141 / 3,422 (+543) over 17,192 frames | confirmed | re-ran `player_bbox.py` on 20-120 s: 1,000 of 1,000 rows identical to `bbox_all.csv`; counts recomputed from the CSV |
| Box positions (x 152-183, 150-185, 145/146-189/190, 139-196; y 151 / 169) | confirmed | most frequent bbox per size in `bbox_all.csv` |
| `dx` ±4.6 / ±9.8 / ±14.4 | confirmed | medians of `bbox_dx.csv` (8,121 rows, 20-832.5 s) |
| 3 lean frames per side, 7 riding frames | confirmed | size clusters above, with `dx` sign |
| Bottom always at row 221 | corrected | 6,111 of 6,116 pose-box frames |
| x1.81, x0.746, 10.0 %, 31.7 %, centre 167.5 | confirmed | recomputed |
| 60 fps hold: medium 6, slight 3, upright 22, slight-right 2 | confirmed | re-ran `player_bbox.py ref.mp4 34.3 1.6 60` (96 frames) |
| Mirror IoU 0.993 / 0.960 / 0.980, RGB 3.0 / 4.2 / 4.7, baselines 0.915 / 0.883 / 0.885 | confirmed | re-ran `mirror_check.py` with the same arguments; identical output |
| Upright self-flip IoU 0.873, RGB 17.9 | confirmed | `mirror_check.py ref.mp4 21.0 21.0` |
| Helmet, shoulder, seat, pipes, boots, lower fairing, tyre rows/widths | confirmed (within ±1 px) | audit colour-class map and script mask of t = 21.0 s; helmet top is row 151 by the mask (row 150 is blur), inside ±1 |
| Back/tank band width | corrected | 28-32, not "up to 30" |
| Tail light 8 x 5, rows 184-188 | corrected | 8 x 4, rows 185-188; row 184 is near-black; mean colour 131,14,2 |
| Shadow rows 202-221, ~30 wide | corrected | lobes rows 206-221, 29 wide (x 153-181) |
| Shadow colour 63,63,63 on all road colours | corrected (wording) | 15 upright frames 21-808 s: 62-65 per channel on roads from 103,105,139 to 251,179,109; "exactly" changed to "±3" |
| Helmet 13 % / rider 35 % / tyre 42 % | confirmed | 9/71, 25/71, 30/71 from the stated rows |
| Tail light unchanged in 197 upright frames | confirmed | re-ran `taillight.py ref.mp4 20 300 5`: 196 frames in the 128,0,0 bucket, 1 in 96,0,0 (both dark red) |
| Speed 0 only at 11.0-12.5, 254.5-256.5, 623.5-625.5 s | confirmed | re-ran the finder's scratch `speed0.py` over the whole video |
| Start-line difference 21.4 | corrected | audit: 19.3 RGB-sum per pixel at 11.5 s vs 21.0 s; same pose by eye (rival overlaps) |
| Upright taller frames "about 10 %" | corrected | 221 of 1,966, 11 % |
| Turbo 280 / 324 km/h, red digits | confirmed | Sega Retro quote re-fetched; HUD by eye at 266 s (280 white) and 270 s (324 red) |
| Goal screens at about 200 s and 570 s | corrected | those frames show racing; bonus crowds at about 205-245 s and 575-610 s |
| 7 rivals, 4 colourways | confirmed | by eye at 11.5, 13.3, 257.0, 626.0 s |
| Rivals "behind the player" | corrected | they stand level with and ahead of the player |
| Three-quarter side riders; rival lean at 117.7 s | confirmed | by eye |
| Far rival ~4 x 6 px | confirmed | pixel dump at 17.5 s: rows 124-129, x 167-170 |
| Hang-On 1985 full lean ~56 px, >=54 tall, image 304 x 224 | confirmed (within ±2 px) | Wikipedia API: 304 x 224; audit mask 58 x 54; "cut off by the screen bottom" not confirmed |
| Shinichi Ito / Rothmans Honda NSR500, Freddie Spencer quote, "Super Scaler" | confirmed | Wikipedia wikitext via API, exact words |
| RC45 post-dates the game | confirmed (source added) | Wikipedia, Honda RC45: "manufactured from 1994 until 1995" |
| Mega Drive 1989 | confirmed (source added) | Sega Retro release table: JP 1989-10-06 |
| 7 levels; "most basic parts ... bottom of the rung sponsor" | confirmed | Freezenet via r.jina.ai |
| Sponsor mood, four menu options, password, turbo is a part | confirmed | Hackernoon via r.jina.ai |
| 6 parts, 30 tiers, every listed price | confirmed | Sega Retro parts table via r.jina.ai; 6+6+5+4+4+5 = 30 |
| Spriters Resource sheet lists | unconfirmed | site returned a bot check (HTTP 403); kept as the finder's browser observation, labelled |
| Reference art in the project folder | confirmed none | `find reference -type f`: no image, video or audio file |

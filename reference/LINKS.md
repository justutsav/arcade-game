# Reference index

Where to look at the reference material. Nothing from the reference game is stored in this project:
these are links, and the notes 01-06 hold the measurements taken from them.

## The reference video

- [Super Hang-On Longplay (Arcade) [60 FPS]](https://youtu.be/VtP_3ENHFVY) - the owner's reference; 1028x720, 60 fps, 1758.77 s (measured, ffprobe).
- Upright rider on plain road: https://youtu.be/VtP_3ENHFVY?t=30
- Full lean right, then left: https://youtu.be/VtP_3ENHFVY?t=22 and https://youtu.be/VtP_3ENHFVY?t=32
- Start grid with the rival riders: https://youtu.be/VtP_3ENHFVY?t=11
- Course select screen: https://youtu.be/VtP_3ENHFVY?t=5

## Sprite system and bike design (note 01)

- [MAME segaorun.cpp](https://github.com/mamedev/mame/blob/master/src/mame/sega/segaorun.cpp) - Super Hang-On machine config, screen timing, sprite/tile/road mixer, ROM sizes, board notes
- [MAME sega16sp.cpp](https://github.com/mamedev/mame/blob/master/src/mame/sega/sega16sp.cpp) - Sprite formats and zoom code: System 16B (L838-960), Hang-On (L108-260)
- [MAME segaic16_road.cpp](https://github.com/mamedev/mame/blob/master/src/mame/sega/segaic16_road.cpp) - Out Run road chip format (L229+)
- [MAME segaic16.cpp](https://github.com/mamedev/mame/blob/master/src/mame/sega/segaic16.cpp) - Palette format, shadow/hilight (paletteram_w L450)
- [MAME segahang.cpp](https://github.com/mamedev/mame/blob/master/src/mame/sega/segahang.cpp) - Hang-On 1985 hardware and Super Hang-On Hang-On-conversion sets
- [Sega Retro: Super Hang-On](https://segaretro.org/Super_Hang-On) - Release data, MD Original Mode text, full parts and price list (bot-walled; read via r.jina.ai)
- [Wikipedia: Super Hang-On](https://en.wikipedia.org/wiki/Super_Hang-On) - Shinichi Ito / Rothmans Honda NSR500 cover colours; Original Mode summary
- [Wikipedia: Hang-On](https://en.wikipedia.org/wiki/Hang-On) - Freddie Spencer quote, cabinet, Super Scaler naming
- [Wikipedia file: Hang-On arcade screenshot](https://en.wikipedia.org/wiki/File:Hang-on_arcade.png) - Only 1985 gameplay image used for the 1985 vs 1987 comparison
- [Freezenet Super Hang-On review](https://www.freezenet.ca/?p=6405) - MD Original Mode: 7 levels, sponsors, payouts, part wear
- [Hackernoon Super Hang-On review](https://hackernoon.com/super-hang-on-review-sega-genesismega-drive) - MD Original Mode menus, sponsor mood, turbo as a bought part
- [Spriters Resource: Super Hang-On (Genesis)](https://www.spriters-resource.com/sega_genesis/suphangon/) - MD sheets only (Original Mode, Parts List, Mechanic Mugshots); no arcade SHO sheets exist
- [Spriters Resource: Hang-On (Arcade)](https://www.spriters-resource.com/arcade/hangon/) - Only obstacles and title screen; no rider
- [Reference longplay (owner)](https://youtu.be/VtP_3ENHFVY) - Measured source; key timestamps 21.0, 22.7, 32.7, 23.3, 34.7, 26.1, 35.4, 13.3, 257.0, 626.0, 268-272 s
- [System16 Out Run hardware page](https://www.system16.com/hardware.php?id=697) - Blocked by bot check, not used

## Road, scenery and courses (note 02)

- [Lou's Pseudo 3d Page](http://www.extentofthejam.com/pseudo/) - z-map formula, curve accumulation, Sega road chip notes (320x224, 512x256 road ROM); no licence found, ideas only
- [Jake Gordon - How to build a racing game (intro)](https://codeincomplete.com/articles/javascript-racer/) - series index
- [Jake Gordon - straight roads](https://codeincomplete.com/articles/javascript-racer-v1-straight/) - projection equations, d = 1/tan(fov/2)
- [Jake Gordon - curves](https://codeincomplete.com/articles/javascript-racer-v2-curves/) - curve accumulation, background parallax
- [Jake Gordon - hills](https://codeincomplete.com/articles/javascript-racer-v3-hills/) - hill projection
- [Jake Gordon - final](https://codeincomplete.com/articles/javascript-racer-v4-final/) - sprites, cars, final params
- [javascript-racer code (MIT)](https://github.com/jakesgordon/javascript-racer) - LICENSE (MIT), common.js (project/rumble/lane/fog formulas), v4.final.html (default params)

## Proportions measured from the video (note 03)

- [Curve entry used for lean seeds](https://youtu.be/VtP_3ENHFVY?t=55) - frames 3310-3329: U > L0 > L1 > L2 > L3
- [Right-lean entry](https://youtu.be/VtP_3ENHFVY?t=62) - frames 3748-3753: U > R1 > R2 > R3
- [Pose 4 (rare) left](https://youtu.be/VtP_3ENHFVY?t=762) - frames 45713-45723
- [Pose 4 (rare) right](https://youtu.be/VtP_3ENHFVY?t=1377) - frames 82660-82685; also rivals near/far at 1376-1377 s
- [Start grid](https://youtu.be/VtP_3ENHFVY?t=11) - 7 rivals + player, colour variants
- [Off-road shake](https://youtu.be/VtP_3ENHFVY?t=200) - 1 px vertical jitter frames 12015-12039
- [Rival alongside / overtaking](https://youtu.be/VtP_3ENHFVY?t=848) - side-view rival 54x66, closing time
- [ArcadeRTFM Super Hang-On specs](https://arcadertfm.com/m/shangon) - 'Resolution: 320 x 224'
- [melchman Super Hang-On history](http://arcade.melchman.net/history/sho/index.html) - 'standard resolution (320 x 224)', OutRun hardware

## Real bike and rider dimensions (note 04)

- [Suzuki archive RG500 Gamma 1985](https://www.globalsuzuki.com/motorcycle/smgs/digital-archive/2_bike/ss2_007.php) - official L/W/H/WB/weight/tyres
- [Suzuki archive GSX-R750 1985](https://www.globalsuzuki.com/motorcycle/smgs/digital-archive/2_bike/sports_081.php) - official dims, tyres 110/80-18, 140/70-18
- [Yamaha CP FZR750R OW01](https://global.yamaha-motor.com/showroom/cp/collection/fzr750r_ow01/) - official L x W x H, weight
- [Yamaha CP RZV500R](https://global.yamaha-motor.com/showroom/cp/collection/rzv500r/) - official L x W x H, weight
- [Yamaha YZR500 30-years brochure](https://global.yamaha-motor.com/jp/showroom/cp/exhibition/archives/2003_3/pdf/yzr500_brochure-e.pdf) - OW70 1983 first for 17-inch front
- [Honda RACERS NSR500 NV0A (2)](https://global.honda/en/RACERS/NSR500_02/02.html) - chambers over engine, 45 deg design bank
- [Honda RACERS NSR500 NV0A (3)](https://global.honda/en/RACERS/NSR500_02/03.html) - chamber phi110, CoG
- [Honda RACERS NSR500 NV0B](https://global.honda/en/RACERS/NSR500_NV0B_02/03.html) - chambers under engine, 100 mm, 60 deg target
- [Honda 2001 race machine specs](https://global.honda/jp/news/2001/e010129d.html) - NSR500 2001 L/W/H/WB/clearance (out of era)
- [Wikipedia Honda NSR500](https://en.wikipedia.org/wiki/Honda_NSR500) - WB 1400, 131 kg
- [Wikipedia Yamaha YZR500](https://en.wikipedia.org/wiki/Yamaha_YZR500) - 0W98 exhaust layout
- [Wikipedia Suzuki RG500](https://en.wikipedia.org/wiki/Suzuki_RG500) - seat height 770
- [Wikipedia Honda VFR750R](https://en.wikipedia.org/wiki/Honda_VFR750R) - RC30 dims, tyres, rake
- [RC30 spec page (owners manual 1989)](https://pages.cs.wisc.edu/~john/vfr/specs/87-vfr750r.html) - rims, 4-2-1 left, 192 kg
- [moto-data RG500 Gamma 1985](https://moto-data.net/suzuki/rg-500-gamma-1985) - seat 770, clearance 120
- [moto-data GSX-R750F 1985](https://www.moto-data.net/suzuki/gsx-r-750f-1985) - seat 755, clearance 140, 4-into-1
- [moto-data RC30 1987](https://moto-data.net/honda/vfr-750r-rc30-1987) - seat 785, clearance 130
- [moto-data OW01 1989](https://moto-data.net/yamaha/fzr-750rr-ow01-1989) - tyres 120/70-17, 170/60-17
- [motorcyclespecs OW01](https://motorcyclespecs.co.za/model/yamaha/yamaha_fzr750r%20OWO1%2089.htm) - stainless 4-into-1
- [Cycle World 1988 YZR500](https://magazine.cycleworld.com/article/1988/7/1/yamaha-yzr500) - two chambers exit right
- [Cycle World 1981 Riding fast](https://magazine.cycleworld.com/article/1981/9/1/riding-fast) - period hang-off description, rear view
- [Motor Sport May 2015 Toes knees elbows head](https://www.motorsportmagazine.com/archive/article/may-2015/42/toes-knees-elbows-head) - lean by era, knee/elbow history
- [Motor Sport The day MotoGP nearly died](https://www.motorsportmagazine.com/articles/motorcycles/motogp/the-day-motogp-nearly-died/) - 115 to 130 kg min weight
- [nsr-world 1991 weight](https://nsr-world.com/?p=5866) - 130 kg from 1991
- [Box Repsol riding style history](https://www.boxrepsol.com/en/motogp-en/from-foot-to-elbow-how-motogp-riding-has-changed/) - 45 deg classic, close to 60 deg 2003+, knee plates 1981
- [MotoGP.com elbow dragging](https://www.motogp.com/en/blog-articles/motogp-elbow-dragging-why-do-riders-touch-the-ground-with-their-elbows/753666) - up to 65 deg modern
- [IFZ 2020 roll angle threshold](https://www.ifz.de/IMC/Session8/IMC2020-Session8-IFZ2020_RollAngleThreshold_Pless_Scherer.pdf) - road riders' lean distribution
- [ANSUR II public data](https://www.openlab.psu.edu/ansur2/) - anthropometric raw data + report links
- [ANSUR II male CSV](https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv) - raw data used by anthro_ansur2.py
- [ANSUR II report TR-15/007](https://tools.openlab.psu.edu/publicData/ANSURII-TR15-007.pdf) - named published table
- [Fernandes et al 2020 helmet FE](https://mdpi.com/2297-8747/25/1/12) - shell 3 mm, EPS 20-50 mm
- [Chalmers 2024 rider posture](https://research.chalmers.se/publication/541710/file/541710_Fulltext.pdf) - posture variability; supersport excluded
- [NHTSA DOT HS 813 305 helmet sizing](https://rosap.ntl.bts.gov/view/dot/68844/dot_68844_DS1.pdf) - helmet internal sizes/headforms (no outer dims)

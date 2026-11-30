#!/usr/bin/env python3
"""Check the demo engine in a headless browser against the measured screen composition.

Needs the project's static server at http://127.0.0.1:8765/ (it does not start one).
  python3 tools/engine_check.py [out_dir]
Loads demo/index.html?capture=1&autoplay=1&seed=1, fails on any page or console error, saves frames to out_dir and checks:
  - road width (rumble to rumble) on rows 140, 160, 180 = 5.23 x (row - 125.9) +- 3 px, on a flat straight stretch
  - first ground row in 126..128
  - local rider's lowest opaque row = 221 +- 1 (upright, centred)
  - 60 s of autoplay: lean steps used, top speed, checkpoints passed; two runs with the same seed end identically
Exit code 0 when every check passes.
"""
import base64
import io
import json
import sys
from pathlib import Path

import tempfile

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/demo/index.html?capture=1&autoplay=1&seed=1"
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "tarmac-comet-engine-check")
SLOPE, HORIZON = 5.23, 125.9  # reference/06-targets.md: road width law (measured)

# Puts the local rider upright and centred at the start of the first flat straight that reaches past the draw distance.
SETUP_FLAT = """() => {
  const g = window.game, s = g.course.segments, need = g.road.draw_segments + 4;
  let run = 0, start = -1;
  for (let i = 0; i < s.length; i++) {
    run = (s[i].curve === 0 && s[i].y0 === s[i].y1 && s[i].y0 === s[Math.max(0, i - run)].y0) ? run + 1 : 0;
    if (run >= need) { start = i - run + 1; break; }
  }
  if (start < 0) return null;
  g.mode = 'race'; g.msg = null; g.card = null;
  Object.assign(g.local, { z: (start + 0.25) * g.road.segment_m + g.cam.player_z_m, x: 0, lean: 0, hold: 0, brake: false, v: 0 });
  return { start, theme: g.course.theme };
}"""


HANDLING = """() => {
  const D = window.GAME_DATA, KMH = 1 / 3.6;
  const mk = () => { const g = Sim.create(D, { seed: 1 }); g.mode = 'race'; g.timer = 999; g.riders = [g.local]; return g; };
  const leans = (g, steer, n) => { const out = []; for (let i = 0; i < n; i++) { Sim.step(g, { steer, throttle: true }); out.push(g.local.lean); } return out; };
  let g = mk(); g.local.v = 100 * KMH;
  const enter = leans(g, 1, 6), exit = leans(g, 0, 6);
  // the hardest curve of road.json on every segment, rider held at 280 km/h
  const c = D.road.road.curve_max_deg_per_segment * Math.PI / 180;
  const drift = (steer) => {
    const g2 = mk(), L = g2.local, sign = 1;
    for (const seg of g2.course.segments) seg.curve = c;
    Object.assign(L, { z: 100, x: 0, v: 280 * KMH, lean: 0 });
    for (let t = 0; t < 30; t++) Sim.step(g2, { steer: steer * sign, throttle: true });
    const x0 = L.x;
    for (let t = 0; t < 120; t++) { Sim.step(g2, { steer: steer * sign, throttle: true }); L.v = 280 * KMH; }
    return (L.x - x0) * sign;
  };
  g = mk(); Object.assign(g.local, { x: 9, v: 280 * KMH });
  for (let t = 0; t < 180; t++) Sim.step(g, { steer: 0, throttle: true });
  const offKmh = g.local.v * 3.6;
  g = mk(); g.local.v = 275 * KMH;
  for (const seg of g.course.segments) seg.curve = 0;  // boost on a straight road, whatever the first course does
  for (let t = 0; t < 360; t++) Sim.step(g, { steer: 0, throttle: true, boost: true });
  const boostKmh = g.local.v * 3.6;
  g = mk(); g.local.v = 200 * KMH; let low = 0;
  for (let t = 0; t < 60; t++) { Sim.step(g, { steer: 0, throttle: true, boost: true }); low = Math.max(low, g.local.v * 3.6); }
  return { enter, exit, curveDeg: Math.abs(c) * 180 / Math.PI, x3: drift(1), x2: drift(0.67), offKmh, boostKmh,
    boostTarget: D.road.player.boost_kmh, lowBoostKmh: low };
}"""


def grab(page, opts):
    """Draw the current state with the given Render.opts and return it as an RGBA array (no tick advances)."""
    url = page.evaluate("""(o) => { Object.assign(Render.opts, o); demo.step(0); return demo.canvas.toDataURL('image/png'); }""", opts)
    return np.array(Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA"))


def save(arr, name):
    im = Image.fromarray(arr)
    im.save(OUT / f"{name}.png")
    im.resize((640, 448), Image.NEAREST).save(OUT / f"{name}_2x.png")


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    errors, results, ok = [], {}, True

    def check(name, passed, detail):
        nonlocal ok
        ok &= bool(passed)
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {detail}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        def fresh():
            page.goto(URL)
            page.wait_for_function("window.demo && window.demo.ready === true", timeout=30000)

        # 1. Frames along the autoplay run.
        fresh()
        shots = {"title": 60, "countdown": 240, "race_10s": 930, "race_20s": 1530, "race_30s": 2130, "race_40s": 2730}
        t = 0
        for name, tick in shots.items():
            page.evaluate(f"demo.step({tick - t})")
            t = tick
            save(grab(page, {}), f"frame_{name}")
        page.evaluate("Render.opts.debug = true")
        save(grab(page, {}), "frame_race_40s_debug")
        page.evaluate("Render.opts.debug = false")

        # 2. Composition on a flat straight with the rider centred.
        setup = page.evaluate(SETUP_FLAT)
        check("flat straight found", setup is not None, setup and f"starts at segment {setup['start']}")
        if setup:
            theme = setup["theme"]
            ground = {hexrgb(theme["ground_light"]), hexrgb(theme["ground_dark"])}
            bare = grab(page, {"sprites": False, "riders": False, "hud": False})
            save(bare, "composition_road")
            for row in (140, 160, 180):
                cols = [x for x in range(320) if tuple(bare[row, x, :3]) not in ground]
                w = cols[-1] - cols[0] + 1 if cols else 0
                want = SLOPE * (row - HORIZON)
                check(f"road width row {row}", abs(w - want) <= 3, f"{w} px (x {cols[0]}-{cols[-1]}), law {want:.1f}")
            is_ground = np.array([[tuple(bare[y, x, :3]) in ground for x in (0, 319)] for y in range(224)]).all(axis=1)
            first = int(np.argmax(is_ground))
            check("first ground row", 126 <= first <= 128, f"row {first}")
            rider = grab(page, {"sprites": False, "riders": True, "shadows": False, "hud": False})
            mask = (rider[:, :, :3] != bare[:, :, :3]).any(axis=2)
            ys, xs = np.nonzero(mask)
            low = int(ys.max())
            check("rider lowest opaque row", abs(low - 221) <= 1, f"row {low}; rider box {xs.max() - xs.min() + 1} x "
                  f"{ys.max() - ys.min() + 1} px at x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}")
            full = grab(page, {"sprites": True, "riders": True, "shadows": True, "hud": True, "debug": True})
            save(full, "composition_debug")
            page.evaluate("Object.assign(Render.opts, {debug: false})")

        # 3. 60 s of autoplay, twice, same seed.
        finals = []
        for run in range(2):
            fresh()
            for _ in range(60):
                page.evaluate("demo.step(60)")
            finals.append(page.evaluate("JSON.stringify(Sim.snapshot(window.game))"))
            if run == 0:
                stats = page.evaluate("window.game.stats")
                save(grab(page, {}), "frame_autoplay_60s")
        lean = {int(k): v for k, v in stats["lean"].items()}
        used = sorted(k for k, v in lean.items() if v > 0)
        check("lean steps used in 60 s", len(used) >= 6,
              f"{used} (ticks per step {dict(sorted(lean.items()))})")
        check("top speed in 60 s", stats["topKmh"] >= 280, f"{stats['topKmh']:.1f} km/h")
        check("checkpoints passed in 60 s", stats["checkpoints"] >= 1, f"{stats['checkpoints']}")
        check("determinism (same seed, same final state)", finals[0] == finals[1], f"{len(finals[0])} chars of state")
        # 4. Handling, on a fresh simulation in the page (no rendering).
        h = page.evaluate(HANDLING)
        check("lean entry timing (hold 2 then 3 ticks)", h["enter"] == [1, 1, 2, 2, 2, 3], f"{h['enter']}")
        check("lean exit timing (hold 3 then 2 ticks)", h["exit"] == [2, 2, 2, 1, 1, 0], f"{h['exit']}")
        check("hardest curve at 280 km/h: full lean holds the line", h["x3"] >= 0,
              f"{h['curveDeg']:.2f} deg/segment, 2 s inward drift {h['x3']:+.2f} m at step 3")
        check("hardest curve at 280 km/h: step 2 is not enough", h["x2"] < 0, f"2 s inward drift {h['x2']:+.2f} m at step 2")
        check("off road slows to about 100 km/h", 95 <= h["offKmh"] <= 105, f"{h['offKmh']:.1f} km/h after 3 s")
        check("boost reaches boost_kmh", abs(h["boostKmh"] - h["boostTarget"]) < 0.5,
              f"{h['boostKmh']:.1f} km/h after 6 s (target {h['boostTarget']})")
        check("no boost below 270 km/h", h["lowBoostKmh"] <= 280, f"{h['lowBoostKmh']:.1f} km/h max from 200 km/h")

        # 5. URL parameters.
        page.goto(URL.replace("autoplay=1", "rider=r3&course=maple-ridge&debug=1"))
        page.wait_for_function("window.demo && window.demo.ready === true", timeout=30000)
        page.evaluate("demo.step(30)")
        p = page.evaluate("[game.local.skin, game.course.track.id, Render.opts.debug]")
        check("?rider=r3&course=maple-ridge&debug=1", p == ["r3", "maple-ridge", True], f"{p}")
        browser.close()

    check("no page or console errors", not errors, f"{len(errors)}" + ("".join("\n    " + e for e in errors[:10])))
    print(f"frames in {OUT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

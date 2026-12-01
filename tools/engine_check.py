#!/usr/bin/env python3
"""Check the demo engine in a headless browser against the measured screen composition.

Needs the project's static server at http://127.0.0.1:8765/ (it does not start one).
  python3 tools/engine_check.py [out_dir]
Loads demo/index.html?capture=1&autoplay=1&seed=1, fails on any page or console error, saves frames to out_dir and checks:
  - road width (rumble to rumble) on rows 140, 160, 180 = 5.23 x (row - 125.9) +- 3 px, on a flat straight stretch
  - first ground row in 126..128
  - local rider's lowest opaque row = 221 +- 1 (upright, centred)
  - 60 s of autoplay: lean steps used, top speed, checkpoints passed; two runs with the same seed end identically
  - crashes (CONTRACT.md 7): speed law, camera travel, return to control, triggers, choreography, determinism with a
    crash, full autoplay runs on seeds 1, 7, 42, 99 still clear the 3 courses; frames of a thrown crash and a slide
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
  for (const seg of g.course.segments) seg.sprites = [];  // grass only: roadside objects now crash the rider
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


# Crash checks on fresh simulations in the page (no rendering). Straight road without scenery unless placed.
CRASH = """() => {
  const D = window.GAME_DATA, KMH = 1 / 3.6;
  const mk = () => {
    const g = Sim.create(D, { seed: 1 }); g.mode = 'race'; g.timer = 999; g.riders = [g.local];
    for (const seg of g.course.segments) { seg.curve = 0; seg.sprites = []; }
    Object.assign(g.local, { z: 200, x: 1.5 });
    return g;
  };
  const crash = (kind, kmh) => {
    const g = mk(), L = g.local; L.v = kmh * KMH;
    Sim.startCrash(g, L, kind);
    let t = 1, stop = null, travel = null, score = g.score;
    while (L.crash && t < 1000) {
      Sim.step(g, { steer: 1, throttle: true, boost: true });
      t++;
      if (stop === null && L.v === 0) { stop = t; travel = L.z - L.crash_z0; }
    }
    return { stop, travel, control: t, x: L.x, kmh: L.v * 3.6, lean: L.lean, scoreSame: g.score === score };
  };
  const hit = (kmh) => {
    const g = mk(), L = g.local, fr = D.atlases.roadside.frames;
    const key = Object.keys(fr).find(k => fr[k].w / 2 / fr[k].ppm < 2);
    g.course.segments[Math.floor((L.z + 2) / g.road.segment_m)].sprites.push({ object: key, x: L.x });
    Object.assign(L, { v: kmh * KMH });
    for (let t = 0; t < 20 && !L.crash; t++) Sim.step(g, { steer: 0 });
    return L.crash ? L.crash_kind : 'none';
  };
  const ram = (kmh, otherKmh, dx = 0) => {
    const g = mk(), L = g.local; L.v = kmh * KMH;
    g.riders.push({ skin: 'r1', kind: 'remote', z: L.z + 1.5, x: L.x + dx, v: otherKmh * KMH, lean: 0, brake: false });
    Sim.step(g, { steer: 0 });
    return L.crash ? L.crash_kind : 'none';
  };
  // choreography: sprites never below the road, no jump larger than the impact speed per tick (+ 0.5 m)
  let worst = 0, low = 0;
  for (const kind of ['thrown', 'slide']) for (const kmh of [60, 150, 231, 324]) {
    let prev = null;
    for (let t = 0; t <= 300; t++) {
      const p = Sim.crashPose(D, kind, t, kmh * KMH);
      for (const k of ['rider', 'bike']) {
        low = Math.min(low, p[k].h);
        if (prev) worst = Math.max(worst, (Math.abs(p[k].dz - prev[k].dz) + Math.abs(p[k].side - prev[k].side) + Math.abs(p[k].h - prev[k].h)) / (kmh * KMH / 60 + 0.5));
      }
      prev = p;
    }
  }
  // both parts stay in view: never more than 0.5 m behind the player's spot (the camera stops at crashTravel), and at
  // least 2.5 m ahead of it at rest; a slide wobbles and goes down at the spot, each wobble side held 6 ticks or more
  let behind = 0, rest = 1e9, spot = 0, hold = 1e9, run = 0, prevLean = null;
  const C = D.road.crash, slid = C.slide.wobble_ticks + C.slide.fall_ticks;
  for (const kind of ['thrown', 'slide']) for (let kmh = 60; kmh <= 324; kmh += 4) for (let t = 1; t < C[kind].total_ticks; t++) {
    const p = Sim.crashPose(D, kind, t, kmh * KMH), cam = Sim.crashTravel(C, kmh * KMH, t);
    for (const k of ['rider', 'bike']) {
      behind = Math.min(behind, p[k].dz - cam);
      if (t === C[kind].total_ticks - 1) rest = Math.min(rest, p[k].dz - cam);
      if (kind === 'slide' && t < slid) spot = Math.max(spot, Math.abs(p[k].dz - cam));
    }
  }
  for (let t = 1; t < C.slide.wobble_ticks; t++) {
    const l = Sim.crashPose(D, 'slide', t, 30).bike.lean;
    if (l === prevLean) run++; else { if (prevLean !== null) hold = Math.min(hold, run); run = 1; prevLean = l; }
  }
  return { thrown: crash('thrown', 231), slide: crash('slide', 231), hit200: hit(200), hit100: hit(100), hit59: hit(59),
    hit30: hit(30), ram: ram(200, 100), touch: ram(150, 100), side: ram(200, 100, 0.8), worst, low, behind, rest, spot, hold };
}"""

# Full autoplay runs (no rendering): seconds left at each checkpoint and goal, crashes per run (not the forced one).
AUTOPLAY = """([seed, crashAt]) => {
  const g = Sim.create(window.GAME_DATA, { seed, autoplay: true });
  const out = { seed, cps: [], goals: 0, crashes: 0, timeups: 0 };
  let cp = 0, mode = g.mode, was = 0, forced = crashAt === null;
  while (!g.done && g.tick < 60 * 60 * 20) {
    const left = g.timer;
    Sim.step(g, {});
    // as ?crashat=<s> in main.js: one forced thrown crash (not counted in crashes)
    if (!forced && g.mode === 'race' && g.raceT >= crashAt && !g.local.crash) { forced = true; Sim.startCrash(g, g.local, 'thrown'); was = 1; }
    if (g.stats.checkpoints > cp) { cp = g.stats.checkpoints; out.cps.push(+left.toFixed(1)); }
    if (g.mode !== mode && g.mode === 'goal') { out.goals++; out.cps.push('goal ' + g.timer.toFixed(1)); }
    if (g.mode !== mode && g.mode === 'timeup') out.timeups++;
    if (g.local.crash && !was) out.crashes++;
    was = g.local.crash; mode = g.mode;
  }
  return out;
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

        # 5. Crashes.
        c = page.evaluate(CRASH)
        th, sl = c["thrown"], c["slide"]
        check("thrown crash at 231 km/h: speed 0 at tick 78 +-2", th["stop"] is not None and abs(th["stop"] - 78) <= 2, f"tick {th['stop']}")
        check("thrown crash: camera travel 24 to 26.5 m", th["travel"] is not None and 24 <= th["travel"] <= 26.5,
              f"{th['travel'] and round(th['travel'], 2)} m")
        check("thrown crash: control back at tick 300 +-2 at the centre below 2 km/h",
              abs(th["control"] - 300) <= 2 and abs(th["x"]) < 0.01 and th["kmh"] < 2 and th["lean"] == 0 and th["scoreSame"],
              f"tick {th['control']}, x {th['x']:.3f} m, {th['kmh']:.1f} km/h, lean {th['lean']}, score frozen {th['scoreSame']}")
        check("slide crash: control back at tick 225 +-2", abs(sl["control"] - 225) <= 2 and abs(sl["x"]) < 0.01,
              f"tick {sl['control']}, x {sl['x']:.3f} m")
        check("solid object: 200 km/h thrown, 100 km/h slide, none below 60 km/h",
              (c["hit200"], c["hit100"], c["hit59"], c["hit30"]) == ("thrown", "slide", "none", "none"),
              f"200: {c['hit200']}, 100: {c['hit100']}, 59: {c['hit59']}, 30: {c['hit30']}")
        check("rider ahead: closing 100 km/h slide, 50 km/h no crash, 0.8 m to the side no crash",
              (c["ram"], c["touch"], c["side"]) == ("slide", "none", "none"), f"{c['ram']}, {c['touch']}, {c['side']}")
        check("crash parts stay in view at 60-324 km/h (not behind the player's spot, >= 2.5 m ahead at rest)",
              c["behind"] > -0.5 and c["rest"] >= 2.5, f"lowest {c['behind']:.2f} m, at rest {c['rest']:.2f} m ahead")
        check("slide wobbles and goes down at the player's spot, 6 ticks per side",
              c["spot"] < 0.01 and c["hold"] >= 6, f"off the spot {c['spot']:.3f} m, shortest hold {c['hold']} ticks")
        check("crash choreography smooth and on or above the road", c["worst"] <= 1 and c["low"] >= 0,
              f"largest step {c['worst']:.2f} of (impact speed per tick + 0.5 m), lowest height {c['low']} m")
        # drawn as two sprites, and frames for the owner
        fresh()
        page.evaluate("demo.step(300)")
        page.evaluate(SETUP_FLAT)
        page.evaluate("game.local.v = 231 / 3.6; demo.crash('thrown')")
        parts, t = [], 1
        for kind, ticks in (("thrown", (4, 18, 30, 45, 70, 110, 170, 270)), ("slide", (6, 30, 44, 50, 70, 100, 150, 200))):
            if kind == "slide":
                page.evaluate(SETUP_FLAT)
                page.evaluate("game.local.v = 120 / 3.6; demo.crash('slide')")
                t = 1
            for tick in ticks:
                page.evaluate(f"demo.step({tick - t})")
                t = tick
                save(grab(page, {}), f"crash_{kind}_{tick:03d}")
                parts.append(page.evaluate("Render.crashes.map(c => c.part + c.frame).join(' ')"))
        check("crash drawn as two sprites", sum(len(p.split()) == 2 for p in parts) >= 12, f"{parts}")
        # determinism with a crash in the run (crashat=20 forces a thrown crash in autoplay)
        finals = []
        for run in range(2):
            page.goto(URL + "&crashat=20")
            page.wait_for_function("window.demo && window.demo.ready === true", timeout=30000)
            seen = 0
            for _ in range(40):
                page.evaluate("demo.step(60)")
                seen = max(seen, page.evaluate("game.local.crash"))
            finals.append(page.evaluate("JSON.stringify([Sim.snapshot(game), game.local.crash_v, game.local.crash_z0])"))
        check("determinism with a crash in the run", finals[0] == finals[1] and seen > 0, f"crash seen {seen > 0}, {len(finals[0])} chars")
        for seed in (1, 7, 42, 99):
            for at in (None, 15):
                a = page.evaluate(AUTOPLAY, [seed, at])
                check(f"autoplay seed {seed}{' crashat=15' if at else ''} clears the 3 courses without crashing",
                      a["goals"] == 3 and a["timeups"] == 0 and a["crashes"] == 0,
                      f"seconds left at checkpoints and goals {a['cps']}, crashes {a['crashes']}")

        # 6. URL parameters.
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

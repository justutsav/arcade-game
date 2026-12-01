// Simulation: one game state object plus step(). No DOM, no clock, no Math.random: deterministic for a given seed.
// Riders follow CONTRACT.md section 7: { skin, kind, z, x, v, lean, brake } (+ private fields for the sim).
// Riders of kind "remote" are never moved here: the LAN client writes their state.
(function (root) {
  'use strict';
  const Track = root.Track || require('./track.js');
  const DT = 1 / 60;
  const KMH = 1 / 3.6;

  // Handling constants that are not in road.json. All guessed, not confirmed: tune by feel.
  const BRAKE = 80 * KMH;        // braking deceleration, m/s per s
  const COAST = 15 * KMH;        // no throttle (and the slow-down after a boost ends)
  const BOOST_ACCEL = 20 * KMH;  // acceleration while boosting above max_kmh
  const BOOST_MIN = 270 * KMH;   // boost works only above this speed (task brief)
  const OFFROAD_V = 100 * KMH;   // off the road the bike slows down to this
  const OFFROAD_DECEL = 120 * KMH;
  const RAM_DX = 0.68;           // a ram needs the bikes to overlap: lean_C0 is 32 px wide at PPM 47.166 (0.678 m)
  const STEER_K = 0.08;          // sideways speed at full lean = STEER_K * v (6.2 m/s at 280 km/h)
  const HOLD_FRACTION = 0.95;    // full lean beats the drift of the hardest curve at max speed by 1/0.95
  const LANE_X = 2.5;            // AI and autopilot lane centres, metres from the road centre
  const SPACING = 80;            // AI start spacing, metres (guessed): an overtake every few seconds
  const AP_ON = 0.45, AP_OFF = 0.3, AP_MIN_TICKS = 10;  // autopilot: full lean from this need, release below, min hold
  const RECYCLE_BEHIND = 150;    // an AI rider this far behind the local rider re-enters 250 m + up to SPACING x count ahead

  // Seeded generator (mulberry32). State lives in the game object so a run can be repeated exactly.
  function rand(g) {
    let t = (g.rng = (g.rng + 0x6D2B79F5) >>> 0);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  // ---------- crash (CONTRACT.md 7 "Crash state"; numbers: the `crash` block of road.json) ----------
  // Pure functions of (kind, ticks since impact t, speed at impact v0 in m/s), shared by the sim, render.js and net.js.

  // v(t) = v0 * (1 - t / stop_ticks) ^ stop_exponent, 0 from stop_ticks on.
  function crashSpeed(C, v0, t) { return t >= C.stop_ticks ? 0 : v0 * Math.pow(1 - t / C.stop_ticks, C.stop_exponent); }

  // Metres the rider's own point (and the camera) covers from the impact: the integral of crashSpeed.
  function crashTravel(C, v0, t) {
    const S = C.stop_ticks, e = C.stop_exponent + 1;
    return v0 * S * DT / e * (1 - Math.pow(1 - Math.min(t, S) / S, e));
  }

  const smooth = u => (u = clamp(u, 0, 1)) * u * (3 - 2 * u);

  // The choreography of both sprites. For `rider` and `bike`: dz metres ahead of the impact point, side metres
  // towards the road centre, h metres above the road, frame (crash_rider_<n> / crash_bike_<n>; 0 = not drawn on its
  // own), lean (not null: draw the whole rider's lean frame of that step instead) and shadow (draw a ground shadow).
  // Each part keeps pace with the camera (crashTravel) and eases out to `*_ahead_m` beyond the player spot by its rest
  // tick, so it stays in view at every impact speed; the ease starts with zero slope, so the start speed is v0.
  function crashPose(data, kind, t, v0) {
    const C = data.road.crash, K = C[kind], N = data.poses.steps_per_side, cam = crashTravel(C, v0, t);
    if (kind === 'slide') {
      // wobbling and going down at the player spot, then the two pieces slide apart to rest ahead of it
      const fall = K.wobble_ticks, down = fall + K.fall_ticks / 2, slid = fall + K.fall_ticks, T = slid + K.slide_ticks;
      const out = smooth((t - slid) / (T - slid));
      const lean = t < fall ? (Math.floor((t - 1) / 6) % 2 ? -1 : 1) : t < down ? -N : null;
      return {
        rider: { dz: cam + K.rider_ahead_m * out, side: 0, h: 0,
          frame: lean !== null ? 0 : t < slid ? 6 : t < T ? 6 + Math.floor((t - slid) / 6) % 2 : 8, lean: null, shadow: false },
        bike: { dz: cam + K.bike_ahead_m * out, side: 0, h: 0, frame: lean !== null ? 0 : t < T ? 5 : 6, lean, shadow: lean !== null },
      };
    }
    const A = K.airborne_ticks, u = Math.min(t, A) / A, air = t < A, spin = 2 + Math.floor((t - 6) / 5) % 3;
    const part = (aheadM, restT, peak, frame) => {
      const f = smooth(t / restT), h = air ? 4 * peak * u * (1 - u) : 0;
      return { dz: cam + aheadM * f, side: K.sideways_m * f, h, frame, lean: null, shadow: h > 0 };
    };
    return {
      rider: part(K.rider_ahead_m, K.rider_rest_tick, K.rider_peak_m,
        t < 6 ? 1 : air ? spin : t < A + 8 ? 5 : t < K.rider_rest_tick ? 6 + Math.floor((t - A - 8) / 6) % 2 : 8),
      bike: part(K.bike_ahead_m, K.bike_rest_tick, K.bike_peak_m, t < 6 ? 1 : air ? spin : t < K.bike_rest_tick ? 5 : 6),
    };
  }

  // Starts a crash on rider r now: this tick is tick 1 after the impact.
  function startCrash(g, r, kind) {
    const C = g.data.road.crash;
    Object.assign(r, { crash: 1, crash_kind: kind, crash_v: r.v, crash_x0: r.x, crash_z0: r.z - crashTravel(C, r.v, 1),
      lean: 0, hold: 0, brake: false, boost: false });
    r.v = crashSpeed(C, r.crash_v, 1);
  }

  // One tick of a crash: input ignored; the rider's point (the camera) runs on along the road while the speed falls,
  // then slides sideways back to the road centre in the last return_ticks; control comes back at total_ticks.
  function crashStep(g, r) {
    const C = g.data.road.crash, K = C[r.crash_kind], t = ++r.crash;
    if (t >= K.total_ticks) {
      Object.assign(r, { crash: 0, x: 0, v: 0, lean: 0, hold: 0, brake: false, boost: false, brakeT: 0, ap: 0, apT: 0 });
      return;
    }
    const z = Math.min(r.crash_z0 + crashTravel(C, r.crash_v, t), g.course.endZ);
    g.heading += segAt(g, r.z).curve * (z - r.z) / g.road.segment_m;
    r.z = z;
    r.v = crashSpeed(C, r.crash_v, t);
    r.x = r.crash_x0 * clamp((K.total_ticks - t) / K.return_ticks, 0, 1);
  }

  function create(data, opts) {
    const road = data.road;
    const N = data.poses.steps_per_side;
    const kappaMax = road.road.curve_max_deg_per_segment * Math.PI / 180 / road.road.segment_m;
    const g = {
      data, road: road.road, cam: road.camera, pl: road.player, N,
      // computed: drift per v^2*kappa so that full lean holds the hardest curve at max_kmh
      driftK: STEER_K * HOLD_FRACTION / (road.player.max_kmh * KMH * kappaMax),
      skins: ['player'].concat(data.palette.rivals.map(r => r.id)),
      styles: Object.fromEntries(data.palette.rivals.map(r => [r.id, r.style])),
      rng: (opts.seed >>> 0) || 1,
      autoplay: !!opts.autoplay, localSkin: opts.rider || 'player',
      tick: 0, mode: 'title', modeT: 0, courseIndex: 0, course: null, riders: [], local: null,
      timer: 0, raceT: 0, score: 0, best: 0,  // shortcut: best score lives for this page only
      heading: 0, msg: null, card: null, result: null, done: false,
      stats: { lean: {}, topKmh: 0, checkpoints: 0, courses: 0 },
    };
    const ci = data.tracks.findIndex(t => t.id === opts.course);
    loadCourse(g, ci < 0 ? 0 : ci);
    return g;
  }

  function loadCourse(g, index) {
    const track = g.data.tracks[index];
    const { segments, length_m } = Track.expand(track, g.road);
    // Run-out after the goal so the road keeps drawing while the rider rolls out.
    const last = segments[segments.length - 1];
    for (let i = 0; i < g.road.draw_segments + 300; i++) {
      const n = segments.length;
      segments.push({ index: n, curve: 0, y0: last.y1, y1: last.y1, band: Math.floor(n / g.road.band_segments) % 2,
        checkpoint: false, goal: false, sprites: [] });
    }
    g.courseIndex = index;
    g.course = {
      track, segments, goalZ: length_m, endZ: segments.length * g.road.segment_m - 1,
      theme: g.data.palette.themes.find(t => t.id === track.theme),
      checkpointsZ: (track.checkpoints || []).map(i => i * g.road.segment_m),
      bonus: track.checkpoint_bonus_s == null ? 30 : track.checkpoint_bonus_s,
    };
    g.heading = 0;
    g.local = { skin: g.localSkin, kind: 'local', z: g.cam.player_z_m + 1, x: 0, v: 0, lean: 0, brake: false, crash: 0,
      hold: 0, laneX: -LANE_X, brakeT: 0, cool: 0, boost: false };
    g.riders = [g.local];
    const rv = track.rivals || { count: 0, min_kmh: 0, max_kmh: 0 };
    const pool = g.skins.filter(s => s !== g.localSkin);
    for (let i = 0; i < rv.count; i++) {
      const skin = pool[i % pool.length];
      const style = g.styles[skin] || 'steady';
      const v = (rv.min_kmh + (rv.max_kmh - rv.min_kmh) * rand(g)) * KMH;
      const lane = rand(g) < 0.5 ? -1 : 1;
      g.riders.push({ skin, kind: 'ai', z: 60 + (i + 0.5 * rand(g)) * SPACING, x: lane * LANE_X, v, lean: 0, brake: false, crash: 0,
        hold: 0, style, vt: style === 'aggressive' ? v * 1.05 : v, laneX: lane * (LANE_X + (rand(g) - 0.5) * 0.8),
        think: 60 + Math.floor(rand(g) * 180) });
    }
  }

  function setMode(g, mode) { g.mode = mode; g.modeT = 0; }
  function message(g, text, ticks) { g.msg = { text, t: ticks || 90 }; }

  function segAt(g, z) {
    const s = g.course.segments;
    return s[clamp(Math.floor(z / g.road.segment_m), 0, s.length - 1)];
  }

  // One lean step at a time, with the hold times of road.json (enter 2 then 3 ticks, exit 3 then 2).
  function leanTowards(g, r, target) {
    if (r.hold > 0 && --r.hold > 0) return;
    if (target === r.lean) return;
    const next = r.lean + Math.sign(target - r.lean);
    r.hold = Math.abs(next) > Math.abs(r.lean)
      ? g.pl.lean_enter_hold_ticks[Math.abs(next) - 1] || 0
      : g.pl.lean_exit_hold_ticks[g.N - Math.abs(r.lean)] || 0;
    r.lean = next;
  }

  // Lean step that holds a line on this segment while moving sideways at vx (m/s): same physics as the local rider.
  // Hysteresis: keep the current step until the need is more than 0.35 step past a rounding boundary (no flicker).
  function leanFor(g, v, seg, vx, cur) {
    if (v < 1) return 0;
    const need = (g.driftK * v * v * seg.curve / g.road.segment_m + vx) / (STEER_K * v) * g.N;
    return Math.abs(need - cur) > 0.85 ? clamp(Math.round(need), -g.N, g.N) : cur;
  }

  // Local rider physics. c = { steer -1..1, throttle, brake, boost }.
  function rideLocal(g, r, c) {
    if (r.crash) return crashStep(g, r);
    const P = g.pl, vmax = P.max_kmh * KMH, vboost = P.boost_kmh * KMH;
    const seg = segAt(g, r.z);
    const off = Math.abs(r.x) > g.road.half_width_m;
    r.brake = !!c.brake;
    r.boost = !!(c.boost && c.throttle && !c.brake && r.v >= BOOST_MIN && !off);
    if (c.brake) r.v = Math.max(0, r.v - BRAKE * DT);
    else if (c.throttle) {
      const cap = r.boost ? vboost : vmax;
      if (r.v < cap) r.v = Math.min(cap, r.v + (r.boost ? BOOST_ACCEL : (P.accel_v_inf_kmh * KMH - r.v) / P.accel_tau_s) * DT);
      else r.v = Math.max(cap, r.v - COAST * DT);
    } else r.v = Math.max(0, r.v - COAST * DT);
    if (off && r.v > OFFROAD_V) r.v = Math.max(OFFROAD_V, r.v - OFFROAD_DECEL * DT);

    leanTowards(g, r, clamp(Math.round(c.steer * g.N), -g.N, g.N));
    const steer = (r.lean / g.N) * STEER_K * r.v;
    const drift = g.driftK * r.v * r.v * seg.curve / g.road.segment_m;  // outward: + curve (right) pushes left
    r.x = clamp(r.x + (steer - drift) * DT, -g.road.half_width_m - 12, g.road.half_width_m + 12);
    const dz = r.v * DT;
    g.heading += seg.curve * dz / g.road.segment_m;
    r.z = Math.min(r.z + dz, g.course.endZ);
    if (r.cool > 0) r.cool--;
    else bumps(g, r);
  }

  // Touching another rider costs speed; solid scenery costs a lot and pushes the rider back towards the road.
  // Hard hits start a crash (road.json `crash`): solid scenery from slide_min_kmh, running into a rider ahead at
  // ram_closing_kmh or more. A crashed rider cannot be hit.
  // shortcut: only the local rider collides (AI riders pass through each other and scenery and never crash), boxes from atlas w/ppm.
  function bumps(g, r) {
    const C = g.data.road.crash;
    for (const o of g.riders) {
      if (o === r || o.crash || Math.abs(o.z - r.z) > 1.8 || Math.abs(o.x - r.x) > 0.9) continue;
      if (o.z > r.z && Math.abs(o.x - r.x) <= RAM_DX && r.v - o.v >= C.ram_closing_kmh * KMH) return startCrash(g, r, 'slide');
      r.v = Math.min(r.v, o.v) * 0.85;
      r.x += (r.x >= o.x ? 1 : -1) * 0.5;
      if (r.z < o.z) r.z = Math.max(0, o.z - 1.8);
      r.cool = 30;
      return;
    }
    const hw = g.road.half_width_m, frames = (g.data.atlases.roadside || {}).frames || {};
    const i0 = Math.floor(r.z / g.road.segment_m);
    for (let i = i0; i <= i0 + 1; i++) {
      for (const s of (g.course.segments[i] || { sprites: [] }).sprites) {
        const f = frames[s.object];
        const half = f ? f.w / 2 / f.ppm : 0.5, d = Math.abs(r.x - s.x);
        // an object spanning the road (gantry, arch) is solid only at its legs, the outer 1 m of each side
        const hit = half > Math.abs(s.x) + hw ? d > half - 1 && d < half + 0.3 : d < half + 0.3;
        if (!hit) continue;
        if (r.v >= C.slide_min_kmh * KMH) return startCrash(g, r, r.v >= C.thrown_min_kmh * KMH ? 'thrown' : 'slide');
        r.v *= 0.35;
        r.x -= Math.sign(r.x) * 1.2;
        r.cool = 30;
        return;
      }
    }
  }

  // The nearest rider ahead within range metres whose x (or, with aim, the lane an AI rider is heading for) is within width.
  function aheadOf(g, r, range, x, width, aim) {
    let best = null;
    for (const o of g.riders) {
      const dz = o.z - r.z, ox = aim && o.laneX !== undefined && Math.abs(o.laneX - x) < Math.abs(o.x - x) ? o.laneX : o.x;
      if (o === r || o.crash || dz <= 0 || dz > range || Math.abs(ox - x) > width) continue;
      if (!best || dz < best.z - r.z) best = o;
    }
    return best;
  }

  function laneClear(g, r, x) {
    for (const o of g.riders) if (o !== r && !o.crash && o.z - r.z > -6 && o.z - r.z < 30 && Math.abs(o.x - x) < 1.6) return false;
    return true;
  }

  // AI rider: keeps its own speed, changes lanes by riding style (palette.json), never drifts off the road.
  function rideAI(g, r) {
    const seg = segAt(g, r.z);
    if (--r.think <= 0) {
      r.think = 90 + Math.floor(rand(g) * 180);
      if (r.style === 'weaver' || (r.style === 'aggressive' && rand(g) < 0.3)) {
        const nx = -Math.sign(r.laneX || 1) * (LANE_X + (rand(g) - 0.5) * 1.2);
        if (laneClear(g, r, nx)) r.laneX = nx;
      }
    }
    let vt = r.vt;
    const look = r.style === 'aggressive' ? 30 : 18;
    const blocker = aheadOf(g, r, look, r.x, 1.6);
    if (blocker && blocker.v < r.v) {
      const nx = -Math.sign(r.laneX || 1) * LANE_X;
      if (r.style !== 'steady' || blocker.z - r.z < 10) {
        if (laneClear(g, r, nx)) r.laneX = nx;
        else vt = Math.min(vt, blocker.v);
      } else vt = Math.min(vt, blocker.v);
    }
    r.brake = r.v > vt + 2 * KMH;
    if (r.brake) r.v = Math.max(vt, r.v - BRAKE * DT);
    else r.v = Math.min(vt, r.v + (g.pl.accel_v_inf_kmh * KMH - r.v) / g.pl.accel_tau_s * DT);
    const vxMax = r.style === 'weaver' ? 3 : 2;
    const vx = clamp((r.laneX - r.x) * 1.5, -vxMax, vxMax);
    r.x += vx * DT;
    leanTowards(g, r, leanFor(g, r.v, seg, vx, r.lean));
    r.z = Math.min(r.z + r.v * DT, g.course.endZ);
  }

  // The computer rider used for the attract mode and ?autoplay=1: follows the road, overtakes, brakes, boosts.
  function autopilot(g, r) {
    const seg = segAt(g, r.z);
    // a rider in our path or in the lane we are heading for, or a weaver heading into either, counts too
    const blocker = aheadOf(g, r, 60, r.x, 1.8, true) || aheadOf(g, r, 60, r.laneX, 1.6, true);
    let stuck = false;
    if (blocker) {
      // change lanes only when the rider ahead is in the chosen lane (flipping every tick let a weaver be rammed)
      const nx = -Math.sign(r.laneX) * LANE_X, inLane = Math.abs(blocker.x - r.laneX) < 1.6 ||
        (blocker.laneX !== undefined && Math.abs(blocker.laneX - r.laneX) < 1.6);
      if (inLane && laneClear(g, r, nx)) r.laneX = nx;
      // still in its lane, or not past it yet: brake when the gap is about to be too short to match its speed
      const dv = r.v - blocker.v;
      stuck = (inLane && r.laneX !== nx || Math.abs(blocker.x - r.x) < 1.2) &&
        dv > 0 && dv * dv / (2 * BRAKE) > blocker.z - r.z - 10;
    }
    let maxCurve = 0, bendSign = 0, straight = true;
    for (let d = 0; d < 110; d += 5) {
      const cs = segAt(g, r.z + d).curve, c = Math.abs(cs) * 180 / Math.PI;
      if (d >= 40 && d <= 90 && c > maxCurve) { maxCurve = c; bendSign = Math.sign(cs); }
      if (c > 0.25) straight = false;  // boost holds the line up to about 0.38 deg/segment (computed: 0.44 x 280/324)
    }
    // racing line: outside lane before a bend, cut to the inside in it (the sideways move shows the full lean)
    if (!blocker) {
      const here = seg.curve * 180 / Math.PI;
      const want = Math.abs(here) > 0.15 ? Math.sign(here) : Math.abs(here) < 0.05 && maxCurve > 0.2 ? -bendSign : 0;
      if (want && Math.sign(r.laneX) !== want && laneClear(g, r, want * LANE_X) && !aheadOf(g, r, 60, want * LANE_X, 1.6, true)) {
        r.laneX = want * LANE_X;
      }
    }
    if (r.brakeT > 0) r.brakeT--;
    else if (maxCurve > 0.3 && r.v > 265 * KMH && rand(g) < 0.03) r.brakeT = 12 + Math.floor(rand(g) * 18);
    else if (stuck) r.brakeT = 4;
    // never ram: brake hard once the gap to a rider in our path or target lane (or heading into it) is only just long
    // enough to bring the closing speed down to 20 km/h under ram_closing_kmh
    const safe = (g.data.road.crash.ram_closing_kmh - 20) * KMH;
    for (const x of [r.x, r.laneX]) {
      const o = aheadOf(g, r, 60, x, 1.2, true), ex = o ? r.v - o.v - safe : 0;
      if (ex > 0 && ex * (safe + ex / 2) / BRAKE > o.z - r.z - 4) r.brakeT = Math.max(r.brakeT, 1);
    }
    const vxMax = r.v < 100 * KMH ? 0.03 * r.v : 99;  // no full lean at walking pace (need stays below AP_ON)
    const vx = clamp((r.laneX - r.x) * 1.2, -vxMax, vxMax);
    const need = r.v < 1 ? 0 : (g.driftK * r.v * r.v * seg.curve / g.road.segment_m + vx) / (STEER_K * r.v);
    // Digital steering like a keyboard player: full lean or upright, with hysteresis and a minimum time per state.
    r.apT = (r.apT || 0) + 1;
    const s = r.ap || 0;
    let ns = s;
    if (s === 0 ? Math.abs(need) >= AP_ON : s * need < AP_OFF) ns = Math.abs(need) >= AP_ON ? Math.sign(need) : 0;
    if (ns !== s && r.apT >= AP_MIN_TICKS) { r.ap = ns; r.apT = 0; }
    return { steer: r.ap || 0, throttle: r.brakeT === 0, brake: r.brakeT > 0, boost: straight };
  }

  function rideAll(g, control) {
    const L = g.local;
    for (const r of g.riders) {
      if (r.kind === 'ai' && r.z < L.z - RECYCLE_BEHIND && L.z < g.course.goalZ - 600) {
        r.z = L.z + 250 + rand(g) * SPACING * (g.riders.length - 1);  // keep the start density
        r.laneX = (rand(g) < 0.5 ? -1 : 1) * LANE_X;
        r.x = r.laneX;
      }
      if (r.kind === 'ai') rideAI(g, r);
      else if (r.kind === 'local') rideLocal(g, r, control);
    }
  }

  function startCourse(g, index) {
    loadCourse(g, index);
    g.timer = g.course.track.time_limit_s;
    g.raceT = 0;
    g.card = { text: `COURSE ${index + 1}  ${g.course.track.name.toUpperCase()}`, t: 150 };
    setMode(g, 'countdown');
  }

  // inp = { steer -1..1, throttle, brake, boost, enter (one-shot), course (one-shot index or null) }
  function step(g, inp) {
    g.tick++; g.modeT++;
    if (g.msg && --g.msg.t <= 0) g.msg = null;
    if (g.card && --g.card.t <= 0) g.card = null;
    const L = g.local;
    const control = L.crash ? {} : g.autoplay || g.mode !== 'race' ? autopilot(g, L) : inp;  // a crash ignores input

    switch (g.mode) {
      case 'title':
        if (inp.course != null && g.data.tracks[inp.course]) loadCourse(g, inp.course);
        // LAN play (g.lan, set by net.js): the server starts races, never Enter or the attract timer
        if (!g.lan && (inp.enter || (g.autoplay && g.modeT > 150))) { g.score = 0; g.done = false; startCourse(g, g.courseIndex); break; }
        rideAll(g, control);
        if (L.z > g.course.goalZ - 200) loadCourse(g, g.courseIndex);  // attract loops the course
        break;
      case 'countdown':
        if (g.modeT >= 180) { setMode(g, 'race'); message(g, 'GO!', 60); }
        break;
      case 'race': {
        const z0 = L.z;
        rideAll(g, control);
        g.timer = Math.max(0, g.timer - DT);
        g.raceT += DT;
        if (!L.crash) g.score += L.v * DT * 10;  // frozen during a crash
        for (const cz of g.course.checkpointsZ) {
          if (z0 < cz && L.z >= cz) {
            g.timer += g.course.bonus;
            g.stats.checkpoints++;
            message(g, `CHECKPOINT +${g.course.bonus}`, 90);
          }
        }
        const kmh = L.v * 3.6;
        g.stats.topKmh = Math.max(g.stats.topKmh, kmh);
        g.stats.lean[L.lean] = (g.stats.lean[L.lean] || 0) + 1;
        if (L.z >= g.course.goalZ) {
          g.score += Math.round(g.timer) * 1000;
          g.result = { goal: true, time: g.raceT };
          message(g, 'GOAL', 150);
          setMode(g, 'goal');
        } else if (g.timer <= 0) {
          g.result = { goal: false, time: g.raceT };
          message(g, 'TIME UP', 150);
          setMode(g, 'timeup');
        }
        break;
      }
      case 'goal':
      case 'timeup':
        rideAll(g, g.mode === 'goal' ? control : { steer: control.steer, throttle: false, brake: false, boost: false });
        if (g.modeT >= 150 && !g.lan) setMode(g, 'results');  // LAN: keep riding until the server's results
        break;
      case 'results':
        if (g.modeT >= 210 || (inp.enter && g.modeT > 30)) {
          g.best = Math.max(g.best, Math.round(g.score));
          g.stats.courses++;
          if (g.result.goal && g.courseIndex + 1 < g.data.tracks.length) startCourse(g, g.courseIndex + 1);
          else { loadCourse(g, 0); setMode(g, 'title'); if (g.autoplay) g.done = true; }
        }
        break;
    }
  }

  // A key press during autoplay hands the bike to the player.
  function takeOver(g) { g.autoplay = false; }

  // Plain snapshot for determinism checks and the LAN client.
  function snapshot(g) {
    return { tick: g.tick, mode: g.mode, course: g.courseIndex, timer: g.timer, score: g.score, rng: g.rng,
      riders: g.riders.map(r => ({ skin: r.skin, kind: r.kind, z: r.z, x: r.x, v: r.v, lean: r.lean, brake: r.brake })) };
  }

  const Sim = { create, step, takeOver, snapshot, segAt, loadCourse, startCourse, DT,
    crashPose, crashSpeed, crashTravel, startCrash };
  if (typeof module !== 'undefined' && module.exports) module.exports = Sim;
  else root.Sim = Sim;
})(typeof window !== 'undefined' ? window : globalThis);

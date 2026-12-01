// demo/showcase.html: a scripted sprite showcase (about 85 s) on the internal 320 x 224 canvas, shown at 4x.
// Every frame is a pure function of the tick number t, so capture (CONTRACT section 6) is deterministic:
// with ?capture=1 only demo.step(n) moves time; otherwise a 60 Hz loop does. Click = pause, R = restart.
(function () {
  'use strict';
  const V = window.Viewer, P = V.P, R = V.R, POSE = V.POSE, W = V.W, H = V.H;
  const canvas = document.getElementById('c'), ctx = canvas.getContext('2d');
  const capture = new URLSearchParams(location.search).get('capture') === '1';
  const sec = s => Math.round(s * 60), T = P.themes, MPS = 55.6 / 60; // 200 km/h in metres per tick
  const U = s => String(s).toUpperCase();

  // ---- drawing bits -----------------------------------------------------------------------------------------------
  function bar(title, sub, color) { // two text lines on a panel at the top, clear of the riders
    ctx.fillStyle = P.hud.panel; ctx.fillRect(0, 0, W, 23);
    ctx.fillStyle = color || P.hud.accent; ctx.fillRect(0, 23, W, 1);
    V.text(ctx, title, W / 2, 3, { align: 'center' });
    if (sub) V.text(ctx, sub, W / 2, 13, { align: 'center', color: color || P.hud.accent });
  }
  function card(x, y, w, h) { // centred panel with an accent frame
    ctx.fillStyle = P.hud.accent; ctx.fillRect(x - 2, y - 2, w + 4, h + 4);
    ctx.fillStyle = P.hud.panel; ctx.fillRect(x, y, w, h);
  }
  const player = (frame, brake, theme, dist) => {
    V.scene(ctx, theme.id, { dist });
    V.rider(ctx, { skin: 'player', frame, brake, sx: W / 2, sy: V.PLAYER_ROW, ppm: V.PPM });
  };
  const sweep = V.sweep();

  // ---- scenes: [seconds, draw(lt)] where lt = ticks since the scene started ------------------------------------------
  const STEPS = ['lean_C0', 'lean_L1', 'lean_L2', 'lean_L3', 'lean_C0', 'lean_R1', 'lean_R2', 'lean_R3'];
  const STEP_NAME = f => f === 'lean_C0' ? 'UPRIGHT' : `${f[5] === 'L' ? 'LEFT' : 'RIGHT'} ${f[6]}${f[6] == POSE.steps_per_side ? ' (FULL LEAN)' : ''}`;
  const scenes = [
    [3, lt => {
      V.scene(ctx, T[0].id, { dist: lt * MPS });
      card(8, 52, 304, 120);
      V.text(ctx, U(P.title).slice(0, Math.floor(lt / 5) + 1), W / 2, 72, { align: 'center', scale: 3 });
      V.text(ctx, 'SPRITE SHOWCASE', W / 2, 118, { align: 'center' });
      V.text(ctx, 'RIDERS - ROADS - SCENERY', W / 2, 140, { align: 'center', color: P.hud.accent });
    }],
    [3, lt => { player('lean_C0', false, T[0], lt * MPS); bar('THE PLAYER', `${P.player.name} #${P.player.number}, STEADY AND UPRIGHT`); }],
    [STEPS.length * 70 / 60, lt => {
      const f = STEPS[Math.floor(lt / 70)], box = POSE.targets.steps[Math.abs(V.leanOf(f))];
      player(f, false, T[0], lt * MPS);
      bar(STEP_NAME(f), `${f.replace('lean_', 'FRAME ')}, TARGET BOX ${box.bbox_w} X ${box.bbox_h} PX`);
    }],
    [6, lt => {
      player(V.frameAt(sweep, lt), false, T[0], lt * MPS);
      bar('LEAN SWEEP', `ENTER ${R.player.lean_enter_hold_ticks.join('+')} TICKS, EXIT ${R.player.lean_exit_hold_ticks.join('+')} TICKS`);
    }],
    [4, lt => {
      const ph = Math.floor(lt / 60), on = ph > 0, f = ['lean_C0', 'lean_C0', 'lean_L2', 'lean_R2'][ph];
      player(f, on, T[1], lt * MPS);
      bar('BRAKE LIGHT', on ? 'ON' : 'OFF');
    }],
    [7 * 60 / 60, lt => {
      const i = Math.floor(lt / 60), s = V.skins[i];
      V.scene(ctx, T[2].id, { dist: lt * MPS });
      V.skins.forEach((k, j) => {
        const sx = 24 + j * (W - 48) / 6;
        V.rider(ctx, { skin: k.id, frame: 'lean_C0', sx, sy: 196, ppm: V.PPM });
        V.text(ctx, k.number, sx, 202, { align: 'center', color: j === i ? P.hud.text : P.hud.accent });
      });
      const ax = 24 + i * (W - 48) / 6;
      ctx.fillStyle = P.global.outline; for (let r = 0; r < 5; r++) ctx.fillRect(Math.round(ax) - 5 + r, 118 + r, 11 - 2 * r, 1);
      ctx.fillStyle = P.hud.text; for (let r = 0; r < 3; r++) ctx.fillRect(Math.round(ax) - 3 + r, 119 + r, 7 - 2 * r, 1);
      bar(`#${s.number} ${s.name}`, s.style === 'player' ? 'THE PLAYER' : 'STYLE: ' + s.style);
    }],
    [5, lt => {
      V.scene(ctx, T[1].id, { dist: lt * MPS });
      const near = [4.5, 5.5, 7, 9, 12, 16, 22], x = [-2.7, 2.7, -2.7, 2.7, -2.7, 2.7, 0];
      near.map((z0, i) => ({ i, z: z0 * (1 + 3 * (0.5 - 0.5 * Math.cos(2 * Math.PI * lt / 300))) })).sort((a, b) => b.z - a.z).forEach(({ i, z }) => {
        const p = V.proj(x[i], z);
        V.rider(ctx, { skin: V.skins[i].id, frame: V.frameAt(sweep, lt + i * 37), sx: p.sx, sy: p.sy, ppm: p.ppm, variant: 'auto' });
      });
      bar('DISTANT RIDERS', 'SMALLER ART FOR SMALLER SIZES');
    }],
    [6, lt => { // one rider turning through the 5 side views (CONTRACT 3.1 "Side views")
      const i = Math.floor(lt / 72), view = V.VIEWS[i];
      V.scene(ctx, T[0].id, { dist: lt * MPS });
      V.rider(ctx, { skin: 'player', frame: 'lean_C0', view, sx: W / 2, sy: V.PLAYER_ROW, ppm: V.PPM });
      bar('SIDE VIEWS', view === 0 ? 'REAR VIEW, 0 DEGREES' : `${view} DEGREES: THE BIKE'S ${view > 0 ? 'LEFT' : 'RIGHT'} SIDE SHOWS`);
    }],
    [4, lt => { // upright rider, the tyre alternates every tread_phase_m metres; speed ramps 20 to 280 km/h
      const n = 240, kmh = 20 + 260 * lt / n, z = (20 * lt + 130 * lt * lt / n) / 3.6 / 60, B = V.treadB(z);
      V.scene(ctx, T[1].id, { dist: lt * MPS });
      V.rider(ctx, { skin: 'player', frame: 'lean_C0', sx: W / 2, sy: V.PLAYER_ROW, ppm: V.PPM, tread: B });
      ctx.imageSmoothingEnabled = false;
      card(196, 44, 112, 112);
      ctx.drawImage(canvas, W / 2 - 14, 196, 28, 28, 196, 44, 112, 112); // the rear tyre at 4x
      V.text(ctx, '4X', 302, 146, { align: 'right' });
      bar('TURNING TYRE', `${Math.round(kmh)} KM/H, PATTERN ${B ? 'B' : 'A'}, EVERY ${R.player.tread_phase_m} M`);
    }],
    ...[['RIDER', 'crash_rider_', R.crash.rider_poses], ['BIKE', 'crash_bike_', R.crash.bike_poses]].map(([who, prefix, n]) => [n * 36 / 60, lt => {
      const i = Math.floor(lt / 36) + 1, key = `player/${prefix}${i}`, sx = W / 2, sy = 176;
      V.scene(ctx, T[1].id, { dist: 0 });
      V.draw(ctx, 'fx/shadow_crash', sx, sy, V.PPM);
      if (!V.draw(ctx, key, sx, sy, V.PPM)) V.text(ctx, 'NOT BUILT YET', W / 2, 120, { align: 'center', color: P.hud.accent });
      bar(`CRASH: ${who} POSE ${i} OF ${n}`, key.split('/')[1].toUpperCase());
    }]),
    [260 / 60, lt => { // thrown crash on a side-scrolling strip: phase lengths of road.json, pan back not shown
      const t = lt + 1, r = V.crashStrip(ctx, T[2].id, 'player', 'thrown', t, { x: 0, y: 24, w: W, h: H - 24 });
      bar('CRASH: THROWN', `${r.phase.toUpperCase()}, TICK ${t}` + (r.missing.length ? ', NOT BUILT YET' : ''));
    }],
    ...T.map((th, k) => [4.5, lt => {
      const D = lt * 22 / 60, half = R.road.half_width_m, list = [];
      V.scene(ctx, th.id, { dist: D });
      const objs = th.objects.map(o => ({ o, key: `${th.id}/${o.id}`, a: V.find(`${th.id}/${o.id}`) })).filter(e => e.a);
      list.push({ z: 50 - D, key: 'common/gantry', x: 0 }, { z: 80 - D, key: 'common/checkpoint', x: 0 });
      for (let n = 0; objs.length && 12 + n * 14 - D < 160; n++) {
        const e = objs[n % objs.length], f = e.a.f;
        list.push({ z: 12 + n * 14 - D, key: e.key, x: (n % 2 ? 1 : -1) * (half + 1.5 + f.w / f.ppm / 2), e });
      }
      list.filter(s => s.z >= 2.5).sort((a, b) => b.z - a.z).forEach(s => { const p = V.proj(s.x, s.z); V.draw(ctx, s.key, p.sx, p.sy, p.ppm); });
      const cur = list.filter(s => s.e && s.z > 6).sort((a, b) => a.z - b.z)[0];
      bar(th.name, !objs.length ? 'NO ROADSIDE ART YET' : cur ? `${cur.e.o.id.replace(/_/g, ' ')}, ${fmt(cur.e.a.f.w / cur.e.a.f.ppm)} X ${fmt(cur.e.a.f.h / cur.e.a.f.ppm)} M` : th.time_of_day.split(',')[0]);
    }]),
    ...T.map(th => [2.5, lt => {
      V.scene(ctx, th.id, { dist: lt * MPS, bgScroll: lt * 1.2 });
      bar(th.name, 'BACKGROUNDS: FAR AND NEAR LAYERS' + (V.bg[th.id].far || V.bg[th.id].near ? '' : ' (MISSING)'));
    }]),
    [3, lt => {
      V.scene(ctx, T[2].id, { dist: lt * MPS });
      card(8, 44, 304, 136);
      V.text(ctx, U(P.title), W / 2, 58, { align: 'center', scale: 3 });
      [`${V.skins.length} RIDERS`, `${POSE.frames.length} LEAN FRAMES, ${V.VIEWS.length} VIEWS`, 'TURNING TYRE, CRASH', `${T.length} ROADS`].forEach((s, i) => V.text(ctx, s, W / 2, 96 + i * 12, { align: 'center' }));
      V.text(ctx, 'THANKS FOR WATCHING', W / 2, 156, { align: 'center', color: P.hud.accent });
    }],
  ].map(([s, fn]) => ({ n: sec(s), fn }));
  function fmt(n) { return n.toFixed(1); }

  const TOTAL = scenes.reduce((a, s) => a + s.n, 0);
  let t = 0, paused = false;
  function draw() {
    let lt = t;
    for (const s of scenes) { if (lt < s.n) return s.fn(lt); lt -= s.n; }
  }

  V.init().then(() => {
    const demo = window.demo = {
      ready: false, canvas, done: false, total_ticks: TOTAL,
      step(n) { t = Math.min(t + n, TOTAL - 1); draw(); demo.done = t >= TOTAL - 1; },
    };
    draw();
    demo.ready = true;
    if (capture) return; // capture: no loop, no timers
    let last = 0, acc = 0;
    addEventListener('click', () => { paused = !paused; });
    addEventListener('keydown', e => { if (e.key === 'r' || e.key === 'R') { t = 0; demo.done = false; } });
    (function loop(ts) {
      acc += last && !paused ? Math.min(0.1, (ts - last) / 1000) * 60 : 0;
      last = ts;
      const n = Math.floor(acc);
      acc -= n;
      if (n && !demo.done) demo.step(n);
      requestAnimationFrame(loop);
    })(0);
  });
})();

// demo/gallery.html: every asset of the project in one page. Draws what exists now and notes what is missing.
(function () {
  'use strict';
  const V = window.Viewer, G = V.G, P = V.P, POSE = V.POSE;
  const main = document.getElementById('main');
  const S = { speed: 1, brake: false, shadow: true, theme: P.themes[0].id, skin: 'player', tick: 0, vframe: 'lean_C0', turn: false, kmh: 100, tz: 0, crash: { kind: 'thrown', t0: null } };
  const redraw = [], anim = [];
  const reg = fn => { fn(); redraw.push(fn); };

  // ---- tiny DOM helpers ---------------------------------------------------------------------------------------------
  function h(tag, props, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (k === 'style') e.style.cssText = v; else if (k.startsWith('data-')) e.setAttribute(k, v); else e[k] = v;
    }
    e.append(...kids.flat().filter(k => k != null));
    return e;
  }
  const pix = (w, hh, zoom) => {
    const c = h('canvas', { width: w, height: hh, className: 'pix' });
    c.style.width = w * zoom + 'px'; c.style.height = hh * zoom + 'px';
    return c;
  };
  const note = t => h('p', { className: 'note' }, t);
  const nav = document.getElementById('nav');
  function section(id, title, intro) {
    const s = h('section', { id }, h('h2', {}, title), intro ? h('p', { className: 'intro' }, intro) : null);
    main.append(s);
    nav.append(h('a', { href: '#' + id }, title.split(':')[0]));
    return s;
  }
  const fmt = (n, d = 1) => (+n).toFixed(d);
  const frames = POSE.frames, shortName = f => f.replace('lean_', '');

  // ---- header: links and the controls shared by every animation -----------------------------------------------------
  nav.append(h('a', { href: 'index.html' }, 'Play'), h('a', { href: 'showcase.html' }, 'Showcase'), h('a', { href: '../video/' }, 'Videos'));
  const ctl = document.getElementById('controls');
  const speed = h('input', { type: 'range', min: 0, max: 2, step: 0.05, value: 1, oninput: () => { S.speed = +speed.value; speedOut.textContent = fmt(S.speed, 2) + 'x'; } });
  const speedOut = h('span', {}, '1.00x');
  const brake = h('input', { type: 'checkbox', onchange: () => { S.brake = brake.checked; redraw.forEach(f => f()); } });
  const shadow = h('input', { type: 'checkbox', checked: true, onchange: () => { S.shadow = shadow.checked; redraw.forEach(f => f()); } });
  const themeSel = h('select', { onchange: () => { S.theme = themeSel.value; } }, P.themes.map(t => h('option', { value: t.id }, t.name)));
  const skinSel = h('select', { onchange: () => { S.skin = skinSel.value; redraw.forEach(f => f()); } }, V.skins.map(s => h('option', { value: s.id }, `${s.name} (${s.id})`)));
  ctl.append(h('label', {}, 'Speed', speed, speedOut), h('label', {}, brake, 'Brake light'), h('label', {}, shadow, 'Shadow'),
    h('label', {}, 'Stage road', themeSel), h('label', {}, 'Stage rider', skinSel));

  // ---- sections 1 and 2: riders ---------------------------------------------------------------------------------------
  // One crop for every cell, so that all riders line up on the same anchor: union of every rider frame and shadow.
  function cropBox() {
    const keys = [];
    for (const s of V.skins) for (const f of frames) keys.push(`${s.id}/${f}`, `${s.id}/${f}_b`, `fx/shadow_${f}`);
    const u = V.union(keys);
    return u && { l: u.l - 1, t: u.t - 1, w: u.w + 2, h: u.h + 2 };
  }
  // A row of figures: one canvas per frame, drawn at native size and shown at `zoom`.
  function cells(U, skin, list, zoom) {
    const row = h('div', { className: 'cells' });
    for (const fr of list) {
      const c = pix(U.w, U.h, zoom);
      row.append(h('figure', {}, c, h('figcaption', {}, shortName(fr))));
      reg(() => {
        const x = c.getContext('2d');
        x.clearRect(0, 0, c.width, c.height);
        V.rider(x, { skin, frame: fr, brake: S.brake, shadow: S.shadow, sx: -U.l + 0.5, sy: -U.t + 1, ppm: null, shift: false });
      });
    }
    return row;
  }
  const skinTitle = s => `${s.name}, #${s.number}, ${s.style}`;

  function targetTable() {
    const T = POSE.targets, tol = T.tolerance_px;
    let inexact = false;
    const dl = (a, b) => (a >= b ? '+' : '') + (a - b);
    const cell = (box, t) => {
      if (!box) return h('td', {}, 'frame missing');
      inexact = inexact || !box.exact;
      const bad = Math.abs(box.w - t.bbox_w) > tol || Math.abs(box.h - t.bbox_h) > tol;
      return h('td', { className: 'num ' + (bad ? 'bad' : 'ok') }, `${box.w} x ${box.h} (${dl(box.w, t.bbox_w)}, ${dl(box.h, t.bbox_h)})`);
    };
    const rows = T.steps.map(t => {
      const n = t.step, L = V.bbox(`player/lean_${n ? 'L' + n : 'C0'}`), R = V.bbox(`player/lean_${n ? 'R' + n : 'C0'}`);
      const bad = [L, R].some(b => !b || Math.abs(b.w - t.bbox_w) > tol || Math.abs(b.h - t.bbox_h) > tol);
      return h('tr', {}, h('td', {}, n ? 'Step ' + n : 'Upright'), h('td', { className: 'num' }, `${t.bbox_w} x ${t.bbox_h}`), cell(L, t), cell(R, t),
        h('td', { className: bad ? 'bad' : 'ok' }, bad ? 'off target' : 'within ' + tol + ' px'));
    });
    return h('div', {}, h('h4', {}, 'Player box: target vs actual (width x height, px)'),
      h('table', {}, h('tr', {}, ['Pose', 'Target', 'Left frame (diff)', 'Right frame (diff)', 'Result'].map(t => h('th', {}, t))), rows),
      h('p', { className: 'note' }, `Target from poses.json, tolerance ${tol} px. Actual = box of the opaque pixels of the frame, measured in this browser` +
        (inexact ? '; the browser blocks reading pixels on file://, so the atlas rectangle is shown here. Open through http for the true box.' : '.')));
  }

  function riders() {
    const sec = section('riders', 'Riders', 'Lean frames at 4x, anchor at the same pixel in every frame. Shadow and brake light follow the switches in the header.');
    const A = V.atlas.riders;
    if (!A || !A.img) return sec.append(note('Rider atlas (assets/sheets/riders.json + riders.png) is missing: nothing to show yet.'));
    const U = cropBox();
    if (!U) return sec.append(note('Rider atlas has no frames yet.'));

    // animated stage: the real 320 x 224 view, cropped around the player's anchor, at 4x
    const off = document.createElement('canvas');
    off.width = V.W; off.height = V.H;
    const octx = off.getContext('2d'), CROP = { x: 80, y: 112, w: 160, h: 112 };
    const stage = pix(CROP.w, CROP.h, 4), sctx = stage.getContext('2d');
    const seq = V.sweep(), info = h('p', { className: 'note' });
    const side = h('div', {});
    const variants = ['@2', '@4'].map((suffix, i) => {
      const u = V.union(V.skins.flatMap(s => frames.map(f => `${s.id}/${f}${suffix}`)));
      const label = h('h4', {}, `Small size ${suffix} (${['half', 'quarter'][i]} size) at 4x`);
      if (!u) { side.append(label, note(`Missing: no ${suffix} frames in the atlas yet, so distant riders would be scaled down from the full frame.`)); return null; }
      const box = { l: u.l - 12, t: u.t - 12, w: u.w + 24, h: u.h + 24 }, c = pix(box.w, box.h, 4);
      side.append(label, c);
      return { c, box, suffix, ppm: V.PPM / [2, 4][i] };
    });
    anim.push(tick => {
      const fr = V.frameAt(seq, tick);
      V.scene(octx, S.theme, { dist: tick * 0.9 });
      V.rider(octx, { skin: S.skin, frame: fr, brake: S.brake, shadow: S.shadow, sx: V.W / 2, sy: V.PLAYER_ROW, ppm: V.PPM });
      sctx.drawImage(off, CROP.x, CROP.y, CROP.w, CROP.h, 0, 0, CROP.w, CROP.h);
      const lean = Math.abs(V.leanOf(fr));
      info.textContent = `${fr}${S.brake ? ' (braking)' : ''}, tick ${Math.floor(tick)}, contact shift ${POSE.contact_shift_m[lean]} m = ${fmt(POSE.contact_shift_m[lean] * V.PPM)} px`;
      for (const v of variants) if (v) {
        const x = v.c.getContext('2d');
        x.fillStyle = V.theme(S.theme).road_light; x.fillRect(0, 0, v.c.width, v.c.height);
        V.rider(x, { skin: S.skin, frame: fr, brake: S.brake, shadow: S.shadow, sx: -v.box.l + 0.5, sy: -v.box.t + 1, ppm: v.ppm, variant: v.suffix });
      }
    });
    sec.append(h('h3', {}, 'Lean sweep'),
      h('p', { className: 'intro' }, `Timing of road.json: enter holds ${G.road.player.lean_enter_hold_ticks.join(' then ')} ticks, exit ${G.road.player.lean_exit_hold_ticks.join(' then ')} ticks (60 ticks per second). ` +
        'The road colours are the chosen theme\'s; the tyre swings to the outside of the turn by the contact shift. The speed slider scales the sweep and the road.'),
      h('div', { className: 'flow' }, h('div', {}, stage, info), side));

    sideViews(sec);
    V.skins.forEach(s => {
      const body = [h('h3', {}, skinTitle(s)), cells(U, s.id, frames, 4)];
      sec.append(s.id === 'player'
        ? h('div', { className: 'flow' }, h('div', {}, body), h('div', { className: 'card' }, targetTable()))
        : h('div', {}, body));
    });
  }

  // ---- side views and the turning tyre (CONTRACT 3.1) ---------------------------------------------------------------
  // The 5 views of the chosen rider and lean frame side by side at 4x, with their shadows, at full size, @2 and @4.
  // The tyre toggle swaps in the pattern-B overlay fx/tread_<frame>[#y][@n] while floor(z / tread_phase_m) is odd.
  function sideViews(sec) {
    const phase = G.road.player.tread_phase_m, sizes = [['', 'full size', null], ['@2', '@2 (half size)', V.PPM / 2], ['@4', '@4 (quarter size)', V.PPM / 4]];
    const fsel = h('select', { value: S.vframe, onchange: () => { S.vframe = fsel.value; build(); } }, frames.map(f => h('option', { value: f }, shortName(f))));
    fsel.value = S.vframe;
    const turn = h('input', { type: 'checkbox', onchange: () => { S.turn = turn.checked; } });
    const kmhOut = h('span', {}), kmh = h('input', { type: 'range', min: 0, max: 300, step: 5, value: S.kmh, oninput: () => { S.kmh = +kmh.value; } });
    const info = h('p', { className: 'note' }), warnings = h('p', { className: 'note warn' });
    sec.append(h('h3', {}, 'Side views and turning tyre'),
      h('p', { className: 'intro' }, 'The chosen rider (header) at the chosen lean frame, seen from -40, -20, 0, 20 and 40 degrees (positive = the bike\'s left side shows), with the shadow of each view. ' +
        `With "tyre turning" on, the pattern-B overlay (fx/tread_*) is drawn over the tyre whenever floor(z / ${phase} m) is odd, z running at the speed below, so the tyre alternates. Off = pattern A only.`),
      h('div', { className: 'row', style: 'display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;margin:6px 0' },
        h('label', {}, 'Lean frame ', fsel), h('label', {}, turn, ' tyre turning'), h('label', {}, 'Rider speed ', kmh, ' ', kmhOut)), info, warnings);
    const holder = h('div', {});
    let rows = [];
    sec.append(holder);
    function build() { // the crop follows the chosen frame so that the 5 views fit side by side
      holder.replaceChildren();
      rows = sizes.map(([suffix, label, ppm]) => {
        const vk = v => (v ? '#y' + v : '');
        const keys = V.skins.flatMap(sk => V.VIEWS.map(v => `${sk.id}/${S.vframe}${vk(v)}${suffix}`));
        if (!suffix) keys.push(...V.VIEWS.map(v => `fx/shadow_${S.vframe}${vk(v)}`));
        const u = V.union(keys), box = u && (suffix ? { l: u.l - 12, t: u.t - 12, w: u.w + 24, h: u.h + 24 } : { l: u.l - 1, t: u.t - 1, w: u.w + 2, h: u.h + 2 });
        if (!box) { holder.append(h('h4', {}, label), note(`Missing: no ${suffix || 'full-size'} frames in the atlas yet.`)); return null; }
        const row = h('div', { className: 'cells', style: 'flex-wrap:nowrap;overflow-x:auto' }), cells = [];
        for (const v of V.VIEWS) {
          const c = pix(box.w, box.h, 4), cap = h('figcaption', {});
          row.append(h('figure', {}, c, cap)); cells.push({ v, c, cap });
        }
        holder.append(h('h4', {}, `${label} at 4x`), row);
        return { suffix, ppm, box, cells };
      }).filter(Boolean);
    }
    build();
    anim.push((tick, dt) => {
      S.tz += S.kmh / 3.6 / 60 * dt;
      const vf = S.vframe, B = S.turn && V.treadB(S.tz), ms = S.kmh / 3.6, miss = new Set();
      kmhOut.textContent = `${S.kmh} km/h`;
      info.textContent = `${S.kmh} km/h = ${fmt(ms, 2)} m/s (computed): pattern ${B ? 'B (overlay on)' : 'A'}, z = ${fmt(S.tz % 1000, 1)} m, ` +
        (ms ? `one pattern lasts ${fmt(phase / ms * 60, 1)} ticks (computed: ${phase} m / speed x 60).` : 'the bike stands still, so the tyre does not turn.');
      for (const r of rows) for (const { v, c, cap } of r.cells) {
        const x = c.getContext('2d'), key = `${S.skin}/${vf}${v ? '#y' + v : ''}${r.suffix}`, here = !!V.find(key);
        x.clearRect(0, 0, c.width, c.height);
        V.rider(x, { skin: S.skin, frame: vf, view: v, brake: false, shadow: S.shadow, sx: -r.box.l + 0.5, sy: -r.box.t + 1, ppm: r.ppm, variant: r.suffix, shift: false, tread: B });
        if (!here) miss.add(key);
        cap.textContent = v === 0 ? 'rear (0)' : `#y${v}` + (here ? '' : ' not built yet');
        if (B && !V.find(`fx/tread_${vf}${v ? '#y' + v : ''}${r.suffix}`)) miss.add(`fx/tread_${vf}${v ? '#y' + v : ''}${r.suffix}`);
      }
      warnings.textContent = miss.size ? `Not built yet (a plain frame is drawn instead): ${[...miss].slice(0, 6).join(', ')}${miss.size > 6 ? ' and ' + (miss.size - 6) + ' more' : ''}` : '';
    });
  }

  // ---- crash (CONTRACT 3.1 "Crash frames", 7 "Crash state"; timing from road.json) -------------------------------------
  function crash() {
    const C = G.road.crash, sec = section('crash', 'Crash', 'The rider and the bike come apart and are drawn as two sprites. Anchor: bottom row, centre column (the engine lifts airborne sprites).');
    const A = V.atlas.riders;
    if (!C) return sec.append(note('road.json has no crash block yet.'));
    if (!A || !A.img) return sec.append(note('Rider atlas is missing: not built yet, nothing to show.'));
    for (const [title, prefix, n] of [['Rider poses', 'crash_rider_', C.rider_poses], ['Bike poses', 'crash_bike_', C.bike_poses]]) {
      for (const suffix of ['', '@2', '@4']) {
        const nums = Array.from({ length: n }, (_, i) => i + 1), keys = V.skins.flatMap(sk => nums.map(i => `${sk.id}/${prefix}${i}${suffix}`));
        sec.append(h('h3', {}, `${title} 1-${n}${suffix ? ', ' + suffix : ', full size'} at 4x`));
        const u = V.union(keys);
        if (!u) { sec.append(note(`${title}${suffix}: not built yet (no ${prefix}* frames in the atlas).`)); continue; }
        const box = { l: u.l - 1, t: u.t - 1, w: u.w + 2, h: u.h + 2 }, row = h('div', { className: 'cells' });
        for (const i of nums) {
          const c = pix(box.w, box.h, 4), cap = h('figcaption', {});
          row.append(h('figure', {}, c, cap));
          reg(() => {
            const key = `${S.skin}/${prefix}${i}${suffix}`, x = c.getContext('2d'), here = !!V.find(key);
            x.clearRect(0, 0, c.width, c.height);
            x.fillStyle = '#8a84a0'; x.fillRect(0, -box.t, c.width, 1); // ground line under the anchor row
            if (here) V.draw(x, key, -box.l + 0.5, -box.t + 1, null);
            cap.textContent = `${prefix.replace('crash_', '').replace('_', ' ')}${i}${here ? '' : ': not built yet'}`;
            cap.className = here ? '' : 'warn';
          });
        }
        sec.append(row);
      }
    }
    // the play strip
    const strip = pix(320, 200, 3), sx = strip.getContext('2d'), info = h('p', { className: 'note' }), warn = h('p', { className: 'note warn' });
    const play = kind => { S.crash = { kind, t0: S.tick }; };
    const v0 = 200;
    anim.push(tick => {
      const k = S.crash.kind, total = V.crashTotal(k);
      const t = S.crash.t0 == null ? 1 : Math.min(total, Math.floor(tick - S.crash.t0) + 1);
      const r = V.crashStrip(sx, S.theme, S.skin, k, t, { x: 0, y: 0, w: 320, h: 200 });
      const v = t < C.stop_ticks ? v0 * Math.pow(1 - t / C.stop_ticks, C.stop_exponent) : 0;
      info.textContent = `${k} crash: tick ${t} of ${total}, ${r.phase}; speed ${fmt(v, 0)} km/h (modelled: ${v0} km/h at impact, v0 x (1 - t / ${C.stop_ticks}) ^ ${C.stop_exponent}). ` +
        'The strip is the viewer\'s own side-scroll layout, not the engine camera; the pan back to the road centre in the last ' + C[k].return_ticks + ' ticks is not drawn.';
      warn.textContent = r.missing.length ? 'Not built yet: ' + r.missing.join(', ') : '';
    });
    sec.append(h('h3', {}, 'Play a crash'),
      h('p', { className: 'intro' }, `Chosen rider and road from the header. Thrown: ${C.thrown.airborne_ticks} ticks airborne, rider rests at tick ${C.thrown.rider_rest_tick}, bike at ${C.thrown.bike_rest_tick}, ${C.thrown.total_ticks} in all. ` +
        `Slide: ${C.slide.wobble_ticks} wobble, ${C.slide.fall_ticks} fall, ${C.slide.slide_ticks} slide, ${C.slide.total_ticks} in all. The speed slider scales playback.`),
      h('div', { style: 'display:flex;gap:10px;margin:6px 0' }, h('button', { onclick: () => play('thrown') }, 'play thrown crash'), h('button', { onclick: () => play('slide') }, 'play slide crash')),
      strip, info, warn);
  }

  function lineup() {
    const sec = section('lineup', 'All riders', 'Upright and at full lean (left, upright, right), side by side at 1x, 2x and 4x.');
    const U = V.atlas.riders && V.atlas.riders.img && cropBox();
    if (!U) return sec.append(note('Rider atlas is missing or empty: nothing to show yet.'));
    for (const zoom of [1, 2, 4]) {
      const list = frames.filter(f => /L3$|C0$|R3$/.test(f));
      sec.append(h('h3', {}, zoom + 'x'), h('div', { className: 'cards' },
        V.skins.map(s => h('div', { className: 'group' }, h('h4', {}, `${s.name} #${s.number}`), cells(U, s.id, list, zoom)))));
    }
  }

  // ---- section 3: roadside objects and backgrounds ------------------------------------------------------------------
  function card(key, meta) {
    const a = V.find(key);
    if (!a) return h('div', { className: 'card' }, h('h4', {}, key), note('Missing from the roadside atlas.'));
    const f = a.f, c = pix(f.w, f.h + 1, 2), x = c.getContext('2d');
    V.draw(x, key, f.ax + 0.5, f.ay + 1, null);
    x.fillStyle = '#8a84a0'; x.fillRect(0, f.h, f.w, 1); // ground line under the anchor row
    const wm = f.w / f.ppm, hm = f.h / f.ppm, off = meta && meta.w_m && (Math.abs(wm / meta.w_m - 1) > 0.15 || Math.abs(hm / meta.h_m - 1) > 0.15);
    return h('div', { className: 'card' }, h('h4', {}, meta ? `${key.split('/')[1]}: ${meta.name}` : key), c,
      h('p', {}, `Art ${f.w} x ${f.h} px at ${fmt(f.ppm, 2)} px/m = ${fmt(wm, 2)} x ${fmt(hm, 2)} m (computed).`),
      meta && meta.w_m ? h('p', { className: off ? 'warn' : '' }, `Design size ${meta.w_m} x ${meta.h_m} m${off ? ': art differs by more than 15 %' : ''}.`) : null);
  }
  function roadside() {
    const sec = section('roadside', 'Roadside', 'Objects at 2x with their size in metres (art pixels divided by px/m), then the background strips with the theme\'s sky bands.');
    const R = V.atlas.roadside;
    if (!R || !R.img) sec.append(note('Roadside atlas (assets/sheets/roadside.json + roadside.png) is missing: no objects to show yet.'));
    const seen = new Set();
    for (const th of P.themes) {
      const bgBox = h('div', { className: 'cards' });
      sec.append(h('h3', {}, `${th.name} (${th.id}), ${th.time_of_day}`),
        R && R.img ? h('div', { className: 'cards' }, th.objects.map(o => { seen.add(`${th.id}/${o.id}`); return card(`${th.id}/${o.id}`, o); })) : null, bgBox);
      const b = V.bg[th.id];
      bgBox.append(h('div', { style: 'width:100%' }, h('h4', {}, 'Backgrounds: far layer, near layer (1.33x), sky bands'),
        b.far || b.near ? null : note(`Missing: assets/backgrounds/${th.id}_far.png and _near.png.`)));
      const c = pix(V.W, V.HZ, 2);
      bgBox.append(c);
      if (b.far && !b.near || !b.far && b.near) bgBox.append(note(`Only one background layer exists for ${th.id}.`));
      anim.push(t => V.sky(c.getContext('2d'), th, t * 1.5));
    }
    if (R && R.img) {
      const rest = Object.keys(R.frames).filter(k => !seen.has(k));
      sec.append(h('h3', {}, 'Gantry, checkpoint banner and anything else'), h('div', { className: 'cards' }, rest.map(k => card(k, null))));
    }
  }

  // ---- section 4: roads --------------------------------------------------------------------------------------------
  const sw = (name, hex) => h('div', { className: 'sw' }, h('i', { style: 'background:' + hex }), name, h('br'), h('small', {}, hex));
  async function roads() {
    const sec = section('roads', 'Roads', 'Road, rumble, line and ground colours of each theme; the light and dark colour bands alternate every 3 segments.');
    for (const th of P.themes) {
      const path = `assets/roads/${th.id}_road_preview.png`, img = V.has(path) ? await V.load('../' + path) : null;
      if (img) { img.className = 'pix'; img.style.width = img.width * 2 + 'px'; }
      sec.append(h('h3', {}, `${th.name} (${th.id})`), h('div', { className: 'swatches' },
        ['road_light', 'road_dark', 'rumble_light', 'rumble_dark', 'lane', 'ground_light', 'ground_dark', 'fog', 'accent'].map(k => sw(k.replace('_', ' '), th[k]))),
        img ? h('div', {}, img, h('small', {}, path)) : note(`Preview ${path} not found yet.`));
    }
  }

  // ---- section 5: maps ---------------------------------------------------------------------------------------------
  function drawMap(c, tr, pts) {
    const x = c.getContext('2d'), th = V.theme(tr.theme), pad = 14, Wc = c.width, Hc = c.height;
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), x0 = Math.min(...xs), y0 = Math.min(...ys);
    const k = Math.min((Wc - 2 * pad) / Math.max(1, Math.max(...xs) - x0), (Hc - 2 * pad) / Math.max(1, Math.max(...ys) - y0));
    const px = p => [Math.round(pad + (p[0] - x0) * k), Math.round(Hc - pad - (p[1] - y0) * k)];
    x.fillStyle = '#1e1a2c'; x.fillRect(0, 0, Wc, Hc);
    x.fillStyle = th ? th.ground_dark : '#2a2438'; x.fillRect(4, 4, Wc - 8, Hc - 8);
    for (const [size, color] of [[5, '#14121c'], [3, '#f6f2e6']]) { // route: 3 px white with a 1 px outline each side
      x.fillStyle = color;
      for (const p of pts) { const [a, b] = px(p); x.fillRect(a - (size >> 1), b - (size >> 1), size, size); }
    }
    const accent = th ? th.accent : '#ff6a1a';
    const diamond = (p, r, color) => { const [a, b] = px(p); x.fillStyle = color; for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) if (Math.abs(i) + Math.abs(j) === r || color === accent && Math.abs(i) + Math.abs(j) < r) x.fillRect(a + i, b + j, 1, 1); };
    const [sa, sb] = px(pts[0]);
    for (let i = -3; i <= 3; i++) { x.fillStyle = i & 1 ? '#f6f2e6' : accent; x.fillRect(sa + i, sb - 1, 1, 3); }
    V.text(x, 'S', sa + 6, sb - 4);
    tr.checkpoints.forEach((i, n) => { diamond(pts[i], 3, '#f6f2e6'); V.text(x, String(n + 1), px(pts[i])[0] + 6, px(pts[i])[1] - 4); });
    diamond(pts[pts.length - 1], 4, accent); const [ga, gb] = px(pts[pts.length - 1]); x.fillStyle = '#f6f2e6'; x.fillRect(ga - 1, gb - 1, 3, 3);
  }
  async function maps() {
    const sec = section('maps', 'Maps', 'Each course drawn live from Track.expand and Track.path (start S, checkpoints numbered, goal as a filled diamond), next to the finished map PNG when it exists.');
    if (!G.tracks.length) return sec.append(note('No course files in assets/maps/ yet.'));
    for (const tr of G.tracks) {
      let ex, pts;
      try { ex = Track.expand(tr, G.road.road); pts = Track.path(ex.segments, G.road.road.segment_m); } catch (e) { sec.append(h('h3', {}, tr.id), h('p', { className: 'bad' }, 'Course data problem: ' + e.message)); continue; }
      const c = pix(240, 160, 2), path = `assets/maps/${tr.id}_map.png`, img = V.has(path) ? await V.load('../' + path) : null;
      drawMap(c, tr, pts);
      if (img) { img.className = 'pix'; img.style.width = img.width * 2 + 'px'; }
      sec.append(h('h3', {}, `${tr.name} (${tr.id}), theme ${tr.theme}`),
        h('p', { className: 'intro' }, `Length ${fmt(ex.length_m / 1000, 3)} km (computed: ${ex.segments.length} segments x ${G.road.road.segment_m} m), ${tr.sections.length} sections, ` +
          `${tr.checkpoints.length} checkpoints, time limit ${tr.time_limit_s} s.`),
        h('div', { className: 'flow' }, h('figure', {}, c, h('figcaption', {}, 'live from Track.path')),
          img ? h('figure', {}, img, h('figcaption', {}, path)) : note(`Map image ${path} not found yet.`)));
    }
  }

  // ---- section 6: palette and font ----------------------------------------------------------------------------------
  function hexes(o, path, out) {
    if (typeof o === 'string') { if (/^#[0-9a-f]{6}$/i.test(o)) out.push([path, o]); }
    else if (Array.isArray(o)) o.forEach((v, i) => hexes(v, `${path}[${i}]`, out));
    else if (o && typeof o === 'object') for (const k in o) hexes(o[k], path ? `${path}.${k}` : k, out);
    return out;
  }
  function palette() {
    const sec = section('palette', 'Palette and font', 'Every colour of design/palette.json with its name and hex.');
    const groups = [['Global', P.global], ['Player: ' + P.player.name, P.player], ...P.rivals.map(r => [`Rival ${r.id}: ${r.name}`, r]),
      ...P.themes.map(t => ['Theme: ' + t.name, t]), ['HUD', P.hud]];
    for (const [title, obj] of groups) sec.append(h('h3', {}, title), h('div', { className: 'swatches' }, hexes(obj, '', []).map(([n, c]) => sw(n, c))));
    sec.append(h('h3', {}, 'Font sheet (assets/ui/font8.png, ASCII 32 to 95)'));
    const c = pix(128, 32, 4), x = c.getContext('2d');
    x.drawImage(V.font.src, 0, 0);
    sec.append(c, V.font.real ? null : note('assets/ui/font8.png is not there yet: this is the built-in fallback, so glyph shapes depend on this computer.'));
    const t = pix(256, 24, 3);
    V.text(t.getContext('2d'), 'TARMAC COMET 0123456789', 4, 8);
    sec.append(t);
  }

  // ---- section 7: atlas index (every key of both atlases) -----------------------------------------------------------
  function atlasIndex() {
    const sec = section('atlas', 'Atlas index', 'Every frame key of both atlases, drawn from the sheet at 1x, with its rectangle, anchor and px/m. Collapsed: open a list to build it (the rider atlas has over a thousand keys).');
    for (const [name, a] of Object.entries(V.atlas)) {
      if (!a) { sec.append(h('h3', {}, name), note(`assets/sheets/${name}.json is missing.`)); continue; }
      const keys = Object.keys(a.frames), box = h('div', {});
      const det = h('details', { id: 'atlas-details-' + name }, h('summary', {}, `${name}: ${keys.length} frames`), box);
      det.addEventListener('toggle', () => { // built on first open
        if (!det.open || box.firstChild) return;
        const rows = keys.map(k => {
          const f = a.frames[k], c = h('canvas', { width: f.w, height: f.h, className: 'pix' });
          if (a.img) c.getContext('2d').drawImage(a.img, f.x, f.y, f.w, f.h, 0, 0, f.w, f.h);
          return h('tr', { 'data-key': k }, h('td', {}, c), h('td', {}, k), h('td', { className: 'num' }, `${f.x}, ${f.y}, ${f.w} x ${f.h}`),
            h('td', { className: 'num' }, `${f.ax}, ${f.ay}`), h('td', { className: 'num' }, f.ppm));
        });
        box.append(a.img ? null : note(`assets/sheets/${name}.png is missing.`),
          h('table', { id: 'atlas-' + name }, h('tr', {}, ['Frame', 'Key', 'x, y, size', 'Anchor', 'px/m'].map(t => h('th', {}, t))), rows));
      });
      sec.append(det);
    }
  }

  // ---- go ---------------------------------------------------------------------------------------------------------------
  (async function () {
    await V.init();
    riders(); crash(); lineup(); roadside(); await roads(); await maps(); palette(); atlasIndex();
    let last = 0;
    (function frame(ts) {
      const dtk = last ? Math.min(0.1, (ts - last) / 1000) * 60 * S.speed : 0;
      S.tick += dtk;
      last = ts;
      anim.forEach(f => f(S.tick, dtk));
      requestAnimationFrame(frame);
    })(0);
  })().catch(e => { main.prepend(h('p', { className: 'bad' }, 'The gallery stopped: ' + e.message)); console.error(e); });
})();

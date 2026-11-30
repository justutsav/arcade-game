// Shared helpers of the viewer pages (gallery.html and showcase.html). Classic script, no modules, no fetch.
// Needs demo/data.js (window.GAME_DATA). Draws whatever the atlases hold now and skips what is missing.
(function (root) {
  'use strict';
  const G = root.GAME_DATA;
  if (!G) throw new Error('demo/data.js did not load: run python3 tools/build_data.py --partial');
  const P = G.palette, R = G.road, CAM = R.camera, ROAD = R.road, POSE = G.poses;
  const W = R.screen.w, H = R.screen.h, HZ = Math.round(CAM.horizon_y);
  const V = {
    G, P, R, POSE, W, H, HZ, PPM: CAM.ppm, PLAYER_ROW: CAM.horizon_y + CAM.ppm * CAM.cam_h_m,
    atlas: {}, bg: {}, font: null,
    skins: [{ id: 'player', name: P.player.name, number: P.player.number, style: 'player' },
      ...P.rivals.map(r => ({ id: r.id, name: r.name, number: r.number, style: r.style }))],
  };
  V.theme = id => P.themes.find(t => t.id === id);

  // ---- images -------------------------------------------------------------------------------------------------
  // Optional files may be absent: data.js may list the files that exist (GAME_DATA.files, a contract request) so we
  // do not even ask for the others; without that list we ask and a failed load resolves to null.
  V.has = path => !G.files || G.files.includes(path);
  const cache = {};
  V.load = src => cache[src] || (cache[src] = new Promise(res => {
    const i = new Image();
    i.onload = () => res(i);
    i.onerror = () => res(null);
    i.src = src;
  }));

  V.init = async function () {
    await Promise.all([
      ...Object.entries(G.atlases).map(async ([n, a]) => {
        V.atlas[n] = a && a.frames ? { frames: a.frames, img: await V.load('../assets/sheets/' + a.image) } : null;
      }),
      ...P.themes.map(async t => {
        V.bg[t.id] = { far: await V.load(`../assets/backgrounds/${t.id}_far.png`), near: await V.load(`../assets/backgrounds/${t.id}_near.png`) };
      }),
      initFont(),
    ]);
  };

  // ---- font: assets/ui/font8.png, 16 x 4 grid of 8 x 8 glyphs, ASCII 32-95 (CONTRACT 3.4) --------------------------
  async function initFont() {
    const img = G.font ? await V.load('../assets/ui/font8.png') : null; // G.font is null until the file exists
    if (img && img.width === 128 && img.height === 32) { V.font = { src: img, real: true }; return; }
    // shortcut: fallback glyphs come from the system monospace font, thresholded to binary alpha, so they look
    // different per machine; the real font8.png replaces them as soon as it exists.
    const c = document.createElement('canvas');
    c.width = 128; c.height = 32;
    const x = c.getContext('2d', { willReadFrequently: true });
    x.font = 'bold 8px monospace'; x.textAlign = 'center'; x.fillStyle = '#fff';
    for (let i = 0; i < 64; i++) x.fillText(String.fromCharCode(32 + i), (i % 16) * 8 + 4, (i >> 4) * 8 + 7);
    const d = x.getImageData(0, 0, 128, 32);
    for (let i = 3; i < d.data.length; i += 4) d.data[i] = d.data[i] >= 128 ? 255 : 0;
    x.putImageData(d, 0, 0);
    V.font = { src: c, real: false };
  }
  const tints = {};
  const tinted = color => {
    if (tints[color]) return tints[color];
    const c = document.createElement('canvas');
    c.width = 128; c.height = 32;
    const x = c.getContext('2d');
    x.drawImage(V.font.src, 0, 0);
    x.globalCompositeOperation = 'source-in';
    x.fillStyle = color; x.fillRect(0, 0, 128, 32);
    return (tints[color] = c);
  };
  V.textWidth = (s, scale = 1) => s.length * 8 * scale;
  // o: { color, scale, align: left|center|right, shadow: false }. Upper-case only (the font has no lower case).
  V.text = function (ctx, str, x, y, o = {}) {
    const sc = o.scale || 1, s = String(str).toUpperCase(), w = V.textWidth(s, sc);
    if (o.align === 'center') x -= w / 2; else if (o.align === 'right') x -= w;
    x = Math.round(x);
    ctx.imageSmoothingEnabled = false;
    for (const [color, dx] of o.shadow === false ? [[o.color || P.hud.text, 0]] : [[P.hud.text_shadow, sc], [o.color || P.hud.text, 0]]) {
      const t = tinted(color);
      for (let i = 0; i < s.length; i++) {
        let k = s.charCodeAt(i) - 32;
        if (k < 0 || k > 63) k = 31; // '?'
        ctx.drawImage(t, (k % 16) * 8, (k >> 4) * 8, 8, 8, x + i * 8 * sc + dx, y + dx, 8 * sc, 8 * sc);
      }
    }
    return w;
  };

  // ---- atlas frames ---------------------------------------------------------------------------------------------
  V.find = key => {
    for (const a of Object.values(V.atlas)) if (a && a.img && a.frames[key]) return { f: a.frames[key], img: a.img };
    return null;
  };
  // Draw an atlas frame with its anchor on the ground point (sx, sy) (CONTRACT 3.2). ppm = screen pixels per metre at
  // that depth (scale = ppm / frame.ppm); null = native size (scale 1).
  V.draw = function (ctx, key, sx, sy, ppm) {
    const a = V.find(key);
    if (!a) return null;
    const f = a.f, s = ppm == null ? 1 : ppm / f.ppm;
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(a.img, f.x, f.y, f.w, f.h, Math.round(sx - (f.ax + 0.5) * s), Math.round(sy - (f.ay + 1) * s),
      Math.max(1, Math.round(f.w * s)), Math.max(1, Math.round(f.h * s)));
    return f;
  };

  // Tight box of the opaque pixels, relative to the anchor pixel: { l, t, w, h, exact }. On file:// the browser
  // refuses to read pixels back (tainted canvas): then the atlas rectangle is returned with exact = false.
  const boxes = {};
  V.bbox = function (key) {
    if (key in boxes) return boxes[key];
    const a = V.find(key);
    if (!a) return (boxes[key] = null);
    const f = a.f;
    let r = { l: -f.ax, t: -f.ay, w: f.w, h: f.h, exact: false };
    try {
      const c = document.createElement('canvas');
      c.width = f.w; c.height = f.h;
      const x = c.getContext('2d', { willReadFrequently: true });
      x.drawImage(a.img, f.x, f.y, f.w, f.h, 0, 0, f.w, f.h);
      const d = x.getImageData(0, 0, f.w, f.h).data;
      let x0 = f.w, y0 = f.h, x1 = -1, y1 = -1;
      for (let y = 0; y < f.h; y++) for (let xx = 0; xx < f.w; xx++) if (d[(y * f.w + xx) * 4 + 3]) {
        if (xx < x0) x0 = xx; if (xx > x1) x1 = xx; if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
      if (x1 >= 0) r = { l: x0 - f.ax, t: y0 - f.ay, w: x1 - x0 + 1, h: y1 - y0 + 1, exact: true };
    } catch (e) { /* tainted canvas on file://: keep the atlas rectangle */ }
    return (boxes[key] = r);
  };
  V.union = function (keys) {
    let l = 1e9, t = 1e9, r = -1e9, b = -1e9, n = 0;
    for (const k of keys) {
      const q = V.bbox(k);
      if (!q) continue;
      n++; l = Math.min(l, q.l); t = Math.min(t, q.t); r = Math.max(r, q.l + q.w); b = Math.max(b, q.t + q.h);
    }
    return n ? { l, t, w: r - l, h: b - t } : null;
  };

  // ---- riders -----------------------------------------------------------------------------------------------------
  V.leanOf = f => { const m = /^lean_([LR])(\d)$/.exec(f); return m ? (m[1] === 'L' ? -1 : 1) * +m[2] : 0; }; // + = right
  // o: { skin, frame, brake, shadow, sx, sy, ppm, variant: '' | '@2' | '@4' | 'auto', shift: false }
  // Applies the contact shift (CONTRACT 3.1) and, for 'auto', the size rule of CONTRACT 3.2. ppm null = native size.
  V.rider = function (ctx, o) {
    const ppm = o.ppm;
    let suffix = o.variant || '';
    if (suffix === 'auto') { const s = ppm / V.PPM; suffix = s <= 0.25 ? '@4' : s <= 0.5 ? '@2' : ''; }
    let key = `${o.skin}/${o.frame}${suffix}`;
    if (suffix && !V.find(key)) { suffix = ''; key = `${o.skin}/${o.frame}`; }
    if (!suffix && o.brake && V.find(key + '_b')) key += '_b'; // no brake frames at small sizes
    const lean = V.leanOf(o.frame);
    const shift = o.shift === false || ppm == null ? 0 : POSE.contact_shift_m[Math.abs(lean)] * ppm;
    const sx = o.sx - Math.sign(lean) * shift;
    if (o.shadow !== false) V.draw(ctx, `fx/shadow_${o.frame}`, sx, o.sy, ppm);
    return V.draw(ctx, key, sx, o.sy, ppm);
  };

  // Lean sweep with the timing of road.json: enter holds [2, 3] ticks, exit [3, 2]. Entries [frame, ticks].
  V.sweep = function () {
    if (POSE.steps_per_side !== 3) throw new Error('sweep assumes 3 lean steps per side (poses.json steps_per_side)');
    const [e1, e2] = R.player.lean_enter_hold_ticks, [x1, x2] = R.player.lean_exit_hold_ticks;
    const seq = [['lean_C0', 30]];
    for (const s of ['L', 'R']) seq.push([`lean_${s}1`, e1], [`lean_${s}2`, e2], [`lean_${s}3`, 40], [`lean_${s}2`, x1], [`lean_${s}1`, x2], ['lean_C0', 30]);
    return seq;
  };
  V.frameAt = function (seq, tick) {
    let t = Math.floor(tick) % seq.reduce((a, s) => a + s[1], 0);
    for (const [f, d] of seq) { if (t < d) return f; t -= d; }
  };

  // ---- sky, backgrounds, road --------------------------------------------------------------------------------------
  // Hard horizontal bands, linear between the stops (art-direction section 7).
  V.skyBands = (stops, n) => Array.from({ length: n }, (_, i) => {
    const u = i / (n - 1) * (stops.length - 1), k = Math.min(Math.floor(u), stops.length - 2), f = u - k;
    const a = parseInt(stops[k].slice(1), 16), b = parseInt(stops[k + 1].slice(1), 16);
    return '#' + [16, 8, 0].map(s => Math.round((a >> s & 255) * (1 - f) + (b >> s & 255) * f).toString(16).padStart(2, '0')).join('');
  });
  function layer(ctx, img, scroll) {
    if (!img) return;
    const x0 = -(((scroll % img.width) + img.width) % img.width);
    for (let x = x0; x < W; x += img.width) ctx.drawImage(img, Math.round(x), HZ - img.height); // bottom row on the horizon row
  }
  // Sky bands plus both background layers (rows 0..HZ-1). scroll = pixels of the far layer; near scrolls 1.33 x.
  V.sky = function (ctx, th, scroll) {
    const bands = V.skyBands(th.sky, 12), bh = HZ / bands.length;
    bands.forEach((c, i) => {
      ctx.fillStyle = c;
      const y0 = Math.round(i * bh);
      ctx.fillRect(0, y0, W, Math.round((i + 1) * bh) - y0);
    });
    const b = V.bg[th.id] || {};
    layer(ctx, b.far, scroll || 0);
    layer(ctx, b.near, (scroll || 0) * ROAD.bg_near_scroll_ratio);
  };
  const span = (ctx, y, x0, x1, color) => {
    const a = Math.round(x0), b = Math.round(x1);
    if (b > a) { ctx.fillStyle = color; ctx.fillRect(a, y, b - a, 1); }
  };
  // The whole 320 x 224 view of a straight road: sky, backgrounds, ground, rumble, road, lines (camera of CONTRACT 2).
  // o: { dist: metres travelled (moves the colour bands), bgScroll: far-layer pixels }
  V.scene = function (ctx, themeId, o = {}) {
    const th = V.theme(themeId), bandLen = ROAD.band_segments * ROAD.segment_m, cx = W / 2;
    V.sky(ctx, th, o.bgScroll);
    for (let y = HZ; y < H; y++) {
      const d = y + 0.5 - CAM.horizon_y, z = CAM.f_px * CAM.cam_h_m / d, k = Math.floor((z + (o.dist || 0)) / bandLen) & 1;
      const hw = ROAD.half_width_m * d / CAM.cam_h_m, rw = ROAD.rumble_frac * 2 * hw;
      const el = ROAD.edge_line_frac * 2 * hw, ei = ROAD.edge_line_inset_frac * 2 * hw, cl = ROAD.centre_line_frac * 2 * hw;
      span(ctx, y, 0, W, k ? th.ground_dark : th.ground_light);
      span(ctx, y, cx - hw, cx + hw, k ? th.rumble_dark : th.rumble_light);
      span(ctx, y, cx - hw + rw, cx + hw - rw, k ? th.road_dark : th.road_light);
      span(ctx, y, cx - hw + rw + ei, cx - hw + rw + ei + el, th.lane);
      span(ctx, y, cx + hw - rw - ei - el, cx + hw - rw - ei, th.lane);
      if (!k) span(ctx, y, cx - cl / 2, cx + cl / 2, th.lane); // dashed centre line
    }
  };
  // Ground point of a world position: x metres right of the road centre, z metres ahead of the camera.
  V.proj = (x, z) => ({ sx: W / 2 + CAM.f_px * x / z, sy: CAM.horizon_y + CAM.f_px * CAM.cam_h_m / z, ppm: CAM.f_px / z });

  root.Viewer = V;
})(window);

// Drawing: reads the game state from sim.js and paints one 320 x 224 frame. Never changes the state.
// Camera model and sprite placement: CONTRACT.md sections 2 and 3.2.
(function (root) {
  'use strict';
  const W = 320, H = 224;
  const opts = { sprites: true, riders: true, shadows: true, hud: true, debug: false, paused: false };
  const TAG_M = 60;  // LAN name tags only for riders this near (metres); further ones pile up at the horizon
  const tags = [];   // name tags drawn in the last frame (read by the LAN tests)
  const crashes = [];  // crash sprites drawn in the last frame: { skin, part, frame, key } (read by the checks)
  // Stand-ins while the atlas lacks a crash frame: the top (rider) or bottom (bike) part of the rider's upright frame,
  // turned by these angles in degrees and, on the road (`flat`), fitted to `box` metres (the rider at rest is about
  // 1.37 x 0.66 m, CONTRACT.md 3.1) or else squashed to half height; indexed by the crash frame number (CONTRACT.md 3.1
  // "Crash frames").
  const STAND_IN = { rider: { rows: [0, 0.45], deg: [0, 0, 90, 180, 270, 20, 90, 270, 90], flat: [5, 6, 7, 8], box: [1.37, 0.66] },
    bike: { rows: [0.4, 1], deg: [0, -25, 90, 180, 270, 90, 90], flat: [5, 6] } };
  const SHADOW_M = [64 / 47.17, 9 / 47.17];  // fx/shadow_crash stand-in: the oval's size in metres (64 x 9 px at PPM)
  let ctx, img, D, F, HY, CAMH, PZ, PPM, fontTints = {}, boxCache = {};

  function init(canvas, images, data) {
    ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    img = images; D = data;
    const c = data.road.camera;
    F = c.f_px; HY = c.horizon_y; CAMH = c.cam_h_m; PZ = c.player_z_m; PPM = F / PZ;
  }

  const fill = (color, x, y, w, h) => { if (w > 0 && h > 0) { ctx.fillStyle = color; ctx.fillRect(x, y, w, h); } };
  const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const hex = a => '#' + a.map(v => Math.round(v).toString(16).padStart(2, '0')).join('');

  // ---------- road ----------

  // Projects the segment boundaries ahead of the camera. Returns everything the sprite pass needs.
  function project(g) {
    const road = g.road, seg = road.segment_m, segs = g.course.segments, L = g.local;
    const camZ = L.z - PZ;
    const base = Math.floor(camZ / seg), frac = camZ / seg - base;
    const segOf = j => segs[Math.max(0, Math.min(segs.length - 1, j))];
    const P = [];
    // Curves by accumulation (CONTRACT.md 2). dx starts with the rest of the camera's own segment.
    let x = 0, dx = (1 - frac) * seg * segOf(base).curve;
    for (let k = 0; k <= road.draw_segments + 1; k++) {
      const j = base + 1 + k, s = segOf(j);
      P.push({ j, seg: s, depth: j * seg - camZ, xw: x, yw: s.y0 });
      x += dx; dx += seg * s.curve;
    }
    const at = (z, key) => {
      const k = Math.floor(z / seg) - (base + 1), t = z / seg - Math.floor(z / seg);
      if (k < 0 || k + 1 >= P.length) return null;
      return P[k][key] + (P[k + 1][key] - P[k][key]) * t;
    };
    const camX = L.x + at(L.z, 'xw');
    const ls = segOf(Math.floor(L.z / seg)), lt = L.z / seg - Math.floor(L.z / seg);
    const camY = ls.y0 + (ls.y1 - ls.y0) * lt + CAMH;
    for (const p of P) {
      const d = Math.max(p.depth, 0.05);
      p.sx = W / 2 + F * (p.xw - camX) / d;
      p.sy = HY - F * (p.yw - camY) / d;
      p.sw = F * 2 * road.half_width_m / d;
    }
    return { P, camZ, camX, camY, base, at, rowW: new Array(H).fill(0), clip: [], groundTop: H };
  }

  function drawRoad(g, pr) {
    const r = g.road, th = g.course.theme, P = pr.P;
    let maxy = H;
    for (let k = 0; k + 1 < P.length; k++) {
      const near = P[k], far = P[k + 1];
      pr.clip[k] = maxy;
      if (far.sy >= maxy || near.sy <= far.sy) continue;
      const light = near.seg.band === 0;
      const ground = light ? th.ground_light : th.ground_dark;
      const asphalt = light ? th.road_light : th.road_dark;
      const rumble = light ? th.rumble_light : th.rumble_dark;
      const y0 = Math.max(0, Math.ceil(far.sy)), y1 = Math.min(maxy, Math.ceil(near.sy));
      for (let y = y0; y < y1; y++) {
        const t = (y - far.sy) / (near.sy - far.sy);
        const cx = far.sx + (near.sx - far.sx) * t, w = far.sw + (near.sw - far.sw) * t;
        const xl = Math.round(cx - w / 2), xr = Math.round(cx + w / 2);
        pr.rowW[y] = xr - xl;
        fill(ground, 0, y, W, 1);
        fill(asphalt, xl, y, xr - xl, 1);
        const rw = Math.round(w * r.rumble_frac);
        fill(rumble, xl, y, rw, 1);
        fill(rumble, xr - rw, y, rw, 1);
        const ew = w * r.edge_line_frac;
        if (ew >= 0.5) {
          const e = Math.max(1, Math.round(ew)), off = w * (r.rumble_frac + r.edge_line_inset_frac);
          fill(th.lane, Math.round(cx - w / 2 + off), y, e, 1);
          fill(th.lane, Math.round(cx + w / 2 - off) - e, y, e, 1);
        }
        const cw = w * r.centre_line_frac;
        if (light && cw >= 0.5) { const c = Math.max(1, Math.round(cw)); fill(th.lane, Math.round(cx - c / 2), y, c, 1); }
      }
      maxy = Math.min(maxy, y0);
    }
    pr.groundTop = maxy;
  }

  // Sky from the theme's stops as flat bands, then the two background layers standing on the ground top.
  function drawSky(g, pr) {
    const stops = g.course.theme.sky.map(rgb), NB = 10, top = Math.ceil(HY);
    for (let b = 0; b < NB; b++) {
      const t = b / (NB - 1) * (stops.length - 1), i = Math.min(stops.length - 2, Math.floor(t)), u = t - i;
      const c = hex(stops[i].map((v, n) => v + (stops[i + 1][n] - v) * u));
      // drawn after the road: never paint below the ground top
      const y0 = Math.round(b * top / NB), y1 = Math.min(pr.groundTop, Math.round((b + 1) * top / NB));
      fill(c, 0, y0, W, y1 - y0);
    }
    fill(g.course.theme.sky[stops.length - 1], 0, top, W, Math.max(0, pr.groundTop - top));
    const bg = img.bg[g.course.theme.id] || {};
    const scroll = g.heading * F;  // a direction turning by dθ moves f·dθ px on screen
    [[bg.far, 1], [bg.near, D.road.road.bg_near_scroll_ratio]].forEach(([im, ratio]) => {
      if (!im) return;
      const ox = -(((Math.round(scroll * ratio) % im.width) + im.width) % im.width);
      for (let x = ox; x < W; x += im.width) ctx.drawImage(im, x, pr.groundTop - im.height);
    });
  }

  // ---------- sprites ----------

  // Draws atlas frame `key` with its anchor on screen point (sx, sy), at `ppmScreen` pixels per metre.
  // Returns the destination rectangle (for the debug guides).
  function drawFrame(atlasName, key, sx, sy, ppmScreen, clipY) {
    const atlas = D.atlases[atlasName], im = img[atlasName];
    const fr = atlas && atlas.frames[key];
    if (!fr || !im) return null;
    const s = ppmScreen / fr.ppm;
    const dx = Math.round(sx - (fr.ax + 0.5) * s), dy = Math.round(sy - (fr.ay + 1) * s);
    const dw = Math.round(fr.w * s), dh = Math.round(fr.h * s);
    if (dw < 1 || dh < 1 || dx >= W || dx + dw <= 0 || dy >= clipY) return null;
    const clipped = clipY < dy + dh;
    if (clipped) { ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, clipY); ctx.clip(); }
    ctx.drawImage(im, fr.x, fr.y, fr.w, fr.h, dx, dy, dw, dh);
    if (clipped) ctx.restore();
    return { key, fr, dx, dy, dw, dh };
  }

  function frameName(g, lean) { return D.poses.frames[lean + g.N]; }

  // Draws one rider from its contract fields only (skin, z, x, lean, brake), so ai/remote/local look alike.
  function drawRider(g, pr, r, depth, clipY) {
    const sx = W / 2 + F * (pr.at(r.z, 'xw') + r.x - pr.camX) / depth;
    const sy = HY - F * (pr.at(r.z, 'yw') - pr.camY) / depth;
    const ppm = F / depth, name = frameName(g, r.lean);
    const shift = Math.sign(r.lean) * D.poses.contact_shift_m[Math.abs(r.lean)] * ppm;
    const ax = sx - shift;
    const off = Math.abs(r.x) > g.road.half_width_m && r.v > 1;
    const shake = off && (g.tick >> 1) % 2 ? g.pl.offroad_shake_px : 0;
    const s = ppm / PPM, frames = D.atlases.riders ? D.atlases.riders.frames : {};
    let key = `${r.skin}/${name}`;
    // shortcut: a nearest-neighbour downscale of the full frame drops the rider below about 6 px (75 m and further),
    // so draw a suit-coloured dot there; goes away by itself once the atlas has @4 frames (CONTRACT.md 3.2).
    const fr = frames[key], dh = fr ? fr.h * ppm / fr.ppm : 99;
    if (dh < 6 && !frames[key + '@4']) {
      const h = Math.max(1, Math.round(dh / 2)), y = Math.round(sy) - h;
      if (y < clipY) fill((D.palette.rivals.find(p => p.id === r.skin) || D.palette.player).suit_primary, Math.round(ax), y, 1, Math.min(h, clipY - y));
      return null;
    }
    // Side view (CONTRACT.md 3.1): the angle from the camera axis to the rider minus how far the road has turned
    // right by then; positive shows the bike's left side. The local rider is always seen straight from behind.
    let view = '';
    if (r !== g.local) {
      const k = Math.floor(r.z / g.road.segment_m) - (pr.base + 1);
      const turned = k >= 0 && k + 1 < pr.P.length ? Math.atan((pr.P[k + 1].xw - pr.P[k].xw) / g.road.segment_m) : 0;
      const psi = (Math.atan2(sx - W / 2, F) - turned) * 180 / Math.PI;
      const y = Math.max(-40, Math.min(40, Math.round(psi / 20) * 20));
      if (y && frames[`${key}#y${y}`]) view = `#y${y}`;
    }
    if (opts.shadows) drawFrame('riders', frames[`fx/shadow_${name}${view}`] ? `fx/shadow_${name}${view}` : 'fx/shadow_' + name, ax, sy, ppm, clipY);
    key += view;
    const size = s <= 0.25 && frames[key + '@4'] ? '@4' : s <= 0.5 && frames[key + '@2'] ? '@2' : '';
    key += size || (r.brake && !view && frames[key + '_b'] ? '_b' : '');
    const box = drawFrame('riders', key, ax, sy - shake, ppm, clipY);
    // Turning tyre (CONTRACT.md 3.1): the second tread pattern is drawn over the tyre on alternate stretches of road.
    const tread = `fx/tread_${name}${view}${size}`;
    if (Math.floor(r.z / g.pl.tread_phase_m) % 2 && frames[tread]) drawFrame('riders', tread, ax, sy - shake, ppm, clipY);
    return box;
  }

  // Size suffix of a rider-atlas key at scale s (CONTRACT.md 3.2): @4 at a quarter size or less, @2 at half or less.
  const sized = (frames, key, s) => key + (s <= 0.25 && frames[key + '@4'] ? '@4' : s <= 0.5 && frames[key + '@2'] ? '@2' : '');

  // One part (rider or bike) of a crash at the position the choreography gives (Sim.crashPose).
  function drawCrashPart(g, pr, it) {
    const { r, p, z, x, depth, clip } = it, ppm = F / depth, s = ppm / PPM;
    if (p.lean !== null) return drawRider(g, pr, { skin: r.skin, z, x, lean: p.lean, brake: false, v: 0 }, depth, clip);
    const frames = D.atlases.riders ? D.atlases.riders.frames : {};
    const sx = W / 2 + F * (pr.at(z, 'xw') + x - pr.camX) / depth;
    const gy = HY - F * (pr.at(z, 'yw') - pr.camY) / depth, sy = gy - p.h * ppm;
    if (p.shadow && opts.shadows) {
      if (frames['fx/shadow_crash']) drawFrame('riders', sized(frames, 'fx/shadow_crash', s), sx, gy, ppm, clip);
      else if (gy - SHADOW_M[1] * ppm < clip) {
        ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, clip); ctx.clip();
        ctx.fillStyle = D.palette.global.shadow; ctx.beginPath();
        ctx.ellipse(Math.round(sx), Math.round(gy - SHADOW_M[1] * ppm / 2), SHADOW_M[0] * ppm / 2, SHADOW_M[1] * ppm / 2, 0, 0, 2 * Math.PI);
        ctx.fill(); ctx.restore();
      }
    }
    const real = `${r.skin}/crash_${it.part}_${p.frame}`;
    if (frames[real]) {
      const key = sized(frames, real, s);
      crashes.push({ skin: r.skin, part: it.part, frame: p.frame, key });
      return drawFrame('riders', key, sx, sy, ppm, clip);
    }
    // shortcut: stand-in cut from the upright frame and turned; goes away per key once the atlas has the crash frames.
    const key = sized(frames, `${r.skin}/lean_C0`, s), fr = frames[key], im = img.riders;
    if (!fr || !im) return null;
    const S = STAND_IN[it.part], y0 = Math.round(fr.h * S.rows[0]), sh = Math.round(fr.h * S.rows[1]) - y0;
    const k = ppm / fr.ppm, dw = fr.w * k, dh = sh * k, a = S.deg[p.frame] * Math.PI / 180;
    const flat = S.flat.includes(p.frame), bw = Math.abs(dw * Math.cos(a)) + Math.abs(dh * Math.sin(a));
    const bh = Math.abs(dw * Math.sin(a)) + Math.abs(dh * Math.cos(a));  // the turned box
    const kx = flat && S.box ? S.box[0] * ppm / bw : 1, sq = !flat ? 1 : S.box ? S.box[1] * ppm / bh : 0.5;
    const half = sq * bh / 2;  // rotated half height: stays above the road
    if (dw < 1 || dh < 1 || sy - 2 * half >= clip) return null;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, clip); ctx.clip();
    ctx.translate(Math.round(sx), Math.round(sy - half)); ctx.scale(kx, sq); ctx.rotate(a);
    ctx.drawImage(im, fr.x, fr.y + y0, fr.w, sh, -dw / 2, -dh / 2, dw, dh);
    ctx.restore();
    crashes.push({ skin: r.skin, part: it.part, frame: p.frame, key: 'stand-in ' + key });
    const hw = kx * bw / 2;
    return { key, fr, dx: Math.round(sx - hw), dy: Math.round(sy - 2 * half), dw: Math.round(2 * hw), dh: Math.round(2 * half) };
  }

  function drawSprites(g, pr) {
    const items = [], P = pr.P;
    if (opts.sprites) {
      for (let k = P.length - 2; k >= 0; k--) {
        const p = P[k];
        if (p.depth < 0.3) continue;
        for (const s of p.seg.sprites) items.push({ depth: p.depth, k, s });
      }
    }
    if (opts.riders) {
      const maxD = (P.length - 2) * g.road.segment_m;
      for (const r of g.riders) {
        if (r.crash > 0 && r.crash_kind) {  // a crash: rider and bike are two sprites, depth-sorted on their own
          const pose = Sim.crashPose(D, r.crash_kind, r.crash, r.crash_v), toward = -Math.sign(r.crash_x0);
          for (const part of ['bike', 'rider']) {
            const p = pose[part], z = r.crash_z0 + p.dz, depth = z - pr.camZ;
            if ((!p.frame && p.lean === null) || depth < 0.5 || depth > maxD) continue;
            const k = Math.floor(z / g.road.segment_m) - (pr.base + 1);
            items.push({ depth, r, part, p, z, x: r.crash_x0 + toward * p.side, clip: pr.clip[Math.max(0, k)] });
          }
          continue;
        }
        const depth = r.z - pr.camZ;
        if (depth < 0.5 || depth > maxD) continue;
        const k = Math.floor(r.z / g.road.segment_m) - (pr.base + 1);
        items.push({ depth, r, clip: r === g.local ? H : pr.clip[Math.max(0, k)] });
      }
    }
    items.sort((a, b) => b.depth - a.depth);
    let localBox = null;
    const want = [];
    crashes.length = 0;
    for (const it of items) {
      if (it.part) {
        const box = drawCrashPart(g, pr, it);
        if (box && (it.part === 'rider' || it.p.lean !== null) && it.r.name && it.depth <= TAG_M) want.push({ name: it.r.name, depth: it.depth, cx: box.dx + box.dw / 2, y: box.dy - 10 });
      } else if (it.s) {
        const p = P[it.k];
        drawFrame('roadside', it.s.object, W / 2 + F * (p.xw + it.s.x - pr.camX) / p.depth, p.sy, F / p.depth, pr.clip[it.k]);
      } else {
        const box = drawRider(g, pr, it.r, it.depth, it.clip);
        if (it.r === g.local) localBox = box;
        else if (box && it.r.name && it.depth <= TAG_M) want.push({ name: it.r.name, depth: it.depth, cx: box.dx + box.dw / 2, y: box.dy - 10 });
      }
    }
    // LAN players' names, nearest first, over everything; a tag that would cover a nearer one is left out
    tags.length = 0;
    const c = D.font ? D.font.cell : 8;
    for (const t of want.sort((a, b) => a.depth - b.depth)) {
      const w = String(t.name).length * c, x = Math.round(t.cx - w / 2);
      if (tags.some(o => x < o.x + o.w + 2 && o.x < x + w + 2 && t.y < o.y + o.h && o.y < t.y + c)) continue;
      tags.push({ name: t.name, depth: t.depth, x, y: t.y, w, h: c });
      text(t.name, t.cx, t.y, D.palette.hud.text, 1, 0.5);
    }
    return localBox;
  }

  // ---------- text ----------

  function tinted(color) {
    if (!fontTints[color] && img.font) {
      const c = document.createElement('canvas');
      c.width = img.font.width; c.height = img.font.height;
      const x = c.getContext('2d');
      x.drawImage(img.font, 0, 0);
      x.globalCompositeOperation = 'source-in';
      x.fillStyle = color; x.fillRect(0, 0, c.width, c.height);
      fontTints[color] = c;
    }
    return fontTints[color];
  }

  // 8 x 8 font, ASCII 32-95; `align` 0 left, 0.5 centre, 1 right of x. Drop shadow 1 px down-right.
  function text(str, x, y, color, scale, align, shadow) {
    const f = D.font, sc = scale || 1;
    if (!f) return;
    str = String(str).toUpperCase();
    x = Math.round(x - (align || 0) * str.length * f.cell * sc);
    const draw = (col, ox, oy) => {
      const im = tinted(col);
      if (!im) return;
      for (let i = 0; i < str.length; i++) {
        const c = str.charCodeAt(i);
        if (c < f.first || c > f.last || c === 32) continue;
        const n = c - f.first;
        ctx.drawImage(im, (n % f.cols) * f.cell, Math.floor(n / f.cols) * f.cell, f.cell, f.cell,
          x + i * f.cell * sc + ox, y + oy, f.cell * sc, f.cell * sc);
      }
    };
    if (shadow !== false) draw(D.palette.hud.text_shadow, 1, 1);
    draw(color, 0, 0);
  }

  // ---------- HUD (design/art-direction.md section 9; all items kept in rows 0-55 except centred messages) ----------

  function panelHex(x, y, w, h, border, inside) {
    const mid = (h - 1) / 2, cut = 6;
    for (let i = 0; i < h; i++) {
      const inset = Math.round(Math.abs(i - mid) * cut / mid);
      fill(border, x + inset, y + i, w - 2 * inset, 1);
      if (i > 0 && i < h - 1) fill(inside, x + inset + 1, y + i, w - 2 * inset - 2, 1);
    }
  }

  function drawHUD(g) {
    const hud = D.palette.hud, L = g.local;
    // Timer, top-left.
    const warn = g.timer < 10 && g.mode === 'race';
    panelHex(8, 8, 64, 28, warn && (g.tick >> 4) % 2 ? hud.warning : hud.accent, hud.panel);
    text('T', 18, 18, hud.text);
    text(String(Math.ceil(g.timer)).padStart(2, '0'), 30, 14, warn ? hud.warning : hud.text, 2);
    // Speed, next to the timer: 2x digits, KM/H, 12-segment bar (last 3 orange above 260 km/h).
    const kmh = Math.round(L.v * 3.6);
    text(String(kmh).padStart(3, ' '), 80, 10, hud.text, 2);
    text('KM/H', 130, 18, hud.text);
    const lit = Math.round(12 * kmh / g.pl.boost_kmh);
    for (let i = 0; i < 12; i++) {
      const col = i >= lit ? hud.panel : i >= 9 && kmh > 260 ? D.palette.player.helmet_secondary : hud.accent;
      fill(col, 80 + i * 7, 30, 6, 4);
    }
    // Score and best, top-right; course and stage under them.
    text('SCORE ' + String(Math.round(g.score)).padStart(6, '0'), 296, 8, hud.text, 1, 1);
    text('BEST  ' + String(Math.max(g.best, Math.round(g.score))).padStart(6, '0'), 296, 18, hud.accent, 1, 1);
    text(g.course.track.name, 296, 32, hud.text, 1, 1);
    const stage = 1 + g.course.checkpointsZ.filter(cz => L.z >= cz).length;
    text(`COURSE ${g.courseIndex + 1}/${D.tracks.length} STAGE ${stage}/${g.course.checkpointsZ.length + 1}`, 296, 42, hud.text, 1, 1);
    // Course progress, right edge: start at the bottom, goal at the top.
    const px = 304, py = 6, ph = 46, goal = g.course.goalZ;
    fill(hud.panel, px, py, 8, ph);
    const yOf = z => py + ph - 1 - Math.round(Math.min(1, Math.max(0, z / goal)) * (ph - 1));
    for (const cz of g.course.checkpointsZ) fill(hud.text, px + 1, yOf(cz), 6, 1);
    for (const r of g.riders) {
      if (r === L || Math.abs(r.z - L.z) > goal * 0.15) continue;
      const pal = D.palette.rivals.find(p => p.id === r.skin);
      fill(pal ? pal.suit_primary : hud.text, px + 6, yOf(r.z), 1, 1);
    }
    fill(D.palette.player.helmet_secondary, px + 2, yOf(L.z) - 1, 4, 3);
  }

  function drawMessages(g) {
    const hud = D.palette.hud, accent = g.course.theme.accent;
    if (g.mode === 'countdown') {
      const n = 3 - Math.floor(g.modeT / 60);
      text(String(n), W / 2, 68, accent, 3, 0.5);
    }
    if (g.msg) text(g.msg.text, W / 2, 68, accent, 2, 0.5);
    if (g.card) {
      fill(hud.panel, 0, 96, W, 20);
      text(g.card.text, W / 2, 102, hud.text, 1, 0.5);
    }
    if (g.mode === 'results') {
      fill(hud.panel, 60, 64, 200, 64);
      text(g.result.goal ? 'COURSE CLEAR' : 'TIME UP', W / 2, 72, accent, 1, 0.5);
      text('TIME  ' + g.result.time.toFixed(2), W / 2, 88, hud.text, 1, 0.5);
      text('SCORE ' + String(Math.round(g.score)).padStart(6, '0'), W / 2, 100, hud.text, 1, 0.5);
      const next = g.result.goal && D.tracks[g.courseIndex + 1];
      text(next ? 'NEXT ' + next.name : 'FINAL', W / 2, 114, hud.accent, 1, 0.5);
    }
    if (opts.paused) text('PAUSED', W / 2, 68, hud.text, 2, 0.5);
  }

  function drawTitle(g) {
    const hud = D.palette.hud;
    text(D.palette.title, W / 2, 24, D.palette.player.helmet_secondary, 2, 0.5);
    if ((g.tick >> 5) % 2) text('PRESS ENTER', W / 2, 48, hud.text, 1, 0.5);
    D.tracks.forEach((t, i) => {
      const sel = i === g.courseIndex;
      text(`${i + 1} ${t.name}`, W / 2, 64 + i * 10, sel ? hud.accent : hud.text, 1, 0.5);
    });
  }

  // ---------- debug guides ----------

  // Opaque bounding box of a drawn frame, measured by drawing it alone on a scratch canvas.
  // file:// pages cannot read pixels back (tainted canvas): then the frame rectangle is used.
  function opaqueBox(b) {
    const id = `${b.key}|${b.dw}x${b.dh}`;
    if (!(id in boxCache)) {
      let box = { x0: 0, y0: 0, x1: b.dw - 1, y1: b.dh - 1, exact: false };
      try {
        const c = document.createElement('canvas'); c.width = b.dw; c.height = b.dh;
        const x = c.getContext('2d'); x.imageSmoothingEnabled = false;
        x.drawImage(img.riders, b.fr.x, b.fr.y, b.fr.w, b.fr.h, 0, 0, b.dw, b.dh);
        const a = x.getImageData(0, 0, b.dw, b.dh).data;
        let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
        for (let y = 0; y < b.dh; y++) for (let i = 0; i < b.dw; i++) {
          if (a[(y * b.dw + i) * 4 + 3] < 128) continue;
          x0 = Math.min(x0, i); x1 = Math.max(x1, i); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
        }
        if (x1 >= 0) box = { x0, y0, x1, y1, exact: true };
      } catch (e) { /* tainted canvas on file:// */ }
      boxCache[id] = box;
    }
    const c = boxCache[id];
    return { x: b.dx + c.x0, y: b.dy + c.y0, w: c.x1 - c.x0 + 1, h: c.y1 - c.y0 + 1, exact: c.exact };
  }

  function drawDebug(g, pr, box) {
    const mag = '#ff40ff', grn = '#40ff60';
    for (let x = 0; x < W; x += 4) fill(mag, x, Math.floor(HY), 2, 1);
    const row = Math.round(HY + PPM * CAMH);
    fill(grn, W / 2 - 4, row, 9, 1);
    let line = 'BOX -';
    if (box) {
      const b = opaqueBox(box);
      fill(mag, b.x, b.y, b.w, 1); fill(mag, b.x, b.y + b.h - 1, b.w, 1);
      fill(mag, b.x, b.y, 1, b.h); fill(mag, b.x + b.w - 1, b.y, 1, b.h);
      line = `BOX ${b.w}X${b.h}${b.exact ? '' : '?'}`;
    }
    const L = g.local;
    const ax = Math.round(W / 2 - Math.sign(L.lean) * D.poses.contact_shift_m[Math.abs(L.lean)] * PPM);
    fill(grn, ax, row - 4, 1, 9);
    const lean = L.lean > 0 ? 'R' + L.lean : L.lean < 0 ? 'L' + -L.lean : 'C0';
    text(line, 4, 188, '#ffffff');
    text(`ROAD@200 ${pr.rowW[200]}`, 4, 198, '#ffffff');
    text(`${Math.round(L.v * 3.6)} KMH ${lean}`, 4, 208, '#ffffff');
  }

  function draw(g) {
    const pr = project(g);
    drawRoad(g, pr);
    drawSky(g, pr);
    const box = drawSprites(g, pr);
    if (opts.hud) {
      if (g.mode === 'title') drawTitle(g);
      else drawHUD(g);
      drawMessages(g);
    }
    if (opts.debug) drawDebug(g, pr, box);
    return pr;
  }

  root.Render = { init, draw, opts, tags, crashes };
})(window);

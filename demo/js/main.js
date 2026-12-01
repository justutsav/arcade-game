// Page glue: URL parameters, image loading, keyboard, the 60 Hz loop, display scaling and the capture API.
(function () {
  'use strict';
  const D = window.GAME_DATA;
  const q = new URLSearchParams(location.search);
  const capture = q.get('capture') === '1';
  const skins = ['player'].concat(D.palette.rivals.map(r => r.id));
  let rider = q.get('rider') || 'player';
  if (!skins.includes(rider)) { console.warn(`unknown rider "${rider}", using player`); rider = 'player'; }
  const seed = parseInt(q.get('seed'), 10);
  if (q.has('seed') && !Number.isFinite(seed)) console.warn(`invalid seed "${q.get('seed')}", using 1`);
  if (q.has('course') && !D.tracks.some(t => t.id === q.get('course'))) console.warn(`unknown course "${q.get('course')}", using ${D.tracks[0].id}`);
  const g = Sim.create(D, { seed: Number.isFinite(seed) ? seed : 1, autoplay: q.get('autoplay') === '1', rider,
    course: q.get('course') });
  Render.opts.debug = q.get('debug') === '1';
  // crashat=<seconds>: autoplay forces one thrown crash at that race time (for the demo video)
  const crashAt = parseFloat(q.get('crashat'));
  if (q.has('crashat') && !(crashAt >= 0)) console.warn(`invalid crashat "${q.get('crashat')}", ignored`);
  let crashForced = false;

  const screen = document.getElementById('screen');
  const canvas = document.createElement('canvas');
  canvas.width = 320; canvas.height = 224;
  const out = screen.getContext('2d');

  // Images: fixed relative paths (CONTRACT.md 5). A missing image is skipped with a warning.
  const images = { bg: {} };
  let pending = 0;
  function load(path, set) {
    pending++;
    const im = new Image();
    im.onload = () => { set(im); if (--pending === 0) start(); };
    im.onerror = () => { console.warn('image not found: ' + path); if (--pending === 0) start(); };
    im.src = path;
  }
  load('../assets/sheets/riders.png', im => images.riders = im);
  load('../assets/sheets/roadside.png', im => images.roadside = im);
  load('../assets/ui/font8.png', im => images.font = im);
  for (const t of D.palette.themes) {
    images.bg[t.id] = {};
    load(`../assets/backgrounds/${t.id}_far.png`, im => images.bg[t.id].far = im);
    load(`../assets/backgrounds/${t.id}_near.png`, im => images.bg[t.id].near = im);
  }

  // Keyboard.
  const down = {};
  let oneShot = { enter: false, course: null };
  const GAME_KEYS = ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Space'];
  addEventListener('keydown', e => {
    if (GAME_KEYS.includes(e.code)) e.preventDefault();
    if (e.repeat) return;
    down[e.code] = true;
    if (e.code === 'KeyP') { Render.opts.paused = !Render.opts.paused; if (capture) redraw(); return; }
    if (e.code === 'KeyG') { Render.opts.debug = !Render.opts.debug; if (capture) redraw(); return; }
    if (g.autoplay) Sim.takeOver(g);
    if (e.code === 'Enter') oneShot.enter = true;
    if (/^Digit[1-9]$/.test(e.code)) oneShot.course = +e.code.slice(5) - 1;
  });
  addEventListener('keyup', e => { down[e.code] = false; });
  addEventListener('blur', () => { for (const k in down) down[k] = false; });

  function input() {
    const k = c => !!down[c];
    const inp = {
      steer: (k('ArrowRight') || k('KeyD') ? 1 : 0) - (k('ArrowLeft') || k('KeyA') ? 1 : 0),
      throttle: k('ArrowUp') || k('KeyW'),
      brake: k('ArrowDown') || k('KeyS'),
      boost: k('ShiftLeft') || k('ShiftRight') || k('Space'),
      enter: oneShot.enter, course: oneShot.course,
    };
    oneShot = { enter: false, course: null };
    return inp;
  }

  function redraw() {
    Render.draw(g);
    out.imageSmoothingEnabled = false;
    out.drawImage(canvas, 0, 0, screen.width, screen.height);
  }

  function step(n) {
    for (let i = 0; i < n; i++) {
      if (Render.opts.paused) continue;
      Sim.step(g, input());
      if (g.autoplay && !crashForced && g.mode === 'race' && g.raceT >= crashAt && !g.local.crash) {
        crashForced = true;
        Sim.startCrash(g, g.local, 'thrown');
      }
    }
    window.demo.done = g.done;
    redraw();
  }

  function fit() {
    const k = Math.max(1, Math.min(4, Math.floor(innerWidth / 320), Math.floor(innerHeight / 224)));
    screen.width = 320 * k; screen.height = 224 * k;
    if (window.demo.ready) redraw();
  }

  // crash(kind): test and capture hook, starts a crash of that kind ('thrown' or 'slide') on the local rider at once
  function crash(kind) {
    if (kind !== 'thrown' && kind !== 'slide') throw new Error(`unknown crash kind "${kind}"`);
    Sim.startCrash(g, g.local, kind);
  }

  window.demo = { ready: false, canvas, step, done: false, crash };
  window.game = g;  // for tools/engine_check.py and the LAN client

  function start() {
    Render.init(canvas, images, D);
    fit();
    addEventListener('resize', fit);
    redraw();
    window.demo.ready = true;
    if (capture) return;  // only demo.step() advances the page
    let last = performance.now(), acc = 0;
    const frame = now => {
      acc = Math.min(acc + (now - last) / 1000, 0.1);  // after a stall, do not race to catch up
      last = now;
      let n = 0;
      while (acc >= Sim.DT) { acc -= Sim.DT; n++; }
      if (n) step(n);
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }
})();

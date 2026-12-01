// LAN client (CONTRACT.md 8.3): lobby, race relay and shared results over the LAN server's WebSocket.
// Active only when the page is served over http and the URL has lan=1; otherwise it does nothing.
// Never trusts the network: every message is checked before use, and player names reach the screen only through
// textContent and the bitmap font.
(function () {
  'use strict';
  const q = new URLSearchParams(location.search);
  if (q.get('lan') !== '1' || location.protocol !== 'http:' || !window.game) return;
  const D = window.GAME_DATA, g = window.game, DT = Sim.DT;
  const $ = id => document.getElementById(id);
  const SKINS = g.skins;
  const INFO = Object.fromEntries([['player', D.palette.player]].concat(D.palette.rivals.map(r => [r.id, r])));
  const COURSES = D.tracks.map(t => t.id);
  const STATE_EVERY = 3;  // ticks: own rider 20 times per second
  const AI_EVERY = 6;     // ticks: each AI rider 10 times per second, at most 8 per message (two messages for 16)
  const MAX_AI = 16, AI_PER_MSG = 8;
  const SNAP_Z = 20, SNAP_X = 4;  // metres: a larger error jumps instead of gliding
  const GLIDE = 0.15;     // share of the remaining error corrected per tick (settles in about 0.25 s)
  const SLOT = 1.4;       // metres between players on the start grid (riders touch within 0.9)
  const STALE = 30;       // ticks (0.5 s) without a message, then a remote rider is no longer moved on
  const MAX_ID = Number.MAX_SAFE_INTEGER;
  const MESSAGES = {
    'room full': 'The room is full (7 players). Try again later.',
    'skin taken': 'That rider is taken: pick another one.',
  };

  g.lan = true;  // the server starts and ends races (sim.js)
  let ws = null, myId = null, hostId = null, phase = null, players = [], asked = null;
  let racing = false, finished = false, results = null, ticks = 0, waiting = false, retryTimer = 0;
  let note = 'Type your name, pick a rider and join.', noteErr = false;
  let mySkin = SKINS.includes(q.get('rider')) ? q.get('rider') : 'player';
  const remotes = new Map();   // player id -> rider
  const aiRiders = new Map();  // AI index -> rider (guests only)

  // ---------- validation ----------
  const num = (v, lo, hi) => typeof v === 'number' && v >= lo && v <= hi;  // NaN and Infinity fail
  const int = (v, lo, hi) => Number.isInteger(v) && v >= lo && v <= hi;
  const isObj = v => v !== null && typeof v === 'object' && !Array.isArray(v);
  const okName = s => typeof s === 'string' && s.length >= 1 && s.length <= 12;
  const okRider = m => isObj(m) && num(m.z, 0, 1e5) && num(m.x, -30, 30) && num(m.v, 0, 120) && int(m.lean, -g.N, g.N);
  // optional crash fields of a state message (CONTRACT.md 8.2): all three or none
  const CRASH_KINDS = ['thrown', 'slide'];  // "ck" 0 and 1
  const okCrash = m => (m.crash === undefined && m.ck === undefined && m.cv === undefined) ||
    (int(m.crash, 1, 600) && (m.ck === 0 || m.ck === 1) && num(m.cv, 0, 120));
  const okPlayer = p => isObj(p) && int(p.id, 1, MAX_ID) && okName(p.name) && SKINS.includes(p.skin) &&
    typeof p.ready === 'boolean' && typeof p.host === 'boolean';
  const okResult = r => isObj(r) && int(r.id, 1, MAX_ID) && okName(r.name) && (r.time === null || num(r.time, 0, 3600));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const round = (v, step) => Math.round(v / step) * step;

  // ---------- connection ----------
  function send(m) { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); }
  function say(text, err) { note = text; noteErr = !!err; show(); }

  function hangUp() {
    const s = ws;
    ws = null;
    if (s) s.close();
  }

  function connect() {
    clearTimeout(retryTimer);
    hangUp();
    const name = $('lan-name').value.trim();
    if (!okName(name)) return say('Type a name of 1 to 12 characters.', true);
    if (!/^[\w -]+$/.test(name)) return say('Letters, digits, spaces, - and _ only.', true);  // what the server keeps
    if (!waiting) say('Connecting...');
    const s = ws = new WebSocket('ws://' + location.host + '/ws');
    s.onopen = () => s.send(JSON.stringify({ t: 'hello', name, skin: mySkin }));
    s.onmessage = e => { if (s === ws && typeof e.data === 'string') receive(e.data); };
    s.onclose = () => { if (s === ws) lost(); };
  }

  function lost() {
    ws = null; myId = null; hostId = null; phase = null; players = [];
    if (racing || results) endRace();
    if (waiting) { retryTimer = setTimeout(connect, 3000); return show(); }
    say('Connection lost. Check that the server is still running, then retry.', true);
  }

  function receive(text) {
    let m;
    try { m = JSON.parse(text); } catch (e) { return; }
    if (isObj(m) && typeof m.t === 'string' && Object.prototype.hasOwnProperty.call(ON, m.t)) ON[m.t](m);
  }

  const ON = {
    welcome(m) {
      if (!int(m.id, 1, MAX_ID) || typeof m.host !== 'boolean') return;
      myId = m.id; waiting = false; asked = mySkin;
      say('Connected.');
    },
    lobby(m) {
      if (!['lobby', 'countdown', 'race', 'results'].includes(m.phase) || !Array.isArray(m.players) ||
          m.players.length > 7 || !m.players.every(okPlayer)) return;
      phase = m.phase; players = m.players;
      const h = players.find(p => p.host);
      if (h) hostId = h.id;
      const me = players.find(p => p.id === myId);
      if (me && asked !== null) {  // first lobby after joining: the server gives a free rider if ours was taken
        if (me.skin !== asked) say(`That rider was taken: you ride ${INFO[me.skin].name}. Pick another one if you like.`);
        asked = null;
      }
      if (me && me.skin !== mySkin && !racing) setSkin(me.skin);
      if (phase === 'lobby' && (racing || results)) endRace();
      show();
    },
    countdown(m) {
      if (myId === null || !COURSES.includes(m.course) || !int(m.seed, 0, 0xffffffff)) return;
      startRace(m.course, m.seed);
    },
    state(m) {
      const r = racing && int(m.id, 1, MAX_ID) && remotes.get(m.id);
      if (r && okRider(m) && (m.brake === 0 || m.brake === 1) && okCrash(m)) aim(r, m);
    },
    ai(m) {
      if (!racing || hostId === myId || !Array.isArray(m.riders) || m.riders.length > AI_PER_MSG) return;
      for (const a of m.riders) {
        if (!okRider(a) || !int(a.i, 0, MAX_AI - 1) || !SKINS.includes(a.skin)) continue;
        let r = aiRiders.get(a.i);
        if (!r) {
          r = { skin: a.skin, kind: 'remote', ai: a.i, z: a.z, x: a.x, v: a.v, lean: 0, brake: false };
          aiRiders.set(a.i, r);
          g.riders.push(r);
        }
        r.skin = a.skin;
        aim(r, a);
      }
    },
    results(m) {
      if (!Array.isArray(m.order) || m.order.length > 7 || !m.order.every(okResult)) return;
      results = m.order;
      show();
    },
    left(m) {
      if (!int(m.id, 1, MAX_ID)) return;
      const r = remotes.get(m.id);
      if (r) { remotes.delete(m.id); g.riders = g.riders.filter(o => o !== r); }
      players = players.filter(p => p.id !== m.id);
      show();
    },
    host(m) {
      if (!int(m.id, 1, MAX_ID)) return;
      hostId = m.id;
      if (racing && m.id === myId) takeOverAI();
      show();
    },
    error(m) {
      if (typeof m.msg !== 'string') return;
      if (myId === null && m.msg.startsWith('race in progress')) {
        // late joiner: the server only lets people in between races, so knock again every few seconds
        waiting = true;
        hangUp();
        retryTimer = setTimeout(connect, 3000);
        return say('A race is on right now. You join the lobby as soon as it ends.');
      }
      if (myId === null) { waiting = false; hangUp(); }  // not let in: the join row comes back with Retry
      say(MESSAGES[m.msg] || m.msg.slice(0, 80), true);
    },
  };

  // ---------- race ----------
  function startRace(course, seed) {
    g.rng = seed >>> 0 || 1;
    g.localSkin = mySkin;
    Sim.startCourse(g, COURSES.indexOf(course));
    g.score = 0;
    racing = true; finished = false; results = null; ticks = 0;
    remotes.clear(); aiRiders.clear();
    // start grid: everyone side by side in lobby order, so nobody starts inside another rider
    const slot = id => (players.findIndex(p => p.id === id) - (players.length - 1) / 2) * SLOT;
    g.local.x = g.local.laneX = slot(myId);
    for (const p of players) {
      if (p.id === myId) continue;
      const r = { skin: p.skin, kind: 'remote', z: g.local.z, x: slot(p.id), v: 0, lean: 0, brake: false, name: p.name, id: p.id };
      r.tz = r.z; r.tx = r.x;
      remotes.set(p.id, r);
      g.riders.push(r);
    }
    // AI traffic: the host simulates it (in skins nobody rides, where possible). Guests build the same riders from
    // the shared seed and show them as remote riders that follow the host's messages; if the host leaves before
    // sending any, the new host still has them to take over.
    const free = SKINS.filter(s => !players.some(p => p.skin === s));
    let n = 0;
    g.riders = g.riders.filter(r => {
      if (r.kind !== 'ai') return true;
      if (n >= MAX_AI) return false;
      r.ai = n;
      if (free.length) r.skin = free[n % free.length];
      n++;
      if (hostId !== myId) { r.kind = 'remote'; r.tz = r.z; r.tx = r.x; aiRiders.set(r.ai, r); }
      return true;
    });
    show();
  }

  function endRace() {
    racing = false; finished = false; results = null;
    remotes.clear(); aiRiders.clear();
    Sim.loadCourse(g, g.courseIndex);
    g.mode = 'title'; g.modeT = 0; g.msg = null; g.card = null;
  }

  // New target from the network: the rider glides there in follow().
  function aim(r, m) {
    r.tz = m.z; r.tx = m.x; r.v = m.v; r.lean = m.lean; r.brake = m.brake === 1; r.age = 0;
    if (!m.crash) { r.crash = 0; return; }
    const kind = CRASH_KINDS[m.ck];
    if (!r.crash || r.crash_kind !== kind || r.crash_v !== m.cv) {
      // a new crash: the impact point from the fields, as sim.js keeps it for the local rider
      // shortcut: a crash first seen during its return phase takes the already moving x as the impact x (late joiners only).
      Object.assign(r, { crash_kind: kind, crash_v: m.cv, crash_x0: m.x,
        crash_z0: m.z - Sim.crashTravel(D.road.crash, m.cv, m.crash) });
    }
    r.crash = m.crash;
  }

  // Between messages a remote rider moves on at its last speed; the error to the target shrinks smoothly.
  // Riders stop at the end of the run-out (sim.js clamps z there) while keeping their speed. A rider with no
  // message for STALE ticks (hidden tab, Wi-Fi stall) stays where it was last seen.
  function follow(r) {
    const end = g.course.endZ, v = (r.age = (r.age || 0) + 1) > STALE ? 0 : r.v;
    // the crash plays on between messages (each message sets the exact tick again)
    if (r.crash && r.age <= STALE && r.crash < D.road.crash[r.crash_kind].total_ticks - 1) r.crash++;
    r.tz = Math.min(r.tz + v * DT, end);
    r.z = Math.min(r.z + v * DT, end);
    const ez = r.tz - r.z, ex = r.tx - r.x;
    r.z = Math.abs(ez) > SNAP_Z ? r.tz : r.z + ez * GLIDE;
    r.x = Math.abs(ex) > SNAP_X ? r.tx : r.x + ex * GLIDE;
  }

  // The host left mid-race and this browser is the new host: the AI riders carry on from their last known state.
  function takeOverAI() {
    for (const r of aiRiders.values()) {
      Object.assign(r, { kind: 'ai', z: r.tz, x: r.tx, style: g.styles[r.skin] || 'steady', vt: r.v, laneX: r.tx,
        think: 60, hold: 0 });
    }
    aiRiders.clear();
  }

  function riderMsg(r) {
    return { z: round(clamp(r.z, 0, 1e5), 0.01), x: round(clamp(r.x, -30, 30), 0.01), v: round(clamp(r.v, 0, 120), 0.1),
      lean: r.lean };
  }

  // Runs after every simulation tick (60 per second).
  function tick() {
    if (!racing || (g.mode !== 'race' && g.mode !== 'goal' && g.mode !== 'timeup')) return;
    for (const r of g.riders) if (r.kind === 'remote') follow(r);
    ticks++;
    const L = g.local;
    if (ticks % STATE_EVERY === 0) {
      send(Object.assign({ t: 'state' }, riderMsg(L), { brake: L.brake ? 1 : 0 },
        L.crash ? { crash: L.crash, ck: L.crash_kind === 'slide' ? 1 : 0, cv: round(clamp(L.crash_v, 0, 120), 0.1) } : {}));
    }
    if (hostId === myId && ticks % AI_EVERY === 0) {
      const list = g.riders.filter(r => r.kind === 'ai').map(r => Object.assign({ i: r.ai, skin: r.skin }, riderMsg(r)));
      for (let k = 0; k < list.length; k += AI_PER_MSG) send({ t: 'ai', riders: list.slice(k, k + AI_PER_MSG) });
    }
    // time up: a finish without a time, so the server can end the race as soon as everybody is done
    if (g.mode !== 'race' && !finished) {
      finished = true;
      send({ t: 'finish', time: g.mode === 'goal' ? round(g.result.time, 0.01) : null });
    }
  }

  const simStep = Sim.step;
  Sim.step = (game, inp) => { simStep(game, inp); if (game === g) tick(); };

  // ---------- lobby screen ----------
  function setSkin(s) {
    mySkin = s; g.localSkin = s;
    if (!racing) g.local.skin = s;
  }

  const skinButtons = SKINS.map(s => {
    const b = document.createElement('button'), sw = document.createElement('span');
    b.dataset.skin = s;
    sw.className = 'sw';
    sw.style.background = INFO[s].suit_primary;
    b.append(sw, document.createTextNode(''));
    b.addEventListener('click', () => {
      if (myId !== null) send({ t: 'skin', skin: s });
      else { setSkin(s); show(); }
    });
    $('lan-skins').append(b);
    return b;
  });

  for (const t of D.tracks) {
    const o = document.createElement('option');
    o.value = t.id; o.textContent = t.name;
    $('lan-course').append(o);
  }

  function show() {
    const joined = myId !== null, me = players.find(p => p.id === myId), isHost = joined && hostId === myId;
    $('lan').hidden = racing && !results;
    $('lan-status').textContent = note;
    $('lan-status').className = noteErr ? 'err' : '';
    $('lan-name').disabled = joined || waiting;
    $('lan-joinrow').hidden = joined || waiting;
    $('lan-join').textContent = noteErr && note !== MESSAGES['skin taken'] ? 'Retry' : 'Join';
    for (const b of skinButtons) {
      const s = b.dataset.skin, taken = players.some(p => p.skin === s && p.id !== myId);
      b.disabled = taken || (joined && phase !== 'lobby');
      b.setAttribute('aria-pressed', String(s === mySkin));
      b.lastChild.textContent = INFO[s].name + (taken ? ' (taken)' : '');
    }
    $('lan-room').hidden = !joined;
    $('lan-players').replaceChildren(...players.map(p => {
      const li = document.createElement('li'), sw = document.createElement('span');
      sw.className = 'sw';
      sw.style.background = INFO[p.skin].suit_primary;
      li.append(sw, document.createTextNode(`${p.name} - ${INFO[p.skin].name}${p.host ? ' [host]' : ''}` +
        `${p.ready ? ' - ready' : ''}${p.id === myId ? ' (you)' : ''}`));
      return li;
    }));
    $('lan-ready').setAttribute('aria-pressed', String(!!(me && me.ready)));
    $('lan-host').hidden = !isHost;
    $('lan-wait').hidden = isHost;
    $('lan-start').disabled = phase !== 'lobby';
    $('lan-lobby').hidden = !!results;
    $('lan-results').hidden = !results;
    if (results) {
      $('lan-order').replaceChildren(...results.map((r, i) => {
        const tr = document.createElement('tr');
        for (const v of [r.time === null ? '-' : i + 1, r.name, r.time === null ? 'did not finish' : r.time.toFixed(2) + ' s']) {
          const td = document.createElement('td');
          td.textContent = v;
          tr.append(td);
        }
        return tr;
      }));
    }
  }

  $('lan-join').addEventListener('click', connect);
  $('lan-name').addEventListener('keydown', e => { if (e.key === 'Enter') connect(); });
  $('lan-ready').addEventListener('click', () => {
    const me = players.find(p => p.id === myId);
    send({ t: 'ready', ready: !(me && me.ready) });
  });
  $('lan-start').addEventListener('click', () => send({ t: 'start', course: $('lan-course').value }));
  // typing in the lobby must not steer, pause or pick courses in the game behind it
  $('lan').addEventListener('keydown', e => e.stopPropagation());
  // pause would freeze this rider while everybody else races on
  addEventListener('keydown', e => {
    if (e.code === 'KeyP' && !$('lan').contains(e.target)) e.stopImmediatePropagation();
  }, true);

  const loopback = /^(127\.|localhost$|\[::1\]$)/.test(location.hostname);
  $('lan-addr').textContent = 'http://' + location.host + '/' +
    (loopback ? ' on this machine; friends use the LAN address the server printed' : '');
  show();
  $('lan-name').focus();
})();

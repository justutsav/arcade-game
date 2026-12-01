#!/usr/bin/env node
// Tarmac Comet LAN server (CONTRACT.md section 8): the project's static files plus one WebSocket room.
// Node standard library only. Meant for a trusted local network: never port-forward or expose it.
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');

const ROOT = fs.realpathSync(path.join(__dirname, '..'));
const MAPS = path.join(ROOT, 'assets', 'maps');
const ROAD = path.join(ROOT, 'assets', 'roads', 'road.json');
const SERVED = new Set(['demo', 'assets', 'design', 'video']); // the only top-level folders the game needs
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.png': 'image/png', '.gif': 'image/gif',
  '.css': 'text/css; charset=utf-8', '.mp4': 'video/mp4', '.md': 'text/markdown; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8',
};
const BASE_HEADERS = { 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY', 'Content-Security-Policy': "frame-ancestors 'none'",
  'Cross-Origin-Resource-Policy': 'same-origin' }; // no other site may frame the lobby or embed the files
const SKINS = ['player', 'r1', 'r2', 'r3', 'r4', 'r5', 'r6'];
const MAX_PLAYERS = 7;
const MAX_AI = 8;            // AI riders per ai message (CONTRACT 8.2); the host sends two for more
const MAX_AI_INDEX = 15;     // ai rider ids 0..15
const MAX_CONNS = 16;
const PER_ADDR = 4;          // open WebSocket connections per remote address (loopback exempt)
const CONNECTS_PER_10S = 10; // new WebSocket connections per remote address per 10 s (loopback exempt)
const MAX_SPEED = 120;       // m/s (CONTRACT 8.2 range of v): sets the fastest possible finish
const MAX_PAYLOAD = 1024;    // bytes per message
const RATE = 80;             // messages per second per client
const ABUSE = 20;            // dropped messages within one second before the connection is closed
const COUNTDOWN_MS = 3000;
const envMs = (name, def) => (/^\d+$/.test(process.env[name] || '') ? Number(process.env[name]) : def);
const RESULTS_DELAY_MS = envMs('TC_RESULTS_DELAY_MS', 20000); // results this long after the first finisher
const RESULTS_HOLD_MS = envMs('TC_RESULTS_HOLD_MS', 10000);   // results phase, then back to the lobby
const HELLO_MS = envMs('TC_HELLO_MS', 10000); // a connection that has not joined by then is closed
const IDLE_MS = envMs('TC_IDLE_MS', 30000);   // a connection silent this long is closed (browsers answer pings)
const PING_MS = envMs('TC_PING_MS', 10000);   // how often every connection is pinged and checked
const MIN_RACE_MS = envMs('TC_MIN_RACE_MS', -1); // -1: course length at MAX_SPEED (tests set it)
const RACE_MAX_MS = envMs('TC_RACE_MAX_MS', -1); // -1: from the course time limit (tests set it)
const WS_GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11';

const portArg = process.argv[2] || '8080';
const PORT = Number(portArg);
if (!/^\d+$/.test(portArg) || PORT < 1 || PORT > 65535) {
  console.error('usage: node server/server.js [port 1-65535]');
  process.exit(2);
}

// ---------- Host check (blocks DNS rebinding: only IP addresses and this machine's own names) ----------

const OWN_NAMES = new Set(['localhost', os.hostname().toLowerCase(), os.hostname().toLowerCase() + '.local']);

function hostOf(value) {
  try { return new URL('http://' + value).host; } catch { return ''; }
}

function allowedHost(hostHeader) {
  // userinfo, paths and lists would be normalised away by URL: refuse them outright
  const host = typeof hostHeader === 'string' && !/[@/\\,]/.test(hostHeader) ? hostOf(hostHeader) : '';
  const name = host.replace(/:\d+$/, '');
  return /^\d{1,3}(\.\d{1,3}){3}$/.test(name) || name.startsWith('[') || OWN_NAMES.has(name);
}

// ---------- Static files ----------

// Any segment starting with "." (covers "..", "." and dot-files) is refused, and so is any top-level folder
// other than the game's own. The exact, case-sensitive match also stops "Server" or "server." reaching server/
// on case-insensitive (macOS) or dot-stripping (Windows) filesystems.
const refusedParts = (parts) => parts.some((s) => s.startsWith('.')) || !SERVED.has(parts[0]);

// Returns the real path of the file to serve, or null. Checks the request as written and again after symlinks.
function resolveStatic(rawPath) {
  let p;
  try { p = decodeURIComponent(rawPath); } catch { return null; }
  if (!p.startsWith('/') || p.endsWith('/') || /[\\\0%]/.test(p)) return null; // "%" left = double encoding
  if (refusedParts(p.split('/').filter(Boolean))) return null;
  let real;
  try { real = fs.realpathSync(path.join(ROOT, p)); } catch { return null; }
  const rel = path.relative(ROOT, real);
  if (!rel || path.isAbsolute(rel) || refusedParts(rel.split(path.sep))) return null;
  if (!TYPES[path.extname(real).toLowerCase()]) return null;
  return real;
}

function reply(res, code, headers = {}) {
  res.writeHead(code, { ...BASE_HEADERS, 'Content-Type': 'text/plain; charset=utf-8', ...headers });
  res.end(code + '\n');
}

function onRequest(req, res) {
  if (!allowedHost(req.headers.host)) return reply(res, 403);
  if (req.method !== 'GET' && req.method !== 'HEAD') return reply(res, 405, { Allow: 'GET, HEAD' });
  const rawPath = req.url.split(/[?#]/)[0];
  if (rawPath === '/') return reply(res, 302, { Location: '/demo/index.html?lan=1' });
  const file = resolveStatic(rawPath);
  let st = null;
  try { st = file && fs.statSync(file); } catch { /* vanished: 404 below */ }
  if (!st || !st.isFile()) return reply(res, 404);
  // shortcut: no Range requests, so an .mp4 cannot be seeked; add them if the video page needs seeking.
  res.writeHead(200, { ...BASE_HEADERS, 'Content-Type': TYPES[path.extname(file).toLowerCase()],
    'Content-Length': st.size });
  if (req.method === 'HEAD') return res.end();
  fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
}

// ---------- WebSocket (RFC 6455, text frames only) ----------

const conns = new Set();
const utf8 = new TextDecoder('utf-8', { fatal: true });

// Browsers send Origin and Host in the same normalised form, so an exact match is enough and refuses tricks.
const sameOrigin = (req) => req.headers.origin === 'http://' + req.headers.host && allowedHost(req.headers.host);

const isLoopback = (a) => /^(127\.|::1$|::ffff:127\.)/.test(a || '');
const connects = new Map(); // remote address -> { since, n }: new connections in the current 10-s window

// 0 if this address may open another connection, else the HTTP status to refuse it with.
function addrLimit(addr) {
  if (isLoopback(addr)) return 0; // the host's own machine: its own tabs and tools
  const now = Date.now();
  let w = connects.get(addr);
  if (!w || now - w.since > 10000) connects.set(addr, (w = { since: now, n: 0 }));
  if (++w.n > CONNECTS_PER_10S) return 429;
  let open = 0;
  for (const c of conns) if (c.addr === addr) open++;
  return open >= PER_ADDR ? 503 : 0;
}

function onUpgrade(req, socket, head) {
  socket.on('error', () => socket.destroy());
  const addr = socket.remoteAddress;
  const key = req.headers['sec-websocket-key'];
  const valid = req.url === '/ws' && req.method === 'GET' &&
    /^websocket$/i.test(req.headers.upgrade || '') && /\bupgrade\b/i.test(req.headers.connection || '') &&
    req.headers['sec-websocket-version'] === '13' &&
    typeof key === 'string' && Buffer.from(key, 'base64').length === 16;
  const code = !valid ? 400 : !sameOrigin(req) ? 403 : conns.size >= MAX_CONNS ? 503 : addrLimit(addr) || 101;
  if (code !== 101) {
    socket.end(`HTTP/1.1 ${code} ${http.STATUS_CODES[code]}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n`);
    return;
  }
  const accept = crypto.createHash('sha1').update(key + WS_GUID).digest('base64');
  socket.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n' +
    `Sec-WebSocket-Accept: ${accept}\r\n\r\n`);
  socket.setNoDelay(true);
  socket.setKeepAlive(true, 5000); // a sleeping laptop or dropped Wi-Fi is noticed even with nothing to send
  const c = { socket, addr, buf: Buffer.alloc(0), closed: false, player: null, second: 0, count: 0, drops: 0,
    seen: Date.now() };
  conns.add(c);
  setTimeout(() => { if (!c.player) closeWs(c, 1008); }, HELLO_MS).unref();
  const guarded = (chunk) => {
    try { onData(c, chunk); } catch (e) {
      console.error('connection error, closing it:', e && e.message);
      closeWs(c, 1011);
    }
  };
  socket.on('data', guarded);
  socket.on('end', () => socket.destroy()); // the http server allows half-open sockets; a FIN means gone
  socket.on('close', () => { conns.delete(c); c.closed = true; leave(c); });
  if (head.length) guarded(head);
}

// Reassembles frames from TCP chunks. The length is checked before any payload is buffered.
function onData(c, chunk) {
  if (c.closed) return;
  c.buf = c.buf.length ? Buffer.concat([c.buf, chunk]) : chunk;
  while (!c.closed && c.buf.length >= 2) {
    const b0 = c.buf[0], b1 = c.buf[1];
    if (b0 & 0x70) return closeWs(c, 1002);          // reserved bits: no extensions negotiated
    if (!(b1 & 0x80)) return closeWs(c, 1002);       // client frames must be masked
    let len = b1 & 0x7f, off = 2;
    if (len === 127) return closeWs(c, 1009);        // 64-bit length: always over the limit
    if (len === 126) {
      if (c.buf.length < 4) return;
      len = c.buf.readUInt16BE(2);
      off = 4;
    }
    if (len > MAX_PAYLOAD) return closeWs(c, 1009);
    if (c.buf.length < off + 4 + len) return;        // wait for the rest of the frame
    const mask = c.buf.subarray(off, off + 4);
    const data = Buffer.from(c.buf.subarray(off + 4, off + 4 + len));
    for (let i = 0; i < len; i++) data[i] ^= mask[i & 3];
    c.buf = c.buf.subarray(off + 4 + len);
    onFrame(c, (b0 & 0x80) !== 0, b0 & 0x0f, data);
  }
}

// Close codes a peer may send (RFC 6455 7.4): 1004-1006 and 1015 are reserved, 1012-2999 unassigned here.
const validCloseCode = (n) => (n >= 1000 && n <= 1003) || (n >= 1007 && n <= 1011) || (n >= 3000 && n <= 4999);

function onFrame(c, fin, op, data) {
  c.seen = Date.now();
  const second = Math.floor(c.seen / 1000);
  if (second !== c.second) { c.second = second; c.count = 0; c.drops = 0; }
  if (op >= 8 && (!fin || data.length > 125 || op > 10)) return closeWs(c, 1002);
  if (op === 8) {
    if (!data.length) return closeWs(c, 1000);
    if (data.length === 1 || !validCloseCode(data.readUInt16BE(0))) return closeWs(c, 1002);
    try { utf8.decode(data.subarray(2)); } catch { return closeWs(c, 1007); }
    return closeWs(c, data.readUInt16BE(0));
  }
  if (op === 0 || (op < 8 && !fin)) return closeWs(c, 1002); // fragmented messages are never needed
  if (op === 2) return closeWs(c, 1003);
  if (op !== 1 && op !== 9 && op !== 10) return closeWs(c, 1002);
  if (++c.count > RATE) return drop(c);
  if (op === 9) return writeFrame(c, 10, data);
  if (op === 10) return;
  let msg;
  try { msg = JSON.parse(utf8.decode(data)); } catch (e) {
    return e instanceof SyntaxError ? drop(c) : closeWs(c, 1007); // TextDecoder throws TypeError
  }
  if (!isObj(msg) || !handle(c, msg)) drop(c);
}

function drop(c) {
  if (++c.drops > ABUSE) closeWs(c, 1008);
}

function writeFrame(c, op, payload) {
  if (c.closed && op !== 8) return;
  if (!c.socket.writable) return;
  if (c.socket.writableLength > 1 << 20) return c.socket.destroy(); // client stopped reading
  const n = payload.length;
  // shortcut: no 64-bit lengths; server messages stay far below 64 KB (at most 7 players).
  const head = n < 126 ? Buffer.from([0x80 | op, n]) : Buffer.from([0x80 | op, 126, n >> 8, n & 0xff]);
  c.socket.write(Buffer.concat([head, payload]));
}

function closeWs(c, code) {
  if (c.closed) return;
  c.closed = true;
  const p = Buffer.alloc(2);
  p.writeUInt16BE(code);
  writeFrame(c, 8, p);
  c.socket.end();
  setTimeout(() => c.socket.destroy(), 1000).unref();
  leave(c);
}

function send(c, msg) {
  writeFrame(c, 1, Buffer.from(JSON.stringify(msg)));
}

// ---------- Room ----------

const room = { phase: 'lobby', course: null, hostId: 0, players: new Map(), nextId: 1,
  raceStart: 0, minRaceMs: 0, raceMaxMs: 0 };
let timer = null; // the one pending phase change (countdown end, results delay, results hold)

function setTimer(ms, fn) {
  clearTimeout(timer);
  timer = setTimeout(fn, ms);
}

const isObj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const inRange = (v, lo, hi) => typeof v === 'number' && v >= lo && v <= hi; // NaN and Infinity fail
const isLean = (v) => Number.isInteger(v) && v >= -3 && v <= 3;

function riderFields(m) {
  if (!inRange(m.z, 0, 100000) || !inRange(m.x, -30, 30) || !inRange(m.v, 0, 120) || !isLean(m.lean)) return null;
  return { z: m.z, x: m.x, v: m.v, lean: m.lean };
}

// Optional crash fields of a state message (CONTRACT.md 8.2): {} when absent, null when any is wrong.
function crashFields(m) {
  if (m.crash === undefined && m.ck === undefined && m.cv === undefined) return {};
  if (!Number.isInteger(m.crash) || m.crash < 1 || m.crash > 600 || (m.ck !== 0 && m.ck !== 1) || !inRange(m.cv, 0, 120)) return null;
  return { crash: m.crash, ck: m.ck, cv: m.cv };
}

function cleanName(n) {
  const s = typeof n === 'string' ? n.replace(/[^A-Za-z0-9 _-]/g, '').trim().slice(0, 12).trim() : '';
  return s || 'RIDER';
}

// The course file (CONTRACT 4), or null when the id or the file is not valid.
function loadCourse(id) {
  if (typeof id !== 'string' || !/^[A-Za-z0-9_-]{1,64}$/.test(id)) return null;
  try {
    if (!fs.readdirSync(MAPS).includes(id + '.json')) return null;
    const course = JSON.parse(fs.readFileSync(path.join(MAPS, id + '.json'), 'utf8'));
    return isObj(course) && course.id === id ? course : null;
  } catch { return null; }
}

// Fastest possible race in ms: course length (segments x segment_m from road.json) at MAX_SPEED. 0 if unknown.
function fastestMs(course) {
  let segs = 0, segM = 0;
  for (const s of Array.isArray(course.sections) ? course.sections : []) {
    for (const n of isObj(s) && Array.isArray(s.len) ? s.len : []) if (inRange(n, 0, 1e6)) segs += n;
  }
  try { segM = JSON.parse(fs.readFileSync(ROAD, 'utf8')).road.segment_m; } catch { return 0; }
  return inRange(segM, 0.01, 100) ? (segs * segM / MAX_SPEED) * 1000 : 0;
}

// Longest race in ms: the arcade time limit with every checkpoint bonus, plus a minute; at most 3600 s.
function longestMs(course) {
  const cps = Array.isArray(course.checkpoints) ? course.checkpoints.length : 0;
  const bonus = inRange(course.checkpoint_bonus_s, 0, 3600) ? course.checkpoint_bonus_s : 30;
  const s = inRange(course.time_limit_s, 1, 3600) ? course.time_limit_s + bonus * cps + 60 : 3600;
  return Math.min(s, 3600) * 1000;
}

function broadcast(msg, except) {
  const payload = Buffer.from(JSON.stringify(msg));
  for (const p of room.players.values()) if (p !== except) writeFrame(p.c, 1, payload);
}

function broadcastLobby() {
  broadcast({ t: 'lobby', phase: room.phase, course: room.course, players: [...room.players.values()].map(
    (p) => ({ id: p.id, name: p.name, skin: p.skin, ready: p.ready, host: p.id === room.hostId })) });
}

function error(c, msg) {
  send(c, { t: 'error', msg });
  return true;
}

function showResults() {
  const all = [...room.players.values()];
  const order = all.filter((p) => p.time !== null).sort((a, b) => a.time - b.time)
    .concat(all.filter((p) => p.time === null)) // did not finish: last, time null
    .map((p) => ({ id: p.id, name: p.name, time: p.time }));
  room.phase = 'results';
  broadcast({ t: 'results', order });
  broadcastLobby();
  setTimer(RESULTS_HOLD_MS, () => {
    room.phase = 'lobby';
    room.course = null;
    for (const p of room.players.values()) { p.ready = false; p.time = null; p.out = false; }
    broadcastLobby();
  });
}

const allFinished = () => [...room.players.values()].every((p) => p.time !== null || p.out); // out: time ran out

function leave(c) {
  const p = c.player;
  if (!p) return;
  c.player = null;
  room.players.delete(p.id);
  if (!room.players.size) {
    clearTimeout(timer);
    Object.assign(room, { phase: 'lobby', course: null, hostId: 0 });
    return;
  }
  broadcast({ t: 'left', id: p.id });
  if (room.hostId === p.id) {
    room.hostId = room.players.keys().next().value; // longest-present player
    broadcast({ t: 'host', id: room.hostId });
  }
  if (room.phase === 'race' && allFinished()) return showResults();
  broadcastLobby();
}

// Each handler reads only its documented keys and returns false for a malformed message (counted as abuse).
const HANDLERS = new Map(Object.entries({
  hello(c, m) {
    if (c.player) return true;
    if (room.phase !== 'lobby') return error(c, 'race in progress: join after the results');
    if (room.players.size >= MAX_PLAYERS) return error(c, 'room full');
    const taken = new Set([...room.players.values()].map((p) => p.skin));
    const skin = SKINS.includes(m.skin) && !taken.has(m.skin) ? m.skin : SKINS.find((s) => !taken.has(s));
    const p = { id: room.nextId++, name: cleanName(m.name), skin, ready: false, time: null, out: false, c };
    room.players.set(p.id, p);
    c.player = p;
    if (!room.hostId) room.hostId = p.id;
    send(c, { t: 'welcome', id: p.id, host: room.hostId === p.id });
    broadcastLobby();
    return true;
  },
  skin(c, m, p) {
    if (!p || !SKINS.includes(m.skin)) return false;
    if (room.phase !== 'lobby') return error(c, 'skins can change only in the lobby');
    for (const q of room.players.values()) if (q !== p && q.skin === m.skin) return error(c, 'skin taken');
    p.skin = m.skin;
    broadcastLobby();
    return true;
  },
  ready(c, m, p) {
    if (!p || typeof m.ready !== 'boolean') return false;
    if (room.phase !== 'lobby') return true;
    p.ready = m.ready;
    broadcastLobby();
    return true;
  },
  start(c, m, p) {
    if (!p) return false;
    if (p.id !== room.hostId) return error(c, 'only the host can start');
    if (room.phase !== 'lobby') return error(c, 'not in the lobby');
    const course = loadCourse(m.course);
    if (!course) return error(c, 'unknown course');
    room.minRaceMs = MIN_RACE_MS >= 0 ? MIN_RACE_MS : fastestMs(course);
    if (MIN_RACE_MS < 0 && !(room.minRaceMs > 0)) return error(c, 'course or road data unreadable');
    room.raceMaxMs = RACE_MAX_MS >= 0 ? RACE_MAX_MS : longestMs(course);
    room.phase = 'countdown';
    room.course = m.course;
    for (const q of room.players.values()) { q.time = null; q.out = false; }
    broadcast({ t: 'countdown', course: room.course, seed: crypto.randomInt(1, 2 ** 31 - 1), start_in_ms: COUNTDOWN_MS });
    broadcastLobby();
    setTimer(COUNTDOWN_MS, () => {
      room.phase = 'race';
      room.raceStart = Date.now();
      setTimer(room.raceMaxMs, showResults); // nobody finished in time: end the race anyway
      broadcastLobby();
    });
    return true;
  },
  state(c, m, p) {
    if (!p || room.phase !== 'race') return true; // late or early packets are normal: ignore quietly
    const f = riderFields(m), k = crashFields(m);
    if (!f || !k || (m.brake !== 0 && m.brake !== 1)) return false;
    broadcast({ t: 'state', id: p.id, ...f, brake: m.brake, ...k }, p);
    return true;
  },
  ai(c, m, p) {
    if (!p || room.phase !== 'race' || p.id !== room.hostId) return true;
    if (!Array.isArray(m.riders) || m.riders.length > MAX_AI) return false;
    const riders = [];
    for (const r of m.riders) {
      const f = isObj(r) && riderFields(r);
      if (!f || !Number.isInteger(r.i) || r.i < 0 || r.i > MAX_AI_INDEX || !SKINS.includes(r.skin)) return false;
      riders.push({ i: r.i, skin: r.skin, ...f });
    }
    broadcast({ t: 'ai', riders }, p);
    return true;
  },
  finish(c, m, p) {
    if (!p || room.phase !== 'race' || p.time !== null || p.out) return true;
    if (m.time === null) { // time ran out: done without a time, listed with the non-finishers
      p.out = true;
      if (allFinished()) showResults();
      return true;
    }
    if (!inRange(m.time, 0, 3600)) return false;
    // The server's clock ranks the race; the client's own time is only a claim.
    const ms = Date.now() - room.raceStart;
    if (ms < room.minRaceMs) return false; // faster than the course allows
    p.time = Math.round(ms) / 1000;
    if (allFinished()) showResults();
    else if ([...room.players.values()].filter((q) => q.time !== null).length === 1) {
      setTimer(RESULTS_DELAY_MS, showResults);
    }
    return true;
  },
}));

function handle(c, m) {
  const h = typeof m.t === 'string' ? HANDLERS.get(m.t) : undefined;
  return h ? h(c, m, c.player) : false;
}

// ---------- Start ----------

// Ping everyone; close connections silent for IDLE_MS (a sleeping host must not keep the host role).
setInterval(() => {
  const now = Date.now();
  for (const c of conns) {
    if (now - c.seen > IDLE_MS) closeWs(c, 1001);
    else writeFrame(c, 9, Buffer.alloc(0));
  }
  for (const [addr, w] of connects) if (now - w.since > 10000) connects.delete(addr);
}, PING_MS);

const server = http.createServer(onRequest);
server.on('upgrade', onUpgrade);
server.on('error', (e) => {
  console.error(`cannot listen on port ${PORT}: ${e.message}`);
  process.exit(1);
});
server.listen(PORT, '0.0.0.0', () => {
  const lan = Object.values(os.networkInterfaces()).flat()
    .filter((a) => a && a.family === 'IPv4' && !a.internal).map((a) => a.address);
  console.log(`Tarmac Comet LAN server, port ${PORT}. Friends on the same network open:`);
  for (const a of lan) console.log(`  http://${a}:${PORT}/`);
  console.log(`  http://127.0.0.1:${PORT}/   (this machine)`);
  console.log('Trusted local network only: do not port-forward or expose this server to the internet.');
});

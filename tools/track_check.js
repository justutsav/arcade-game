// Checks every assets/maps/<course>.json (files starting with "_" are skipped): `node tools/track_check.js`.
// Walks each course with the camera model of CONTRACT.md section 2 and prints the numbers; exits 1 on a violation.
const fs = require('fs');
const path = require('path');
const Track = require('../demo/js/track.js');

const root = path.join(__dirname, '..');
const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const { camera: cam, road } = read('assets/roads/road.json');
const palette = read('design/palette.json');
const SMALL = new Set(['beacon_bollard', 'flag_pole', 'snow_pole']); // small poles and bollards: 0.6 m, others 1.5 m
const SPAN = /\/(gantry|checkpoint|goal|ice_arch)$/; // centred, span the road
const [ROW_MIN, ROW_MAX] = road.hill_horizon_rows;
const KMH250 = 250 / 3.6;

const files = fs.readdirSync(path.join(root, 'assets/maps')).filter((f) => f.endsWith('.json') && !f.startsWith('_')).sort();
const bad = [];
const fail = (id, msg) => bad.push(`${id}: ${msg}`);

for (const f of files) {
  const track = read('assets/maps/' + f);
  const id = track.id;
  const { segments, length_m } = Track.expand(track, road);
  const n = segments.length;
  const theme = palette.themes.find((t) => t.id === track.theme);
  if (!theme) fail(id, `unknown theme ${track.theme}`);

  // road height at metre s along the course (linear inside a segment)
  const h = (s) => { const i = Math.min(n - 1, Math.max(0, Math.floor(s / road.segment_m))); const t = s / road.segment_m - i; return segments[i].y0 + (segments[i].y1 - segments[i].y0) * Math.min(1, Math.max(0, t)); };
  // camera on a segment boundary, at the road height under the player + cam_h, no pitch; road points 1 m or more ahead
  let tipMin = Infinity, tipMax = -Infinity, endMin = Infinity, endMax = -Infinity;
  const tops = [];
  for (let i = 0; i + road.draw_segments < n; i++) {
    const camY = h(i * road.segment_m + cam.player_z_m) + cam.cam_h_m;
    let top = Infinity;
    for (let k = 2; k <= road.draw_segments; k++) {
      const row = cam.horizon_y + cam.f_px * (camY - segments[i + k - 1].y1) / (k * road.segment_m);
      if (row < top) top = row;
      if (k === road.draw_segments) { endMin = Math.min(endMin, row); endMax = Math.max(endMax, row); }
    }
    tipMin = Math.min(tipMin, top); tipMax = Math.max(tipMax, top); tops.push(top);
  }
  // hill_horizon_rows are the reference p1/p99 (note 02 A5, reference min 81): each course must reach them within
  // +-6 rows (p1 80..92, p99 153..165) and never pass 75 / 170.
  tops.sort((a, b) => a - b);
  const p1 = tops[Math.round(0.01 * (tops.length - 1))], p99 = tops[Math.round(0.99 * (tops.length - 1))];
  const flat = tops.filter((t) => Math.abs(t - (cam.horizon_y + cam.f_px * cam.cam_h_m / (road.draw_segments * road.segment_m))) < 0.05).length / tops.length;
  if (p1 < ROW_MIN - 6 || p1 > ROW_MIN + 6 || p99 < ROW_MAX - 6 || p99 > ROW_MAX + 6 || tipMin < 75 || tipMax > 170)
    fail(id, `far road tip rows p1 ${p1.toFixed(1)} p99 ${p99.toFixed(1)} (min ${tipMin.toFixed(1)} max ${tipMax.toFixed(1)}): need p1 ${ROW_MIN}+-6, p99 ${ROW_MAX}+-6, within 75..170`);
  const curveShare = (t) => (100 * segments.filter((s) => Math.abs(s.curve) * 180 / Math.PI >= t - 1e-9).length / n).toFixed(1);

  const maxCurve = Math.max(...track.sections.map((s) => Math.abs(s.curve || 0)));
  if (maxCurve > road.curve_max_deg_per_segment + 1e-9) fail(id, `curve ${maxCurve} above ${road.curve_max_deg_per_segment}`);
  const ys = segments.flatMap((s) => [s.y0, s.y1]);

  // checkpoints and goal
  const cps = track.checkpoints;
  if (cps.length !== 2 || cps.some((c, j) => c <= 0 || c >= n - 1 || (j && c <= cps[j - 1]))) fail(id, `checkpoints ${cps} not 2 ascending indexes inside 0..${n - 1}`);
  const stages = [cps[0], cps[1] - cps[0], n - cps[1]].map((x) => (x * road.segment_m / 1000).toFixed(2) + ' km');
  const t230 = (cps[0] * road.segment_m) / (230 / 3.6);
  if (track.time_limit_s < t230) fail(id, `time_limit_s ${track.time_limit_s} below stage 1 at 230 km/h (${t230.toFixed(1)} s)`);
  if (!segments[12].sprites.some((s) => s.object === `${track.theme}/gantry` && s.x === 0)) fail(id, 'no start gantry at 12');
  if (!segments[n - 1].sprites.some((s) => s.object === `${track.theme}/goal` && s.x === 0)) fail(id, `no goal gate at ${n - 1}`);
  for (const c of cps) if (!segments[c].sprites.some((s) => s.object === `${track.theme}/checkpoint` && s.x === 0)) fail(id, `no checkpoint banner at ${c}`);

  // scenery rules
  const known = new Set(Object.keys(read('assets/sheets/roadside.json').frames)); // what the engine can draw
  const used = new Set();
  for (const r of track.scenery) {
    used.add(r.object);
    if (!known.has(r.object)) fail(id, `scenery key ${r.object} is not in the roadside atlas`);
    if (typeof r.x_m === 'number') { if (!SPAN.test(r.object)) fail(id, `${r.object} placed at x_m ${r.x_m}`); continue; }
    const obj = theme && theme.objects.find((o) => `${theme.id}/${o.id}` === r.object.replace(/_l$/, '')); // _l = mirrored sign
    const min = SMALL.has(r.object.split('/')[1]) ? 0.6 : 1.5;
    if (obj && r.offset_m - obj.w_m / 2 < min - 1e-9) fail(id, `${r.object} offset ${r.offset_m} m leaves ${(r.offset_m - obj.w_m / 2).toFixed(2)} m, needs ${min}`);
  }
  if (theme) for (const o of theme.objects) if (!used.has(`${theme.id}/${o.id}`)) fail(id, `object ${o.id} unused`);

  // density: gaps between segments that carry any theme object
  const hits = [];
  let placed = 0, placedAll = 0;
  segments.forEach((s, i) => { const t = s.sprites.filter((p) => !/\/(gantry|checkpoint|goal)$/.test(p.object)); placed += t.length; placedAll += s.sprites.length; if (t.length) hits.push(i); });
  let gap = 0, gapAt = 0;
  for (let j = 1; j < hits.length; j++) if (hits[j] - hits[j - 1] > gap) { gap = hits[j] - hits[j - 1]; gapAt = hits[j - 1]; }
  const gapS = gap * road.segment_m / KMH250;
  if (gapS > 2) fail(id, `longest scenery-free gap ${gap} segments (${gapS.toFixed(1)} s at 250 km/h) after segment ${gapAt}`);

  // route clearance: closest approach of two stretches more than 200 segments apart (the map must not cross itself)
  const pts = Track.path(segments, road.segment_m);
  let clear = Infinity;
  for (let i = 0; i < n; i += 4) for (let j = i + 200; j < n; j += 4) clear = Math.min(clear, Math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]));
  if (clear < 60) fail(id, `route comes within ${clear.toFixed(0)} m of itself`);
  const end = pts[n];

  console.log(`${id} (${track.theme}, order ${track.order})
  segments ${n}   length ${(length_m / 1000).toFixed(3)} km   at 250 km/h ${(length_m / KMH250).toFixed(1)} s
  max |curve| ${maxCurve} deg/seg   height ${Math.min(...ys).toFixed(1)}..${Math.max(...ys).toFixed(1)} m (range ${(Math.max(...ys) - Math.min(...ys)).toFixed(1)} m)
  far road tip row (top of visible road) ${tipMin.toFixed(1)}..${tipMax.toFixed(1)}, p1 ${p1.toFixed(1)} p99 ${p99.toFixed(1)} (reference ${ROW_MIN} / ${ROW_MAX}), flat (row 128) ${(100 * flat).toFixed(1)} %; row of the point 164 segments ahead ${endMin.toFixed(1)}..${endMax.toFixed(1)}
  segments with |curve| >= 0.2 / 0.3 / 0.4 deg: ${curveShare(0.2)} / ${curveShare(0.3)} / ${curveShare(0.4)} %
  checkpoints ${cps}   stages ${stages.join(' / ')}   time_limit_s ${track.time_limit_s} (stage 1 at 230 km/h: ${t230.toFixed(1)} s)   bonus ${track.checkpoint_bonus_s} s
  scenery: ${placed} theme objects (${placedAll} with gantries/banners), ${(placed / (length_m / 1000)).toFixed(0)} per km, rules ${track.scenery.length}, longest free gap ${gap} segments = ${gapS.toFixed(2)} s at 250 km/h
  route clearance ${clear.toFixed(0)} m, end point ${end.map((v) => v.toFixed(0)).join(', ')} m`);
}
if (bad.length) { console.error('PROBLEMS:\n' + bad.join('\n')); process.exit(1); }
console.log(`track_check OK: ${files.length} courses`);

// Self-check for demo/js/track.js: run with `node tools/track_selfcheck.js`
const assert = require('assert');
const Track = require('../demo/js/track.js');
const road = { segment_m: 3, band_segments: 3, half_width_m: 5 };
const track = {
  id: 't', sections: [
    { len: [0, 10, 0] },                          // straight
    { len: [10, 70, 10], curve: 1, hill: 6 },     // right turn, climbs 6 m
    { len: [0, 10, 0] },
  ],
  scenery: [{ object: 'tree', side: 'both', offset_m: 2, every: 5, from: 0 }, { object: 'gantry', x_m: 0, every: 1, from: 3, to: 3 }],
  checkpoints: [50],
};
const { segments, length_m } = Track.expand(track, road);
assert.strictEqual(segments.length, 110);
assert.strictEqual(length_m, 330);
assert.strictEqual(segments[0].curve, 0);
assert.ok(Math.abs(segments[50].curve - Math.PI / 180) < 1e-12, 'hold curve = 1 degree per segment');
assert.ok(Math.abs(segments[109].y1 - 6) < 1e-9, 'ends 6 m up');
for (let i = 1; i < segments.length; i++) assert.ok(Math.abs(segments[i].y0 - segments[i - 1].y1) < 1e-9, 'height is continuous');
assert.deepStrictEqual(segments[0].sprites, [{ object: 'tree', x: -7 }, { object: 'tree', x: 7 }]);
assert.ok(segments[50].checkpoint && segments[109].goal);
assert.deepStrictEqual(segments[3].sprites, [{ object: 'gantry', x: 0 }], 'x_m places one sprite at an absolute position');
assert.deepStrictEqual([segments[0].band, segments[3].band, segments[6].band], [0, 1, 0]);
// total heading: enter 10 (ease-in sum) + hold 70 + leave 10, must be a right turn of 70..90 degrees
const total = segments.reduce((a, s) => a + s.curve, 0) * 180 / Math.PI;
assert.ok(total > 70 && total < 90, `total heading ${total}`);
const pts = Track.path(segments, road.segment_m);
assert.strictEqual(pts.length, 111);
assert.ok(pts[10][0] === 0 && Math.abs(pts[10][1] - 30) < 1e-9, 'first 10 segments go straight north');
assert.ok(pts[110][0] > 100, 'right turn ends east of the start');
// physics: 1 degree per 3 m segment = radius 171.9 m; at 41 m/s lean = atan(41^2/(171.9*9.81)) = 44.9 degrees
assert.ok(Math.abs(Track.leanDeg(segments[50], 3, 41) - 44.9) < 0.1, String(Track.leanDeg(segments[50], 3, 41)));
assert.throws(() => Track.expand({ id: 'bad', sections: [{ len: [0, 0, 0] }] }, road));
console.log('track.js self-check OK: total heading', total.toFixed(2), 'deg; end point', pts[110].map((v) => v.toFixed(1)).join(', '));

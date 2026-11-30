// Track geometry shared by the game engine (browser, classic <script>) and the tools (node).
// Pure functions, no DOM. Data formats: CONTRACT.md section 4.
(function (root) {
  'use strict';

  const easeIn = (a, b, t) => a + (b - a) * t * t;
  const easeInOut = (a, b, t) => a + (b - a) * (0.5 - Math.cos(t * Math.PI) / 2);

  // track: one assets/maps/<course>.json object. road: the "road" block of assets/roads/road.json.
  // Returns { segments, length_m }. Each segment:
  //   { index, curve, y0, y1, band, checkpoint, goal, sprites }
  //   curve  heading change over this segment in radians, + = right
  //   y0/y1  road height in metres at the segment's start/end
  //   band   0 or 1: alternating light/dark colour band
  //   sprites [{ object, x }]  x = signed lateral position of the object's base in metres from the road centre
  function expand(track, road) {
    const segments = [];
    let y = 0;
    for (const s of track.sections) {
      const [enter, hold, leave] = s.len;
      const n = enter + hold + leave;
      if (!(n > 0)) throw new Error(`track ${track.id}: section with no length`);
      const c = (s.curve || 0) * Math.PI / 180;
      const yStart = y, yEnd = y + (s.hill || 0);
      for (let i = 0; i < n; i++) {
        const curve = i < enter ? easeIn(0, c, i / enter)
          : i < enter + hold ? c
          : easeInOut(c, 0, (i - enter - hold) / leave);
        segments.push({
          index: segments.length,
          curve,
          y0: easeInOut(yStart, yEnd, i / n),
          y1: easeInOut(yStart, yEnd, (i + 1) / n),
          band: Math.floor(segments.length / road.band_segments) % 2,
          checkpoint: false,
          goal: false,
          sprites: [],
        });
      }
      y = yEnd;
    }
    const last = segments.length - 1;
    for (const r of track.scenery || []) {
      if (!(r.every > 0)) throw new Error(`track ${track.id}: scenery rule for ${r.object} needs every > 0`);
      const edge = road.half_width_m + (r.offset_m || 0);
      for (let i = Math.max(0, r.from || 0); i <= Math.min(last, r.to == null ? last : r.to); i += r.every) {
        if (typeof r.x_m === 'number') { segments[i].sprites.push({ object: r.object, x: r.x_m }); continue; }
        if (r.side !== 'right') segments[i].sprites.push({ object: r.object, x: -edge });
        if (r.side !== 'left') segments[i].sprites.push({ object: r.object, x: edge });
      }
    }
    for (const i of track.checkpoints || []) {
      if (!segments[i]) throw new Error(`track ${track.id}: checkpoint ${i} is past the end (${last})`);
      segments[i].checkpoint = true;
    }
    segments[last].goal = true;
    return { segments, length_m: segments.length * road.segment_m };
  }

  // Top-down route in metres: starts at (0, 0) heading north (+y); x grows to the east (right turns go east).
  function path(segments, segment_m) {
    let x = 0, y = 0, heading = 0;
    const pts = [[0, 0]];
    for (const s of segments) {
      heading += s.curve;
      x += Math.sin(heading) * segment_m;
      y += Math.cos(heading) * segment_m;
      pts.push([x, y]);
    }
    return pts;
  }

  // Lean angle in degrees a bike needs on this segment at speed v (m/s): atan(v^2 * curvature / g), + = right.
  function leanDeg(segment, segment_m, v) {
    return Math.atan(v * v * (segment.curve / segment_m) / 9.81) * 180 / Math.PI;
  }

  const Track = { expand, path, leanDeg };
  if (typeof module !== 'undefined' && module.exports) module.exports = Track;
  else root.Track = Track;
})(typeof window !== 'undefined' ? window : globalThis);

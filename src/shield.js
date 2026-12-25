// shield.js - heat shield of the ship: every tile modelled, no tile left out; the field drapes over the catch pin housings
import { Geo, V, M, D2R, TAU, rng, lut } from './kernel.js';
import { R, ZB, ZT, RT, shipR, surf, onHull, sstep, clipH, area2, vn, tileTint, HEX, tile, drape } from './shipgeo.js';
// outline measured on photographs of the finished ships S39 - S42: half-angle of the hexagon field over height
export const LIP = 38.95;
const EDGE = [[0, 88], [13, 88], [13.001, 115.5], [18.6, 79], [LIP, 79], [LIP + .001, 104], [39.85, 111], [39.851, 131.4], [41.62, 131.4], [42.41, 111], [44.5, 105], [47.45, 106], [47.451, 200], [60, 200]];
export const tileEdge = z => lut(EDGE, z);
// black block insulation between the hexagon field and the bare steel, convex pieces in (azimuth, height)
const BLOCKS = [[[95, 7.3], [104, 7.3], [104, 13], [95, 13]], [[104, 7.3], [113, 6.6], [115.5, 6.6], [115.5, 13], [104, 13]], [[79, 18.6], [115.5, 13], [115.5, 21.7], [79, 21.7]], [[79, 21.7], [104, 21.7], [104, 36.4], [79, 36.4]], [[79, 36.4], [103.5, 36.4], [131.4, 37.73], [131.4, LIP], [79, LIP]], [[104, LIP], [131.4, LIP], [131.4, 39.85], [111, 39.85]]];
// relief under the tiles: the bell-shaped housing of the catch pin (azimuth 90) and the rounded box beside it
export const PIN = { az: 90, z: LIP, w: .62, h: .86, d: .42 };
export function bump(az, z) {
  const x = (az - PIN.az) * D2R * R, y = z - PIN.z; let b = 0;
  if (y > -.02 && y < .95 && Math.abs(x) < .72) { const t = Math.max(0, y) / .66, a = .205 + .035 * t, e = .63 - .20 * sstep(0, 1, t), D = PIN.d * (1 - .24 * t) * (1 - sstep(.46, .90, y)), q = Math.min(1, Math.max(0, (Math.abs(x) - a) / (e - a))); // flat face, rounded shoulders, concave flanks that run out into the field
    const f = 1 - sstep(0, 1, Math.pow(q, .80)); b = Math.max(b, D * f * (1 - .05 * (x / .25) ** 2 * (q <= 0 ? 1 : 0) - (q > 0 ? .05 * (a / .25) ** 2 * f : 0))); }
  const X = x + .80, Y = y - .94, dx = Math.abs(X) - .20, dy = Math.abs(Y) - .28, s = Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(0, Math.max(dx, dy)); if (s < .2) b = Math.max(b, .135 * (1 - sstep(.035, .165, s)));
  return b;
}
const inBump = (a, z) => { a = Math.abs(a); return a > 73 && a < 101 && z > LIP - .3 && z < 40.6; };
// split a polygon (azimuth, z) against the field outline; s = side
function clipField(p, s) {
  const zs = p.map(a => a[1]), z0 = Math.min(...zs), z1 = Math.max(...zs), aa = p.map(a => s * a[0]), a0 = Math.min(...aa), a1 = Math.max(...aa); let lo = Math.min(tileEdge(z0), tileEdge(z1)), hi = Math.max(tileEdge(z0), tileEdge(z1)); for (const [z, e] of EDGE) if (z > z0 && z < z1) { lo = Math.min(lo, e); hi = Math.max(hi, e); }
  if (a1 <= lo) return [p]; if (a0 >= hi) return []; const out = [];
  for (let i = 0; i + 1 < EDGE.length; i++) { const [za, ea] = EDGE[i], [zb, eb] = EDGE[i + 1]; if (zb <= z0 || za >= z1 || zb - za < .05) continue; let q = clipH(p, a => za - a[1]); q = clipH(q, a => a[1] - zb); q = clipH(q, a => (s * a[0] - (ea + (eb - ea) * (a[1] - za) / (zb - za)))); if (q.length > 2) out.push(q); } return out;
}
const H = .042;
export function shipTiles(o = {}) {
  const g = new Geo('Ship_HeatShield'), rnd = rng(1959), bev = o.bev !== false, pins = o.pins !== false; let count = 0;
  // zones: [z0, z1, tiles per 360 deg, row pitch]; half-size tiles cover the three dome weld seams
  const N0 = 120, h0 = .2041, zones = []; let z = .06; for (const b of [4.96, 21.80, 31.12]) { zones.push([z, b, N0, h0]); zones.push([b, b + 1.02, N0 * 2, h0 / 2]); z = b + 1.02; } { let e = ZB; while (TAU * shipR(e) / N0 > .2356 * .895) e += .02; zones.push([z, e, N0, zc => h0 / Math.hypot(1, (shipR(zc + .02) - shipR(zc - .02)) / .04)]); z = e; }
  for (const n of [108, 96, 84, 72, 60, 48, 36, 28, 20]) { let e = z; while (e < ZT + RT - .06 && TAU * shipR(e) / n > .2356 * (n > 60 ? .895 : .8)) e += .02; if (e > z + .1) { zones.push([z, Math.min(e, ZT + RT - .1), n, 0]); z = e; } }
  for (const [za, zb, n, hh] of zones) {
    const da = 360 / n, wm = TAU * shipR((za + zb) / 2) / n, slope = z => { const e = .02; return Math.hypot(1, (shipR(z + e) - shipR(z - e)) / (2 * e)); }; let zc = za, row = 0; const start = -Math.floor(181 / da);
    while (true) {
      const ph = typeof hh === 'function' ? hh(zc) : hh || Math.max(.12, wm * .866) / slope(Math.min(zc, ZT + RT - .1)); if (zc - ph > zb) break; const rad = ph / 1.5, off = (row % 2) * .5;
      for (let i = start; i <= -start; i++) {
        const ac = (i + off) * da; if (ac > 180 + 1e-6 || ac <= -180 + 1e-6) continue; const s = Math.sign(ac) || 1;
        let p = HEX.map(q => [ac + q[0] / .8660254 * da / 2, zc + q[1] * rad]); if (zc - rad < za) p = clipH(p, a => za - a[1]); if (zc + rad > zb) p = clipH(p, a => a[1] - zb); if (p.length < 3) continue;
        const mpd = shipR(Math.min(zc, ZT + RT - .1)) * D2R;
        for (const q of clipField(p, s)) {
          const ar = Math.abs(area2(q)) * mpd; if (ar < .0003) continue; const small = ar < .004, loc = q.map(a => [a[0] * mpd, a[1]]), rel = inBump(ac, zc), map = rel ? (x, y, h) => surf(x / mpd, y, h + bump(Math.abs(x / mpd), y)) : (x, y, h) => surf(x / mpd, y, h);
          const band = n > 200 ? 1.15 : 1, nose = 1 - .38 * sstep(39, 44, zc), k = (.55 + .75 * vn(ac / 21 + 40, zc / 2.1) + .35 * (vn(ac / 3.1 + 9, zc * 1.9) - .5)) * band * nose, dh = (rnd() - .5) * .0024, tint = tileTint(rnd); count++;
          if (rel) drape(g, loc, map, { h: H, dh, gap: .0043, tint, felt: k * 1.15 }); else { g.m('tile_felt').tint = k; g.poly(loc.map(a => map(a[0], a[1], H - .0045))); tile(g, loc, map, { h: H, dh, gap: small ? .0026 : .0040, bev: bev && !small, tint, mat: 'tile' }); }
          if (pins && q.length === 6 && ar > .03 && n < 200 && zc < 50) { g.m('tile_pin'); for (const [x, y] of [[0, rad * .965], [rad * .42, rad * .24], [-rad * .42, rad * .24], [0, -rad * .48]]) { const big = y > rad * .9, rr = big ? .0085 : .0048; if (!big && rnd() < .2) continue; g.poly([0, 1, 2, 3, 4, 5].map(k => { const th = k * TAU / 6; return map(ac * mpd + x + rr * Math.cos(th), zc + y + rr * Math.sin(th), H + .0026); })); } }
        }
      }
      row++; zc += ph;
    }
  }
  // smooth cap tile on the very tip
  { const t0 = ZT + .33, pr = []; for (let i = 0; i <= 10; i++) { const a = Math.asin(Math.min(1, (t0 - ZT) / RT)), f = a + (Math.PI / 2 - a) * i / 10; pr.push([i === 10 ? 0 : (RT + H) * Math.cos(f), ZT + (RT + H) * Math.sin(f)]); } g.m('tile_edge').tint = 1; g.revolve([[pr[0][0] - .03, pr[0][1] - .02], ...pr], 48); }
  // black insulation blocks beside the field
  const bw = 4.2, bh = .42; for (const s of [-1, 1]) for (const poly of BLOCKS) { const zs = poly.map(p => p[1]), as = poly.map(p => p[0]); for (let r = Math.floor(Math.min(...zs) / bh); r * bh < Math.max(...zs); r++) for (let c = Math.floor(Math.min(...as) / bw) - 1; c * bw < Math.max(...as); c++) { const a0 = (c + (r % 2) * .5) * bw; let p = [[a0, r * bh], [a0 + bw, r * bh], [a0 + bw, (r + 1) * bh], [a0, (r + 1) * bh]]; for (let i = 0; i < poly.length && p.length; i++) { const A = poly[i], B = poly[(i + 1) % poly.length]; p = clipH(p, q => -((B[0] - A[0]) * (q[1] - A[1]) - (B[1] - A[1]) * (q[0] - A[0]))); } const mpd = R * D2R; if (p.length < 3 || Math.abs(area2(p)) * mpd < .0003) continue; let loc = p.map(a => [s * a[0] * mpd, a[1]]); if (s < 0) loc = loc.reverse(); const k = .8 + .4 * rnd(); // wide blocks follow the hull curvature in facets
      const xs = loc.map(a => a[0]), x0 = Math.min(...xs), x1 = Math.max(...xs), nS = Math.max(1, Math.ceil((x1 - x0) / .12)); for (let j = 0; j < nS; j++) { const q = clipH(clipH(loc, a => x0 + (x1 - x0) * j / nS - a[0]), a => a[0] - (x0 + (x1 - x0) * (j + 1) / nS)); if (q.length < 3) continue; g.m('block_seam').poly(q.map(a => surf(a[0] / mpd, a[1], .034))); }
      const cx = (x0 + x1) / 2, cy = loc.reduce((t, a) => t + a[1], 0) / loc.length, ins = loc.map(a => { const l = Math.hypot(cx - a[0], cy - a[1]) || 1; return [a[0] + (cx - a[0]) * .003 / l * 1.4, a[1] + (cy - a[1]) * .003 / l * 1.4]; }); g.m('black_block').tint = k; for (let j = 0; j < nS; j++) { const q = clipH(clipH(ins, a => x0 + (x1 - x0) * j / nS - a[0]), a => a[0] - (x0 + (x1 - x0) * (j + 1) / nS)); if (q.length > 2) g.poly(q.map(a => surf(a[0] / mpd, a[1], .0385 + .001 * k))); } g.tint = 1; count++; } }
  g.count = count; return g;
}
export function shipBlack() { // rounded edge along the thermal protection and the painted strip behind the aft flap roots
  const g = new Geo('Ship_BlackPaint'); g.m('black_paint');
  for (const s of [-1, 1]) {
    const run = pts => { const o = []; for (let i = 0; i + 1 < pts.length; i++) { const [a, z] = pts[i], [b, w] = pts[i + 1], n = Math.max(1, Math.ceil(Math.hypot((b - a) * .078, w - z) / .25)); for (let k = 0; k < n; k++) o.push(surf(s * (a + (b - a) * k / n), z + (w - z) * k / n, .02)); } const e = pts[pts.length - 1]; o.push(surf(s * e[0], e[1], .02)); return o; };
    g.m('black_paint').tube(run([[95, 7.3], [104, 7.3], [113, 6.6], [115.5, 6.6], [115.5, 21.7], [104, 21.7], [104, 36.42], [131.4, 37.75], [131.4, 39.86]]), .021, 8); g.m('tile_edge').tube(run([[131.4, 39.84], [131.4, 41.62], [111, 42.41], [105, 44.5], [106, 47.45], [180, 47.45]]), .0235, 8);
  }
  return g;
}
// load-bearing pins: steel fitting below the lip of the curved housing
export function catchPins() {
  const g = new Geo('Ship_CatchPins'); for (const s of [1, -1]) {
    const N = 48, lip = (h, z = LIP, k = 1) => { const o = []; for (let i = 0; i <= N; i++) { const a = PIN.az + (-.70 + 1.40 * i / N) / R / D2R; o.push(surf(s * a, z, h + k * bump(a, LIP + .001))); } return o; }, T = lip(.0425), B = lip(.0), I = lip(-.035, LIP + .10), hull = lip(.0, LIP, 0);
    for (let i = 0; i < N; i++) { const q = (m, a, b) => { const f = [a[i], a[i + 1], b[i + 1], b[i]]; g.m(m).poly(s > 0 ? f : f.reverse()); }; q('tile_felt', B, T); q('duct_dark', I, B); q('duct_dark', hull, B); } // cut edge of the insulation and the dark inside of the housing
    g.m('tile_edge').tube(lip(.036), .0085, 6);
    g.with(M.radial(R, s * PIN.az, LIP), h => { // bearing block with the round load pin
      h.m('steel_cast').cbox(.20, 0, -.005, .36, .50, .07, .014); h.m('steel_bright').cbox(.255, 0, -.065, .27, .34, .085, .032); h.cyl([.255, 0, -.17], [.255, 0, -.10], .094, .104, 40); h.m('steel_cast').cyl([.255, 0, -.178], [.255, 0, -.168], .084, .092, 40); for (const y of [-.215, .215]) for (const x of [.09, .2, .31]) h.cyl([x, y, -.055], [x, y, -.04], .017, .017, 6);
      h.m('steel_cast'); for (const y of [-.29, .29]) h.beam([.02, y, -.16], [.30, y * .72, -.03], .035, .012, [0, 1, 0]); });
    // small rectangular vent with its light gasket and the round sense port above the pin
    g.with(onHull(s * 89.6, 41.69, .042), h => { h.m('tile_felt').cbox(.001, 0, 0, .007, .125, .185, .003); h.m('dark_hole').box(.0055, 0, 0, .001, .058, .105); h.m('steel_cast'); for (let i = 0; i < 10; i++) { const a = TAU * i / 10; h.cyl([.0045, .04 * Math.cos(a), .068 * Math.sin(a)], [.0068, .04 * Math.cos(a), .068 * Math.sin(a)], .0045, .0045, 6); } });
    g.with(onHull(s * 89.3, 42.05, .042), h => h.with(M.ry(90), k => { k.m('tile_edge').revolve([[.052, -.004], [.052, .0015], [.030, .0035]], 28); k.m('dark_hole').revolve([[.030, .0035], [.022, .003], [0, .003]], 24); k.m('steel_cast').revolve([[.012, .003], [.010, .008], [0, .008]], 14); }));
  } return g;
}

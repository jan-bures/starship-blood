// shipdet.js - fittings on the leeward side of the ship. Azimuths are offsets from 180 deg, heights in metres above the skirt,
// measured with a camera fitted to a 7.5k photograph of a finished V3 ship on the pad (rms about 3-4 cm) and checked against S41 / S42
import { Geo, V, M, D2R, TAU, circle, roundRect } from './kernel.js';
import { text } from './font.js';
import { C, wrapPlate, rect, plateBolts, edgePts, port, vpipe, duct } from './parts.js';
import { R, shipR, surf, onHull } from './shipgeo.js';
export const RW = 17.3; // raceway offset
// flush reaction-control / vent thruster: weld ring, recessed throat, silver petalled plug
export function rcs(g, az, z, r, o = {}) {
  g.with(M.mul(onHull(az, z, o.d || 0), M.ry(90)), h => { const ell = o.oval ? M.s(o.oval, 1, 1) : M.id(); h.with(ell, k => { // local z = outward, local x = down
    k.m('steel_panel').revolve([[r * 1.30, -.02], [r * 1.30, .003], [r * 1.24, .008], [r * 1.10, .009], [r * 1.05, .016], [r * .99, .018], [r * .95, .012], [r * .93, .0045]], 44); k.m('dark_hole').revolve([[r * .95, .0045], [0, .0045]], 44);
    if (o.plug !== false) { k.m(o.bronze ? 'steel_warm' : 'steel_bright').revolve([[r * .74, .0055], [r * .66, .013], [r * .50, .020], [r * .30, .024], [r * .20, .022]], 64, { mod: (a, i) => (i < 3 ? .10 * r * Math.cos(8 * a * D2R) : 0) }); k.m('dark_hole').revolve([[r * .20, .0225], [0, .0225]], 24); k.m('steel_cast').cyl([0, 0, .022], [0, 0, .030], r * .09, r * .08, 12); }
    else { k.m('duct_dark').revolve([[r * .80, .0055], [r * .70, .0065], [r * .55, .0055]], 40); } });
    if (o.bolts) { h.m('steel_bright'); for (let i = 0; i < o.bolts; i++) { const a = TAU * i / o.bolts; h.cyl([Math.cos(a) * r * 1.17 * (o.oval || 1), Math.sin(a) * r * 1.17, .008], [Math.cos(a) * r * 1.17 * (o.oval || 1), Math.sin(a) * r * 1.17, .015], .006, .0055, 6, { cap0: false }); } } }); return g;
}
// welded doubler plate with clipped corners around a port
const octo = (w, h, c) => [[-w / 2 + c, -h / 2], [w / 2 - c, -h / 2], [w / 2, -h / 2 + c], [w / 2, h / 2 - c], [w / 2 - c, h / 2], [-w / 2 + c, h / 2], [-w / 2, h / 2 - c], [-w / 2, -h / 2 + c]];
// wedge-shaped camera housing: sloped face looking down (or up with s = -1)
function wedge(g, az, z, w, h, d, s = 1, o = {}) { g.with(onHull(az, z), k => { k.m('steel_cast').cbox(.004, 0, 0, .010, w * 1.25, h * 1.2, .003); k.m(o.mat || 'black_paint'); const y0 = -w / 2, y1 = w / 2, a = [[0, -h / 2], [d * .55, -h / 2], [d, -h * .12], [d, h * .16], [0, h / 2]].map(p => [p[0], p[1] * s]); const P = (p, y) => [p[0], y, p[1]]; for (let i = 0; i < a.length; i++) { const p = a[i], q = a[(i + 1) % a.length]; const f = [P(p, y0), P(q, y0), P(q, y1), P(p, y1)]; k.poly(s > 0 ? f.reverse() : f); } const l = a.map(p => P(p, y0)), r = a.map(p => P(p, y1)); k.poly(s > 0 ? l : l.reverse()); k.poly(s > 0 ? r.reverse() : r); const c = V.mul(V.add(P(a[1], 0), P(a[2], 0)), .5), n = V.norm([.38 * h, 0, -s * d * .45]); k.m('eng_dark').cyl(V.mad(c, n, -.004), V.mad(c, n, .008), Math.min(w, h) * .27, Math.min(w, h) * .25, 24); k.m('dark_hole').cyl(V.mad(c, n, .008), V.mad(c, n, .009), Math.min(w, h) * .19, Math.min(w, h) * .19, 24); k.m('steel_bright'); for (const y of [-1, 1]) for (const e of [-1, 1]) k.cyl([.009, y * w * .57, e * h * .5], [.016, y * w * .57, e * h * .5], .009, .008, 6); }); }
// the X mark, traced from the reference outline (800 units wide, y down): two edges of every piece with the straight cap at its start
const MARK = [
  [[[-0.4, 556], [3, 551.8], [35, 522.7], [68, 495.7], [116, 460.7], [151, 437.8], [196, 410.7], [231, 391.7], [255, 379.5], [282, 366.6], [341, 340.7], [385, 323.6], [449, 301.6], [503, 285.7], [578, 266.8], [631, 255.8], [688, 245.7], [729, 239.7], [769, 234.7], [797, 231.5], [798, 231.7]], [[95, 567.4], [122, 540.8], [163, 504.7], [197, 477.7], [240, 446.7], [272, 425.7], [313, 400.8], [351, 379.8], [401, 354.7], [443, 335.7], [482, 319.8], [514, 307.7], [551, 294.8], [586, 283.6], [642, 267.7], [682, 257.8], [744, 244.6], [765, 240.7], [798, 235.5], [799.4, 234]], [[-0.4, 556], [7, 567.4], [95, 567.4]], 44],
  [[[7.3, 360], [13, 364.4], [115, 438.6]], [[109, 349.7], [175, 397.7], [181.6, 403]], [[7.3, 360], [13, 349.7], [109, 349.7]], 8],
  [[[292, 567.5], [198, 499.3]], [[394.4, 559], [391, 555.8], [253, 454.7]], [[292, 567.5], [390, 567.5], [394.4, 559]], 10],
], along = L => { const d = [0]; for (let i = 1; i < L.length; i++) d.push(d[i - 1] + Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1])); return t => { const s = t * d[d.length - 1]; let i = 1; while (i < L.length - 1 && d[i] < s) i++; const k = Math.min(1, (s - d[i - 1]) / (d[i] - d[i - 1])); return [L[i - 1][0] + (L[i][0] - L[i - 1][0]) * k, L[i - 1][1] + (L[i][1] - L[i - 1][1]) * k]; }; },
  outward = P => P.reduce((s, p, i) => { const q = P[(i + 1) % P.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) > 0 ? [...P].reverse() : P;
export function shipDetails(q = 1) {
  const g = new Geo('Ship_Details'), near = (a, L) => L.some(([c, w]) => Math.abs(a - c) < w);
  const ribs = (zc, h, step, a0, a1, w = .055, d = .02, skip = []) => { for (let a = a0; a <= a1; a += step) { if (near(a, skip)) continue; g.m('steel_panel').with(M.radial(R, a, zc), k => { k.cbox(d / 2, 0, 0, d, w, h, .009); k.m('dark_hole').box(.002, w * 1.3, 0, .005, .012, h * .8); }); } };
  const rw = [[180 - RW, 7.0], [180 + RW, 7.0]], lowr = [[180 - RW, 5.9], [180 + RW, 5.9]];
  ribs(31.64, .80, 2.4, 106, 254, .058, .024, rw); ribs(22.40, .40, 2.2, 106, 254, .05, .02, lowr); ribs(22.06, .15, 2.2, 107, 253, .05, .018, lowr); ribs(5.485, .83, 1.75, 106, 254, .046, .024, lowr); ribs(1.88, .14, 1.2, 100, 260, .055, .016, [[153.5, 1.2], [206.5, 1.2]]);
  for (const z of [4.99, 4.22, 3.91, 5.98, 32.10, 31.18]) { const lo = z < 6.5, e = lo ? 102 : 105; for (const [a0, a1] of [[e, 180 - RW - 6.3], [180 - RW + 6.3, 180 + RW - 6.3], [180 + RW + 6.3, 360 - e]]) { if (z < 4.6 && a0 > 160 && a1 < 200) continue; const p = [], n = Math.ceil((a1 - a0) / 2); for (let i = 0; i <= n; i++) p.push(C(R + .012, a0 + (a1 - a0) * i / n, z)); g.m('steel_cast').tube(p, z > 4.1 && z < 4.3 ? .02 : .012, 6); } }
  // louvre slots of the engine section vents: a tall row and a short row between the two rails
  const slot1 = (a, z, h, w) => { g.m('steel_cast').with(M.radial(R, a, z), k => { for (const y of [-1, 1]) k.cbox(.006, y * (w / 2 + .008), 0, .014, .012, h + .03, .003); k.cbox(.006, 0, h / 2 + .01, .014, w + .02, .012, .003); k.cbox(.006, 0, -h / 2 - .01, .014, w + .02, .012, .003); k.m('dark_hole').box(.003, 0, 0, .004, w, h); }); }, noS = [[180 - RW, 7.4], [180 + RW, 7.4], [180, 9.8]];
  for (let a = 109; a <= 251; a += 3.75) if (!near(a, noS) && !near(a, [[129, 2.6], [231, 2.6]])) slot1(a, 4.57, .55, .048); for (let a = 107; a <= 253; a += 1.9) if (!near(a, noS) && !near(a, [[140.2, 8.3], [219.8, 8.3]])) slot1(a, 4.065, .2, .04);
  for (const s of [-1, 1]) wedge(g, 180 + s * 51, 4.42, .24, .30, .17, 1);
  // payload door slot (dispenser for the satellites)
  const PZ = 34.92, slot = roundRect(108 * D2R * R, .88, .43, 8); wrapPlate(g.m('steel_panel'), slot, R, 180, PZ, .002, .012); { const sm = []; for (let i = 0; i < slot.length; i++) { const a = slot[i], b = slot[(i + 1) % slot.length], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / .2)); for (let j = 0; j < k; j++) { const x = a[0] + (b[0] - a[0]) * j / k, y = a[1] + (b[1] - a[1]) * j / k; sm.push(C(R + .012, 180 + x / R / D2R, PZ + y)); } } g.m('dark_hole').tube(sm, .013, 6, { closed: true }); g.m('steel_cast').tube(sm.map(a => { const r = Math.hypot(a[0], a[1]), z = a[2] + Math.sign(a[2] - PZ) * .06; return [a[0] * (R + .012) / r, a[1] * (R + .012) / r, z]; }), .008, 5, { closed: true }); }
  for (let a = 130; a <= 230; a += 4) for (const z of [PZ - .62, PZ + .62]) { if (z < PZ && near(a, [[180 - RW, 7], [180 + RW, 7], [141.5, 9], [218.5, 9]])) continue; g.m('steel_cast').with(M.radial(R, a, z), h => h.cbox(.008, 0, 0, .016, .14, .05, .004)); }
  // propellant transfer docking drogues: housings point straight at the leeward direction
  for (const [a, z, L] of [[141.5, 33.52, 1.03], [218.5, 33.52, 1.03], [140.2, 3.51, 1.04], [219.8, 3.51, 1.04]]) {
    g.with(M.basis([0, 0, 1], [0, 1, 0], [-1, 0, 0], C(R - .15, a, z)), h => { // passive docking port: steel can, dark cone, guide tab with label
      h.m('steel_smooth').revolve([[0, -.52], [.10, -.52], [.34, -.505], [.45, -.47], [.485, -.42], [.47, L - .30], [.462, L - .24], [.41, L - .13], [.392, L - .115], [.36, L - .11]], 56); h.m('steel_cast').torus(.47, .008, L - .27, 56, 6); h.torus(.476, .008, .12, 56, 6); h.torus(.486, .012, -.40, 48, 6); if (z < 10) { h.m('steel_cast').cyl([0, 0, -.56], [0, 0, -.51], .075, .075, 20); h.cbox(.18, .02, -.53, .10, .07, .05, .01); h.m('steel_bright').boltCircle(.40, 20, .011, .010, -.492); }
      h.m('drogue').revolve([[.375, L - .115], [.392, L - .112], [.398, L - .09], [.398, L - .02], [.390, L - .004], [.372, L], [.352, L - .002], [.335, L - .014], [.20, L - .15], [.075, L - .262], [.066, L - .266], [.06, L - .285]], 64); h.m('steel_cast').revolve([[.066, L - .266], [.052, L - .262], [.05, L - .30]], 24); h.m('dark_hole').revolve([[.052, L - .29], [0, L - .29]], 24); h.m('steel_cast').cyl([0, 0, L - .29], [0, 0, L - .268], .016, .014, 12);
      h.m('steel_bright').boltCircle(.372, 8, .012, .010, L - .002);
      h.m('drogue').prism([[-.30, -.215], [-.30, .215], [-.60, .105], [-.64, .09], [-.64, -.09], [-.60, -.105]], L - .075, L - .025); h.m('white_paint').box(-.555, 0, L - .022, .135, .078, .004); h.m('black_paint'); for (let k = 0; k < 3; k++) h.box(-.52 - k * .03, 0, L - .0195, .008, .055, .001); });
    g.m('steel_cast'); wrapPlate(g, circle(z > 10 ? .52 : .60, 36), R, a, z, 0, .010); plateBolts(g, circle(z > 10 ? .50 : .565, 28), R, a, z, .010, .010, .008);
  }
  // reaction-control and vent thrusters, forward group: two mirrored pairs in one doubler plate per side
  for (const s of [-1, 1]) { wrapPlate(g.m('steel_panel'), octo(1.86, .92, .22), R, 180 + s * 35.6, 30.17, 0, .006); plateBolts(g.m('steel_cast'), octo(1.78, .84, .20), R, 180 + s * 35.6, 30.17, .006, .008, .005); for (const o of [29.3, 42.0]) rcs(g, 180 + s * o, 30.17, .165, { d: .006, bolts: 16 }); }
  // mid group: one large plugged thruster and a small bronze oval port to one side, a single thruster on the other
  wrapPlate(g.m('steel_panel'), octo(1.26, .74, .19), R, 223.4, 21.2, 0, .006); rcs(g, 220.2, 21.2, .17, { d: .006, bolts: 16 }); rcs(g, 227.9, 21.2, .062, { d: .006, oval: 1.55, bronze: true }); wrapPlate(g.m('steel_panel'), octo(.62, .62, .17), R, 122.5, 21.26, 0, .006); rcs(g, 122.5, 21.26, .15, { d: .006, bolts: 16 });
  // large round vent and access ports
  const big = (a, z, r) => { wrapPlate(g.m('steel_panel'), circle(r * 1.62, 8, 0, 0, Math.PI / 8), R, a, z, 0, .005); rcs(g, a, z, r, { d: .005, plug: false, bolts: 28 }); };
  big(136.3, 24.62, .33); big(223.7, 8.32, .34); port(g, R, 184.8, 33.71, .25, { inner: 'dark_panel', bolts: 26 }); for (const a of [169.0, 174.0]) port(g, R, a, 33.81, .07, { bolts: 8 }); for (const z of [22.79, 21.50]) for (const a of [175.1, 182.3]) { rcs(g, a, z, .052, { plug: false, bolts: 8 }); }
  rcs(g, 212.2, 2.49, .062, { plug: false, bolts: 8 }); wedge(g, 140.2, 6.10, .16, .16, .07, 1);
  // ports in the black insulation beside the hexagon field, the same on both sides
  for (const s of [-1, 1]) { const B = .037; rcs(g, s * 94.4, 37.09, .042, { d: B, oval: 1.5, plug: false }); rcs(g, s * 94.4, 36.87, .042, { d: B, oval: 1.5, plug: false }); rcs(g, s * 90.4, 33.74, .115, { d: B, bolts: 12 }); rcs(g, s * 93, 32.36, .062, { d: B, oval: 2.0, plug: false }); rcs(g, s * 111, 39.12, .055, { d: B, oval: 1.75, bronze: true }); g.with(onHull(s * 111, 39.12, B), h => h.m('black_block').cbox(-.002, 0, 0, .010, .40, .46, .004)); }
  // leeward raceways: one smooth formed duct from the aft hood with its arched opening up to the payload bay
  for (const s of [-1, 1]) { const a = 180 + s * RW;
    duct(g, R, a, [[3.36, .96, .40], [4.86, .96, .40], [5.05, .78, .335, 'black_paint'], [5.12, .78, .335], [5.80, .76, .325, 'black_paint'], [5.87, .76, .325], [6.14, .57, .26], [19.95, .57, .26], [20.12, .68, .31], [22.75, .68, .31], [22.9, .57, .26], [27.95, .57, .26], [28.15, .74, .33], [30.30, .74, .33], [30.42, .94, .385], [32.28, .94, .385], [32.42, .80, .335], [33.40, .78, .32]], { arch: .59, nose: .55, seal: 4.9, seg: 1.829 });
    vpipe(g, R, a + s * 5.2, 6.3, 30.2, .022, { off: .05, sp: 1.829, seg: 10 }); vpipe(g, R, a - s * 5.0, 23.0, 30.2, .03, { off: .06, sp: 1.829, seg: 10 });
    g.with(M.radial(R, 180 + s * 25, 0), h => { h.m('steel_smooth').cbox(.055, 0, 2.66, .11, .135, 2.92, .012); h.m('steel_cast'); for (const z of [1.5, 2.4, 3.3]) h.cbox(.058, 0, z, .118, .143, .03, .005); h.m('sealant').cbox(.05, 0, 4.14, .12, .17, .07, .03); h.m('dark_hole').box(.055, 0, 1.198, .09, .11, .004); });
    for (let z = 6.9; z < 30; z += 2.45) g.m('steel_panel').with(M.radial(R, a + s * 6.4, z), h => h.cbox(.03, 0, 0, .06, .12, .3, .012));
  }
  // ship quick disconnect: two umbilical plates between guide rods
  for (const s of [-1, 1]) g.with(M.mul(M.radial(R, 180 + s * 3.9, 4.17), M.s(1, 1, .90)), h => {
    h.m('steel_cast').cbox(.012, 0, 0, .024, .50, 1.34, .008); h.m('steel_panel').with(M.mul(M.ry(90), M.t(0, 0, .02)), k => k.prism(roundRect(1.24, .42, .085, 6), 0, .04)); const X = .06; h.m('steel_bright'); for (const [y, z] of edgePts(.36, 1.16, 3, 8)) h.cyl([X, y, z], [X + .008, y, z], .010, .009, 6, { cap0: false });
    h.m('gse_steel').box(X + .003, -.02, .44, .006, .22, .17); h.m('steel_cast').cbox(X + .015, s * -.14, .43, .03, .07, .13, .008); h.m('dark_hole').cyl([X, s * .13, .10], [X + .002, s * .13, .10], .042, .042, 24);
    if (s < 0) { h.m('red_cap').cyl([X, -.06, .25], [X + .006, -.06, .25], .058, .058, 24); h.box(X + .003, .06, .20, .006, .05, .24); } else { h.m('eng_dark'); for (let i = 0; i < 2; i++) for (let j = 0; j < 3; j++) h.cyl([X, -.09 + j * .085, .22 + i * .085], [X + .018, -.09 + j * .085, .22 + i * .085], .024, .020, 14); }
    h.m('gse_steel').cbox(X + .02, .02, .10, .04, .12, .07, .01); h.m('steel_cast').cyl([X, 0, -.14], [X + .05, 0, -.14], .155, .145, 36); h.m('steel_bright').cyl([X + .05, 0, -.14], [X + .10, 0, -.14], .105, .10, 32); h.m('dark_hole').cyl([X + .1, 0, -.14], [X + .102, 0, -.14], .078, .078, 28); h.m('steel_bright'); for (let i = 0; i < 12; i++) { const t = i * 30 * D2R; h.cyl([X + .05, .127 * Math.cos(t), -.14 + .127 * Math.sin(t)], [X + .062, .127 * Math.cos(t), -.14 + .127 * Math.sin(t)], .009, .008, 6); }
    for (const y of [-1, 1]) h.m('eng_dark').pipe([[X, y * .17, -.05], [X + .06, y * .17, -.07], [X + .06, y * .17, -.21], [X, y * .17, -.23]], .009, .02, 6); h.m('steel_cast').cbox(X + .012, 0, -.44, .024, .18, .14, .008); for (const y of [-.05, .05]) h.m('dark_hole').cyl([X + .024, y, -.44], [X + .026, y, -.44], .022, .022, 16);
    h.m('steel_bright'); for (const y of [-.245, .245]) { for (const y2 of [-.016, .016]) h.cyl([.075, y + y2, -.95], [.075, y + y2, .80], .0085, .0085, 8); for (const z of [-.93, -.6, -.2, .2, .55, .78]) { h.m('steel_cast').cbox(.04, y, z, .08, .05, .035, .006); h.m('steel_bright'); } }
  });
  // nose: two flush antenna panels, wedge cameras and small sensors
  for (const s of [-1, 1]) g.with(onHull(180 + s * 30.8, 40.21), h => { h.m('steel_panel').cbox(.0, 0, 0, .035, .66, .99, .012); h.m('dark_panel').cbox(.022, 0, 0, .03, .55, .87, .014); h.m('steel_bright'); for (const [y, z] of edgePts(.60, .93, 4, 6)) h.cyl([.017, y, z], [.024, y, z], .008, .007, 6, { cap0: false }); });
  for (const s of [-1, 1]) wedge(g, 180 + s * 38.3, 46.2, .30, .42, .24, 1); for (const z of [35.85, 34.06]) wedge(g, 154.9, z, .17, .20, .10, 1); wedge(g, 196.1, 41.49, .13, .11, .06, 1, { mat: 'steel_panel' }); wedge(g, 162.2, 41.43, .13, .11, .06, 1, { mat: 'steel_panel' });
  g.with(onHull(228.9, 46.76), h => h.with(M.ry(90), k => { k.m('steel_panel').prism(octo(.34, .17, .07), -.01, .010); k.m('dark_hole').prism(roundRect(.17, .04, .019, 5), .010, .0115); }));
  { const w = (u, v) => surf(178 + u / shipR(48.9) / D2R, 48.9 + v, .052); g.m('dark_panel').poly([w(-.26, -.13), w(.26, -.13), w(.16, .14), w(-.16, .14)]); g.m('eng_dark').tube([w(-.27, -.14), w(.27, -.14), w(.17, .15), w(-.17, .15)], .014, 6, { closed: true }); }
  // skirt end ring
  g.m('steel_cast').revolve([[R - .1, .0], [R + .012, .0], [R + .016, .02], [R + .016, .1], [R + .004, .12]], Math.round(256 * q));
  // ship number, reading up the side, and the logo
  g.m('black_paint'); for (const s of [1, -1]) text(g, 'S41', .62, (x, y) => surf(180 + s * (52.6 + (y - .3) / R / D2R), 36.40 - s * x, .0025), { w: 1.1 });
  for (const [zc, k, mat] of [[40.0, .95, 'black_paint'], [.98, 1.22, 'white_paint']]) { const u = 1.89 / 800, X = (x, y) => surf(180 + k * ((x * u) - .62) / shipR(zc) / D2R, zc + k * (399.5 - y) * u, .006); g.m(mat); // viewed from outside, +x runs to the viewer's right
MARK.forEach(([a, b, cap, n]) => { const A = along(a), B = along(b), P = q => X(...q); g.poly(outward(cap).map(P)); for (let i = 0; i < n; i++) g.poly(outward([A(i / n), B(i / n), B((i + 1) / n), A((i + 1) / n)]).map(P)); }); }
  return g;
}

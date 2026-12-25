// booster.js - Super Heavy V3. z = 0 at the outer nozzle exit plane; azimuth 180 deg faces the tower.
import { Geo, Node, V, M, D2R, TAU, circle, roundRect, fillet, smooth, rng } from './kernel.js';
import { text } from './font.js';
import { raptorSL, SKIN, spray } from './engine.js';
import { aftFace, engineFit, RING } from './aft.js';
import { C, wrapPlate, rect, plateBolts, edgePts, port, vpipe, raceway, coil } from './parts.js';
export const B = { R: 4.5, skirt: 2.75, aft: 4.95, top: 69.3, truss: 72.3, H: 72.3 };
const R = B.R;

export function boosterHull(q = 1) {
  const g = new Geo('Booster_Hull'), s = Math.round(256 * q), rings = 35, dz = (B.top - B.aft) / rings, prof = [];
  for (let i = 0; i <= rings; i++) { const z = B.aft + i * dz; if (i) prof.push([R, z - .06], [R, z - .01]); if (i && i < rings) prof.push([R + .003, z]); else prof.push([R, z]); if (i < rings) prof.push([R, z + .01], [R, z + .06]); }
  g.m('hull_booster').revolve(prof, s, { v: p => (p[1] - B.skirt) / (B.top - B.skirt) });
  // forward (methane tank) dome, riveted gores
  const dome = smooth([[4.5, 69.3], [4.44, 69.68], [4.2, 70.15], [3.7, 70.66], [3.0, 71.08], [2.2, 71.36], [1.2, 71.54], [.5, 71.59], [0, 71.6]], 4).map(p => [Math.max(0, p[0]), p[1]]);
  g.m('dome_booster').revolve(dome, s, { u: a => a / 360, v: (p, i) => i / (dome.length - 1) });
  g.m('steel_warm').torus(4.135, .008, 70.245, s, 6); g.torus(4.497, .009, 69.33, s, 6);
  // spot welds of the sheets: rows over the whole crown, denser round fields below every engine of the ship, zigzag seams between the lower panels
  { const zd = r => { for (let i = 1; i < dome.length; i++) if (r >= dome[i][0]) { const f = (dome[i - 1][0] - r) / Math.max(1e-9, dome[i - 1][0] - dome[i][0]); return dome[i - 1][1] + (dome[i][1] - dome[i - 1][1]) * f; } return 69.7; }, slot = (x, y, a, l, w) => { const c = Math.cos(a), n = Math.sin(a), k = (u, v) => { const X = x + u * c - v * n, Y = y + u * n + v * c; return g.v(X, Y, zd(Math.hypot(X, Y)) + .013); }; g.f([k(-l, -w), k(l, -w), k(l, w), k(-l, w)]); };
    g.m('dome_slot'); for (const [r, a, rad] of [[2.98, 60, 1.06], [2.98, 180, 1.06], [2.98, 300, 1.06], [1.02, 0, .60], [1.02, 120, .60], [1.02, 240, .60]]) { const X = r * Math.cos(a * D2R), Y = r * Math.sin(a * D2R), t0 = (a + 90) * D2R; const n = Math.round(rad * 66); for (let i = 0; i < n; i++) { const t = TAU * i / n; slot(X + rad * .955 * Math.cos(t), Y + rad * .955 * Math.sin(t), t, .034, .0055); } for (let v = -rad, k = 0; v < rad; v += .098, k++) for (let u = -rad; u < rad; u += .16) { const uu = u + (k % 2) * .08; if (Math.hypot(uu, v) > rad * .87) continue; const x = X + uu * Math.cos(t0) - v * Math.sin(t0), y = Y + uu * Math.sin(t0) + v * Math.cos(t0); if (Math.hypot(x, y) < 4.2) slot(x, y, t0, .030, .0065); } for (let i = 0; i < 72; i++) { const t = TAU * (i + .5) / 72; slot(X + rad * Math.cos(t), Y + rad * Math.sin(t), t + Math.PI / 2, rad * Math.PI / 72 * 1.01, .004); } }
    const FL = [[2.98, 60, 1.06], [2.98, 180, 1.06], [2.98, 300, 1.06], [1.02, 0, .60], [1.02, 120, .60], [1.02, 240, .60]].map(([r, a, rad]) => [r * Math.cos(a * D2R), r * Math.sin(a * D2R), rad + .05]), rs = rng(77); g.m('dome_spot');
    for (let k = 0; k < 12; k++) { const am = (30 * k + 30) * D2R, c = Math.cos(am), n = Math.sin(am); for (let r = .75, i = 0; r < 4.08; r += .118, i++) for (let v = -1.2 + (i % 2) * .085; v < 1.2; v += .17) { const x = r * c - v * n, y = r * n + v * c, R0 = Math.hypot(x, y), da = Math.abs(Math.atan2(v, r)); if (da > 14.3 * D2R || R0 > 4.06 || FL.some(f => Math.hypot(x - f[0], y - f[1]) < f[2]) || rs() < .012) continue; g.tint = .7 + .6 * rs(); slot(x, y, am, .021, .0125); } } g.tint = 1;
    const KP = (a, f) => { const z = 69.3 + .945 * f; let i = 1; while (i < dome.length - 1 && dome[i][1] < z) i++; const u = (z - dome[i - 1][1]) / (dome[i][1] - dome[i - 1][1]), r = dome[i - 1][0] + (dome[i][0] - dome[i - 1][0]) * u + .013; return [r * Math.cos(a), r * Math.sin(a), z + .005]; }, bar = (a0, f0, a1, f1, w) => { const dv = w / 1.05; g.f([g.v(...KP(a0, f0 - dv)), g.v(...KP(a1, f1 - dv)), g.v(...KP(a1, f1 + dv)), g.v(...KP(a0, f0 + dv))]); };
    for (let k = 0; k < 12; k++) { const a = (30 * k + 15) * D2R; for (const sd of [-1, 1]) for (let i = 0; i < 12; i++) { const f = .30 + i * .052, x0 = a + sd * .006, x1 = a + sd * .020; if (i % 2) bar(Math.min(x0, x1), sd > 0 ? f : f + .052, Math.max(x0, x1), sd > 0 ? f + .052 : f, .0042); else bar(Math.min(x0, x1), sd > 0 ? f + .052 : f, Math.max(x0, x1), sd > 0 ? f : f + .052, .0042); } for (let j = 0; j < 3; j++) for (let i = -4; i <= 4; i++) { const b = a + 15 * D2R + i * .014 + j * .003; bar(b - .0022, .42 + j * .10, b + .0022, .42 + j * .10, .010); } }
    g.m('dome_seam'); for (let i = 0; i < 12; i++) for (let r = .3; r < 4.1; r += .2) slot((r + .1) * Math.cos((30 * i + 15) * D2R), (r + .1) * Math.sin((30 * i + 15) * D2R), (30 * i + 15) * D2R, .101, .008); g.m('dome_booster').with(M.t(0, 0, 71.5), h => h.revolve([[.17, 0], [.17, .27], [.155, .285], [0, .285]], 32)); }
  g.with(M.t(.9, 1.6, 71.36), h => { h.m('steel_cast').revolve([[0, .1], [.3, .1], [.36, .08], [.4, .05], [.4, -.2]].reverse(), 32); h.m('steel_bright').boltCircle(.34, 20, .014, .02, .09); });
  return g;
}

export function boosterDetails(q = 1) { // external hardware forward of the engine section
  const g = new Geo('Booster_Details'), r0 = rng(5);
  // common dome stiffener band
  for (let i = 0; i < 112; i++) { const a = 360 * i / 112; if (Math.abs(((a + 180) % 360) - 180) < 4 || Math.abs(a - 180) < 9) continue; g.m('steel_panel').with(M.radial(R, a, 47.15), h => { h.cbox(.024, 0, 0, .07, .064, 1.16 + (i % 2) * .06, .014); }); }
  for (const z of [46.42, 47.88]) g.m('steel_cast').torus(R, .009, z, Math.round(256 * q), 5);
  // transfer tube / fuel fill line on the windward side with Y split into the aft manifold
  vpipe(g, R, 0, 7.55, 45.75, .1, { sp: 1.83, first: 1.1, off: .2 });
  g.m('steel_tube').pipe([C(R + .2, 0, 45.75), C(R + .2, 0, 46.08), C(R - .1, 0, 46.2)], .1, .16, 20); g.m('steel_cast').cyl(C(R - .02, 0, 46.2), C(R + .05, 0, 46.2), .2, .19, 28); g.m('steel_tube').cyl(C(R + .2, 0, 6.85), C(R + .2, 0, 7.6), .135, .135, 24); g.m('steel_cast'); for (const z of [6.87, 7.55, 7.62]) g.cyl(C(R + .2, 0, z - .025), C(R + .2, 0, z + .025), .15, .15, 24);
  for (const k of [-1, 1]) {
    g.m('steel_cast').cyl(C(R + .2, k * .5, 6.8), C(R + .22, k * 2.2, 6.42), .1, .1, 18); g.m('steel_braid').tube(fillet([C(R + .22, k * 2.2, 6.42), C(R + .25, k * 5.0, 5.75), C(R + .28, k * 7.2, 5.0)], .5, 8), .088, 18); g.m('aft_black').tube(fillet([C(R + .278, k * 7.1, 5.03), C(R + .3, k * 8.4, 4.6), C(R + .28, k * 9.2, 3.95), C(R + .26, k * 9.3, 3.6), C(R + .11, k * 9.6, 3.53)], .3, 8), .09, 18); g.m('steel_cast').cyl(C(R + .23, k * 3, 6.23), C(R + .245, k * 3.7, 6.06), .105, .105, 18);
    // quick-disconnect plates in foil surrounds, facing the two booster umbilical hoods
    const az = 37 * k; g.m('steel_foil'); wrapPlate(g, [[-.34, -.78], [.3, -.8], [.52, -.2], [.42, .5], [.06, .85], [-.12, .85], [-.46, .45], [-.55, -.15]], R, az, 6.25, .0, .05); wrapPlate(g, [[-.2, -.5], [.18, -.5], [.3, -.1], [.2, .38], [0, .5], [-.2, .36], [-.3, -.1]], R, az, 6.22, .04, .12);
    g.m('eng_dark'); wrapPlate(g, roundRect(.34, .62, .06, 3), R, az, 6.2, .1, .17); g.with(M.radial(R + .16, az, 6.2), h => { h.with(M.ry(90), w => { w.m('dark_hole').cyl([-.05, 0, 0], [-.05, 0, .03], .12, .12, 24); w.m('steel_cast').torus(.0, 0, 0, 3, 3); for (const y of [-.09, .09]) { w.m('red_cap').cyl([.2, y, 0], [.2, y, .04], .055, .05, 18); } for (const [x, y] of [[-.24, -.09], [-.24, .09], [-.12, -.13], [-.12, .13]]) w.m('steel_bright').cyl([x, y, 0], [x, y, .035], .024, .02, 12); }); });
    g.m('steel_tube'); for (let i = 0; i < 4; i++) g.cyl(C(R + .06, az + (i - 1.5) * .55, 4.9), C(R + .06, az + (i - 1.5) * .55, 5.5), .016, .016, 8);
    g.pipe([C(R + .13, az - k * .6, 5.42), C(R + .13, az - k * .6, 5.12), C(R + .13, az - k * 12, 5.12), C(R + .13, k * 6.3, 5.12)], .055, .12, 12);
  }
  g.m('steel_tube').pipe([C(R + .2, 0, 6.5), C(R + .2, 0, 5.12), C(R + .13, 3.2, 5.12)], .05, .1, 12);
  // raceway toward the tower, cone topped, with an adjacent vent line
  raceway(g, R, 180, 37.4, 65.2, .75, .34); g.with(M.radial(R - .02, 180, 65.2), h => { h.m('steel_panel'); const sec = t => { const w = .75 * (1 - .72 * t), d = .34 * (1 - .62 * t); return [[0, -w / 2], [d * .7, -w / 2], [d, -w * .3], [d + .01, 0], [d, w * .3], [d * .7, w / 2], [0, w / 2]].map(p => [p[0], p[1], 1.75 * t]); }; let p = sec(0).map(a => h.vp(a)); for (let i = 1; i <= 4; i++) { const n = sec(i / 4).map(a => h.vp(a)); for (let k = 0; k < 6; k++) h.f([p[k], p[k + 1], n[k + 1], n[k]]); p = n; } h.f(p.slice()); });
  raceway(g, R, 180, 5.1, 37.4, .5, .24); raceway(g, R, 180, 45.7, 48.6, .92, .42, { seg: 1.45 });
  vpipe(g, R, 187, 5.2, 65.6, .125, { sp: 1.83, off: .24, cm: 'aft_black' }); g.m('steel_tube').pipe([C(R + .24, 187, 65.6), C(R + .24, 187, 66.05), C(R - .05, 187, 66.05)], .125, .2, 20); port(g, R, 187, 66.05, .28, { bolts: 20 });
  vpipe(g, R, 173.5, 5.2, 47.3, .05, { sp: 1.83, off: .1 }); vpipe(g, R, 171.8, 5.2, 58, .03, { sp: 1.83, off: .07 }); vpipe(g, R, 188.8, 5.2, 36, .035, { sp: 1.83, off: .07 });
  // ports
  // vent thrusters: a round nozzle in a square mounting plate straight above every grid fin, plus two on the tower side
  for (const [a, z] of [[0, 67.8], [90, 67.8], [270, 67.8], [171, 67.8], [208, 67.0]]) { const w = .58; g.m('steel_cast'); wrapPlate(g, roundRect(w, w, .05, 3), R, a, z, .0, .02); g.m('steel_panel'); wrapPlate(g, roundRect(w * .8, w * .8, .04, 3), R, a, z, .02, .034); g.m('steel_bright'); plateBolts(g, edgePts(w - .1, w - .1, 5, 5), R, a, z, .02);
    g.with(M.mul(M.radial(R + .03, a, z), M.ry(90)), h => { h.m('steel_warm').revolve([[.215, 0], [.215, .03], [.2, .06], [.185, .06], [.13, -.09], [.07, -.16]], 36); h.m('dark_hole').cyl([0, 0, -.165], [0, 0, -.155], .075, .075, 20); h.m('steel_gold').torus(.2, .012, .058, 40, 6); }); }
  // large black vent on the windward line and the small ringed port below fin 270
  const vent = (a, z, r) => g.with(M.mul(M.radial(R, a, z), M.ry(90)), h => { h.m('steel_panel').revolve([[r * .98, -.02], [r * 1.36, -.02], [r * 1.36, .016], [r * 1.3, .024], [r * 1.12, .026], [r * 1.1, .05], [r, .055], [r * .97, .03], [r * .95, -.02]], 44); h.m('dark_hole').revolve([[r * .97, .035], [0, .034]], 44); h.m('steel_bright'); for (let i = 0; i < 24; i++) h.with(M.rz(15 * i), w => w.cyl([r * 1.21, 0, .02], [r * 1.21, 0, .034], .012, .011, 6, { cap0: false })); });
  vent(0, 50.07, .31); port(g, R, 270, 53.6, .15, { bolts: 12 }); port(g, R, 90, 53.6, .15, { bolts: 12 }); port(g, R, 236, 45.6, .2, { bolts: 14 });
  // access opening with its scalloped doubler, above the engine section
  for (const a of [323.6, 128]) g.with(M.mul(M.radial(R, a, 8.0), M.ry(90)), h => { const n = 144, zg = circle(1, n).map((p, i) => { const k = .66 + .035 * (i % 4 < 2 ? 1 : -1); return [p[0] * k, p[1] * k]; }), sag = p => -(p[1] * p[1]) / (2 * R); h.m('steel_panel'); const I = circle(.385, n), vv = (P, z) => P.map(p => h.v(p[0], p[1], z + sag(p))); const o0 = vv(zg, -.004), o1 = vv(zg, .012), i1 = vv(I, .012), i0 = vv(I, -.25); for (let k = 0; k < n; k++) { const j = (k + 1) % n; h.f([o0[k], o0[j], o1[j], o1[k]]); h.f([o1[k], o1[j], i1[j], i1[k]]); h.f([i1[k], i1[j], i0[j], i0[k]]); } h.m('duct_dark').cyl([0, 0, -.27], [0, 0, -.25], .4, .4, 40); h.m('steel_cast').tube(circle(.425, 72).map(p => [p[0], p[1], .02 + sag(p)]), .016, 6, { closed: true }); h.m('steel_bright'); for (const [r, m] of [[.47, 32], [.56, 40]]) for (const p of circle(r, m)) h.cyl([p[0], p[1], .01 + sag(p)], [p[0], p[1], .024 + sag(p)], .0105, .01, 6, { cap0: false }); });
  // two splayed exhaust canisters just under the common-dome band
  for (const [a, k] of [[258, -1], [281, 1]]) g.with(M.radial(R, a, 45.8), h => { const p0 = [.13, -k * .12, .42], p1 = [.30, k * .13, -.44], u = V.norm(V.sub(p1, p0)); h.m('steel_smooth').cyl(p0, p1, .205, .205, 32, { cap1: false }); h.sphere(p0[0], p0[1], p0[2], .205, 28, 12); h.m('steel_cast').cyl(V.mad(p1, u, -.05), p1, .216, .216, 32, { cap1: false }); h.with(M.along(p0, p1), w => w.m('duct_dark').cyl([0, 0, .3], [0, 0, V.dist(p0, p1) - .004], .19, .197, 28, { cap0: true, cap1: false })); h.m('duct_dark').cyl(V.mad(p1, u, -.12), V.mad(p1, u, -.02), .197, .197, 28); h.m('steel_panel').cbox(.03, 0, .1, .08, .34, .62, .02); h.m('steel_cast'); for (const z of [.3, -.1]) h.cbox(.09, -k * .02 + (z < 0 ? k * .06 : -k * .06), z, .2, .46, .035, .008); });
  // small ribs between the truss brackets
  for (let i = 0; i < 20; i++) for (const d of [-5.4, 5.4]) g.m('steel_tube').with(M.radial(R, 9 + 18 * i + d, 68.95), h => { h.cbox(.018, 0, 0, .036, .04, .34, .006); h.cbox(.018, .06, 0, .036, .04, .34, .006); });
  // cameras, antennas and handling lugs
  for (const [a, z] of [[20, 63.5], [340, 63.5], [152, 63.6], [205, 63.6], [90, 40.5], [270, 40.5]]) g.with(M.radial(R, a, z), h => { h.m('steel_panel').cbox(.05, 0, 0, .1, .22, .3, .03); h.m('dark_hole').cyl([.09, 0, -.05], [.115, 0, -.06], .035, .03, 16); });
  for (let i = 0; i < 8; i++) { const a = 22 + 45 * i; g.m('steel_cast').with(M.radial(R, a, 67.1), h => { h.cbox(.015, 0, 0, .03, .24, .08, .008); h.m('dark_hole'); for (const y of [-.07, .07]) h.cyl([.028, y, 0], [.031, y, 0], .018, .018, 10); }); }
  for (const a of [142, 158, 202, 218]) g.with(M.radial(R, a, 42 + (a % 7)), h => h.m('dark_panel').cbox(.02, 0, 0, .04, .42, .42, .03));
  // spot-weld doubler and stringer end clips above the engine section
  for (let i = 0; i < 90; i++) { const a = 4 * i + 2; if ([[56, 65], [295, 304], [155, 205]].some(q => a > q[0] && a < q[1])) continue; g.m('steel_cast').with(M.radial(R, a, 14.9), h => { h.cbox(.006, 0, 0, .014, .15, .05, .004); if (i % 2) h.cbox(.006, 0, .2, .014, .06, .04, .004); }); }
  for (const c of [252, 72]) { g.m('steel_panel'); wrapPlate(g, roundRect(2.3, .5, .245, 6), R, c, 14.9, .0, .008); g.m('steel_cast'); for (let r = -3; r <= 3; r++) for (let k = 0; k < 24; k++) { const x = -1.02 + k * .0887; g.with(M.radial(R, c + x / R / D2R, 14.9 + r * .125), h => h.cbox(.01, 0, 0, .008, .035, .05, .002)); } }
  // black thermal blankets on the lower hull
  for (const k of [-1, 1]) { g.m('blanket_black'); wrapPlate(g, [[-1.95, -.75], [1.85, -.75], [1.05, .74], [-1.80, .70]].map(p => [k > 0 ? -p[0] : p[0], p[1]]), R, k > 0 ? 100.5 : 259.5, 5.72, .0, .035, { step: .15 }); }
  void r0; return g;
}

// aerodynamic chine housing COPVs: triangular section, two ribbed faces meeting at a foil-taped ridge
// H = ridge height above the hull, hw = half width at the root, zr / zt = top of the ridge / top at the hull
function chine(g, az, H, hw, zr, zt) {
  const z0 = B.aft + .02, zk = z0 + .78, H0 = H * .45, P = (B.top - B.aft) / 35, rib = P / 9, W = Math.hypot(H, hw), root = -.075 * (hw / .62) ** 2;
  g.with(M.radial(R, az, 0), h => {
    const xr = z => z < zk ? H0 + (H - H0) * (z - z0) / (zk - z0) : z > zr ? H * (zt - z) / (zt - zr) : H;
    const zs = [z0, zk, zr, zt]; for (let z = z0; z < zt; z += rib / 5) zs.push(z); for (let k = 1; B.aft + k * P < zt; k++) for (const d of [-.055, .055]) zs.push(B.aft + k * P + d); zs.sort((a, b) => a - b);
    const seam = z => { const f = (z - B.aft) / P, d = Math.abs(f - Math.round(f)) * P; return d < .056 || z < z0 + .07; };
    const T = [0, .07, .5, .925, 1], off = (z, t) => seam(z) || t < .05 || t > .95 ? 0 : .012 * Math.pow(Math.abs(Math.sin(Math.PI * (z - B.aft) / rib)), .8);
    for (const sd of [-1, 1]) {
      const n = [hw / W, sd * H / W], pt = (z, t) => { const X = xr(z), o = off(z, t), x = root * (1 - t) + X * t, y = sd * hw * (1 - t * (z > zr ? X / H : 1)); return [x + n[0] * o, y + n[1] * o, z]; };
      for (let i = 0; i + 1 < zs.length; i++) {
        const a = zs[i], b = zs[i + 1]; if (b - a < 1e-4) continue; const sm = seam((a + b) / 2), bay = Math.floor((a - B.aft) / P + 1e-6);
        for (let k = 0; k + 1 < T.length; k++) { h.m(sm || k === 0 || k === T.length - 2 ? 'chine_tape' : 'chine_skin').tint = .93 + .12 * (((bay * 31 + (sd > 0 ? 3 : 0)) % 7) / 7); const q = [pt(a, T[k]), pt(a, T[k + 1]), pt(b, T[k + 1]), pt(b, T[k])]; h.poly(sd < 0 ? q : q.reverse(), sd < 0 ? [[T[k] * W, a], [T[k + 1] * W, a], [T[k + 1] * W, b], [T[k] * W, b]] : [[T[k] * W, b], [T[k + 1] * W, b], [T[k + 1] * W, a], [T[k] * W, a]]); }
      }
    }
    h.tint = 1; h.m('chine_skin').poly([[root, -hw, z0], [root, hw, z0], [H0, 0, z0]]);
    // white closure facet with its access hatch, lying on the sloping top
    const f = (y, t, o = .006) => { const l = Math.hypot(zt - zr, H), n = [(zt - zr) / l, H / l]; return [root + (H - root) * t + n[0] * o, y, zt + (zr - zt) * t + n[1] * o]; };
    h.m('white_paint').poly([f(-hw * .97, .01), f(0, .985), f(hw * .97, .01)]);
    h.m('steel_cast').poly([f(-hw * .34, .09, .012), f(-hw * .34, .26, .012), f(hw * .34, .26, .012), f(hw * .34, .09, .012)]); h.m('steel_panel').poly([f(-hw * .24, .115, .018), f(-hw * .24, .235, .018), f(hw * .24, .235, .018), f(hw * .24, .115, .018)]); h.m('dark_hole').poly([f(-.03, .4, .012), f(-.03, .46, .012), f(.03, .46, .012), f(.03, .4, .012)]);
    // ridge cap and hull flashing with its fastener rows
    h.m('chine_tape').tube([[H0 + .004, 0, z0], [H + .004, 0, zk], [H + .004, 0, zr - .01]], .013, 6);
    for (const sd of [-1, 1]) { h.m('chine_tape').box(root + .012, sd * (hw + .045), (z0 + zt) / 2, .02, .11, zt - z0); h.m('steel_bright'); for (let z = z0 + .1; z < zt; z += .23) h.cyl([root + .02, sd * (hw + .055), z], [root + .032, sd * (hw + .055), z], .011, .01, 6, { cap0: false }); }
    // hoses from the chine floor into the conduit band
    h.m('aft_black'); for (const [y, x] of [[-.25, .22], [.08, .36], [.28, .18]]) h.pipe([[x, y, z0 + .1], [x, y, z0 - .35], [x + .1, y * 1.3, z0 - .8], [.26, y * 1.6, z0 - 1.1]], .035, .25, 10);
  });
}
export function boosterChines() { const g = new Geo('Booster_Chines'); for (const a of [160, 200]) chine(g, a, 1.44, .70, 32.5, 35.2); for (const a of [60.5, 299.5]) chine(g, a, 1.15, .63, 25.5, 27.9); return g; }

export function boosterAft(q = 1) { // engine skirt, conduit band and thrust structure
  const g = new Geo('Booster_Aft'), s = Math.round(240 * q), k = 'aft_black';
  // skirt with 20 rectangular openings: build as sectors
  const op = 20, z0 = B.skirt; for (let i = 0; i < op; i++) { const a = 18 * i, w = .075 / R / D2R, sub = 10; g.m(k); const quad = (a0, a1, b0, b1) => { const n = Math.max(1, Math.round((a1 - a0) / 18 * sub)); for (let j = 0; j < n; j++) { const u = a0 + (a1 - a0) * j / n, v = a0 + (a1 - a0) * (j + 1) / n; g.poly([C(R, u, b0), C(R, v, b0), C(R, v, b1), C(R, u, b1)], [[u, b0], [v, b0], [v, b1], [u, b1]]); } }; quad(a - 9, a - w, z0, 3.42); quad(a + w, a + 9, z0, 3.42); quad(a - w, a + w, z0, 2.93); quad(a - w, a + w, 3.17, 3.42); g.with(M.radial(R, a, 3.05), h => { h.m(k); h.box(-.05, -.08, 0, .11, .012, .26); h.box(-.05, .08, 0, .11, .012, .26); h.box(-.05, 0, .126, .11, .16, .012); h.box(-.05, 0, -.126, .11, .16, .012); }); }
  g.m(k).revolve([[R, 3.42], [R, 4.95]], s, { v: p => p[1] }); g.revolve([[R - .06, z0], [R - .06, 4.0]], s, { flip: true }); g.revolve([[R - .06, z0], [R, z0]], s, { flip: false });
  aftFace(g, q);
  g.m(k);
  // conduit band: four ring mains, 40 distribution boxes, three small lines
  const main = [[3.53, .07, .11], [3.86, .055, .1], [4.43, .042, .085], [4.68, .05, .09], [4.9, .045, .085]];
  for (const [z, r, off] of main) g.torus(R + off, r, z, s, 14);
  for (let i = 0; i < 40; i++) {
    const a = 9 * i; g.with(M.radial(R, a, 0), h => {
      h.m(k).cbox(.11, 0, 4.12, .15, .22, .46, .02); h.cbox(.03, 0, 4.12, .06, .3, .5, .008); h.m('eng_dark'); for (const y of [-.085, .085]) for (let j = 0; j < 7; j++) h.cyl([.183, y, 3.93 + j * .062], [.193, y, 3.93 + j * .062], .008, .007, 6, { cap0: false });
      h.m(k); for (const z of [4.0, 4.1, 4.2]) for (const y of [-1, 1]) { h.m('steel_warm').cyl([.1, y * .11, z], [.1, y * .15, z], .034, .03, 10); h.m(k); }
      // coupling sleeves on the 3.86 main (thin bare marks) and saddles on the others
      h.m(k); for (const y of [-.2, .2]) h.cyl([.1, y - .03, 3.86], [.1, y + .03, 3.86], .068, .068, 16); if (i % 2) h.m('white_paint').cyl([.1, .33, 3.86], [.1, .345, 3.86], .057, .057, 16); h.m(k);
      for (const [z, r, off] of [main[0], main[2], main[3], main[4]]) { const y = i % 2 ? .3 : -.22; h.cbox(off, y, z, r * 2.5, .05, r * 2.6, .006); h.cbox(off * .4, y, z - r * 1.7, off * .9, .06, r * 1.5, .006); h.cbox(.01, y, z - r * 2.2, .02, .14, .09, .005); }
      // jumper lines between the upper mains
      h.pipe([[.09, .14, 4.68], [.15, .14, 4.66], [.15, .14, 4.52], [.13, .14, 4.33]], .013, .04, 7); h.pipe([[.09, -.12, 4.9], [.16, -.12, 4.88], [.16, -.12, 4.78], [.16, .02, 4.76], [.12, .02, 4.7]], .012, .04, 7); if (i % 2 === 0) h.pipe([[.12, .28, 4.43], [.18, .28, 4.4], [.18, .28, 4.3], [.18, .4, 4.28], [.12, .4, 4.45]], .011, .035, 7);
      h.beam([.06, -.33, 4.48], [.06, -.24, 4.64], .02, .02); h.beam([.06, -.24, 4.48], [.06, -.33, 4.64], .02, .02);
      // valve cluster hanging below the lowest main
      if (i % 2 === 1) { h.pipe([[.11, 0, 3.53], [.11, .0, 3.68], [.14, .1, 3.72], [.14, .26, 3.72], [.1, .3, 3.62]], .014, .04, 7); h.cyl([.12, .04, 3.72], [.12, .16, 3.72], .032, .032, 12); h.m('steel_cast').cyl([.12, .0, 3.72], [.12, .035, 3.72], .02, .02, 6); h.m(k); for (const y of [-.05, .05]) h.beam([.05, 0, 3.47], [.05, y, 3.28], .016, .016); h.cbox(.03, 0, 3.27, .05, .13, .04, .005); h.pipe([[.09, -.05, 3.47], [.1, -.14, 3.4], [.1, -.3, 3.41]], .01, .04, 6); }
    });
    for (const z of [4.0, 4.1, 4.2]) { const pts = []; for (let j = 0; j <= 4; j++) pts.push(C(R + .1, a + 1.5 + j * 1.5, z)); g.m(k).tube(pts, .022, 8); }
  }
  port(g, R, 329, 3.67, .085, { inner: 'steel_cast', bolts: 8 });
  return g;
}

// V3 grid fin with the catch point built into its root. Local frame: x outward from the hull, y tangential, z up; hinge axis = x at z = 0.
// The scalloped, cusped side faces down (into the flow on descent); the root box carries the arched pad that lands on the chopstick rail.
export function gridFin() {
  const g = new Geo('Grid_Fin'), x0 = .55, L = 3.75, W = 3.5, cut = 1.02, D = .67, z1 = .44, z0 = z1 - D, pr = .27, pt = .2, th = .014, y = W / 2, xe = x0 + L, xb = x0 + 1.22;
  const oct = [[x0 + .30, -.42], [x0 + .62, -.74], [x0 + .80, -1.02], [x0 + 1.16, -1.44], [x0 + 1.28, -y], [xe - cut, -y], [xe, -y + cut], [xe, y - cut], [xe - cut, y], [x0 + 1.28, y], [x0 + 1.16, 1.44], [x0 + .80, 1.02], [x0 + .62, .74], [x0 + .30, .42]];
  const inPoly = (a, b) => { let c = false; for (let i = 0, j = oct.length - 1; i < oct.length; j = i++) { const [xi, yi] = oct[i], [xj, yj] = oct[j]; if ((yi > b) !== (yj > b) && a < (xj - xi) * (b - yi) / (yj - yi) + xi) c = !c; } return c; };
  // half width of the root box along x: .36 at the hull bulkhead tapering to .225 at the arched pad
  const xBox0 = x0 + .06, xPad = x0 + .78, hwBox = x => .36 + (.225 - .36) * Math.max(0, Math.min(1, (x - xBox0 - .12) / (xPad - xBox0 - .12)));
  const inBox = (a, b) => a < xPad + .02 && Math.abs(b) < hwBox(a) || (a >= xPad && a < xb && Math.abs(b) < .225 * (xb - a) / (xb - xPad));
  const inside = (a, b) => inPoly(a, b) && !inBox(a, b);
  const scallop = d => t => d * Math.max(0, 1 - Math.pow(Math.abs(2 * t - 1), 1.85)), arch = scallop(.30);
  const wall = (a, b, h, nn, t = th, top = z1, bot = z0) => { const d = V.norm([b[0] - a[0], b[1] - a[1], 0]), o = [-d[1] * t / 2, d[0] * t / 2], F = [], K = [], Ft = [], Kt = []; for (let i = 0; i <= nn; i++) { const q = .5 - .5 * Math.cos(Math.PI * i / nn), x = a[0] + (b[0] - a[0]) * q, yy = a[1] + (b[1] - a[1]) * q, z = bot + h(q); F.push(g.v(x + o[0], yy + o[1], z)); K.push(g.v(x - o[0], yy - o[1], z)); Ft.push(g.v(x + o[0], yy + o[1], top)); Kt.push(g.v(x - o[0], yy - o[1], top)); } for (let i = 0; i < nn; i++) { g.f([F[i + 1], F[i], Ft[i], Ft[i + 1]]); g.f([K[i], K[i + 1], Kt[i + 1], Kt[i]]); g.f([Ft[i], Kt[i], Kt[i + 1], Ft[i + 1]]); g.f([F[i], F[i + 1], K[i + 1], K[i]]); } g.f([F[0], K[0], Kt[0], Ft[0]]); g.f([K[nn], F[nn], Ft[nn], Kt[nn]]); };
  // lattice: nodes .40 m apart across the fin, rows .27 m apart along the span
  g.m('fin_dark'); const N = (i, j) => [xb + (i + j) * pr, (i - j) * pt];
  for (let i = -16; i < 24; i++) for (let j = -16; j < 24; j++) { const a = N(i, j); for (const b of [N(i + 1, j), N(i, j + 1)]) {
    const ia = inside(...a), ib = inside(...b); if (ia && ib) wall(a, b, arch, 12); else if (ia !== ib) { let lo = 0, hi = 1; for (let k = 0; k < 18; k++) { const m = (lo + hi) / 2, q = [a[0] + (b[0] - a[0]) * m, a[1] + (b[1] - a[1]) * m]; if (inside(...q) === ia) lo = m; else hi = m; } const c = [a[0] + (b[0] - a[0]) * lo, a[1] + (b[1] - a[1]) * lo], t0 = lo; if (ia ? t0 > .06 : t0 < .94) wall(ia ? a : c, ia ? c : b, q => arch(ia ? q * t0 : t0 + q * (1 - t0)), 8); }
    g.m('fin_dark'); } }
  // weld fillets at the node lines
  for (let i = -16; i < 24; i++) for (let j = -16; j < 24; j++) { const a = N(i, j); if (inside(...a)) g.cyl([a[0], a[1], z0 + .004], [a[0], a[1], z1 - .002], .0145, .0145, 6); }
  // perimeter plates: straight top edge, scalloped lower edge with cusps at the lattice pitch
  for (let i = 0; i + 1 < oct.length; i++) { const a = oct[i], b = oct[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]), root = i < 4 || i > 8, k = root ? 1 : Math.max(1, Math.round(l / (Math.abs(b[0] - a[0]) > .9 && Math.abs(b[1] - a[1]) > .9 ? .336 : Math.abs(b[1] - a[1]) > .9 ? .4 : .54))), dz = root ? .055 : 0; for (let q = 0; q < k; q++) { const A = [a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k], Bq = [a[0] + (b[0] - a[0]) * (q + 1) / k, a[1] + (b[1] - a[1]) * (q + 1) / k]; wall(A, Bq, root ? scallop(.05) : scallop(k > 3 && Math.abs(b[1] - a[1]) < .1 ? .30 : .27), root ? 6 : 12, root ? .03 : .026, z1 + .004, z0 + dz); } }
  // full-depth zigzag brace: follows the cells, flat machined edge on the cusp side
  g.m('fin_dark'); const zig = []; for (let k = -4; k <= 4; k++) { zig.push([xb + (k % 2 ? pr : 0), k * pt]); } const zz = [[xb + pr, -y + .02 > -5 * pt - .2 ? -5 * pt : -5 * pt], ...zig, [xb + pr, 5 * pt]]; const ext = [[xb, -6 * pt], ...zz.slice(0, 1), ...zig, ...zz.slice(-1), [xb, 6 * pt], [xb + pr, 7 * pt], [xb + pr * .45, 7.9 * pt]]; const full = [[xb + pr * .45, -7.9 * pt], [xb + pr, -7 * pt], ...ext];
  for (let i = 0; i + 1 < full.length; i++) wall(full[i], full[i + 1], () => -.012, 1, .034, z1 + .002);
  // V webs from the brace centre to the corners of the pad
  for (const k of [-1, 1]) wall([xb + .01, k * .02], [xPad, k * .215], () => -.008, 1, .022, z1);
  // root box side walls, flaring toward the hull
  for (const k of [-1, 1]) { wall([xPad, k * .225], [xBox0 + .12, k * .36], () => -.02, 1, .036, z1 + .004); wall([xBox0 + .12, k * .36], [xBox0 - .02, k * .36], () => -.02, 1, .045, z1 + .004); }
  // machined closing plate at the top of the box and lower floor set back from the pad
  g.cbox((xBox0 + xPad) / 2, 0, z1 - .012, xPad - xBox0, .52, .028, .006); g.cbox(x0 + .5, 0, z0 + .3, .6, .56, .03, .008);
  // arched catch pad: a thick curved bearing plate closing the outboard end of the box, crown pointing down at the rail
  g.m('fin_pad'); { const n = 18, hw = .235, dp = .085, yy = i => -hw + 2 * hw * i / n, zc = i => z0 - .02 - .062 * (1 - Math.pow(Math.abs(2 * i / n - 1), 2)); for (let i = 0; i < n; i++) { const a = yy(i), b = yy(i + 1), za = zc(i), zb = zc(i + 1), Q = (p) => g.poly(p); Q([[xPad - dp / 2, b, zb], [xPad + dp / 2, b, zb], [xPad + dp / 2, a, za], [xPad - dp / 2, a, za]]); Q([[xPad + dp / 2, a, za], [xPad + dp / 2, b, zb], [xPad + dp / 2, b, z0 + .3], [xPad + dp / 2, a, z0 + .3]]); Q([[xPad - dp / 2, b, zb], [xPad - dp / 2, a, za], [xPad - dp / 2, a, z0 + .3], [xPad - dp / 2, b, z0 + .3]]); } for (const k of [-1, 1]) { const q = [[xPad - dp / 2, k * hw, z0 - .02], [xPad + dp / 2, k * hw, z0 - .02], [xPad + dp / 2, k * hw, z0 + .3], [xPad - dp / 2, k * hw, z0 + .3]]; g.poly(k > 0 ? q.reverse() : q); } }
  // bulkhead with the splined torque-shaft socket, stiffening ribs and the welded ring inside the box
  g.m('fin_dark').cbox(xBox0 + .14, 0, (z0 + z1) / 2 - .02, .05, .70, D - .02, .01); g.cbox(xBox0 + .44, 0, (z0 + .3 + z1) / 2, .04, .54, z1 - z0 - .32, .01);
  for (const x of [xBox0 + .17, xBox0 + .468]) { g.with(M.mul(M.t(x, 0, 0), M.ry(90)), h => { h.m('fin_steel').revolve([[.085, 0], [.15, 0], [.15, .02], [.125, .035], [.1, .035], [.085, .02]], 36); h.m('dark_hole').cyl([0, 0, .002], [0, 0, .004], .086, .086, 28); h.m('fin_steel'); for (let i = 0; i < 24; i++) h.with(M.rz(15 * i), w => w.box(.083, 0, .017, .008, .01, .03)); }); }
  // stepped root walls: ring lugs and fasteners
  for (const k of [-1, 1]) { g.m('fin_steel').tube(circle(.075, 20).map(p => [x0 + .7 + p[0] * .55, k * (.88 + p[0] * .55), z0 + .19 + p[1]]), .014, 6, { closed: true }); g.m('steel_bright'); for (const z of [-.12, .02, .16, .3]) g.cyl([xBox0 + .02, k * .38, z], [xBox0 + .02, k * .402, z], .02, .018, 6); }
  // hub: torque shaft, clamp collar and flared root fitting between the hull bearing and the bulkhead
  g.m('fin_dark').cyl([-.10, 0, 0], [xBox0 + .12, 0, 0], .235, .235, 40, { cap0: false }); g.m('fin_steel').cyl([.06, 0, 0], [.17, 0, 0], .30, .30, 44); g.m('steel_bright'); for (let i = 0; i < 20; i++) g.with(M.mul(M.t(.17, 0, 0), M.mul(M.ry(90), M.rz(18 * i))), h => h.cyl([.27, 0, 0], [.27, 0, .018], .014, .013, 6));
  g.m('fin_dark'); const ring = (x, w, zt, zb, r) => roundRect(w, zt - zb, r, 5).map(p => g.v(x, p[0], (zt + zb) / 2 + p[1])); { const A = [ring(.2, .56, .27, -.27, .26), ring(.34, .62, .33, -.26, .2), ring(xBox0 - .02, .74, z1 - .01, z0 + .02, .05), ring(xBox0 + .1, .74, z1 - .01, z0 + .02, .05)]; for (let i = 0; i + 1 < A.length; i++) for (let k = 0, n = A[0].length; k < n; k++) g.f([A[i][k], A[i][(k + 1) % n], A[i + 1][(k + 1) % n], A[i + 1][k]]); g.f(A[0].slice().reverse()); g.f(A[3].slice()); }
  return g;
}
export function finMounts() { // bearing housings on the tank wall
  const g = new Geo('Grid_Fin_Mounts'); for (const a of [0, 90, 270]) g.with(M.mul(M.radial(R, a, 65.35), M.ry(90)), h => {
    h.m('steel_cast').revolve([[.3, -.05], [.66, -.05], [.66, .03], [.62, .05], [.6, .05], [.58, .16], [.5, .19], [.42, .19], [.4, .06], [.3, .05]], 64); for (let i = 0; i < 44; i++) { const t = TAU * i / 44; h.with(M.rz(360 * i / 44), w => w.cbox(.665, 0, .012, .06, .045, .05, .008)); void t; } h.m('steel_gold').torus(.47, .02, .195, 64, 8); h.m('steel_bright').boltCircle(.54, 36, .014, .02, .178); h.m('dark_hole').cyl([0, 0, .02], [0, 0, .05], .41, .41, 40);
  });
  return g;
}

export function boosterTruss(q = 1) { // integrated hot-stage truss
  const g = new Geo('Booster_HotStage'), zb = 69.18, zt = 72.0, s = Math.round(240 * q);
  // machined interface ring: fine horizontal turning grooves on the outside
  const pr = [[4.36, zt], [4.497, zt], [4.503, zt + .006]]; for (let k = 0; k < 9; k++) { const z = zt + .034 + k * (B.truss - zt - .06) / 8.4; pr.push([4.504, z - .004], [4.5005, z - .0012], [4.5005, z + .0012], [4.504, z + .004]); } pr.push([4.504, B.truss - .012], [4.498, B.truss], [4.36, B.truss], [4.36, zt]);
  g.m('ring_mach').revolve(pr, s, { v: p => p[1] });
  g.m('steel_cast').torus(4.3, .025, zt + .04, s, 8);
  // nodes of the truss lie at 9 + 18 i degrees, the clevis brackets at 18 i; between two nodes the ring carries a bolted splice pad
  const at = (az, x, y, z) => C(4.5 + x, az + y / 4.5 / D2R, zt + z), PAD = [[-.03, .188], [.03, .188], [.05, .15], [.05, .118], [.088, .06], [.088, .034], [.066, -.012], [-.066, -.012], [-.088, .034], [-.088, .06], [-.05, .118], [-.05, .15]].reverse(), BOLT = [[.017, .168], [.034, .136], [.021, .103], [.02, .069], [.055, .069], [.034, .037], [.072, .037], [.02, .004], [.055, .004]];
  for (let i = 0; i < 20; i++) {
    const node = 9 + 18 * i, wide = i % 3 === 0;
    if (i % 3 !== 1 && i !== 12) { // splice pad with its hex bolts, and the bolted strip under the ring
      g.m('steel_panel').poly(PAD.map(p => at(18 * i, .0055, p[0], .06 + p[1]))); g.tint = 1; const e = PAD.map(p => [at(18 * i, .0055, p[0], .06 + p[1]), at(18 * i, -.004, p[0] * 1.03, .06 + p[1])]); for (let k = 0; k < e.length; k++) { const n = (k + 1) % e.length; g.poly([e[k][0], e[k][1], e[n][1], e[n][0]]); }
      for (const [y, z] of BOLT) for (const sd of [-1, 1]) { g.m('steel_bright').cyl(at(18 * i, .005, sd * y, .06 + z), at(18 * i, .0135, sd * y, .06 + z), .0098, .0092, 6); g.m('dark_hole').cyl(at(18 * i, .0134, sd * y, .06 + z), at(18 * i, .0139, sd * y, .06 + z), .0045, .0045, 6); }
      g.with(M.radial(4.43, 18 * i, zt), h => { h.m('aft_black').cbox(0, 0, -.007, .10, .50, .018, .004); h.m('steel_cast'); for (let c = 0; c < 8; c++) h.cyl([.022, -.21 + c * .06, -.015], [.022, -.21 + c * .06, -.034], .0125, .0115, 6); });
    }
    g.with(M.radial(4.43, node, zt), h => { h.m('steel_cast').cbox(0, 0, -.012, .13, wide ? .40 : .27, .026, .006); h.m('eng_dark').cyl([.03, 0, -.024], [.03, 0, -.045], .017, .015, 6); if (wide) for (const y of [-.175, .175]) { h.m('steel_cast').cbox(.055, y, -.014, .05, .055, .045, .006); h.m('eng_dark').cyl([.03, y, -.03], [.03, y, -.052], .016, .015, 6); } }); // node plate that the two strut heads are welded to
    if (i === 1 || i === 19 || i === 7 || i === 13) { const a = node + .8; g.m('steel_bright').tube([at(a, -.09, .012, -.24), at(a, -.05, .008, -.14), at(a, .012, .004, -.04), at(a, .032, .004, .03), at(a, .036, .022, .092), at(a, .034, .066, .132), at(a, .03, .125, .146)], .0165, 14); g.m('steel_cast').cyl(at(a, -.002, .15, .148), at(a, .046, .15, .148), .036, .033, 20); g.cyl(at(a, .046, .15, .148), at(a, .056, .15, .148), .02, .012, 16); } // purge line that loops out of the strut head
    if (i === 0 || i === 11) { const a = node - .8, T = (pts, r, n = 12) => g.tube(pts.map(p => at(a, ...p)), r, n); g.m('steel_bright'); T([[-.09, .0, -.26], [-.045, .0, -.13], [.02, .0, .045]], .0155); g.m('steel_cast').sphere(...at(a, .024, .0, .052), .029, 16, 10); g.m('steel_bright'); T([[.026, .01, .054], [.026, .16, .075], [.026, .33, .096], [.026, .52, .113]], .0155); T([[.012, .06, .03], [.012, .2, .035], [.012, .42, .062]], .005, 8); // probe with its harness, seated on a machined flat
      const flat = [[.40, .055], [1.02, .10], [1.02, .262], [.83, .262], [.70, .225], [.56, .24], [.40, .225]]; g.m('steel_panel').poly(flat.map(p => at(a, .0052, ...p))); g.m('steel_cast'); T([[.03, .5, .112], [.03, .68, .127], [.03, .86, .142]], .031, 20); g.sphere(...at(a, .03, .86, .142), .031, 18, 10); g.m('dark_hole').cyl(at(a, .055, .7, .13), at(a, .0625, .7, .13), .016, .016, 14); g.m('steel_bright'); for (const y of [.58, .78]) g.cyl(at(a, .058, y, .121), at(a, .064, y, .121), .006, .005, 6); for (const [y, z] of [[.7, .2], [.7, .235]]) g.cyl(at(a, .004, y, z), at(a, .014, y, z), .011, .01, 6); }
    const b = 18 * i, zc = zb + .13; g.with(M.radial(R, b, 0), h => { // clevis bracket: head at the hull edge, lower tie bar and two legs that run out to a point
      const alt = i % 4 === 2; h.m('truss_black'); h.cbox(.02, 0, zc - .03, .22, .34, .1, .02); h.cbox(.055, 0, zc - .40, .15, .26, .06, .012); for (const y of [-1, 1]) { h.cbox(-.01, y * .158, zc + .07, .13, .03, .2, .008); h.cbox(.06, y * .125, zc - .235, .2, .055, .41, .012); const leg = [[-.01, zc - .42], [.13, zc - .42], [.09, zc - .8], [.035, zc - 1.03], [-.01, zc - 1.06]]; for (const sd of [-1, 1]) { const yy = y * .125 + sd * .024; const q = leg.map(p => [p[0], yy, p[1]]); h.poly(sd > 0 ? q.reverse() : q); } for (let k = 0; k < 4; k++) h.poly([[leg[k][0], y * .125 - .024, leg[k][1]], [leg[k + 1][0], y * .125 - .024, leg[k + 1][1]], [leg[k + 1][0], y * .125 + .024, leg[k + 1][1]], [leg[k][0], y * .125 + .024, leg[k][1]]]); h.m('eng_dark'); for (let k = 0; k < 4; k++) h.cyl([.155, y * .125, zc - .08 - k * .09], [.167, y * .125, zc - .08 - k * .09], .014, .012, 6); h.m('truss_black'); }
      h.box(.02, 0, zc - .22, .02, .2, .34); h.m('eng_dark'); for (const y of [-.05, .05]) h.cyl([.03, y, zc - .13], [.055, y, zc - .13], .018, .016, 6); if (alt) h.m('truss_black').cbox(.13, 0, zc - .28, .1, .24, .48, .015);
    });
    for (const d of [-1, 1]) { const p0 = C(4.535, b + d * .85, zc - .01), p1 = C(4.44, b + d * 8.2, zt - .012), u = V.sub(p1, p0), L = V.len(u), q = t => V.mad(p0, u, t / L), cone = [[0, .043], [.12, .049], [.26, .066], [.42, .092], [.60, .124]]; g.m('steel_strut'); for (let k = 0; k + 1 < cone.length; k++) g.cyl(q(cone[k][0]), q(cone[k + 1][0]), cone[k][1], cone[k + 1][1], 28, { cap0: false, cap1: false }); g.cyl(q(.6), q(L - .34), .125, .125, 28); g.cyl(q(L - .34), q(L), .122, .043, 24, { cap0: false }); g.m('steel_cast').cyl(q(.592), q(.612), .130, .130, 28); g.cyl(q(L - .35), q(L - .33), .130, .130, 28); g.m('truss_black').cyl(q(-.05), q(.03), .055, .055, 16); }
  }
  return g;
}
const NUM = [84, 61, 58, 67, 57, 91, 125, 72, 50, 47, 92, 11, 63, 99, 112, 54, 43, 88, 28, 77, 33, 8, 106, 119, 70, 37, 42, 95, 116, 81, 64, 103, 122];
export function engineLabel(i, num) { // stencils unique to every engine
  const g = new Geo('Engine_Label_' + (i + 1)); spray(g, String(num), .17, SKIN.bell, ((i * 37) % 60) - 30, .68, 1.15); spray(g, 'TCA SN ' + (20 + (i * 13) % 70), .044, SKIN.collar, 12, 1.7565, .85); return spray(g, 'E' + (i + 1), .066, SKIN.cone, -18, 1.264, 1.1);
}
export function boosterEngines(q = 1) {
  const root = new Node('Booster_Engines'), fix = raptorSL({ q }), gim = raptorSL({ q, gimbal: true }); fix.name = 'Raptor3_Fixed'; gim.name = 'Raptor3_Gimballed';
  const pos = [['centre', gim], ['mid', gim], ['outer', fix]].flatMap(([k, e]) => RING[k].a.map(a => [RING[k].r, a, RING[k].z, e]));
  pos.forEach(([r, a, z, e], i) => { const n = new Node(`Raptor3_E${String(i + 1).padStart(2, '0')}`, e, M.radial(r, a, z)); n.add(new Node(`Raptor3_E${String(i + 1).padStart(2, '0')}_Stencil`, engineLabel(i, NUM[i]))); root.add(n); }); return root;
}
export function buildBooster(q = 1) {
  const n = new Node('Booster_B21'); n.add(new Node('Booster_Hull', boosterHull(q)), new Node('Booster_Details', boosterDetails(q)), new Node('Booster_Chines', boosterChines()), new Node('Booster_Aft', boosterAft(q)), engineFit(q), new Node('Grid_Fin_Mounts', finMounts()), new Node('Booster_HotStage', boosterTruss(q)), boosterEngines(q));
  const f = gridFin(); for (const a of [0, 90, 270]) n.add(new Node('Grid_Fin_' + a, f, M.radial(R + .12, a, 65.35)));
return n;
}

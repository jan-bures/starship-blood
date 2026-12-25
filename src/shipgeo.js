// shipgeo.js - outer mould line of the ship and helpers shared by the shield, flap and detail modules
// z = 0 at the skirt bottom (= booster hot-stage ring top); azimuth 0 = windward (tiled), 180 = leeward / tower side
import { V, M, D2R, TAU, rng } from './kernel.js';
export const SHIP = { R: 4.5, barrel: 38.4, H: 52.1 };
export const R = SHIP.R, ZB = SHIP.barrel, LN = 14.25, RHO = (R * R + LN * LN) / (2 * R), RT = .7, XC = LN - Math.sqrt((RHO - RT) ** 2 - (RHO - R) ** 2), ZT = ZB + LN - XC; // tangent ogive with a spherical tip
export const zTan = ZT + RT * Math.sqrt(RHO * RHO - (RHO - R) ** 2) / RHO * .985;
export function shipR(z) { if (z <= ZB) return R; if (z >= ZT + RT) return 0; if (z > zTan) return Math.sqrt(Math.max(0, RT * RT - (z - ZT) ** 2)); return Math.sqrt(RHO * RHO - (z - ZB) ** 2) + R - RHO; }
export function surf(az, z, d = 0) { const r = shipR(z), e = .01, s = z <= ZB ? 0 : (shipR(Math.min(z + e, ZT + RT - 1e-4)) - shipR(z - e)) / (2 * e), k = 1 / Math.hypot(1, s); const rr = r + d * k; return [rr * Math.cos(az * D2R), rr * Math.sin(az * D2R), z - s * k * d]; }
// frame on the hull: local x = outward normal, y = +azimuth, z = up along the surface
export function onHull(az, z, d = 0) { const p = surf(az, z, d), n = V.norm(V.sub(surf(az, z, 1), surf(az, z, 0))), t = [-Math.sin(az * D2R), Math.cos(az * D2R), 0]; return M.basis(n, t, V.cross(n, t), p); }
export const sstep = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const clipH = (p, f) => { const o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], da = f(a), db = f(b); if (da <= 0) o.push(a); if ((da < 0 && db > 0) || (da > 0 && db < 0)) { const t = da / (da - db); o.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); } } return o; };
export const area2 = p => { let a = 0; for (let i = 0; i < p.length; i++) { const b = p[(i + 1) % p.length]; a += p[i][0] * b[1] - b[0] * p[i][1]; } return a / 2; };
export const ccw = p => area2(p) < 0 ? p.slice().reverse() : p;
export const clipPoly = (p, poly) => { for (let i = 0; i < poly.length && p.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length]; p = clipH(p, q => -((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))); } return p; };
// value noise used for the uneven brightness of the gap filler
export const vn = (() => { const t = new Float32Array(4096), r = rng(77); for (let i = 0; i < 4096; i++) t[i] = r(); return (x, y) => { const xi = Math.floor(x), yi = Math.floor(y), a = x - xi, b = y - yi, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b), g = (i, j) => t[(((i * 73 + j * 1259) % 4096) + 4096) % 4096]; return (g(xi, yi) * (1 - u) + g(xi + 1, yi) * u) * (1 - v) + (g(xi, yi + 1) * (1 - u) + g(xi + 1, yi + 1) * u) * v; }; })();
export const tileTint = r => { const t = r(), k = .78 + .44 * r(); if (t < .02) return [k * .6, k * .6, k * .6]; if (t < .07) return [k * 1.4, k * 1.36, k * 1.3]; return [k * (.96 + .08 * r()), k, k * (1.0 + .08 * r())]; };
export const HEX = [[0, -1], [.8660254, -.5], [.8660254, .5], [0, 1], [-.8660254, .5], [-.8660254, -.5]];
// emit one flat tile: poly in local 2D, map(x,y,h) -> 3D
export function tile(g, poly, map, o) {
  const n = poly.length; let cx = 0, cy = 0; for (const p of poly) { cx += p[0] / n; cy += p[1] / n; } const sh = k => poly.map(p => { const dx = cx - p[0], dy = cy - p[1], l = Math.hypot(dx, dy) || 1; return [p[0] + dx * k / l, p[1] + dy * k / l]; });
  const h = o.h + o.dh; g.m(o.mat || 'tile').tint = o.tint; const A = sh(o.gap), a = A.map(p => g.vp(map(p[0], p[1], .004))), b = A.map(p => g.vp(map(p[0], p[1], h - (o.bev ? .0035 : 0))));
  for (let i = 0; i < n; i++) { const j = (i + 1) % n; g.f([a[i], a[j], b[j], b[i]]); } if (o.bev) { const c = sh(o.gap + .0045).map(p => g.vp(map(p[0], p[1], h))); for (let i = 0; i < n; i++) { const j = (i + 1) % n; g.f([b[i], b[j], c[j], c[i]]); } g.f(c); } else g.f(b); g.tint = 1;
}
// one tile draped over a curved relief: subdivided on a global grid so that neighbouring cells share vertices
export function drape(g, poly, map, o) {
  const c = .042, n = poly.length; let cx = 0, cy = 0; for (const p of poly) { cx += p[0] / n; cy += p[1] / n; } const ins = k => poly.map(p => { const dx = cx - p[0], dy = cy - p[1], l = Math.hypot(dx, dy) || 1; return [p[0] + dx * k / l, p[1] + dy * k / l]; });
  const lay = (P, h) => { const id = new Map(), vt = p => { const k = Math.round(p[0] * 2e4) + ',' + Math.round(p[1] * 2e4); let i = id.get(k); if (i === undefined) id.set(k, i = g.vp(map(p[0], p[1], h))); return i; }, xs = P.map(p => p[0]), ys = P.map(p => p[1]); for (let i = Math.floor(Math.min(...xs) / c); i * c < Math.max(...xs); i++) { const s = clipH(clipH(P, a => i * c - a[0]), a => a[0] - (i + 1) * c); if (s.length < 3) continue; for (let j = Math.floor(Math.min(...ys) / c); j * c < Math.max(...ys); j++) { const q = clipH(clipH(s, a => j * c - a[1]), a => a[1] - (j + 1) * c); if (q.length < 3 || Math.abs(area2(q)) < 1e-7) continue; const f = q.map(vt).filter((v, k, a) => v !== a[(k + a.length - 1) % a.length]); if (f.length > 2) g.f(f); } } };
  g.m('tile_felt').tint = o.felt; lay(poly, o.h - .0045); g.m('tile').tint = o.tint; const P = ins(o.gap); lay(P, o.h + o.dh);
  for (let i = 0; i < n; i++) { const a = P[i], b = P[(i + 1) % n], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / c)); for (let j = 0; j < k; j++) { const p = [a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k], q = [a[0] + (b[0] - a[0]) * (j + 1) / k, a[1] + (b[1] - a[1]) * (j + 1) / k]; g.poly([map(p[0], p[1], o.h - .012), map(q[0], q[1], o.h - .012), map(q[0], q[1], o.h + o.dh), map(p[0], p[1], o.h + o.dh)]); } } g.tint = 1;
}
// curved tile on a parametric cell: fn(u, v, d) with u, v in 0..1 and d the offset along the outward normal; du, dv = gap fractions
export function curvTile(g, fn, nu, nv, du, dv, rnd, o = {}) {
  g.m('tile_felt').tint = (o.felt ?? .8) * (.6 + .6 * rnd()); g.patch((u, v) => fn(u, v, -.0045), nu, nv, { flip: o.flip }); const dh = (rnd() - .5) * .0024, U = u => du + (1 - 2 * du) * u, W = v => dv + (1 - 2 * dv) * v; g.m(o.mat || 'tile').tint = o.tint || tileTint(rnd); g.patch((u, v) => fn(U(u), W(v), dh), nu, nv, { flip: o.flip });
  const wall = (a, b, m) => { for (let i = 0; i < m; i++) { const p = a(i / m), q = a((i + 1) / m), s = [fn(...p, dh), fn(...q, dh), fn(...q, -.012), fn(...p, -.012)]; g.poly((b !== !!o.flip) ? s : s.reverse()); } }; wall(t => [U(t), W(0)], false, nu); wall(t => [U(t), W(1)], true, nu); wall(t => [U(0), W(t)], true, nv); wall(t => [U(1), W(t)], false, nv); g.tint = 1;
}

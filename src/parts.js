// parts.js - reusable vehicle and ground hardware details
import { Geo, V, M, D2R, TAU, circle, roundRect, fillet } from './kernel.js';
export const C = V.cyl;
// clip a convex polygon against x>=a / x<=b
const clip = (p, a, s) => { const o = []; for (let i = 0; i < p.length; i++) { const P = p[i], Q = p[(i + 1) % p.length], d0 = (P[0] - a) * s, d1 = (Q[0] - a) * s; if (d0 >= 0) o.push(P); if ((d0 > 0 && d1 < 0) || (d0 < 0 && d1 > 0)) { const t = d0 / (d0 - d1); o.push([P[0] + (Q[0] - P[0]) * t, P[1] + (Q[1] - P[1]) * t]); } } return o; };
// plate with convex outline `poly` (x = arc length, y = up) wrapped on a cylinder of radius r: skin from r+d0 to r+d1
export function wrapPlate(g, poly, r, az, z, d0, d1, o = {}) {
  let ar = 0; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length]; ar += a[0] * b[1] - b[0] * a[1]; } if (ar < 0) poly = poly.slice().reverse();
  const P = (x, y, d) => C(r + d, az + x / r / D2R, z + y), xs = poly.map(p => p[0]), x0 = Math.min(...xs), x1 = Math.max(...xs), n = Math.max(1, Math.ceil((x1 - x0) / (o.step || .22)));
  for (let i = 0; i < n; i++) { const a = x0 + (x1 - x0) * i / n, b = x0 + (x1 - x0) * (i + 1) / n, c = clip(clip(poly, a, 1), b, -1); if (c.length > 2) g.poly(c.map(p => P(p[0], p[1], d1)), c); }
  for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], k = Math.max(1, Math.ceil(Math.abs(b[0] - a[0]) / (o.step || .22))); for (let j = 0; j < k; j++) { const p = [a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k], q = [a[0] + (b[0] - a[0]) * (j + 1) / k, a[1] + (b[1] - a[1]) * (j + 1) / k]; g.poly([P(p[0], p[1], d0), P(q[0], q[1], d0), P(q[0], q[1], d1), P(p[0], p[1], d1)]); } }
  return g;
}
export const rect = (w, h, cx = 0, cy = 0) => [[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2]];
// bolts along a polyline of local plate coordinates
export function plateBolts(g, pts, r, az, z, d, br = .012, bh = .012) { for (const p of pts) { const a = az + p[0] / r / D2R, n = C(1, a, 0); g.cyl(C(r + d, a, z + p[1]), C(r + d + bh, a, z + p[1]), br, br * .9, 6, { cap0: false }); void n; } return g; }
export const edgePts = (w, h, nx, ny, cx = 0, cy = 0) => { const o = []; for (let i = 0; i <= nx; i++) { const x = cx - w / 2 + w * i / nx; o.push([x, cy - h / 2], [x, cy + h / 2]); } for (let i = 1; i < ny; i++) { const y = cy - h / 2 + h * i / ny; o.push([cx - w / 2, y], [cx + w / 2, y]); } return o; };
// round flanged port on the hull
export function port(g, r, az, z, R, o = {}) {
  const s = o.seg || 32; g.with(M.mul(M.radial(r, az, z), M.ry(90)), h => { // local z = outward
    h.m(o.ring || 'steel_panel').revolve([[R * .72, -.02], [R * 1.35, -.02], [R * 1.35, .012], [R * 1.3, .018], [R * 1.04, .02], [R * 1.02, .045], [R * .84, .05], [R * .78, .03], [R * .72, 0]], s);
    h.m(o.inner || 'dark_hole'); h.revolve([[R * .76, .012], [0, .012]], s); if (o.cone) h.m(o.inner || 'dark_hole').revolve([[R * .7, .02], [R * .5, .035], [R * .45, .06], [R * .2, .065], [0, .065]], s);
    h.m('steel_bright'); for (let i = 0; i < (o.bolts || 16); i++) { const a = TAU * i / (o.bolts || 16); h.cyl([Math.cos(a) * R * 1.18, Math.sin(a) * R * 1.18, .015], [Math.cos(a) * R * 1.18, Math.sin(a) * R * 1.18, .03], R * .045, R * .04, 6, { cap0: false }); }
  }); return g;
}
// vertical pipe on the hull with saddle clamps
export function vpipe(g, r, az, z0, z1, rad, o = {}) {
  const off = o.off ?? rad + .05, R = r + off; g.m(o.mat || 'steel_tube').cyl(C(R, az, z0), C(R, az, z1), rad, rad, o.seg || 20, { cap0: o.cap0, cap1: o.cap1 });
  for (let z = z0 + (o.first ?? 1); z < z1 - .3; z += o.sp || 1.83) { g.m(o.mat || 'steel_tube').cyl(C(R, az, z - .05), C(R, az, z + .05), rad * 1.09, rad * 1.09, o.seg || 20); if (o.clamps !== false) g.with(M.radial(r, az, z + .25), h => { h.m(o.cm || 'steel_cast').cbox(off * .5, 0, 0, off + rad * .4, rad * 2.9, .09, .01); for (const y of [-1, 1]) { h.cbox(.012, y * rad * 1.75, 0, .024, rad * .9, .2, .006); h.m('steel_bright'); for (const q of [-.06, .06]) h.cyl([.02, y * rad * 1.8, q], [.035, y * rad * 1.8, q], .011, .01, 6); h.m(o.cm || 'steel_cast'); } }); } return g;
}
// rectangular cable cover (raceway) following the hull between z0 and z1
export function raceway(g, r, az, z0, z1, w, d, o = {}) {
  const seg = o.seg || 1.83, n = Math.max(1, Math.round((z1 - z0) / seg)), L = (z1 - z0) / n, b = Math.min(.09, d * .5), prof = [[0, -w / 2], [d - b, -w / 2], [d - b * .3, -w / 2 + b * .3], [d, -w / 2 + b], [d + .012, 0], [d, w / 2 - b], [d - b * .3, w / 2 - b * .3], [d - b, w / 2], [0, w / 2]];
  g.with(M.radial(r - .02, az, 0), h => {
    for (let i = 0; i < n; i++) { const a = z0 + i * L + .006, c = z0 + (i + 1) * L - .006; h.m(o.mat || 'steel_panel').tint = .92 + .16 * ((i * 7919 % 13) / 13); const A = prof.map(p => h.v(p[0], p[1], a)), B = prof.map(p => h.v(p[0], p[1], c)); for (let k = 0; k + 1 < prof.length; k++) h.f([A[k], A[k + 1], B[k + 1], B[k]], [[prof[k][1], a], [prof[k + 1][1], a], [prof[k + 1][1], c], [prof[k][1], c]]); h.f(B.slice()); h.f(A.slice().reverse()); h.tint = 1;
      for (const y of [-1, 1]) { h.m('steel_panel').box(.03, y * (w / 2 + .035), (a + c) / 2, .02, .07, c - a - .02); h.m('steel_bright'); for (let k = 0; k < 6; k++) h.cyl([.038, y * (w / 2 + .038), a + (k + .5) * L / 6], [.05, y * (w / 2 + .038), a + (k + .5) * L / 6], .011, .01, 6, { cap0: false }); }
      h.m('steel_cast').box(d * .5 + .008, 0, c + .006, d + .03, w + .03, .035); }
  }); return g;
}
// D-section cable duct lofted through stations [z, width, depth, band?]; o.arch = height of the arched opening at the lower end
// smooth formed sheet with octagonal fastener pads along both edges, like the leeward raceways of the V3 ships
export const dProf = (w, d, n = 14, e = 2.7) => { const o = []; for (let i = 0; i <= n; i++) { const t = -Math.PI / 2 + Math.PI * i / n, c = Math.cos(t), s = Math.sin(t); o.push([d * Math.pow(Math.max(0, c), 2 / e), w / 2 * Math.sign(s) * Math.pow(Math.abs(s), 2 / e)]); } return o; };
export function duct(g, r, az, st, o = {}) {
  const n = o.n || 14, arch = o.arch || 0; g.with(M.radial(r - .015, az, 0), h => {
    const ring = (z, w, d, k = 0) => dProf(w, d, n).map(p => [p[0], p[1], z + k * Math.pow(p[0] / d, .85)]), kArch = z => arch * Math.max(0, 1 - (z - st[0][0]) / (arch * 2.1));
    // vertical loft
    for (let i = 0; i + 1 < st.length; i++) { const [z0, w0, d0, m0] = st[i], [z1, w1, d1] = st[i + 1], L = z1 - z0, seg = Math.abs(w1 - w0) > .01 ? 5 : Math.max(1, Math.round(L / (o.seg || 1.83))), ease = t => t * t * (3 - 2 * t); let prev = null, pA = null, pw = w0;
      for (let j = 0; j <= seg; j++) { const t = j / seg, z = z0 + L * t, w = w0 + (w1 - w0) * ease(t), d = d0 + (d1 - d0) * ease(t), cur = ring(z, w, d, i === 0 ? (j === 0 ? arch : (arch ? arch * Math.max(0, 1 - t * L / (arch * 1.6)) : 0)) : 0);
        if (prev) { h.m(m0 || 'steel_smooth').tint = .94 + .12 * ((i * 31 + j * 17) % 7) / 7; const A = pA || prev.map(p => h.vp(p)), B = cur.map(p => h.vp(p)); pA = B; for (let k = 0; k < n; k++) h.f([A[k], A[k + 1], B[k + 1], B[k]], [[prev[k][1], prev[k][2]], [prev[k + 1][1], prev[k + 1][2]], [cur[k + 1][1], cur[k + 1][2]], [cur[k][1], cur[k][2]]]); h.tint = 1;
          if (seg > 1 && w1 === w0 && j < seg) h.m('steel_cast').tube(ring(z, w + .004, d + .002), .0045, 4); }
        prev = cur; pw = w; }
      void pw;
      // fastener pads
      if (Math.abs(w1 - w0) < .01 && !m0) { const c = Math.max(2, Math.round(L / (o.pad || .3))); for (let j = 0; j < c; j++) { const z = z0 + (j + .5) * L / c; for (const y of [-1, 1]) { if (i === 0 && arch && z < z0 + arch * .55) continue; const q = dProf(w0, d0, n)[y < 0 ? 2 : n - 2], u = dProf(w0, d0, n)[y < 0 ? 1 : n - 1], v = dProf(w0, d0, n)[y < 0 ? 3 : n - 3], tn = V.norm([v[0] - u[0], v[1] - u[1], 0]), nm = [y < 0 ? -tn[1] * -1 : -tn[1], y < 0 ? -tn[0] : tn[0], 0]; let N = [Math.abs(tn[1]), y * Math.abs(tn[0]), 0]; void nm; h.with(M.basis(V.cross([0, 0, 1], N), [0, 0, 1], N, [q[0], q[1], z]), b => { b.m('steel_cast').cyl([0, 0, -.004], [0, 0, .006], .046, .042, 8, { cap0: false, phase: .5 }); b.m('dark_hole').cyl([0, 0, .006], [0, 0, .0075], .024, .024, 16, { cap0: false }); b.m('steel_bright').cyl([0, 0, .006], [0, 0, .016], .013, .012, 6, { cap0: false }); }); } } }
    }
    const [z0, w0, d0] = st[0]; // dark closure behind the arched opening
    if (arch) { h.m('duct_dark'); const R0 = ring(z0, w0 * .985, d0 * .97, arch).map(p => [p[0], p[1], p[2] + .012]), base = R0.map(p => [.0, p[1], z0 + .02]); for (let k = 0; k < n; k++) h.poly([base[k], base[k + 1], R0[k + 1], R0[k]]); h.m('steel_cast').tube(ring(z0, w0, d0, arch), .006, 5); }
    const e = st[st.length - 1]; if (o.nose) { const L = o.nose; let prev = ring(e[0], e[1], e[2]), A = prev.map(p => h.vp(p)); for (let j = 1; j <= 14; j++) { const t = Math.sin(j / 14 * Math.PI / 2), k = Math.cos(j / 14 * Math.PI / 2); /* rings share their vertices, so the shading is smooth */ const cur = ring(e[0] + L * t, e[1] * (.45 + .55 * k), Math.max(.012, e[2] * k)); h.m('steel_smooth'); const B = cur.map(p => h.vp(p)); for (let q = 0; q < n; q++) h.f([A[q], A[q + 1], B[q + 1], B[q]]); prev = cur; A = B; } h.poly(prev); }
    // lumpy white sealant around the hood
    if (o.seal) { const zt = o.seal, W = z => { for (let i = 0; i + 1 < st.length; i++) if (z <= st[i + 1][0]) return st[i][1] + (st[i + 1][1] - st[i][1]) * Math.max(0, (z - st[i][0]) / (st[i + 1][0] - st[i][0])); return e[1]; }; const pts = [], L = [], N = 90, wob = x => .5 * Math.sin(x * 2.3) + .3 * Math.sin(x * 5.1 + 1) + .2 * Math.sin(x * 9.7 + 2); for (let i = 0; i <= N; i++) { const z = zt + (z0 - zt) * i / N; pts.push([.02, -W(z) / 2 - .022, z]); } for (let i = 1; i < 50; i++) pts.push([.02, -w0 / 2 - .02 + (w0 + .04) * i / 50, z0 - .02 - .010 * wob(i * .55)]); for (let i = N; i >= 0; i--) { const z = zt + (z0 - zt) * i / N; pts.push([.02, W(z) / 2 + .022, z]); } let q = 0; pts.forEach((p, i) => { if (i) q += V.dist(p, pts[i - 1]); L.push(q); }); h.m('sealant').patch((u, v) => { const i = Math.round(u * (pts.length - 1)), p = pts[i], a = pts[Math.max(0, i - 2)], b = pts[Math.min(pts.length - 1, i + 2)], dy = b[1] - a[1], dz = b[2] - a[2], n = Math.hypot(dy, dz) || 1, t = (v * 2 - .5) * Math.PI, r = Math.min(1, .25 + Math.min(i, pts.length - 1 - i) * .3) * (.027 + .009 * wob(L[i] * 17) + .003 * Math.sin(t * 2 + L[i] * 40)); return [p[0] + r * .8 * Math.sin(t), p[1] + r * Math.cos(t) * -dz / n, p[2] + r * Math.cos(t) * dy / n]; }, pts.length - 1, 12, { flip: true }); }
  }); return g;
}
// loose coil of cable or hose
export function coil(g, c, R, r, n, seed = 1) { const pts = []; for (let i = 0; i <= n * 20; i++) { const a = TAU * i / 20, k = Math.sin(i * .37 + seed) * .07 * R; pts.push([c[0] + Math.sin(i * .21) * r * 2, c[1] + Math.cos(a) * (R + k), c[2] + Math.sin(a) * (R * 1.25 + k)]); } return g.tube(pts, r, 5); }

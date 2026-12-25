// kernel.js - dependency-free procedural mesh kernel (metres, Z up). Runs in Node, Baku and the browser.
// Geo = multi-material polygon soup with per-corner UVs and a per-face tint. Matrices are column-major 16-arrays.
export const TAU = Math.PI * 2, PI = Math.PI, D2R = Math.PI / 180;
export const V = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  mad: (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: a => Math.hypot(a[0], a[1], a[2]),
  norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t],
  dist: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]),
  // cylindrical helper: azimuth in degrees
  cyl: (r, az, z) => [r * Math.cos(az * D2R), r * Math.sin(az * D2R), z],
};
export const M = {
  id: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
  mul: (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  chain: (...ms) => ms.reduce((a, b) => M.mul(a, b)),
  t: (x, y, z) => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1],
  s: (x, y = x, z = x) => [x, 0, 0, 0, 0, y, 0, 0, 0, 0, z, 0, 0, 0, 0, 1],
  rz: d => { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [c, s, 0, 0, -s, c, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]; },
  rx: d => { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1]; },
  ry: d => { const c = Math.cos(d * D2R), s = Math.sin(d * D2R); return [c, 0, -s, 0, 0, 1, 0, 0, s, 0, c, 0, 0, 0, 0, 1]; },
  basis: (x, y, z, o = [0, 0, 0]) => [x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, o[0], o[1], o[2], 1],
  // z axis along p0->p1; x axis as close to `side` as possible
  along: (p0, p1, side = [0, 0, 1]) => {
    const z = V.norm(V.sub(p1, p0)); let x = V.mad(side, z, -V.dot(side, z));
    if (V.len(x) < 1e-6) { const s = Math.abs(z[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]; x = V.mad(s, z, -V.dot(s, z)); }
    x = V.norm(x); return M.basis(x, V.cross(z, x), z, p0);
  },
  pt: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]],
  // frame on a cylinder/revolved surface: local x = outward, y = +azimuth, z = up
  radial: (r, az, z) => M.mul(M.rz(az), M.t(r, 0, z)),
};
export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export class Geo {
  constructor(name) { this.name = name; this.P = []; this.FV = []; this.FS = []; this.FM = []; this.UV = []; this.FC = []; this.mats = []; this.cur = -1; this.T = M.id(); this.stack = []; this.tint = 1; this.m('default'); }
  m(name) { let i = this.mats.indexOf(name); if (i < 0) { i = this.mats.length; this.mats.push(name); } this.cur = i; return this; }
  push(mat) { this.stack.push(this.T); this.T = M.mul(this.T, mat); return this; }
  pop() { this.T = this.stack.pop(); return this; }
  with(mat, fn) { this.push(mat); fn(this); this.pop(); return this; }
  v(x, y, z) { const m = this.T, P = this.P; P.push(m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]); return P.length / 3 - 1; }
  vp(p) { return this.v(p[0], p[1], p[2]); }
  f(idx, uvs) { for (let i = 0; i < idx.length; i++) { this.FV.push(idx[i]); if (uvs) this.UV.push(uvs[i][0], uvs[i][1]); else this.UV.push(0, 0); } this.FS.push(idx.length); this.FM.push(this.cur); this.FC.push(this.tint); return this; }
  poly(pts, uvs) { return this.f(pts.map(p => this.vp(p)), uvs); }
  get faces() { return this.FS.length; }
  // ---- solids -------------------------------------------------------------
  box(cx, cy, cz, sx, sy, sz) {
    const x = sx / 2, y = sy / 2, z = sz / 2, a = [];
    for (const [i, j, k] of [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]) a.push(this.v(cx + i * x, cy + j * y, cz + k * z));
    const U = (w, h) => [[0, 0], [w, 0], [w, h], [0, h]];
    this.f([a[3], a[2], a[1], a[0]], U(sx, sy)); this.f([a[4], a[5], a[6], a[7]], U(sx, sy));
    this.f([a[0], a[1], a[5], a[4]], U(sx, sz)); this.f([a[1], a[2], a[6], a[5]], U(sy, sz));
    this.f([a[2], a[3], a[7], a[6]], U(sx, sz)); this.f([a[3], a[0], a[4], a[7]], U(sy, sz)); return this;
  }
  // box with chamfered edges so that it catches highlights
  cbox(cx, cy, cz, sx, sy, sz, b = 0.01) {
    b = Math.min(b, sx * 0.45, sy * 0.45, sz * 0.45); const h = [sx / 2, sy / 2, sz / 2], id = {};
    const g = (i, j, k, ax) => { const key = i + ',' + j + ',' + k + ',' + ax; if (id[key] !== undefined) return id[key]; const s = [i, j, k], p = [0, 0, 0]; for (let d = 0; d < 3; d++) p[d] = s[d] * (h[d] - (d === ax ? 0 : b)); return id[key] = this.v(cx + p[0], cy + p[1], cz + p[2]); };
    const U = (w, hh) => [[0, 0], [w, 0], [w, hh], [0, hh]], S = [1, -1];
    // convex solid: orient every face away from the centre using its sign vector
    const F = (keys, n, uv) => { const c = keys.map(([i, j, k, ax]) => { const s = [i, j, k]; return [0, 1, 2].map(d => s[d] * (h[d] - (d === ax ? 0 : b))); }), nn = V.cross(V.sub(c[1], c[0]), V.sub(c[2], c[0])), q = keys.map(k => g(...k)); this.f(V.dot(nn, n) < 0 ? q.reverse() : q, uv); };
    for (const s of S) { F([[s, -1, -1, 0], [s, 1, -1, 0], [s, 1, 1, 0], [s, -1, 1, 0]], [s, 0, 0], U(sy, sz)); F([[-1, s, -1, 1], [1, s, -1, 1], [1, s, 1, 1], [-1, s, 1, 1]], [0, s, 0], U(sx, sz)); F([[-1, -1, s, 2], [1, -1, s, 2], [1, 1, s, 2], [-1, 1, s, 2]], [0, 0, s], U(sx, sy)); }
    for (const s of S) for (const t of S) { F([[s, t, -1, 0], [s, t, -1, 1], [s, t, 1, 1], [s, t, 1, 0]], [s, t, 0]); F([[-1, s, t, 1], [-1, s, t, 2], [1, s, t, 2], [1, s, t, 1]], [0, s, t]); F([[s, -1, t, 0], [s, 1, t, 0], [s, 1, t, 2], [s, -1, t, 2]], [s, 0, t]); }
    for (const i of S) for (const j of S) for (const k of S) F([[i, j, k, 0], [i, j, k, 1], [i, j, k, 2]], [i, j, k]);
    return this;
  }
  // rectangular beam between two points; w along `side`, h along the third axis
  beam(p0, p1, w, h, side = [0, 0, 1], ext = 0) { const L = V.dist(p0, p1); if (L < 1e-6) return this; return this.with(M.along(p0, p1, side), g => g.box(0, 0, L / 2, w, h, L + 2 * ext)); }
  // I-beam: web along `side` (depth d), flange width w
  ibeam(p0, p1, d, w, side = [0, 0, 1], tf = 0.025, tw = 0.018) {
    const L = V.dist(p0, p1); if (L < 1e-6) return this;
    return this.with(M.along(p0, p1, side), g => { g.box(d / 2 - tf / 2, 0, L / 2, tf, w, L); g.box(-d / 2 + tf / 2, 0, L / 2, tf, w, L); g.box(0, 0, L / 2, d - 2 * tf, tw, L); });
  }
  cyl(p0, p1, r0, r1 = r0, seg = 16, o = {}) {
    const L = V.dist(p0, p1); if (L < 1e-7) return this;
    return this.with(M.along(p0, p1, o.side || [0, 0, 1]), g => {
      const a = [], b = [];
      for (let i = 0; i < seg; i++) { const t = TAU * (i + (o.phase || 0)) / seg, c = Math.cos(t), s = Math.sin(t); a.push(g.v(c * r0, s * r0, 0)); if (r1 > 1e-6) b.push(g.v(c * r1, s * r1, L)); }
      const apex = r1 > 1e-6 ? -1 : g.v(0, 0, L);
      for (let i = 0; i < seg; i++) { const j = (i + 1) % seg, u0 = i / seg, u1 = (i + 1) / seg; if (apex >= 0) g.f([a[i], a[j], apex], [[u0, 0], [u1, 0], [u0, L]]); else g.f([a[i], a[j], b[j], b[i]], [[u0, 0], [u1, 0], [u1, L], [u0, L]]); }
      if (o.cap0 !== false) g.f(a.slice().reverse()); if (o.cap1 !== false && apex < 0) g.f(b);
    });
  }
  // tube along a polyline with parallel-transported frames
  tube(pts, r, seg = 10, o = {}) {
    const n = pts.length; if (n < 2) return this; const closed = !!o.closed, rings = [];
    const tan = i => { const a = closed ? pts[(i - 1 + n) % n] : pts[Math.max(0, i - 1)], b = closed ? pts[(i + 1) % n] : pts[Math.min(n - 1, i + 1)]; return V.norm(V.sub(b, a)); };
    let t0 = tan(0), x = o.up ? V.mad(o.up, t0, -V.dot(o.up, t0)) : null;
    if (!x || V.len(x) < 1e-5) { const s = Math.abs(t0[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]; x = V.mad(s, t0, -V.dot(s, t0)); } x = V.norm(x);
    let len = 0; const lens = [];
    for (let i = 0; i < n; i++) {
      const t = tan(i); x = V.norm(V.mad(x, t, -V.dot(x, t))); const y = V.cross(t, x), rr = typeof r === 'function' ? r(i / (closed ? n : n - 1), i) : r; if (i) len += V.dist(pts[i], pts[i - 1]); lens.push(len);
      let k = 1; if (i > 0 && i < n - 1 || closed) { const a = V.norm(V.sub(pts[i], pts[(i - 1 + n) % n])); k = 1 / Math.max(0.5, V.dot(a, t)); }
      const ring = []; for (let j = 0; j < seg; j++) { const th = TAU * j / seg, c = Math.cos(th) * rr, s = Math.sin(th) * rr; ring.push(this.vp([pts[i][0] + x[0] * c + y[0] * s, pts[i][1] + x[1] * c + y[1] * s, pts[i][2] + x[2] * c + y[2] * s])); }
      rings.push(ring); void k;
    }
    const m = closed ? n : n - 1;
    for (let i = 0; i < m; i++) { const A = rings[i], B = rings[(i + 1) % n], l0 = lens[i], l1 = i + 1 < n ? lens[i + 1] : len + V.dist(pts[n - 1], pts[0]); for (let j = 0; j < seg; j++) { const k = (j + 1) % seg; this.f([A[j], A[k], B[k], B[j]], [[j / seg, l0], [(j + 1) / seg, l0], [(j + 1) / seg, l1], [j / seg, l1]]); } }
    if (!closed && o.caps !== false) { this.f(rings[0].slice().reverse()); this.f(rings[n - 1]); }
    return this;
  }
  // pipe through way-points with filleted bends
  pipe(way, r, bend = r * 3, seg = 12, o = {}) { return this.tube(fillet(way, bend, o.bs || 6), r, seg, o); }
  torus(R, r, z = 0, segR = 64, segr = 12, a0 = 0, a1 = 360, o = {}) {
    const full = Math.abs(a1 - a0) >= 359.999, n = full ? segR : segR + 1, pts = [];
    for (let i = 0; i < n; i++) pts.push(V.cyl(R, a0 + (a1 - a0) * i / segR, z)); return this.tube(pts, r, segr, { closed: full, up: [0, 0, 1], ...o });
  }
  // surface of revolution about z. profile: [[r,z,(mat)],...] ordered so that outward is on the left when going up
  revolve(prof, seg = 64, o = {}) {
    const a0 = o.a0 ?? 0, a1 = o.a1 ?? 360, full = Math.abs(a1 - a0) >= 359.999, n = full ? seg : seg + 1, R = [];
    let s = 0; const arc = prof.map((p, i) => { if (i) s += Math.hypot(p[0] - prof[i - 1][0], p[1] - prof[i - 1][1]); return s; });
    const uf = o.u || (a => a / 360), vf = o.v || ((p, i) => arc[i]), mod = o.mod;
    for (const [pi, p] of prof.entries()) { if (p[0] < 1e-6) { R.push([this.v(0, 0, p[1])]); continue; } const ring = []; for (let i = 0; i < n; i++) { const az = a0 + (a1 - a0) * i / seg, rr = p[0] + (mod ? mod(az, pi, i) : 0); ring.push(this.v(rr * Math.cos(az * D2R), rr * Math.sin(az * D2R), p[1])); } R.push(ring); }
    for (let k = 0; k + 1 < prof.length; k++) {
      if (prof[k + 1][2]) this.m(prof[k + 1][2]);
      const A = R[k], B = R[k + 1], va = vf(prof[k], k), vb = vf(prof[k + 1], k + 1);
      for (let i = 0; i < seg; i++) {
        const j = full ? (i + 1) % seg : i + 1, ua = uf(a0 + (a1 - a0) * i / seg), ub = uf(a0 + (a1 - a0) * (i + 1) / seg);
        if (A.length === 1 && B.length === 1) continue;
        let q, uv; if (A.length === 1) { q = [A[0], B[j], B[i]]; uv = [[ua, va], [ub, vb], [ua, vb]]; } else if (B.length === 1) { q = [A[i], A[j], B[0]]; uv = [[ua, va], [ub, va], [ua, vb]]; } else { q = [A[i], A[j], B[j], B[i]]; uv = [[ua, va], [ub, va], [ub, vb], [ua, vb]]; }
        if (o.flip) { q.reverse(); uv.reverse(); } if (o.tint) this.tint = o.tint((ua + ub) * 180, i); this.f(q, uv);
      }
    } if (o.tint) this.tint = 1; return this;
  }
  // extrude an XY polygon from z0 to z1 (counter-clockwise polygon)
  prism(poly, z0, z1, o = {}) {
    let area = 0; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length]; area += a[0] * b[1] - b[0] * a[1]; } if (area < 0) poly = poly.slice().reverse();
    const a = poly.map(p => this.v(p[0], p[1], z0)), b = poly.map(p => this.v(p[0], p[1], z1)), uv = poly.map(p => [p[0], p[1]]), n = poly.length;
    if (o.cap0 !== false) this.f(a.slice().reverse(), uv.slice().reverse()); if (o.cap1 !== false) this.f(b, uv);
    for (let i = 0, l = 0; i < n; i++) { const j = (i + 1) % n, d = Math.hypot(poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]); this.f([a[i], a[j], b[j], b[i]], [[l, z0], [l + d, z0], [l + d, z1], [l, z1]]); l += d; } return this;
  }
  // plate in XY with a hole: outer and inner loops with the same vertex count
  plateHole(outer, inner, z0, z1) {
    const n = outer.length, A = [outer, inner].map(l => [z0, z1].map(z => l.map(p => this.v(p[0], p[1], z)))), [o, i] = A;
    for (let k = 0; k < n; k++) { const j = (k + 1) % n, U = q => q.map(p => [p[0], p[1]]); this.f([o[1][k], o[1][j], i[1][j], i[1][k]], U([outer[k], outer[j], inner[j], inner[k]])); this.f([i[0][k], i[0][j], o[0][j], o[0][k]], U([inner[k], inner[j], outer[j], outer[k]])); this.f([o[0][k], o[0][j], o[1][j], o[1][k]]); this.f([i[1][k], i[1][j], i[0][j], i[0][k]]); } return this;
  }
  sphere(cx, cy, cz, r, seg = 16, rings = 8, sz = 1) { const p = []; for (let i = 0; i <= rings; i++) { const t = -PI / 2 + PI * i / rings; p.push([Math.max(0, r * Math.cos(t)), r * sz * Math.sin(t)]); } p[0][0] = p[rings][0] = 0; return this.with(M.t(cx, cy, cz), g => g.revolve(p, seg)); }
  // parametric patch fn(u,v)->[x,y,z], 0..1
  patch(fn, nu, nv, o = {}) {
    const id = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) id.push(this.vp(fn(i / nu, j / nv))); const uvf = o.uv || ((u, v) => [u, v]);
    for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, q = [id[a], id[a + 1], id[a + nu + 2], id[a + nu + 1]], uv = [uvf(i / nu, j / nv), uvf((i + 1) / nu, j / nv), uvf((i + 1) / nu, (j + 1) / nv), uvf(i / nu, (j + 1) / nv)]; if (o.flip) { q.reverse(); uv.reverse(); } this.f(q, uv); } return this;
  }
  bolt(p, n, r = 0.012, h = 0.01, seg = 6) { return this.cyl(p, V.mad(p, n, h), r, r * 0.92, seg, { cap0: false }); }
  boltCircle(R, n, r, h, z = 0, seg = 6) { for (let i = 0; i < n; i++) this.bolt(V.cyl(R, 360 * i / n, z), [0, 0, 1], r, h, seg); return this; }
  // ---- structures ---------------------------------------------------------
  railing(pts, h = 1.07, o = {}) {
    const r = o.r || 0.024, up = o.up || [0, 0, 1], sp = o.sp || 1.6, s = o.seg || 5, closed = o.closed, n = pts.length;
    for (let i = 0; i < (closed ? n : n - 1); i++) { const a = pts[i], b = pts[(i + 1) % n], L = V.dist(a, b), k = Math.max(1, Math.round(L / sp)); for (const t of [1, 0.52]) this.cyl(V.mad(a, up, h * t), V.mad(b, up, h * t), r, r, s); if (o.toe !== false) this.beam(V.mad(a, up, 0.06), V.mad(b, up, 0.06), 0.1, 0.008, up); for (let j = 0; j < k + (closed || i < n - 2 ? 0 : 1); j++) { const p = V.lerp(a, b, j / k); this.cyl(p, V.mad(p, up, h), r, r, s); } } return this;
  }
  ladder(p0, p1, w = 0.45, out = [1, 0, 0], o = {}) {
    const d = V.norm(V.sub(p1, p0)), s = V.norm(V.cross(d, out)), L = V.dist(p0, p1), n = Math.floor(L / 0.3);
    for (const k of [-1, 1]) this.beam(V.mad(p0, s, k * w / 2), V.mad(p1, s, k * w / 2), 0.06, 0.02, out); for (let i = 1; i <= n; i++) { const c = V.mad(p0, d, i * 0.3 - 0.15); this.cyl(V.mad(c, s, -w / 2), V.mad(c, s, w / 2), 0.012, 0.012, 5); }
    if (o.cage) for (let z = 2.4; z < L; z += 1.2) { const c = V.mad(p0, d, z), pts = []; for (let i = 0; i <= 8; i++) { const a = PI * i / 8; pts.push(V.mad(V.mad(c, s, Math.cos(a) * 0.36), out, Math.sin(a) * 0.7)); } this.tube(pts, 0.014, 4); }
    if (o.cage) for (let i = 1; i < 8; i += 1.5) { const a = PI * i / 8, off = V.add(V.mul(s, Math.cos(a) * 0.36), V.mul(out, Math.sin(a) * 0.7)); this.beam(V.add(V.mad(p0, d, 2.4), off), V.add(p1, off), 0.04, 0.008, out); } return this;
  }
  stairs(p0, p1, w = 0.9, o = {}) {
    const dz = p1[2] - p0[2], h = [p1[0] - p0[0], p1[1] - p0[1], 0], L = V.len(h), d = V.norm(h), s = [-d[1], d[0], 0], n = Math.max(2, Math.round(Math.abs(dz) / 0.2));
    for (const k of [-1, 1]) { const a = V.mad(p0, s, k * w / 2), b = V.mad(p1, s, k * w / 2); this.beam(a, b, 0.24, 0.02, [0, 0, 1]); if (o.rail !== false) { for (const t of [1, 0.55]) this.cyl([a[0], a[1], a[2] + t], [b[0], b[1], b[2] + t], 0.021, 0.021, 5); for (let j = 0; j <= 3; j++) { const p = V.lerp(a, b, j / 3); this.cyl(p, [p[0], p[1], p[2] + 1], 0.021, 0.021, 5); } } }
    for (let i = 0; i < n; i++) { const t = (i + 0.5) / n, c = V.lerp(p0, p1, t); this.with(M.basis(d, s, [0, 0, 1], c), g => g.box(0, 0, 0, L / n * 0.95 + 0.03, w, 0.03)); } return this;
  }
  merge(g, mat = null) { // append another Geo
    const base = this.P.length / 3, T = mat ? M.mul(this.T, mat) : this.T; for (let i = 0; i < g.P.length; i += 3) { const p = M.pt(T, [g.P[i], g.P[i + 1], g.P[i + 2]]); this.P.push(p[0], p[1], p[2]); }
    const map = g.mats.map(n => { const c = this.cur; this.m(n); const i = this.cur; this.cur = c; return i; });
    for (let i = 0; i < g.FV.length; i++) this.FV.push(g.FV[i] + base); for (let i = 0; i < g.UV.length; i++) this.UV.push(g.UV[i]); for (let i = 0; i < g.FS.length; i++) { this.FS.push(g.FS[i]); this.FM.push(map[g.FM[i]]); this.FC.push(g.FC[i]); } return this;
  }
}
export function fillet(way, bend, bs = 6) {
  if (way.length < 3 || bend <= 0) return way.slice(); const out = [way[0]];
  for (let i = 1; i < way.length - 1; i++) {
    const p = way[i], a = V.sub(way[i - 1], p), b = V.sub(way[i + 1], p), la = V.len(a), lb = V.len(b), ua = V.norm(a), ub = V.norm(b), cos = Math.max(-1, Math.min(1, V.dot(ua, ub))), ang = Math.acos(cos);
    if (ang > PI - 0.02 || ang < 0.02) { out.push(p); continue; }
    const R = Math.min(bend, Math.tan(ang / 2) * Math.min(la, lb) * 0.49), d = R / Math.tan(ang / 2), c = V.mad(p, V.norm(V.add(ua, ub)), R / Math.sin(ang / 2)), s = V.mad(p, ua, d), e = V.mad(p, ub, d), vs = V.sub(s, c), ve = V.sub(e, c), th = PI - ang, sn = Math.sin(th);
    for (let k = 0; k <= bs; k++) { const t = k / bs, w0 = Math.sin((1 - t) * th) / sn, w1 = Math.sin(t * th) / sn; out.push([c[0] + vs[0] * w0 + ve[0] * w1, c[1] + vs[1] * w0 + ve[1] * w1, c[2] + vs[2] * w0 + ve[2] * w1]); }
  } out.push(way[way.length - 1]); return out;
}
export const circle = (r, n, cx = 0, cy = 0, ph = 0) => Array.from({ length: n }, (_, i) => { const a = TAU * i / n + ph; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; });
export const roundRect = (w, h, r, n = 5) => { const o = [], x = w / 2 - r, y = h / 2 - r; for (const [cx, cy, a] of [[x, y, 0], [-x, y, 90], [-x, -y, 180], [x, -y, 270]]) for (let i = 0; i <= n; i++) { const t = (a + 90 * i / n) * D2R; o.push([cx + r * Math.cos(t), cy + r * Math.sin(t)]); } return o; };
// linear interpolation in a [[x,y],...] table
export const lut = (tab, x) => { if (x <= tab[0][0]) return tab[0][1]; for (let i = 1; i < tab.length; i++) if (x <= tab[i][0]) { const [a, b] = [tab[i - 1], tab[i]]; return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]); } return tab[tab.length - 1][1]; };
// smooth (Catmull-Rom) resampling of a [[a,b],...] profile
export const smooth = (p, n = 6) => { const o = []; for (let i = 0; i < p.length - 1; i++) { const a = p[Math.max(0, i - 1)], b = p[i], c = p[i + 1], d = p[Math.min(p.length - 1, i + 2)]; for (let k = 0; k < n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t; o.push([0, 1].map(q => 0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t2 + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t3))); } } o.push(p[p.length - 1].slice(0, 2)); return o; };

// Scene graph -----------------------------------------------------------------
// Node: {name, geo?, m, kids}. Prototypes are Geos shared by several nodes.
export class Node { constructor(name, geo = null, m = null) { this.name = name; this.geo = geo; this.m = m || M.id(); this.kids = []; } add(...n) { for (const k of n) this.kids.push(k); return this; } }

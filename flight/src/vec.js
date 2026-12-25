// vec.js - vectors, column-major 4 x 4 matrices, random numbers and the nodes of a tree (metres, z up)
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

// a node of the model: name, mesh, matrix, children
export class Node { constructor(name, geo = null, m = null) { this.name = name; this.geo = geo; this.m = m || M.id(); this.kids = []; } add(...n) { for (const k of n) this.kids.push(k); return this; } }

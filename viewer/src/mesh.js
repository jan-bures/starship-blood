// mesh.js - turns kernel node trees into packed, indexed buffers grouped by material (runs in a worker)
import { M } from '../../src/kernel.js'; import { MAT } from '../../src/matdefs.js';
const NEED_UV = new Set(['hull', 'armour', 'nozzle', 'striae', 'ribs', 'dome', 'rivets', 'terrain']);
const COS = Math.cos(38 * Math.PI / 180);
/** Corner normals with a 38 degree crease angle, then corners that agree are welded back together. */
function prepare(geo) {
  const nf = geo.FS.length, nv = geo.P.length / 3, P = geo.P, FV = geo.FV, nc = FV.length, FN = new Float32Array(nf * 3), start = new Int32Array(nf + 1), cf = new Int32Array(nc), ang = new Float32Array(nc);
  for (let f = 0, o = 0; f < nf; f++) { const k = geo.FS[f]; start[f] = o; let x = 0, y = 0, z = 0; for (let i = 0; i < k; i++) { const a = FV[o + i] * 3, b = FV[o + (i + 1) % k] * 3; x += (P[a + 1] - P[b + 1]) * (P[a + 2] + P[b + 2]); y += (P[a + 2] - P[b + 2]) * (P[a] + P[b]); z += (P[a] - P[b]) * (P[a + 1] + P[b + 1]); } const l = Math.hypot(x, y, z) || 1; FN[3 * f] = x / l; FN[3 * f + 1] = y / l; FN[3 * f + 2] = z / l;
    for (let i = 0; i < k; i++) { const c = FV[o + i] * 3, a = FV[o + (i + k - 1) % k] * 3, b = FV[o + (i + 1) % k] * 3, ux = P[a] - P[c], uy = P[a + 1] - P[c + 1], uz = P[a + 2] - P[c + 2], vx = P[b] - P[c], vy = P[b + 1] - P[c + 1], vz = P[b + 2] - P[c + 2], d = (ux * vx + uy * vy + uz * vz) / ((Math.hypot(ux, uy, uz) * Math.hypot(vx, vy, vz)) || 1); cf[o + i] = f; ang[o + i] = Math.acos(Math.max(-1, Math.min(1, d))) + 1e-4; } o += k; start[f + 1] = o; }
  const head = new Int32Array(nv).fill(-1), next = new Int32Array(nc); for (let c = nc - 1; c >= 0; c--) { next[c] = head[FV[c]]; head[FV[c]] = c; }
  const N = new Float32Array(nc * 3); for (let c = 0; c < nc; c++) { const f = cf[c] * 3, a = FN[f], b = FN[f + 1], d = FN[f + 2]; let x = 0, y = 0, z = 0; for (let e = head[FV[c]]; e >= 0; e = next[e]) { const g = cf[e] * 3; if (FN[g] * a + FN[g + 1] * b + FN[g + 2] * d >= COS) { const w = ang[e]; x += FN[g] * w; y += FN[g + 1] * w; z += FN[g + 2] * w; } } const l = Math.hypot(x, y, z) || 1; N[3 * c] = x / l; N[3 * c + 1] = y / l; N[3 * c + 2] = z / l; }
  return { N, cf, start, head, next };
}
class Bucket { // growable typed arrays for one material
  constructor(uv) { this.n = 0; this.t = 0; this.cap = 4096; this.icap = 8192; this.p = new Float32Array(this.cap * 3); this.nn = new Int16Array(this.cap * 4); this.c = new Uint8Array(this.cap * 4); this.uv = uv ? new Float32Array(this.cap * 2) : null; this.i = new Uint32Array(this.icap); }
  room(v, t) { const g = (a, n) => { const b = new a.constructor(n); b.set(a); return b; }; if (this.n + v > this.cap) { while (this.n + v > this.cap) this.cap *= 2; this.p = g(this.p, this.cap * 3); this.nn = g(this.nn, this.cap * 4); this.c = g(this.c, this.cap * 4); if (this.uv) this.uv = g(this.uv, this.cap * 2); } if (this.t + t > this.icap) { while (this.t + t > this.icap) this.icap *= 2; this.i = g(this.i, this.icap); } }
}
function emit(geo, pre, m, buckets) {
  const { N, start } = pre, P = geo.P, FV = geo.FV, nc = FV.length, idm = m.every((v, i) => Math.abs(v - (i % 5 ? 0 : 1)) < 1e-9), out = new Int32Array(nc).fill(-1), vc = geo.VC, det = m[0] * (m[5] * m[10] - m[6] * m[9]) - m[4] * (m[1] * m[10] - m[2] * m[9]) + m[8] * (m[1] * m[6] - m[2] * m[5]), fl = det < 0;
  for (let f = 0; f < geo.FS.length; f++) {
    const name = geo.mats[geo.FM[f]]; let b = buckets.get(name); if (!b) buckets.set(name, b = new Bucket(NEED_UV.has(MAT[name]?.k))); const k = geo.FS[f], o = start[f]; b.room(k, (k - 2) * 3); const t = geo.FC[f], T = [t[0] ?? t, t[1] ?? t, t[2] ?? t];
    for (let i = 0; i < k; i++) { const c = o + i, v = FV[c]; let r = -1; for (let e = pre.head[v]; e >= 0 && e < c; e = pre.next[e]) if (out[e] >= 0 && geo.FM[pre.cf[e]] === geo.FM[f] && Math.abs(N[3 * e] - N[3 * c]) + Math.abs(N[3 * e + 1] - N[3 * c + 1]) + Math.abs(N[3 * e + 2] - N[3 * c + 2]) < .004 && geo.FC[pre.cf[e]] === t && (!b.uv || (geo.UV[2 * e] === geo.UV[2 * c] && geo.UV[2 * e + 1] === geo.UV[2 * c + 1]))) { r = out[e]; break; }
      if (r < 0) { r = b.n++; let x = P[3 * v], y = P[3 * v + 1], z = P[3 * v + 2], a = N[3 * c], q = N[3 * c + 1], d = N[3 * c + 2]; if (!idm) { const X = m[0] * x + m[4] * y + m[8] * z + m[12], Y = m[1] * x + m[5] * y + m[9] * z + m[13], Z = m[2] * x + m[6] * y + m[10] * z + m[14]; x = X; y = Y; z = Z; const A = m[0] * a + m[4] * q + m[8] * d, B = m[1] * a + m[5] * q + m[9] * d, C = m[2] * a + m[6] * q + m[10] * d, l = Math.hypot(A, B, C) || 1; a = A / l; q = B / l; d = C / l; }
        b.p[3 * r] = x; b.p[3 * r + 1] = y; b.p[3 * r + 2] = z; b.nn[4 * r] = a * 32767; b.nn[4 * r + 1] = q * 32767; b.nn[4 * r + 2] = d * 32767; if (vc) for (let j = 0; j < 3; j++) b.c[4 * r + j] = Math.max(0, Math.min(255, vc[4 * v + j] * 127.5)); else for (let j = 0; j < 3; j++) b.c[4 * r + j] = Math.max(0, Math.min(255, T[j] * 127.5)); b.c[4 * r + 3] = 255; if (b.uv) { b.uv[2 * r] = geo.UV[2 * c]; b.uv[2 * r + 1] = geo.UV[2 * c + 1]; } }
      out[c] = r; }
    for (let j = 1; j + 1 < k; j++) { b.i[b.t++] = out[o]; b.i[b.t++] = out[o + (fl ? j + 1 : j)]; b.i[b.t++] = out[o + (fl ? j : j + 1)]; } }
}
const pack = (b, material) => ({ material, position: b.p.slice(0, b.n * 3), normal: b.nn.slice(0, b.n * 4), color: b.c.slice(0, b.n * 4), uv: b.uv ? b.uv.slice(0, b.n * 2) : null, index: b.i.slice(0, b.t) });
/** groups: names of nodes that keep their own transform; shared geometry becomes instanced batches */
export function pack3(root, moving = []) {
  const uses = new Map(), cnt = n => { if (n.geo) uses.set(n.geo, (uses.get(n.geo) || 0) + 1); n.kids.forEach(cnt); }; cnt(root); const groups = [{ name: 'root', parent: null, m: M.id(), b: new Map(), inst: new Map() }], prep = new Map(), P = g => { let p = prep.get(g); if (!p) prep.set(g, p = prepare(g)); return p; };
  const walk = (n, m, gi) => { let w = M.mul(m, n.m), g = gi; if (moving.includes(n.name)) { groups.push({ name: n.name, parent: gi, m: w, b: new Map(), inst: new Map() }); g = groups.length - 1; w = M.id(); } if (n.geo) { if (uses.get(n.geo) > 2) { const G = groups[g].inst; if (!G.has(n.geo)) G.set(n.geo, []); G.get(n.geo).push(w); } else { emit(n.geo, P(n.geo), w, groups[g].b); if (uses.get(n.geo) === 1) prep.delete(n.geo); } } n.kids.forEach(k => walk(k, w, g)); }; walk(root, M.id(), 0);
  const res = groups.map(g => { const meshes = [...g.b].map(([k, b]) => pack(b, k)); for (const [geo, ms] of g.inst) { const b = new Map(); emit(geo, P(geo), M.id(), b); for (const [k, q] of b) meshes.push({ ...pack(q, k), name: geo.name, instances: Float32Array.from(ms.flat()) }); } return { name: g.name, parent: g.parent, m: g.m, meshes }; });
  return res;
}
export const buffers = gs => gs.flatMap(g => g.meshes.flatMap(m => [m.position.buffer, m.normal.buffer, m.color.buffer, m.index.buffer, ...(m.uv ? [m.uv.buffer] : []), ...(m.instances ? [m.instances.buffer] : [])]));

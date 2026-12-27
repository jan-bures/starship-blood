// model.js - reads the model file that web/tools/model.blood writes ("./build/tools model FILE"): the one model of the ship, the booster and the site, as node trees
import { Node } from './vec.js';
const no = (n, f) => Array.from({ length: n }, (_, i) => f(String(i + 1).padStart(2, '0'))), TVC = ids => ids.flatMap(i => ['A', 'B'].flatMap(k => [`TVC_${i}_${k}`, `TVC_${i}_${k}_Rod`]));
/* payload bay (web/geo/payload.blood): satellites, their distance in the stack, the two columns */
export const BAY = { z0: 31.95, z1: 44.5, r: 4.40, slotZ: 34.92, h: .88, half: 54 }, SAT = { l: 6.04, w: 2.90, t: .30 }, PITCH = .56, COLX = 1.53, SATS = Array.from({ length: 24 }, (_, i) => 'Sat_' + String(i).padStart(2, '0'));
/* nodes that keep their own transform in the film */
export const MOVE = { booster: ['Grid_Fin_0', 'Grid_Fin_90', 'Grid_Fin_270', ...TVC(no(13, i => 'E' + i))], ship: ['Ship_ForwardFlap_A', 'Ship_ForwardFlap_B', 'Ship_AftFlap_A', 'Ship_AftFlap_B', ...TVC(['S1', 'S2', 'S3'])], boosterEngines: no(13, i => 'Raptor3_E' + i), shipEngines: ['SL0', 'SL1', 'SL2'], pad: ['Booster_QD_A', 'Booster_QD_B'], tower: ['Chopstick_Assembly', 'Chopstick_A', 'Chopstick_B', 'Landing_Beam_A', 'Landing_Beam_B', 'Hoist_Cables', 'Ship_QD_Arm', 'Ship_QD_Plate', 'Ship_QD_Cover'], bay: [...SATS, 'Bay_Door'], site: [] };
/* only: names of the trees to read; bare: names and places without the meshes */
export function readModel(buf, { only = null, bare = false } = {}) {
  const dv = new DataView(buf), td = new TextDecoder(); let o = 0;
  const u32 = () => { const v = dv.getUint32(o, true); o += 4; return v; }, i32 = () => { const v = dv.getInt32(o, true); o += 4; return v; }, str = () => { const n = u32(), s = td.decode(new Uint8Array(buf, o, n)); o += (n + 3) & ~3; return s; };
  const arr = (T, n) => { const a = new T(buf, o, n); o += (a.byteLength + 3) & ~3; return a; };
  if (u32() !== 0x4C444D53) throw new Error('not a model file'); const out = {};
  for (let t = u32(); t > 0; t--) {
    const name = str(), ng = u32(), nn = u32(), geos = [], nodes = [], root = new Node(name), skip = bare || only && !only.includes(name);
    for (let i = 0; i < ng; i++) { const g = { name: str() }; g.mats = Array.from({ length: u32() }, str); const nv = u32(), nf = u32(), nc = u32(), vc = u32(); if (skip) { o += nv * 12 + nf * 16 + nc * 12 + ((nf + 3) & ~3) + vc * nv * 12; geos.push(null); continue; } g.P = arr(Float32Array, nv * 3); g.FS = arr(Uint32Array, nf); g.FV = arr(Uint32Array, nc); g.FM = arr(Uint8Array, nf); const c = arr(Float32Array, nf * 3); g.FC = Array(nf); let last = null; for (let f = 0; f < nf; f++) { const a = c[3 * f], b = c[3 * f + 1], d = c[3 * f + 2]; g.FC[f] = last && last[0] === a && last[1] === b && last[2] === d ? last : last = [a, b, d]; } g.UV = arr(Float32Array, nc * 2); g.VC = null; if (vc) { const v = arr(Float32Array, nv * 3); g.VC = new Float32Array(nv * 4).fill(1); for (let k = 0; k < nv; k++) for (let j = 0; j < 3; j++) g.VC[4 * k + j] = v[3 * k + j]; } geos.push(g); }
    for (let i = 0; i < nn; i++) { const nm = str(), p = i32(), g = i32(), m = Array.from({ length: 16 }, (_, k) => dv.getFloat64(o + 8 * k, true)); o += 128; m[15] = 1; const n = new Node(nm, g < 0 ? null : geos[g], m); nodes.push(n); (p < 0 ? root : nodes[p]).kids.push(n); }
    if (!only || only.includes(name)) out[name] = root;
  }
  return out;
}

// tvc.js - thrust vector hardware shared by both stages, shaped after footage of the three centre engines of a ship swinging through their range.
// Every steering engine hangs from a bearing in a rubber boot and is pushed by two electric actuators that come out of round wells on its outward side.
import { Geo, Node, M, V, D2R } from './kernel.js'; import { C } from './parts.js'; import { text } from './font.js';
/** in the axes of an engine (x = away from the vehicle's centre line): well centres, actuator lugs and the height of the pivot */
export const WELL = [.442, .470], LUG = [.215, .235, 1.99], PIVOT = 2.80;
/** surface part turned about x, y that follows a sloping face: profile [radius, height below the face], from the rim inwards */
export function hug(g, zf, x, y, prof, seg, a0 = 0, a1 = 360) {
  const full = a1 - a0 > 359.9, n = full ? seg : seg + 1, R = prof.map(([r, h]) => r < 1e-6 ? [g.v(x, y, zf(Math.hypot(x, y)) - h)] : Array.from({ length: n }, (_, i) => { const a = (a0 + (a1 - a0) * i / seg) * D2R, X = x + r * Math.cos(a), Y = y + r * Math.sin(a); return g.v(X, Y, zf(Math.hypot(X, Y)) - h); }));
  for (let k = 0; k + 1 < R.length; k++) for (let i = 0; i < seg; i++) { const j = full ? (i + 1) % seg : i + 1, A = R[k], B = R[k + 1]; if (B.length === 1) g.f([B[0], A[j], A[i]]); else g.f([B[i], B[j], A[j], A[i]]); }
}
// housing radius along its length, s = distance from the mounting face
const HORN = L => [[-.16, .196], [.24, .198], [.29, .194], [.34, .180], [.40, .160], [.45, .150], [.52, .143], [L * .62, .126], [L * .76, .108], [L * .83, .101], [L * .845, .104], [L * .875, .104], [L * .88, .094], [L * .88, .060]];
const NO = [35, 49, 21, 46, 18, 52, 27, 61, 33, 40, 14, 58, 25, 67, 30, 44, 12, 55, 38, 63, 16, 71, 29, 47, 53, 19];
/** housing: origin on the mounting face, +z towards the engine, +x outwards */
function housing(L, q) {
  const g = new Geo('TVC_Actuator'), n = q < .5 ? 20 : 40; g.m('tvc_black').revolve(HORN(L).map(([z, r]) => [r, z]).reverse(), n, { flip: true });
  g.m('rubber').revolve([[.200, -.015], [.212, -.004], [.214, .012], [.206, .020], [.197, .020]], n); if (q < .5) return g;
  g.m('eng_dark'); for (let i = 0; i < 12; i++) { const p = C(.099, 30 * i, L * .86); g.cyl([p[0] * 1.045, p[1] * 1.045, p[2]], [p[0] * 1.10, p[1] * 1.10, p[2]], .006, .005, 6, { cap0: false }); }
  // connector block and its cable back into the well
  g.with(M.radial(.146, 118, .52), h => { h.m('eng_dark').cbox(.02, 0, 0, .05, .07, .11, .008); h.m('hose_black').pipe([[.035, 0, -.05], [.045, 0, -.12], [.085, .01, -.22], [.085, .015, -.5]], .011, .06, 7); }); return g;
}
function rod() { // origin on the engine lug, +z back into the housing
  const g = new Geo('TVC_Rod'); g.m('steel_bright').cyl([0, 0, .06], [0, 0, .52], .046, .046, 20); g.m('eng_dark').revolve([[0, -.052], [.05, -.045], [.062, -.02], [.062, .05], [.052, .08], [.046, .085]], 24); g.m('steel_cast').cyl([0, -.062, 0], [0, .062, 0], .024, .024, 14); return g;
}
function label(L, num) { const g = new Geo('TVC_Label_' + num), P = HORN(L), R = s => { for (let i = 1; i < P.length; i++) if (s <= P[i][0]) { const a = P[i - 1], b = P[i]; return a[1] + (b[1] - a[1]) * (s - a[0]) / ((b[0] - a[0]) || 1); } return .1; }; g.m('stencil'); text(g, String(num), .075, (x, y) => { const s = .50 - y, r = R(s) + .0004, a = -x / r; return [r * Math.cos(a), r * Math.sin(a), s]; }, { w: 1.05, sub: .15 }); return g; }
/** neutral matrices of one actuator: base = engine matrix, y = side (+1 / -1), zw = mounting face above the engine's exit plane; tilt = engine matrix while it is swung out */
export function actuatorPose(base, y, zw, tilt = base) { const W = M.pt(base, [WELL[0], WELL[1] * y, zw]), P = M.pt(tilt, [LUG[0], LUG[1] * y, LUG[2]]), out = [base[0], base[1], base[2]]; return [M.along(W, P, out), M.along(P, W, out)]; }
/** all actuators of a list of engines: E = [[name, matrix, zw], ...] */
export function actuators(name, E, q = 1, geo = null) {
  const root = new Node(name, geo), pro = new Map(), r = rod(); let k = 0;
  for (const [id, base, zw] of E) for (const y of [1, -1]) { const L = Math.hypot(WELL[0] - LUG[0], WELL[1] - LUG[1], zw - LUG[2]), key = L.toFixed(3); if (!pro.has(key)) pro.set(key, housing(L, q)); const [a, b] = actuatorPose(base, y, zw), s = y > 0 ? 'A' : 'B', n = new Node(`TVC_${id}_${s}`, pro.get(key), a); if (q >= .5) n.add(new Node(`TVC_${id}_${s}_No`, label(L, NO[k % NO.length] + (name[0] === 'S' ? 9 : 0)))); k++; root.add(n, new Node(`TVC_${id}_${s}_Rod`, r, b)); }
  return root;
}
/** mounting flange of a well: open bore, ring and studs on a sloping face */
export function well(g, zf, x, y, o = {}) {
  const n = o.seg || 40; g.m('dark_hole'); hug(g, zf, x, y, [[.222, .001], [0, -.03]], n); g.m(o.mat || 'steel_cast'); hug(g, zf, x, y, [[o.r1 || .262, 0], [o.r1 || .262, .018], [(o.r1 || .262) - .006, .023], [.222, .023], [.216, .012], [.216, -.05]], n);
}
/** bearing block between the engine head and the stage: pale casting with round lightening holes */
export function bearing(g, z, s = n => n) {
  const P = [[.150, z(2.600)], [.156, z(2.618)], [.158, z(2.66)], [.172, z(2.75)], [.187, z(2.83)], [.190, z(2.872)], [.184, z(2.892)], [.10, z(2.898)], [0, z(2.898)]], R = h => { for (let i = 1; i < P.length; i++) if (h <= P[i][1]) { const a = P[i - 1], b = P[i]; return a[0] + (b[0] - a[0]) * (h - a[1]) / ((b[1] - a[1]) || 1); } return .18; };
  g.m('gimbal_cast').revolve(P, s(48), { mod: (a, i) => i > 0 && i < 6 ? .007 * Math.cos(4 * a * D2R) : 0 });
  for (let i = 0; i < 8; i++) { const a = 45 * i + 22.5, h = z(2.79); g.with(M.mul(M.radial(R(h) - .004, a, h), M.ry(-11)), w => { w.m('gimbal_cast').cyl([-.02, 0, 0], [.009, 0, 0], .036, .034, 20, { cap0: false }); w.m('dark_hole').cyl([.004, 0, 0], [.0096, 0, 0], .0255, .0255, 18, { cap0: false }); }); }
  g.m('steel_cast'); for (let i = 0; i < 24; i++) { const p = C(.166, 15 * i, z(2.612)); g.cyl(p, [p[0], p[1], p[2] + .012], .007, .006, 6, { cap0: false }); }
}

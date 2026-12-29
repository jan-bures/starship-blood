// joints.js - how the actuators of the flaps follow the flaps: the arithmetic of web/geo/motion.blood for the film. joints.json comes from `web/build/tools joints`.
import { M, V, D2R } from './vec.js'; import J from './joints.json' with { type: 'json' };
export const JOINTS = J, LINK = 3, BEND = 1, RIDE = 2;
/** turn by d degrees about the line through c along the unit vector k */
export const turnAt = (c, k, d) => { const s = Math.sin(d * D2R), q = 1 - Math.cos(d * D2R), f = e => { const a = V.cross(k, e); return V.mad(V.mad(e, a, s), V.cross(k, a), q); }, x = f([1, 0, 0]), y = f([0, 1, 0]), z = f([0, 0, 1]); return M.basis(x, y, z, V.sub(c, [x[0] * c[0] + y[0] * c[1] + z[0] * c[2], x[1] * c[0] + y[1] * c[1] + z[1] * c[2], x[2] * c[0] + y[2] * c[1] + z[2] * c[2]])); };
const reach = (d, l1, l2) => Math.max((l2 * l2 - l1 * l1 + d * d) / (2 * d * l2), -1);
/** the points P, Q, B, A of a linkage; v: how far the forward and the aft flaps are folded, in degrees */
export function points(j, v) {
  const o = j.pt.slice(), [P, Q, B, A] = j.pt; o[0] = M.pt(turnAt(j.c, j.axis, v[j.by]), P);
  if (j.solve === BEND) {
    const l1 = V.dist(P, Q), l2 = V.dist(Q, B), u0 = V.norm(V.sub(B, P)), m0 = V.norm(V.cross(j.side, u0)), r = V.sub(Q, P), a = V.dot(r, m0), c = V.dot(r, V.cross(u0, m0)), h0 = Math.max(Math.hypot(a, c), 1e-9);
    const u = V.norm(V.sub(B, o[0])), m = V.norm(V.cross(j.side, u)), n = V.mad(V.mul(m, a / h0), V.cross(u, m), c / h0), soft = Math.max(reach(V.dist(P, B), l1, l2), .9); let t = reach(V.dist(o[0], B), l1, l2); if (t > soft) t = soft + (1 - soft) * Math.tanh((t - soft) / (1 - soft));
    o[1] = V.mad(V.mad(B, u, -l2 * t), n, l2 * Math.sqrt(Math.max(0, 1 - t * t)));
  } else if (j.solve === RIDE) o[1] = V.mad(o[0], V.norm(V.sub(A, o[0])), V.dist(P, Q));
  return o;
}
/** matrix of the piece: the flap in the frame of the ship, a link in its own */
export function pose(j, v) {
  if (j.kind !== LINK) return turnAt(j.c, j.axis, v[j.by]);
  const q = points(j, v), b = M.along(q[j.from], q[j.to], j.side); if (!j.long) return b;
  const k = (V.dist(q[j.from], q[j.to]) - j.e[0] - j.e[1]) / (V.dist(j.pt[j.from], j.pt[j.to]) - j.e[0] - j.e[1]); return M.chain(b, M.t(0, 0, j.e[0] * (1 - k)), M.s(1, 1, k));
}

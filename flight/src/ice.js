// ice.js - frost that breaks off the tanks at liftoff: thin plates that fall behind the climbing vehicle, tumbling and pushed outwards
import * as T from 'three'; import { stack, rot, LIFT } from './flight.js'; import { V, rng } from './vec.js';
const N = 1500;
export class Ice {
  constructor(film) {
    const g = new T.BufferGeometry(), r = rng(11), P = [], I = [], M = 5; for (let k = 0; k < 2; k++) for (let i = 0; i < M; i++) { const a = i / M * 2 * Math.PI, q = .32 + .2 * r(); P.push(q * Math.cos(a), q * Math.sin(a), k ? .035 : -.035); }
    for (let i = 1; i < M - 1; i++) I.push(0, i + 1, i, M, M + i, M + i + 1); for (let i = 0; i < M; i++) { const j = (i + 1) % M; I.push(i, j, M + i, j, M + j, M + i); } g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setIndex(I); const f = g.toNonIndexed(); f.computeVertexNormals();
    this.m = new T.InstancedMesh(f, new T.MeshStandardMaterial({ color: 0xe6edf2, roughness: .55, metalness: 0 }), N); this.m.frustumCulled = false; this.m.castShadow = false; this.m.receiveShadow = true; this.m.visible = false; film.root.add(this.m);
    this.p = Array.from({ length: N }, (_, i) => { const u = r(), tr = LIFT - .8 + 11 * u * u, q = r(), az = i % 6 === 0 ? Math.PI * (1 + (q - .5) * .8) /* the ship: only its steel side has frost, the tiles have none */ : q * 2 * Math.PI, z = i % 6 === 0 ? 73 + 24 * r() : 7 + 60 * r(), S = stack(tr, { noVap: true }), S2 = stack(tr + .02, { noVap: true }), e = [4.62 * Math.cos(az), 4.62 * Math.sin(az), z], a = V.add(S.booster.p, rot(S.booster.q, e)), b = V.add(S2.booster.p, rot(S2.booster.q, e)); const s = .16 + .85 * r() ** 4, vt = 9 + 11 * Math.sqrt(s) * (.6 + .8 * r()); return { tr, a, v: V.mul(V.sub(b, a), 50), o: rot(S.booster.q, [Math.cos(az), Math.sin(az), 0]), s: [s * (.6 + .8 * r()), s, .5 + .5 * r()], vt, vo: 1 + 3.5 * r(), ax: new T.Vector3(r() - .5, r() - .5, r() - .5).normalize(), w: (r() - .5) * 26, ph: r() * 6, life: 2.2 + 3.4 * r() }; });
  }
  pose(S, O) {
    const t = S.t, on = !!S.ice && t > LIFT - 1 && t < 24; this.m.visible = on; if (!on) return; const M = new T.Matrix4(), q = new T.Quaternion(), p = new T.Vector3(), s = new T.Vector3();
    this.p.forEach((f, i) => { const d = t - f.tr; if (d < 0 || d > f.life) { M.makeScale(0, 0, 0); this.m.setMatrixAt(i, M); return; } const tau = f.vt / 9.8, k = tau * (1 - Math.exp(-d / tau)), z = f.a[2] - f.vt * d + (f.v[2] + f.vt) * k; const out = f.vo * k + .25 * Math.sin(f.ph + d * 7); if (z < 3) { M.makeScale(0, 0, 0); this.m.setMatrixAt(i, M); return; } p.set(f.a[0] + f.v[0] * k + f.o[0] * out - O[0], f.a[1] + f.v[1] * k + f.o[1] * out - O[1], z - O[2]); q.setFromAxisAngle(f.ax, f.ph + f.w * d); const e = Math.min(1, d * 6) * Math.min(1, (f.life - d) * 3); s.set(f.s[0] * e, f.s[1] * e, f.s[2] * e); M.compose(p, q, s); this.m.setMatrixAt(i, M); }); this.m.instanceMatrix.needsUpdate = true;
  }
}

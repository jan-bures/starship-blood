// clash.mjs - writes clash.txt for clash.c: where the ship and its burning engines are, seen from the booster, and what the booster's own engines do, 240 times a second
import { writeFileSync } from 'node:fs'; import { staging, rot } from '../src/flight.js'; import { ENG } from '../src/engpos.js'; import { V } from '../src/vec.js';
const T0 = 140.8, T1 = +(process.argv[2] || 148.2), D2R = Math.PI / 180, H = 2.8, out = [];
for (let k = 0; k <= Math.round((T1 - T0) * 240); k++) {
  const t = T0 + k / 240, S = staging(t), B = S.booster, P = S.ship, bx = [[1, 0, 0], [0, 1, 0], [0, 0, 1]].map(e => rot(B.q, e)), dir = v => bx.map(e => V.dot(e, v)), into = p => dir(V.sub(p, B.p)), a = into(P.p), n = dir(rot(P.q, [0, 0, 1])), row = [t, ...a, ...n];
  const nozzle = (E, thr, gim, i) => { const g = gim?.[i] || [0, 0], x = Math.sin(g[0] * D2R), y = Math.sin(g[1] * D2R); return { p: [E[0] - H * x, E[1] - H * y, E[2]], d: V.norm([-x, -y, -1]), r: E[3], k: thr[i] || 0 }; };
  for (let i = 0; i < 6; i++) { const e = nozzle(ENG.ship[i], P.thr, P.gim, i); row.push(...into(V.add(P.p, rot(P.q, e.p))), ...dir(rot(P.q, e.d)), e.r, e.k); }
  const on = [0, 1, 2, ...Array.from({ length: 10 }, (_, i) => 3 + i)].map(i => nozzle(ENG.booster[i], B.thr, B.gim, i)).filter(e => e.k > 0).slice(0, 5); for (let i = 0; i < 5; i++) { const e = on[i] || { p: [0, 0, 0], d: [0, 0, -1], r: .64, k: 0 }; row.push(...e.p, ...e.d, e.r, e.k); }
  out.push(row.map(x => +x.toFixed(4)).join(' '));
}
writeFileSync(new URL('clash.txt', import.meta.url), `${out.length} ${T0} 240\n` + out.join('\n') + '\n'); const q = k => out[k * 240]?.split(' ').slice(0, 7).join(' '); console.log([0, 1, 2, 3, 4, 5, 6, 7].map(q).join('\n'));

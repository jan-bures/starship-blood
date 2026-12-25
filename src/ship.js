// ship.js - Starship V3 upper stage. z = 0 at the skirt bottom (= booster hot-stage ring top); azimuth 0 = windward (tiled), 180 = leeward / tower side.
import { Geo, Node, V, M, D2R, TAU, rng } from './kernel.js';
import { raptorSL, raptorVac, stencil } from './engine.js';
import { SHIP, R, ZB, ZT, RT, zTan, shipR } from './shipgeo.js';
import { shipTiles, shipBlack, catchPins } from './shield.js';
import { forwardFlap, aftFlap } from './flaps.js';
import { shipDetails } from './shipdet.js';
import { shipAft, SEA, VAC } from './shipaft.js';
export { SHIP };

export function shipHull(q = 1) {
  const g = new Geo('Ship_Hull'), s = Math.round(256 * q), n = 21, dz = ZB / n, pr = [];
  for (let i = 0; i <= n; i++) { const z = i * dz; if (i) pr.push([R, z - .06], [R, z - .01]); pr.push([R + (i && i < n ? .003 : 0), z]); if (i < n) pr.push([R, z + .01], [R, z + .06]); }
  g.m('hull_ship').revolve(pr, s, { v: p => p[1] / ZB });
  const nose = []; for (let i = 0; i <= 44; i++) { const z = ZB + (zTan - ZB) * i / 44; nose.push([shipR(z), z]); } for (let i = 1; i <= 8; i++) { const a = Math.asin((zTan - ZT) / RT), t = a + (Math.PI / 2 - a) * i / 8; nose.push([i === 8 ? 0 : RT * Math.cos(t), ZT + RT * Math.sin(t)]); }
  g.m('hull_nose').revolve(nose, s, { v: p => (p[1] - ZB) / (SHIP.H - ZB) });
  return g;
}

/** six engines with their own numbers; the names SL0.. and V0.. are used by the film to swing and light them */
export function shipEngines(q = 1, names = i => i < 3 ? 'Raptor3_Ship_SL_' + (i + 1) : 'Raptor3_Ship_Vac_' + (i - 2)) {
  const e = new Node('Ship_Engines'), sl = raptorSL({ q, gimbal: true }), vac = raptorVac({ q }); sl.name = 'Raptor3_Ship_SL';
  [[138, -80, 117], [150, -120, 121], [142, 120, 118]].forEach(([num, az, sn], i) => { const n = new Node(names(i), sl, M.radial(SEA.r, SEA.a[i], SEA.z)); n.add(new Node(names(i) + '_Stencil', stencil('sl', num, az, sn))); e.add(n); }); [[31, 150], [34, 180], [37, 205]].forEach(([num, az], i) => { const n = new Node(names(i + 3), vac, M.radial(VAC.r, VAC.a[i], VAC.z)); n.add(new Node(names(i + 3) + '_Stencil', stencil('vac', num, az))); e.add(n); }); return e;
}
export function buildShip(q = 1, o = {}) {
  const n = new Node('Ship_S41'), t = shipTiles(o); n.tileCount = t.count; n.add(new Node('Ship_Hull', shipHull(q)), new Node('Ship_HeatShield', t), new Node('Ship_BlackPaint', shipBlack()), new Node('Ship_Details', shipDetails(q)), new Node('Ship_CatchPins', catchPins()), shipAft(q));
  for (const m of [1, -1]) n.add(new Node('Ship_ForwardFlap_' + (m > 0 ? 'A' : 'B'), forwardFlap(m, o)), new Node('Ship_AftFlap_' + (m > 0 ? 'A' : 'B'), aftFlap(m, o)));
  n.add(shipEngines(q)); return n;
}

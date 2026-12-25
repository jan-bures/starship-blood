// worker.js - builds one part of the scene from the same modules the Blender file is made with
import { pack3, buffers } from './mesh.js'; import { M, Node, Geo, V, rng, TAU } from '../../src/kernel.js'; import { buildBooster, boosterEngines } from '../../src/booster.js'; import { buildShip, shipEngines } from '../../src/ship.js'; import { buildPad, PAD } from '../../src/mount.js'; import { buildTower, buildChopsticks, buildQD } from '../../src/tower.js'; import { buildSite, scatterAll } from '../../src/site.js'; import { stand, boosterStand, STAND_H } from '../../src/stands.js'; import { raptorSL, raptorVac } from '../../src/engine.js';
const all = (...k) => { const n = new Node('all'); n.add(...k); return n; };
const noEngines = n => { n.kids = n.kids.filter(k => !/_Engines$/.test(k.name)); return n; };
const tuft = seed => { const g = new Geo('Tuft_' + seed), r = rng(seed); for (let i = 0; i < 46; i++) { const a = TAU * r(), d = .62 * Math.sqrt(r()), h = .12 + .62 * r() * (1.1 - d), p = [d * Math.cos(a), d * Math.sin(a), h], n = V.norm([r() - .5, r() - .5, r() * .8]), x = V.norm(V.cross(n, [r() - .5, r() - .5, .3])), y = V.cross(n, x), l = .07 + .1 * r(), w = l * .45; g.m(seed % 3 ? 'leaf' : 'leaf_dry').tint = .5 + .65 * r(); g.poly([V.mad(p, x, -l), V.mad(p, y, -w), V.mad(p, x, l), V.mad(p, y, w)]); } return g; };
const JOBS = {
  booster: q => pack3(noEngines(buildBooster(q)), ['Booster_EngineFit']), ship: q => pack3(noEngines(buildShip(q))),
  boosterEngines: q => pack3(boosterEngines(q)),
  shipEngines: q => pack3(shipEngines(q)),
  pad: () => pack3(buildPad()), tower: () => pack3(all(buildTower(), buildChopsticks(), buildQD()), ['Chopstick_Assembly', 'Chopstick_A', 'Chopstick_B', 'Hoist_Cables', 'Ship_QD_Arm']),
  site: q => { const s = new Node('Site', null, M.t(0, 0, PAD.ground)); s.add(buildSite(q)); for (let i = 0; i < 3; i++) { const g = tuft(40 + i); for (const t of scatterAll({ seed: 97 + i, count: 3600, near: 70, far: 560, pow: .7, s0: 1.0, s1: 3.0, clump: 34, th: .43 })) s.add(new Node('t', g, M.chain(M.t(t[0], t[1], t[2]), M.rz(t[4]), M.s(t[3])))); } return pack3(s); },
  stands: () => pack3(all(...[boosterStand('Booster_Stand'), stand('Ship_Stand', { legs: 4, rot: 45 })]), ['Booster_Stand', 'Ship_Stand']),
};
void STAND_H;
self.onmessage = e => { const { id, part, q } = e.data; try { const g = JOBS[part](q); self.postMessage({ id, groups: g }, buffers(g)); } catch (err) { self.postMessage({ id, error: String(err && err.stack || err) }); } };

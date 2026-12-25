// bl_look.js - small scene for surface work: the ship's engine bay above the booster's forward dome (not part of the deliverable)
import { clearScene, spawn, cam, collection, world, ROOT, grade } from './bl_lib.js'; import { Node, M } from './kernel.js'; import { buildShip } from './ship.js'; import { buildBooster } from './booster.js';
clearScene(); for (const s of [...D.scenes].slice(1)) D.scenes.remove(s); for (const c of [...D.collections]) D.collections.remove(c); for (const m of [...D.materials]) D.materials.remove(m); const c = collection('LOOK');
const pick = (n, f) => { n.kids = n.kids.filter(k => f(k.name)); return n; }; const pr = (typeof params !== 'undefined' && params) || {};
if (pr.what !== 'aft') { const s = new Node('SHIP_ROOT', null, M.t(0, 0, 72.3)); s.add(pick(buildShip(1), n => /Hull|AftBay|Engines|Details/.test(n))); await spawn(s, c); const b = new Node('BOOSTER_ROOT', null, M.t(0, 0, 0)); b.add(pick(buildBooster(1), n => /Hull|HotStage|Truss|Top|Interstage/.test(n))); await spawn(b, c); }
else { const b = new Node('BOOSTER_ROOT', null, M.t(0, 0, 0)); b.add(pick(buildBooster(1), n => /Aft|Engine|Hull/.test(n))); await spawn(b, c); }
console.log([...D.objects].filter(o => !o.parent || !o.parent.parent || !o.parent.parent.parent).map(o => o.name).join(' ')); const w = D.worlds[0] || D.worlds.new('World'); C.scene.world = w; w.use_nodes = true;

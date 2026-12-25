// bl_film.js - the scene that Cycles renders for the flight film: same parts and node names as the film renderer (flight/src/nodes.js), one root per vehicle, no cameras or lights. params.save = path
import { clearScene, spawn, collection, LOOK } from './bl_lib.js'; import { Node, M } from './kernel.js'; import { NODES } from '../flight/src/nodes.js';
LOOK.film = true; clearScene(); for (const s of [...D.scenes].slice(1)) D.scenes.remove(s); for (const c of [...D.collections]) D.collections.remove(c); for (const m of [...D.materials]) D.materials.remove(m); for (const w of [...D.worlds].slice(1)) D.worlds.remove(w);
const GRP = { booster: ['booster'], boosterEngines: ['boosterEngines'], ship: ['ship'], shipEngines: ['shipEngines'], bay: ['bay'], pad: ['pad'], tower: ['tower'], site: ['site'] };
const roots = { booster: 'BOOSTER_ROOT', boosterEngines: 'BOOSTER_ENG_ROOT', ship: 'SHIP_ROOT', shipEngines: 'SHIP_ENG_ROOT', bay: 'BAY_ROOT', pad: 'PAD_ROOT', tower: 'TOWER_ROOT', site: 'SITE_ROOT' }, made = {};
for (const k of Object.keys(GRP)) { const n = NODES[k](1); made[k] = n; const r = new Node(roots[k], null, M.id()); r.add(n); await spawn(r, collection(k)); }
for (const k of ['pad', 'tower']) { const r = new Node('TWIN_' + roots[k], null, M.id()); r.add(made[k]); await spawn(r, collection('twin')); }
C.scene.name = 'FILM'; console.log('objects', D.objects.length, 'meshes', D.meshes.length, 'materials', D.materials.length);

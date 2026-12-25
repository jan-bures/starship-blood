// bl_film.js - the scene of the flight film: the model file of web/tools/model.blood with the materials of matdefs.js, one root per vehicle, no cameras or lights. Written by bl_film.sh
import { clearScene, spawn, collection, LOOK } from './bl_lib.js'; import { Node, M } from '../flight/src/vec.js'; import { readModel } from '../flight/src/model.js'; import { MAT } from './matdefs.js';
LOOK.film = true; clearScene(); for (const s of [...D.scenes].slice(1)) D.scenes.remove(s); for (const c of [...D.collections]) D.collections.remove(c); for (const m of [...D.materials]) D.materials.remove(m); for (const w of [...D.worlds].slice(1)) D.worlds.remove(w);
const F = 'build/model.smdl', size = fs.stat(F).bytes, all = new ArrayBuffer(size), step = 1 << 25; for (let o = 0; o < size; o += step) { const n = Math.min(step, size - o); new Uint8Array(all, o, n).set(fs.read_bytes(F, { offset: o, length: n })); } const made = readModel(all);
const lost = new Set(), look = n => { for (const m of n.geo?.mats || []) if (!MAT[m]) lost.add(m); n.kids.forEach(look); }; Object.values(made).forEach(look); if (lost.size) throw new Error('no such material: ' + [...lost].join(' '));
const roots = { booster: 'BOOSTER_ROOT', boosterEngines: 'BOOSTER_ENG_ROOT', ship: 'SHIP_ROOT', shipEngines: 'SHIP_ENG_ROOT', bay: 'BAY_ROOT', pad: 'PAD_ROOT', tower: 'TOWER_ROOT', site: 'SITE_ROOT' };
for (const k of Object.keys(roots)) { const r = new Node(roots[k]); r.add(...made[k].kids); await spawn(r, collection(k)); }
for (const k of ['pad', 'tower']) { const r = new Node('TWIN_' + roots[k]); r.add(...made[k].kids); await spawn(r, collection('twin')); }
C.scene.name = 'FILM'; console.log('objects', D.objects.length, 'meshes', D.meshes.length, 'materials', D.materials.length);

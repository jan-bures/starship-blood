import { clearScene, spawn, world, cam, material, collection, ROOT } from './bl_lib.js';
import { raptorSL, raptorVac } from './engine.js';
import { Node, Geo, M } from './kernel.js';
clearScene();
const c = collection('TEST'); const a = await spawn(new Node('sl', raptorSL({ sn: 57, num: 91 }), M.t(0, 0, 0)), c), b = await spawn(new Node('vac', raptorVac({ num: 8 }), M.t(-.6, -2.4, 0)), c);
const g = new Geo('floor'); g.box(0, 0, -.05, 40, 40, .1); await spawn(new Node('floor', g), c);
world(ROOT + '/textures/hdri/kloofendal_48d_partly_cloudy_puresky_4k.hdr', 1, 120); cam('c1', [5.2, -.2, 1.9], [0, -.9, 1.7], 38); cam('c2', [2.6, -.5, 2.35], [0, .02, 2.0], 50); cam('c3', [1.6, 1.9, 2.6], [0, .1, 2.0], 45); C.scene.camera = D.objects.get('c1');
console.log(a.name, b.name, D.meshes.length);

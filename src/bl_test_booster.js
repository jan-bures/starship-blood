import { clearScene, spawn, world, cam, collection, ROOT } from './bl_lib.js'; import { buildBooster } from './booster.js'; import { Node, Geo, M } from './kernel.js';
clearScene(); const c = collection('TEST'); await spawn(buildBooster(1), c); const g = new Geo('floor'); g.box(0, 0, -8.05, 400, 400, .1); await spawn(new Node('floor', g), c);
world(ROOT + '/textures/hdri/kloofendal_48d_partly_cloudy_puresky_4k.hdr', 1, 60);
cam('aft', [21, 3, 1.2], [0, 0, 2.9], 58); cam('aftback', [-18, -7, 5], [0, 0, 4.5], 45); cam('top', [23, 11, 63], [0, 0, 67.2], 55); cam('full', [105, 45, 20], [0, 0, 34], 42); cam('under', [7, 2, -6.5], [0, 0, 1.5], 28); cam('chine', [16, -17, 14], [3, -3, 13], 45);

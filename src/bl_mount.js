// bl_mount.js - rebuilds only the launch mount in the open file (after editing mount.js)
import { meshOf } from './bl_lib.js'; import { buildPad } from './mount.js';
const o = D.objects.get('Launch_Mount'), n = buildPad().kids.find(k => k.name === 'Launch_Mount'), old = o.data, was = old.polygons.length; o.data = await meshOf(n.geo); old.user_remap(o.data); D.meshes.remove(old); C.view_layer.update(); console.log('mount faces', was, '->', o.data.polygons.length, 'users', o.data.users);

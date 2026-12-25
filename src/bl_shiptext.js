// bl_shiptext.js - rebuilds the ship's fittings and markings in the open file (after editing shipdet.js)
import { meshOf } from './bl_lib.js'; import { shipDetails } from './shipdet.js';
const names = [...bpy.data.objects].map(o => o.name).filter(n => /^Ship_Det/.test(n)); console.log(names.join(', '));
for (const n of names) { const o = bpy.data.objects.get(n), old = o.data, was = old.polygons.length; if (old.users > 1 && names.indexOf(n) > 0) continue; o.data = await meshOf(shipDetails()); old.user_remap(o.data); bpy.data.meshes.remove(old); console.log(n, 'faces', was, '->', o.data.polygons.length, 'users', o.data.users); }
bpy.context.view_layer.update();

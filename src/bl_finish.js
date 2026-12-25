// bl_finish.js - makes texture paths relative to the saved .blend and reports any path that stayed absolute
bpy.ops.file.make_paths_relative();
const files = [...bpy.data.images].map(i => i.filepath).filter(Boolean); console.log('objects', bpy.data.objects.length, 'control', bpy.data.objects.get('STARSHIP_CONTROL') ? 'yes' : 'no', 'scenes', [...bpy.data.scenes].map(s => s.name).join(', '), '| active', bpy.context.scene.name, '| images', files.length, '| absolute', files.filter(f => !f.startsWith('//')).join(', ') || 'none', '| e.g.', files.slice(0, 2).join(', '));

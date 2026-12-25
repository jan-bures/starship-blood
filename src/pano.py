# pano.py - pictures of the master's sky for the viewer (run: blender -b Starship_V3_Pad2.blend -P src/pano.py -- OUTDIR): linear panorama without the sun disc, the same in display colours, and one with the sun for its strength
import bpy, sys, math
out = sys.argv[sys.argv.index('--') + 1]; main = bpy.context.scene; s = bpy.data.scenes.new('PANO'); s.world = main.world; r = s.render; r.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 16; s.cycles.use_denoising = False; r.resolution_x, r.resolution_y = 2048, 1024
c = bpy.data.cameras.new('PANO'); o = bpy.data.objects.new('PANO', c); s.collection.objects.link(o); s.camera = o; c.type = 'PANO'
try: c.panorama_type = 'EQUIRECTANGULAR'
except Exception: c.cycles.panorama_type = 'EQUIRECTANGULAR'
o.location = (0, 0, 60); o.rotation_euler = (math.pi / 2, 0, 0); v, m = s.view_settings, main.view_settings; v.view_transform = m.view_transform; v.look = m.look; v.exposure = m.exposure
sky = next(n for n in main.world.node_tree.nodes if n.bl_idname == 'ShaderNodeTexSky')
def shot(n, f, disc):
    sky.sun_disc = disc; i = r.image_settings; i.file_format = f
    if f == 'OPEN_EXR': i.color_depth = '32'; i.exr_codec = 'NONE'
    r.filepath = out + '/' + n; bpy.ops.render.render(write_still=True, scene=s.name)
shot('sky_lin.exr', 'OPEN_EXR', False); shot('sky_disp.png', 'PNG', False); r.resolution_x, r.resolution_y = 8192, 4096; shot('sun_lin.exr', 'OPEN_EXR', True)
print('PANO', math.degrees(sky.sun_elevation), math.degrees(sky.sun_rotation))

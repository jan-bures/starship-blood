# Renders a benchmark scene (see export.py) with Blender Cycles and writes linear pictures and times.
# blender -b --factory-startup -P cycles.py -- SCENEDIR OUTDIR --runs "16 16d 64 64d ref4096" [--frames 8]
#   --time = no pictures, for clean times: the card slows down while files are written
#   N = samples per pixel, d = with OptiX denoiser, a = adaptive as in the film, ref = converged reference
import bpy, sys, os, json, math, time, numpy as np
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = A[0], A[1]; opt = lambda n, d: A[A.index('--' + n) + 1] if '--' + n in A else d; RUNS = opt('runs', '64d').split(); NF = int(opt('frames', '8')); TIME = '--time' in A; os.makedirs(OUT, exist_ok=True)
J = json.load(open(os.path.join(SRC, 'shot.json'))); S = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
t0 = time.time(); bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, 'scene.glb'), merge_vertices=False, import_shading='NORMALS'); t_load = time.time() - t0
for m in bpy.data.materials: # colour times the tint of the vertices, as glTF asks; meshes without a tint count as white
    P_ = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None; users = [o.data for o in bpy.data.objects if o.type == 'MESH' and m.name in o.data.materials]
    if not P_ or not any(d.color_attributes for d in users): continue
    N_, K_ = m.node_tree.nodes, m.node_tree.links
    if any(n.type in ('VERTEX_COLOR', 'ATTRIBUTE') for n in N_): continue
    a_ = N_.new('ShaderNodeVertexColor'); a_.layer_name = next(d for d in users if d.color_attributes).color_attributes[0].name; x_ = N_.new('ShaderNodeMix'); x_.data_type = 'RGBA'; x_.blend_type = 'MULTIPLY'; x_.inputs[0].default_value = 1; i_ = P_.inputs['Base Color']
    if i_.is_linked: K_.new(i_.links[0].from_socket, x_.inputs[6])
    else: x_.inputs[6].default_value = i_.default_value
    K_.new(a_.outputs[0], x_.inputs[7]); K_.new(x_.outputs[2], i_)
P = bpy.context.preferences.addons['cycles'].preferences; P.compute_device_type = 'OPTIX'; P.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in P.devices]
S.render.engine = 'CYCLES'; C = S.cycles; C.device = 'GPU'; C.max_bounces = int(opt('bounces', '12')); C.diffuse_bounces = C.glossy_bounces = C.transmission_bounces = C.max_bounces; C.caustics_reflective = C.caustics_refractive = True; C.blur_glossy = 0; C.sample_clamp_direct = 0; C.sample_clamp_indirect = 0; C.pixel_filter_type = 'BLACKMAN_HARRIS'; C.filter_width = 1.5; C.denoiser = 'OPTIX'; C.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
S.render.use_persistent_data = True; S.render.resolution_x, S.render.resolution_y = J['width'], J['height']; S.render.resolution_percentage = 100; S.render.use_motion_blur = False; S.view_settings.view_transform = 'Raw'; f = S.render.image_settings; f.file_format = 'OPEN_EXR'; f.color_mode = 'RGB'; f.color_depth = '16'; f.exr_codec = 'ZIP'
# --- sky, sun, camera; the scene is Y up in the file, Blender's importer turned it Z up again
z = lambda v: Vector((v[0], -v[2], v[1])); W = bpy.data.worlds.new('W'); S.world = W; W.use_nodes = True; n = W.node_tree.nodes; n.clear(); e = n.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(SRC, 'sky.hdr')); b = n.new('ShaderNodeBackground'); o = n.new('ShaderNodeOutputWorld'); W.node_tree.links.new(e.outputs[0], b.inputs[0]); W.node_tree.links.new(b.outputs[0], o.inputs[0]); W.cycles.sampling_method = 'AUTOMATIC'
s = J['sun']; m = max(s['irradiance']); l = bpy.data.lights.new('Sun', 'SUN'); l.energy = m; l.color = [c / m for c in s['irradiance']]; l.angle = s['angle']; so = bpy.data.objects.new('Sun', l); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = z(s['dir']).to_track_quat('Z', 'Y'); S.collection.objects.link(so)
c = bpy.data.cameras.new('C'); co = bpy.data.objects.new('C', c); S.collection.objects.link(co); S.camera = co; c.sensor_fit = 'VERTICAL'; c.clip_start = .02; c.clip_end = 1e6
def cam(q):
    e_, t, u = z(q['eye']), z(q['target']), z(q['up']); b_ = (e_ - t).normalized(); r = u.cross(b_).normalized(); u = b_.cross(r); co.matrix_world = Matrix(((r[0], u[0], b_[0], e_[0]), (r[1], u[1], b_[1], e_[1]), (r[2], u[2], b_[2], e_[2]), (0, 0, 0, 1))); c.angle_y = math.radians(q['fov'])
res = {'engine': 'Cycles ' + bpy.app.version_string, 'load_s': t_load, 'runs': {}}; cam(J['frames'][0]); C.samples = 1; C.use_denoising = False; C.use_adaptive_sampling = False; S.render.filepath = os.path.join(OUT, 'warm.exr'); t0 = time.time(); bpy.ops.render.render(write_still=False); res['first_s'] = time.time() - t0
for r in RUNS:
    ref = r.startswith('ref'); d, a = 'd' in r.replace('ref', ''), 'a' in r; C.samples = int(''.join(x for x in r if x.isdigit())); C.use_denoising = d; C.use_adaptive_sampling = a; C.adaptive_threshold = .02; T = []
    for k, q in enumerate((J['frames'] * 9)[:3 if ref else NF]):
        cam(q); C.seed = 7919 if ref else k; t0 = time.time(); bpy.ops.render.render(write_still=False); T.append((time.time() - t0) * 1000); TIME or bpy.data.images['Render Result'].save_render(os.path.join(OUT, '%s_%04d.exr' % (r, q['frame'])))
    res['runs'][r] = {'spp': C.samples, 'ms': T, 'median_ms': float(np.median(T[len(T) // 3:]))}; print('BENCH', r, [round(x) for x in T], flush=True); json.dump(res, open(os.path.join(OUT, 'times.json' if not opt('tag', '') else 'times_%s.json' % opt('tag', '')), 'w'), indent=1)
print('BENCH load %.1f first %.1f' % (t_load, res['first_s']), flush=True)

# Writes a shot of the film as a neutral benchmark scene that every renderer can read:
#   scene.glb   geometry (shared meshes stay shared), materials reduced to colour, roughness, metal and the painted maps of the hulls and the ground
#   sky.hdr     panorama of sky and earth, sky.pan the same for Retina (RGB9E5)
#   shot.json   camera of every frame, sun; shot.txt the same for programs without a JSON reader. Axes as in glTF: Y up, metres
# blender -b film.blend -P export.py -- SHOTDIR --from 49 --to 56 --force --dst OUTDIR
import bpy, sys, os, json, math, struct, shutil, numpy as np
CYC = os.environ['CYC']; src = open(CYC).read(); exec(compile(src[:src.index('t0 = time.time()\nfor k, i in')], 'cyc', 'exec')) # the film's own set-up of the shot, without rendering
DST = opt('dst', ''); os.makedirs(DST, exist_ok=True); S.frame_set(todo[0]); dg = bpy.context.evaluated_depsgraph_get()
Y = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
# ---- instances
inst, meshes, used = [], {}, {}
SKIP = ('SH_stencil', 'SH_water') # see-through
tinted = {m.name for m in bpy.data.materials if m.name != 'SH_terrain' and m.node_tree and any(n.type == 'VERTEX_COLOR' and n.outputs[0].is_linked for n in m.node_tree.nodes)} # colour times a tint per corner
for q in dg.object_instances:
    o = q.object
    if o.type != 'MESH' or not q.show_self or o.hide_render or o.name.startswith('Lamp'): continue
    me = o.data; key = (me.name, tuple(s.material.name if s.material else '' for s in o.material_slots)); inst.append((key, Matrix(q.matrix_world)))
    if key in meshes: continue
    me.calc_loop_triangles(); nt_ = len(me.loop_triangles); nl_ = len(me.loops)
    if not nt_: inst.pop(); continue
    tl = np.empty(nt_ * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(nt_, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    lv = np.empty(nl_, np.int32); me.loops.foreach_get('vertex_index', lv); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    cn = np.empty(nl_ * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.zeros((nl_, 2), np.float32)
    if me.uv_layers.active: u = np.empty(nl_ * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', u); uv = u.reshape(-1, 2)
    ca = me.color_attributes.get('Color'); tint = np.ones((nl_, 3), np.float32)
    if ca: q_ = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get('color', q_); q_ = q_.reshape(-1, 4)[:, :3]; tint = q_ if ca.domain == 'CORNER' else q_[lv]
    meshes[key] = (co[lv], cn, uv, tl.reshape(-1, 3), tm, key[1], tint)
    for n in key[1]: used[n] = 1
print('BENCH', len(inst), 'instances', len(meshes), 'meshes', sum(len(m[3]) for m in meshes.values()), 'triangles', sum(len(meshes[k][3]) for k, _ in inst), 'with copies', flush=True)
# ---- materials: a plane for each, its colour, roughness and metal rendered as light and averaged
names = [n for n in used if n and n not in SKIP]; side = math.ceil(math.sqrt(len(names))); PS = bpy.data.scenes.new('PROBE'); PS.render.engine = 'CYCLES'; PS.cycles.device = 'GPU'; PS.cycles.samples = 32; PS.cycles.use_denoising = False; PS.view_settings.view_transform = 'Raw'
PS.render.resolution_x = PS.render.resolution_y = side * 16; PS.render.image_settings.file_format = 'OPEN_EXR'; PS.render.image_settings.color_mode = 'RGB'; PS.render.image_settings.color_depth = '32'; PS.render.film_transparent = False
pc = bpy.data.cameras.new('P'); pc.type = 'ORTHO'; pc.ortho_scale = side * 2; po = O.new('P', pc); po.location = (side - 1, side - 1, 50); PS.collection.objects.link(po); PS.camera = po
def rewire(m, sock): # copy of a material that glows with the value of one input
    c_ = m.copy(); t = c_.node_tree; P = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); e = t.nodes.new('ShaderNodeEmission'); i = P.inputs[sock]
    if i.is_linked: t.links.new(i.links[0].from_socket, e.inputs[0])
    else: v = i.default_value; e.inputs[0].default_value = tuple(v)[:3] + (1,) if hasattr(v, '__len__') else (v, v, v, 1)
    out_ = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); t.links.new(e.outputs[0], out_.inputs[0]); return c_
def shoot(sc, name):
    p_ = os.path.join(DST, name + '.exr'); sc.render.filepath = p_; bpy.ops.render.render(write_still=True, scene=sc.name); im_ = bpy.data.images.load(p_); im_.colorspace_settings.name = 'Non-Color'; w_, h_ = im_.size; a_ = np.empty(w_ * h_ * 4, np.float32); im_.pixels.foreach_get(a_); bpy.data.images.remove(im_); os.remove(p_); return a_.reshape(h_, w_, 4)[..., :3]
planes = []
for k, n in enumerate(names):
    me = bpy.data.meshes.new('pp'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); o = O.new('pp', me); o.location = (k % side * 2, k // side * 2, 0); o.color = (0, 0, 0, TM[0]); PS.collection.objects.link(o); me.materials.append(None); me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', [1.] * 16); planes.append(o)
probe = {}
for s_ in ('Base Color', 'Roughness', 'Metallic'):
    for o, n in zip(planes, names):
        m = bpy.data.materials[n]; ok = m.node_tree and any(x.type == 'BSDF_PRINCIPLED' for x in m.node_tree.nodes); o.data.materials[0] = rewire(m, s_) if ok else None
    a_ = shoot(PS, 'probe'); probe[s_] = [a_[k // side * 16 + 2:k // side * 16 + 14, k % side * 16 + 2:k % side * 16 + 14].mean((0, 1)) for k in range(len(names))]
print('BENCH materials', len(names), flush=True)
# ---- the ground as one picture from above, 4096 pixels for 1600 m round the pad
def flat_image(m, sock, w): # picture on a flat projection behind an input
    st, seen = [m.node_tree.nodes[w].inputs[sock]], set()
    while st:
        i = st.pop()
        for l in i.links:
            n = l.from_node
            if n in seen: continue
            seen.add(n)
            if n.type == 'TEX_IMAGE' and n.projection == 'FLAT' and n.inputs[0].is_linked and n.inputs[0].links[0].from_node.type == 'TEX_COORD': return n.image
            st += list(n.inputs)
images, tex = [], {} # pictures as PNG or JPEG bytes
def add_image(img, size=8192): # Retina takes no larger pictures
    k = img.name
    if k not in tex:
        c_ = img.copy(); q = min(1, size / max(img.size)); c_.scale(round(img.size[0] * q), round(img.size[1] * q)) if q < 1 else None; p_ = os.path.join(DST, 'tmp.png'); c_.file_format = 'PNG'; c_.save(filepath=p_); images.append(open(p_, 'rb').read()); os.remove(p_); tex[k] = len(images) - 1; bpy.data.images.remove(c_)
    return tex[k]
R0 = 800. # half width of the near picture of the ground, metres
def ground(half):
    GS = bpy.data.scenes.new('GROUND'); GS.render.engine = 'CYCLES'; GS.cycles.device = 'GPU'; GS.cycles.samples = 16; GS.cycles.use_denoising = False; GS.render.resolution_x = GS.render.resolution_y = 4096; GS.view_settings.view_transform = 'Raw'; f_ = GS.render.image_settings; f_.file_format = 'OPEN_EXR'; f_.color_mode = 'RGB'; f_.color_depth = '32'
    c_ = bpy.data.cameras.new('G'); c_.type = 'ORTHO'; c_.ortho_scale = 2 * half; c_.clip_end = 9000; co_ = O.new('G', c_); GS.collection.objects.link(co_); GS.camera = co_; o = next(q for q in S.objects if q.type == 'MESH' and any(m and m.name == 'SH_terrain' for m in q.data.materials)); d = O.new('GG', o.data.copy()); GS.collection.objects.link(d); gm = rewire(bpy.data.materials['SH_terrain'], 'Base Color')
    for i, m in enumerate(d.data.materials): d.data.materials[i] = gm
    co_.location = (0, 0, 4000); a_ = shoot(GS, 'ground'); s_ = np.where(a_ <= .0031308, a_ * 12.92, 1.055 * np.clip(a_, 1e-6, 1) ** (1 / 2.4) - .055); im_ = bpy.data.images.new('ground', 4096, 4096); im_.pixels.foreach_set(np.concatenate([np.clip(s_, 0, 1), np.ones((4096, 4096, 1), np.float32)], 2).astype(np.float32).ravel()); p_ = os.path.join(DST, 'tmp.jpg'); im_.file_format = 'JPEG'; im_.save(filepath=p_, quality=92); images.append(open(p_, 'rb').read()); os.remove(p_); return len(images) - 1
terr = [k for k, M_ in inst if 'SH_terrain' in k[1]]; gi = R1 = None
if terr: R1 = float(np.abs(meshes[terr[0]][0][:, :2]).max()); gi = ground(R0), ground(R1)
mats = []; midx = {}
for k, n in enumerate(names):
    m = bpy.data.materials[n]; P = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None; c = [float(min(1, max(0, v))) for v in probe['Base Color'][k]]; j = {'name': n, 'pbrMetallicRoughness': {'baseColorFactor': c + [1], 'roughnessFactor': float(np.clip(probe['Roughness'][k][0], .04, 1)), 'metallicFactor': float(np.clip(probe['Metallic'][k][0], 0, 1))}, 'doubleSided': True}
    a_ = flat_image(m, 'Base Color', P.name) if P else None; b_ = flat_image(m, 'Roughness', P.name) if P else None
    if a_: j['pbrMetallicRoughness'] |= {'baseColorTexture': {'index': add_image(a_)}, 'baseColorFactor': [1, 1, 1, 1]}
    if b_: j['pbrMetallicRoughness'] |= {'metallicRoughnessTexture': {'index': add_image(b_)}, 'roughnessFactor': 1, 'metallicFactor': 1}
    if n == 'SH_terrain' and gi is not None: j['pbrMetallicRoughness'] |= {'baseColorTexture': {'index': gi[0]}, 'baseColorFactor': [1, 1, 1, 1]}
    midx[n] = len(mats); mats.append(j)
    if n == 'SH_terrain' and gi is not None: j = json.loads(json.dumps(j)); j['name'] = 'SH_terrain_far'; j['pbrMetallicRoughness']['baseColorTexture'] = {'index': gi[1]}; midx['SH_terrain_far'] = len(mats); mats.append(j)
print('BENCH textures', list(tex), 'ground', gi, flush=True)
# ---- lamps as small glowing balls, so that both engines see the same light
lamps = FR[todo[0]]['a']['lamps']
def ball(r):
    import bmesh; b_ = bmesh.new(); bmesh.ops.create_icosphere(b_, subdivisions=2, radius=r); v_ = np.array([v.co[:] for v in b_.verts], np.float32); f_ = np.array([[v.index for v in f.verts] for f in b_.faces], np.int32); b_.free(); return v_, f_
for k, g in enumerate(lamps):
    if g['i'] <= 0: continue
    r_ = g.get('r') or (.05 if g['i'] < 500 else .9); v_, f_ = ball(r_); L_ = g['i'] / (math.pi * r_ * r_); mx_ = max(g['c']) * L_; key = ('lamp%d' % k, ('lamp%d' % k,)); meshes[key] = (v_, v_ / r_, np.zeros((len(v_), 2), np.float32), f_, np.zeros(len(f_), np.int32), key[1], np.ones((len(v_), 3), np.float32)); inst.append((key, Matrix.Translation(O['Lamp%d' % k].matrix_world.translation)))
    midx[key[1][0]] = len(mats); mats.append({'name': key[1][0], 'pbrMetallicRoughness': {'baseColorFactor': [0, 0, 0, 1], 'roughnessFactor': 1, 'metallicFactor': 0}, 'emissiveFactor': [c_ * L_ / mx_ for c_ in g['c']], 'extensions': {'KHR_materials_emissive_strength': {'emissiveStrength': mx_}}})
print('BENCH lamps', len(lamps), [(round(g['i']), [round(x, 1) for x in g['p']]) for g in lamps[:8]], flush=True)
# ---- write
bin_, views, acc, gm_, mid = [], [], [], [], {}; off = 0
def put(a, target, ctype, typ, mm=False):
    global off
    b = a.tobytes(); b += b'\0' * (-len(b) % 4); views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(a.tobytes()), **({'target': target} if target else {})}); off += len(b); bin_.append(b); e = {'bufferView': len(views) - 1, 'componentType': ctype, 'count': len(a) if typ != 'SCALAR' else a.size, 'type': typ}
    if mm: e['min'] = a.min(0).tolist(); e['max'] = a.max(0).tolist()
    acc.append(e); return len(acc) - 1
conv = lambda a: np.ascontiguousarray(np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1), np.float32)
for key, (p, n, u, tl, tm, ms, tint) in meshes.items():
    parts_ = [(ms[min(mi, len(ms) - 1)] if ms else '', tl[tm == mi], u) for mi in np.unique(tm)]
    if 'SH_terrain' in ms:
        W0 = next(M_ for k, M_ in inst if k == key); wp = p @ np.array(W0.to_3x3(), np.float32).T + np.array(W0.translation, np.float32); near = (np.abs(wp[:, :2]).max(1) < R0)[tl].all(1); uv_ = lambda r: np.stack([wp[:, 0] / (2 * r) + .5, wp[:, 1] / (2 * r) + .5], 1).astype(np.float32); parts_ = [('SH_terrain', tl[near], uv_(R0)), ('SH_terrain_far', tl[~near], uv_(R1))]
    prims = []
    for nm, tris, u_ in parts_:
        if nm in SKIP or nm not in midx or not len(tris): continue
        c = tris.ravel(); tn = nm in tinted; rec = np.concatenate([p[c], np.round(n[c], 3), u_[c], np.round(tint[c], 3) if tn else np.ones((len(c), 3), np.float32)], 1).astype(np.float32); v = np.ascontiguousarray(rec).view(np.dtype((np.void, 44))).ravel(); _, fi, inv = np.unique(v, return_index=True, return_inverse=True); r = rec[fi]; nn = r[:, 3:6]; nn = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); idx = inv.astype(np.uint32)
        at = {'POSITION': put(conv(r[:, :3]), 34962, 5126, 'VEC3', True), 'NORMAL': put(conv(nn), 34962, 5126, 'VEC3'), 'TEXCOORD_0': put(np.ascontiguousarray(np.stack([r[:, 6], 1 - r[:, 7]], 1), np.float32), 34962, 5126, 'VEC2')}
        if tn: at['COLOR_0'] = put(np.ascontiguousarray(r[:, 8:11], np.float32), 34962, 5126, 'VEC3')
        prims.append({'attributes': at, 'indices': put(idx, 34963, 5125, 'SCALAR'), 'material': midx[nm]})
    if prims: mid[key] = len(gm_); gm_.append({'name': key[0], 'primitives': prims})
nodes = []
for key, M_ in inst:
    if key not in mid: continue
    q = Y @ M_ @ Y.inverted(); nodes.append({'mesh': mid[key], 'matrix': [q[r][c] for c in range(4) for r in range(4)]})
iv = []
for b in images: views.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(b)}); bb = b + b'\0' * (-len(b) % 4); off += len(bb); bin_.append(bb); iv.append({'bufferView': len(views) - 1, 'mimeType': 'image/png' if b[:4] == b'\x89PNG' else 'image/jpeg'})
G = {'asset': {'version': '2.0', 'generator': 'starship bench'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes)))}], 'nodes': nodes, 'meshes': gm_, 'materials': mats, 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': off}], 'extensionsUsed': ['KHR_materials_emissive_strength']}
if iv: G |= {'images': iv, 'textures': [{'source': i, 'sampler': 0} for i in range(len(iv))], 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]}
js = json.dumps(G, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
with open(os.path.join(DST, 'scene.glb'), 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + off)); f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js); f.write(struct.pack('<II', off, 0x004E4942)); [f.write(b) for b in bin_]
y = lambda v: [v[0], v[2], -v[1]]; cams = []
# The film stores two states per frame around its middle, in orbit far apart; the scene stands in the middle. The scene stays as in the first frame, the camera moves relative to it.
fixed = show['pad'] or show['tower']; A0 = None
for i in todo:
    S.frame_set(i); an = Matrix() if fixed else O['SHIP_ROOT' if show['ship'] else 'BOOSTER_ROOT'].matrix_world.copy(); A0 = A0 or an; cm = A0 @ an.inverted() @ O['FILM'].matrix_world; m = [cm[r][c] for c in range(4) for r in range(4)]; e, fw, up_ = Vector(m[12:15]), -Vector(m[8:11]).normalized(), Vector(m[4:7]).normalized(); s0 = fw.cross(Vector((0, 0, 1))).normalized(); u0 = s0.cross(fw); cams.append({'frame': i, 'eye': y(e), 'target': y(e + fw * 10), 'up': y(up_), 'roll': math.atan2(-up_.dot(s0), up_.dot(u0)), 'fov': FR[i]['a']['fov']})
su = FR[todo[0]]['sun']; J = {'shot': meta['name'], 'width': 1920, 'height': 1080, 'exposure': meta.get('exp') or FR[todo[0]].get('exp'), 'sun': {'dir': y(su['d']), 'irradiance': [su['i'] * c for c in su['c']], 'angle': .0093}, 'frames': cams}; json.dump(J, open(os.path.join(DST, 'shot.json'), 'w'), indent=1)
with open(os.path.join(DST, 'shot.txt'), 'w') as f:
    f.write('sun ' + ' '.join('%.7g' % v for v in J['sun']['dir'] + J['sun']['irradiance'] + [math.degrees(.0093 / 2)]) + '\n'); [f.write('cam %d ' % c['frame'] + ' '.join('%.8g' % v for v in c['eye'] + c['target'] + [c['roll'], c['fov']]) + '\n') for c in cams]
shutil.copy(os.path.join(D, 'env_%04d.hdr' % todo[0]), os.path.join(DST, 'sky.hdr')); im = bpy.data.images.load(os.path.join(DST, 'sky.hdr')); im.colorspace_settings.name = 'Non-Color'; w_, h_ = im.size; a = np.empty(w_ * h_ * 4, np.float32); im.pixels.foreach_get(a); a = np.roll(a.reshape(h_, w_, 4)[::-1, :, :3], w_ // 4, 1) # Retina's sky starts a quarter turn further
mx = np.maximum(a.max(2), 1e-9); ex = np.clip(np.floor(np.log2(mx)) + 1 + 15, 0, 31); sc_ = 2. ** (ex - 24); over = np.round(mx / sc_) >= 512; ex = np.where(over, ex + 1, ex); sc_ = 2. ** (ex - 24); q = np.clip(np.round(a / sc_[..., None]), 0, 511).astype(np.uint32)
with open(os.path.join(DST, 'sky.pan'), 'wb') as f: f.write(struct.pack('<II', w_, h_)); f.write((q[..., 0] | q[..., 1] << 9 | q[..., 2] << 18 | ex.astype(np.uint32) << 27).astype('<u4').tobytes())
print('BENCH done', DST, round(os.path.getsize(os.path.join(DST, 'scene.glb')) / 1e6), 'MB', len(nodes), 'nodes', len(gm_), 'meshes', 'sun', J['sun'], 'keys', [k for k in meta if k != 'frames'][:20], flush=True)

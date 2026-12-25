# Writes frames of a film shot for the renderer: SHOT.star (geometry, motion within the exposure, lights, sky) and SHOT.blood (its materials).
# CYC=…/cyc.py blender -b film.blend -P export_film.py -- SHOTDIR --from 49 --to 56 --force --dst OUT/SHOT
import bpy, sys, os, json, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import nodes, star, plants
src = open(os.environ['CYC']).read().replace('drop = [o for o in sh if not low or not seen(o.parent.matrix_world @ o.matrix_basis.translation)]', 'drop = sh'); exec(compile(src[:src.index('t0 = time.time()\nfor k, i in')], 'cyc', 'exec')) # the film's own set-up of the shot, without rendering
DST = opt('dst', ''); SKIP = ('SH_water',)
def when_(i, u): f = i + u; S.frame_set(int(math.floor(f)), subframe=f - math.floor(f)); return bpy.context.evaluated_depsgraph_get()
def bodies_of(dg): return (q for q in dg.object_instances if q.object.type == 'MESH' and q.show_self and not q.object.hide_render) # each is gone as soon as the next one comes
meshes, ix, B, used, keep = [], {}, [], {}, []
for n, q in enumerate(bodies_of(when_(todo[0], 0))):
    o = q.object; me = o.data; key = (me.name, tuple(s.material.name if s.material else '' for s in o.material_slots))
    if key not in ix:
        me.calc_loop_triangles(); nt_ = len(me.loop_triangles); nl_ = len(me.loops); ix[key] = None
        if nt_:
            tl = np.empty(nt_ * 3, np.int32); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(nt_, np.int32); me.loop_triangles.foreach_get('material_index', tm)
            ok = np.array([m not in SKIP for m in key[1]] or [True])[np.minimum(tm, max(len(key[1]) - 1, 0))]; tl = tl.reshape(-1, 3)[ok]; tm = tm[ok]
        if nt_ and len(tl):
            lv = np.empty(nl_, np.int32); me.loops.foreach_get('vertex_index', lv); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); cn = np.empty(nl_ * 3, np.float32); me.corner_normals.foreach_get('vector', cn); uv = np.zeros((nl_, 2), np.float32)
            if me.uv_layers.active: u = np.empty(nl_ * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', u); uv = u.reshape(-1, 2)
            ca = me.color_attributes.get('Color'); tint = np.ones((nl_, 3), np.float32)
            if ca: a = np.empty(len(ca.data) * 4, np.float32); ca.data.foreach_get('color', a); a = a.reshape(-1, 4)[:, :3]; tint = a if ca.domain == 'CORNER' else a[lv]
            if tint.max() > 2: print('BENCH tint', key[0], tint.max())
            r, t = star.weld(star.corners(co.reshape(-1, 3)[lv], np.round(cn.reshape(-1, 3), 3), uv, tint), tl.ravel()); ms = [m or 'none' for m in key[1]] or ['none']; [used.setdefault(m, len(used)) for m in ms]
            meshes.append((r, t, np.array([used[m] for m in ms], np.uint32)[np.minimum(tm, len(ms) - 1)])); ix[key] = len(meshes) - 1
    if ix[key] is None: continue
    keep.append(n); B.append([ix[key], key[1], q.random_id / 0xffffffff, float(o.pass_index)])
# plants of our own: they stand on the terrain and move with it
T0 = [(n, np.array(q.matrix_world), q.object) for n, q in enumerate(bodies_of(when_(todo[0], 0))) if n in set(keep) and any(s.material and s.material.name == 'SH_terrain' for s in q.object.material_slots)]; GREEN = []
if T0 and show['site'] and not opt('bare', 0):
    dg = when_(todo[0], 0); M0 = T0[0][1]; up = np.linalg.inv(M0); cams = []
    for i in todo:
        when_(i, 0); cm = np.array(O['FILM'].matrix_world); dg = when_(i, 0); Mi = next(np.array(q.matrix_world) for n, q in enumerate(bodies_of(dg)) if n == T0[0][0]); cl = np.linalg.inv(Mi) @ np.array(O['FILM'].evaluated_get(dg).matrix_world); cams.append((cl[:3, 3], -cl[:3, 2], 2 * math.atan(12 / O['FILM'].evaluated_get(dg).data.lens)))
    dg = when_(todo[0], 0)
    def ground(x, y):
        a = M0 @ np.array([x, y, 60., 1]); ok, at, _, face, ob, _ = S.ray_cast(dg, Vector(a[:3]), Vector((0, 0, -1)), distance=80)
        if not ok or not ob or not ob.material_slots: return None
        me = ob.evaluated_get(dg).data; f = me.polygons[face]; m = ob.material_slots[f.material_index].material; col = me.color_attributes.get('Color')
        if col and max(col.data[j if col.domain == 'CORNER' else me.loops[j].vertex_index].color[0] for j in f.loop_indices) > .3: return None  # nothing grows on the pad
        return float((up @ np.array([*at, 1.]))[2]) if m and m.name == 'SH_terrain' else None
    low = [q for q in cams if q[0][2] < 400]
    if low:
        GREEN = plants.places(low, ground); k0 = len(meshes); used.setdefault('RG_plant', len(used)); [meshes.append((r, t, np.full(len(t), used['RG_plant'], np.uint32))) for r, t in plants.kinds()]
        B += [[k0 + k, ('RG_plant',), (i * .618034) % 1, 0.] for i, (k, _, _) in enumerate(GREEN)]; m_ = bpy.data.materials.new('RG_plant'); m_.use_nodes = True; N_ = m_.node_tree.nodes; L_ = m_.node_tree.links; b_ = next(n for n in N_ if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Roughness'].default_value = .55; b_.inputs['Specular IOR Level'].default_value = .3
        oi, vc, mx = N_.new('ShaderNodeObjectInfo'), N_.new('ShaderNodeVertexColor'), N_.new('ShaderNodeVectorMath'); vc.layer_name = 'Color'; mx.operation = 'MULTIPLY'; L_.new(oi.outputs['Color'], mx.inputs[0]); L_.new(vc.outputs['Color'], mx.inputs[1]); L_.new(mx.outputs[0], b_.inputs['Base Color'])
    print('BENCH plants', len(GREEN), 'cameras', [np.round(q[0]).tolist() for q in cams], flush=True)
# frost that breaks off the tanks, where the film's own program has it
ICE, NI = {}, 1500; f_ = opt('ice', '') or (DST + '.ice' if os.path.exists(DST + '.ice') else '')
if f_:
    a = np.fromfile(f_, np.uint8).reshape(-1, 4 + 2 * NI * 64)
    for q in a: m = q[4:].copy().view(np.float32).reshape(2, NI, 4, 4).transpose(0, 1, 3, 2)[:, :, :3].copy(); gone = (np.abs(np.linalg.det(m[0][:, :, :3])) < 1e-12) | (np.abs(np.linalg.det(m[1][:, :, :3])) < 1e-12); m[:, gone] = np.array([[1e-4, 0, 0, 0], [0, 1e-4, 0, 0], [0, 0, 1e-4, -9e3]]); ICE[int(q[:4].view(np.uint32)[0])] = m
if ICE:
    rr = np.random.default_rng(3); used.setdefault('RG_ice', len(used)); k0 = len(meshes)
    for _ in range(4): # flat broken plates
        M_ = 6; a_ = (np.arange(M_) + rr.uniform(-.3, .3, M_)) / M_ * 2 * math.pi; q_ = rr.uniform(.28, .55, M_); ring = lambda z: np.stack([q_ * np.cos(a_), q_ * np.sin(a_), z + rr.normal(0, .008, M_)], 1); lo_, hi_ = ring(-.035), ring(.035); t_ = [[hi_[0], hi_[j], hi_[j + 1]] for j in range(1, M_ - 1)] + [[lo_[0], lo_[j + 1], lo_[j]] for j in range(1, M_ - 1)] + [x_ for j in range(M_) for x_ in ([lo_[j], lo_[(j + 1) % M_], hi_[(j + 1) % M_]], [lo_[j], hi_[(j + 1) % M_], hi_[j]])]
        t_ = np.array(t_); n_ = np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]); n_ /= np.linalg.norm(n_, axis=1)[:, None]; r_, c_ = plants.leafy(t_, np.repeat(n_[:, None], 3, 1), np.ones((len(t_), 3))); meshes.append((r_, c_, np.full(len(c_), used['RG_ice'], np.uint32)))
    B += [[k0 + i % 4, ('RG_ice',), i / NI, 0.] for i in range(NI)]; m_ = bpy.data.materials.new('RG_ice'); m_.use_nodes = True; b_ = next(n for n in m_.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = (.79, .85, .89, 1); b_.inputs['Roughness'].default_value = .5; print('BENCH ice in', len(ICE), 'frames', flush=True)
NOICE = np.tile(np.array([[1e-4, 0, 0, 0], [0, 1e-4, 0, 0], [0, 0, 1e-4, -9e3]], np.float32), (NI, 1, 1)); more = lambda i, e: [ICE[i][e] if i in ICE else NOICE] if ICE else []
GP = np.array([np.vstack([m, [0, 0, 0, 1]]) for _, m, _ in GREEN], np.float64).reshape(-1, 4, 4); GC = np.array([[*c, 1] for _, _, c in GREEN], np.float32).reshape(-1, 4)
def green(X): return np.concatenate([X, (np.vstack([X[keep.index(T0[0][0])], [0, 0, 0, 1]]) @ GP)[:, :3].astype(np.float32)]) if len(GREEN) else X
# bare ground round the pad: dried mud and sand with cracks, grains and small lumps instead of an even dark plain
def soil():
    m = bpy.data.materials.get('SH_terrain')
    if not m or m.get('soil'): return
    m['soil'] = 1; t = m.node_tree; N, K = t.nodes, t.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); last = b.inputs['Base Color'].links[0].from_node; way = next(l for l in t.links if l.to_node == last and l.to_socket.type == 'RGBA' and l.to_socket.name == 'A'); land = way.from_socket; paved = next(l for l in t.links if l.to_node == last and l.to_socket.name == 'Factor').from_socket; own = N.new('ShaderNodeTexCoord').outputs['Object']
    def put(v, i): K.new(v, i) if hasattr(v, 'links') else setattr(i, 'default_value', v)
    def mth(op, a, b=0.): n = N.new('ShaderNodeMath'); n.operation = op; put(a, n.inputs[0]); put(b, n.inputs[1]); return n.outputs[0]
    def rng(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; K.new(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    def noise(k, d, r): n = N.new('ShaderNodeTexNoise'); K.new(own, n.inputs['Vector']); n.inputs['Scale'].default_value = k; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; return n.outputs[0]
    def crack(k, wide): n = N.new('ShaderNodeTexVoronoi'); n.feature = 'DISTANCE_TO_EDGE'; K.new(own, n.inputs['Vector']); n.inputs['Scale'].default_value = k; return rng(n.outputs['Distance'], 0., wide, 0., 1.)
    xyz = N.new('ShaderNodeSeparateXYZ'); K.new(own, xyz.inputs[0]); X, Y, _ = xyz.outputs; near = mth('MULTIPLY', rng(mth('SQRT', mth('ADD', mth('MULTIPLY', X, X), mth('MULTIPLY', Y, Y))), 700, 1300, 1, 0), mth('SUBTRACT', 1., paved))
    bw = N.new('ShaderNodeRGBToBW'); K.new(land, bw.inputs[0]); L = bw.outputs[0]; bare = noise(.09, 4., .6); lumps = noise(3.1, 5., .65); fine = noise(38., 3., .7)
    mud = rng(bare, .44, .58, 0, 1); plate = crack(2.6, .07); split = mth('SUBTRACT', 1., mth('MULTIPLY', mth('SUBTRACT', 1., plate), mth('MULTIPLY', mud, .55)))
    light = mth('MULTIPLY', mth('ADD', mth('MULTIPLY', L, .55), .15), mth('MULTIPLY', split, mth('MULTIPLY', rng(lumps, .3, .7, .80, 1.18), rng(fine, .25, .75, .78, 1.22)))); hue = N.new('ShaderNodeCombineColor'); [K.new(mth('MULTIPLY', light, k), hue.inputs[i]) for i, k in enumerate((1.17, .99, .76))]
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; K.new(mth('MULTIPLY', near, rng(L, .06, .24, .85 if T0 and show['site'] and not opt('bare', 0) and min(q[0][2] for q in cams) < 12 else .25, .10)), mx.inputs[0]); K.new(land, next(q for q in mx.inputs if q.type == 'RGBA' and q.name == 'A')); K.new(hue.outputs[0], next(q for q in mx.inputs if q.type == 'RGBA' and q.name == 'B')); to = way.to_socket; K.remove(way); K.new(next(q for q in mx.outputs if q.type == 'RGBA'), to)
    high = mth('MULTIPLY', near, mth('ADD', mth('MULTIPLY', split, .5), mth('ADD', mth('MULTIPLY', lumps, .9), mth('MULTIPLY', fine, .10)))); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = .05; K.new(high, bp.inputs['Height']); q = b.inputs['Normal'].links[0].from_socket; K.new(q, bp.inputs['Normal']); K.new(bp.outputs[0], b.inputs['Normal'])
soil()
# open water: the terrain has holes there, and the sea and the lagoons that reflect the sky show through, as in the film (ground() in world.js)
def shore():
    m = bpy.data.materials.get('SH_terrain')
    if not m or m.get('shore'): return
    m['shore'] = 1; t = m.node_tree; N, K = t.nodes, t.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); src = out.inputs[0].links[0].from_socket
    def mth(op, a, b=0.):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: K.new(v, n.inputs[i])
        return n.outputs[0]
    def rng(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; K.new(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    pic = next(n for n in N if n.type == 'TEX_IMAGE' and n.image and n.image.name.startswith('mid5')); q = N.new('ShaderNodeSeparateColor'); K.new(pic.outputs[0], q.inputs[0]); R, _, B_ = q.outputs[:3]
    xyz = N.new('ShaderNodeSeparateXYZ'); K.new(N.new('ShaderNodeTexCoord').outputs['Object'], xyz.inputs[0]); X, Y, _ = xyz.outputs; va = N.new('ShaderNodeVertexColor'); va.layer_name = 'Color'; pad = N.new('ShaderNodeSeparateColor'); K.new(va.outputs['Color'], pad.inputs[0])
    wet = mth('MULTIPLY', rng(mth('SUBTRACT', B_, mth('MULTIPLY', R, .95)), 0, .03, 0, 1), rng(R, .10, .17, 1, 0)); far = rng(mth('SQRT', mth('ADD', mth('MULTIPLY', X, X), mth('MULTIPLY', Y, Y))), 300, 420, 0, 1); land = mth('LESS_THAN', pad.outputs[0], .5)
    sea = mth('LESS_THAN', mth('ADD', mth('MULTIPLY', X, .085), 655), Y); fac = mth('MULTIPLY', mth('MAXIMUM', sea, far if HIGH else mth('MULTIPLY', wet, far)), land)
    mx = N.new('ShaderNodeMixShader'); K.new(fac, mx.inputs[0]); K.new(src, mx.inputs[1]); K.new(N.new('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[2]); K.new(mx.outputs[0], out.inputs[0])
HIGH = bool(T0) and min(q[0][2] for q in cams) > 900 if show['site'] and T0 and not opt('bare', 0) else False  # from high up the wide aerial pictures are the ground
shore()
grey = {'nodes': [{'type': 'ShaderNodeOutputMaterial', 'p': {}, 'active': True, 'out': [], 'in': [{'n': 'Surface', 't': 'SHADER', 'on': True, 'v': None}]}, {'type': 'ShaderNodeBsdfPrincipled', 'p': {}, 'active': False, 'out': [['BSDF', 'SHADER']], 'in': [{'n': n, 't': t, 'on': True, 'v': v} for n, t, v in (('Base Color', 'RGBA', [.8, .8, .8, 1]), ('Metallic', 'VALUE', 0.), ('Roughness', 'VALUE', .5), ('Normal', 'VECTOR', [0., 0., 0.]), ('Specular IOR Level', 'VALUE', .5), ('Emission Color', 'RGBA', [1., 1., 1., 1.]), ('Emission Strength', 'VALUE', 0.))]}], 'links': [[1, 0, 0, 0]]}
code, at, nums, pics, holes = nodes.compile_all({n: nodes.dump(bpy.data.materials[n].node_tree) if n in bpy.data.materials and bpy.data.materials[n].node_tree else grey for n in used if n not in SKIP})
open(DST + '.blood', 'w', newline='\n').write(code); ST = star.Star(DST + '.star')
ST.scene(meshes, [(p_, int(any(holes[at[m][0]] for m in ms if m in at)), r_, i_) for p_, ms, r_, i_ in B]); ST.mats([(1, 1, 1, 1, 0, 0, 0, 0, 0, 0, *at.get(n, (0, 0))) for n in used]); ST.put('NUMS', np.array(nums or [0.], np.float32))
for name, colour, _ in pics: im = bpy.data.images[name]; ST.picture(im.packed_file.data if im.packed_file else open(bpy.path.abspath(im.filepath), 'rb').read(), colour)
KS = set(keep)
def rows(dg): return np.array([np.array(q.matrix_world)[:3] for n, q in enumerate(bodies_of(dg)) if n in KS], np.float32)
SMEAR = {'d0': 20, 'd1': 20, 'd2': 20, 'f3': 24}.get(meta['name'], 0); WAY = {'f3': 24}.get(meta['name'], 1e9)  # here the lamp of the engines is under a dome or behind the bells; the film's lamp lit the bay only because the ship flew past it, so it becomes a row of lamps along that way
FO = []; stand = lambda dg: [O['Lamp%d' % k].evaluated_get(dg).matrix_world.translation[:] for k in range(nl)]; cur = lambda dg: (np.array(O['FILM'].evaluated_get(dg).matrix_world)[:3], math.degrees(2 * math.atan(12 / O['FILM'].evaluated_get(dg).data.lens)))
for i in todo:
    dg = when_(i, -.25); X0, C0, L0 = rows(dg), cur(dg), stand(dg); dg = when_(i, .25); X1, C1, L1 = rows(dg), cur(dg), stand(dg); dg = when_(i, 0); own = np.array([q.object.color[:] for n, q in enumerate(bodies_of(dg)) if n in KS], np.float32); su = FR[i]['sun']; ls, ls2 = [], []
    dim = lambda k: min(1, 7 / max((Vector(L1[k]) - Vector(L0[k])).length, 1e-6))  # the film's lamps stood still while the ship flew past them, and their strength was chosen for that
    for k in range(nl):
        l = O['Lamp%d' % k].evaluated_get(dg); d = l.data; r_ = d.shadow_soft_size; I_ = d.energy / (4 * math.pi)
        if I_ > 0 and SMEAR: go_ = Vector(L1[k]) - Vector(L0[k]); near_ = min(1, WAY / max(go_.length, 1e-6)); [q_.append(star.lamp(Vector(p_[k]) + go_ * near_ * (.5 - (m_ + .5) / SMEAR), .4, [c_ * I_ * near_ / SMEAR / (math.pi * .16) for c_ in d.color])) for m_ in range(SMEAR) for q_, p_ in ((ls, L0), (ls2, L1))]
        elif I_ > 0: [q_.append(star.lamp(p_[k], r_, [c_ * I_ * dim(k) / (math.pi * r_ * r_) for c_ in d.color])) for q_, p_ in ((ls, L0), (ls2, L1))]
    FO.append({'no': i, 'sun': Vector(su['d']).normalized(), 'light': [su['i'] * c_ for c_ in su['c']], 'half': math.degrees(.0093 / 2), 'cam': [C0, C1], 'lamps': ls, 'lamps2': ls2, 'open': np.concatenate([green(X0)] + more(i, 0)), 'shut': np.concatenate([green(X1)] + more(i, 1)), 'own': np.concatenate([own, GC] + ([np.ones((NI, 4), np.float32)] if ICE else []))})
ST.frames(FO, len(B)); ENV_ = DST + '.env' if os.path.isdir(DST + '.env') else D; q = [star.read_hdr(os.path.join(ENV_, 'env_%04d.hdr' % i)) for i in todo]; ST.skies([np.roll(a, a.shape[1] * 3 // 4, 1) for a in q])  # the film's panoramas are half a turn off: its Cycles pictures have the glow of the sun on the wrong side; ST.close()
print('BENCH', DST, len(meshes), 'parts', len(B), 'bodies', sum(len(m[1]) for m in meshes), 'triangles', len(at), 'materials', max(f for f, _ in at.values()), 'programs', len(pics), 'pictures', nl, 'lamps', q[0].shape, flush=True)

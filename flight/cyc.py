# cyc.py - path traces the vehicles, pad and tower of a shot with Cycles, from the frame descriptions that render.mjs --describe wrote.
# blender -b film.blend -P cyc.py -- DIR/SHOT [--spp 64] [--only 1,24] [--from a --to b] [--scale 100] [--thr .02]
import bpy, json, sys, os, math, time, mathutils
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; D = A[0]
def opt(k, d): return type(d)(A[A.index('--' + k) + 1]) if '--' + k in A else d
meta = json.load(open(os.path.join(D, 'meta.json'))); FR = {int(k): v for k, v in meta['frames'].items()}; SPP = opt('spp', 64)
S = bpy.context.scene; ids = sorted(FR); lo, hi = opt('from', 1), opt('to', 10 ** 6); only = opt('only', ''); ids = [i for i in ids if lo <= i <= hi and (not only or str(i) in only.split(','))]
todo = [i for i in ids if '--force' in A or not os.path.exists(os.path.join(D, 'f_%04d.exr' % i))]
if not todo: print('CYC nothing to do'); sys.exit(0)
p = bpy.context.preferences.addons['cycles'].preferences; GPU = None
for q in ('OPTIX', 'METAL', 'CUDA'):
    try: p.compute_device_type = q; p.get_devices()
    except TypeError: continue
    if any(d.type == q for d in p.devices): GPU = q; break
for d in p.devices: d.use = d.type == GPU
print('CYC device', GPU, [d.name for d in p.devices if d.use], flush=True)
r = S.render; r.engine = 'CYCLES'; c = S.cycles; c.device = 'GPU'; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = opt('thr', .02); c.use_denoising = True; c.denoiser = 'OPTIX' if GPU == 'OPTIX' and (os.name == 'nt' or os.path.exists('/usr/share/nvidia/nvoptix.bin')) else 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
c.max_bounces = 8; c.diffuse_bounces = 4; c.glossy_bounces = 5; c.transmission_bounces = 2; c.transparent_max_bounces = 12; c.volume_bounces = 0; c.sample_clamp_indirect = 20; c.blur_glossy = .5; c.caustics_reflective = False; c.caustics_refractive = False; c.use_animated_seed = True; c.tile_size = 4096
r.film_transparent = True; r.resolution_x = meta['w']; r.resolution_y = meta['h']; r.resolution_percentage = opt('scale', 100); r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.fps = 24
try: r.motion_blur_position = 'CENTER'
except Exception: c.motion_blur_position = 'CENTER'
r.filter_size = 1.5; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5
im = r.image_settings; im.file_format = 'OPEN_EXR'; im.color_mode = 'RGBA'; im.color_depth = '16'; im.exr_codec = 'ZIP'; r.use_compositing = False; r.use_sequencer = False
S.view_settings.view_transform = 'Standard'
# ---- animation curves written straight into action channel bags
class Curves:
    def __init__(s): s.bag = {}
    def set(s, idb, path, idx, xs, ys):
        if max(ys) - min(ys) < 1e-9: return False
        k = idb.as_pointer(); b = s.bag.get(k)
        if b is None:
            act = bpy.data.actions.new('A_' + idb.name); slot = act.slots.new(id_type=idb.id_type, name=idb.name); st = act.layers.new('L').strips.new(type='KEYFRAME'); b = st.channelbag(slot, ensure=True); ad = idb.animation_data_create(); ad.action = act; ad.action_slot = slot; s.bag[k] = b
        f = b.fcurves.new(path, index=idx); f.keyframe_points.add(len(xs)); f.keyframe_points.foreach_set('co', [v for q in zip(xs, ys) for v in q]); f.keyframe_points.foreach_set('interpolation', [1] * len(xs)); f.update(); return True
CV = Curves(); XS = [x for i in todo for x in (i - .25, i + .25)]
def mat(m): return Matrix(((m[0], m[4], m[8], m[12]), (m[1], m[5], m[9], m[13]), (m[2], m[6], m[10], m[14]), (m[3], m[7], m[11], m[15])))
def animate(o, ms):
    o.rotation_mode = 'QUATERNION'; L, Q, Z = [], [], []; last = None
    for m in ms:
        if m is None: l, q, z = Vector((0, 0, -1e4)), Quaternion(), Vector((1e-4,) * 3)
        else: l, q, z = m.decompose()
        if last and q.dot(last) < 0: q.negate()
        last = q; L.append(l); Q.append(q); Z.append(z)
    o.location = L[0]; o.rotation_quaternion = Q[0]; o.scale = Z[0]
    for i in range(3): CV.set(o, 'location', i, XS, [v[i] for v in L]); CV.set(o, 'scale', i, XS, [v[i] for v in Z])
    for i in range(4): CV.set(o, 'rotation_quaternion', i, XS, [v[i] for v in Q])
SN = [s for i in todo for s in (FR[i]['a'], FR[i]['b'])]; O = bpy.data.objects
# ---- what is in the picture
F0 = FR[todo[0]]; vis = {k: any(FR[i]['vis'][k] for i in todo) for k in F0['vis']}; parts = meta['parts']; show = {'booster': vis['booster'], 'boosterEngines': vis['booster'] and 'boosterEngines' in parts, 'ship': vis['ship'], 'shipEngines': vis['ship'] and 'shipEngines' in parts, 'bay': vis['bay'], 'pad': vis['pad'], 'tower': vis['tower'], 'site': vis['site'], 'twin': vis['twin']}
for lc in S.view_layers[0].layer_collection.children: lc.exclude = not show.get(lc.name, True)
print('CYC', meta['name'], len(todo), 'frames', show, flush=True)
# ---- plants: only those that the camera can make out
if show['site']:
    cams = [(Vector(s['cam'][12:15]) - Vector(s['O']), -Vector(s['cam'][8:11]), math.radians(s['fov'])) for i in todo[::12] + todo[-1:] for s in (FR[i]['a'],)]; sh = [o for o in bpy.data.objects if o.type == 'MESH' and o.data.name.startswith('Shrub_')]; low = [c_ for c_ in cams if c_[0].z < 210]
    def seen(p): return any((p - c_[0]).length < 480 and (p - c_[0]).normalized().dot(c_[1]) > math.cos(min(1.5, c_[2] * 1.25)) for c_ in low)
    drop = [o for o in sh if not low or not seen(o.parent.matrix_world @ o.matrix_basis.translation)]; print('CYC plants', len(sh) - len(drop), 'of', len(sh), flush=True); bpy.data.batch_remove(drop)
# from the camera in the grass the pools would mirror the bare trench and the flame without the steam in front of them: at low tide they are mud
if show['site'] and meta['name'] in ('b1', 'b2', 'b3', 'b7'):
    for o in [o for o in bpy.data.objects if o.name.startswith('Tidal_Water')]: o.hide_render = True; bpy.data.objects.remove(o)
# ---- roots and moving nodes
I = Matrix(); ident = [I] * len(SN); RT = {'BOOSTER_ROOT': 'booster', 'BOOSTER_ENG_ROOT': 'booster', 'SHIP_ROOT': 'ship', 'SHIP_ENG_ROOT': 'ship', 'BAY_ROOT': 'ship'}
for n, k in RT.items():
    if any(k in s['m'] for s in SN): animate(O[n], [mat(s['m'][k]) if k in s['m'] else None for s in SN])
for n in ('PAD_ROOT', 'TOWER_ROOT', 'SITE_ROOT', 'TWIN_PAD_ROOT', 'TWIN_TOWER_ROOT'):
    t = Vector((82, 262, 0)) if n.startswith('TWIN') else Vector((0, 0, 0)); animate(O[n], [Matrix.Translation(Vector(s['O']) + t) for s in SN])
names = [n for n in dict.fromkeys(k for s in SN for k in s['m']) if n not in ('booster', 'ship')]; MV = {n for n in names if O.get(n)}; miss = [n for n in names if n not in MV]
if miss: print('CYC missing nodes', miss)
stops = set(MV) | set(RT) | {'PAD_ROOT', 'TOWER_ROOT', 'SITE_ROOT'}
for n in MV:
    o = O[n]; st = I.copy(); q = o.parent
    while q and q.name not in stops: st = q.matrix_basis @ st; q = q.parent
    inv = st.inverted(); animate(o, [inv @ mat(s['m'][n]) if s['m'].get(n) else None for s in SN])
XM = list(todo)
# seconds after liftoff of every frame / 1000, carried by the alpha of the object colour (descriptions made before 23 December do not hold the time)
T0 = {'b1': -10.6, 'b2': -3.2, 'b3': 0, 'b7': 5.2, 'b4': 9.3, 'b5': 12.1, 'b6': 14.9, 'c1': 28.4, 'c2': 69.4, 'c3': 107, 'd1': 136.9, 'd0': 139.9, 'd6': 141.4, 'd7': 141.55, 'd2': 146.9, 'd3': 157.2, 'd4': 215, 'f1': 300, 'd5': 351, 'e1': 364, 'e5': 375.175, 'e2': 378.275, 'e4': 384.8, 'e3': 389.4, 'f2': 484.4}
def when(i): return FR[i]['T'] if 'T' in FR[i] else T0[meta['name']] + (i - 1) / 24 if meta['name'] in T0 else 2000. if (FR[i]['veh']['ship'] or FR[i]['veh']['booster'] or [0])[0] < .01 else 0.
TM = [min(1, max(0, when(i) / 1000)) for i in todo]
for cn, k in (('booster', 'booster'), ('ship', 'ship'), ('bay', 'ship')): # without a value the shader takes 1 = fully frosted
    vs = [FR[i]['veh'][k] or [0, 0, 0] for i in todo]
    for o in bpy.data.collections[cn].all_objects:
        if o.type != 'MESH' or not any(m and (m.name.startswith('SH_hull') or m.name.startswith('SH_tile') or m.name == 'SH_dome_booster') for m in o.data.materials): continue
        o.color = (*vs[0], TM[0])
        for j in range(3): CV.set(o, 'color', j, XM, [v[j] for v in vs])
        CV.set(o, 'color', 3, XM, TM); o['timed'] = 1
# ---- frost: the steel stays white as long as cold propellant stands behind it and for a while after the level has passed; what is left in the tanks keeps a patch at the bottom of the LOX tank, higher on the side
# where the liquid lies, and a comb of streaks between the stringers above the common dome. Replaces the even frost value (red of the object colour) of the hull materials by a field of height, azimuth and time.
class Field: # small helpers to write formulas as nodes, and the frost of the booster and the ship as functions of place and time
    def __init__(s, nt):
        s.N, s.K = nt.nodes, nt.links; s.tc = s.N.new('ShaderNodeTexCoord').outputs['Object']; sp = s.N.new('ShaderNodeSeparateXYZ'); s.K.new(s.tc, sp.inputs[0]); s.X, s.Y, s.Z = sp.outputs
        s.R = s.M('MAXIMUM', s.M('SQRT', s.add(s.mul(s.X, s.X), s.mul(s.Y, s.Y))), .01); s.T = s.mul(s.N.new('ShaderNodeObjectInfo').outputs['Alpha'], 1000); s.az = s.M('ARCTAN2', s.Y, s.X)
    def M(s, op, *a, clamp=False):
        n = s.N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate(a):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.K.new(v, n.inputs[i])
        return n.outputs[0]
    def add(s, *a): return a[0] if len(a) == 1 else s.M('ADD', a[0], s.add(*a[1:]))
    def mul(s, *a): return a[0] if len(a) == 1 else s.M('MULTIPLY', a[0], s.mul(*a[1:]))
    def sub(s, a, b): return s.M('SUBTRACT', a, b)
    def top(s, *a): return a[0] if len(a) == 1 else s.M('MAXIMUM', a[0], s.top(*a[1:]))
    def mr(s, v, a, b, c, d, kind='SMOOTHSTEP'):
        n = s.N.new('ShaderNodeMapRange'); n.interpolation_type = kind; s.K.new(v, n.inputs[0])
        for i, x in enumerate((a, b, c, d)):
            if isinstance(x, (int, float)): n.inputs[i + 1].default_value = x
            else: s.K.new(x, n.inputs[i + 1])
        return n.outputs[0]
    def curve(s, v, pts): return s.add(*[s.mr(v, a, b, 0, q - p_, 'LINEAR') for (a, p_), (b, q) in zip(pts, pts[1:])], pts[0][1]) # straight pieces through (time, value)
    def side(s, deg): return s.M('DIVIDE', s.add(s.mul(s.X, math.cos(math.radians(deg))), s.mul(s.Y, math.sin(math.radians(deg)))), s.R) # 1 at this azimuth, -1 opposite
    def noise(s, sx, sz, det, off): # stretched along the axis, -.5 to .5
        v = s.N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; s.K.new(s.tc, v.inputs[0]); v.inputs[1].default_value = (sx, sx, sz); v.inputs[2].default_value = (off, off * 1.7, off * .6); n = s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; s.K.new(v.outputs[0], n.inputs['Vector']); return s.sub(n.outputs[0], .5)
    def comb(s, k): return s.M('COSINE', s.mul(s.az, k)) # between and on the stringers
    def ship(f): # tanks 4.96-21.80 (LOX) and 21.80-31.12 (CH4), emptied from hot staging to orbit; white and untouched before
        lvl = f.mr(f.Z, 21.79, 21.81, f.mul(f.sub(21.8, f.Z), 345 / 16.3), f.mul(f.sub(31.12, f.Z), 345 / 9.0), 'LINEAR'); dry = f.add(f.top(lvl, 0), 142 + 58, f.mul(f.noise(2.4, .10, 3, 3.1), 90), f.mul(f.noise(.38, .17, 3, 7.7), 190), f.mul(f.side(150), 16), f.mul(f.comb(96), 1.6), f.mul(f.noise(3.3, .5, 5, 2.2), 46))
        F = f.mr(f.sub(dry, f.T), -16, 14, 0, 1); band = f.mul(f.mr(f.M('ABSOLUTE', f.sub(f.Z, 21.85)), .20, .42, 1, 0), f.mr(f.T, 6, 40, 0, .85)); return f.mul(F, f.sub(1, band)), None
    def booster(f, remains=True): # 5.3-47 (LOX) and 47-69.3 (CH4), emptied until main engine cut-off
        T, Z, mul, add, mr, sub, top = f.T, f.Z, f.mul, f.add, f.mr, f.sub, f.top; f.streak, f.spot = streak, spot = f.noise(2.4, .10, 3, 3.1), f.noise(.38, .17, 3, 7.7)
        lvl = mr(Z, 46.99, 47.01, mul(sub(47, Z), 140 / 38.8), mul(sub(69.3, Z), 140 / 20.7), 'LINEAR'); dry = add(top(lvl, 0), 84, mul(streak, 42), mul(spot, 58), mul(f.side(205), 13), mul(f.comb(112), 1.2), mul(f.noise(3.3, .5, 5, 2.2), 24)); F = mr(sub(dry, T), -15, 17, 0, 1)
        if not remains: return F, None
        hi = f.curve(T, [(150, 12), (230, 10.4), (330, 7.0), (361, 3.6), (378, 3.0), (388, 2.6), (400, 2.4)]); lo = f.curve(T, [(150, 6), (230, 3.6), (361, 1.7), (388, 1.2)]); w = mr(mul(add(f.side(212), 1), .5), .60, .93, 0, 1); peak = mul(mr(f.side(128), .93, .995, 0, 1), 3.4) # one tall streak on the panel beside the cable duct
        edge = add(5.3, top(mr(w, 0, 1, lo, hi, 'LINEAR'), add(lo, peak)), mul(streak, .45), mul(spot, 1.8), mul(f.noise(2.6, 1.1, 5, 1.3), 3.2)); patch = mul(mr(sub(edge, Z), -.28, .34, 0, 1), mr(T, 120, 175, 0, 1))
        len_ = mul(add(2.5, mul(f.noise(5.2, .02, 1, 5.9), 5.0), mul(f.side(238), .9)), f.curve(T, [(150, 1.25), (361, 1), (388, .62)])); foot = sub(Z, 47.55); finger = mr(add(f.comb(112), mul(f.noise(3.1, .4, 4, 4.4), 3.)), -.8, .9, 0, 1); rim = mr(foot, .35, .95, 1, 0)
        ring = mul(top(finger, mul(rim, .8)), mr(foot, -.05, .05, 0, 1), mr(sub(len_, foot), -.30, .55, 0, 1), mr(add(f.side(238), mul(spot, .9)), -.35, .45, .10, 1), mr(T, 130, 175, 0, 1), f.curve(T, [(361, .95), (388, .62)]))
        solid = top(patch, ring); band = mul(mr(f.M('ABSOLUTE', sub(Z, 47.15)), .55, .95, 1, 0), mr(T, 6, 40, 0, .88)); return mul(top(F, solid), sub(1, band)), solid
def frost():
    for name in ('SH_hull_booster', 'SH_hull_ship', 'SH_dome_booster'):
        m = bpy.data.materials.get(name)
        if not m or m.get('frost'): continue
        red = [l.to_socket for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeSeparateColor' for l in n.outputs[0].links]
        if not red: print('CYC no frost input in', name); continue
        m['frost'] = 1; f = Field(m.node_tree); F, solid = f.ship() if name == 'SH_hull_ship' else f.booster(name == 'SH_hull_booster'); F = f.M('ADD', F, 0, clamp=True); thick = f.add(F, f.mul(solid, .42)) if solid else F # the remains are opaque: their value is also raised where the material breaks the frost up
        if name != 'SH_dome_booster': # frost grows over the soot
            for l in [l for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeSeparateColor' for l in n.outputs[1].links]: v, q = l.from_socket, l.to_socket; f.K.new(f.mul(v, f.sub(1, f.mul(F, .94))), q)
        for q in red: f.K.new(thick if q.node.bl_idname == 'ShaderNodeMath' and any(not i.is_linked and abs(i.default_value - .60) < 1e-4 for i in q.node.inputs[:2]) else F, q)
# what sits on the bottom of the LOX tank gets as cold: thermal paint, the ring of the base and the pipes around it. These parts get copies of their materials with a coat of frost.
def frost_base():
    done = {}
    for o in bpy.data.collections['booster'].all_objects:
        if o.type != 'MESH' or o.name not in ('Booster_Details', 'Booster_Aft', 'Booster_EngineFit', 'Booster_Chines'): continue
        if 'timed' not in o: o.color[3] = TM[0]; CV.set(o, 'color', 3, XM, TM)
        for i, m in enumerate(o.data.materials):
            if not m or not m.use_nodes: continue
            if m.name in done: o.data.materials[i] = done[m.name]; continue
            c_ = m.copy(); done[m.name] = c_; o.data.materials[i] = c_; f = Field(c_.node_tree); N, K, T, Z = f.N, f.K, f.T, f.Z; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); src = out.inputs[0].links[0].from_socket
            F, solid = f.booster(); n6 = f.noise(9, 1.4, 4, 2.2); paint = m.name == 'SH_blanket_black'; chine = m.name in ('SH_chine_skin', 'SH_chine_tape')
            onTank = f.mul(f.mr(Z, 4.95, 5.05, 0, 1), f.mr(Z, 11, 15, 1, 0), F, .95 if paint else .10 if chine else .66)
            low = f.mul(f.mr(f.add(Z, f.mul(f.noise(6, .1, 2, 8.3), .5)), 2.66, 2.80, 0, 1), f.mr(Z, 3.80, 3.98, 1, 0), f.mr(f.add(n6, f.mul(f.spot, .8)), -.34, -.06, .45, 1), f.curve(T, [(-10, .55), (20, .55), (60, .34), (150, .34), (230, .60), (361, .80), (380, .95)]))
            drip = f.add(4.62, f.mul(f.noise(5.5, .03, 2, 4.4), -2.2), f.mul(f.side(212), -.10)); pipes = f.mul(f.mr(f.sub(Z, drip), -.12, .16, .16, 1), f.mr(Z, 3.8, 3.98, 0, 1), f.mr(Z, 4.95, 5.05, 1, 0), f.curve(T, [(-10, .60), (20, .60), (60, .42), (150, .42), (230, .60), (380, .82)]))
            base = f.mul(f.top(low, pipes), f.mr(f.R, 4.22, 4.36, 0, 1), 0 if chine else 1); fac = f.mul(f.top(onTank, base), f.mr(n6, -.32, -.02, .72, 1), 1)
            b = N.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (.86, .885, .91, 1) if not paint else (.62, .64, .665, 1); b.inputs['Roughness'].default_value = .82; bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .006; bp.inputs['Strength'].default_value = 1; K.new(n6, bp.inputs['Height']); K.new(bp.outputs[0], b.inputs['Normal'])
            mx = N.new('ShaderNodeMixShader'); K.new(fac, mx.inputs[0]); K.new(src, mx.inputs[1]); K.new(b.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], out.inputs[0])
if not all(t > .9 for t in TM):
    frost()
    if vis['booster']: frost_base()
# ---- hot staging leaves the forward dome of the booster tinted: brown and violet under the six engines, bronze further out, bluish at the rim (follows the soot value)
def tint(name, much):
    m = bpy.data.materials.get('SH_' + name)
    if not m or m.get('tinted'): return
    m['tinted'] = 1; nt = m.node_tree; N = nt.nodes; L = nt.links.new; P = next(n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled'); old = P.inputs['Base Color']; old = old.links[0].from_socket if old.is_linked else tuple(old.default_value); hull = name == 'hull_booster'
    def math_(op, *a):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate(a):
            if hasattr(v, 'node'): L(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def rng(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord').outputs['Object']; xyz = N.new('ShaderNodeSeparateXYZ'); L(tc, xyz.inputs[0]); X, Y, Z = xyz.outputs
    def noise(sc, det): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; L(tc, n.inputs['Vector']); return n.outputs[0]
    def dist(x, y): dx, dy = math_('SUBTRACT', X, x), math_('SUBTRACT', Y, y); return math_('SQRT', math_('ADD', math_('MULTIPLY', dx, dx), math_('MULTIPLY', dy, dy)))
    oi = N.new('ShaderNodeObjectInfo'); sc = N.new('ShaderNodeSeparateColor'); L(oi.outputs['Color'], sc.inputs[0]); hot = rng(sc.outputs[1], .30, .60, 0, 1)
    def mix(fac, a, b, how='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = how; L(fac, n.inputs[0])
        for s, v in ((n.inputs[6], a), (n.inputs[7], b)):
            if hasattr(v, 'node'): L(v, s)
            else: s.default_value = v if len(v) == 4 else (*v, 1)
        return n.outputs[2]
    if hull: # below the dome: bronze where the jets washed over it, and smoke in broad streaks that begin at the feet of the struts
        cv = N.new('ShaderNodeCombineXYZ'); L(math_('MULTIPLY', X, 1.25), cv.inputs[0]); L(math_('MULTIPLY', Y, 1.25), cv.inputs[1]); L(math_('MULTIPLY', Z, .075), cv.inputs[2]); q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 1; q.inputs['Detail'].default_value = 3; L(cv.outputs[0], q.inputs['Vector'])
        a = mix(math_('MULTIPLY', math_('MULTIPLY', hot, rng(Z, 57, 68, 0, 1)), rng(noise(.5, 3), .36, .62, .15, .85)), old, (.96, .85, .70), 'MULTIPLY')
        b = mix(math_('MULTIPLY', math_('MULTIPLY', hot, rng(Z, 50, 67.5, 0, 1)), rng(q.outputs[0], .47, .66, 0, .84)), a, (.105, .098, .092)); L(b, P.inputs['Base Color']); return
    w = math_('MULTIPLY', math_('SUBTRACT', noise(1.6, 4), .5), .9); r = math_('ADD', dist(0, 0), w); lobe = None
    for rad, az, size in [(2.75, 60, 1.35), (2.75, 180, 1.35), (2.75, 300, 1.35), (1.25, 0, 1.15), (1.25, 120, 1.15), (1.25, 240, 1.15)]:
        d = math_('DIVIDE', math_('ADD', dist(rad * math.cos(math.radians(az)), rad * math.sin(math.radians(az))), math_('MULTIPLY', w, .35)), size); lobe = d if lobe is None else math_('MINIMUM', lobe, d)
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .0; e[0].color = (.36, .235, .165, 1); e[1].position = 1; e[1].color = (.78, .72, .61, 1)
    for q, c in ((.22, (.40, .25, .16)), (.40, (.27, .175, .13)), (.53, (.225, .19, .195)), (.65, (.40, .235, .135)), (.77, (.62, .42, .235)), (.89, (.64, .52, .38))): k = e.new(q); k.color = (*c, 1)
    L(math_('DIVIDE', r, 4.5), cr.inputs[0]); lb = N.new('ShaderNodeValToRGB'); f = lb.color_ramp.elements; f[0].position = 0; f[0].color = (.62, .56, .60, 1); f[1].position = 1; f[1].color = (1, 1, 1, 1)
    for q, c in ((.70, (.74, .66, .68)), (.86, (.50, .43, .45)), (.95, (1.25, 1.16, 1.02))): k = f.new(q); k.color = (*c, 1)
    L(math_('MULTIPLY', lobe, .9), lb.inputs[0]); mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L(cr.outputs[0], mu.inputs[6]); L(lb.outputs[0], mu.inputs[7])
    # brown runs down the slope, blue where the steel got hottest
    d_ = N.new('ShaderNodeVectorMath'); d_.operation = 'NORMALIZE'; fl = N.new('ShaderNodeCombineXYZ'); L(X, fl.inputs[0]); L(Y, fl.inputs[1]); L(fl.outputs[0], d_.inputs[0]); q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 6; q.inputs['Detail'].default_value = 3; L(d_.outputs[0], q.inputs['Vector'])
    col = mix(rng(q.outputs[0], .50, .66, 0, .62), mu.outputs[2], (.62, .47, .36), 'MULTIPLY'); col = mix(math_('MULTIPLY', rng(noise(.9, 3), .50, .64, 0, .85), rng(r, 1.4, 2.0, 0, 1)), col, (.55, .74, 1.12), 'MULTIPLY')
    fac = math_('MULTIPLY', math_('MULTIPLY', hot, much), rng(noise(7, 3), .2, .62, .72, 1))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(fac, mx.inputs[0]); L(col, mx.inputs[7])
    if hasattr(old, 'node'): L(old, mx.inputs[6])
    else: mx.inputs[6].default_value = old
    L(mx.outputs[2], P.inputs['Base Color'])
    # the heat took the shine: dull all over, most in the bare band over the rim
    rg = P.inputs['Roughness']; q = N.new('ShaderNodeMath'); q.operation = 'ADD'
    if rg.is_linked: L(rg.links[0].from_socket, q.inputs[0])
    else: q.inputs[0].default_value = rg.default_value
    L(math_('MULTIPLY', hot, rng(dist(0, 0), 3.9, 4.25, .05, .24)), q.inputs[1]); L(q.outputs[0], rg)
for name, much in (('dome_booster', .92), ('dome_over', 1.), ('dome_plate', .95), ('dome_weld', .7), ('hull_booster', 1.)): tint(name, much)
# ---- the engines come back sooty: inside of the bells almost black during the landing
def sooty(name, tone, metal=.25):
    m = bpy.data.materials.get('SH_' + name); P = m and m.node_tree and next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if not P: return
    q = P.inputs['Base Color']; n = m.node_tree.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1.; n.inputs[7].default_value = (*tone, 1); src = q.links[0].from_socket if q.is_linked else None; n.inputs[6].default_value = q.default_value
    if src: m.node_tree.links.new(src, n.inputs[6])
    m.node_tree.links.new(n.outputs[2], q); P.inputs['Metallic'].default_value = .25 if metal is not None else P.inputs['Metallic'].default_value
if meta['name'][0] == 'e': sooty('nozzle_in', (.17, .15, .15))
def grimy(name): # wall within reach of the camera: dark blotches, runs along the rings, fine rolling lines; further off it is only a little dull, as its picture in the flap shows
    m = bpy.data.materials.get('SH_' + name)
    if not m or not m.use_nodes: return
    nt = m.node_tree; N = nt.nodes; L = nt.links.new; P = next((n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if not P: return
    def M(op, a, b):
        n = N.new('ShaderNodeMath'); n.operation = op
        for v, i in ((a, n.inputs[0]), (b, n.inputs[1])): L(v, i) if hasattr(v, 'node') else setattr(i, 'default_value', v)
        return n.outputs[0]
    def R(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord').outputs['Object']; sp = N.new('ShaderNodeSeparateXYZ'); L(tc, sp.inputs[0]); d = [M('SUBTRACT', sp.outputs[i], c) for i, c in enumerate((-2.604, -3.798, 4.41))]
    far = R(M('SQRT', M('ADD', M('ADD', M('MULTIPLY', d[0], d[0]), M('MULTIPLY', d[1], d[1])), M('MULTIPLY', d[2], d[2])), 0), .55, 1.2, 0, 1)
    def noise(sx, sz, det, off): v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; L(tc, v.inputs[0]); v.inputs[1].default_value = (sx, sx, sz); v.inputs[2].default_value = (off, off * 1.7, off * .6); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; L(v.outputs[0], n.inputs['Vector']); return n.outputs[0]
    spots, runs, fine = R(noise(9., 7., 5, 2.), .36, .66, 0, 1), R(noise(26., 2.2, 4, 5.), .38, .66, 0, 1), R(noise(70., 70., 3, 8.), .42, .62, 0, 1)
    k = M('ADD', M('ADD', M('ADD', .045, M('MULTIPLY', spots, .055)), M('MULTIPLY', runs, .035)), M('MULTIPLY', fine, .025)); k = M('MULTIPLY', k, R(sp.outputs[2], 3.905, 3.915, 2.9, .8)); k = M('ADD', M('MULTIPLY', k, M('SUBTRACT', 1, far)), M('MULTIPLY', far, .16 if 'smooth' in name else .50))
    # rows of spot welds up and down the wall
    def frac(v, w): return M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', v, w), 0), .5), 0)
    u, v = M('MULTIPLY', frac(M('MULTIPLY', M('ARCTAN2', sp.outputs[1], sp.outputs[0]), 4.5), .118), .118), M('MULTIPLY', frac(sp.outputs[2], .040), .040)
    k = M('MULTIPLY', k, R(M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v)), 0), .0045, .0075, .35, 1.))
    cc = N.new('ShaderNodeCombineColor'); [L(M('MULTIPLY', k, c), cc.inputs[i]) for i, c in enumerate((1.02, .98, .95))]
    q = P.inputs['Base Color']; n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1.; n.inputs[6].default_value = q.default_value
    if q.is_linked: L(q.links[0].from_socket, n.inputs[6])
    L(cc.outputs[0], n.inputs[7]); L(n.outputs[2], q)
    q = P.inputs['Roughness']; L(M('ADD', q.links[0].from_socket if q.is_linked else q.default_value, M('MULTIPLY', spots, .10)), q)
    P.inputs['Metallic'].default_value *= .42; P.inputs['Specular IOR Level'].default_value = .12
def hollow(name):
    m = bpy.data.materials.get('SH_' + name); P = m and m.node_tree and next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if P: P.inputs['Roughness'].default_value = 1.; P.inputs['Specular IOR Level'].default_value = 0.
if meta['name'] == 'i4': hollow('dark_hole')
if meta['name'] == 'i4': # the lens is set for the dark flap: the hull right in front of it is grimy and stays dark in the broadcast too
    for k in [m.name[3:] for m in bpy.data.materials if m.name[3:].split('_')[0] in ('hull', 'steel', 'chine', 'skirt', 'aft', 'white', 'fin', 'default') and m.name != 'SH_steel_sheet']: grimy(k)
# ---- wear: nothing out there is new. Dust lies on what faces up, water draws streaks of rust and soot down the walls, steel is blotched by heat and weather, thin hulls are not quite straight
# grain per metre, its depth, scratches, dust, rubbed edges
KIT = {'mould': (430., .00036, .13, .17, .42), 'box': (900., .00012, .60, .30, .75), 'film': (260., .0009, .22, .22, .20), 'hose': (1300., .00030, .10, .50, .25), 'paint': (700., .00016, .35, .30, .5)}
def wear(name, kind, much=1.):
    m = bpy.data.materials.get('SH_' + name)
    if not m or not m.use_nodes or m.get('worn'): return
    P = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if not P: return
    m['worn'] = 1; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    def soc(v, i): L(v, i) if hasattr(v, 'node') else setattr(i, 'default_value', v)
    def M(op, *a):
        n = N.new('ShaderNodeMath'); n.operation = op; [soc(v, n.inputs[i]) for i, v in enumerate(a)]; return n.outputs[0]
    def R(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; soc(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    def mix(k, a, b, how='MIX'):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = how; soc(k, n.inputs[0]); [soc(v if hasattr(v, 'node') or len(v) == 4 else (*v, 1), n.inputs[i]) for v, i in ((a, 6), (b, 7))]; return n.outputs[2]
    was = lambda k: P.inputs[k].links[0].from_socket if P.inputs[k].is_linked else (tuple(P.inputs[k].default_value) if hasattr(P.inputs[k].default_value, '__len__') else P.inputs[k].default_value)
    tc = N.new('ShaderNodeTexCoord'); p = tc.outputs['Object']; nz = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'], nz.inputs[0]); up = R(nz.outputs[2], .30, .92, 0, 1); side = M('SUBTRACT', 1., R(M('ABSOLUTE', nz.outputs[2]), .35, .8, 0, 1))
    def noise(sx, sz, det=3, off=0.):
        v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; L(p, v.inputs[0]); v.inputs[1].default_value = (sx, sx, sz); v.inputs[2].default_value = (off, off * 1.7, off * .6); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; L(v.outputs[0], n.inputs['Vector']); return n.outputs[0]
    col, rough = was('Base Color'), was('Roughness'); blot, run = noise(.42, .42, 4, 3.), noise(2.6, .16, 3, 7.)
    if kind == 'black':
        col = mix(M('MULTIPLY', R(blot, .40, .66, .10, .75), much), col, (.046, .045, .044))
        col = mix(M('MULTIPLY', M('MULTIPLY', R(run, .50, .70, 0, .62), side), much), col, (.088, .066, .048))
        col = mix(M('MULTIPLY', R(noise(9., 9., 3, 1.), .61, .72, 0, .75), much), col, (.11, .052, .026))
        dust = M('MULTIPLY', M('MULTIPLY', up, R(noise(1.3, 1.3, 4, 5.), .34, .64, .22, .88)), much); col = mix(dust, col, (.175, .155, .125)); rough = M('ADD', M('MULTIPLY', rough, .75), M('ADD', R(blot, .35, .65, .06, .26), M('MULTIPLY', dust, .25)))
    elif kind == 'steel':
        col = mix(M('MULTIPLY', R(blot, .40, .66, 0, .75), much), col, (.64, .59, .53), 'MULTIPLY')
        col = mix(M('MULTIPLY', M('MULTIPLY', R(run, .52, .70, 0, .75), side), much), col, (.42, .36, .30), 'MULTIPLY')
        col = mix(M('MULTIPLY', R(noise(5.5, 5.5, 4, 2.), .56, .70, 0, .55), much), col, (.55, .40, .29), 'MULTIPLY')
        col = mix(M('MULTIPLY', M('MULTIPLY', up, R(noise(1.6, 1.6, 4, 5.), .42, .66, 0, .5)), much), col, (.30, .27, .22)); rough = M('ADD', rough, M('MULTIPLY', R(noise(2.1, 2.1, 4, 9.), .38, .66, -.03, .20), much))
    elif kind == 'pale':
        col = mix(M('MULTIPLY', R(blot, .38, .66, 0, .70), much), col, (.70, .67, .62), 'MULTIPLY')
        col = mix(M('MULTIPLY', M('MULTIPLY', R(run, .48, .68, 0, .85), side), much), col, (.46, .41, .35), 'MULTIPLY')
        col = mix(M('MULTIPLY', M('MULTIPLY', R(noise(1.1, .07, 2, 4.), .60, .72, 0, .7), side), much), col, (.52, .34, .22), 'MULTIPLY')
        col = mix(M('MULTIPLY', up, .5 * much), col, (.36, .32, .26))
    elif kind == 'hull': # shallow dents between the stringers and a long wave: the mirror picture in the steel breaks up
        run = noise(1.9, .055, 4, 7.); col = mix(M('MULTIPLY', R(run, .52, .72, 0, .55), much), col, (.60, .58, .55), 'MULTIPLY'); col = mix(M('MULTIPLY', R(noise(.33, .33, 5, 3.), .46, .68, 0, .45), much), col, (.78, .765, .74), 'MULTIPLY')
        rough = M('ADD', rough, M('MULTIPLY', R(noise(.8, .22, 5, 9.), .36, .68, -.02, .17), much))
        b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .011 * much; b.inputs['Strength'].default_value = 1.; L(M('ADD', noise(.62, .95, 1, 2.), M('MULTIPLY', noise(1.7, 2.3, 1, 6.), .30)), b.inputs['Height'])
        if P.inputs['Normal'].is_linked: L(P.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
        L(b.outputs[0], P.inputs['Normal'])
    elif kind in KIT: # parts of a satellite seen from arm's length: grain of the finish, wipe marks, scratches, dust, rubbed edges
        g, amp, scr, dst, edge = KIT[kind]
        tone = noise(16., 16., 5, 3.); grit = noise(g, g, 2, 1.); smear = noise(34., 5., 4, 6.)
        col = mix(R(tone, .34, .66, 0, .62), col, (.50, .50, .52), 'MULTIPLY'); col = mix(R(tone, .56, .74, 0, .55), col, (1.9, 1.85, 1.75), 'MULTIPLY'); col = mix(R(grit, .42, .66, 0, .5), col, (1.55, 1.52, 1.48), 'MULTIPLY')
        line = M('MAXIMUM', R(noise(9., 620., 2, 4.), .665, .70, 0, 1), R(noise(700., 11., 2, 8.), .675, .71, 0, 1)); line = M('MULTIPLY', line, R(noise(7., 7., 2, 14.), .46, .62, 0, 1)); col = mix(M('MULTIPLY', line, scr), col, (.34, .335, .325))
        spots = M('MULTIPLY', R(noise(210., 210., 1, 11.), .705, .735, 0, 1), R(tone, .40, .60, .2, 1)); col = mix(M('MULTIPLY', M('MAXIMUM', spots, M('MULTIPLY', R(noise(5., 5., 5, 17.), .46, .72, 0, .45), M('ADD', .35, M('MULTIPLY', up, .65)))), dst), col, (.42, .40, .365))
        bv = N.new('ShaderNodeBevel'); bv.inputs['Radius'].default_value = .0022; dt = N.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L(bv.outputs[0], dt.inputs[0]); L(N.new('ShaderNodeNewGeometry').outputs['Normal'], dt.inputs[1])
        rim = M('MULTIPLY', R(dt.outputs['Value'], .80, .985, 1, 0), R(noise(60., 60., 3, 21.), .40, .58, .1, 1)); col = mix(M('MULTIPLY', rim, edge), col, (.46, .45, .43))
        rough = M('ADD', M('ADD', rough, R(smear, .36, .66, -.11, .13)), M('ADD', R(grit, .35, .65, -.05, .06), M('MULTIPLY', line, -.08)))
        b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = amp; b.inputs['Strength'].default_value = 1.; L(M('ADD', grit, M('MULTIPLY', noise(g * .22, g * .22, 2, 5.), 1.6)), b.inputs['Height'])
        if P.inputs['Normal'].is_linked: L(P.inputs['Normal'].links[0].from_socket, b.inputs['Normal'])
        L(b.outputs[0], P.inputs['Normal'])
    soc(col, P.inputs['Base Color']) if hasattr(col, 'node') else None
    if hasattr(rough, 'node'): L(rough, P.inputs['Roughness'])
for names, kind, much in (('arm_black truss_black stair_black stand_black hose_black clamp_dark tower_dark aft_black', 'black', 1.), ('arm_grey', 'black', .6),
    ('gse_steel steel_cast steel_bright fin_steel fin_pad column_steel deck_steel leg_steel leg_flange mount_panel throat_steel bucket_steel cable grating stair_grey', 'steel', 1.), ('steel_strut ring_mach', 'steel', .28), ('steel_panel steel_tube steel_smooth chine_skin', 'steel', .7),
    ('tower_steel gusset_white crown_beam crown_panel clad_panel white_panel white_paint pipe_white tank_white hood_white hood_edge hood_tan hood_grey rail_pale deck_pale trim_pale door_pale concrete_wall concrete_floor podium roof_grey build_grey walk_tan leg_panel', 'pale', 1.), ('hull_booster', 'hull', 1.), ('hull_ship hull_nose', 'hull', .6), ('sat_black', 'mould', 1.), ('sat_dark sat_frame sat_deck sat_line', 'box', 1.), ('sat_wrap', 'film', 1.), ('cable_white', 'hose', 1.), ('sat_blue', 'paint', 1.)):
    for q in names.split(): wear(q, 'hose' if q == 'hose_black' and meta['name'][0] == 'g' else kind, much)
for o in O:
    if o.type == 'MESH': o.cycles.use_deform_motion = False
# ---- camera
cd = bpy.data.cameras.new('FILM'); co = O.new('FILM', cd); S.collection.objects.link(co); S.camera = co; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; fl = [12 / math.tan(math.radians(s['fov']) / 2) for s in SN]; cd.lens = fl[0]; CV.set(cd, 'lens', 0, XS, fl); cd.clip_start = min(s['near'] for s in SN); cd.clip_end = max(max(s['far'] for s in SN), 20000); animate(co, [mat(s['cam']) for s in SN])
# ---- leeward skin of the flaps: the ribbed sheets of the model with a less matte finish, so that they mirror the sunlit hull and the sky as in the pictures of Flight 15
def flap_skin():
    src = bpy.data.materials.get('SH_steel_sheet')
    if not src: return
    m2 = src.copy(); m2.name = 'SX_flap_sheet'; nt = m2.node_tree; N, K = nt.nodes, nt.links; P = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    def put(v, i): K.new(v, i) if hasattr(v, 'node') else setattr(i, 'default_value', v)
    def M(op, a, b): n = N.new('ShaderNodeMath'); n.operation = op; put(a, n.inputs[0]); put(b, n.inputs[1]); return n.outputs[0]
    def R(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; K.new(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    def mix(k, a, b, how='MULTIPLY'): n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = how; put(k, n.inputs[0]); put(a if hasattr(a, 'node') else (*a, 1), n.inputs[6]); put(b if hasattr(b, 'node') else (*b, 1), n.inputs[7]); return n.outputs[2]
    near = meta['name'] == 'i4' # seen from arm's length: the film of dust on the sheet has a tone of its own
    tc = N.new('ShaderNodeTexCoord').outputs['Object']
    def noise(sx, sz, det=3, off=0.):
        v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY_ADD'; K.new(tc, v.inputs[0]); v.inputs[1].default_value = (sx, sx, sz); v.inputs[2].default_value = (off, off * 1.7, off * .6); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = det; K.new(v.outputs[0], n.inputs['Vector']); return n.outputs[0]
    # cold-rolled sheet after a flight: dark satin that still shows the horizon but no sharp picture, a film of grime in patches, runs of it across the span, fine rolling lines
    film, runs, fine, rub = noise(.9, .8, 4, 3.), noise(3.4, .22, 3, 8.), noise(5., 210., 2, 5.), noise(14., 14., 4, 6.)
    dirt = M('ADD', R(film, .50, .72, 0, .55), M('MULTIPLY', R(runs, .54, .74, 0, .5), R(film, .3, .6, .2, 1.)))
    put(M('ADD', M('ADD', .125 if near else .170, M('MULTIPLY', dirt, .085 if near else .07)), M('ADD', R(fine, .35, .7, -.02, .035), R(rub, .56, .74, 0, .025))), P.inputs['Roughness'])
    speck = R(noise(46., 46., 3, 9.), .60, .72, 0, .5)
    # oxide film left by the entry (blue of the object colour): every column of the quilt lay against its ribs and was cooled there, so each one runs through the colours by itself, further round the more it lies outside
    oc = N.new('ShaderNodeSeparateColor'); K.new(N.new('ShaderNodeObjectInfo').outputs['Color'], oc.inputs[0]); H = oc.outputs[2]; sp = N.new('ShaderNodeSeparateXYZ'); K.new(tc, sp.inputs[0]); X, Y, Z = sp.outputs
    far = M('SUBTRACT', M('SQRT', M('ADD', M('MULTIPLY', X, X), M('MULTIPLY', Y, Y)), 0), 4.6); out_ = R(far, .2, 3.6, 0, 1); row = M('FLOOR', M('DIVIDE', Z, .645), 0); wob = noise(.8, .55, 2, 21.)
    pil = M('MULTIPLY', M('COSINE', M('ADD', M('MULTIPLY', far, 2 * math.pi / .55), M('MULTIPLY', M('SINE', M('MULTIPLY', row, 2.4), 0), .7)), 0), M('ADD', .10, M('MULTIPLY', out_, .30)))
    T = M('MULTIPLY', M('ADD', M('ADD', M('ADD', .80, M('MULTIPLY', out_, 1.05)), pil), M('ADD', M('MULTIPLY', M('SUBTRACT', wob, .5), 1.9), M('MULTIPLY', M('SUBTRACT', noise(3.2, .5, 2, 31.), .5), .2))), R(H, 0, .6, 0, 1))
    cc = N.new('ShaderNodeCombineColor')
    for i, (l, a) in enumerate(((620, .09), (545, .09), (455, .10)) if near else ((620, .45), (545, .45), (455, .48))): K.new(M('SUBTRACT', 1.05 if near else 1.25, M('MULTIPLY', M('SUBTRACT', .5, M('MULTIPLY', M('COSINE', M('MULTIPLY', T, 2 * math.pi * 455 / l), 0), .5)), a)), cc.inputs[i])
    put(mix(1. if near else R(H, 0, .9, 0, 1), mix(speck, mix(dirt, mix(R(noise(.5, .45, 2, 12.), .4, .65, 0, .7), *(((.52, .505, .49), (.70, .68, .66)) if near else ((.37, .305, .245), (.94, .79, .63)))), (.84, .80, .76)), (.80, .78, .76)), mix(R(Z, 4.4 if near else 3.4, 1.4 if near else .6, 0, 1), cc.outputs[0], (.90, .80, .72) if near else (.74, .56, .43))), P.inputs['Base Color']); put(.86 if near else .985, P.inputs['Metallic'])
    # rows of spot welds that hold the sheet on the ribs, five or six over every bulge
    def frac(v, w): return M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', v, w), 0), .5), 0), w)
    u, v = frac(far, .0603), frac(Z, .030); q = P.inputs['Base Color']; q0 = q.links[0].from_socket; n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = 'MULTIPLY'; n.inputs[0].default_value = 1.; K.new(q0, n.inputs[6]); cw = N.new('ShaderNodeCombineColor'); w = R(M('SQRT', M('ADD', M('MULTIPLY', u, u), M('MULTIPLY', v, v)), 0), .0022, .0042, .45, 1.); [K.new(w, cw.inputs[i]) for i in range(3)]; K.new(cw.outputs[0], n.inputs[7]); K.new(n.outputs[2], q)
    # sheet between the ribs is not flat: long soft dents, which bend the picture in it
    b = N.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0032; b.inputs['Strength'].default_value = 1.; put(M('ADD', noise(1.25, 1.5, 0, 2.), M('MULTIPLY', noise(3.1, 3.6, 0, 6.), .14)), b.inputs['Height']); K.new(b.outputs[0], P.inputs['Normal'])
    for k in ('Ship_AftFlap_A', 'Ship_AftFlap_B', 'Ship_ForwardFlap_A', 'Ship_ForwardFlap_B'):
        o = O.get(k)
        if o and o.type == 'MESH':
            if 'timed' not in o:
                vs = [FR[i]['veh']['ship'] or [0, 0, 0] for i in todo]; o.color = (*vs[0], TM[0]); o['timed'] = 1
                for j in range(3): CV.set(o, 'color', j, XM, [v[j] for v in vs])
                CV.set(o, 'color', 3, XM, TM)
            for i, m in enumerate(o.data.materials):
                if m == src: o.data.materials[i] = m2
def flap_free(): # the braces between hull and aft flaps are there on the ground only: no view of a flight shows them
    import bmesh
    for k, s in (('Ship_AftFlap_A_Fixed', 1), ('Ship_AftFlap_B_Fixed', -1)):
        o = O.get(k)
        if not o or o.type != 'MESH': continue
        own = {i for i, m in enumerate(o.data.materials) if m and any(q in m.name for q in ('eng_dark', 'steel_cast', 'steel_bright', 'black_paint', 'steel_panel'))}
        b = bmesh.new(); b.from_mesh(o.data); off = lambda v: v.co.y * s - 4.5 < .525 and v.co.x < -.03 and any(abs(v.co.z - z) < .26 for z in (.66, 4.01, 8.13, 11.10))
        gone = [f for f in b.faces if f.material_index in own and all(off(v) for v in f.verts)]; print('braces', k, len(gone)); bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(o.data); b.free()
if vis['ship']: flap_skin(); flap_free()
# ---- lights: same units as in the film renderer (irradiance of the sun, candela for the lamps)
sl = bpy.data.lights.new('Sun', 'SUN'); so = O.new('Sun', sl); S.collection.objects.link(so); sl.angle = .0093; E = [FR[i]['sun']['i'] for i in todo]; sl.energy = E[0]; CV.set(sl, 'energy', 0, XM, E); sc = [FR[i]['sun']['c'] for i in todo]; sl.color = sc[0]
for j in range(3): CV.set(sl, 'color', j, XM, [v[j] for v in sc])
so.rotation_mode = 'QUATERNION'; sq = [Vector(FR[i]['sun']['d']).to_track_quat('Z', 'Y') for i in todo]; so.rotation_quaternion = sq[0]
for j in range(4): CV.set(so, 'rotation_quaternion', j, XM, [q[j] for q in sq])
nl = max(len(s['lamps']) for s in SN)
for k in range(nl):
    G = [s['lamps'][k] if k < len(s['lamps']) else None for s in SN]; g0 = next(g for g in G if g); L = bpy.data.lights.new('Lamp%d' % k, 'POINT'); lo_ = O.new('Lamp%d' % k, L); S.collection.objects.link(lo_); L.shadow_soft_size = g0.get('r') or (.05 if g0['i'] < 500 else .9); P = [Vector(g['p']) if g else Vector((0, 0, 1e4)) for g in G]; lo_.location = P[0]
    for j in range(3): CV.set(lo_, 'location', j, XS, [v[j] for v in P])
    W = [4 * math.pi * (g['i'] if g else 0) for g in G][::2]; L.energy = W[0]; CV.set(L, 'energy', 0, XM, W); C = [(g or g0)['c'] for g in G][::2]; L.color = C[0]
    for j in range(3): CV.set(L, 'color', j, XM, [v[j] for v in C])
# ---- panorama of sky and earth, one picture per frame
w = S.world or bpy.data.worlds.new('W'); S.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); ow = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); et = nt.nodes.new('ShaderNodeTexEnvironment'); nt.links.new(et.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], ow.inputs[0]); w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 512
def env(i):
    n = os.path.join(D, 'env_%04d.hdr' % i); img = bpy.data.images.load(n); img.colorspace_settings.name = 'Linear Rec.709'; old = et.image; et.image = img
    if old: bpy.data.images.remove(old)
# ---- open payload door: the hull is transparent inside the slot, but not the parts of the bay, which partly use the same materials
if vis['bay']:
    for o in bpy.data.collections['bay'].all_objects: o.pass_index = 1
    for m in bpy.data.materials:
        if not m.name.startswith('SH_') or not any(m.name in [x.name for x in o.data.materials if x] for o in bpy.data.collections['ship'].all_objects if o.type == 'MESH'): continue
        t = m.node_tree; N, K = t.nodes, t.links; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
        def mth(op, a, b=None):
            n = N.new('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((a, b)):
                if v is None: continue
                if isinstance(v, (int, float)): n.inputs[i].default_value = v
                else: K.new(v, n.inputs[i])
            return n.outputs[0]
        oi = N.new('ShaderNodeObjectInfo'); geo = N.new('ShaderNodeNewGeometry'); vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'POINT'; vt.convert_from = 'WORLD'; vt.convert_to = 'OBJECT'; K.new(geo.outputs['Position'], vt.inputs[0]); sp = N.new('ShaderNodeSeparateXYZ'); K.new(vt.outputs[0], sp.inputs[0]); X, Y, Z = sp.outputs
        rad = mth('SQRT', mth('ADD', mth('MULTIPLY', X, X), mth('MULTIPLY', Y, Y))); u = mth('MAXIMUM', mth('SUBTRACT', mth('MULTIPLY', mth('ABSOLUTE', mth('ARCTAN2', Y, mth('MULTIPLY', X, -1))), 4.5), 4.2412 - .43), 0); v = mth('MAXIMUM', mth('SUBTRACT', mth('ABSOLUTE', mth('SUBTRACT', Z, 34.92)), .01), 0)
        ins = mth('MULTIPLY', mth('LESS_THAN', oi.outputs['Object Index'], .5), mth('MULTIPLY', mth('MULTIPLY', mth('LESS_THAN', mth('SQRT', mth('ADD', mth('MULTIPLY', u, u), mth('MULTIPLY', v, v))), .43), mth('GREATER_THAN', rad, 4.43)), mth('LESS_THAN', X, .5))); tr = N.new('ShaderNodeBsdfTransparent'); mx = N.new('ShaderNodeMixShader'); K.new(ins, mx.inputs[0]); K.new(src, mx.inputs[1]); K.new(tr.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], out.inputs[0])
t0 = time.time()
for k, i in enumerate(todo):
    t = time.time(); env(i); S.frame_set(i); r.filepath = os.path.join(D, 'part_%04d.exr' % i); bpy.ops.render.render(write_still=True); os.replace(r.filepath, os.path.join(D, 'f_%04d.exr' % i))
    if k < 3 or k % 24 == 0 or i == todo[-1]: print('CYC', meta['name'], i, round(time.time() - t, 2), 's', flush=True)
print('CYCDONE', meta['name'], len(todo), 'frames', round(time.time() - t0, 1), 's')

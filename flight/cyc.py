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
T0 = {'b1': -10.6, 'b2': -3.2, 'b3': 0, 'b7': 5.2, 'b4': 9.3, 'b5': 12.1, 'b6': 14.9, 'c1': 28.4, 'c2': 52, 'c3': 107, 'd1': 136.9, 'd0': 139.9, 'd6': 142, 'd7': 143.4, 'd2': 146.4, 'd3': 157.2, 'd4': 215, 'f1': 300, 'd5': 351, 'e1': 364, 'e5': 375.175, 'e2': 378.275, 'e4': 384.8, 'e3': 389.4, 'f2': 484.4}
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
        lvl = f.mr(f.Z, 21.79, 21.81, f.mul(f.sub(21.8, f.Z), 345 / 16.3), f.mul(f.sub(31.12, f.Z), 345 / 9.0), 'LINEAR'); dry = f.add(f.top(lvl, 0), 142 + 58, f.mul(f.noise(2.4, .10, 3, 3.1), 90), f.mul(f.noise(.38, .17, 3, 7.7), 190), f.mul(f.side(150), 16), f.mul(f.comb(96), 5))
        F = f.mr(f.sub(dry, f.T), -16, 14, 0, 1); band = f.mul(f.mr(f.M('ABSOLUTE', f.sub(f.Z, 21.85)), .20, .42, 1, 0), f.mr(f.T, 6, 40, 0, .85)); return f.mul(F, f.sub(1, band)), None
    def booster(f, remains=True): # 5.3-47 (LOX) and 47-69.3 (CH4), emptied until main engine cut-off
        T, Z, mul, add, mr, sub, top = f.T, f.Z, f.mul, f.add, f.mr, f.sub, f.top; f.streak, f.spot = streak, spot = f.noise(2.4, .10, 3, 3.1), f.noise(.38, .17, 3, 7.7)
        lvl = mr(Z, 46.99, 47.01, mul(sub(47, Z), 140 / 38.8), mul(sub(69.3, Z), 140 / 20.7), 'LINEAR'); dry = add(top(lvl, 0), 84, mul(streak, 42), mul(spot, 58), mul(f.side(205), 13), mul(f.comb(112), 3)); F = mr(sub(dry, T), -11, 13, 0, 1)
        if not remains: return F, None
        hi = f.curve(T, [(150, 12), (230, 10.4), (361, 8.6), (378, 6.2), (388, 4.7), (400, 4.4)]); lo = f.curve(T, [(150, 6), (230, 3.6), (361, 2.2), (388, 1.5)]); w = mr(mul(add(f.side(212), 1), .5), .60, .93, 0, 1); peak = mul(mr(f.side(128), .93, .995, 0, 1), 3.4) # one tall streak on the panel beside the cable duct
        edge = add(5.3, top(mr(w, 0, 1, lo, hi, 'LINEAR'), add(lo, peak)), mul(streak, 2.6), mul(spot, 1.6), mul(f.comb(90), .42), mul(f.noise(6.5, .05, 1, 1.3), 1.5)); patch = mul(mr(sub(edge, Z), -.28, .34, 0, 1), mr(T, 120, 175, 0, 1))
        len_ = mul(add(2.5, mul(f.noise(5.2, .02, 1, 5.9), 5.0), mul(f.side(238), .9)), f.curve(T, [(150, 1.25), (361, 1), (388, .62)])); foot = sub(Z, 47.55); finger = mr(f.comb(112), -.55, .35, 0, 1); rim = mr(foot, .35, .95, 1, 0)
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
def tint_dome():
    m = bpy.data.materials.get('SH_dome_booster')
    if not m or m.get('tinted'): return
    m['tinted'] = 1; nt = m.node_tree; N = nt.nodes; L = nt.links.new; P = next(n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled'); old = P.inputs['Base Color'].links[0].from_socket
    def math_(op, *a):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate(a):
            if hasattr(v, 'node'): L(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def rng(v, a, b, c, d): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; L(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    tc = N.new('ShaderNodeTexCoord').outputs['Object']; xyz = N.new('ShaderNodeSeparateXYZ'); L(tc, xyz.inputs[0]); X, Y, _ = xyz.outputs
    def noise(sc, det): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; L(tc, n.inputs['Vector']); return n.outputs[0]
    def dist(x, y): dx, dy = math_('SUBTRACT', X, x), math_('SUBTRACT', Y, y); return math_('SQRT', math_('ADD', math_('MULTIPLY', dx, dx), math_('MULTIPLY', dy, dy)))
    w = math_('MULTIPLY', math_('SUBTRACT', noise(1.6, 4), .5), .9); r = math_('ADD', dist(0, 0), w); lobe = None
    for rad, az, size in [(2.75, 60, 1.35), (2.75, 180, 1.35), (2.75, 300, 1.35), (1.25, 0, 1.15), (1.25, 120, 1.15), (1.25, 240, 1.15)]:
        d = math_('DIVIDE', math_('ADD', dist(rad * math.cos(math.radians(az)), rad * math.sin(math.radians(az))), math_('MULTIPLY', w, .35)), size); lobe = d if lobe is None else math_('MINIMUM', lobe, d)
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = .0; e[0].color = (.20, .135, .12, 1); e[1].position = 1; e[1].color = (.40, .41, .44, 1)
    for q, c in ((.42, (.24, .165, .135)), (.56, (.42, .27, .16)), (.68, (.62, .43, .24)), (.82, (.60, .47, .33)), (.91, (.36, .34, .37))): k = e.new(q); k.color = (*c, 1)
    L(math_('DIVIDE', r, 4.5), cr.inputs[0]); lb = N.new('ShaderNodeValToRGB'); f = lb.color_ramp.elements; f[0].position = 0; f[0].color = (.62, .56, .60, 1); f[1].position = 1; f[1].color = (1, 1, 1, 1)
    for q, c in ((.70, (.74, .66, .68)), (.86, (.50, .43, .45)), (.95, (1.25, 1.16, 1.02))): k = f.new(q); k.color = (*c, 1)
    L(math_('MULTIPLY', lobe, .9), lb.inputs[0]); mu = N.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1; L(cr.outputs[0], mu.inputs[6]); L(lb.outputs[0], mu.inputs[7])
    oi = N.new('ShaderNodeObjectInfo'); sc = N.new('ShaderNodeSeparateColor'); L(oi.outputs['Color'], sc.inputs[0]); fac = math_('MULTIPLY', rng(sc.outputs[1], .30, .62, 0, 1), rng(noise(7, 3), .2, .62, .55, .95))
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(fac, mx.inputs[0]); L(old, mx.inputs[6]); L(mu.outputs[2], mx.inputs[7]); L(mx.outputs[2], P.inputs['Base Color'])
tint_dome()
for o in O:
    if o.type == 'MESH': o.cycles.use_deform_motion = False
# ---- camera
cd = bpy.data.cameras.new('FILM'); co = O.new('FILM', cd); S.collection.objects.link(co); S.camera = co; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; fl = [12 / math.tan(math.radians(s['fov']) / 2) for s in SN]; cd.lens = fl[0]; CV.set(cd, 'lens', 0, XS, fl); cd.clip_start = min(s['near'] for s in SN); cd.clip_end = max(max(s['far'] for s in SN), 20000); animate(co, [mat(s['cam']) for s in SN])
# ---- leeward skin of the flaps: the ribbed sheets of the model with a less matte finish, so that they mirror the sunlit hull and the sky as in the pictures of Flight 15
def flap_skin():
    src = bpy.data.materials.get('SH_steel_sheet')
    if not src: return
    m2 = src.copy(); m2.name = 'SX_flap_sheet'; nt = m2.node_tree; N, K = nt.nodes, nt.links; P = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    n = N.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; n.inputs[1].default_value = .52; K.new(P.inputs['Roughness'].links[0].from_socket, n.inputs[0]); K.new(n.outputs[0], P.inputs['Roughness'])
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[0].default_value = .45; x.inputs[7].default_value = (.60, .575, .545, 1); K.new(P.inputs['Base Color'].links[0].from_socket, x.inputs[6]); K.new(x.outputs[2], P.inputs['Base Color'])
    for k in ('Ship_AftFlap_A', 'Ship_AftFlap_B', 'Ship_ForwardFlap_A', 'Ship_ForwardFlap_B'):
        o = O.get(k)
        if o and o.type == 'MESH':
            for i, m in enumerate(o.data.materials):
                if m == src: o.data.materials[i] = m2
if vis['ship']: flap_skin()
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

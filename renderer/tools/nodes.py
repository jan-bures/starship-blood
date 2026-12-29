# Turns the node networks of Blender materials into Blood. Materials with the same network share one function; the numbers in which they differ become data.
#   compile_all({name: tree}) -> (blood source, {name: (family, first number)}, numbers, [pictures (name, colour, cubic/extend)], {family: has holes})
# A tree is what dump() writes: nodes with their inputs, and links [from node, output, to node, input].
import math, hashlib, re

def dump(t):
    import bpy
    KEEP = ('operation', 'use_clamp', 'data_type', 'blend_type', 'clamp_factor', 'interpolation_type', 'clamp', 'projection', 'extension', 'projection_blend', 'feature', 'wave_type', 'bands_direction', 'wave_profile')
    val = lambda v: [float(x) for x in v] if hasattr(v, '__len__') and not isinstance(v, str) else v if isinstance(v, (int, float, str, bool)) or v is None else str(v)
    N, ix = [], {n.name: i for i, n in enumerate(t.nodes)}
    for n in t.nodes:
        j = {'type': n.bl_idname, 'p': {k: val(getattr(n, k)) for k in KEEP if hasattr(n, k)}, 'in': [], 'out': [[s.name, s.type] for s in n.outputs], 'active': getattr(n, 'is_active_output', False)}
        if n.bl_idname == 'ShaderNodeValToRGB': j['ramp'] = [[e.position] + list(e.color)[:3] for e in n.color_ramp.elements]
        if n.bl_idname == 'ShaderNodeTexImage' and n.image: j['image'] = n.image.name; j['colour'] = n.image.colorspace_settings.name == 'sRGB'
        for s in n.inputs: j['in'].append({'n': s.name, 't': s.type, 'on': s.enabled, 'v': val(s.default_value) if hasattr(s, 'default_value') else None})
        N.append(j)
    return {'nodes': N, 'links': [[ix[l.from_node.name], list(l.from_node.outputs).index(l.from_socket), ix[l.to_node.name], list(l.to_node.inputs).index(l.to_socket)] for l in t.links]}

PIC0 = 3 # places of the pictures on the card start after sky, mirror table and pixel filter
class Unknown(Exception): pass
F, V = 'f32', 'simd<f32, 4>'
class Mat: # one material on its way to a function; numbers appear as {{i}} until all members of a family are known
    def __init__(s, name, t, pics):
        s.N = t['nodes']; s.name = name; s.L = {}; s.nums = []; s.fns = []; s.pics = pics; s.lines = []; s.memo = {}; s.k = 0; s.ind = 1; s.known = {}
        for a, o, b, i in t['links']: s.L[b, i] = (a, o)
    def num(s, v): s.nums.append(float(v)); return '{{%d}}' % (len(s.nums) - 1)
    def vec(s, v): a, b, c = [s.num(x) for x in v[:3]]; return f'v3({a}, {b}, {c})'
    def put(s, e, ty=None): s.k += 1; s.lines.append('    ' * s.ind + f'let a{s.k}{": " + ty if ty else ""} = {e}'); return f'a{s.k}'
    def inp(s, i, name, want, nth=0): # value of an input, converted to number or triple
        js = [j for j, q in enumerate(s.N[i]['in']) if q['n'] == name and q['on']]
        j = js[nth]; q = s.N[i]['in'][j]
        if (i, j) in s.L: e, ty, kind = s.out(*s.L[i, j])
        else:
            v = q['v']; kind = q['t']
            if isinstance(v, list): e, ty = (s.vec(v), V)
            else: e, ty = s.num(v or 0), F
        if ty == want: return e
        if want == V: return f'all3({e})'
        return f'luma({e})' if kind == 'RGBA' else f'(dot({e}, v3(1.0, 1.0, 1.0)) * 0.33333333)'
    def linked(s, i, name): return next(((i, j) in s.L for j, q in enumerate(s.N[i]['in']) if q['n'] == name and q['on']), False)
    def out(s, i, o): # (expression, type, socket type) of an output
        kind = s.N[i]['out'][o][1]
        if (i, o) in s.memo: return (*s.memo[i, o], kind)
        r = s.node(i, s.N[i]['out'][o][0]); s.memo[i, o] = r; return (*r, kind)
    def node(s, i, out):
        n = s.N[i]; t = n['type'][10:]; p = n['p']; f = lambda k, m=0: s.inp(i, k, F, m); v = lambda k, m=0: s.inp(i, k, V, m)
        if t == 'Math':
            op = p['operation']; a = f('Value'); m = sum(q['n'] == 'Value' and q['on'] for q in n['in']); b = f('Value', 1) if m > 1 else None; d = f('Value', 2) if m > 2 else None
            e = {'MULTIPLY': '{a} * {b}', 'ADD': '{a} + {b}', 'SUBTRACT': '{a} - {b}', 'MAXIMUM': 'max({a}, {b})', 'MINIMUM': 'min({a}, {b})', 'DIVIDE': 'over({a}, {b})', 'COSINE': 'cos({a})', 'SINE': 'sin({a})', 'ABSOLUTE': 'abs({a})', 'SQRT': 'sqrt(max({a}, 0.0))', 'ARCTAN2': 'atan2({a}, {b})', 'LESS_THAN': 'less({a}, {b})', 'GREATER_THAN': 'less({b}, {a})', 'POWER': 'pow(max({a}, 0.0), {b})', 'FRACT': 'fract({a})', 'FLOOR': 'floor({a})', 'MULTIPLY_ADD': '{a} * {b} + {d}'}.get(op)
            if not e: raise Unknown('Math ' + op)
            e = e.format(a=a, b=b, d=d); return s.put(f'sat({e})' if p['use_clamp'] else e), F
        if t == 'MapRange':
            fn = {'LINEAR': 'remap', 'SMOOTHSTEP': 'soft_remap'}[p['interpolation_type']]; return s.put(f"{fn}({f('Value')}, {f('From Min')}, {f('From Max')}, {f('To Min')}, {f('To Max')})"), F
        if t == 'Mix':
            if p['data_type'] != 'RGBA': raise Unknown('Mix ' + p['data_type'])
            k = f('Factor'); a = v('A'); b = v('B'); return s.put(f"mix3({a}, {b if p['blend_type'] == 'MIX' else f'{a} * {b}'}, sat({k}))"), V
        if t == 'TexNoise':
            c = v('Vector'); q = f"{c}, {f('Scale')}, {int(round(n_const(n, 'Detail')))}, {f('Roughness')}"; d = n_const(n, 'Distortion')
            if out == 'Color': return s.put(f'noise3({q})'), V
            return s.put(f"noise({q})" if not d else f"noise_warped({q}, {f('Distortion')})"), F
        if t == 'Mapping': 
            r = n_const(n, 'Rotation'); e = f"{v('Vector')} * {v('Scale')}"
            if any(r[:2]): raise Unknown('Mapping turned about x or y')
            if r[2]: e = f"turn_z({e}, {s.num(math.cos(r[2]))}, {s.num(math.sin(r[2]))})"
            return s.put(f"{e} + {v('Location')}"), V
        if t == 'TexImage':
            pic = s.num(s.pics(n['image'], n['colour'], p['extension'] == 'EXTEND')); c = v('Vector')
            k = s.per_metre(i, next(j for j, q in enumerate(n['in']) if q['n'] == 'Vector')); return s.put(f"box_pick(tex_no({pic}), {c}, c, {k}, {s.num(p['projection_blend'])})" if p['projection'] == 'BOX' else f"flat_pick(tex_no({pic}), {c}, c, {k})"), V
        if t == 'VectorMath':
            op = p['operation']; a = v('Vector')
            if op == 'DOT_PRODUCT': return s.put(f"dot({a}, {v('Vector', 1)})"), F
            e = {'MULTIPLY_ADD': lambda: f"{a} * {v('Vector', 1)} + {v('Vector', 2)}", 'ADD': lambda: f"{a} + {v('Vector', 1)}", 'SUBTRACT': lambda: f"{a} - {v('Vector', 1)}", 'SCALE': lambda: f"mul({a}, {f('Scale')})", 'NORMALIZE': lambda: f'unit3({a})', 'MULTIPLY': lambda: f"{a} * {v('Vector', 1)}"}.get(op)
            if not e: raise Unknown('VectorMath ' + op)
            return s.put(e()), V
        if t == 'TexCoord': return {'Object': 'c.p', 'UV': 'c.uv', 'Normal': 'c.n'}[out], V
        if t == 'UVMap': return 'c.uv', V
        if t == 'VertexColor': return 'c.tint', V
        if t == 'ObjectInfo':
            if out == 'Color': return 'v3(c.own.a, c.own.b, c.own.c)', V
            return {'Alpha': 'c.own.d', 'Random': 'c.dice.z', 'Object Index': 'c.dice.w'}[out].replace('c.dice.z', 'c.random').replace('c.dice.w', 'c.index'), F
        if t == 'NewGeometry':
            if out in ('Normal', 'Position'): return 'c.n' if out == 'Normal' else 'c.p', V # everything is done in the space of the body
            raise Unknown('Geometry ' + out)
        if t == 'VectorTransform': return v('Vector'), V # world to object: already there
        if t == 'SeparateXYZ': a = v('Vector'); return s.put(f"{out.lower()}({a})"), F
        if t == 'SeparateColor': a = v('Color'); return s.put(f"{dict(Red='x', Green='y', Blue='z')[out]}({a})"), F
        if t == 'CombineXYZ': return s.put(f"v3({f('X')}, {f('Y')}, {f('Z')})"), V
        if t == 'CombineColor': return s.put(f"v3({f('Red')}, {f('Green')}, {f('Blue')})"), V
        if t == 'RGBToBW': return s.put(f"luma({v('Color')})"), F
        if t == 'Gamma': g = f('Gamma'); a = v('Color'); return s.put(f'pow3({a}, {g})'), V
        if t == 'ValToRGB':
            k = [s.num(x) for q in n['ramp'] for x in q]; x = f('Factor') if any(q['n'] == 'Factor' for q in n['in']) else f('Fac'); m = len(n['ramp']); e = f'v3({k[1]}, {k[2]}, {k[3]})'
            for j in range(1, m): e = f'mix3({e}, v3({k[j * 4 + 1]}, {k[j * 4 + 2]}, {k[j * 4 + 3]}), remap({x}, {k[j * 4 - 4]}, {k[j * 4]}, 0.0, 1.0))'
            return s.put(e), V
        if t == 'TexVoronoi':
            a = f"{v('Vector')}, {f('Scale')}, {f('Randomness')}"
            if p['feature'] == 'DISTANCE_TO_EDGE': return s.put(f'cell_edge({a})'), F
            if p['feature'] != 'F1': raise Unknown('Voronoi ' + p['feature'])
            if (i, 'cell') not in s.memo: s.memo[i, 'cell'] = (s.put(f'cells({a})'), 0)
            q = s.memo[i, 'cell'][0]; return (f'{q}.d', F) if out == 'Distance' else (f"{q}.{'c' if out == 'Color' else 'p'}", V)
        if t == 'TexWhiteNoise': return s.put(f"white({v('Vector')})"), F
        if t == 'TexWave':
            if (p['wave_type'], p['bands_direction'], p['wave_profile']) != ('BANDS', 'Y', 'SIN'): raise Unknown('Wave')
            return s.put(f"wave_y({v('Vector')}, {f('Scale')}, {f('Distortion')}, {int(round(n_const(n, 'Detail')))}, {f('Detail Scale')}, {f('Detail Roughness')})"), F
        if t == 'AmbientOcclusion': return s.put(f"open_share(c, {f('Distance')})"), F
        if t == 'Bevel': return s.put(f"bevel(c, {f('Radius')})"), V
        if t == 'Bump':
            nn = s.inp(i, 'Normal', V) if s.linked(i, 'Normal') else 'c.n'; h = s.height(i); d = f('Distance'); st = f('Strength'); w = f('Filter Width'); g = s.put(f'bump_step(c, {w})', 'f32'); fr = s.put('step_frame(c.n)')
            s.lines.append('    ' * s.ind + f'let b{s.k} = {nn}'); r = f'b{s.k}'
            s.lines.append('    ' * s.ind + f'if c.near {{ let q = v3(0.0, 0.0, 0.0); for i in 0..3u32 {{ let e = {h}(moved(c, mul(if i == 0 {{ v3(0.0, 0.0, 0.0) }} else {{ if i == 1 {{ {fr}.t }} else {{ {fr}.b }} }}, {g}), {g}), at); q = v3(y(q), z(q), e) }}; {r} = bumped({nn}, x(q), y(q), z(q), {g}, {d}, {st}, {fr}) }}'); return r, V
        raise Unknown(t)
    def per_metre(s, i, j): # how much a picture coordinate changes per metre, as Blood
        k, fine = s.rate(i, j); return f"({s.num(max(k, 1e-6))}{' * c.fine' if fine else ''})"
    def rate(s, i, j, d=0): # change per metre of what comes into an input, and whether it counts in picture coordinates of the mesh; noise is left out
        if (i, j) not in s.L or d > 40: return 0., False
        a, o = s.L[i, j]; n = s.N[a]; t = n['type'][10:]; p = n['p']; on = [k for k, q in enumerate(n['in']) if q['on']]; R = lambda k: s.rate(a, k, d + 1); C = lambda k: None if (a, k) in s.L else n['in'][k]['v']
        big = lambda v: max(abs(x) for x in v[:3]) if isinstance(v, list) else abs(v or 0)
        if t == 'UVMap' or t == 'TexCoord' and n['out'][o][0] == 'UV': return 1., True
        if t == 'TexCoord' or t == 'NewGeometry': return 1., False
        if t == 'Mapping': k, f = R(0); return k * big(n_const(n, 'Scale')), f
        if t in ('SeparateXYZ', 'CombineXYZ', 'VectorTransform'): q = [R(k) for k in on]; return max(x[0] for x in q), any(x[1] for x in q)
        if t in ('Math', 'VectorMath'):
            op = p['operation']; q = [R(k) for k in on]; f = any(x[1] for x in q)
            if op in ('ADD', 'SUBTRACT', 'MAXIMUM', 'MINIMUM'): return max(x[0] for x in q), f
            if op in ('MULTIPLY', 'SCALE'): return max([x[0] * (big(C(on[1 - k])) if C(on[1 - k]) is not None else 1) for k, x in enumerate(q)]), f
            if op == 'MULTIPLY_ADD': return max(q[0][0] * (big(C(on[1])) if C(on[1]) is not None else 1), q[2][0]), f
            if op == 'DIVIDE': return q[0][0] / max(big(C(on[1])) if C(on[1]) is not None else 1, 1e-9), f
            return max(x[0] for x in q), f
        return 0., False
    def height(s, i): # the height of a bump becomes a function of its own, asked at three places
        keep = s.lines, s.memo, s.k, s.ind; s.lines, s.memo, s.k, s.ind = [], {}, 0, 1
        e = s.inp(i, 'Height', F); name = 'FAM_h%d' % len(s.fns); body = '\n'.join(s.lines); s.lines, s.memo, s.k, s.ind = keep
        s.fns.append(f'fn {name}(c: Ctx, at: u32) -> f32 {{\n{body}\n    {e}\n}}'); return name
    def opacity(s, i): # None = solid
        t = s.N[i]['type'][10:]
        if t == 'BsdfTransparent': return '0.0'
        if t == 'BsdfPrincipled': return s.inp(i, 'Alpha', F) if s.linked(i, 'Alpha') else None
        if t == 'MixShader':
            sh = [j for j, q in enumerate(s.N[i]['in']) if q['t'] == 'SHADER']; a, b = [s.opacity(s.L[i, j][0]) for j in sh]
            if a is None and b is None: return None
            return f"mix({a or '1.0'}, {b or '1.0'}, sat({s.inp(i, 'Factor', F)}))"
        return None
    def below(s, i): # all shaders under a mix
        q = [s.L[i, j][0] for j, w in enumerate(s.N[i]['in']) if w['t'] == 'SHADER' and (i, j) in s.L]; return q + [y for x in q if s.N[x]['type'].endswith('MixShader') for y in s.below(x)]
    def surface(s, i):
        t = s.N[i]['type'][10:]; pad = '    ' * s.ind
        if t == 'MixShader':
            sh = [s.L[i, j][0] for j, q in enumerate(s.N[i]['in']) if q['t'] == 'SHADER']; solid = [x for x in sh if s.N[x]['type'] != 'ShaderNodeBsdfTransparent']
            if len(solid) == 1: return s.surface(solid[0])
            k = s.inp(i, 'Factor', F); memo = dict(s.memo)
            if not any(s.N[x]['type'].endswith('BsdfTranslucent') for x in s.below(i)): # both looks are mixed: drawing one of them by lot shows as grain where few samples share a look
                j = len(s.known); s.known[i] = 1; s.lines += [f'{pad}let f{j} = sat({k})', f'{pad}if f{j} > 0.0 {{']; s.ind += 1; s.surface(sh[1]); s.ind -= 1; s.lines += [pad + '}', f'{pad}let o{j} = o', f'{pad}if f{j} < 1.0 {{']
                s.memo = dict(memo); s.ind += 1; s.surface(sh[0]); s.ind -= 1; s.lines += [f'{pad}    o = two_looks(o, o{j}, f{j})', pad + '}']; s.memo = memo; return
            s.lines.append(f'{pad}if roll(c, {len(s.known)}) < {k} {{'); s.known[i] = 1; s.ind += 1; s.surface(sh[1]); s.ind -= 1; s.lines.append(pad + '} else {'); s.memo = dict(memo); s.ind += 1; s.surface(sh[0]); s.ind -= 1; s.lines.append(pad + '}'); s.memo = memo; return
        if t == 'BsdfTranslucent': s.lines.append(f"{pad}o = Look {{ base: {s.inp(i, 'Color', V)}, rough: 1.0, metal: 0.0, n: c.n, spec: 0.0, glow: v3(0.0, 0.0, 0.0), through: 1.0 }}"); return
        if t != 'BsdfPrincipled': raise Unknown(t)
        b = s.inp(i, 'Base Color', V); r = s.inp(i, 'Roughness', F); m = s.inp(i, 'Metallic', F); nn = s.inp(i, 'Normal', V) if s.linked(i, 'Normal') else 'c.n'; sp = s.inp(i, 'Specular IOR Level', F)
        g = f"mul({s.inp(i, 'Emission Color', V)}, {s.inp(i, 'Emission Strength', F)})" if n_const(s.N[i], 'Emission Strength') else 'v3(0.0, 0.0, 0.0)'
        s.lines.append(f'{pad}o = Look {{ base: {b}, rough: sat({r}), metal: sat({m}), n: {nn}, spec: {sp}, glow: {g}, through: 0.0 }}')
    def run(s):
        o = next(i for i, n in enumerate(s.N) if n['type'] == 'ShaderNodeOutputMaterial' and n['active']); src = s.L[o, 0][0]
        s.lines.append('    let o = Look { base: v3(0.8, 0.8, 0.8), rough: 0.5, metal: 0.0, n: c.n, spec: 0.5, glow: v3(0.0, 0.0, 0.0), through: 0.0 }'); s.surface(src); look = '\n'.join(s.lines)
        s.lines, s.memo, s.k, s.ind = [], {}, 0, 1; e = s.opacity(src); hole = None if e is None else '\n'.join(s.lines) + f'\n    {e}'
        return look, hole, s.fns
def n_const(n, name): return next(q['v'] for q in n['in'] if q['n'] == name and q['on'])
def lit(x): # number as Blood writes it
    s = repr(round(x, 9)) if abs(x) < 1e15 else '%.8e' % x; s = s if any(k in s for k in '.en') else s + '.0'; return f'({s})' if x < 0 else s

def compile_all(mats):
    pics = {}; order = []
    def pic(name, colour, edge):
        k = (name, bool(colour), bool(edge))
        if k not in pics: pics[k] = PIC0 + len(order); order.append(k)
        return pics[k]
    fam = {}
    for name in sorted(mats):
        m = Mat(name, mats[name], pic)
        try: code = m.run()
        except Unknown as e: raise Unknown(f'{name}: {e}')
        fam.setdefault(repr(code), []).append((m, code))
    src, at, nums, holes, names, masks = [], {}, [], {}, [], {}
    src.append('// Written by tools/nodes.py from the materials of a shot. Do not edit.\nnamespace sh\n')
    for f, ms in enumerate(sorted(fam.values(), key=lambda q: q[0][0].name), 1):
        n = len(ms[0][0].nums); same = [all(m.nums[i] == ms[0][0].nums[i] for m, _ in ms) for i in range(n)]; own = [i for i in range(n) if not same[i]]; pos = {i: k for k, i in enumerate(own)}
        for m, _ in ms: at[m.name] = (f, len(nums)); nums += [m.nums[i] for i in own]
        fill = lambda t: re.sub(r'\{\{(\d+)\}\}', lambda q: lit(ms[0][0].nums[int(q[1])]) if same[int(q[1])] else f'num(at + {pos[int(q[1])]})', t)
        look, hole, fns = ms[0][1]; body = '\n'.join([fill(x) for x in fns] + [f'fn FAM_look(c: Ctx, at: u32) -> Look {{\n{fill(look)}\n    o\n}}', 'pub fn FAM(a: Ask) -> Ask { answer(a, FAM_look(ask_ctx(a), a.at)) }'])
        name = 'm' + hashlib.md5((body + (fill(hole) if hole is not None else '')).encode()).hexdigest()[:10]; names.append(name); src.append(f'// {", ".join(m.name[3:] for m, _ in ms)}\n' + body.replace('FAM', name)); holes[f] = hole is not None
        if hole is not None: masks.setdefault(fill(hole), []).append(f) # programs with the same holes share one function
    calls = ''
    for k, (h, fs) in enumerate(masks.items()): src.append(f'fn holes{k}(c: Ctx, at: u32) -> f32 {{\n{h}\n}}'); calls += f"    if {' || '.join(f'fam == {f}' for f in fs)} {{ return holes{k}(c, at) }}\n"
    src.append('/// How solid a surface is, for those with holes.\npub fn solid_up(fam: u32, c: Ctx, at: u32) -> f32 {\n' + calls + '    1.0\n}'); src.append('// programs: ' + ' '.join(names))
    return '\n'.join(src) + '\n', at, nums, order, holes
if __name__ == '__main__': # check on a dump: python nodes.py dump.json out.blood
    import json, sys; d = json.load(open(sys.argv[1])); r = compile_all({k: v for k, v in d.items() if k != 'SH_water'}); open(sys.argv[2], 'w').write(r[0]); print(len(r[1]), 'materials', max(f for f, _ in r[1].values()), 'families', len(r[2]), 'numbers', r[3], 'holes', [k for k, v in r[4].items() if v])

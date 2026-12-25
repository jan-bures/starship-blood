# python glb2star.py SCENEDIR   turns scene.glb, shot.txt and sky.pan of the test bench into scene.star. Balls called lamp... become lamps.
import sys, json, struct, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from star import *
D = sys.argv[1]; b = open(D + '/scene.glb', 'rb').read(); n = struct.unpack_from('<I', b, 12)[0]; J = json.loads(b[20:20 + n]); B = 28 + n
TY = {5126: '<f4', 5125: '<u4', 5123: '<u2'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}
def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; c = NC[a['type']]; return np.frombuffer(b, TY[a['componentType']], a['count'] * c, B + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)
Y = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], np.float64) # Y up to Z up
colour = set(); mats = []; tex = lambda t: 3 + J['textures'][t['index']]['source'] if t else 0
for m in J['materials']:
    p = m.get('pbrMetallicRoughness', {}); k = m.get('extensions', {}).get('KHR_materials_emissive_strength', {}).get('emissiveStrength', 1); tc, to = tex(p.get('baseColorTexture')), tex(p.get('metallicRoughnessTexture')); colour.add(tc)
    mats.append((*p.get('baseColorFactor', [1, 1, 1, 1])[:3], p.get('roughnessFactor', 1), *[x * k for x in m.get('emissiveFactor', [0, 0, 0])], p.get('metallicFactor', 1), tc, to, 0, 0))
meshes, ball = [], {}
for i, m in enumerate(J['meshes']):
    R, T, M, o = [], [], [], 0
    for q in m['primitives']:
        a = q['attributes']; p = acc(a['POSITION']); r = corners(p, acc(a['NORMAL']), acc(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((len(p), 2)), acc(a['COLOR_0']) if 'COLOR_0' in a else np.ones((len(p), 3))); t = acc(q['indices']).reshape(-1, 3); R.append(r); T.append(t + o); M.append(np.full(len(t), q['material'], np.uint32)); o += len(r)
    meshes.append((np.concatenate(R), np.concatenate(T), np.concatenate(M)))
    if J['materials'][M[0][0]]['name'].startswith('lamp'): p = acc(m['primitives'][0]['attributes']['POSITION'])[T[0]]; ball[i] = math.sqrt(np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum() / 2 / (4 * math.pi)), mats[M[0][0]][4:7]
keep = [i for i in range(len(meshes)) if i not in ball]; ix = {k: i for i, k in enumerate(keep)}; bodies, X, lamps = [], [], []
for q in J['nodes']:
    if 'mesh' not in q: continue
    M = np.array(q.get('matrix', np.eye(4).ravel().tolist()), np.float64).reshape(4, 4).T; W = Y @ M[:3]
    if q['mesh'] in ball: r, e = ball[q['mesh']]; lamps.append(lamp(W[:, 3], r, e)); continue
    bodies.append((ix[q['mesh']], 0, 0., 0.)); X.append(W)
X = np.array(X); S = Star(D + '/scene.star'); S.scene([meshes[i] for i in keep], bodies); S.mats(mats); S.put('NUMS', np.zeros(1, np.float32))
for i, im in enumerate(J.get('images', [])): v = J['bufferViews'][im['bufferView']]; S.picture(b[B + v.get('byteOffset', 0):][:v['byteLength']], 3 + i in colour)
sun, F = None, []; unit = lambda v: v / np.linalg.norm(v)
for l in open(D + '/shot.txt'):
    w = l.split(); f = [float(x) for x in w[1:]] if w else []
    if w and w[0] == 'sun': sun = Y @ f[:3], f[3:6], f[6]
    if w and w[0] == 'cam':
        e, t = Y @ f[1:4], Y @ f[4:7]; fw = unit(t - e); s0 = unit(np.cross(fw, (0, 0, 1))); u0 = np.cross(s0, fw); up = u0 * math.cos(f[7]) - s0 * math.sin(f[7]); m = np.stack([np.cross(fw, up), up, -fw, e], 1)
        F.append({'no': int(f[0]), 'sun': sun[0], 'light': sun[1], 'half': sun[2], 'cam': [(m, f[8])] * 2, 'lamps': lamps, 'open': X, 'shut': X, 'own': np.zeros((len(X), 4))})
S.frames(F, len(X)); d = np.fromfile(D + '/sky.pan', '<u4'); w, h = d[:2]; d = d[2:].reshape(h, w); e = 2. ** ((d >> 27).astype(np.float64) - 24)
S.skies([rgbe(np.stack([(d & 511) * e, (d >> 9 & 511) * e, (d >> 18 & 511) * e], 2))]); S.close(); print('BENCH', D, len(bodies), 'bodies', len(lamps), 'lamps', len(F), 'frames')

# Compares benchmark pictures with a converged reference, all in linear light. Runs in Blender's Python (numpy, reads EXR and PFM).
# blender -b --factory-startup -P score.py -- view OUT.png REF A [B ...] [--exp 1.0]     pictures side by side, developed, with the difference to REF below
# blender -b --factory-startup -P score.py -- series OUT.json DIR SCENE [SCENE ...]         every run of every engine in DIR/SCENE/ENGINE against that engine's own reference pictures (ref...), first three frames
import bpy, sys, os, json, numpy as np
def read(p):
    if p.endswith('.pfm'):
        with open(p, 'rb') as f: f.readline(); w, h = map(int, f.readline().split()); s = float(f.readline()); return np.frombuffer(f.read(), '<f4' if s < 0 else '>f4').reshape(h, w, 3).astype(np.float32)
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[..., :3].copy() # both start at the bottom row
def develop(a, e): a = np.clip(a * e, 0, None); a = a * (2.51 * a + .03) / (a * (2.43 * a + .59) + .14); return np.clip(np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055), 0, 1)
def errors(a, r, e): # what the eye sees: error after development; relMSE is the usual measure for noise
    d = develop(a, e) - develop(r, e); m = float((d ** 2).mean()); lr = r.mean(2); rel = ((a - r) ** 2).mean(2) / (lr ** 2 + .01); s = np.sort(rel.ravel()); return {'psnr': float(-10 * np.log10(max(m, 1e-12))), 'relmse': float(s[:int(len(s) * .999)].mean()), 'ratio': [float(x) for x in a.mean((0, 1)) / r.mean((0, 1))]}
def save(p, a): h, w, _ = a.shape; im = bpy.data.images.new('o', w, h); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1), np.float32)], 2).astype(np.float32).ravel()); im.filepath_raw = p; im.file_format = 'PNG'; im.save()
def series(out, d, scenes):
    import glob, re; res = {}
    for sc in scenes:
        S = {}; refs = {}
        for eng in sorted(os.listdir(os.path.join(d, sc))):
            ed = os.path.join(d, sc, eng)
            if not os.path.isdir(ed): continue
            F = {} # run -> frame -> file
            for p in glob.glob(os.path.join(ed, '*_*.*')):
                m = re.fullmatch(r'(\w+)_(\d+)\.(exr|pfm)', os.path.basename(p))
                if m: F.setdefault(m[1], {})[int(m[2]) % 10000] = p
            rn = next((r for r in F if r.startswith('ref')), None)
            if not rn: continue
            fr = sorted(F[rn])[:3]; R = [read(F[rn][f]) for f in fr]; refs[eng] = R; E = {}
            for r in F:
                if r == rn or any(f not in F[r] for f in fr): continue
                P = [read(F[r][f]) for f in fr]; q = [errors(a, b, EXP.get(sc, 1.)) for a, b in zip(P, R)]; g = [develop(a, EXP.get(sc, 1.)) - develop(b, EXP.get(sc, 1.)) for a, b in zip(P, R)]
                E[r] = {k: float(np.mean([x[k] for x in q])) for k in ('psnr', 'relmse')} | {'flicker': float(np.mean([np.sqrt(((b - a) ** 2).mean()) for a, b in zip(g, g[1:])]) * 255)}; print('BENCH', sc, eng, r, {k: round(v, 4) for k, v in E[r].items()}, flush=True)
            S[eng] = E
        k = sorted(refs)
        if len(k) > 1: S['references'] = errors(refs[k[1]][0], refs[k[0]][0], EXP.get(sc, 1.)); print('BENCH', sc, 'references', k, S['references'], flush=True)
        res[sc] = S; json.dump(res, open(out, 'w'), indent=1)
EXP = json.loads(os.environ.get('BENCH_EXP', '{}'))
if __name__ == '__main__':
    A = sys.argv[sys.argv.index('--') + 1:]
    if A[0] == 'series': series(A[1], A[2], A[3:]); sys.exit()
    e = float(A[A.index('--exp') + 1]) if '--exp' in A else 1.; A = A[:A.index('--exp')] if '--exp' in A else A; r = read(A[2]); L = [read(p) for p in A[3:]]
    for p, a in zip(A[3:], L): print('BENCH', os.path.basename(p), {k: ([round(x, 4) for x in v] if isinstance(v, list) else round(v, 5)) for k, v in errors(a, r, e).items()}, flush=True)
    if A[0] == 'view': top = np.concatenate([develop(x, e) for x in [r] + L], 1); bot = np.concatenate([develop(x, e) * 0 + np.clip(np.abs(develop(x, e) - develop(r, e)) * 4, 0, 1) for x in [r] + L], 1); save(A[1], np.concatenate([bot, top], 0))

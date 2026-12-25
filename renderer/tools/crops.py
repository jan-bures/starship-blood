# Cuts squares out of the pictures that `film ... pairs=N` wrote and packs them for tools/learn.py; removes the big files afterwards.
# python crops.py FOLDER PREFIX OUT.npz squares-per-picture
import sys, os, glob, numpy as np
D, P, OUT, K = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]); W, H, Q = 1920, 1080, 256; r = np.random.default_rng(abs(hash(P)) % 2 ** 32); X, T, N = [], [], []
def pfm(p): b = open(p, 'rb'); b.readline(); b.readline(); b.readline(); return np.frombuffer(b.read(), '<f4').reshape(H, W, 3)[::-1]
for t in sorted(glob.glob(os.path.join(D, P + '_1????.pfm'))):
    clean = pfm(t); tm = t[:-4] + '.marks'; cm = np.fromfile(tm, '<f4').reshape(H, W, 10); full = float(cm[..., 7].max()); cover = cm[..., 7] / full
    lum = clean.mean(2); e = .3 / max(float(np.exp(np.log(lum[cover > .5] + 1e-5).mean())) if (cover > .5).any() else 1, 1e-6)
    np.save(t[:-4] + '_small.npy', (np.clip(clean[:1080 // 3 * 3].reshape(360, 3, 640, 3, 3).mean((1, 3)) * e * .8, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    for f in sorted(glob.glob(t[:-4] + '_*.raw')):
        n, split = map(int, f[:-4].split('_')[-2:]); s = np.fromfile(f, '<f4').reshape(H, W, 4) / n; m = np.fromfile(f[:-4] + '.marks', '<f4').reshape(H, W, 10); part = m[..., 7]; k = 1 / np.maximum(part, 1)[..., None]
        x = np.concatenate([s[..., :3] * e, np.sqrt(np.maximum(s[..., 3:] - (s[..., :3] @ np.array([.2126, .7152, .0722], np.float32))[..., None] ** 2, 0) * split / n) * e, m[..., :3] / n, m[..., 3:7] * k, part[..., None] / n, m[..., 8:10] * k], 2); y = np.concatenate([clean * e, cover[..., None]], 2); got = 0
        for _ in range(K * 6):
            if got >= K: break
            a, b = r.integers(0, H - Q + 1), r.integers(0, W - Q + 1); c = cover[a:a + Q, b:b + Q].mean()
            if c < .04 or (c < .3 and r.random() < .5): continue
            X.append(np.minimum(x[a:a + Q, b:b + Q], 6e4).astype(np.float16)); T.append(np.minimum(y[a:a + Q, b:b + Q], 6e4).astype(np.float16)); N.append((n, split)); got += 1
        os.remove(f); os.remove(f[:-4] + '.marks')
    os.remove(t); os.remove(tm)
if X: np.savez(OUT, x=np.stack(X), t=np.stack(T), n=np.array(N, np.int32))
print(P, len(X), 'squares', flush=True)

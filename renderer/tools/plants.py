# Grass and shrubs round the pad, where the aerial picture shows them (data/meadow.bin, see meadow.py). Everything is random with fixed seeds, so every shot sees the same plants.
import os, math, numpy as np
import star
N, WIDE = 1024, 3072.; MAP = np.fromfile(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'meadow.bin'), np.uint8).reshape(N, N, 4) / 255.
def meadow(x, y): # density and colour at places of the site: the picture has +y to the right and -x up
    u, v = np.clip(((y / WIDE + .5) * N).astype(int), 0, N - 1), np.clip(((x / WIDE + .5) * N).astype(int), 0, N - 1); ok = (abs(x) < WIDE / 2 - 2) & (abs(y) < WIDE / 2 - 2); q = MAP[v, u]; return np.where(ok, q[:, 0], 0), q[:, 1:]
def leafy(P, n, tint): # (triangles, 3, 3) -> rows for star.weld; normals (triangles, 3, 3)
    T = len(P); return star.weld(star.corners(P.reshape(-1, 3), np.round(n.reshape(-1, 3), 2), np.zeros((T * 3, 2), np.float32), np.repeat(tint, 3, 0)), np.arange(T * 3))
def grass(seed, side, tufts, tall): # a square of meadow, `side` metres wide
    r = np.random.default_rng(seed); K = r.integers(14, 26, tufts); i = np.repeat(np.arange(tufts), K); B = len(i); at = r.uniform(-side / 2, side / 2, (tufts, 2)); size = r.uniform(.45, 1., tufts) ** 1.3 * tall; dry = r.random(tufts)
    a = r.uniform(0, 2 * math.pi, B); d = .10 * np.sqrt(r.random(B)) * (size[i] / .4); root = np.concatenate([at[i] + d[:, None] * np.stack([np.cos(a), np.sin(a)], 1), np.full((B, 1), -.03)], 1)
    h = size[i] * r.uniform(.55, 1.1, B); lean = r.uniform(.12, .85, B); b = a + r.uniform(-.7, .7, B); out = np.stack([np.cos(b), np.sin(b), np.zeros(B)], 1); w = np.stack([-np.sin(b), np.cos(b), np.zeros(B)], 1) * (r.uniform(.0025, .0055, B))[:, None]
    P = lambda t: root + out * (lean * h * t * t)[:, None] + np.array([0, 0, 1.]) * (h * t * (1 - .30 * lean * t))[:, None]
    q0, q1, q2 = P(0.), P(.55), P(1.); t = np.stack([np.stack([q0 - w, q0 + w, q1 + w * .8], 1), np.stack([q0 - w, q1 + w * .8, q1 - w * .8], 1), np.stack([q1 - w * .8, q1 + w * .8, q2], 1)], 1).reshape(-1, 3, 3)
    n = np.cross(w, q1 - q0); n /= np.linalg.norm(n, axis=1)[:, None]; n = n * np.sign(n[:, 2:] + 1e-9) * .6 + np.array([0, 0, .8]); n = np.repeat(np.repeat(n / np.linalg.norm(n, axis=1)[:, None], 3, 0)[:, None], 3, 1)
    k = np.clip(dry[i] + r.uniform(-.25, .25, B), 0, 1)[:, None]; c = (np.array([.80, .92, .54]) * (1 - k) + np.array([1.55, 1.22, .78]) * k) * r.uniform(.7, 1.25, B)[:, None]; return leafy(t, n, np.repeat(c, 3, 0).clip(0, 1.99))
def shrub(seed, dry):
    r = np.random.default_rng(seed); T, Q, C = [], [], []; tips = []
    for _ in range(34):
        a, R = r.uniform(0, 2 * math.pi), .62 * math.sqrt(r.random()); tip = np.array([R * math.cos(a) * 1.25, R * math.sin(a) * 1.25, (.40 + .60 * r.random()) * (1 - R * .55)]); tips.append(tip); s = np.array([-math.sin(a), math.cos(a), 0]) * .008; f = tip * [.12, .12, 0]
        T.append([f - s, f + s, tip]); Q.append([[math.cos(a), math.sin(a), .4]] * 3); C.append([.9, .75, .6])
    tips = np.array(tips); L = 1500; t = r.uniform(.25, 1.05, L); p = tips[r.integers(0, len(tips), L)] * t[:, None] + r.normal(0, .075, (L, 3)); p[:, 2] = np.abs(p[:, 2]) + .02; n = r.normal(0, 1, (L, 3)) + np.array([0, 0, .8]); n /= np.linalg.norm(n, axis=1)[:, None]; x = np.cross(n, r.normal(0, 1, (L, 3))); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(n, x); l = r.uniform(.022, .045, L)[:, None]; w = l * .45
    out = p / np.maximum(np.linalg.norm(p, axis=1), .01)[:, None]; m = n * np.sign((n * out).sum(1, keepdims=True)) * .5 + out * .6 + [0, 0, .3]; m /= np.linalg.norm(m, axis=1)[:, None]; k = r.uniform(.6, 1.35, (L, 1)) * (np.array([1.35, 1.1, .75]) if dry else np.array([.72, .90, .50])) * (.55 + .5 * np.clip(p[:, 2:] / .8, 0, 1))
    for q in ((p - x * l, p - y * w, p + x * l), (p - x * l, p + x * l, p + y * w)): T += list(np.stack(q, 1)); Q += list(np.repeat(m[:, None], 3, 1)); C += list(k)
    return leafy(np.array(T), np.array(Q), np.clip(np.array(C), 0, 1.99))
SIDE = 5.
def kinds(): return [grass(11 + i, SIDE, 120, .30 + .10 * i) for i in range(4)] + [shrub(31 + i, i == 2) for i in range(3)]
def places(cams, ground, most=14000): # cams: place, direction, height angle in radians, all of the site; ground(x, y) -> height or None -> [(kind, 3 x 4 matrix, colour)]
    out = []; r = np.random.default_rng(5); g = np.arange(-WIDE / 2, WIDE / 2, SIDE); X, Y = [q.ravel() for q in np.meshgrid(g, g, indexing='ij')]; n = len(X); X = X + r.uniform(-1, 1, n); Y = Y + r.uniform(-1, 1, n); d, c = meadow(X, Y); dice, kind, turn, bush = r.random(n), r.integers(0, 4, n), r.uniform(0, 2 * math.pi, n), r.random(n)
    near = np.full(n, 1e9); clump = .5 + .5 * np.sin(X * .043 + 2 * np.sin(Y * .031)) * np.sin(Y * .057 + 1.7 * np.sin(X * .023))
    for p, f, fov in cams:
        v = np.stack([X - p[0], Y - p[1], np.full(n, -p[2])], 1); L = np.linalg.norm(v, axis=1); see = (v @ np.asarray(f)) / np.maximum(L, .1) > math.cos(min(1.5, fov * 1.05 + .02)); px = L * fov / 1080; near = np.where((see | (L < 25)) & (px < .7), np.minimum(near, px), near)
    d = np.maximum(d, np.where((c[:, 0] >= c[:, 2]) & (Y < 640), .035 + .11 * clump ** 3, 0))  # single tufts on the bare ground
    ok = np.nonzero((near < 1e8) & (dice < np.minimum(d * 1.5, 1)))[0]; ok = ok[np.argsort(near[ok])][:most]
    for i in ok:
        for s in ([0] if kind[i] < 4 else []) + ([1, 2] if bush[i] < .10 + .5 * clump[i] ** 2 else []):
            q = np.random.default_rng(int(i) * 4 + s); x, y = X[i] + (0 if s == 0 else q.uniform(-2.5, 2.5)), Y[i] + (0 if s == 0 else q.uniform(-2.5, 2.5)); z = ground(x, y)
            if z is None: continue
            t = turn[i] + s; k = q.uniform(.85, 1.2) if s == 0 else .45 + 1.1 * q.random() ** 2; a, b = math.cos(t) * k, math.sin(t) * k; col = c[i] ** 2.2 * (2.1 if s == 0 else 1.6) * q.uniform(.85, 1.15); sx = sy = 0.
            if s == 0:
                e, w = ground(x + 2, y), ground(x, y + 2)
                if e is None or w is None: continue
                sx, sy = np.clip([(e - z) / 2, (w - z) / 2], -.6, .6)
            out.append((int(kind[i]) if s == 0 else 4 + int(q.integers(0, 3)), np.array([[a, -b, 0, x], [b, a, 0, y], [sx * a + sy * b, -sx * b + sy * a, k, z]]), np.clip(col, .02, .5)))
    return out

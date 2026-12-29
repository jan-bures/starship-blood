"""paint_hull.py - paints the unrolled stainless hulls (u = azimuth 0..360, v = height). Writes colour, ORM (R height, G roughness, B metallic).
usage: paint_hull.py booster|ship|nose outdir [px_per_m]"""
import sys, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
which, out = sys.argv[1], sys.argv[2]; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 150.
CIRC = 2 * np.pi * 4.5; rng = np.random.default_rng({'booster': 21, 'ship': 39, 'nose': 7}[which])
cfg = {'booster': dict(z0=2.75, z1=69.3, seam0=4.95, ring=(69.3 - 4.95) / 35), 'ship': dict(z0=0., z1=38.4, seam0=0., ring=38.4 / 21), 'nose': dict(z0=38.4, z1=52.1, seam0=38.4, ring=2.74)}[which]
W, H = int(round(CIRC * ppm / 8)) * 8, int(round((cfg['z1'] - cfg['z0']) * ppm)); print(W, H)
x = ((np.arange(W, dtype=np.float32) + .5) / W * CIRC)[None, :]; z = (cfg['z1'] - (np.arange(H, dtype=np.float32) + .5) / ppm)[:, None]
def az(d): return (d % 360) / 360 * CIRC
def fbm(w, h, sx, sy, octs=4, seed=0):
    """tileable-in-x value noise, feature size sx, sy metres, range approx -1..1"""
    r = np.random.default_rng(seed); a = np.zeros((h, w), np.float32); amp = 1.; tot = 0
    for o in range(octs):
        nx, ny = max(2, int(round(CIRC / sx * 2 ** o))), max(2, int(round(h / ppm / sy * 2 ** o))); nx, ny = min(nx, w), min(ny, h)
        g = r.normal(size=(ny + 3, nx + 4)).astype(np.float32); g[:, nx:] = g[:, :4]; g = gaussian_filter(g, .5, mode='nearest')
        xi = np.arange(w) / w * nx; yi = np.arange(h) / h * ny; x0 = xi.astype(int); y0 = yi.astype(int); fx = (xi - x0).astype(np.float32); fy = (yi - y0).astype(np.float32); fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
        top = g[y0][:, x0] * (1 - fx) + g[y0][:, x0 + 1] * fx; bot = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x0 + 1] * fx; a += amp * (top * (1 - fy[:, None]) + bot * fy[:, None]); tot += amp; amp *= .55
    return a / tot * 1.6
def soft(d, r, e): return np.clip((r - np.abs(d)) / e + .5, 0, 1)
px = 1 / ppm
tone = np.ones((H, W), np.float32); rough = np.full((H, W), .185, np.float32); hgt = np.zeros((H, W), np.float32); metal = np.ones((H, W), np.float32)
brown = np.zeros((H, W), np.float32)  # weld heat tint
dark = np.zeros((H, W), np.float32)   # soot / dirt
paint = np.zeros((H, W), np.float32)  # matte black paint
# rings: each course has its own reflectivity
ring = np.floor((z - cfg['seam0']) / cfg['ring']).astype(int); nr = ring.max() - ring.min() + 1; rt = rng.normal(0, 1, nr + 2)[(ring - ring.min())]; tone *= 1 + .03 * rt; rough += .016 * rng.normal(0, 1, nr + 2)[(ring - ring.min())]
# mill finish: long horizontal grain, cloudy bands and vertical water marks
tone *= 1 + .035 * fbm(W, H, 5., .12, 3, 1); rough += .035 * fbm(W, H, 3., .9, 4, 2); rough += .012 * fbm(W, H, 1.2, .02, 2, 3)
streak = fbm(W, H, .16, 9., 4, 4); s2 = np.clip(fbm(W, H, .07, 6., 3, 5) - .35, 0, 1) * np.clip(fbm(W, H, 2.2, 5., 3, 6) + .35, 0, 1); tone *= 1 - .045 * np.clip(streak, 0, 1) - .13 * s2; rough += .05 * np.clip(streak, -.5, 1) + .1 * s2
blotch = np.clip(fbm(W, H, 1.3, 1.6, 5, 7) - .45, 0, 1); rough += (.05 if which == 'booster' else .16) * blotch; tone *= 1 - .07 * blotch
fing = np.clip(fbm(W, H, .5, .5, 5, 8) - .62, 0, 1); rough += (.05 if which == 'booster' else .22) * fing
if which != 'nose':
    # stringer spot welds: vertical dotted columns
    nc = int(round(CIRC / .205)); cw = CIRC / nc; ci = np.floor(x / cw).astype(int); du = x - (ci + .5) * cw; dz = .104
    zl = (z - cfg['seam0']) % cfg['ring']; ri = ((z - cfg['z0']) / dz).astype(int); dv = (z - cfg['z0']) - (ri + .5) * dz; inside = (zl > .07) & (zl < cfg['ring'] - .07)
    k = np.random.default_rng(3).random((ri.max() + 2, nc)).astype(np.float32); ksel = k[ri[:, 0]][:, ci[0]]; dot = soft(du, .0075, px * 1.2) * soft(dv, .019, px * 1.4) * inside * (.45 + .55 * ksel) * (ksel > .04)
    brown += .85 * dot; hgt -= .30 * dot
    halo = np.exp(-(du / .022) ** 2) * inside; brown += .06 * halo * (.4 + .6 * k[:, ci[0]].mean(0)[None, :])
    hgt += .16 * np.cos(2 * np.pi * du / cw) * np.clip(zl / .18, 0, 1) * np.clip((cfg['ring'] - zl) / .18, 0, 1)  # pillowing between stringers
# circumferential welds
d = (z - cfg['seam0'] + cfg['ring'] / 2) % cfg['ring'] - cfg['ring'] / 2; wob = .004 * fbm(W, 4, .4, 1, 2, 9)[0:1]
w1 = soft(d + wob, .0075, px * 1.5); brown += .75 * w1 * (.7 + .3 * fbm(W, 4, .3, 1, 3, 10)[0:1]); hgt += .55 * w1; brown += .10 * np.exp(-(d / .035) ** 2); rough += .10 * np.exp(-(d / .05) ** 2)
def box(xc, zc, w, h, e=.004):  # soft rectangle mask, returned with its slice
    xs = [xc - w / 2 - .03, xc + w / 2 + .03]; j0, j1 = int(np.floor(xs[0] * ppm)), int(np.ceil(xs[1] * ppm)); idx = np.arange(j0, j1) % W; X = (np.arange(j0, j1) + .5) / ppm; i0, i1 = max(0, int((cfg['z1'] - zc - h / 2 - .03) * ppm)), min(H, int((cfg['z1'] - zc + h / 2 + .03) * ppm)); Z = z[i0:i1, 0]
    return i0, i1, idx, X, Z, soft(X - xc, w / 2, e)[None, :] * soft(Z - zc, h / 2, e)[:, None]
def add(a, i0, i1, idx, m): a[np.ix_(range(i0, i1), idx)] += m
def zigzag(xc, za, zb, w=.115, per=.098):  # closure strip: two columns of saw-tooth welds
    i0, i1, idx, X, Z, _ = box(xc, (za + zb) / 2, .34, zb - za); 
    for s in (-1, 1):
        c = xc + s * .075; tri = np.abs(((Z - za) / per) % 1 * 2 - 1) - .5; m = soft(X[None, :] - (c + s * tri[:, None] * w * .85), .0095, px * 1.6) * ((Z > za + .05) & (Z < zb - .05))[:, None]; add(brown, i0, i1, idx, .95 * m); add(hgt, i0, i1, idx, .35 * m)
    m = soft(X - xc, .006, px * 1.5)[None, :] * np.ones((len(Z), 1), np.float32); add(brown, i0, i1, idx, .35 * m); add(hgt, i0, i1, idx, .3 * m)
if which != 'nose':
    base = {'booster': [2, 178, 300], 'ship': [168, 200]}[which]
    for r in range(nr):
        za = cfg['seam0'] + r * cfg['ring']; zb = za + cfg['ring']
        if zb > cfg['z1'] + .1 or za < cfg['z0'] - .01: continue
        for b in base: zigzag(az(b + rng.uniform(-9, 9) + (r % 3) * 7), za, zb)
def dashrow(zc, l=.085, gap=.205, h=.013, a0=0, a1=360, p=.9):  # horizontal dash welds on stringer pitch
    n = int((a1 - a0) / 360 * CIRC / gap)
    for i in range(n):
        if rng.random() > p: continue
        i0, i1, idx, X, Z, m = box(az(a0) + (i + .5) * gap, zc, l, h); add(brown, i0, i1, idx, .8 * m); add(hgt, i0, i1, idx, .15 * m)
def ringdash(ac, zc, R, n, l=.07, h=.016, k=1.):
    for i in range(n):
        t = 2 * np.pi * i / n; i0, i1, idx, X, Z, _ = box(az(ac), zc, 2 * R + .2, 2 * R + .2); break
    xx = X[None, :] - (az(ac) if az(ac) >= X[0] - 1 else az(ac) + CIRC); zz = Z[:, None] - zc; rr = np.hypot(xx, zz); th = np.arctan2(zz, xx); q = (th / (2 * np.pi) * n) % 1 - .5; m = soft(rr - R, h, px * 1.5) * soft(q, l * n / (4 * np.pi * R), .05); add(brown, i0, i1, idx, .85 * k * m); add(hgt, i0, i1, idx, .3 * k * m)
def patch(poly, val, arr, e=.03, noise=0., seed=0):  # polygon in (azimuth degrees, z) painted into arr
    from PIL import ImageDraw
    a = [(p[0] / 360 * W, (cfg['z1'] - p[1]) * ppm) for p in poly]; xs = [p[0] for p in a]; ys = [p[1] for p in a]; x0, x1, y0, y1 = int(min(xs)) - 30, int(max(xs)) + 30, max(0, int(min(ys)) - 30), min(H, int(max(ys)) + 30)
    if y1 <= y0: return
    im = Image.new('L', (x1 - x0, y1 - y0)); ImageDraw.Draw(im).polygon([(p[0] - x0, p[1] - y0) for p in a], fill=255); m = gaussian_filter(np.asarray(im, np.float32) / 255, e * ppm); 
    if noise: m = np.clip(m * (1 + noise * gaussian_filter(np.random.default_rng(seed).normal(size=m.shape).astype(np.float32), 9) * 12), 0, 1)
    idx = np.arange(x0, x1) % W; arr[np.ix_(range(y0, y1), idx)] = np.maximum(arr[np.ix_(range(y0, y1), idx)], m * val)
if which == 'booster':
    for zc in (68.3, 68.62, 67.1, 48.2, 46.15, 45.6, 14.55, 15.25, 7.0, 9.1, 5.35): dashrow(zc)
    for a in (0, 90, 270):
        for R, n in ((.78, 40), (.95, 44)): ringdash(a, 65.35, R, n)
        for k in range(1, 7):
            for s in (-1, 1):
                for j in range(9):
                    i0, i1, idx, X, Z, m = box(az(a) + s * (1.0 + k * .16), 65.35 + (j - 4) * .2, .016, .1); add(brown, i0, i1, idx, .8 * m)
        patch([(a - 9, 64.6), (a + 9, 64.6), (a + 8, 62.9), (a - 8, 62.9)], 0.45, dark, .15, .15, a)
    for a, zc in ((187, 66.05), (270, 53.6), (90, 53.6)): ringdash(a, zc, .36, 14, .1); ringdash(a, zc, .47, 14, .09)
    for a in (221.5, 239.5, 258.5, 278.7): ringdash(a, 45.95, .40, 26, .045, .008, .5); ringdash(a, 45.95, .49, 30, .045, .008, .4)
    for a, zc, R in ((0, 50.07, .52), (0, 50.07, .64), (323.6, 8.0, .80), (323.6, 8.0, .92), (128, 8.0, .80), (128, 8.0, .92)): ringdash(a, zc, R, int(R * 44))
    for a, zc in ((0, 67.8), (90, 67.8), (270, 67.8), (171, 67.8), (208, 67.0)):
        for sx in (-1, 1):
            for sz in (-1, 0, 1):
                i0, i1, idx, X, Z, m = box(az(a) + sx * .37, zc + sz * .2, .016, .09); add(brown, i0, i1, idx, .8 * m); i0, i1, idx, X, Z, m = box(az(a) + sz * .2, zc + sx * .37, .09, .016); add(brown, i0, i1, idx, .8 * m)
    patch([(176, 68.2), (185, 68.2), (185, 65), (176, 65)], .55, dark, .1, .4, 3)
    dark += .30 * np.clip((66.5 + 1.8 * fbm(W, 4, 1.2, 1, 3, 12)[0:1] - 69.3 + (z - 67.0)) / 1.4, 0, 1) * .6; dark += .22 * np.clip((8.5 - z + 1.2 * fbm(W, 4, .5, 1, 4, 13)[0:1]) / 4, 0, 1)
    frost = np.clip((z - 47) / 1.0, 0, 1) * np.clip((48.6 - z) / .6, 0, 1); rough += .05 * frost
elif which == 'ship':
    for zc in (37.9, 37.84, 36.2, 32.6, 32.55, 30.95, 28.0, 25.9, 23.1, 21.75, 21.7, 19.6, 16.2, 12.6, 9.9, 7.2, 6.3, 6.25, 3.75, 3.70, 3.05, 3.0, 2.3, 2.25, 1.55, 1.5, .85, .8, .3): dashrow(zc)
    # dense weld pattern on the aft skirt
    n2 = int(round(CIRC / .0985)); c2 = CIRC / n2; i2 = np.floor(x / c2).astype(int); d2 = x - (i2 + .5) * c2; pit = .061; r2 = np.floor(z / pit).astype(int); v2 = z - (r2 + .5) * pit; k2 = np.random.default_rng(5).random((r2.max() + 2, n2)).astype(np.float32)[r2[:, 0]][:, i2[0]]; low = (z < 3.9) & (z > .12) & (k2 > .05); m2 = soft(d2, .0062, px * 1.2) * soft(v2, .0165, px * 1.2) * low; brown += .95 * m2 * (.6 + .4 * k2); hgt -= .25 * m2; brown += .10 * np.exp(-(d2 / .02) ** 2) * (z < 3.9); tone *= 1 - .05 * (z < 3.9)
    hc = (np.floor(x / c2).astype(int) % 2 == 0)
    for zc in np.arange(.55, 3.8, .37): m3 = soft(np.abs(d2) - .030, .013, px * 1.2) * soft(z - zc, .0065, px * 1.2) * hc; brown += .8 * m3
    def dpoly(ac, zc, pts, l=.07, gap=.115, h=.013):  # short weld dashes along a closed outline in metres
        for k in range(len(pts)):
            (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % len(pts)]; L = np.hypot(x1 - x0, y1 - y0); n = max(1, int(round(L / gap)))
            for i in range(n):
                t = (i + .5) / n; cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; ux, uy = (x1 - x0) / L, (y1 - y0) / L; i0, i1, idx, X, Z, _ = box(az(ac) + cx, zc + cy, .16, .16); xx = X[None, :] - (az(ac) + cx); zz = Z[:, None] - zc - cy; m = soft(xx * ux + zz * uy, l / 2, px * 1.4) * soft(-xx * uy + zz * ux, h / 2, px * 1.4); add(brown, i0, i1, idx, .85 * m); add(hgt, i0, i1, idx, .25 * m)
    octo = lambda w, h, c: [(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)]
    ngon = lambda r, n=8: [(r * np.cos((i + .5) * 2 * np.pi / n), r * np.sin((i + .5) * 2 * np.pi / n)) for i in range(n)]
    for s in (-1, 1):  # forward thruster pairs
        for k in (.10, .20): dpoly(180 + s * 35.6, 30.17, octo(1.86 + 2 * k, .92 + 2 * k, .22 + .4 * k))
        for o in (29.3, 42.0): ringdash(180 + s * o, 30.17, .29, 18, .06); ringdash(180 + s * o, 30.17, .36, 22, .06)
    for k in (.09, .18): dpoly(223.4, 21.2, octo(1.26 + 2 * k, .74 + 2 * k, .19 + .4 * k)); dpoly(122.5, 21.26, octo(.62 + 2 * k, .62 + 2 * k, .17 + .4 * k))
    ringdash(220.2, 21.2, .28, 18, .06)
    for a, zc, r in ((136.3, 24.62, .33), (223.7, 8.32, .34)):
        for k in (1.48, 1.74, 1.98, 2.22): dpoly(a, zc, ngon(r * k), .06, .098)
    for a, zc, r in ((184.8, 33.71, .46), (141.5, 33.52, .60), (218.5, 33.52, .60), (140.2, 3.51, .67), (219.8, 3.51, .67)): ringdash(a, zc, r, int(r * 46), .07); ringdash(a, zc, r + .08, int(r * 50), .07)
    for s in (-1, 1):
        zigzag(az(180 + s * 59.3), 19.0, 30.4); zigzag(az(180 + s * 59.3), 8.2, 12.8); dpoly(180 + s * 30.8, 40.21 if False else 37.2, octo(.9, .5, .1), .05, .1)
    patch([(172, 3.8), (188, 3.8), (188, 0), (172, 0)], .3, dark, .1, .4, 3); dark += .25 * np.clip((2.4 - z + .8 * fbm(W, 4, .5, 1, 4, 13)[0:1]) / 2.4, 0, 1)
    for a in (147, 213): patch([(a - 14, 26.4), (a + 14, 26.4), (a + 11, 23.6), (a - 11, 23.6)], .22, dark, .3, .5, a)
else:
    for g in range(18):  # nose gores with double weld lines
        i0, i1, idx, X, Z, m = box(az(20 * g + 6), 45, .016, 14); add(brown, i0, i1, idx, .7 * m); add(hgt, i0, i1, idx, .5 * m); i0, i1, idx, X, Z, m = box(az(20 * g + 6), 45, .12, 14); add(brown, i0, i1, idx, .06 * m)
    for zc in np.arange(38.8, 52, .52): dashrow(zc, .1, .3, .012, p=.8)
    for a in (149.2, 210.8):
        for r, n in ((.62, 26), (.72, 30)): ringdash(a, 40.21, r, n)
    for zc in (39.35, 40.0, 41.6, 42.8, 44.6):  # rectangular weld groups of the frames behind the skin
        for k in range(9):
            for dx in (-.16, .16):
                i0, i1, idx, X, Z, m = box(az(118 + k * 15.5) + dx, zc, .014, .30); add(brown, i0, i1, idx, .6 * m)
scr = np.clip(fbm(W, H, .9, .05, 2, 14) - 1.15, 0, 1); rough += .15 * scr
# compose
brown = np.clip(brown, 0, 1)[..., None]; dark = np.clip(dark, 0, 1)[..., None]; paint = np.clip(paint, 0, 1)[..., None]
base = np.array([.605, .588, .562], np.float32) * np.clip(tone, .6, 1.25)[..., None]; warm = fbm(W, H, 4., 3., 3, 15)[..., None]; base *= 1 + np.array([.018, .002, -.022], np.float32) * warm
tint = np.array([.115, .066, .034], np.float32); base = base * (1 - .86 * brown) + tint * .86 * brown; base = base * (1 - .82 * dark) + np.array([.055, .05, .047], np.float32) * .82 * dark
pcol = np.array([.0165, .017, .0185], np.float32) * (1 + .3 * fbm(W, H, .4, .7, 4, 16)[..., None]); base = base * (1 - paint) + pcol * paint
rough = np.clip(rough + .22 * brown[..., 0] + .10 * dark[..., 0], .13, .8) * (1 - paint[..., 0]) + (.47 + .05 * fbm(W, H, .4, .7, 3, 17)) * paint[..., 0]; metal = np.clip(1 - paint[..., 0], 0, 1); hgt = np.clip(.5 + .42 * hgt, 0, 1)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)
col = (srgb(np.clip(base, 0, 1)) * 255 + .5).astype(np.uint8); orm = (np.stack([hgt, rough, metal], -1) * 255 + rng.random((H, W, 1), np.float32)).clip(0, 255).astype(np.uint8)
Image.fromarray(col).save(f'{out}/{which}_col.png', compress_level=3); Image.fromarray(orm).save(f'{out}/{which}_orm.png', compress_level=3); print('ok', which)

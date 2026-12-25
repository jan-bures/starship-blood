# South Texas and the sea off it with its small clouds, sharp, for the shots from the climb to the staging: Copernicus Sentinel-2 from Microsoft's Planetary Computer.
# Two passes: the coast on the clear 10 April 2025, the open sea on 20 August 2025. python gulf_hi.py [--keep DIR]   writes data/gulfhi.jpg (23.7 to 26.9 north, 99.04 to 93.6 west).
# Where both end, the wide picture (gulf.jpg) goes on. The glint of the sun is taken out: the film makes its own. --keep holds the raw pictures for another run.
import concurrent.futures as cf, io, json, os, sys, urllib.request
import numpy as np
from PIL import Image
from scipy import ndimage as nd
Image.MAX_IMAGE_PIXELS = None
api = 'https://planetarycomputer.microsoft.com/api/'; X0, X1, Y0, Y1 = -99.04, -93.6, 23.7, 26.9; NX, NY, px = 16, 10, 816; W, H = NX * px, NY * px
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'); keep = sys.argv[sys.argv.index('--keep') + 1] if '--keep' in sys.argv else None
def day(date, cols):
    f = keep and os.path.join(keep, f's2_{date}.npy')
    if f and os.path.exists(f): return np.load(f)
    q = {'collections': ['sentinel-2-l2a'], 'bbox': [X0, Y0, X1, Y1], 'datetime': f'{date}T00:00:00Z/{date}T23:59:59Z', 'limit': 200}
    F = json.load(urllib.request.urlopen(urllib.request.Request(api + 'stac/v1/search', json.dumps(q).encode(), {'content-type': 'application/json'}), timeout=60))['features']; out = np.zeros((H, W, 3), np.uint8)
    def one(a):
        i, j = a; x0, x1 = (X0 + (X1 - X0) * (i + k) / NX for k in (0, 1)); y1, y0 = (Y1 - (Y1 - Y0) * (j + k) / NY for k in (0, 1)); r = np.zeros((px, px, 3), np.uint8)
        for f in F:
            a0, b0, a1, b1 = f['bbox']
            if a0 > x1 or a1 < x0 or b0 > y1 or b1 < y0: continue
            if (r.max(2) > 0).mean() > .999: break
            u = api + f"data/v1/item/bbox/{x0},{y0},{x1},{y1}/{px}x{px}.png?collection=sentinel-2-l2a&item={f['id']}&assets=B04&assets=B03&assets=B02&rescale=1000,11500&color_formula=gamma+RGB+2.2&nodata=0&resampling=bilinear"
            for _ in range(4):
                try: g = np.array(Image.open(io.BytesIO(urllib.request.urlopen(u, timeout=120).read())).convert('RGBA')); break
                except Exception as e: g = None; err = str(e)
            if g is None: print(i, j, err); continue
            m = (g[..., 3] > 0) & (r.max(2) == 0); r[m] = np.maximum(g[m][:, :3], 1)
        out[j * px:(j + 1) * px, i * px:(i + 1) * px] = r
    with cf.ThreadPoolExecutor(8) as p: list(p.map(one, [(i, j) for j in range(NY) for i in cols]))
    print(date, len(F), 'scenes, covered', round(float((out.max(2) > 0).mean()), 3), flush=True)
    if f: np.save(f, out)
    return out
lin = lambda v: (v.astype(np.float32) / 255) ** 2.2; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); wide = lambda a: nd.zoom(a, 16, order=1)[:H, :W]; aim = np.array([.010, .026, .055], np.float32)
def edge(ok, soft): return nd.zoom(ss(0, 1, np.clip((nd.distance_transform_edt(np.pad(ok[::8, ::8], 1, mode='edge'))[1:-1, 1:-1] * 8 - 60) / soft, 0, 1)).astype(np.float32), 8, order=1)[:H, :W, None]
# the wide picture, without its haze
g = Image.open(D + '/gulf.jpg'); gw, gh = g.size; g = lin(np.asarray(g.crop((int((X0 + 103) / 30 * gw), int((34 - Y1) / 20 * gh), int((X1 + 103) / 30 * gw), int((34 - Y0) / 20 * gh))).resize((W, H), 3))); hz = np.array([.055, .075, .115], np.float32) * .8; o = aim + (1 - aim) * np.clip((g - hz) / (1 - hz), 0, 1); del g
# the coast: land as it is, water by its own colour near the shore and the common blue farther out
raw = day('2025-04-10', range(0, 12)); ok = raw.max(2) > 0; a = lin(raw); del raw; s = a[::16, ::16]; blue = nd.gaussian_filter((((s[..., 2] - s[..., 0] > .012) & (s.mean(2) < .13)) | ~ok[::16, ::16]).astype(np.float32), 3)
lab, n = nd.label(blue > .5); big = np.isin(lab, 1 + np.flatnonzero(nd.sum(np.ones_like(lab), lab, range(1, n + 1)) > 9000)) if n else blue > 2
# the open sea is all that lies seawards of the outer beach, also where the glint of the sun turns it brown
seen, n2 = nd.label((blue > .5) & ok[::16, ::16])
if n2: outer = nd.binary_opening(seen == 1 + int(np.argmax(nd.sum(np.ones_like(seen), seen, range(1, n2 + 1)))), iterations=6); first = nd.median_filter(np.where(outer.any(1), outer.argmax(1), 10 ** 6), 61, mode='nearest'); big |= np.arange(big.shape[1])[None] >= first[:, None]
off = nd.distance_transform_edt(big) * 16 * 42 / 1000
k = wide(nd.gaussian_filter(big.astype(np.float32), 1.5))[..., None]; far = wide(ss(3, 24, off).astype(np.float32))[..., None]; w = a * np.array([.55, .62, .72], np.float32); w = np.clip(w - np.clip(a[..., :1] * .62 - .010, 0, None) * np.clip(far * 3, 0, 1), .004, 1); w = w * (1 - far) + aim * far; a = a * (1 - k) + w * k; m = edge(ok, 500); o = a * m + o * (1 - m); del a, w, k, far, m
# the open sea: what is dark around each place is its water
raw = day('2025-08-20', range(6, 16)); ok = raw.max(2) > 0; a = lin(raw); del raw; s, q = a[::16, ::16], ok[::16, ::16]; l = s.mean(2)
lo = nd.generic_filter(np.where(q, l, np.nan), lambda v: np.nanpercentile(v, 30) if np.isfinite(v).any() else np.nan, size=11, mode='nearest'); dark = q & (l < lo * 1.35 + .004); w = nd.gaussian_filter(dark.astype(np.float32), 5) + 1e-4
sea = np.stack([wide(nd.gaussian_filter(np.where(dark, s[..., i], 0), 5) / w) for i in range(3)], 2); d = a - sea; e = np.clip(d.mean(2, keepdims=True) / .09, 0, 1); d = np.where(d > 0, d * e * e * (3 - 2 * e), d)  # only a little brighter than the water: glint
b = np.clip(aim + np.where(d > 0, d * (1 - aim) / np.maximum(1 - sea, .2), d * .35), .002, 1); del a, d, e, sea; m = edge(ok, 900); o = b * m + o * (1 - m)
o = (np.clip(o, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8); Image.fromarray(o).resize((10240, 6400), Image.LANCZOS).save(D + '/gulfhi.jpg', quality=93)  # the picture reader takes at most 67 million pixels
print('gulfhi', o.shape)
if keep: Image.fromarray(o[::8, ::8]).save(os.path.join(keep, 'gulfhi_small.jpg'))

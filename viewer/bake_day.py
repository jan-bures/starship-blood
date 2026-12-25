# bake_day.py - light probe and visible sky of the viewer from the panoramas that src/pano.py renders, and the aerial photographs of the ground (run: python viewer/bake_day.py PANODIR)
import numpy as np, math, os, subprocess, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = sys.argv[1]
def exr(f, w, h):
    b = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f'{P}/{f}', '-f', 'rawvideo', '-pix_fmt', 'gbrapf32le', '-'], stdout=subprocess.PIPE, check=True).stdout; a = np.frombuffer(b, np.float32).reshape(4, h, w); return np.roll(np.stack([a[2], a[0], a[1]], -1), -w // 4, axis=1)   # column u then means azimuth 180 - 360 u
def dirs(h, w):
    el = (0.5 - (np.arange(h) + .5) / h) * math.pi; az = math.pi - (np.arange(w) + .5) / w * 2 * math.pi; return el, np.stack([np.cos(el)[:, None] * np.cos(az)[None], np.cos(el)[:, None] * np.sin(az)[None], np.repeat(np.sin(el)[:, None], w, 1)], -1), (math.pi / h) * (2 * math.pi / w) * np.cos(el)[:, None]
S = exr('sky_lin.exr', 2048, 1024); F = exr('sun_lin.exr', 8192, 4096); el, D, dO = dirs(4096, 8192); lum = F.sum(-1); y, x = np.unravel_index(lum.argmax(), lum.shape); near = (D @ D[y, x]) > math.cos(math.radians(1.2)); d = (D * (lum * near)[..., None]).sum((0, 1)); d /= np.linalg.norm(d)
sun = ((F - np.median(F[near], 0)) * dO[..., None])[near].sum(0); print('sun dir', d.round(4).tolist(), 'el', round(math.degrees(math.asin(d[2])), 2), 'irradiance', sun.round(3).tolist())
el, D, dO = dirs(1024, 2048); up = el > 0; sky = (S * (dO * np.maximum(D[..., 2], 0))[..., None])[up].sum((0, 1)); print('sky irradiance', sky.round(3).tolist(), 'max', float(S.max()))
E = sky + sun * d[2]; g = E * np.array([.30, .265, .215]) / math.pi; t = np.clip(-el / math.radians(16), 0, 1)[:, None, None]; hz = S[(el > 0) & (el < math.radians(2))].mean((0, 1)); L = np.where(up[:, None, None], S, g * (.42 + .58 * t) + hz * .30 * (1 - t))
q = L.reshape(512, 2, 1024, 2, 3).mean((1, 3)); m = 8.; Image.fromarray((np.clip(q / m, 0, 1) ** (1 / 2.4) * 255 + .5).astype(np.uint8)).save(R + '/viewer/assets/env.webp', quality=92, method=6); print('env max', float(q.max()), 'ground', g.round(3).tolist())
v = np.roll(np.asarray(Image.open(P + '/sky_disp.png').convert('RGB')), -512, axis=1)[:512 + 45].copy(); hrow = int(np.argmin(np.abs(el - math.radians(.4)))); v[hrow:] = v[hrow]; Image.fromarray(v).resize((3072, 835), Image.LANCZOS).save(R + '/viewer/assets/sky.webp', quality=84, method=6)
for n, k in (('near3', 2048), ('mid2', 1536)): Image.open(f'{R}/flight/data/{n}.jpg').resize((k, k), Image.LANCZOS).save(f'{R}/viewer/assets/{n}.webp', quality=70, method=6)

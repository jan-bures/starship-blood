# bake_sky.py - light probe and visible sky for the browser viewer, matching the Blender world (run: python viewer/bake_sky.py)
import numpy as np, math, os
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def hdr(p):
    b = open(p, 'rb').read(); i = b.index(b'\n\n') + 2; j = b.index(b'\n', i); d = b[i:j].split(); H, W = int(d[1]), int(d[3]); a = np.frombuffer(b, np.uint8, offset=j + 1); o = np.zeros((H, 4, W), np.uint8); k = 0
    for y in range(H):
        k += 4
        for c in range(4):
            x = 0
            while x < W:
                n = int(a[k]); k += 1
                if n > 128: n -= 128; o[y, c, x:x + n] = a[k]; k += 1
                else: o[y, c, x:x + n] = a[k:k + n]; k += n
                x += n
    e = np.ldexp(1.0, o[:, 3].astype(int) - 136); return np.stack([o[:, c] * e for c in range(3)], -1).astype(np.float32)
def shift(a, rot): return np.roll(a, int(round(rot / 360 * a.shape[1])), axis=1)   # column u then means azimuth 180 - 360 u
def down(a, h):
    k = a.shape[0] // h; return a[:h * k, :2 * h * k].reshape(h, k, 2 * h, k, 3).mean((1, 3))
L = shift(hdr(R + '/textures/hdri/kloofendal_43d_clear_puresky_4k.hdr'), 17); H, W, _ = L.shape
el = (0.5 - (np.arange(H) + .5) / H) * math.pi; az = math.pi - (np.arange(W) + .5) / W * 2 * math.pi; dO = (math.pi / H) * (2 * math.pi / W) * np.cos(el)[:, None]
lum = L @ np.array([.2126, .7152, .0722]); y, x = np.unravel_index(lum.argmax(), lum.shape); sd = np.array([math.cos(el[y]) * math.cos(az[x]), math.cos(el[y]) * math.sin(az[x]), math.sin(el[y])])
D = np.stack([np.cos(el)[:, None] * np.cos(az)[None], np.cos(el)[:, None] * np.sin(az)[None], np.repeat(np.sin(el)[:, None], W, 1)], -1); c = D @ sd; near = c > math.cos(math.radians(2.2)); base = np.median(L[(c > math.cos(math.radians(4))) & ~near], 0)
sun = ((L - base) * dO[..., None])[near].sum(0); print('sun dir', sd.round(4), 'az', math.degrees(math.atan2(sd[1], sd[0])) % 360, 'el', math.degrees(math.asin(sd[2])), 'irradiance', sun.round(3))
S = L.copy(); S[near] = base; up = el[:, None] > 0; sky = (S * (dO * np.maximum(D[..., 2], 0))[..., None]).sum((0, 1)); print('sky irradiance', sky.round(3), 'max', S.max())
# lower half: sunlit pad and mud flats as seen from the vehicle
E = sky + sun * sd[2]; alb = np.array([.285, .262, .228]); g = E * alb / math.pi; t = np.clip(-el / math.radians(16), 0, 1)[:, None, None]; hz = np.array([.56, .72, .90]) * .8
S = np.where(up[..., None], S, g * (.42 + .58 * t) + hz * .30 * (1 - t))
P = down(S.astype(np.float32), 512); m = 8.0; q = np.clip(np.clip(P, 0, m) / m, 0, 1) ** (1 / 2.4); Image.fromarray((q * 255 + .5).astype(np.uint8)).save(R + '/viewer/assets/env.webp', quality=92, method=6); print('env max', P.max(), 'ground', g)
# visible sky: gradient plus clouds, already display-referred (Khronos PBR neutral)
C = down(shift(hdr(R + '/textures/hdri/kloofendal_48d_partly_cloudy_puresky_4k.hdr'), 38), 2048); h, w, _ = C.shape; e = np.sin((0.5 - (np.arange(h) + .5) / h) * math.pi)
st = [(-.05, (.52, .70, .88)), (0, (.58, .77, .95)), (.045, (.44, .685, .955)), (.12, (.30, .58, .94)), (.25, (.18, .44, .87)), (.51, (.07, .262, .70)), (.85, (.04, .17, .50))]
G = np.stack([np.interp(e, [s[0] for s in st], [s[1][k] for s in st]) for k in range(3)], -1)[:, None].repeat(w, 1); rg = lambda v, a, b, p, r: p + (r - p) * np.clip((v - a) / (b - a), 0, 1)
mask = rg(C[..., 0] / (C[..., 2] + .001), .56, .98, 0, .85) * rg(e, 0, .06, .25, 1)[:, None]; mask[e < 0] = 0; l = rg(C[..., 1], .25, 1.1, .62, 1.02); cl = np.stack([l * .93, l * .955, l * .99], -1); V = G * (1 - mask[..., None]) + cl * mask[..., None]
def neutral(c):
    s, d = .8 - .04, .15; x = c.min(-1, keepdims=True); off = np.where(x < .08, x - 6.25 * x * x, .04); c = c - off; p = c.max(-1, keepdims=True); dd = 1 - s; n = 1 - dd * dd / (p + dd - s); k = c * n / np.maximum(p, 1e-6); g = 1 - 1 / (d * (p - n) + 1); return np.where(p < s, c, k * (1 - g) + n * g)
V = np.clip(neutral(V), 0, 1); V = np.where(V <= .0031308, V * 12.92, 1.055 * np.maximum(V, 1e-9) ** (1 / 2.4) - .055); Image.fromarray((V[:h // 2 + 90] * 255 + .5).astype(np.uint8)).save(R + '/viewer/assets/sky.webp', quality=88, method=6); print('sky', V[:h // 2 + 90].shape)
# hull maps, reduced
for n, hh in (('booster', 6400), ('ship', 3700), ('nose', 1320)):
    for k, qq in (('col', 80), ('orm', 82)): im = Image.open(f'{R}/textures/hull/{n}_{k}.png'); im.resize((2720, hh), Image.LANCZOS).save(f'{R}/viewer/assets/{n}_{k}.webp', quality=qq, method=6)

# ground24.py - ground of the film from the aerial survey of 14 October 2024 (NAIP, public domain; fetched by fetch_earth.py): near5.jpg (3 km) and mid5.jpg (16 km).
# Takes the haze out, removes cars, plant and the shadows of the towers round the pads, gives water its own colour (the film lets it reflect the sky) and keeps the open sea of the older pictures.
import os, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as I
Image.MAX_IMAGE_PIXELS = None
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'); ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
lin = lambda p: np.where(p < .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4).astype(np.float32)
srgb = lambda o: (np.where(o < .0031308, o * 12.92, 1.055 * np.maximum(o, 1e-9) ** (1 / 2.4) - .055) * 255 + .5).clip(0, 255).astype(np.uint8)
load = lambda f, n: lin(np.asarray(Image.open(f'{D}/{f}').convert('RGB').resize((n, n), Image.LANCZOS)).astype(np.float32) / 255)
SITE = [(-172, 158), (-80, 176), (130, 141), (400, 92), (412, -20), (330, -78), (120, -74), (60, -25), (0, -50), (-60, -78), (-122, -62)]; PARK = [(-68, 176), (-66, 258), (-4, 258), (-2, 172)]
ROAD = [(-420, 40), (-300, 98), (-180, 158), (-92, 184), (0, 180), (178, 148), (400, 108)]; SHADE = [(-318, 174), (-288, 194), (-132, 100), (-150, 56)]
def ground(src, old, dst, m):
    n = Image.open(f'{D}/src24/{src}.png').size[0]; px = m / n; l = load(f'src24/{src}.png', n); o = load(old, n); has = I.gaussian_filter(I.binary_erosion(l.sum(2) > 0, iterations=int(120 / px), border_value=1).astype(np.float32), 60 / px)[..., None]
    at = ((np.arange(n) + .5) / n - .5) * m; N, E = np.meshgrid(-at, at, indexing='ij'); coast = 655 + .085 * -N  # metres north and east of the pad
    def area(p, soft): im = Image.new('L', (n, n)); ImageDraw.Draw(im).polygon([((e + m / 2) / px, (m / 2 - q) / px) for e, q in p], fill=255); return I.gaussian_filter(np.asarray(im).astype(np.float32) / 255, soft / px)[..., None]
    if px < 2:
        k = area(SHADE, 3); a, b = int(56 / px), int(26 / px); l = l * (1 - k) + np.roll(l, (-b, a), (0, 1)) * k  # the same strips of land a little further along
        road = Image.new('L', (n, n)); ImageDraw.Draw(road).line([((e + m / 2) / px, (m / 2 - q) / px) for e, q in ROAD], fill=255, width=int(64 / px)); k = I.gaussian_filter(np.asarray(road).astype(np.float32) / 255, 3 / px)[..., None]
        w = slice(int((m / 2 - 320) / px), int((m / 2 + 160) / px)), slice(int((m / 2 - 460) / px), int((m / 2 + 460) / px)); med = l.copy(); med[w] = np.stack([I.percentile_filter(l[w][..., c], 62, size=int(13 / px)) for c in range(3)], 2); l = l * (1 - k) + med * k
        k = np.maximum(area(SITE, 2), area(PARK, 2)); pale = np.array([.52, .50, .40], np.float32) * (1 + .05 * I.gaussian_filter(np.random.default_rng(3).normal(0, 1, (n, n)), 9 / px)[..., None] * 18 / px).clip(.88, 1.1); l = l * (1 - k) + pale * k
    l = np.maximum(0, l - np.array([.020, .021, .017], np.float32)) * np.array([.90, .90, 1.06], np.float32)
    L = l @ np.array([.3, .6, .1], np.float32); bl = lambda a, w: I.gaussian_filter(a, w / px); w1 = max(2.2, 1.1 * px); Lb = bl(L, w1); rough = np.sqrt(np.maximum(0, bl(L * L, w1) - Lb * Lb)) / (Lb + .012); R, G, B = (bl(l[..., i], w1) for i in range(3))
    q = R / (B + .004); lim = .15 if px < 2 else .22; still = ss(lim, lim * .55, rough); wet = still * np.maximum.reduce([ss(1.80, 2.02, q) * ss(1.32, 1.18, G / (R + .001)) * ss(.61, .55, L), ss(.035, .022, Lb), ss(1.75, 1.5, q) * ss(.17, .13, Lb)])
    wet = np.maximum(wet, ss(1.0, 1.12, np.minimum(G, B) / (R + .002))); wet = (ss(.30, .72, bl(wet, 5.)) if px < 2 else ss(.22, .80, bl(wet, 9.))) * (E < coast - 10) * (1 - (ss(260, 230, np.hypot(N - 40, E - 40)) if px < 2 else 0))
    if px < 2: wet = wet * (1 - np.maximum(area(SITE, 6), k)[..., 0])
    shallow = ss(.06, .30, Lb)[..., None]; pool = np.array([.036, .062, .078], np.float32) * (1 - shallow) + np.array([.090, .112, .122], np.float32) * shallow; pool = pool * (.85 + .15 * L / (bl(L, 25) + .005))[..., None]
    own = l * np.array([.62, .84, 1.12], np.float32); pool = pool * .45 + own * .55  # seen from high up the bottom shows through, so banks fade out instead of ending in a line
    l = l * (1 - wet[..., None]) + pool * wet[..., None]; sea = ss(40, 200, E - coast)[..., None]; near = 1 - sea; l = l * near + o * sea; surf = (1 - sea) * ss(-10, 25, E - coast)[..., None]; l = l * (1 - surf) + l * np.array([.72, .80, .82], np.float32) * surf
    l = l * has + o * (1 - has)
    # algae and the older picture at the rim are garish: green stays close to the other two colours on land and in the lagoons
    k = (1 - sea)[..., 0]; lim = np.maximum(l[..., 0], l[..., 2]) * 1.06; l[..., 1] -= np.maximum(0, l[..., 1] - lim) * .85 * k
    Image.fromarray(srgb(l)).save(f'{D}/{dst}.jpg', quality=94); print(dst, 'water', round(float(wet.mean()), 3), flush=True)
if __name__ == '__main__': ground('near24', 'near3.jpg', 'near5', 3072.); ground('mid24', 'mid2.jpg', 'mid5', 16384.)

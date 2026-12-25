# Where plants grow round the pad, from the aerial picture (4096 pixels for 3072 m): python meadow.py near3.jpg ../data/meadow.bin -> 1024 x 1024 x (density, red, green, blue)
import sys, numpy as np
from PIL import Image, ImageFilter
im = Image.open(sys.argv[1]).convert('RGB'); a = np.asarray(im, np.float32) / 255; n = 1024; k = a.shape[0] // n
def small(v): return v.reshape(n, k, n, k, -1).mean((1, 3)).squeeze()
def soft(v, r): return np.asarray(Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
l = a.mean(2); m = small(l); r, g, b = (small(a[..., i]) for i in range(3)); rough = np.sqrt(np.maximum(soft(small(l * l), 2) - soft(m, 2) ** 2, 0)); inner = np.sqrt(np.maximum(small(l * l) - m * m, 0))
step = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0, 1)
sand = step(m, .56, .44); water = np.maximum(step(b - r, -.005, .03), step(.045 - inner - .5 * rough, .0, .02) * step(r - b, .10, .14) * step(m, .44, .5)) # sea and pools are blue or smooth brown
green = step(g - np.maximum(r, b), .0, .05); near = soft(inner * 8, 3) / 8; y_, x_ = np.mgrid[:n, :n]; land = x_ < 684 + .085 * y_; d = sand * (1 - soft(water, 1.5)) * step(near, .012, .024) * land; d = np.maximum(d, green * (1 - step(b - r, .0, .05)) * step(m, .15, .22)); d = soft(d * land, .7) * step(m, .14, .2)
c = np.stack([soft(q, 1.5) for q in (r, g, b)], 2); o = np.concatenate([d[..., None], c], 2); (np.clip(o, 0, 1) * 255 + .5).astype(np.uint8).tofile(sys.argv[2]); Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).save(sys.argv[2] + '.png'); print(d.mean())

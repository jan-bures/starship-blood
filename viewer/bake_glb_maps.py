"""bake_glb_maps.py outdir - JPEG colour, roughness/metal and normal maps of the painted hulls for the portable GLB files."""
import sys, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
here = os.path.dirname(os.path.abspath(__file__)); src = os.path.join(here, '..', 'textures', 'hull'); out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for n in ('booster', 'ship', 'nose'):
    col = Image.open(f'{src}/{n}_col.png').convert('RGB'); orm = Image.open(f'{src}/{n}_orm.png').convert('RGB'); w, h = col.size; W, H = 4096, min(8192, round(h * 4096 / w))
    col.resize((W, H), Image.LANCZOS).save(f'{out}/{n}_col.jpg', quality=90, subsampling=0)
    o = np.asarray(orm.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255; px = 28.274 / W
    dx = (np.roll(o[..., 0], -1, 1) - np.roll(o[..., 0], 1, 1)) * .0045 / (2 * px); dy = np.zeros_like(dx); dy[1:-1] = (o[:-2, :, 0] - o[2:, :, 0]) * .0045 / (2 * px)
    l = np.sqrt(dx * dx + dy * dy + 1); nm = np.stack([-dx / l, -dy / l, 1 / l], -1)
    Image.fromarray(((nm * .5 + .5) * 255 + .5).astype(np.uint8)).save(f'{out}/{n}_nrm.jpg', quality=90, subsampling=0)
    mr = np.asarray(orm.resize((W, H), Image.LANCZOS)).copy(); mr[..., 0] = 255; Image.fromarray(mr).save(f'{out}/{n}_mr.jpg', quality=88, subsampling=0); print(n, W, H)

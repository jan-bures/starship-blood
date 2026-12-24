# env.py - light probe of the page as plain floats for the light bake: env.webp (1024 x 512, 8 * v^2.4) -> assets/env.f32 (256 x 128 rgb)
import numpy as np, os; from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = np.asarray(Image.open(R + '/assets/env.webp').convert('RGB')).astype(np.float64) / 255
a = 8 * a ** 2.4; a = a.reshape(128, 4, 256, 4, 3).mean((1, 3)).astype(np.float32); a.tofile(R + '/assets/env.f32'); print(a.shape, a[:64].mean((0, 1)), a[64:].mean((0, 1)))

"""Takes out noise that changes from frame to frame: every frame becomes the mean of itself and of its neighbours in time, moved to where it shows them.
A neighbour only counts where it looks the same after that, so that edges, glints and things that really change stay as they are.
python calm.py IN.mkv OUT.mp4 [reach=2] [same=7] [grain=1] [crf=15]     needs opencv-python-headless and ffmpeg
With grain=1 the grain of the film is laid over again at the end; pictures of our own renderer have none and take grain=0."""
import subprocess, sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np

src, dst = sys.argv[1:3]
o = dict(a.split('=') for a in sys.argv[3:])
R, SAME, GRAIN = int(o.get('reach', 2)), float(o.get('same', 7)), float(o.get('grain', 1))
W, H = 1920, 1080
GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
cv2.setNumThreads(2)

def eye(a):
    """Brightness for finding the motion: dark parts lifted, noise softened."""
    g = cv2.GaussianBlur(a.astype(np.float32) @ np.array([.114, .587, .299], np.float32), (0, 0), 1.2)
    return (np.sqrt(g / 255) * 255).astype(np.uint8)

def moved(a, ga, b, gb):
    f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(ga, gb, None)
    m = cv2.remap(b.astype(np.float32), GX + f[..., 0], GY + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    d = m - a
    # alike: single pixels may differ by noise, their surroundings may not
    near = np.abs(cv2.GaussianBlur(d, (0, 0), 1.6)).max(2)
    own = np.abs(cv2.blur(np.abs(d), (3, 3))).max(2)
    return m, np.exp(-(near / (SAME * .45)) ** 2 - (own / (SAME * 1.6)) ** 2)

def calm(t):
    win, i = t
    a, ga = win[i]
    a = a.astype(np.float32)
    s, w = a.copy(), np.ones((H, W, 1), np.float32)
    for j, (b, gb) in enumerate(win):
        if j != i:
            m, k = moved(a, ga, b, gb)
            s += m * k[..., None]
            w += k[..., None]
    c = s / w
    if not GRAIN: return np.clip(c + .5, 0, 255).astype(np.uint8).tobytes()
    # the mean takes the grain away with the noise: as much again as `draw_film` lays over
    r = np.random.default_rng(len(win) * 7919 + int(a[::97, ::89].sum()))
    g = r.random((H, W), np.float32) + r.random((H, W), np.float32) - 1
    y = (c @ np.array([.114, .587, .299], np.float32)) / 255
    n = GRAIN * 255 * g * (.009 * (1 - np.abs(2 * y - 1)) + .003) * np.sqrt(1 - 1 / w[..., 0])
    return np.clip(c + n[..., None] + .5, 0, 255).astype(np.uint8).tobytes()

# without these flags the way to RGB and back makes the picture 1.5 of 255 levels darker
EXACT = 'flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp'
inp = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', 'scale=in_color_matrix=bt709:in_range=tv:' + EXACT, '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE)
out = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:' + EXACT + ',format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', o.get('crf', '15'), '-movflags', '+faststart', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', dst], stdin=subprocess.PIPE)
win, jobs, ended, n = [], deque(), False, 0
first = 0  # number of the frame win[0]
with ThreadPoolExecutor(6) as pool:
    t = 0
    while True:
        while not ended and first + len(win) <= t + R:
            b = inp.stdout.read(W * H * 3)
            if len(b) < W * H * 3: ended = True; break
            a = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            win.append((a, eye(a)))
        if t >= first + len(win): break
        while first < t - R: win.pop(0); first += 1
        jobs.append(pool.submit(calm, (list(win), t - first)))
        t += 1
        if len(jobs) > 8: out.stdin.write(jobs.popleft().result()); n += 1
    for j in jobs: out.stdin.write(j.result()); n += 1
out.stdin.close(); out.wait()
print(dst, n, 'frames')

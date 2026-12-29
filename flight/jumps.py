"""jumps.py - looks for single frames that jump inside a shot, tile by tile: python jumps.py out/film b1 b2 ...   Prints the frame, how many of the 16 x 9 tiles jump, by which factor, and where.
Fast gas and cuts of light are found too; what counts is a regular beat or a whole cloud that changes at once."""
import subprocess, sys, glob, tempfile, numpy as np, multiprocessing as mp
W, H, TX, TY = 384, 216, 16, 9
def go(a):
    d, n = a; f = tempfile.NamedTemporaryFile('w', suffix='.txt'); f.write('\n'.join(f"file '{p}'" for p in sorted(glob.glob(f'{d}/{n}_[0-9]*.mp4') or [f'{d}/{n}.mp4']))); f.flush()
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-threads', '2', '-f', 'concat', '-safe', '0', '-i', f.name, '-vf', f'scale={W}:{H}:flags=area', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout, np.uint8).reshape(-1, H, W).astype(np.float32)
    c = np.abs(np.diff(x, axis=0)).reshape(len(x) - 1, TY, H // TY, TX, W // TX).mean((2, 4)); r = []
    for i in range(2, len(c) - 2):
        nb = np.max(c[[i - 2, i - 1, i + 1, i + 2]], 0); s = c[i] > 1.35 * nb + .35
        if s.sum() >= 2: q = np.argwhere(s); r.append(f'{i + 1}({s.sum()}:{float((c[i] / (nb + .1))[s].max()):.1f}@{q[:, 1].min()}-{q[:, 1].max()},{q[:, 0].min()}-{q[:, 0].max()})')
    return f'{n} {len(x)} frames, {len(r)} jumps: ' + ' '.join(r[:30])
if __name__ == '__main__':
    import os; d = os.path.abspath(sys.argv[1])
    with mp.Pool(4) as p:
        for s in p.imap(go, [(d, n) for n in sys.argv[2:]]): print(s, flush=True)

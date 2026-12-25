# Teaches the network that removes noise. python learn.py FOLDER_WITH_NPZ OUT.bin [--hours h] [--wide 32] [--hold b7,i2]
# The network never paints: it only says which neighbours belong together, and the light is their average. That keeps brightness and detail honest.
import sys, os, glob, time, math, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
A = sys.argv; opt = lambda k, d: type(d)(A[A.index('--' + k) + 1]) if '--' + k in A else d
SRC, OUT, HOURS, W0, HOLD = A[1], A[2], opt('hours', 1.), opt('wide', 32), opt('hold', 'b7,i2').split(','); BATCH, SIDE = opt('batch', 12), opt('side', 256); dev = 'cuda' if torch.cuda.is_available() else 'mps'; CU = dev == 'cuda'; torch.backends.cudnn.benchmark = True; torch.set_float32_matmul_precision('high')
BF = not CU or torch.cuda.get_device_capability()[0] >= 8; HALF = torch.bfloat16 if BF else torch.float16; from torch.utils.checkpoint import checkpoint as again; checkpoint = (lambda f, *a, use_reentrant=False: f(*a)) if CU and torch.cuda.get_device_properties(0).total_memory > 12e9 else again
STEPS = [16, 8, 4, 2, 1]; NF = 8

def inputs(x, n):
    # x: light 3, its uncertainty 1, colour 3, normal 3, distance 1, cover 1, roughness 1, metal 1; n: ways per pixel, ways per point
    s, dev_, a, nor, z, p, kind = x[:, :3], x[:, 3:4], x[:, 4:7], x[:, 7:10], x[:, 10:11], x[:, 11:12], x[:, 12:14]
    l = s.mean(1, True); irr = s / (a + .05 * p + 1e-3)
    return torch.cat([torch.log1p(irr), torch.log1p(4 * l), torch.log1p(4 * dev_), a, nor, z * .15, p, kind, torch.ones_like(z) * (torch.log2(n[:, 0] / n[:, 1]) * .25).view(-1, 1, 1, 1)], 1)
def conv(a, b): return nn.Conv2d(a, b, 3, padding=1)
class Net(nn.Module):
    def __init__(s, w=W0):
        super().__init__(); c = [w, w * 3 // 2, w * 2, w * 5 // 2, w * 3]; s.first = conv(16 * 4, c[0]); s.down = nn.ModuleList([conv(c[i], c[i + 1]) for i in range(4)]); s.low = conv(c[4], c[4])
        s.up = nn.ModuleList([conv(c[i + 1] + c[i], c[i]) for i in range(4)]); s.out = conv(c[0], 16 * 4); s.head = nn.Conv2d(16 + 16, NF + 2 * len(STEPS) + 2 + 25, 1); nn.init.zeros_(s.head.weight[-25:]); nn.init.zeros_(s.head.bias[-25:])
    def forward(s, q):
        act = lambda v: F.relu(v); h = act(s.first(F.pixel_unshuffle(q, 2))); k = [h]
        for d in s.down: h = act(d(F.max_pool2d(h, 2))); k.append(h)
        h = act(s.low(h))
        for i in (3, 2, 1, 0): h = act(s.up[i](torch.cat([F.interpolate(h, scale_factor=2, mode='nearest'), k[i]], 1)))
        return s.head(torch.cat([act(F.pixel_shuffle(s.out(h), 2)), q], 1))
def mean(f, v, wide, own, r):
    # average over the 25 neighbours at distance r, weighed by how alike their descriptions are; borders repeat
    h, w = f.shape[2:]; q = torch.cat([f, v], 1); big = F.pad(q, (2 * r,) * 4, mode='replicate'); k = F.softplus(wide); c = f.shape[1]; me = torch.sigmoid(own + 2.); tot = me; out = v * me
    for y in range(5):
        for x in range(5):
            if (y, x) == (2, 2): continue
            n = big[:, :, y * r:y * r + h, x * r:x * r + w]; d = torch.exp(-((n[:, :c] - f) ** 2).sum(1, True) * k); tot = tot + d; out = out + n[:, c:] * d
    return out / (tot + 1e-6)
def last(k, v):
    # the 25 nearest pixels, each with the share that the network gives it: along an edge the pixels that belong together do not look alike
    h, w = v.shape[2:]; k = k - k.amax(1, True); k = torch.exp(k); k = k / k.sum(1, True); big = F.pad(v, (2,) * 4, mode='replicate'); return sum(big[:, :, y:y + h, x:x + w] * k[:, y * 5 + x:y * 5 + x + 1] for y in range(5) for x in range(5))
def clean(net, x, n):
    q = inputs(x, n)
    with torch.autocast(dev, dtype=HALF): o = net(q)
    o = o.float(); f = o[:, :NF]; s, a, p = x[:, :3], x[:, 4:7], x[:, 11:12]; dem = a + .05 * p + 1e-3
    v = torch.cat([s / dem * p, s, p], 1)
    for i, r in enumerate(STEPS): v = checkpoint(mean, f, v, o[:, NF + i:NF + i + 1], o[:, NF + len(STEPS) + i:NF + len(STEPS) + i + 1], r, use_reentrant=False) if torch.is_grad_enabled() else mean(f, v, o[:, NF + i:NF + i + 1], o[:, NF + len(STEPS) + i:NF + len(STEPS) + i + 1], r)
    m = NF + 2 * len(STEPS); k = torch.sigmoid(o[:, m:m + 1]); kp = torch.sigmoid(o[:, m + 1:m + 2]); g = o[:, m + 2:]; g = torch.cat([g[:, :12], g[:, 12:13] + 5., g[:, 13:]], 1); v = checkpoint(last, g, v, use_reentrant=False) if torch.is_grad_enabled() else last(g, v)
    irr, direct, cover = v[:, :3] / (v[:, 6:7] + 1e-4), v[:, 3:6], v[:, 6:7]; return irr * dem * k + direct * (1 - k), cover * kp + p * (1 - kp)
tone = lambda v: torch.log1p(8 * v)
def loss_of(o, p, t):
    ts, tp = t[:, :3], t[:, 3:4]; a, b = tone(o), tone(ts); l = (a - b).abs().mean(); g = sum(((a[..., k:] - a[..., :-k]) - (b[..., k:] - b[..., :-k])).abs().mean() + ((a[..., k:, :] - a[..., :-k, :]) - (b[..., k:, :] - b[..., :-k, :])).abs().mean() for k in (1,)); rel = torch.clamp((o - ts) ** 2 / (ts ** 2 + .01), max=4).mean(); return l + .5 * g + .1 * rel + .3 * (p - tp).abs().mean()
def relmse(o, t): return float(((o - t) ** 2 / (t ** 2 + .01)).mean())
def save(net, path):
    # plain numbers: magic, width, then every tensor as count and values in the order of the network
    with open(path, 'wb') as f:
        f.write(b'NET1'); f.write(np.array([W0, NF, len(STEPS)], '<u4').tobytes())
        for v in net.state_dict().values(): v = v.detach().float().cpu().numpy(); f.write(np.array([v.size], '<u4').tobytes()); f.write(v.astype('<f4').tobytes())
def main():
    fs = sorted(glob.glob(SRC + '/*.npz')); tr = [f for f in fs if os.path.basename(f)[:2] not in HOLD]; te = [f for f in fs if f not in tr]; print(len(tr), 'to learn from,', len(te), 'to test', flush=True)
    def load(l): d = [np.load(f) for f in l]; return tuple(torch.from_numpy(np.concatenate([q[k] for q in d])) for k in ('x', 't', 'n'))
    X, T, N = load(tr); V = load(te) if te else None; big = X.numel() * 2 + T.numel() * 2; free = torch.cuda.mem_get_info()[0] if CU else 0
    if big < free * .6: X, T = X.to(dev), T.to(dev)
    print(tuple(X.shape), X.device, big / 1e9, 'GB', flush=True); net = Net().to(dev).to(memory_format=torch.channels_last); print(sum(p.numel() for p in net.parameters()), 'numbers', flush=True); op = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-5); ema = {k: v.clone() for k, v in net.state_dict().items()}; t0 = time.time(); i = 0; run = 0.; sc = torch.amp.GradScaler(dev, enabled=not BF)
    if os.path.exists(OUT + '.pt'):
        s = torch.load(OUT + '.pt', map_location=dev)
        for d in (s['net'], s['ema']):
            # an older network without the last 25 shares
            for q in ('head.weight', 'head.bias'):
                if len(d[q]) < len(net.state_dict()[q]): d[q] = torch.cat([d[q], torch.zeros_like(net.state_dict()[q][len(d[q]):])])
        net.load_state_dict(s['net']); ema = s['ema']; print('goes on from an earlier run', flush=True)
    def step(x, t, n): o, c = clean(net, x, n); return loss_of(o, c, t)
    # on NVIDIA cards the averages take most of the time and get three times as fast when they are joined
    if CU: step = torch.compile(step)
    while True:
        done = (time.time() - t0) / 3600 / HOURS
        if done >= 1: break
        for g in op.param_groups: g['lr'] = 1e-3 * min(1, (i + 1) / 500) * (.02 + .98 * .5 * (1 + math.cos(math.pi * done)))
        j = torch.randint(len(X), (BATCH,)); jx = j.to(X.device); x = X[jx].to(dev, non_blocking=True).float().permute(0, 3, 1, 2); t = T[jx].to(dev, non_blocking=True).float().permute(0, 3, 1, 2); n = N[j].to(dev).float()
        if SIDE < x.shape[2]: a, b = np.random.randint(0, x.shape[2] - SIDE + 1, 2); x, t = x[:, :, a:a + SIDE, b:b + SIDE], t[:, :, a:a + SIDE, b:b + SIDE]
        # turned, mirrored, other colours of light and other brightness
        k = np.random.randint(4); x, t = torch.rot90(x, k, (2, 3)), torch.rot90(t, k, (2, 3))
        if np.random.rand() < .5: x, t = x.flip(3), t.flip(3)
        c = torch.exp(torch.randn(BATCH, 1, 1, 1, device=dev) * .5); x[:, :4] *= c; t[:, :3] *= c; pr = torch.randperm(3, device=dev); x[:, :3] = x[:, pr]; x[:, 4:7] = x[:, 4 + pr]; t[:, :3] = t[:, pr]
        rn = torch.linalg.qr(torch.randn(3, 3))[0].to(dev); x[:, 7:10] = torch.einsum('ij,bjhw->bihw', rn, x[:, 7:10])
        l = step(x.contiguous(), t.contiguous(), n); op.zero_grad(set_to_none=True); sc.scale(l).backward(); sc.unscale_(op); gn = nn.utils.clip_grad_norm_(net.parameters(), 1.); sc.step(op); sc.update()
        i += 1; run = run * .99 + float(l.detach()) * .01 if i % 20 == 0 else run
        with torch.no_grad(): d = min(.999, i / (i + 100)); [ema[k_].lerp_(v, 1 - d) for k_, v in net.state_dict().items()]
        if i % 1000 == 0 or (time.time() - t0) / 3600 / HOURS >= 1:
            keep = {k_: v.clone() for k_, v in net.state_dict().items()}; net.load_state_dict(ema); r = [[], []]
            with torch.no_grad():
                if V:
                    for a in range(0, len(V[0]), 8): x = V[0][a:a + 8].to(dev).float().permute(0, 3, 1, 2); t = V[1][a:a + 8].to(dev).float().permute(0, 3, 1, 2); u, _ = clean(net, x, V[2][a:a + 8].to(dev).float()); r[0].append(relmse(u, t[:, :3])); r[1].append(relmse(x[:, :3], t[:, :3]))
            save(net, OUT); net.load_state_dict(keep); torch.save({'net': keep, 'ema': ema}, OUT + '.pt'); print(f'{i} steps {(time.time() - t0) / 60:.1f} min loss {float(l.detach()):.4f} test {np.mean(r[0] or [0]):.5f} before {np.mean(r[1] or [0]):.5f}', flush=True)
    print('LEARNED', flush=True)
if __name__ == '__main__': main()

"""synth.py - physical sound models for the film. No recordings: rocket noise with shock waves, turbopumps, wind, water, gas, metal, motors, sonic booms."""
import os, numpy as np
from scipy import signal
SR = 48000; rng = np.random.default_rng(11); HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = HERE + '/out/snd_cache/'
S = lambda t: int(round(t * SR))
db = lambda x: 10. ** (np.asarray(x, float) / 20)
ss = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def curve(k): xs, ys = [p[0] for p in k], [p[1] for p in k]; return lambda t: np.interp(t, xs, ys)
def tt(dur): return np.arange(S(dur)) / SR
def bump(f, fc, octv): return np.exp(-.5 * (np.log2(np.maximum(f, 1.) / fc) / octv) ** 2)
def slow(t, lo, hi, tilt=1., seed=None):
    """slowly wandering control signal with unit deviation, evaluated at the times t; most energy at the slow end like turbulence"""
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30)); n = 48; f = np.exp(r.uniform(np.log(lo), np.log(hi), n)); a = (f / lo) ** (-tilt / 2) * r.rayleigh(1, n); p = r.uniform(0, 6.283, n); y = np.zeros_like(np.asarray(t, float))
    for k in range(n): y += a[k] * np.sin(6.2832 * f[k] * t + p[k])
    return y / np.sqrt((a ** 2).sum() / 2)
def level(x, d, win=.35):
    """scales a sound so that its loudest third of a second has the RMS level d in dBFS"""
    n = max(1, min(S(win), x.shape[-1])); p = (x.reshape(-1, x.shape[-1]) ** 2).mean(0); c = np.cumsum(np.concatenate([[0], p])); m = (c[n:] - c[:-n]).max() / n; return x * (db(d) / np.sqrt(m + 1e-20))
def eq(x, fn):
    """static filter by magnitude, fn(f) -> amplitude, zero phase"""
    n = x.shape[-1]; m = int(2 ** np.ceil(np.log2(n + SR // 2))); f = np.fft.rfftfreq(m, 1 / SR); return np.fft.irfft(np.fft.rfft(x, m, axis=-1) * fn(np.maximum(f, 1.)), m, axis=-1)[..., :n]
def spec(dur, fn, nfft=4096, seed=None, corr=.35):
    """noise whose spectrum changes with time: fn(f, t) -> amplitude per root hertz. corr: how much both channels share"""
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30)); hop = nfft // 4; n = S(dur); T = n // hop + 5; f = np.fft.rfftfreq(nfft, 1 / SR)[:, None]; t = (np.arange(T)[None, :] - 1.5) * hop / SR; A = np.broadcast_to(fn(np.maximum(f, 1.), np.clip(t, 0, dur)), (len(f), T)) * np.sqrt(SR / nfft * nfft ** 2 / 4 / 1.5); w = signal.get_window('hann', nfft); g = lambda: r.standard_normal((len(f), T)) + 1j * r.standard_normal((len(f), T)); c = g(); out = np.zeros((2, (T + 4) * hop))
    for ch in (0, 1):
        y = np.fft.irfft((c * np.sqrt(corr) + g() * np.sqrt(1 - corr)) * A, nfft, axis=0) * w[:, None]
        for k in range(4): z = y[:, k::4].T.reshape(-1); o = k * hop; out[ch, o:o + len(z)] += z
    return out[:, 2 * hop:2 * hop + n]
# ---------------------------------------------------------------- rocket: jet noise whose pressure peaks overtake the troughs and pile up to shock waves. This is what makes a big rocket crackle.
def periodic(n, amp, r): f = np.fft.rfftfreq(n, 1 / SR); X = (r.standard_normal(len(f)) + 1j * r.standard_normal(len(f))) * amp(np.maximum(f, .5)); X[0] = 0; x = np.fft.irfft(X, n); return x / x.std()
def steepen(p, s):
    """nonlinear propagation (Burgers' equation, Godunov) of a periodic pressure signal: high pressure travels faster. s: how many samples a peak of one deviation gets ahead"""
    q = p[::-1].astype(np.float32).copy(); left = s
    while left > 0:
        dt = min(left, .98 / float(np.abs(q).max()))
        for _ in range(12):
            if left <= 0: break
            d = min(dt, left); fp = np.maximum(q, 0); fm = np.minimum(q, 0); fl = .5 * (fp * fp + np.roll(fm, -1) ** 2); q -= d * (fl - np.roll(fl, 1)); left -= d
    return q[::-1].astype(np.float64)
LOOP = 48.0
def _jet(a):
    name, fp, s, seed = a; f = f'{CACHE}{name}_{seed}.npy'
    if os.path.exists(f): return
    r = np.random.default_rng(1000 + seed + int(fp * 7)); n = S(LOOP); t = np.arange(n) / SR
    x = periodic(n, lambda q: np.sqrt((q / fp) ** 1.6 / (1 + (q / fp) ** 4.3)), r); m = periodic(n, lambda q: np.where((q > .7) & (q < 9), q ** -.35, 0), r); x = x * np.exp(.34 * m); x = steepen(x / x.std(), s) # bursts: louder stretches build stronger shocks
    e = np.abs(x) / x.std(); fine = periodic(n, lambda q: np.sqrt((q / 500) ** 2 / (1 + (q / 500) ** 4.6)), r) * (.25 + e ** 1.5) # small-scale mixing noise rides on the big waves
    y = x / x.std() + .050 * fine; np.save(f, (y / y.std()).astype(np.float32))
JETS = [(n, f, s, k) for n, f, s in (('super', 30, 420), ('near', 44, 330), ('small', 72, 210)) for k in range(3)]
def prepare(pool=None):
    os.makedirs(CACHE, exist_ok=True); (pool.map if pool else lambda f, x: list(map(f, x)))(_jet, JETS)
_mem = {}
def jet(kind, T0, dur, spread=.55):
    """stereo rocket noise, continuous over the film: T0 is the place on the film's clock"""
    if kind not in _mem: _mem[kind] = [np.load(f'{CACHE}{kind}_{k}.npy', mmap_mode='r') for k in range(3)]
    n = S(LOOP); i = (S(T0) + np.arange(S(dur))) % n; m, a, b = [np.asarray(q[(i + o) % n], float) for q, o in zip(_mem[kind], (0, 7919, 20011))]; k = np.sqrt(1 - spread ** 2); return np.stack([k * m + spread * a, k * m + spread * b])
def air(f, d): return db(-np.minimum(80, (2.6 * (f / 1000) ** 1.1 + .9 * (f / 1000) ** 2) * d / 1000)) # what the air swallows on the way, d in metres
def rocket(T0, dur, kind, thrust, d=300, lo=24, bright=1., warble=None, spread=.55, drive=0.):
    """thrust: function of time 0..1; d: distance for the air; warble: slow fading in the turbulent air of far away rockets; drive: overloaded microphone"""
    t = tt(dur); x = jet(kind, T0, dur, spread); x = eq(x, lambda f: air(f, d) * (f / lo) ** 2 / (1 + (f / lo) ** 2) * (1 + (f / 700) ** 2) ** (.25 * (bright - 1))); w = min(1., d / 1500) if warble is None else warble
    if w > .02:
        so = signal.butter(2, 240, 'low', fs=SR, output='sos'); lowp = signal.sosfilt(so, x, axis=-1); hi = x - lowp; tc = np.linspace(0, dur, max(8, int(dur * 60))); g = lambda s: np.interp(t, tc, np.exp(w * (.38 * slow(T0 + tc, .35, 2.4, 1, s) + .16 * slow(T0 + tc, 2.5, 11, 1, s + 1)))); x = lowp * g(41) ** .55 + hi * g(43)
    x = x * np.asarray(thrust(t)); return np.tanh(x * drive) / drive if drive else x
# ---------------------------------------------------------------- how big methane engines start and stop, engine by engine (order and levels measured on a filmed test of a single Raptor)
def tone(f, harm, jitter=.006, seed=None):
    """spinning machine: frequency curve f per sample, harm: [(order, amplitude)]; the speed trembles a little and every order breathes by itself"""
    n = len(f); r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30)); tc = np.linspace(0, n / SR, max(8, n // 240)); t = np.arange(n) / SR; j = np.interp(t, tc, jitter * slow(tc, 3, 45, .6, r.integers(1 << 30))); ph = np.cumsum(f * (1 + j)) * 6.2832 / SR; y = np.zeros(n)
    for o, a in harm: am = np.interp(t, tc, np.exp(.45 * slow(tc, 4, 60, .5, r.integers(1 << 30)))); y += a * np.sin(ph * o + r.uniform(0, 6.28)) * am * np.clip((19000 - f * o) / 3000, 0, 1)
    return y
def shock(n, seed, first, k, gap, fall, width=.009):
    """a chamber lights: a ragged train of pressure fronts, each one steep, with suction behind it. first: time of the first front, k: how many, gap: mean distance (s), fall: how many fronts until it has faded"""
    r = np.random.default_rng(seed); x = np.zeros(n); e = np.zeros(n); t = first
    for j in range(k):
        g = np.exp(-j / fall) * r.uniform(.55, 1.) * (1 if j else 1.7); w = width * r.uniform(.6, 1.6); i = S(t); q = np.arange(min(S(w * 9), n - i)) / SR
        if len(q) < 8: break
        x[i:i + len(q)] += g * (np.exp(-q / w) - .62 * (q / w) * np.exp(-q / w / 1.25) / 1.0) * np.minimum(1, q / .00025) * r.choice([1, 1, 1, -.7]); e[i:i + len(q)] += g * np.exp(-q / (w * 1.5)); t += gap * r.uniform(.6, 1.5)
    return x, e
def torn(r, n, lo, hi): x = signal.sosfilt(signal.butter(1, [lo, hi], 'band', fs=SR, output='sos'), r.standard_normal(n)); x = np.sign(x) * np.abs(x / x.std()) ** 1.5; return x / x.std() # rough noise with the fall of a rocket's spectrum
def pans(m, r, wide): return np.clip(r.uniform(-wide, wide, m), -.95, .95)
def starts(dur, lights, seed=1, wide=.6, pump=.5, bang=1., lead=.85, low=1., rush=1.):
    """every engine: valves open with a thump, cold gas rushes through the nozzle and rings in it while the pumps wind up, then the chamber lights with a tearing bang. lights: when each chamber lights. The roar itself comes from rocket() with grow()"""
    n = S(dur); r = np.random.default_rng(seed); y = np.zeros((2, n)); P = pans(len(lights), r, wide); ns = lambda: r.standard_normal(n)
    for j, L in enumerate(lights):
        o = L - lead * r.uniform(.92, 1.06); z = np.zeros(n); sd = seed * 1009 + j * 17
        if o > .01: a, e = shock(n, sd, o, 5, .027, 1.9, .013); z += 3.2 * low * a + .10 * torn(r, n, 200, 1500) * np.sqrt(e)
        k = r.uniform(.88, 1.13); res = [(640 * k, .10, 1.), (1050 * k, .09, 1.05), (1720 * k, .10, .8), (2250 * k * r.uniform(.96, 1.04), .08, .55)]; u = lambda t: np.clip((t - o) / (L - o), 0, 1); go = lambda t: ss(o - .004, o + .05, t) * (.62 + .10 * np.exp(-(t - o) / .1) * (t > o) + .38 * u(t) ** 3) * np.where(t > L, np.exp(-np.maximum(0, t - L) / .45), 1)
        f0 = lambda t: 70 + 430 * k * (1 - np.exp(-2.4 * u(t) ** 1.2)) / .91 # speed of the turbines: a coarse, noisy whine far below the rush
        A = lambda f, t: go(t) * np.exp(.30 * slow(t, 9, 60, .4, sd) + .18 * slow(t, 1, 6, 1, sd + 1)) * ((f / 420) ** 1.0 / (1 + (f / 420) ** 1.0) / (1 + (f / 2600) ** 2.2) * .0042 + sum(.0046 * g * bump(f, c * (.93 + .07 * u(t)), w) for c, w, g in res) + .028 * low * bump(f, 80, .9)) + pump * go(t) * u(t) ** .7 * (.018 * np.exp(-.5 * ((f - 2 * f0(t)) / (.045 * 2 * f0(t) + 6)) ** 2) + .0045 * np.exp(-.5 * ((f - 7 * f0(t)) / (.045 * 7 * f0(t))) ** 2)) * (1 - ss(L, L + .1, t))
        z += rush * spec(dur, A, 1024, sd + 2, 1.)[0]
        if bang: a, e = shock(n, sd + 5, L, 9, .034, 4.4, .018); z += bang * r.uniform(.8, 1.15) * (3.6 * low * a + .80 * torn(r, n, 160, 1100) * e ** .7 * np.exp(-np.maximum(0, tt(dur) - L) / .4))
        y[0] += z * np.sqrt(.5 * (1 - P[j])) * 1.41; y[1] += z * np.sqrt(.5 * (1 + P[j])) * 1.41
    return y
def grow(lights, stops=(), dip=.36, up=2.0, lit=1.):
    """loudness of the roar for a group of engines (1 = all of them at full thrust): full for a moment, a deep breath, then up over two seconds. lights/stops: one time per engine, None = burns all the time / does not stop"""
    m = max(len(lights), len(stops)); A = list(lights) or [None] * m; B = list(stops) or [None] * m
    def f(t):
        p = 0.
        for a, b in zip(A, B):
            g = 1. if a is None else np.where(t < a, 0, ss(a, a + .03, t) * (dip + .34 * np.exp(-np.maximum(0, t - a) / .16) + (1 - dip) * ss(.25, up, t - a)))
            if b is not None: g = g * (1 - .82 * ss(b, b + .07, t)) * (1 - ss(b + .10, b + .42, t))
            p = p + g ** 2
        return np.sqrt(p / m) * lit
    return f
def stops(dur, cuts, seed=2, wide=.6, low=1., crack=1.):
    """every engine: the roar breaks off, a rough flutter while the chamber empties, one last thump, then gas hisses out and some of it still pops"""
    n = S(dur); r = np.random.default_rng(seed); y = np.zeros((2, n)); P = pans(len(cuts), r, wide); t = tt(dur)
    for j, c in enumerate(cuts):
        sd = seed * 907 + j * 23; z = np.zeros(n); k = r.uniform(.85, 1.2); b0, b1 = c + .10, c + r.uniform(.30, .40); fl = np.cumsum(np.interp(t, [0, b0, b1], [128 * k, 128 * k, 88 * k]) * (1 + .10 * slow(t, 8, 60, .4, sd))) / SR; saw = 1 - 2 * (fl % 1); saw = signal.sosfilt(signal.butter(2, [70, 900], 'band', fs=SR, output='sos'), saw); env = ss(b0, b0 + .05, t) * (1 - ss(b1 - .06, b1 + .03, t))
        nz = torn(r, n, 150, 800); z += env * (.95 * low * saw + .30 * nz * (.45 + .55 * (1 - fl % 1) ** 1.5)); a, e = shock(n, sd + 1, b1 + .02, 4, .034, 1.5, .014); z += 2.1 * low * a + .20 * nz * e
        for q in range(r.integers(1, 4)): a, e = shock(n, sd + 3 + q, b1 + r.exponential(.28) + .08, 2, .012, .8, .0016); g = r.uniform(.15, .5) * crack; z += g * a + .3 * g * nz * e
        o = lambda q: ss(b0, b1, q) * (.65 * np.exp(-np.maximum(0, q - b1) / .30) + .35 * np.exp(-np.maximum(0, q - b1) / 1.3)); A = lambda f, q: o(q) * np.exp(.35 * slow(q, 4, 30, .6, sd + 7)) * (.0046 * (f / 500) / (1 + (f / 500)) / (1 + (f / 2300) ** 2) + 0.0036 * bump(f, 610 * k, .12) + .0030 * bump(f, 1080 * k, .10) + .045 * low * bump(f, 70, .9)); z += spec(dur, A, 1024, sd + 8, 1.)[0]
        y[0] += z * np.sqrt(.5 * (1 - P[j])) * 1.41; y[1] += z * np.sqrt(.5 * (1 + P[j])) * 1.41
    return y
# ---------------------------------------------------------------- air
def wind(dur, u, seed=1, whistle=1., grass=1., low=1., T0=0.):
    """u(t): wind speed in m/s. Pressure of the gusts, the broad rush that rises in pitch with the speed, and wires and edges that begin to sing"""
    r = np.random.default_rng(seed); q = r.uniform(12, 70, 7); U = lambda t: np.asarray(u(t)) * np.maximum(.45, 1 + .20 * slow(T0 + t, .06, .45, 1, seed) + .11 * slow(T0 + t, .5, 3.5, 1.6, seed + 1))
    def A(f, t):
        v = U(t); a = low * .55 * (v / 10) ** 2 * (f / 22) ** 1.5 / (1 + (f / 22) ** 1.5) / (1 + (f / 55) ** 1.75) + .050 * (v / 10) ** 1.9 * bump(f, 70 + 26 * v, 1.0) / np.sqrt(f / 200) + grass * .0032 * (v / 10) ** 2.6 * bump(f, 2300, .8) * (1 + .5 * slow(T0 + t, .8, 5, 1, seed + 2))
        for k, c in enumerate(q): fc = c * v * (1 + .012 * slow(T0 + t, .3, 3, 1, seed + 20 + k)); a = a + whistle * .055 * (v / 12) ** 3.2 * np.clip(.2 + slow(T0 + t, .08, .7, 1, seed + 40 + k), 0, 2) * np.exp(-.5 * ((f - fc) / (.018 * fc + 3)) ** 2) / np.sqrt(c / 20)
        return a
    return spec(dur, A, 8192, seed + 3, .3)
def rush(dur, v, seed=5, fc=150, T0=0.):
    """air tearing past a body at hundreds of kilometres per hour, v(t) 0..1+: roar, buffeting of a few beats per second, a hollow resonance"""
    def A(f, t): k = np.asarray(v(t)); b = np.exp(.32 * slow(T0 + t, 2.2, 9, .8, seed) + .30 * slow(T0 + t, .25, 1.4, 1, seed + 1)); c = fc * (.7 + .5 * k); return k ** 1.8 * b * ((f / 26) ** 2 / (1 + (f / 26) ** 2) / (1 + (f / c) ** 1.75) + .10 * bump(f, 3.1 * c * (1 + .05 * slow(T0 + t, .3, 2, 1, seed + 2)), .22) + .05 * bump(f, 6.3 * c, .5))
    return spec(dur, A, 4096, seed + 3, .45)
def gas(dur, open_, seed=6, fc=900, throat=.5, T0=0.):
    """cold gas through a valve, open_(t) 0..1: the jet's rush is low and broad, the throat whistles a little, everything flutters"""
    def A(f, t): o = np.clip(np.asarray(open_(t)), 0, 2); fl = np.exp(.22 * slow(T0 + t, 5, 28, .7, seed) + .22 * slow(T0 + t, .4, 3, 1, seed + 1)); c = fc * (.55 + .45 * o); return o ** 1.3 * fl * ((f / c) ** .9 / (1 + (f / c) ** 2.6) / np.sqrt(c) + throat * .035 * np.exp(-.5 * ((f - 2.35 * c * (1 + .01 * slow(T0 + t, .5, 6, 1, seed + 2))) / (.05 * c)) ** 2) + .5 * bump(f, .16 * c, .7) / np.sqrt(c))
    return spec(dur, A, 2048, seed + 3, .4)
# ---------------------------------------------------------------- water: thousands of bubbles, each a short ringing tone, over the rush of the jets
def bubbles(dur, rate, seed=7, lo=240, hi=6500, classes=44):
    r = np.random.default_rng(seed); n = S(dur); y = np.zeros((2, n)); tc = np.linspace(0, dur, 200); R = np.interp(tt(dur), tc, rate(tc)); F = np.exp(np.linspace(np.log(lo), np.log(hi), classes))
    for f in F:
        den = .020 * (f / 1000) ** .4; q = np.arange(int(min(.09, 9 / (.09 * f + 12)) * SR)) / SR; dmp = .055 * f + .0011 * f ** 1.5; ker = np.sin(6.2832 * f * (q + 1.8 * q * q)) * np.exp(-dmp * q) * np.minimum(1, q / .0004)
        for ch in (0, 1): imp = (r.random(n) < den * R / 100) * r.exponential(1, n) ** 1.6 * r.choice([-1, 1], n); y[ch] += signal.oaconvolve(imp, ker)[:n] * (f / 900) ** -.75
    return y
def deluge(dur, flow, seed=8, near=1., T0=0.):
    """steel plate and trench under full flow: pressure rush, slapping sheets of water, spray"""
    body = spec(dur, lambda f, t: np.asarray(flow(t)) ** 1.5 * np.exp(.20 * slow(T0 + t, 2, 14, .8, seed)) * (.9 * bump(f, 95, .9) / np.sqrt(f / 90) + .42 * bump(f, 420, .9) / np.sqrt(f / 90) + .12 * near * bump(f, 1500, .9) / np.sqrt(f / 90)), 2048, seed); b = bubbles(dur, lambda t: 100 * np.asarray(flow(t)) ** 1.2, seed + 1); return level(body, -20) + level(b, -23 + 3 * near)
def surf(dur, seed=9, T0=0.): # sea far away: every few seconds a wave breaks, brightens and runs back
    r = np.random.default_rng(seed); ev = np.cumsum(r.uniform(3.2, 6.5, 12)) - 5; amp = r.uniform(.5, 1, 12)
    def A(f, t):
        a = .12 * bump(f, 160, 1.2)
        for e, k in zip(ev, amp): u = t - e; g = k * ss(0, 1.3, u) * np.exp(-np.maximum(0, u - 1.1) / 1.7); a = a + g * bump(f, 240 + 520 * ss(.4, 2.4, u), 1.15)
        return a / np.sqrt(f / 200) * np.exp(-f / 5200)
    return spec(dur, A, 2048, seed + 1, .3)
def insects(dur, seed=10): # marsh in the morning
    t = tt(dur); r = np.random.default_rng(seed); y = np.zeros((2, len(t)))
    for k in range(7): f = r.uniform(3400, 5400); rate = r.uniform(17, 34); g = np.clip(np.sin(6.2832 * rate * t + r.uniform(0, 6)), 0, 1) ** 2 * ss(-.2, .8, np.sin(6.2832 * r.uniform(.12, .5) * t + r.uniform(0, 6))); z = np.sin(6.2832 * f * t + .6 * np.sin(6.2832 * rate * t)) * g * r.uniform(.3, 1); p = r.uniform(-.9, .9); y[0] += z * (1 - p); y[1] += z * (1 + p)
    return y
def hum(dur, f=60., harm=((1, 1), (2, .8), (3, .25), (4, .35), (6, .15), (8, .08)), seed=11): t = tt(dur); y = sum(a * np.sin(6.2832 * f * o * t + o) * (1 + .15 * slow(t, .2, 2, 1, seed + o)) for o, a in harm); return np.stack([y, y])
# ---------------------------------------------------------------- metal and machines
def body(f0, n=40, decay=.5, bright=.8, dens=.42, seed=12, dur=None):
    """impulse response of a steel structure: many inharmonic modes, the high ones die first"""
    r = np.random.default_rng(seed); f = f0 * (1 + np.cumsum(r.exponential(dens, n))); f = f[f < 15000]; d = decay * (f0 / f) ** .55 * r.uniform(.5, 1.5, len(f)); a = (f / f0) ** -bright * r.uniform(.2, 1, len(f)); t = tt(dur or min(5, decay * 6)); y = np.zeros((2, len(t)))
    for k in range(len(f)): z = a[k] * np.exp(-t / d[k]); p = r.uniform(0, 6.28); y[0] += z * np.sin(6.2832 * f[k] * t + p); y[1] += z * np.sin(6.2832 * f[k] * 1.0007 * t + p + r.uniform(-.8, .8))
    return y / np.sqrt((y ** 2).sum(1).max())
def strike(irs, hits, dur, seed=13):
    """hits: [(time, strength, hardness in Hz)] on a body"""
    r = np.random.default_rng(seed); x = np.zeros(S(dur))
    for t, g, h in hits:
        i = S(t); m = min(S(4 / h + .001), len(x) - i)
        if m > 0: x[i:i + m] += g * np.hanning(m + 2)[1:-1] * (1 + .5 * r.standard_normal(m)) / np.sqrt(m) * 6
    return np.stack([signal.oaconvolve(x, irs[c])[:len(x)] for c in (0, 1)])
def groan(irs, dur, rate, seed=14):
    """steel under load: it sticks and slips, rate(t) slips per second"""
    r = np.random.default_rng(seed); t = tt(dur); ph = np.cumsum(np.maximum(0, rate(t)) * np.exp(.25 * slow(t, 2, 12, .6, seed))) / SR; k = np.diff(np.floor(ph), prepend=0) > 0; x = k * r.uniform(.4, 1, len(t)); return np.stack([signal.oaconvolve(x, irs[c])[:len(x)] for c in (0, 1)])
def motor(dur, speed, f=110, gear=9, seed=15, rough=.35):
    """electric actuator: pitch and loudness follow the speed(t) 0..1; motor poles, gear mesh and the noise of the screw"""
    t = tt(dur); v = np.clip(np.abs(speed(t)), 0, 1.5); y = tone(20 + f * v ** .85, [(1, .5), (2, 1.), (3, .25), (4, .5), (6, .3), (gear, .34), (gear + 1, .12), (2 * gear, .16), (3 * gear, .05)], .004, seed) * v ** .8; r = np.random.default_rng(seed + 1); nz = signal.sosfilt(signal.butter(2, [300, 2400], 'band', fs=SR, output='sos'), r.standard_normal(len(t))) * v * (.6 + .4 * np.sin(np.cumsum(20 + f * v) * 6.2832 / SR)); x = y / 1.3 + rough * nz; ir = body(190, 24, .035, .35, .6, seed + 2, .2); return np.stack([signal.oaconvolve(x, ir[c])[:len(x)] + .35 * x for c in (0, 1)])
def boom(kind='booster', seed=16, dur=7.):
    """sonic boom: N-shaped pressure waves of the falling vehicle, then the echo rolls over the flat land"""
    t = tt(dur); y = np.zeros(len(t)); W = [(.05, .16, 1.), (.27, .15, .8), (.50, .19, .95)] if kind == 'booster' else [(.05, .20, 1.), (.52, .22, .92)]
    for a, L, g in W: u = (t - a) / L; y += g * np.where((u > 0) & (u < 1), 1 - 2 * u, 0)
    y = signal.sosfilt(signal.butter(1, 1500, 'low', fs=SR, output='sos'), y); r = np.random.default_rng(seed); ir = np.zeros((2, S(5.5))); q = np.arange(S(5.5)) / SR; ir[:, 0] = 1
    for c in (0, 1): z = signal.sosfilt(signal.butter(2, [24, 210], 'band', fs=SR, output='sos'), r.standard_normal(len(q))); ir[c] += z * .0048 * np.exp(-q / 1.35) * ss(.05, .5, q) * (1 + .7 * slow(q, .6, 4, 1, seed + c))
    x = np.stack([signal.oaconvolve(y, ir[c])[:len(t)] for c in (0, 1)]); return signal.sosfilt(signal.butter(2, 22, 'high', fs=SR, output='sos'), np.tanh(1.6 * x), axis=-1)
# ---------------------------------------------------------------- rooms
def outdoors(T=2.6, seed=17): # flat land, tanks, towers and sea: some single echoes and a dark rolling tail
    r = np.random.default_rng(seed); n = S(T); q = np.arange(n) / SR; y = np.zeros((2, n))
    for k in range(9): d = r.uniform(.05, 1.1); g = .5 * np.exp(-d / .5) * r.uniform(.4, 1); m = S(.03); e = r.standard_normal(m) * np.exp(-np.arange(m) / (m / 4)); e = signal.sosfilt(signal.butter(1, 2600 * np.exp(-d * 1.4) + 250, 'low', fs=SR, output='sos'), e); c = r.integers(2); i = S(d); y[c, i:i + m] += g * e / np.sqrt((e ** 2).sum()); y[1 - c, i:i + m] += .5 * g * e / np.sqrt((e ** 2).sum())
    for c in (0, 1): z = r.standard_normal(n); a = signal.sosfilt(signal.butter(1, 700, 'low', fs=SR, output='sos'), z) * np.exp(-q / .28) + 1.6 * signal.sosfilt(signal.butter(1, 230, 'low', fs=SR, output='sos'), z) * np.exp(-q / .8); a *= ss(.01, .12, q); y[c] += .55 * a / np.sqrt((a ** 2).sum())
    return y
def steelroom(T=.9, seed=18, f=1.): # engine bay, payload bay
    r = np.random.default_rng(seed); n = S(T * 1.6); q = np.arange(n) / SR; y = np.stack([signal.sosfilt(signal.butter(1, [130 * f, 3600], 'band', fs=SR, output='sos'), r.standard_normal(n)) * np.exp(-q / (T / 4.5)) for _ in (0, 1)]); y /= np.sqrt((y ** 2).sum(1)).max(); b = body(85 * f, 26, T * .5, .7, .5, seed + 1, T * 1.6); return .75 * y + .5 * b[:, :n]
def wet(x, ir, g=.3): return x + g * np.stack([signal.oaconvolve(x[c], ir[c])[:x.shape[-1]] for c in (0, 1)])
def inside(x, fc=260, n=3.): return eq(x, lambda f: 1 / (1 + (f / fc) ** n)) # what comes through the structure when there is no air outside
def thruster(d, seed=19, fc=420): # attitude thruster heard through the hull: valve, a push of gas, valve
    x = gas(d + .5, lambda t: ss(0, .02, t) * (1 - ss(d, d + .16, t)), seed, fc, .25); x = level(inside(x, 900, 2.), -20); ir = body(140, 22, .10, .7, .5, seed); return x + level(strike(ir, [(.004, 1, 900), (d, .6, 1200)], d + .5, seed), -21, .06) + level(np.stack([np.sin(6.2832 * 48 * tt(d + .5)) * np.exp(-tt(d + .5) / .07)] * 2), -20, .06)
def rattle(dur, rate, ir, seed=20, hard=1800): r = np.random.default_rng(seed); t = np.sort(r.uniform(0, dur, r.poisson(rate * dur))); return strike(ir, [(a, r.exponential(1) ** 1.3, hard * r.uniform(.6, 1.7)) for a in t if a < dur - .02], dur, seed)
def static(dur, rate, seed=21): # hot, electrically charged air: fine irregular crackling
    r = np.random.default_rng(seed); n = S(dur); k = np.interp(tt(dur), np.linspace(0, dur, 60), np.exp(1. * slow(np.linspace(0, dur, 60), .3, 6, .5, seed))); x = (r.random((2, n)) < rate * k / SR) * r.exponential(1, (2, n)) ** 2 * r.choice([-1, 1], (2, n)); return signal.sosfilt(signal.butter(1, [500, 4200], 'band', fs=SR, output='sos'), x, axis=-1)

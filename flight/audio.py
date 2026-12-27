"""audio.py - the sound of the film, shot by shot: python audio.py out/mix.wav out/cuts.json [--only b2,b3]. The instruments are in synth.py; everything is computed, no recordings.
On the ground the sound is what a microphone next to the camera would pick up (the time the sound needs to travel is shortened). In space only the structure carries sound, so it is dull and quiet."""
import sys, json, numpy as np, multiprocessing as mp
from scipy import signal
from scipy.io import wavfile
import synth as y
from synth import SR, ss, curve as K, level as L, tt, eq, air, inside, wet, db
cuts = json.load(open(sys.argv[2] if len(sys.argv) > 2 else y.HERE + '/out/cuts.json')); START = {}; T = 0
for n, d in cuts: START[n] = T; T += d
DUR = dict(cuts); TOTAL = T + .5; N = y.S(TOTAL); TAIL = 4.; one = lambda t: np.ones_like(np.asarray(t, float))
class Shot:
    def __init__(s, n): s.n, s.d, s.T = n, DUR[n], START[n]; s.b = np.zeros((2, y.S(s.d + TAIL))); s.fi, s.fo = .04, .10; s.seed = sum(map(ord, n)) * 13
    def add(s, x, at=0., g=0., pan=0.):
        i = y.S(at); 
        if i < 0: x = x[:, -i:]; i = 0
        m = min(x.shape[1], s.b.shape[1] - i); s.b[0, i:i + m] += x[0, :m] * db(g) * min(1, 1 - pan); s.b[1, i:i + m] += x[1, :m] * db(g) * min(1, 1 + pan); return s
    def len(s): return s.d + 1.
    # building blocks at a level in dBFS
    def rocket(s, kind, thrust, lv, d, dur=None, **k): return s.add(L(y.rocket(s.T, dur or s.len(), kind, K(thrust), d, **k), lv))
    def engines(s, kind, on, off, lv, d, at=0., dur=None, seed=0, size=1., lead=.85, pump=.4, drive=.5, room=None, g=.4, hull=None, shape=None, up=2., wide=.6, keep=0, bang=2.2, rush=.55, **k):
        """a group of engines that starts and stops: on/off = times in the shot, one per engine; keep: this many more burn all the time; at < 0: begins before the shot"""
        dur = dur or s.len() - at; on, off = [a - at for a in on], [a - at for a in off]; m = max(len(on), len(off)) + keep; lit = y.grow(on + [None] * (m - len(on) if on else 0), off + [None] * (m - len(off)), up=up); f = (lambda t: lit(t) * shape(t + at)) if shape else lit
        x = y.rocket(s.T + at, dur, kind, f, d, **k) / .8; e = np.zeros_like(x)
        if on: e += y.starts(dur, on, s.seed + seed, wide, pump, bang, lead, 1., rush)
        if off: e += y.stops(dur, off, s.seed + seed + 1, wide)
        x = x + eq(e, lambda q: air(q, d)) * size / np.sqrt(m); x = np.tanh(x * drive) / drive; x = wet(x, room, g) if room is not None else x; x = inside(x, *hull) if hull else x; return L(x, lv)
    def wind(s, u, lv, **k): u = u if callable(u) else (lambda t, u=u: u * one(t)); return s.add(L(y.wind(s.len(), u, s.seed + 1, T0=s.T, **k), lv))
    def rush(s, v, lv, fc=150, **k): return s.add(L(y.rush(s.len(), K(v), s.seed + 2, fc, s.T), lv))
    def gas(s, o, lv, fc=900, d=0, seed=0, throat=.5, pan=0.): x = y.gas(s.len(), K(o), s.seed + 3 + seed, fc, throat, s.T); return s.add(L(eq(x, lambda f: air(f, d)) if d else x, lv), pan=pan)
    def motor(s, at, dur, lv, f=110, rev=False, seed=0, pan=0., room=None, thru=0, gear=9): q = lambda t: np.abs(np.sin(np.pi * np.clip(t / dur, 0, 1) * (2 if rev else 1))) ** .7; x = y.motor(dur + .05, q, f, gear, s.seed + 5 + seed); x = np.pad(x, ((0, 0), (0, y.S(.9)))); x = wet(x, room, .5) if room is not None else x; return s.add(L(inside(x, thru, 2.) if thru else x, lv), at, pan=pan)
    def hits(s, h, lv, ir, dur=3., at=0., room=None, g=.4, d=0, pan=0.): x = y.strike(ir, h, dur, s.seed + 7); x = wet(x, room, g) if room is not None else x; return s.add(L(eq(x, lambda f: air(f, d)) if d else x, lv, .12), at, pan=pan)
OUT = lambda: y.outdoors(); BAY = lambda: y.steelroom(1.3, 23, .8); SKIRT = lambda: y.steelroom(.7, 22, 1.1)
TOWER = lambda: y.body(74, 80, .30, .22, .26, 31); PLATE = lambda: y.body(150, 60, .22, .30, .26, 32); SMALL = lambda: y.body(520, 40, .09, .25, .3, 33); HULL = lambda: y.body(66, 50, .30, .75, .34, 34)
def coast(s, u=6., k=0.): s.wind(u, -35 + k).add(L(y.surf(s.len(), s.seed, s.T), -40 + k)).add(L(y.insects(s.len(), 77), -55 + k))
def catch(s, t, lv, d, ir=None): # pins on the rails: two heavy contacts, then the landing beams sink under the load for a second and a half
    o = OUT(); s.hits([(0, 1., 260), (.022, .7, 800), (.15, .75, 300), (.17, .5, 1100), (1.45, .25, 420)], lv, TOWER(), 3.5, t, o, .5, d); s.hits([(0, 1, 90), (.15, .6, 80)], lv - 1, y.body(40, 14, .13, 1.0, .5, 35), 2., t); g = lambda q: 60 * np.exp(-q / .45) + 7; x = y.groan(PLATE(), 2.6, g, s.seed) * np.exp(-tt(2.6) / .8); s.add(L(eq(wet(x, o, .4), lambda f: air(f, d)), lv - 13), t + .12)
# lighting times of the engines, the same as in flight.js
PAD = [.30 if i < 3 else .65 + (i * 7 % 10) * .03 if i < 13 else 1.10 + (i * 7 % 20) * .035 for i in range(33)]; J5 = [(i * 7 % 5) * .05 for i in range(33)]; FIVE = (0, 1, 2, 5, 10)
CUT = [(0 if i < 13 else 1.25 if (i - 13) % 2 else .6) + J5[i] * .24 for i in range(33) if i not in FIVE]; BACK = [(0 if i < 13 else 1.7 if (i - 13) % 2 else .9) + J5[i] * .8 for i in range(33) if i not in FIVE]
LAND = [.12, 0, 0] + [.10 + (i * 3 % 4) * .06 for i in range(3, 13)]; EIGHT = [5.45 + (i * 7 % 3) * .05 for i in range(3, 13) if i not in FIVE]
# ================================================================ countdown
def a1(s): coast(s, 6.5); s.fi = 1.6; s.add(L(eq(y.hum(s.len()), lambda f: air(f, 300)), -47)); s.gas([(0, .55), (3, .8), (6, .6), (9.5, .7)], -39, 520, 300, pan=.15); s.hits([(0, 1, 400), (.09, .5, 900)], -42, TOWER(), 3, 4.3, OUT(), .9, 300, -.3)
def gimbal_room(s): s.gas([(0, .4), (9, .4)], -39, 1500, throat=.2); s.add(L(inside(y.hum(s.len()), 400), -44)); s.wind(4., -42, whistle=.2, grass=0)
def a2(s): 
    r = SKIRT(); gimbal_room(s)
    for k in range(4): s.motor(.45 + k * .75, .72, -23 - (k % 2), 150 + 12 * (k % 3), room=r, seed=k, pan=(-.3, .3)[k % 2]); s.hits([(0, 1, 700)], -33, PLATE(), 1., .45 + k * .75 + .70, r)
def a5(s):
    r = SKIRT(); gimbal_room(s)
    for k in range(5): s.motor(.25 + .03 * k, 2.35, -25, (128, 142, 151, 166, 119)[k], True, 10 + k, (-.6, -.2, .1, .4, .7)[k], r)
    s.hits([(0, 1, 600), (.05, .4, 1500)], -30, PLATE(), 1., 1.42, r); s.hits([(0, 1, 500)], -31, PLATE(), 1., 2.6, r); s.add(L(wet(y.groan(PLATE(), 2.4, lambda t: 11 + 8 * np.sin(2.7 * t), 5), r, .5), -37), .3)
def a3(s): s.gas([(0, .85), (1.9, .7), (2.25, .7), (2.5, 1.15), (6.2, .95)], -25, 560, 90); s.gas([(0, 0), (2.25, 0), (2.4, 1), (6.2, .8)], -31, 1150, 90, 1, pan=.3); s.hits([(0, 1, 700), (.04, .5, 2000)], -36, PLATE(), 1.5, 2.22, OUT(), .8, 90); s.wind(9., -35, whistle=1.3, grass=.2)
def a4(s): s.gas([(0, .9), (5.6, 1.)], -24, 700, 40); s.gas([(0, .5), (1.5, .9), (5.6, .6)], -31, 1500, 40, 1, pan=-.4); s.wind(8., -36, whistle=1.2, grass=.2); s.add(L(y.rattle(s.len(), 5, y.body(1400, 30, .025, .1, .2, 5), 3, 5000), -41)); s.add(L(eq(y.hum(s.len()), lambda f: air(f, 60)), -44))
def b1(s):
    coast(s, 5.5); w = y.deluge(s.len(), K([(0, 0), (.75, 0), (1.05, .45), (1.4, .38), (3.2, .85), (8.5, 1.)]), 41, .4, s.T); s.add(L(eq(wet(w, OUT(), .4), lambda f: air(f, 620) / (1 + (f / 2600) ** 1.2)), -19.5)); s.add(L(eq(y.hum(s.len()), lambda f: air(f, 600)), -50))
def padstart(s): return s.engines('super', PAD, [], -7.5, 150, at=-.7, size=1.2, bang=5.5, rush=.38, drive=.6, room=OUT(), g=.45, spread=.65, up=1.8, shape=K([(0, 1), (2.6, 1.), (4.2, 1.12)]))
def b2(s): s.fo = .16; s.fi = .002; s.add(L(y.deluge(s.len(), one, 42, 1.2, s.T), -24)); s.add(padstart(s), -.7) # the first valves open .55 s before the cut: lead()
def b3(s): s.fo = .2; s.rocket('super', [(0, 1.), (.6, 1.), (2., 1.18), (5.4, 1.15)], -10, 480, warble=.30, drive=.4, spread=.6); s.add(L(eq(y.deluge(s.len(), one, 43, .4, s.T), lambda f: air(f, 620)), -26)); s.add(L(np.stack([y.signal.oaconvolve(y.rocket(s.T - .8 + 0 * c, s.len(), 'super', one, 900)[c], OUT()[c])[:y.S(s.len())] for c in (0, 1)]), -19))
def b7(s): s.fo = .12; s.rocket('super', [(0, 1), (5.1, 1.1)], -11.5, 1100, warble=.85, drive=.3); s.wind(5., -38)
def b4(s):
    s.rocket('super', [(0, .62), (.7, .9), (1.25, 1.35), (1.9, 1.1), (3.8, .85)], -8, 45, bright=1.25, warble=.12, drive=.95, spread=.7); s.rush([(0, .5), (1.2, 1.1), (3.8, .7)], -19, 220); r = TOWER(); s.add(L(y.rattle(s.len(), 26, PLATE(), 9, 900), -23)); s.add(L(y.rattle(s.len(), 9, r, 10, 300), -21))
def b5(s): s.rocket('super', [(0, 1.1), (3.8, .85)], -11, 340, warble=.22, drive=.4); s.wind(12., -33, grass=0)
def b6(s): s.fo = .3; s.rocket('super', [(0, 1.), (4, .82), (8.4, .52)], -12, 620, warble=.5, drive=.3); s.wind(9., -36, grass=0)
# ================================================================ ascent
def onboard(s, lv, th, fc=420, kind='super'): x = y.rocket(s.T, s.len(), kind, K(th), 10, warble=.10, spread=.4); s.add(L(inside(x, fc, 2.2), lv)); s.add(L(y.rattle(s.len(), 14, y.body(240, 40, .05, .35, .3, 6), s.seed, 1100) * K(th)(tt(s.len())), lv - 19))
def c1(s): s.fi = .06; onboard(s, -16, [(0, 1), (10.6, .9)]); s.rush([(0, .45), (5, .75), (10.6, 1.)], -17, 170)
def c2(s): s.fi = .15; s.fo = .15; s.rocket('super', [(0, .95), (7.6, .85)], -15, 2600, warble=1.25, drive=.3); s.wind(5.5, -35); s.add(L(np.stack([y.signal.oaconvolve(y.rocket(s.T - 1.3, s.len(), 'super', one, 3500)[c], OUT()[c])[:y.S(s.len())] for c in (0, 1)]), -21))
def c3(s): onboard(s, -19, [(0, 1), (6.6, .92)], 330); s.rush([(0, .30), (6.6, .18)], -31, 120)
def d1(s): s.add(s.engines('super', [], [1.5 + c for c in CUT], -17, 10, keep=5, hull=(420, 2.), warble=.05, spread=.35, size=2.2, shape=K([(0, 1), (2.8, 1), (3.7, .9)])))
def d0(s):
    r = SKIRT(); s.fo = .14; s.add(L(inside(y.rocket(s.T, s.len(), 'near', one, 10, spread=.3), 150), -29)); s.motor(1.98, .42, -22, 165, room=r, pan=-.1); s.motor(2.28, .42, -23, 151, room=r, seed=1, pan=.35); s.motor(2.29, .42, -23, 140, room=r, seed=2, pan=-.35); s.gas([(0, .5), (.8, .95), (1.55, .5), (1.8, .1), (2.0, 0), (4.2, 0)], -26, 900)
    # ignition as on the engine display: two vacuum engines, a centre engine and the third vacuum engine, two centre engines. The camera hangs between them
    s.add(s.engines('small', [1.97, 2.27, 2.27, 1.80, 2.02, 1.80], [], -9, 8, room=r, g=.4, size=1.2, pump=.8, drive=.8, warble=0, bright=1.2, spread=.7, up=.9)); s.hits([(0, 1, 260), (.03, .7, 900), (.09, .4, 500)], -13, HULL(), 2, 2.42, r)
def d6(s): # the ship lights at .3, the clamps let go at .9
    s.hits([(0, 1, 240), (.035, .8, 700), (.10, .5, 400)], -13, HULL(), 2.5, .90); x = y.rocket(s.T, s.len(), 'near', K([(0, .32), (.28, .34), (.42, .62), (.88, .72), (.98, 1.), (1.6, .8), (2.4, .5), (5.7, .36)]), 10, warble=.12, spread=.6); s.add(L(inside(x, 620, 1.8), -12.5)); s.rush([(0, .08), (.3, .12), (.5, .5), (1.02, 1.), (2.1, .45), (3.2, .12), (5.7, .02)], -17, 210); s.add(L(y.rattle(2.4, 22, y.body(300, 40, .06, .3, .3, 7), 8, 1500) * np.exp(-tt(2.4) / .8), -25), .5)
def d7(s): # on the hull of the booster: the ship lights above it, the clamps open, its flame sweeps down along the steel and fades as it draws away
    s.hits([(0, 1, 240), (.035, .8, 700), (.10, .5, 400)], -14, HULL(), 2.5, .75); x = y.rocket(s.T, s.len(), 'small', K([(0, 0), (.14, 0), (.30, .75), (.55, 1), (1.3, .85), (2.6, .42), (5.6, .14), (7.6, .08)]), 10, warble=.25, spread=.6); s.add(L(inside(x, 700, 1.8), -13)); s.rush([(0, 0), (.2, .1), (.5, 1.), (1.4, .7), (3., .2), (5.6, .08)], -18, 190)
    s.motor(1.5, 1.8, -33, 88, thru=900, gear=13); s.add(L(y.groan(HULL(), 2.8, lambda t: 9 + 6 * np.sin(2.2 * t), 9), -33), 1.1); s.add(L(inside(y.rocket(s.T, s.len(), 'near', one, 10), 170), -26)); [s.gas([(0, 0), (t, 0), (t + .1, 1), (t + d, .5), (t + d + .4, 0), (8, 0)], -25, 900, 40) for t, d in ((4.75, .6), (5.65, .6))]
    s.add(s.engines('near', [5.45 + b for b in BACK], [], -14.5, 60, keep=5, hull=(360, 2.), warble=.05, spread=.4, size=1.5, up=1.6)) # the middle engines light again
def d2(s): s.add(s.engines('near', [.1 + b for b in BACK], [], -13.5, 10, at=-1.25, keep=5, hull=(360, 2.), warble=.05, spread=.4, size=1.5, up=1.6), -1.25)
def d3(s): s.add(s.engines('near', [], [2.8 + J5[i] * .7 for i in range(13, 33)], -15.5, 10, keep=13, hull=(420, 2.), warble=.05, spread=.4, size=2.))
def quiet(s, lv=-46): s.add(L(inside(y.hum(s.len(), 57., ((1, 1), (2, .5), (3, .3), (5, .12), (7, .08))), 300), lv)); s.add(L(y.rattle(s.len(), .9, y.body(420, 30, .16, .6, .4, 8), s.seed, 1300), lv - 2, .1))
def d4(s): quiet(s); [s.add(y.thruster(b - a, 90 + k), a, -8, (-.4, .4, 0)[k]) for k, (a, b) in enumerate(((1.0, 1.5), (3.4, 3.8), (4.8, 5.1)))]; s.motor(2.0, 1.1, -37, 84, thru=800, gear=13); s.add(L(y.groan(HULL(), 1.6, lambda t: 7 + 5 * np.sin(3 * t), 11), -41), 4.0)
def f1(s): x = y.rocket(s.T, s.len(), 'small', one, 10, warble=.04, spread=.35); s.add(L(inside(x, 210, 2.3), -21)); s.add(L(inside(y.tone(np.full(y.S(s.len()), 437.), [(1, 1), (2, .5), (7, .2)], .004, 5)[None].repeat(2, 0), 900, 2.), -41))
def d5(s): s.fi = .06; s.rush([(0, .55), (3, .8), (6.6, 1.1)], -15, 160); s.wind(K([(0, 26), (6.6, 34)]), -27, grass=0, whistle=1.5, low=.2); s.motor(1.2, 1.0, -33, 92, gear=13); s.motor(3.4, .9, -32, 92, gear=13, seed=1)
# ================================================================ booster landing
def e1(s):
    s.fi = .15; coast(s, 6.); s.rush([(0, .35), (1.3, .6), (1.6, .2), (10.4, .0)], -33, 90); s.add(s.engines('near', [1.3 + a for a in LAND], [20.] * 5 + [1.3 + b for b in EIGHT], -10.5, 700, warble=.7, drive=.5, spread=.5, room=OUT(), g=.6, size=1.4, up=1.5))
def e5(s): s.rocket('near', [(0, .75), (4.1, 1.05)], -12, 430, warble=.35, drive=.4); s.wind(10., -34, grass=0)
def thunder(s, kind, t, lv, d): x = y.rocket(s.T, 1.6, kind, K([(0, 1), (.9, 1), (1.05, 0), (1.6, 0)]), d); x = np.pad(x, ((0, 0), (0, y.S(3.4)))); ir = y.outdoors(3.8, 24); x = np.stack([signal.oaconvolve(x[c], ir[c])[:x.shape[1]] for c in (0, 1)]); s.add(L(x[:, y.S(.85):], lv), t - .15) # the roar rolls away over the land after the engines stop
def e2(s):
    s.fo = .5; s.fi = .08; s.add(s.engines('near', [], [9.925, 9.965, 10.005, 6.425, 6.425], -11.5, 560, warble=.40, drive=.4, size=1.2, room=OUT(), g=.4, shape=K([(0, .75), (6.2, 1.)]))); s.motor(3.4, 5.4, -36, 46, gear=17, thru=1400); catch(s, 9.15, -15, 500); thunder(s, 'near', 10.1, -25, 600); s.add(L(y.boom('booster', 25), -10.5, .2), 10.95); s.gas([(0, 0), (10.3, 0), (10.7, 1), (13.5, .7)], -31, 480, 500); s.wind(6., -36)
def e4(s):
    s.fo = .8; s.add(s.engines('near', [], [3.40, 3.44, 3.48], -9, 60, warble=.12, drive=.8, bright=1.2, spread=.7, size=1.2, room=OUT(), g=.35)); s.rush([(0, .7), (3.3, .8), (3.7, .1), (6, 0)], -20, 200); s.motor(.05, 3.2, -25, 52, gear=17); catch(s, 2.6, -9.5, 60); thunder(s, 'near', 3.6, -23, 100); s.gas([(0, 0), (3.7, 0), (4.0, 1), (6, .8)], -25, 620, 60); s.add(L(y.rattle(3.4, 18, PLATE(), 12, 800), -25))
def flames(s, t, lv, tau=2.2): q = tt(s.len()); x = y.spec(s.len(), lambda f, u: bump_(f), 1024, s.seed + 4); fl = np.clip(.5 + .6 * y.slow(q, 3, 13, .4, 5), 0, 2) ** 1.7; s.add(L(x * fl * (q > t) * np.exp(-np.maximum(0, q - t) / tau) * ss(t, t + .3, q), lv))
bump_ = lambda f: y.bump(f, 170, 1.2) / np.sqrt(f / 100)
def e3(s): s.gas([(0, 1), (5.6, .7)], -26, 560, 80); s.gas([(0, .4), (2.2, .9), (5.6, .5)], -33, 1300, 80, 1, pan=.4); flames(s, 0, -26); s.wind(8., -34, grass=0, whistle=1.3); s.add(L(wet(y.groan(TOWER(), 4.6, lambda t: 5 + 5 * np.clip(np.sin(1.9 * t), 0, 1), 13), OUT(), .5), -27), .1); s.hits([(0, 1, 500), (.3, .5, 900), (1.7, .6, 400)], -31, TOWER(), 3, .8, OUT(), .5)
# ================================================================ space
def f2(s):
    s.add(s.engines('small', [], [2.80, 2.83, 2.86, 3.15, 3.18, 3.21], -18.5, 10, hull=(330, 2.1), warble=.04, spread=.35, size=1.4)); quiet(s); [s.add(y.thruster(b - a, 100 + k), a, -7, (.4, -.4, .1)[k]) for k, (a, b) in enumerate(((4.1, 4.8), (5.6, 6.1), (6.5, 7.1)))]
def burn(s, t): quiet(s); s.add(s.engines('small', [t], [], -18.5, 10, hull=(330, 2.), warble=.04, spread=.3, size=1.1, pump=.7, up=1.4))
def f3(s): burn(s, 1.)
def h1(s): burn(s, 1.); s.add(y.thruster(.5, 111), .15, -8, .3); s.add(y.thruster(.4, 112), 4.4, -8, -.3)
def roll(s, t, lv, d=2.2): r = y.body(330, 40, .05, .3, .3, 9); x = y.rattle(d, 34, r, s.seed, 1500) * ss(0, .25, tt(d)) * (1 - ss(d - .7, d, tt(d))); s.add(L(inside(x, 1400, 1.6), lv), t); s.hits([(0, 1, 420), (.06, .5, 1200)], lv + 3, HULL(), 1.5, t)
def g1(s): s.fi = .25; quiet(s, -44); s.motor(.2, 2.3, -27, 62, thru=1100, gear=15); s.hits([(0, 1, 500), (.05, .5, 1300)], -27, HULL(), 1.5, .16); s.hits([(0, 1, 420), (.07, .6, 1000)], -26, HULL(), 1.5, 2.5); roll(s, 3.0, -29)
def g2(s): quiet(s, -45); roll(s, .2, -32, 2.8)
def g3(s): s.fo = .3; s.add(L(inside(y.tone(np.full(y.S(s.len()), 96.), [(1, 1), (2, .5), (3, .3), (6, .12)], .002, 7)[None].repeat(2, 0), 700, 2.), -41)); s.add(L(y.rattle(s.len(), .7, y.body(900, 30, .10, .4, .3, 11), 4, 2600), -43, .1))
# ================================================================ entry
def entry(s, v, lv, fc, st, mot, ml=-32):
    s.rush(v, lv, fc); s.b = eq(s.b, lambda f: 1 / (1 + (f / 900) ** 1.6)); s.add(L(y.static(s.len(), 90, s.seed) * K(v)(tt(s.len())), st)); s.add(L(y.rattle(s.len(), 12, y.body(260, 40, .05, .35, .3, 12), s.seed, 1200) * K(v)(tt(s.len())), lv - 15)); s.add(L(y.groan(HULL(), s.len(), lambda t: 6 + 6 * np.clip(np.sin(1.4 * t + 1), 0, 1), s.seed), lv - 14))
    for k, (a, b) in enumerate(mot): s.motor(a, b, ml, 78 + 6 * (k % 3), seed=k, thru=1600, gear=13, pan=(-.3, .3)[k % 2])
def i1(s): s.fi = .3; entry(s, [(0, .45), (8.6, .8)], -22, 85, -39, ((.6, 1.1), (3.0, .9), (5.4, 1.2)))
def i4(s): entry(s, [(0, .85), (6, .95)], -19, 95, -36, ((.3, 1.0), (2.1, .8), (3.6, 1.0)), -26)
def i2(s): s.fo = .2; s.rush([(0, .8), (8.4, 1.)], -18, 80); s.b = eq(s.b, lambda f: 1 / (1 + (f / 600) ** 1.5)); s.add(L(y.static(s.len(), 120, 5), -36))
def i3(s): entry(s, [(0, .85), (6.4, 1.15)], -16, 120, -38, ((.5, .9), (2.9, 1.1)))
def j0(s): s.rush([(0, .9), (6.4, 1.)], -14, 200); s.wind(K([(0, 30), (6.4, 31)]), -25, grass=0, whistle=1.6, low=.2); s.add(L(y.rattle(s.len(), 20, y.body(260, 40, .05, .35, .3, 12), 5, 1300), -27)); [s.motor(a, b, -28, 84 + 5 * k, seed=k, gear=13, thru=2000, pan=(-.3, .3)[k % 2]) for k, (a, b) in enumerate(((.2, .9), (1.5, 1.1), (3.1, .8), (4.2, .9)))]
def j1(s): s.rush([(0, .85), (4, 1.05), (8, 1.2)], -13.5, 175); s.wind(K([(0, 28), (8, 33)]), -24, grass=0, whistle=2., low=.2); s.motor(1.4, 1.0, -34, 84, gear=13); s.motor(4.0, 1.1, -34, 90, gear=13, seed=1)
def j2(s):
    o = OUT(); coast(s, 5.5, 1); s.fi = .15; s.add(L(y.boom('ship', 26), -14, .2), .22); s.rush([(0, .4), (1.5, .5), (1.9, .1), (9.4, 0)], -34, 90); s.add(s.engines('small', [1.5, 1.62, 1.7], [], -12, 700, warble=.6, drive=.5, room=o, g=.6, size=1.3, up=1.5))
def j3(s):
    s.fo = .4; s.fi = .08; s.add(s.engines('small', [], [10.6, 8.85, 2.5], -11.5, 480, warble=.35, drive=.4, size=1.2, room=OUT(), g=.4, shape=K([(0, .8), (4, .85), (8, 1.1)]))); s.motor(6.6, 3.7, -36, 46, gear=17, thru=1400); catch(s, 9.82, -16, 470); thunder(s, 'small', 10.7, -26, 500); s.gas([(0, 0), (11., 0), (11.4, 1), (16, .7)], -31, 480, 470); s.wind(6., -36)
def j4(s): # the catch again, heard from the top of the tower: the last engine burns below until half a second after the touch
    s.fo = .8; s.add(s.engines('small', [], [5.8, 4.05], -10, 90, warble=.12, drive=.7, bright=1.1, spread=.7, size=1.2, room=OUT(), g=.35)); s.rush([(0, .9), (5.4, .75), (6.1, .1), (8.2, 0)], -21, 200); s.motor(.05, 5.2, -26, 50, gear=17); catch(s, 5.02, -11, 80); thunder(s, 'small', 5.95, -24, 110); s.gas([(0, 0), (6.0, 0), (6.3, 1), (8.2, .7)], -26, 600, 80); s.wind(8., -34, whistle=1.3, grass=.2)
def k1(s): s.fi = .6; coast(s, 6., 1); s.gas([(0, .5), (10, .2)], -42, 480, 330)
# the first valves open under the end of the previous shot
def lead(): s = Shot('b2'); return [(START['b2'] - .7, padstart(s)[:, :y.S(.7)])]
# ================================================================ score: slow chords that carry the long arcs; they step back when it gets loud
def score():
    rng = np.random.default_rng(7); notes = {'D': 146.83, 'E': 164.81, 'F': 174.61, 'G': 196., 'A': 220., 'Bb': 233.08, 'C': 130.81, 'F#': 185., 'B': 246.94}
    seq = [('a1', 0, 'D A E'), ('a3', 0, 'Bb F D'), ('b1', 0, 'G D Bb'), ('b2', 0, 'A E A'), ('b3', .6, 'D A F'), ('b6', 0, 'Bb F D'), ('c1', 0, 'F C A'), ('c2', 0, 'C G E'), ('d1', 2.0, 'D A E'), ('d7', 0, 'Bb F C'), ('d2', 0, 'G D Bb'), ('d3', 0, 'F C G'), ('d4', 0, 'D A F'), ('f1', 0, 'Bb F D'), ('d5', 0, 'G D Bb'), ('e1', 1.3, 'A E A'), ('e5', 0, 'Bb F D'), ('e2', 9.925, 'F C A'), ('f2', 0, 'C G E'), ('f3', 0, 'D A E'), ('g1', 0, 'Bb F C'), ('g2', 0, 'F C A'), ('g3', 0, 'C G D'), ('h1', 0, 'G D Bb'), ('i1', 0, 'D A F'), ('i2', 0, 'Bb F D'), ('i3', 0, 'G D Bb'), ('j0', 0, 'A E A'), ('j1', 1.5, 'F C A'), ('j2', 1.6, 'D A F'), ('j3', 2, 'Bb F D'), ('j3', 10.6, 'F C A'), ('j4', 5.8, 'C G E'), ('k1', 0, 'D A F#')]
    tm = [START[s] + t for s, t, _ in seq] + [TOTAL]; pad = np.zeros((2, N))
    for (s, t, ch), a, b in zip(seq, tm[:-1], tm[1:]):
        ch = ch.split(); a0 = max(0, a - .8); i, j = y.S(a0), min(N, y.S(b + 2.2)); q = np.arange(j - i) / SR; Ld = b - a0; e = np.clip(q / 1.8, 0, 1) ** 1.5 * np.clip((Ld + 2.2 - q) / 2.6, 0, 1) ** 1.3
        for k, n in enumerate(ch):
            for f, g in ((notes[n] / 2, 1.), (notes[n], .55), (notes[n] * 2, .16 if k else .08), (notes[ch[0]] / 4, .8 if k == 0 else 0)):
                if not g: continue
                for side in (0, 1):
                    for det in (-1, 1): f1 = f * (1 + det * .0021 + (side - .5) * .0013); ph = rng.random() * 6.28; x = np.sin(2 * np.pi * f1 * q + ph) + .32 * np.sin(4 * np.pi * f1 * q + ph * 2) + .14 * np.sin(6 * np.pi * f1 * q + ph * 3); pad[side, i:j] += x * e * g * (1 + .25 * np.sin(2 * np.pi * (.07 + .013 * k) * q + side + k)) * .02
    n = y.S(4.2); ir = signal.sosfilt(signal.butter(1, [160, 3800], 'band', fs=SR, output='sos'), rng.standard_normal((2, n)) * np.exp(-np.arange(n) / SR), axis=-1); ir /= np.sqrt((ir ** 2).sum(-1, keepdims=True)); return pad * .75 + np.stack([signal.oaconvolve(pad[c], ir[c])[:N] for c in (0, 1)]) * .55
# the calm shots stay calm, so that the launch has something to rise from
TRIM = dict(a1=-5, a2=-7, a5=-7, a3=-7, a4=-7, b1=-5, c3=-1, d1=-1, d4=-5, f1=-3, d5=-2, e3=-6, f2=-2, f3=-2, g1=-6, g2=-6, g3=-6, h1=-2, i1=-4, i4=-3, i2=-3, i3=-1, j0=-1, j1=-1, k1=-5)
def render(n): s = Shot(n); globals()[n](s); return n, (s.b * db(TRIM.get(n, 0))).astype(np.float32), s.fi, s.fo
def follow(p, up, down): # envelope at 1 kHz
    o = np.empty_like(p); v = 0.; a, b = np.exp(-1 / (1000 * up)), np.exp(-1 / (1000 * down))
    for i, x in enumerate(p): v = x + (v - x) * (a if x > v else b); o[i] = v
    return o
if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else [n for n, _ in cuts]
    with mp.Pool(10) as pool: y.prepare(pool); parts = pool.map(render, only, 1)
    fx = np.zeros((2, N + y.S(TAIL + 1)))
    for n, b, fi, fo in parts:
        q = np.arange(b.shape[1]) / SR; g = np.minimum(1, q / fi) ** .7 * np.where(q > DUR[n], np.clip(1 - (q - DUR[n]) / fo, 0, 1) ** 1.3, 1); i = y.S(START[n]); fx[:, i:i + b.shape[1]] += b * g
    if 'b2' in only:
        for t, x in lead(): fx[:, y.S(t):y.S(t) + x.shape[1]] += x
    fx = fx[:, :N]; print('effects ready')
    k = SR // 1000; loud = np.sqrt(np.pad((fx ** 2).mean(0), (0, -N % k)).reshape(-1, k).mean(1)); duck = 1 / (1 + (follow(loud, .25, 1.6) / db(-19)) ** 1.1); duck = np.interp(np.arange(N) / SR, np.arange(len(duck)) / 1000, duck)
    pad = score(); pad = L(pad, -27, 3.) * (.45 + .55 * duck); a, b = START['k1'], TOTAL; q = np.arange(N) / SR; mix = fx + pad * np.interp(q, [0, 3, a, a + 1.5, b - 2.6, b], [0, .8, 1, 1.7, 1.3, 0])
    mix = signal.sosfilt(signal.butter(2, 23, 'high', fs=SR, output='sos'), mix, axis=-1) * db(2.5)
    pk = np.pad(np.abs(mix).max(0), (0, -N % k)).reshape(-1, k).max(1); pk = np.maximum.reduce([np.roll(pk, -j) for j in range(5)]); need = np.minimum(1, .80 / np.maximum(pk, 1e-6))
    red = follow(-np.log(need), .0012, .18); g = np.interp(np.arange(N) / SR, (np.arange(len(red)) + .5) / 1000, np.exp(-red)); mix = np.tanh(mix * g) / np.tanh(.8) * .84; mix *= np.minimum(1, (N - np.arange(N)) / SR / 1.8) # limiter that looks ahead, then a soft ceiling
    wavfile.write(sys.argv[1], SR, (mix.T * 32767).astype(np.int16)); print('ok', round(TOTAL, 2), 's, peak', round(float(np.abs(mix).max()), 2), 'most limiting dB', round(float(red.max() * 8.686), 1))

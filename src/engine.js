// engine.js - Raptor 3 (sea level) and Raptor 3 Vacuum. Origin at the nozzle exit plane centre, z up, front (stencilled number) = +X, +Y = viewer's right.
// Profiles were scaled from public photographs; see docs/spec.md.
import { Geo, V, M, D2R, TAU, smooth, fillet, circle } from './kernel.js';
import { text } from './font.js';
import { LUG, bearing } from './tvc.js';
const C = V.cyl;

// powerhead above the throat; dz lifts it for the vacuum engine
function powerhead(g, q, o) {
  const s = n => Math.max(6, Math.round(n * q)), z = h => h + (o.dz || 0);
  // chamber with bands
  g.m('eng_black').revolve([[.165, z(1.44)], [.16, z(1.52)], [.168, z(1.575)], [.205, z(1.60)], [.232, z(1.612)], [.24, z(1.63)], [.232, z(1.648)], [.214, z(1.66)], [.212, z(1.69)], [.225, z(1.70)], [.236, z(1.712)], [.24, z(1.725)], [.232, z(1.742)], [.222, z(1.75)], [.222, z(1.83)], [.215, z(1.88)]], s(72));
  // large coolant torus, thinner at the back, feeding the left down-pipe
  g.m('eng_black').tube(Array.from({ length: s(72) }, (_, i) => C(.235, 360 * i / s(72), z(1.862))), (t) => .042 + .016 * Math.cos((t * 360 + 75) * D2R), s(14), { closed: true, up: [0, 0, 1] });
  // injector / manifold disk with segmented rim
  g.m('steel_gold').revolve([[.2, z(1.905)], [.255, z(1.905)], [.255, z(1.915)], [.2, z(1.915)]], s(64));
  g.m('eng_black').revolve([[.2, z(1.912)], [.292, z(1.912)], [.302, z(1.922)], [.302, z(1.955)], [.296, z(1.96)], [.296, z(1.985)], [.302, z(1.99)], [.302, z(2.018)], [.292, z(2.03)], [.262, z(2.036)], [.262, z(2.052)], [.25, z(2.06)], [.235, z(2.062)], [.235, z(2.082)], [.222, z(2.09)], [.17, z(2.09)]], s(96));
  for (let i = 0; i < 24; i++) { const a = 360 * i / 24 + 4; g.with(M.radial(.3, a, z(1.94)), h => { h.m('eng_black').cbox(.002, 0, 0, .014, i % 3 ? .012 : .05, .04, .003); h.cbox(.002, 0, .063, .014, i % 3 ? .012 : .05, .03, .003); }); }
  g.m('eng_dark').boltCircle(.277, 48, .0075, .012, z(2.033)); g.boltCircle(.245, 40, .006, .01, z(2.061));
  // silver clevis ring
  g.m('steel_cast').revolve([[.17, z(2.085)], [.192, z(2.088)], [.198, z(2.1)], [.196, z(2.16)], [.202, z(2.17)], [.202, z(2.18)], [.17, z(2.186)]], s(72));
  for (let i = 0; i < 12; i++) {
    const a = 360 * i / 12 + (i % 2 ? 5 : -5) + 15;
    g.with(M.radial(.2, a, z(2.13)), h => { h.m('steel_cast'); h.cyl([-.02, 0, 0], [.034, 0, 0], .032, .03, s(16)); h.m('steel_bright').cyl([.03, 0, 0], [.044, 0, 0], .021, .019, 6); h.m('eng_dark').cyl([.043, 0, 0], [.0445, 0, 0], .009, .009, 8); h.m('steel_cast').cbox(-.005, 0, .035, .035, .03, .03, .005); });
  }
  // heat tinted joint + cast preburner body
  g.m('steel_tint').revolve([[.17, z(2.184)], [.2, z(2.186)], [.2, z(2.206)], [.19, z(2.21)]], s(64));
  g.m('eng_dark').revolve([[.19, z(2.208)], [.212, z(2.212)], [.214, z(2.236)], [.2, z(2.246)]], s(64));
  const bump = (a, i, n) => { const k = Math.sin(Math.PI * i / n); return k * (.012 * Math.sin(3 * a * D2R + 1) + .009 * Math.sin(5 * a * D2R + 2.2) + .006 * Math.sin(9 * a * D2R)); };
  const body = smooth([[.2, 2.245], [.196, 2.262], [.206, 2.285], [.19, 2.305], [.186, 2.325], [.204, 2.352], [.2, 2.372], [.194, 2.395], [.212, 2.42], [.222, 2.45], [.226, 2.49], [.21, 2.525], [.19, 2.55]], 5);
  g.m('eng_cast').revolve(body.map(p => [p[0], z(p[1])]), s(84), { mod: (a, i) => bump(a, i, body.length - 1) });
  // ports with castellated nuts
  for (let i = 0; i < 10; i++) {
    const a = i * 36 + (i % 2 ? 3 : -2), t = i % 3 === 1;
    g.with(M.mul(M.radial(.19, a, z(2.47)), M.ry(-8)), h => {
      h.m('eng_cast').cyl([0, 0, 0], [.062, 0, 0], .044, .04, s(20)); h.m(t ? 'steel_bright' : 'eng_dark').cyl([.058, 0, 0], [.07, 0, 0], .043, .043, s(24)); h.m('eng_dark').cyl([.066, 0, 0], [.094, 0, 0], .031, .028, s(18));
      for (let k = 0; k < 9; k++) { const b = 40 * k * D2R; h.with(M.basis([1, 0, 0], [0, Math.cos(b), Math.sin(b)], [0, -Math.sin(b), Math.cos(b)]), w => w.box(.082, .031, 0, .022, .008, .009)); } h.cyl([.093, 0, 0], [.1, 0, 0], .014, .012, 6);
    });
  }
  // small igniter branch with bright fitting
  g.m('eng_dark').pipe([C(.2, 22, z(2.53)), C(.262, 22, z(2.525)), C(.262, 22, z(2.42)), C(.236, 26, z(2.36))], .011, .025, 8); g.with(M.radial(.262, 22, z(2.405)), h => h.m('steel_bright').cbox(0, 0, 0, .034, .03, .03, .004));
  // top plate, studs, gimbal hub and inlet port
  g.m('eng_cast').revolve([[.19, z(2.545)], [.236, z(2.555)], [.248, z(2.566)], [.248, z(2.592)], [.24, z(2.6)], [.16, z(2.602)], ...(o.gimbal ? [[.14, z(2.604)]] : [[.142, z(2.612)], [.136, z(2.73)], [.128, z(2.745)]])], s(72));
  for (let i = 0; i < 18; i++) { const p = C(.2, 20 * i, z(2.6)); g.m('steel_bright').cyl(p, [p[0], p[1], p[2] + .055], .0095, .0095, 8); g.m('steel_cast').cyl(p, [p[0], p[1], p[2] + .02], .0165, .0165, 6); }
  if (o.gimbal) bearing(g, z, s); else { g.m('steel_cast').revolve([[.13, z(2.74)], [.137, z(2.748)], [.137, z(2.772)], [.118, z(2.778)], [.112, z(2.79)], [.112, z(2.862)], [.122, z(2.868)], [.122, z(2.892)], [.108, z(2.9)], [.092, z(2.9)], [.092, z(2.8)], [0, z(2.8)]], s(56));
  g.m('steel_bright').boltCircle(.127, 20, .005, .008, z(2.772)); g.m('eng_dark').torus(.114, .005, z(2.83), s(48), 6);
  for (let i = 0; i < 8; i++) g.m('steel_cast').with(M.radial(.15, 45 * i + 12, z(2.665)), h => h.cbox(0, 0, 0, .03, .014, .1, .004)); }

  // --- fuel turbopump column on the right (+Y), slightly behind
  const fx = -.09, fy = .5, F = M.t(fx, fy, 0);
  g.with(F, h => {
    h.m('eng_black').revolve([[0, z(1.43)], [.05, z(1.43)], [.075, z(1.46)], [.082, z(1.52)], [.086, z(1.6)], [.1, z(1.62)], [.104, z(1.64)], [.096, z(1.66)], [.094, z(1.71)], [.106, z(1.73)], [.112, z(1.75)], [.104, z(1.775)], [.104, z(1.83)], [.12, z(1.86)], [.126, z(1.89)], [.118, z(1.92)], [.118, z(1.97)], [.146, z(1.99)], [.15, z(2.0)], [.15, z(2.06)], [.143, z(2.072)]], s(48));
    h.m('eng_dark').boltCircle(.133, 24, .0065, .012, z(2.07));
    // shrouded housing with a stitched bolt seam (upper right canister)
    h.m('eng_shroud').revolve(smooth([[.12, 2.075], [.15, 2.085], [.162, 2.12], [.164, 2.2], [.163, 2.28], [.152, 2.34], [.12, 2.37], [.07, 2.382], [0, 2.385]], 3).map(p => [Math.max(0, p[0]), z(p[1])]), s(48));
    h.m('eng_dark').revolve([[.163, z(2.212)], [.17, z(2.214)], [.17, z(2.222)], [.163, z(2.224)]], s(48)); h.m('steel_bright'); for (let i = 0; i < 44; i++) h.with(M.radial(.165, 360 * i / 44, z(2.232)), k => k.cyl([0, 0, 0], [.006, 0, 0], .0048, .0036, 6));
    h.m('eng_cast').cyl([0, 0, z(2.37)], [0, 0, z(2.46)], .075, .07, s(28)); h.revolve([[.07, z(2.45)], [.095, z(2.455)], [.095, z(2.475)], [0, z(2.48)]], s(28)); h.m('steel_bright').boltCircle(.082, 14, .006, .02, z(2.475));
    for (let i = 0; i < 5; i++) h.with(M.radial(.09, -60 + i * 55, z(2.42)), k => { k.m('eng_dark').cyl([-.03, 0, 0], [.04, 0, 0], .02, .018, 10); k.m('steel_cast').cyl([.035, 0, 0], [.048, 0, 0], .022, .022, 6); });
  });
  // pump discharge elbow into the throat manifold
  g.m('eng_black').pipe([[fx, fy, z(1.5)], [fx, fy, z(1.36)], [fx + .02, fy - .16, z(1.30)], [.0, .25, z(o.throatRing ?? 1.47)]], .068, .1, s(20));
  g.torus; g.with(M.along([fx, fy, z(1.40)], [fx, fy, z(1.44)]), h => h.revolve([[.066, 0], [.088, .004], [.088, .03], [.066, .034]], s(28)));
  // cross-over from the pump to the main injector disk
  g.m('eng_black').pipe([[fx, fy, z(1.93)], [fx + .02, fy - .16, z(1.94)], [fx + .04, .24, z(1.95)]], .07, .05, s(18));
  g.m('eng_cast').pipe([[fx, fy - .02, z(2.3)], [fx - .02, fy - .2, z(2.34)], [-.06, .15, z(2.36)]], .06, .06, s(18));
  // big arched coolant line: pump head -> over the front right -> down to the bell / throat
  g.m('eng_black').pipe([[fx + .04, fy - .02, z(2.33)], [fx + .2, fy - .03, z(2.36)], ...(o.gimbal ? [[.33, .45, z(2.22)], [.36, .40, z(1.75)]] : [[.3, .36, z(2.18)], [.31, .3, z(1.75)]]), [.24, .2, z(o.bellFeed ?? 1.5)], [.17, .15, z((o.bellFeed ?? 1.5) - .03)]], .044, .1, s(16));

  // bare sleeves between the painted halves of the ducts, as on the footage from the booster's aft camera
  { const sleeve = (p, q, r, l) => g.with(M.along(p, q), h => { h.m('steel_bright').revolve([[r, 0], [r + .0035, .003], [r + .0035, l - .003], [r, l]], s(28)); h.m('eng_black').revolve([[r, -.016], [r + .009, -.013], [r + .009, -.001], [r, .001]], s(28)); h.revolve([[r, l - .001], [r + .009, l + .001], [r + .009, l + .013], [r, l + .016]], s(28)); });
    if (o.gimbal) { const A = [.33, .45, z(2.22)], B = [.36, .40, z(1.75)], at = t => A.map((v, i) => v + (B[i] - v) * t); sleeve(at(.30), at(.42), .044, .055); sleeve(at(.72), at(.8), .044, .03); } else { const A = [.3, .36, z(2.18)], B = [.31, .3, z(1.75)], at = t => A.map((v, i) => v + (B[i] - v) * t); sleeve(at(.30), at(.42), .044, .05); sleeve(at(.72), at(.8), .044, .03); }
    sleeve([-.342, -.06, z(2.06)], [-.352, -.06, z(2.095)], .070, .032); sleeve([fx, fy, z(1.468)], [fx, fy, z(1.445)], .068, .024); }

  // --- left shrouded valve canister (-Y)
  g.with(M.t(.02, -.36, 0), h => {
    const pr = smooth([[0, 2.02], [.09, 2.022], [.118, 2.04], [.122, 2.08], [.122, 2.2], [.112, 2.25], [.08, 2.27], [0, 2.275]], 3).map(p => [Math.max(0, p[0]), z(p[1])]);
    h.m('eng_shroud').revolve(pr, s(40), { mod: (a, i) => (pr[i][0] > .05 ? .012 * Math.cos(2 * a * D2R) : 0) });
    h.m('eng_dark').torus(.128, .004, z(2.112), s(40), 6); h.m('steel_bright'); for (let i = 0; i < 34; i++) h.with(M.radial(.125, 360 * i / 34, z(2.124)), k => k.cyl([0, 0, 0], [.007, 0, 0], .0046, .0036, 6));
    h.m('eng_black').cyl([0, 0, z(1.9)], [0, 0, z(2.03)], .05, .06, s(20)); h.m('eng_shroud').with(M.t(.05, -.03, z(1.955)), k => k.cbox(0, 0, 0, .13, .1, .09, .022)); h.m('steel_cast').with(M.t(.08, -.03, z(2.004)), k => k.box(0, 0, 0, .07, .09, .006));
  });
  g.m('eng_cast').pipe([[.02, -.36, z(2.15)], [.01, -.24, z(2.2)], [0, -.14, z(2.24)]], .052, .05, s(16));
  // oxygen side duct and gas-gas elbow at the back
  g.m('eng_black').pipe([[-.24, -.05, z(2.0)], [-.34, -.06, z(2.02)], [-.36, -.06, z(2.24)], [-.3, -.05, z(2.36)], [-.15, -.02, z(2.38)]], .07, .09, s(18));
  g.with(M.along([-.355, -.06, z(2.1)], [-.358, -.06, z(2.14)]), h => { h.revolve([[.07, 0], [.095, .003], [.095, .036], [.07, .04]], s(28)); h.m('steel_cast').boltCircle(.083, 14, .0055, .01, .037); });
  g.m('eng_shroud').with(M.t(-.33, .2, z(2.0)), h => { h.cbox(0, 0, .02, .16, .2, .24, .03); h.m('steel_bright'); for (let i = 0; i < 6; i++) for (const y of [-.08, .08]) h.with(M.t(-.082, y, -.07 + i * .036), k => k.cyl([0, 0, 0], [-.006, 0, 0], .004, .003, 6)); });
  g.m('eng_shroud').with(M.t(-.3, -.24, z(1.9)), h => h.cbox(0, 0, 0, .15, .14, .2, .025));

  // --- small bore lines, harnesses, sensor bosses
  const nut = (p, to, r, m) => g.with(M.along(p, to), h => { h.m(r < .0095 ? 'steel_cast' : m).cyl([0, 0, -r * .6], [0, 0, r * 1.1], r * 2.1, r * 2.1, s(10)); h.cyl([0, 0, r * 1.1], [0, 0, r * 3.4], r * 1.85, r * 1.85, 6); h.cyl([0, 0, r * 3.4], [0, 0, r * 4.6], r * 1.35, r * 1.2, s(8)); });
  const L = (pts, r = .008, m = 'eng_dark', b = .09) => { g.m(m).pipe(pts, r, b, Math.max(6, s(8)), { bs: 4 }); const n = pts.length; nut(pts[0], pts[1], r, m); nut(pts[n - 1], pts[n - 2], r, m); };
  for (const y of [-1, 1]) L([C(.236, 90 * y, z(1.63)), C(.262, 90 * y, z(1.62)), C(.262, 84 * y, z(1.52)), C(.2, 78 * y, z(1.478))], .0115, 'steel_warm', .03); // chrome pigtails
  L([[.1, -.36, z(2.02)], [.14, -.33, z(1.9)], [.13, -.31, z(1.75)], [.09, -.33, z(1.66)], [.03, -.29, z(1.56)], [.02, -.245, z(1.495)]], .013);
  L([[.05, -.4, z(2.26)], [.08, -.38, z(2.45)], [.12, -.3, z(2.61)], [.12, -.2, z(2.7)], [.094, -.096, z(2.7)]], .0075, 'steel_bright');
  L([[-.02, -.42, z(2.24)], [.0, -.44, z(2.42)], [.0, -.36, z(2.63)], [.01, -.25, z(2.685)], [.015, -.134, z(2.685)]], .01);
  L([[.03, .555, z(2.345)], [.08, .5, z(2.52)], [.12, .36, z(2.64)], [.11, .23, z(2.7)], [.068, .117, z(2.7)]], .01);
  L([[-.02, .6, z(2.34)], [-.02, .62, z(1.9)], [.06, .52, z(1.72)], [.1, .36, z(1.62)], [.1, .22, z(1.62)]], .009);
  L([[-.03, .33, z(1.985)], [.03, .36, z(1.88)], [.05, .37, z(1.78)], [.02, .37, z(1.62)], [-.03, .27, z(1.56)], [-.05, .215, z(1.5)]], .009);
  L([[-.262, .27, z(2.12)], [-.2, .33, z(2.17)], [-.12, .36, z(2.3)], [-.05, .28, z(2.5)], [-.02, .2, z(2.54)]], .012);
  L([[-.36, -.2, z(1.98)], [-.42, -.14, z(2.2)], [-.33, -.14, z(2.54)], [-.23, -.1, z(2.685)], [-.121, -.054, z(2.685)]], .014, 'steel_cast', .06);
  L([[-.36, .18, z(2.1)], [-.42, .1, z(2.3)], [-.31, .1, z(2.57)], [-.22, .08, z(2.69)], [-.126, .048, z(2.69)]], .011, 'steel_cast', .06);
  L([[.128, -.322, z(2.1)], [.18, -.28, z(2.13)], [.24, -.18, z(2.22)], [.25, -.1, z(2.34)], [.203, -.058, z(2.42)]], .006, 'steel_cast', .04);
  L([[.058, .444, z(2.15)], [.14, .405, z(2.17)], [.25, .28, z(2.24)], [.25, .14, z(2.3)], [.19, .092, z(2.42)]], .006, 'steel_cast', .04);
  // corrugated flex harness
  g.m('eng_dark').tube(fillet([[-.03, .48, z(2.475)], [-.02, .46, z(2.62)], [0, .3, z(2.735)], [-.03, .13, z(2.69)]], .07, 10), (t, i) => i % 2 ? .021 : .017, s(12));
  for (const [a, h, r] of [[-40, 1.78, .222], [62, 1.8, .222], [160, 1.78, .222], [205, 1.71, .235]]) g.with(M.radial(r, a, z(h)), k => { k.m('steel_cast').cyl([-.01, 0, 0], [.018, 0, 0], .014, .014, 6); k.m('eng_dark').cyl([.018, 0, 0], [.045, 0, 0], .008, .007, 8); });
  if (o.sn) { g.m('stencil'); text(g, 'TCA SN ' + o.sn, .052, (x, y) => C(.2224, 14 + x / .222 / D2R, z(1.765) + y), { w: .8, sub: .2 }); }
}

const BELL = smooth([[.65, 0], [.64, .1], [.62, .2], [.6, .3], [.577, .4], [.55, .5], [.52, .6], [.486, .7], [.45, .8], [.41, .9], [.385, .965]], 3), BELLV = smooth([[.728, 1.85], [.675, 1.9], [.595, 2.1], [.52, 2.3], [.44, 2.5], [.335, 2.7]], 4); BELLV[0] = [.72, 1.85];
/** radius of the painted surfaces at height h: bell, cone below the throat, injector collar, vacuum bell */
const along = P => h => { for (let i = 1; i < P.length; i++) if (h <= P[i][1]) { const a = P[i - 1], b = P[i]; return a[0] + (b[0] - a[0]) * (h - a[1]) / (b[1] - a[1] || 1); } return P[P.length - 1][0]; };
export const SKIN = { bell: along(BELL), cone: along([[.35, 1.17], [.318, 1.235], [.29, 1.29], [.262, 1.335]]), collar: () => .222, vac: along(BELLV) };
/** lettering sprayed on a turned surface: follows its outline within half a millimetre. az = direction it faces, z0 = lower edge */
export const spray = (g, str, h, R, az, z0, w) => { g.m('stencil'); const r0 = R(z0 + h / 2); return text(g, str, h, (x, y) => C(R(z0 + y) + .0004, az + x / r0 / D2R, z0 + y), { w, sub: .2 }); };
export function raptorSL(o = {}) {
  const q = o.q || 1, s = n => Math.max(6, Math.round(n * q)), g = new Geo('Raptor3_SL');
  const bell = BELL;
  // outer wall, up to the manifold and cone to the throat
  g.m('bell_black').revolve([[.628, 0], [.652, 0], [.655, .004], [.655, .022], [.65, .028], ...bell.slice(2)], s(120), { v: (p) => p[1] });
  g.m('eng_black').revolve([[.385, .965], [.39, .968], [.39, .986], [.38, .99], [.372, 1.02], [.366, 1.045], [.372, 1.05], [.372, 1.062], [.362, 1.07], [.352, 1.12], [.35, 1.17]], s(120));
  g.m('eng_dark'); for (let i = 0; i < 60; i++) g.with(M.radial(.372, 6 * i, 1.056), h => h.cyl([-.002, 0, 0], [.006, 0, 0], .004, .003, 5));
  g.m('bell_black').revolve([[.35, 1.17], [.318, 1.235], [.29, 1.29], [.262, 1.335], [.232, 1.375], [.222, 1.392], [.226, 1.4], [.226, 1.412], [.212, 1.42], [.17, 1.45]], s(120));
  // inner wall
  const inn = bell.map(p => [p[0] - .02 - .004 * Math.min(1, p[1]), p[1]]);
  g.m('nozzle_in').revolve([[.628, 0], ...inn.slice(1), [.33, 1.06], [.27, 1.2], [.2, 1.34], [.145, 1.45], [.132, 1.5], [.14, 1.55], [.18, 1.62], [.19, 1.8], [0, 1.81]], s(120), { flip: true, v: p => p[1] });
  g.m('eng_dark').revolve([[.188, 1.795], [.16, 1.792], [0, 1.79]], s(48), { flip: true });
  // manifolds: bell inlet ring (with left tangential inlet) and throat ring
  g.m('eng_black').tube(Array.from({ length: s(96) }, (_, i) => C(.365, 360 * i / s(96), 1.2)), t => .044 + .012 * Math.cos((t * 360 + 60) * D2R), s(16), { closed: true, up: [0, 0, 1] });
  g.tube(Array.from({ length: s(84) }, (_, i) => C(.222, 360 * i / s(84), 1.47)), t => .046 + .016 * Math.cos((t * 360 - 70) * D2R), s(16), { closed: true, up: [0, 0, 1] });
  // left coolant down-comer: injector torus -> out -> bell manifold, with branch
  g.pipe([C(.235, -78, 1.862), C(.33, -84, 1.86), C(.43, -88, 1.72), C(.44, -88, 1.58), C(.39, -84, 1.3), C(.36, -78, 1.215)], .046, .12, s(18));
  g.pipe([C(.44, -88, 1.62), C(.46, -98, 1.5), C(.42, -112, 1.4), C(.25, -118, 1.46)], .042, .1, s(16));
  for (const [p, d] of [[C(.443, -88, 1.665), [0, 0, 1]], [C(.4, -84.6, 1.345), V.norm(V.sub(C(.44, -88, 1.58), C(.39, -84, 1.3)))]]) g.with(M.along(p, V.add(p, d)), h => h.revolve([[.045, -.008], [.053, -.006], [.053, .006], [.045, .008]], s(24)));
  powerhead(g, q, { sn: o.sn, gimbal: o.gimbal });
  // stencilled number on the bell
  if (o.num) spray(g, String(o.num), .2, SKIN.bell, o.numAz || 0, .62, 1.05);
  // gimbal actuator lugs
  if (o.gimbal) for (const y of [-1, 1]) { const a = Math.atan2(LUG[1] * y, LUG[0]) / D2R; g.m('eng_cast').with(M.radial(.225, a, LUG[2] - .005), h => h.cbox(0, 0, 0, .13, .20, .13, .022)); for (const k of [-.080, .080]) g.cbox(LUG[0] - .02, LUG[1] * y + k, LUG[2] - .005, .17, .022, .115, .008); g.m('steel_cast'); for (const k of [-.094, .094]) g.cyl([LUG[0], LUG[1] * y + k, LUG[2]], [LUG[0], LUG[1] * y + k * 1.12, LUG[2]], .030, .028, 6); }
  return g;
}

/** stencils of one engine: number on the bell (az = direction it faces) and serial number on the injector dome */
export function stencil(kind, num, az = 0, sn = null) {
  const g = new Geo('Stencil_' + num); if (kind === 'vac') return spray(g, String(num), .22, SKIN.vac, az, 2.32, 1.05);
  spray(g, String(num), .17, SKIN.bell, az, .68, 1.15); if (sn) spray(g, 'TCA SN ' + sn, .044, SKIN.collar, 12, 1.7565, .85); return g;
}
export function raptorVac(o = {}) {
  const q = o.q || 1, s = n => Math.max(6, Math.round(n * q)), g = new Geo('Raptor3_Vacuum');
  const low = smooth([[1.15, 0], [1.128, .15], [1.1, .3], [1.068, .5], [1.03, .7], [1.0, .85], [.93, 1.15], [.85, 1.45], [.742, 1.8]], 3);
  // lower extension: brazed corrugated skin (alternating ribs)
  const n = s(260); const rib = (a, i, k) => (k % 2 ? .0055 : 0);
  g.m('rvac_metal').revolve([[1.135, 0], [1.155, 0], [1.155, .02], ...low.slice(1)], n - n % 2, { mod: rib, v: p => p[1], tint: (a, k) => (k % 2 ? .82 : 1.05) * (.9 + .2 * Math.abs(Math.sin(k * 12.9898) * 43758.5453 % 1)) });
  g.m('rvac_in').revolve([[1.135, 0], ...low.slice(1).map(p => [p[0] - .018, p[1]]), [.65, 1.9], [.565, 2.1], [.485, 2.3], [.4, 2.5], [.29, 2.7], [.18, 2.89], [.132, 3.0], [.14, 3.05], [.18, 3.12], [.19, 3.3], [0, 3.31]], s(140), { flip: true, v: p => p[1] });
  // stiffener, bands and joint ring
  g.m('rvac_band').revolve([[1.1, .27], [1.185, .272], [1.19, .28], [1.19, .325], [1.185, .333], [1.095, .335]], s(160)); g.m('steel_cast'); for (let i = 0; i < 48; i++) g.with(M.radial(1.188, 7.5 * i, .302), h => h.cyl([0, 0, 0], [.009, 0, 0], .009, .008, 6));
  g.m('steel_cast').revolve([[1.0, .838], [1.016, .84], [1.016, .858], [.998, .86]], s(160)); for (let i = 0; i < 6; i++) g.with(M.radial(0, 60 * i + 14, 0), h => { h.m('rvac_band'); const pts = low.filter(p => p[1] > .3).map(p => [p[0] + .014, 0, p[1]]); for (let k = 0; k + 1 < pts.length; k++) h.beam(pts[k], pts[k + 1], .02, .05, [1, 0, 0]); });
  g.m('eng_black').revolve([[.735, 1.79], [.772, 1.795], [.776, 1.805], [.776, 1.84], [.768, 1.85], [.735, 1.855]], s(140)); g.m('eng_dark'); for (let i = 0; i < 60; i++) { const p = C(.757, 6 * i, 1.849); g.cyl(p, [p[0], p[1], p[2] + .014], .0085, .008, 6); }
  g.tube(Array.from({ length: s(120) }, (_, i) => C(.75, 360 * i / s(120), 1.89)), .022, s(10), { closed: true, up: [0, 0, 1] });
  // dark regeneratively cooled bell
  const up = BELLV;
  g.m('bell_black').revolve(up, s(120), { v: p => p[1] }); g.revolve([[.335, 2.7], [.27, 2.82], [.226, 2.89], [.17, 2.95]], s(96));
  g.m('eng_black').tube(Array.from({ length: s(96) }, (_, i) => C(.33, 360 * i / s(96), 2.725)), t => .04 + .01 * Math.cos((t * 360 + 60) * D2R), s(16), { closed: true, up: [0, 0, 1] });
  g.tube(Array.from({ length: s(84) }, (_, i) => C(.222, 360 * i / s(84), 2.97)), t => .046 + .016 * Math.cos((t * 360 - 70) * D2R), s(16), { closed: true, up: [0, 0, 1] });
  g.pipe([C(.235, -78, 3.362), C(.33, -84, 3.36), C(.43, -88, 3.22), C(.44, -88, 3.06), C(.38, -84, 2.82), C(.33, -78, 2.735)], .046, .12, s(18)); g.pipe([C(.44, -88, 3.12), C(.46, -98, 3.0), C(.42, -112, 2.9), C(.25, -118, 2.96)], .042, .1, s(16));
  g.pipe([C(.44, -60, 3.0), C(.55, -58, 2.6), C(.78, -56, 2.05), C(.77, -56, 1.9)], .03, .15, s(12));
  powerhead(g, q, { dz: 1.5, sn: o.sn });
  if (o.num) spray(g, String(o.num), .22, SKIN.vac, 0, 2.32, 1.05);
  // support struts to the thrust structure are part of the ship
  return g;
}

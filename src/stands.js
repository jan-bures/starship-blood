// stands.js - ground support stands that hold a separated stage upright (stage base sits at z = 0, feet at z = -H)
import { Geo, Node, V, M, D2R, TAU } from './kernel.js';
export const STAND_H = 6.6;
const C = V.cyl;
export function stand(name, o = {}) {
  const RL = 'deck_light', CL = 'clamp_grey', g = new Geo(name), H = o.h || STAND_H, n = o.legs || 6, R = 4.5, main = o.mat || 'stand_black', rot = o.rot || 0;
  // ring girder the skirt rests on: box section with a machined bearing face and stiffener ribs
  g.m(main).revolve([[4.18, -.02], [4.18, -1.0], [4.95, -1.0], [4.95, -.14], [4.62, -.02], [4.18, -.02]].reverse(), 128); g.m('steel_cast').revolve([[4.36, .0], [4.36, -.03], [4.62, -.03], [4.62, .0]].reverse(), 128);
  g.m(main); for (let i = 0; i < 48; i++) g.with(M.rz(7.5 * i), h => h.box(5.02, 0, -.6, .15, .03, .78)); g.revolve([[4.95, -.98], [5.14, -.98], [5.14, -.94], [4.95, -.94]], 128);
  // hold-down clamps with screw jacks
  for (let i = 0; i < 12; i++) g.with(M.rz(30 * i + 15 + rot), h => { h.m(CL).cbox(4.86, 0, .06, .42, .46, .30, .03); h.cbox(4.64, 0, .27, .30, .30, .14, .02); h.m('steel_bright').cyl([4.98, 0, .2], [4.98, 0, .62], .045, .045, 16); h.m('steel_cast').cyl([4.98, 0, .36], [4.98, 0, .43], .1, .1, 6); h.m(main).cbox(5.02, 0, -.28, .22, .3, .4, .02); });
  // raked legs: tapered box columns, foot plates and tie beams
  const top = a => C(4.62, a, -1.0), bot = a => C(5.75, a, -H + .12); for (let i = 0; i < n; i++) { const a = 360 * i / n + rot, t = top(a), b = bot(a), s = C(1, a + 90, 0); g.m(main).beam(b, t, .62, .5, s); for (const k of [-1, 1]) g.beam(V.mad(b, s, k * .29), V.mad(t, s, k * .29), .06, .66, s); g.with(M.mul(M.rz(a), M.t(5.8, 0, -H)), h => { h.m('steel_cast').cbox(0, 0, .05, 1.25, 1.1, .1, .01); for (const x of [-.5, .5]) for (const y of [-.42, .42]) { h.cyl([x, y, .1], [x, y, .2], .035, .035, 12); h.cyl([x, y, .1], [x, y, .14], .06, .06, 6); } h.m(main); for (const y of [-.36, .36]) h.box(0, y, .35, 1.0, .04, .5); }); }
  for (let i = 0; i < n; i++) { const a = 360 * i / n + rot, b = 360 * (i + 1) / n + rot, q = (A, k) => V.lerp(bot(A), top(A), k); if (i !== (o.open ?? 0)) { g.m(main).beam(q(a, .1), q(b, .1), .3, .32); const m = V.lerp(q(a, .1), q(b, .1), .5), u = V.lerp(top(a), top(b), .5); g.cyl(m, V.add(q(a, .96), [0, 0, 0]), .085, .085, 14); g.cyl(m, V.add(q(b, .96), [0, 0, 0]), .085, .085, 14); void u; } }
  // access walkway with handrails, kick plates and a caged ladder
  const Wi = 5.16, Wo = 6.25, z = -.72; g.m('grating').revolve([[Wi, z], [Wo, z], [Wo, z + .03], [Wi, z + .03]], 96); g.m(main).revolve([[Wo, z - .16], [Wo + .05, z - .16], [Wo + .05, z + .14], [Wo, z + .14]], 96); for (let i = 0; i < 24; i++) g.with(M.rz(15 * i), h => { h.beam([5.0, 0, -.9], [Wo, 0, z - .06], .07, .09); });
  const gap = 360 / n * .5 + rot; g.m(RL); const P = []; for (let i = 0; i <= 44; i++) P.push(C(Wo - .02, gap + 5 + 350 * i / 44, z + .03)); g.railing(P, 1.1, { sp: 1.0 });
  g.with(M.rz(gap), h => { h.m(RL).ladder([Wo + .12, 0, -H + .05], [Wo + .12, 0, z + 1.1], .5, [1, 0, 0], { cage: true }); });
  // service panel, umbilical drops and work lights
  g.with(M.rz(gap + 60), h => { h.m('cabinet_grey').cbox(5.55, 0, -H + 1.0, .5, 1.2, 1.7, .03); h.m('dark_panel').box(5.81, 0, -H + 1.25, .01, .9, .7); h.m('gse_steel'); for (let k = 0; k < 5; k++) h.pipe([[5.5, -.4 + k * .2, -H + 1.8], [5.35, -.4 + k * .2, -2.6], [4.9, -.4 + k * .2, -1.1]], .028, .2, 10); });
  for (let i = 0; i < 4; i++) g.with(M.rz(90 * i + gap + 22), h => { h.m('gse_steel').cyl([Wo, 0, z], [Wo, 0, z + 2.1], .03, .03, 10); h.cbox(Wo - .04, 0, z + 2.1, .16, .42, .26, .03); h.m('light_glass').box(Wo - .125, 0, z + 2.1, .01, .34, .19); });
  return new Node(name, g);
}
// low engine display cradle; engine exit plane at z = 0
export function engineStand(name, r, o = {}) { const g = new Geo(name); g.m('stand_black').revolve([[r - .05, -.02], [r - .05, -.09], [r + .1, -.09], [r + .1, -.05], [r + .03, -.02]].reverse(), 96); g.m('steel_bright').revolve([[r - .045, 0], [r - .045, -.02], [r + .02, -.02], [r + .02, 0]].reverse(), 96); g.m('stand_black').revolve([[0, -.09], [0, -.17], [r + .42, -.17], [r + .42, -.12], [r + .39, -.09]].reverse(), 128); for (let i = 0; i < 16; i++) g.m('steel_cast').bolt(C(r + .27, i * 22.5, -.09), [0, 0, 1], .016, .014); return new Node(name, g); }

// ---- booster transport stand: closed black drum after photographs of the roll-outs. The booster hangs from its hold-down ring, the engines stay free inside.
// Heights are given in booster coordinates (engine exit plane at z = 0): deck 2.40, bearing pads 2.73, lower edge of the drum -2.10, ground -4.30.
import { text } from './font.js';
export const BOOSTER_BASE = 4.30; // engine exit plane above the ground
const Rw = 6.6, TOP = 2.40, BOT = -2.10, GR = -BOOSTER_BASE, PANEL = 22.5, OPEN = new Set([0, 2, 5, 8, 10, 13]), LADDER = 15;
export function boosterStand(name = 'Booster_Stand', o = {}) {
  const g = new Geo(name), blk = 'stand_drum', S = (a, z, d = 0) => C(Rw + d, a, z), mid = i => PANEL * (i + .5), sta = i => PANEL * i;
  // wall: sixteen panels, six of them with a tall opening
  const hw = .60, hz0 = BOT + .80, hz1 = TOP - .46, zc = (hz0 + hz1) / 2, hh = (hz1 - hz0) / 2, da = 1 / Rw / D2R;
  for (let i = 0; i < 16; i++) {
    const a0 = sta(i), a1 = sta(i + 1), am = mid(i); g.m(blk);
    if (!OPEN.has(i)) { g.patch((u, v) => S(a0 + PANEL * u, BOT + (TOP - BOT) * v), 10, 3); g.patch((u, v) => S(a0 + PANEL * u, BOT + (TOP - BOT) * v, -.03), 10, 3, { flip: true }); }
    else {
      const W = PANEL / 2 / da, H0 = BOT - zc, H1 = TOP - zc, th = [Math.atan2(H1, W), Math.atan2(H1, -W), Math.atan2(H0, -W) + TAU, Math.atan2(H0, W) + TAU]; for (let k = 0; k < 72; k++) th.push(k * TAU / 72); th.sort((p, q) => p - q);
      const cap = t => { const c = Math.cos(t), s = Math.sin(t), h = hh - hw, k = hw / Math.max(1e-6, Math.abs(c)); if (Math.abs(k * s) <= h) return [k * c, k * s]; const sy = Math.sign(s) * h, b = -s * sy, q = Math.sqrt(Math.max(0, b * b - (sy * sy - hw * hw))); return [(-b + q) * c, (-b + q) * s]; }, rec = t => { const c = Math.cos(t), s = Math.sin(t), k = Math.min(W / Math.max(1e-9, Math.abs(c)), (s > 0 ? H1 : -H0) / Math.max(1e-9, Math.abs(s))); return [k * c, k * s]; };
      const I = th.map(cap), O = th.map(rec), P = (p, d) => S(am + p[0] * da, zc + p[1], d), n = th.length;
      for (let k = 0; k < n; k++) { const j = (k + 1) % n; for (let r = 0; r < 4; r++) { const f = (q, t) => [I[q][0] + (O[q][0] - I[q][0]) * t, I[q][1] + (O[q][1] - I[q][1]) * t], q = [f(k, r / 4), f(k, (r + 1) / 4), f(j, (r + 1) / 4), f(j, r / 4)]; g.poly(q.map(p => P(p, 0))); g.poly(q.map(p => P(p, -.03)).reverse()); }
        // rolled frame around the opening
        const e = (p, m) => [p[0] * (1 + m / Math.hypot(...p)), p[1] * (1 + m / Math.hypot(...p))], A = I[k], B = I[j], A2 = e(A, .07), B2 = e(B, .07); g.poly([P(A, .035), P(A2, .035), P(B2, .035), P(B, .035)]); g.poly([P(A2, .035), P(A2, 0), P(B2, 0), P(B2, .035)]); g.poly([P(A, -.14), P(A, .035), P(B, .035), P(B, -.14)]); }
    }
    // weld seam between two panels, inner stiffeners and the painted station number
    g.beam(S(a0, BOT + .1, .001), S(a0, TOP - .12, .001), .035, .008, V.cyl(1, a0 + 90, 0)); for (const b of [a0, am]) if (b !== am || !OPEN.has(i)) g.beam(S(b, BOT + .1, -.14), S(b, TOP - .05, -.14), .22, .03, V.cyl(1, b, 0));
    g.m('stencil'); text(g, String((i + 6) % 16 + 1), .19, (x, y) => S(a0 + x * da, BOT + .92 + y, .0012), { w: 1.0, sub: .4 });
  }
  // rings: lower flange, upper edge, two frames on the inside
  g.m(blk).revolve([[Rw - .30, BOT], [Rw + .10, BOT], [Rw + .10, BOT + .05], [Rw + .012, BOT + .05], [Rw + .012, BOT + .20], [Rw, BOT + .21]], 160); g.revolve([[Rw - .30, BOT], [Rw - .30, BOT + .26], [Rw - .03, BOT + .26]], 160, { flip: true });
  for (const z of [-.55, .95]) g.revolve([[Rw - .03, z], [Rw - .34, z], [Rw - .34, z + .03], [Rw - .03, z + .03]], 128, { flip: true });
  // deck with the round well for the engines
  g.m('deck_plate').revolve([[Rw + .09, TOP], [4.86, TOP]], 160); g.m(blk).revolve([[Rw, TOP - .12], [Rw + .09, TOP - .12], [Rw + .09, TOP]], 160); g.revolve([[4.86, TOP], [4.86, TOP - .42], [Rw - .03, TOP - .42]], 160, { flip: false }); for (let i = 0; i < 40; i++) g.with(M.rz(9 * i), h => h.box(5.7, 0, TOP - .26, 1.66, .025, .28));
  g.m('deck_light').revolve([[Rw + .095, TOP - .015], [Rw + .105, TOP - .015], [Rw + .105, TOP + .15], [Rw + .085, TOP + .15], [Rw + .085, TOP + .001]], 160); g.m('steel_cast').revolve([[5.02, TOP + .004], [4.88, TOP + .004]], 160);
  // twenty bearing pads with hold-down clamps in line with the slots of the skirt
  for (let i = 0; i < 20; i++) g.with(M.rz(18 * i), h => {
    h.m(blk).cbox(5.12, 0, TOP + .12, .62, .52, .24, .02); h.cbox(4.70, 0, TOP + .18, .72, .30, .22, .02); h.m('steel_cast').cbox(4.53, 0, TOP + .31, .26, .26, .04, .006); for (const y of [-.2, .2]) { h.m(blk); h.poly([[4.95, y - .02, TOP + .24], [5.4, y - .02, TOP + .24], [5.3, y - .02, TOP + .62], [5.02, y - .02, TOP + .62]]); h.poly([[4.95, y + .02, TOP + .24], [5.02, y + .02, TOP + .62], [5.3, y + .02, TOP + .62], [5.4, y + .02, TOP + .24]]); h.beam([5.4, y, TOP + .24], [5.3, y, TOP + .62], .04, .02, [0, 1, 0]); h.beam([5.3, y, TOP + .62], [5.02, y, TOP + .62], .04, .02, [0, 1, 0]); }
    h.m('steel_bright').cyl([5.17, -.24, TOP + .52], [5.17, .24, TOP + .52], .045, .045, 14); h.m('clamp_grey').cbox(4.98, 0, TOP + .50, .52, .16, .15, .02); h.m('steel_cast').cyl([5.62, 0, TOP + .16], [5.28, 0, TOP + .46], .055, .055, 14); h.m('hose_black').pipe([[5.62, .05, TOP + .16], [5.78, .10, TOP + .10], [5.86, .3, TOP + .04]], .018, .06, 7);
  });
  for (const [r, z] of [[5.9, .06], [6.0, .05]]) g.m('gse_steel').torus(r, .028, TOP + z, 128, 8);
  // actuator boxes under the edge of the deck: pale frame, dark recess, hanging cylinder with hoses, small lamp
  for (let i = 0; i < 16; i++) { const a = sta(i); g.with(M.mul(M.rz(a), M.t(Rw, 0, TOP)), h => { h.m('cabinet_grey'); for (const y of [-.25, .25]) h.cbox(.09, y, -.42, .17, .05, .50, .008); h.cbox(.09, 0, -.19, .17, .55, .05, .008); h.m('dark_hole').box(.02, 0, -.42, .02, .45, .46); h.m('steel_cast').cbox(.10, 0, -.34, .10, .26, .16, .015); h.m('eng_dark').cyl([.12, 0, -.40], [.12, 0, -.86], .085, .085, 18); h.m(blk).cbox(.09, 0, -.66, .13, .52, .07, .01); h.m('steel_bright').cyl([.12, 0, -.86], [.12, 0, -.98], .04, .04, 12); h.m('hose_black'); for (const s of [-1, 1]) h.pipe([[.14, s * .06, -.80], [.20, s * .15, -.92], [.12, s * .24, -.84], [.05, s * .27, -.60]], .016, .06, 7); });
    if (i % 2 === 0) g.with(M.mul(M.rz(a + 4.6), M.t(Rw, 0, TOP - .34)), h => { h.m('gse_steel').cbox(.07, 0, 0, .05, .10, .10, .008); h.m('light_glass').box(.10, 0, 0, .012, .07, .07); }); }
  // guard rails: bent tube panels with round corners, a gate at the ladder
  const rail = (r, b0, b1, z, h, n) => { const k = 1 / r / D2R, c = .16, A = b0 + .05 * k, B = b1 - .05 * k, P = [C(r, A, z), C(r, A, z + h - c)]; for (let j = 1; j <= 5; j++) { const t = j / 5 * PI2; P.push(C(r, A + c * (1 - Math.cos(t)) * k, z + h - c + c * Math.sin(t))); } for (let j = 1; j < 6; j++) P.push(C(r, A + c * k + (B - A - 2 * c * k) * j / 6, z + h)); for (let j = 5; j >= 0; j--) { const t = j / 5 * PI2; P.push(C(r, B - c * (1 - Math.cos(t)) * k, z + h - c + c * Math.sin(t))); } P.push(C(r, B, z)); g.tube(P, .026, 8); for (const q of [.36, .68]) for (let j = 0; j < 4; j++) g.cyl(C(r, A + (B - A) * j / 4, z + h * q), C(r, A + (B - A) * (j + 1) / 4, z + h * q), .02, .02, 7); for (let j = 1; j < n; j++) g.cyl(C(r, A + (B - A) * j / n, z), C(r, A + (B - A) * j / n, z + h), .022, .022, 8); }, PI2 = Math.PI / 2;
  const al = mid(LADDER), gate = .48 * da; g.m('deck_light'); for (let i = 0; i < 16; i++) { const a = sta(i); if (i === LADDER) { rail(Rw + .04, a, al - gate, TOP, 1.15, 1); rail(Rw + .04, al + gate, a + PANEL, TOP, 1.15, 1); } else rail(Rw + .04, a, a + PANEL, TOP, 1.15, 2); if (i % 2 && i !== LADDER) rail(5.72, a + 3, a + PANEL - 3, TOP, 1.0, 2); }
  // black ladder up the wall and over the edge of the deck
  g.m(blk).with(M.rz(al), h => { const x = Rw + .24, z0 = BOT + .95, z1 = TOP + 1.12; for (const y of [-.42, .42]) { h.beam([x, y, z0], [x, y, z1], .09, .035, [1, 0, 0]); for (let k = 0; k < 4; k++) h.beam([Rw, y, z0 + .35 + k * 1.02], [x, y, z0 + .35 + k * 1.02], .05, .05); } for (let z = z0 + .12; z < z1; z += .29) h.cbox(x, 0, z, .05, .82, .035, .004); });
  // work lights on the inside of the wall, aimed up at the engines
  for (let i = 0; i < 8; i++) g.with(M.mul(M.rz(45 * i + 22.5), M.t(6.05, 0, BOT + .42)), h => { h.m('gse_steel').cbox(.26, 0, -.05, .30, .06, .06, .01); h.with(M.ry(-32), k => { k.m('eng_dark').cbox(0, 0, 0, .34, .42, .10, .015); k.m('light_glass').box(0, 0, .054, .28, .36, .008); }); });
  // six legs that carry the stand when the transporter drives out
  for (const s of [0, 180]) for (const d of [-43, 0, 43]) g.with(M.mul(M.rz(s + d + 4), M.t(6.08, 0, 0)), h => { h.m(blk).cyl([0, 0, GR + .1], [0, 0, BOT], .24, .24, 28); h.cbox(0, 0, BOT - .10, .72, .86, .20, .02); for (const a of [45, 135, 225, 315]) h.with(M.rz(a), k => k.poly([[.23, -.012, BOT - .2], [.23, -.012, BOT - .62], [.40, -.012, BOT - .2]]).poly([[.23, .012, BOT - .2], [.40, .012, BOT - .2], [.23, .012, BOT - .62]])); h.cbox(0, 0, GR + .05, .82, .82, .09, .012); h.cyl([0, 0, GR + .09], [0, 0, GR + .22], .30, .25, 28); h.m('steel_cast'); for (const x of [-.32, .32]) for (const y of [-.32, .32]) h.cyl([x, y, GR + .095], [x, y, GR + .14], .035, .03, 6); });
  const root = new Node(name, g, M.rz(o.rot || 0)); if (o.transporter !== false) root.add(new Node(name + '_Transporter', transporter())); return root;
}
// self-propelled modular transporter under the drum: two files of twelve axle lines with a free corridor between them
export function transporter() {
  const g = new Geo('Transporter'), zt = GR + 1.40, N = 12, p = 1.40, L = N * p, k = 'truss_black';
  for (const y of [-5.9, -2.9, 2.9, 5.9]) { g.m(k).ibeam([-4.4, y, (zt + BOT) / 2], [4.4, y, (zt + BOT) / 2], BOT - zt, .42, [0, 0, 1], .05, .04); for (const x of [-3.6, -1.6, 1.6, 3.6]) for (const s of [-1, 1]) g.box(x, y + s * .11, (zt + BOT) / 2, .03, .19, BOT - zt - .1); g.m('wood_pole'); for (const x of [-2.55, 2.55]) g.box(x, y, zt + .012, 2.2, .5, .024); }
  for (const x of [-3.72, 3.72]) g.m(k).ibeam([x, -6.7, (zt + BOT) / 2 + .06], [x, 6.7, (zt + BOT) / 2 + .06], BOT - zt - .14, .30, [0, 0, 1], .04, .03);
  for (const s of [-1, 1]) g.with(M.t(s * 2.55, 0, 0), h => {
    h.m(k).cbox(0, 0, zt - .20, 2.43, L, .10, .015); h.cbox(0, 0, zt - .30, .9, L, .34, .02); for (const x of [-1.17, 1.17]) h.cbox(x, 0, zt - .12, .09, L, .26, .01); h.m('grating').box(0, 0, zt - .02, 2.2, L - .1, .02); h.m(k); for (let i = 0; i <= N; i++) h.box(0, -L / 2 + i * p, zt - .22, 2.36, .10, .30);
    for (let i = 0; i < N; i++) { const y = -L / 2 + (i + .5) * p; for (const t of [-1, 1]) {
      const x = t * .62; h.m(k).cyl([x, y, zt - .34], [x, y, zt - .47], .30, .27, 22); h.beam([x, y - .08, zt - .45], [x, y + .36, GR + .60], .22, .16, [1, 0, 0]); h.beam([x, y + .36, GR + .60], [x, y, GR + .42], .20, .15, [1, 0, 0]); h.m('steel_bright').cyl([x + .0, y - .16, zt - .48], [x, y - .05, GR + .55], .04, .04, 10); h.m(k).cyl([x, y - .18, zt - .45], [x, y - .11, GR + .72], .065, .065, 12); h.cyl([x - .42, y, GR + .42], [x + .42, y, GR + .42], .09, .09, 14);
      for (const w of [-1, 1]) { const c = x + w * .30; h.with(M.mul(M.t(c, y, GR + .42), M.ry(90)), q => { q.m('rubber').revolve([[.24, -.13], [.34, -.145], [.395, -.13], [.42, -.09], [.42, .09], [.395, .13], [.34, .145], [.24, .13]], 30); q.m('steel_cast').revolve([[.25, w * .10], [.215, w * .12], [.19, w * .05], [.11, w * .05], [.10, w * .15], [0, w * .15]], 24, { flip: w > 0 ? false : true }); q.m('steel_bright'); for (let b = 0; b < 8; b++) { const a = b * TAU / 8; q.cyl([.15 * Math.cos(a), .15 * Math.sin(a), w * .05], [.15 * Math.cos(a), .15 * Math.sin(a), w * .08], .014, .012, 6); } }); }
    } }
    // side details: reflectors, marker lamps, number plates and hydraulic lines
    for (const t of [-1, 1]) { const x = t * 1.225; h.m('hose_black').tube([[t * 1.0, -L / 2, zt - .40], [t * 1.0, L / 2, zt - .40]], .03, 7); for (let i = 0; i < N; i += 2) { const y = -L / 2 + (i + 1) * p; h.m('cabinet_grey').poly((t > 0 ? [[x, y - .14, zt - .26], [x, y + .14, zt - .26], [x, y + .09, zt - .56], [x, y - .09, zt - .56]].reverse() : [[x, y - .14, zt - .26], [x, y + .14, zt - .26], [x, y + .09, zt - .56], [x, y - .09, zt - .56]]).reverse()); h.m('stand_orange').cbox(x + t * .012, y + p * .5, zt - .16, .03, .11, .06, .006); } }
    // power pack at one end
    h.m(k).cbox(0, L / 2 + 1.35, zt - .30, 2.30, 2.5, .95, .05); h.m('cabinet_grey').cbox(0, L / 2 + 1.35, zt + .20, 2.1, 2.3, .06, .02); h.m('dark_hole'); for (let i = 0; i < 9; i++) for (const t of [-1, 1]) h.box(t * 1.155, L / 2 + .55 + i * .16, zt - .25, .012, .09, .55); h.m('steel_cast').cyl([.7, L / 2 + 1.9, zt + .2], [.7, L / 2 + 1.9, zt + .62], .07, .07, 14); h.m(k).cbox(0, L / 2 + .06, zt - .32, 1.1, .16, .3, .02);
  }); return g;
}

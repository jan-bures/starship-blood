// font.js - stencil lettering as thin quads, wrapped on to any surface by a map function (x,y)->[X,Y,Z]
const S = { // strokes on a 4x6 grid
  '0': [[[0, 1], [0, 5], [1, 6], [3, 6], [4, 5], [4, 1], [3, 0], [1, 0], [0, 1]]], '1': [[[1, 5], [2, 6], [2, 0]]], '2': [[[0, 5], [1, 6], [3, 6], [4, 5], [4, 4], [0, 0], [4, 0]]], '3': [[[0, 6], [4, 6], [2, 3.6], [3, 3.6], [4, 2.6], [4, 1], [3, 0], [1, 0], [0, 1]]],
  '4': [[[3, 0], [3, 6], [0, 2], [4, 2]]], '5': [[[4, 6], [0, 6], [0, 3.5], [3, 3.5], [4, 2.5], [4, 1], [3, 0], [0, 0]]], '6': [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 1], [1, 0], [3, 0], [4, 1], [4, 2.4], [3, 3.4], [0, 3.4]]], '7': [[[0, 6], [4, 6], [1.5, 0]]],
  '8': [[[1, 3.2], [0, 4.2], [0, 5], [1, 6], [3, 6], [4, 5], [4, 4.2], [3, 3.2], [1, 3.2], [0, 2.2], [0, 1], [1, 0], [3, 0], [4, 1], [4, 2.2], [3, 3.2]]], '9': [[[0, 1], [1, 0], [3, 0], [4, 1], [4, 5], [3, 6], [1, 6], [0, 5], [0, 3.6], [1, 2.6], [4, 2.6]]],
  'A': [[[0, 0], [2, 6], [4, 0]], [[1, 2], [3, 2]]], 'B': [[[0, 0], [0, 6], [3, 6], [4, 5], [4, 4], [3, 3.2], [0, 3.2]], [[3, 3.2], [4, 2.2], [4, 1], [3, 0], [0, 0]]], 'C': [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 1], [1, 0], [3, 0], [4, 1]]], 'E': [[[4, 6], [0, 6], [0, 0], [4, 0]], [[0, 3], [3, 3]]],
  'N': [[[0, 0], [0, 6], [4, 0], [4, 6]]], 'S': [[[4, 5], [3, 6], [1, 6], [0, 5], [0, 4], [1, 3.1], [3, 2.9], [4, 2], [4, 1], [3, 0], [1, 0], [0, 1]]], 'T': [[[0, 6], [4, 6]], [[2, 6], [2, 0]]], 'X': [[[0, 0], [4, 6]], [[0, 6], [4, 0]]], 'L': [[[0, 6], [0, 0], [4, 0]]], 'O': null, 'P': [[[0, 0], [0, 6], [3, 6], [4, 5], [4, 4], [3, 3], [0, 3]]], 'D': [[[0, 0], [0, 6], [2.6, 6], [4, 4.6], [4, 1.4], [2.6, 0], [0, 0]]], '-': [[[1, 3], [3, 3]]],
};
S['O'] = S['0'];
/** strokes with mitred corners (round joins where the angle is acute) and square ends, so that overlapping strokes leave no notches */
export function text(g, str, h, map, o = {}) {
  const u = h / 6, w = (o.w || 0.95) * u / 2, sx = o.sx || 0.82, adv = (4 + 1.9) * u * sx; let x = o.center === false ? 0 : -(str.length * adv - 1.9 * u * sx) / 2; const sub = 0.06 * (o.sub || 1);
  const P2 = p => map(p[0], p[1]);
  for (const ch of str) {
    const st = S[ch]; if (st) for (const line of st) {
      const inner = q => st.some(l => l.slice(1, -1).some(p => p[0] === q[0] && p[1] === q[1])), last = line.length - 1, loop = line[0][0] === line[last][0] && line[0][1] === line[last][1];
      const pt = line.map(p => [x + p[0] * u * sx, p[1] * u]), dir = pt.slice(1).map((b, i) => { const dx = b[0] - pt[i][0], dy = b[1] - pt[i][1], L = Math.hypot(dx, dy); return [dx / L, dy / L]; });
      const joint = i => { // mitre vector at vertex i, or null for an end or a sharp corner
        const a = i > 0 ? dir[i - 1] : loop ? dir[dir.length - 1] : null, b = i < last ? dir[i] : loop ? dir[0] : null; if (!a || !b) return null; const n = [-a[1] - b[1], a[0] + b[0]], k = 1 + a[0] * b[0] + a[1] * b[1]; return k < .5 ? 'round' : [n[0] * w / k, n[1] * w / k]; };
      for (let i = 0; i < last; i++) {
        const d = dir[i], nx = -d[1] * w, ny = d[0] * w, end = (j, q, sg) => { const m = joint(j); if (Array.isArray(m)) return [[q[0] - m[0], q[1] - m[1]], [q[0] + m[0], q[1] + m[1]]]; const e = m === 'round' || inner(line[j]) ? 0 : sg * w * .96, c = [q[0] + d[0] * e, q[1] + d[1] * e]; return [[c[0] - nx, c[1] - ny], [c[0] + nx, c[1] + ny]]; };
        const [a0, a1] = end(i, pt[i], -1), [b0, b1] = end(i + 1, pt[i + 1], 1), n = Math.max(1, Math.ceil(Math.hypot(b0[0] - a0[0], b0[1] - a0[1]) / sub)), mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        for (let k = 0; k < n; k++) g.poly([mix(a0, b0, k / n), mix(a0, b0, (k + 1) / n), mix(a1, b1, (k + 1) / n), mix(a1, b1, k / n)].map(P2));
        if (joint(i) === 'round') g.poly(Array.from({ length: 14 }, (_, k) => [pt[i][0] + w * Math.cos(k / 14 * 6.28319), pt[i][1] + w * Math.sin(k / 14 * 6.28319)]).map(P2));
      }
    } x += adv;
  } return g;
}

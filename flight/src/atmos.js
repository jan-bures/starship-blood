// atmos.js - physically based atmosphere: transmittance, multiple scattering and sky irradiance tables plus the GLSL shared by every pass. Units: km
import * as T from 'three'; import { Pass, rt } from './gl.js';
export const RE = 6371;
export const ATM = /* glsl */`
const float Re = 6371., Rt = 6471., PI = 3.14159265; const vec3 bR = vec3(5.802e-3, 13.558e-3, 33.1e-3), aO = vec3(.650e-3, 1.881e-3, .085e-3); uniform float uMie; uniform float uE;
const float gM = .80;
void dens(float h, out vec3 r, out float ms, out vec3 ext) { float m = exp(-h / 1.2) * uMie; r = bR * exp(-h / 8.); ms = 3.996e-3 * m; ext = r + 4.40e-3 * m + aO * max(0., 1. - abs(h - 25.) / 15.); }
vec2 trUV(float h, float mu) { h = max(h, 0.); float r = Re + h, H = sqrt((Rt - Re) * (Rt + Re)), rho = sqrt(h * (2. * Re + h)), d = max(0., -r * mu + sqrt(max(0., r * r * mu * mu + (Rt - r) * (Rt + r)))), a = Rt - r, b = rho + H; return vec2((d - a) / (b - a), rho / H); }
float hzn(float h) { float r = Re + max(h, 0.); return -sqrt(max(0., h * (2. * Re + h))) / r; }
float phR(float c) { return .0596831 * (1. + c * c); }
float phM(float c) { float g = gM, k = 1.5 * (1. - g * g) / (2. + g * g) / 6.2831853 * .5 * 2.; return k * .5 * (1. + c * c) / pow(max(1e-4, 1. + g * g - 2. * g * c), 1.5); }
/* distance to the ground (km) or -1 */ float hitG(float h, float mu) { float b = (Re + h) * mu, c = h * (2. * Re + h), q = b * b - c; if (mu >= 0. || q < 0.) return -1.; return c / (-b + sqrt(q)); }
float hitT(float h, float mu) { float r = Re + h; float b = r * mu, q = b * b + (Rt - r) * (Rt + r); return q < 0. ? -1. : -b + sqrt(q); }
`;
export const ATMS = /* glsl */`
uniform sampler2D tTr, tMs, tIrr;
vec3 trans(float h, float mu) { if (h > 100.) { return vec3(1.); } return texture(tTr, trUV(h, mu)).rgb; }
vec3 sunT(float h, float mu) { float z = hzn(h); float vis = smoothstep(z - .0048, z + .0048, mu); if (vis <= 0.) return vec3(0.); if (h > 100.) { float r = Re + h, q = r * r * mu * mu + (Rt - r) * (Rt + r); if (mu > 0. || q < 0.) return vec3(1.); float t = -r * mu - sqrt(q), r2 = Rt; float m2 = (r * mu + t) / r2; return texture(tTr, trUV(99.9, m2)).rgb * vis; } return texture(tTr, trUV(h, max(mu, z + .0006))).rgb * vis; }
vec3 msc(float h, float mu) { return texture(tMs, vec2(mu * .5 + .5, clamp(h / 100., 0., 1.))).rgb; }
vec3 skyIrr(float mu) { return texture(tIrr, vec2(mu * .5 + .5, .5)).rgb * uE; }
/* in-scattered light and transmittance over [t0,t1] km for a camera at height h with up-cosine mu and sun s; up = local up */
vec3 march(float h, vec3 up, vec3 d, vec3 s, float t0, float t1, int N, float jit, out vec3 Tr) {
  float r0 = Re + h, mu = dot(up, d), c = dot(d, s), pr = phR(c), pm = phM(c), us = dot(up, s); vec3 L = vec3(0.); Tr = vec3(1.); float k = h < 12. ? 1.8 : 1., a0 = 0.;
  for (int i = 0; i < N; i++) { float a1 = pow(float(i + 1) / float(N), k), dt = (a1 - a0) * (t1 - t0), t = t0 + (t1 - t0) * mix(a0, a1, jit); a0 = a1; float q = t * t + 2. * r0 * t * mu + h * (2. * Re + h), r = sqrt(max(Re * Re + q, 1.)), hh = max(0., q / (r + Re)), ms = (r0 * us + t * c) / r; vec3 R, X; float M; dens(hh, R, M, X); vec3 S = (R * pr + M * pm) * sunT(hh, ms) + (R + M) * msc(hh, ms), E = exp(-X * dt); L += Tr * S * (1. - E) / max(X, vec3(1e-9)); Tr *= E; }
  return L * uE; }
`;
export class Atmos {
  constructor(r) {
    this.uMie = { value: 1 }; this.uE = { value: 10 }; const u = { uMie: this.uMie, uE: this.uE };
    this.tr = rt(256, 64, { type: T.FloatType }); this.ms = rt(32, 32, { type: T.FloatType }); this.irr = rt(128, 1, { type: T.FloatType });
    this.pT = new Pass(ATM + `void main() { float H = sqrt((Rt - Re) * (Rt + Re)), rho = H * uv.y, r = sqrt(rho * rho + Re * Re), h = rho * rho / (r + Re), a = Rt - r, b = rho + H, d = a + uv.x * (b - a), mu = d < 1e-4 ? 1. : clamp((H * H - rho * rho - d * d) / (2. * r * d), -1., 1.); vec3 s = vec3(0.); const int N = 80; float dt = d / float(N); for (int i = 0; i < N; i++) { float t = (float(i) + .5) * dt, q = t * t + 2. * r * t * mu + h * (2. * Re + h), rr = sqrt(max(1., Re * Re + q)); vec3 R, X; float M; dens(max(0., q / (rr + Re)), R, M, X); s += X * dt; } o = vec4(exp(-s), 1.); }`, u);
    this.pM = new Pass(ATM + ATMS.replace('uniform sampler2D tTr, tMs, tIrr;', 'uniform sampler2D tTr, tMs, tIrr;') + `void main() { float h = max(.002, (uv.y * 32. - .5) / 31. * 100.), ms = (uv.x * 32. - .5) / 31. * 2. - 1.; vec3 up = vec3(0, 0, 1), s = vec3(sqrt(max(0., 1. - ms * ms)), 0., ms), L2 = vec3(0.), F = vec3(0.); const int N = 64; for (int i = 0; i < N; i++) { float z = 1. - 2. * (float(i) + .5) / float(N), p = 2.399963 * float(i), q = sqrt(1. - z * z); vec3 d = vec3(q * cos(p), q * sin(p), z); float g = hitG(h, z), t1 = g > 0. ? g : hitT(h, z), dt = t1 / 24., r0 = Re + h; vec3 T = vec3(1.), l = vec3(0.), f = vec3(0.); for (int k = 0; k < 24; k++) { float t = (float(k) + .5) * dt, w = t * t + 2. * r0 * t * z + h * (2. * Re + h), r = sqrt(max(1., Re * Re + w)), hh = max(0., w / (r + Re)), m = (r0 * ms + t * dot(d, s)) / r; vec3 R, X; float M; dens(hh, R, M, X); vec3 S = R + M, E = exp(-X * dt), I = (1. - E) / max(X, vec3(1e-9)); l += T * S * .0795775 * sunT(hh, m) * I; f += T * S * I; T *= E; } if (g > 0.) { float m = (r0 * ms + g * dot(d, s)) / Re; l += T * sunT(0., m) * max(0., m) * .15 / PI; } L2 += l; F += f; } L2 /= float(N); F /= float(N); o = vec4(L2 / (1. - min(F, vec3(.97))), 1.); }`, { ...u, tTr: { value: this.tr.texture }, tMs: { value: null }, tIrr: { value: null } });
    this.U = { ...u, tTr: { value: this.tr.texture }, tMs: { value: this.ms.texture }, tIrr: { value: this.irr.texture } };
    this.pI = new Pass(ATM + ATMS + `void main() { float ms = uv.x * 2. - 1.; vec3 up = vec3(0, 0, 1), s = vec3(sqrt(max(0., 1. - ms * ms)), 0., ms), E = vec3(0.); const int N = 96; for (int i = 0; i < N; i++) { float z = sqrt((float(i) + .5) / float(N)), p = 2.399963 * float(i), q = sqrt(1. - z * z); vec3 d = vec3(q * cos(p), q * sin(p), z), Tr; E += march(.01, up, d, s, 0., hitT(.01, z), 24, .5, Tr) * PI / float(N); } o = vec4(E / uE, 1.); }`, { ...u, tTr: this.U.tTr, tMs: this.U.tMs, tIrr: { value: null } });
    this.key = ''; this.r = r;
  }
  update(mie = 1) { if (this.key === String(mie)) return; this.key = String(mie); this.uMie.value = mie; this.pT.run(this.r, this.tr); this.pM.run(this.r, this.ms); this.pI.run(this.r, this.irr); this.r.setRenderTarget(null); }
  /* the same transmittance on the CPU, for the lights */
  sun(h, mu) { const r0 = RE + h, z = -Math.sqrt(Math.max(0, h * (2 * RE + h))) / r0; const vis = Math.max(0, Math.min(1, (mu - z + .0048) / .0096)); if (vis <= 0) return [0, 0, 0]; const Rt = 6471; let t0 = 0; const q = (r0 * mu) ** 2 + (Rt - r0) * (Rt + r0); if (q < 0) return [1, 1, 1]; const t1 = -r0 * mu + Math.sqrt(q); if (t1 < 0) return [1, 1, 1]; if (h > 100) t0 = -r0 * mu - Math.sqrt(q); const s = [0, 0, 0], N = 200; for (let i = 0; i < N; i++) { const dt = (t1 - t0) / N, t = t0 + (i + .5) * dt, r = Math.sqrt(r0 * r0 + t * t + 2 * r0 * t * mu), hh = Math.max(0, r - RE), R = Math.exp(-hh / 8), M = Math.exp(-hh / 1.2) * this.uMie.value * 4.4e-3, O = Math.max(0, 1 - Math.abs(hh - 25) / 15); s[0] += (5.802e-3 * R + M + .650e-3 * O) * dt; s[1] += (13.558e-3 * R + M + 1.881e-3 * O) * dt; s[2] += (33.1e-3 * R + M + .085e-3 * O) * dt; } return s.map(v => Math.exp(-v) * vis); }
}

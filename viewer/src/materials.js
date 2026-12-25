// materials.js - the shared material table drawn with three.js: procedural weathering in GLSL plus baked sky visibility
import * as T from 'three'; import { MAT } from '../../src/matdefs.js';
const LIB = /* glsl */`
varying vec3 vLP; varying vec3 vWP; varying vec3 vLN; varying vec3 vWN; varying float vRnd;
uniform vec3 uC; uniform vec3 uC2; uniform vec4 uNoise; uniform vec4 uKind; uniform float uHaze; uniform float uPx; uniform sampler2D uNaip; uniform sampler2D uNaipM;
uniform sampler3D uAO; uniform vec3 uAOlo; uniform vec3 uAOsz; uniform float uAOon; uniform sampler3D uAS; uniform vec3 uASlo; uniform vec3 uASsz;
float gRough; vec3 gGrad; float gMetal; float gH;
float h13(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
vec4 vnd(vec3 x) { vec3 i = floor(x), w = fract(x), u = w * w * w * (w * (w * 6. - 15.) + 10.), du = 30. * w * w * (w * (w - 2.) + 1.);
  float a = h13(i), b = h13(i + vec3(1, 0, 0)), c = h13(i + vec3(0, 1, 0)), d = h13(i + vec3(1, 1, 0)), e = h13(i + vec3(0, 0, 1)), f = h13(i + vec3(1, 0, 1)), g = h13(i + vec3(0, 1, 1)), h = h13(i + vec3(1));
  float k0 = a, k1 = b - a, k2 = c - a, k3 = e - a, k4 = a - b - c + d, k5 = a - c - e + g, k6 = a - b - e + f, k7 = -a + b + c - d + e - f - g + h;
  return vec4(k0 + k1 * u.x + k2 * u.y + k3 * u.z + k4 * u.x * u.y + k5 * u.y * u.z + k6 * u.z * u.x + k7 * u.x * u.y * u.z, du * vec3(k1 + k4 * u.y + k6 * u.z + k7 * u.y * u.z, k2 + k5 * u.z + k4 * u.x + k7 * u.z * u.x, k3 + k6 * u.x + k5 * u.y + k7 * u.x * u.y)); }
float vn(vec3 x) { return vnd(x).x; }
float fbm(vec3 p) { float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + vec3(17.1, 9.7, 5.3); a *= .55; } return s / .915; }
float fb2(vec3 p) { return (vn(p) * .62 + vn(p * 2.07 + 11.3) * .38); }
float rg(float v, float a, float b, float c, float d) { return mix(c, d, clamp((v - a) / (b - a), 0., 1.)); }
float open3(sampler3D t, vec3 p, vec3 lo, vec3 sz) { vec3 q = (p - lo) / sz; if (any(lessThan(q, vec3(0.))) || any(greaterThan(q, vec3(1.)))) return 1.; return texture(t, q).r; }
void weather(inout vec3 c) {
  vec3 p = vLP; gRough = 0.; gGrad = vec3(0.); gMetal = -1.; gH = 0.;
  #if defined(K_HULL)
    vec4 A = vnd(p * .55), B = vnd(p * 2.1); gGrad = A.yzw * .0075 + B.yzw * .0060;
  #elif defined(K_TILE)
    float f = rg(fbm(p * 1.1), .5, .72, 0., 1.) * rg(fbm(p * vec3(3.2, 3.2, 6.5) * 1.3), .46, .7, 0., 1.), fine = rg(fb2(p * 38.), .6, .78, 0., .22); c = mix(c, vec3(.46, .47, .50), f * .055 + fine * .06); gRough = f * .16; c = mix(c, vec3(.040, .042, .046), smoothstep(.007, .032, length(vViewPosition) * uPx));
  #elif defined(K_FELT)
    c = mix(c * (.8 + .4 * vn(p * 3.)), vec3(.040, .042, .046), smoothstep(.007, .032, length(vViewPosition) * uPx));
  #elif defined(K_DOME)
    float g = vUvK.x * 12. + .5, tn = fract(sin(floor(g) * 12.98 + step(vUvK.y, .40) * 7.7) * 43758.5), jt = rg(abs(fract(g) - .5), .455, .5, 0., .55), b = fbm(p * vec3(1., 1., .4) * 2.7), ht = clamp(rg(fbm(p * .95), .48, .68, 0., .62) * rg(b, .34, .62, .3, 1.) + jt * rg(b, .3, .6, .2, 1.), 0., 1.); c = mix(c * (.84 + .28 * tn), vec3(.42, .355, .285), ht); gRough = .05 - .10 * tn + ht * .10;
  #elif defined(K_STRUT)
    float a = fbm(p * vec3(9., 9., .5) * 2.4), b = fbm(p * 1.4), f = rg(a, .47, .7, 0., 1.) * rg(b, .35, .6, .2, 1.); c = mix(c, vec3(.27, .23, .185), f * .6); gRough = rg(a, .35, .7, -.05, .14);
  #elif defined(K_RIBS)
    gH = sin(vUvK.y * 10.05) * .004;
  #elif defined(K_STAIN)
    float a = fbm(p * vec3(1.1, 1.1, .09) * 1.4), b = fbm(p * .7), st = uKind.x, f = rg(a, .48, .74, 0., 1.) * rg(b, .35, .65, .15, 1.), g = rg(fbm(p * 3.1), .56, .72, 0., 1.); vec3 dirt = c * vec3(.42, .33, .25) + vec3(.02, .012, .008); c = mix(mix(c, dirt, f * st), c * vec3(.6, .55, .5), g * st * .4); gRough = rg(b, .3, .7, -.08, .1);
  #elif defined(K_PRECAST)
    float st = uKind.x, a = fbm(p * .33), b = fbm(p * vec3(1.7, 1.7, .11) * 1.3), d = fbm(p * 2.3), e = fbm(p * vec3(.9, .9, .3) * .8); vec3 o = c; c = mix(c, o * vec3(.66, .665, .68), rg(a, .4, .66, 0., 1.) * st * .55); c = mix(c, o * vec3(.50, .42, .33), rg(b, .5, .7, 0., 1.) * rg(e, .4, .6, .1, 1.) * st * .8); c = mix(c, o * 1.21 + .02, rg(d, .60, .74, 0., st * .55)); c = mix(c, o * vec3(.55, .50, .44), rg(d, .40, .30, 0., st * .5)); gRough = rg(a, .3, .7, -.05, .08);
  #elif defined(K_CONC)
    float a = fbm(p * .55), d = fbm(p * 3.1), e = fb2(p * 14.); vec3 o = c; c = o * (.78 + .30 * a + .16 * (d - .5) + .12 * (e - .5)); c = mix(c, o * vec3(.58, .54, .48), rg(fbm(p * vec3(.9, .9, .12)), .5, .72, 0., .55)); gRough = rg(d, .3, .7, -.05, .08);
  #elif defined(K_SOOT)
    float n = fbm(p * 1.3), f = rg(n, .46, .72, 0., .34) * rg(vWN.z, -.1, .8, .25, 1.); c = mix(c, vec3(.21, .175, .13), f); gRough = f * .6;
  #elif defined(K_ARMOUR)
    vec2 u = vUvK; float e = min((.5 - abs(u.x - .5)) * 3.6, (.5 - abs(u.y - .5)) * 1.2), n = fbm(p * 3.4), n2 = fbm(p * .55), s = fbm(p * vec3(2.6, 2.6, .22) * 1.5), wob = e + (n - .5) * .55, ru = rg(wob, -.02, .27, 1., 0.) * rg(n2, .3, .6, .45, 1.), dr = rg(s, .54, .74, 0., .55) * rg(u.y, .1, 1., .25, 1.); vec3 o = c; c = mix(c, o * vec3(.66, .645, .63), rg(n2, .40, .66, 0., .6)); c = mix(c, o * vec3(.74, .55, .36), dr); c = mix(c, o * 1.28, rg(fbm(p * vec3(.9, .9, .5) * 1.1 + 7.), .52, .68, 0., .55)); c = mix(c, vec3(.33, .20, .105), ru * .85);
  #elif defined(K_NOZZLE)
    float ch = abs(fract(vUvK.x * uKind.y) - .5), fw = fwidth(vUvK.x * uKind.y), gr = rg(ch, .30, .46, 0., 1.) * clamp(1.6 - fw * 2., 0., 1.), t = vUvK.y / uKind.z, w = t + (fbm(p * 1.7) - .5) * .22, st = rg(fbm(vec3(vUvK.x * 46., vUvK.y * .8, 1.)), .42, .72, 0., 1.); vec3 o = c; c = mix(c, o * vec3(.62, .55, .60), rg(w, .12, .42, 0., 1.)); c = mix(c, vec3(.10, .076, .088), rg(w, .44, .6, 0., .75)); c = mix(c, vec3(.055, .05, .056), rg(w, .62, .8, 0., .85)); c = mix(c, o * .28, st * .45); c = mix(c, vec3(.42, .39, .36), rg(vUvK.y, .045, .02, 0., .7)); c = mix(c, vec3(.02, .017, .015), gr * .55); gRough = st * .14;
  #elif defined(K_STRIAE)
    float n = vn(vec3(vUvK.x * 420., vUvK.y * 1.2, 1.)), fw = clamp(1.4 - fwidth(vUvK.x * 420.) * 1.2, 0., 1.); gRough = rg(n, .3, .7, -.08, .08) * fw; gH = n * .0009 * fw;
  #elif defined(K_RIVETS)
    float d = step(abs(fract(vUvK.x * 132.) - .5), .07) * step(abs(fract(vUvK.y * 34.) - .5), .112) * clamp(2. - fwidth(vUvK.x * 132.) * 4., 0., 1.); c = mix(c, vec3(.09, .06, .04), d);
  #elif defined(K_FINRUST)
    float n = fbm(p * 5.); c = mix(c, vec3(.11, .075, .055), rg(n, .54, .8, 0., .7)); gRough = rg(n, .4, .7, -.05, .14);
  #elif defined(K_SPECKLE)
    c = mix(c, vec3(.34, .32, .28), step(.86, h13(floor(p * 14.))) * step(length(fract(p * 14.) - .5), .2) * .8);
  #elif defined(K_FOLIAGE)
    c = mix(c, uC2, vRnd);
  #elif defined(K_WAVES)
    vec4 A = vnd(p * 1.6), B = vnd(p * .23); gGrad = A.yzw * .016 + B.yzw * .010;
  #elif defined(K_TERRAIN)
    vec3 s = vMask; float n1 = fbm(p * .035), n2 = fbm(p * .4), n3 = fbm(p * .011), n4 = fbm(p * 1.9), n5 = fbm(p * .12), n6 = fbm(p * .045 + 3.), nb = fbm(p * .05 + 11.), g = fb2(p * 9.), near = clamp(1.5 - length(vViewPosition) * uPx * 9., 0., 1.); g = mix(.5, g, near);
    vec3 mud = vec3(.186, .121, .074) * (.72 + .56 * g), sand = vec3(.228, .168, .101) * (.86 + .28 * g), soil = mix(mud, sand, rg(n1, .42, .62, 0., 1.)); float wet = rg(p.z, -1.86, -1.40, 1., 0.); soil = mix(soil, vec3(.075, .052, .030), wet * .66);
    vec3 veg = mix(mix(vec3(.026, .032, .011), vec3(.050, .050, .019), rg(n5, .4, .6, 0., 1.)), mix(vec3(.115, .105, .042), vec3(.19, .145, .070), rg(n5, .42, .6, 0., 1.)), rg(n4, .40, .66, 0., 1.)); c = mix(soil, veg, rg(s.b, .1, .7, 0., 1.) * rg(n4 * .30 + n5 * .35 + n6 * .35, .435, .51, .04, .96)); c = mix(c, mix(vec3(.30, .25, .185), vec3(.22, .18, .135), rg(n2, .3, .7, 0., 1.)), s.g);
    vec2 jj = abs(fract(vUvK / 6.) - .5); float j = max(step(jj.x, .004), step(jj.y, .004)) * clamp(1.3 - fwidth(vUvK.x) * 3., 0., 1.), zone = rg(length(p.xy) + (nb - .5) * 90., 44., 58., 0., 1.), nz = fbm(p * .13);
    vec3 conc = mix(vec3(.344, .315, .262), vec3(.279, .249, .200), rg(n2, .36, .64, 0., 1.)) * (.93 + .14 * g), cal = mix(vec3(.345, .271, .195), vec3(.251, .181, .109), rg(nz, .38, .62, 0., 1.)) * (.88 + .24 * g);
    vec2 q1 = mat2(.9135, .4067, -.4067, .9135) * p.xy, q2 = mat2(.5299, -.8480, .8480, .5299) * p.xy; float tr = max(rg(fbm(vec3(q1 * vec2(.027, .93), 0.)), .55, .68, 0., 1.), rg(fbm(vec3(q2 * vec2(.023, .81), 5.)), .55, .68, 0., 1.)) * rg(nb, .40, .55, 1., .25);
    vec3 cc = mix(conc, cal, zone); cc = mix(cc, vec3(.11, .09, .07), j * .75 * (1. - zone)); cc = mix(cc, vec3(.43, .395, .34), rg(nb, .57, .66, 0., .62)); cc = mix(cc, vec3(.165, .118, .075), rg(nz, .57, .74, 0., .58)); cc = mix(cc, vec3(.155, .120, .085), tr * .42); 
    // colour of the open ground from the aerial photograph, grain and tufts from the procedural soil
    vec2 nq = vec2(p.y, -p.x), k4 = min(nq / 3072. + .5, .5 - nq / 3072.); vec3 sat = mix(texture(uNaipM, nq / 16384. + .5).rgb, texture(uNaip, nq / 3072. + .5).rgb, smoothstep(0., .1, min(k4.x, k4.y))); sat = pow(sat, vec3(1.15)) * .74; float lum = dot(sat, vec3(.3, .6, .1)), vg = rg(lum, .20, .10, 0., 1.) * near, tf = rg(n4 * .5 + n5 * .3 + g * .2, .42, .58, 0., 1.); c = sat * (.80 + .40 * g) * mix(1., mix(1.42, .46, tf), vg) * (.80 + .40 * n2) * (.90 + .20 * n4);
    c = mix(c, cc, s.r); c = mix(c, c * vec3(.74, .71, .66), rg(n3, .35, .65, 0., .25) * s.r); gRough = 0.;  gGrad = vec3(0.); gH = n4 * .06;
  #endif
  #ifdef HAS_CV
    float n1_ = fb2(p * uNoise.z), k_ = rg(n1_, .3, .7, 0., 1.); c *= 1. - uNoise.x * k_; gRough += mix(-uNoise.y, uNoise.y, k_);
  #endif
}
#ifdef K_FOIL
vec3 facet(vec3 x) { vec3 i = floor(x), f = fract(x), id = i, br = vec3(0.); float bd = 9.; for (int a = -1; a <= 1; a++) for (int b = -1; b <= 1; b++) for (int c = -1; c <= 1; c++) { vec3 o = vec3(a, b, c), q = i + o, r = o + vec3(h13(q), h13(q + 31.7), h13(q + 71.3)) - f; float d = dot(r, r); if (d < bd) { bd = d; id = q; br = r; } } return (vec3(h13(id + 5.1), h13(id + 47.9), h13(id + 91.7)) - .5) * .7 + br; }
#endif
vec2 occl() { float a = min(1., 2.15 * open3(uAS, vWP + vWN * 1.05, uASlo, uASsz)); if (uAOon > .5) a *= min(1., 2.15 * open3(uAO, vLP + vLN * .34, uAOlo, uAOsz)); return vec2(mix(.10, 1., a * a * (1.6 - .6 * a)), mix(.06, 1., a * a)); }
`;
const VERT = /* glsl */`
varying vec3 vLP; varying vec3 vWP; varying vec3 vLN; varying vec3 vWN; varying float vRnd;
#ifdef K_TERRAIN
varying vec3 vMask;
#endif
#ifdef KUV
varying vec2 vUvK;
#endif
`;
export const shared = { uAS: { value: null }, uASlo: { value: new T.Vector3() }, uASsz: { value: new T.Vector3(1, 1, 1) }, uHaze: { value: 28000 }, uPx: { value: .0006 }, uNaip: { value: null }, uNaipM: { value: null } };
const blank = new T.Data3DTexture(new Uint8Array([255]), 1, 1, 1); blank.format = T.RedFormat; blank.needsUpdate = true; shared.uAS.value = blank;
const KEY = { hull: 'HULL', tile: 'TILE', dome: 'DOME', strut: 'STRUT', ribs: 'RIBS', stain: 'STAIN', precast: 'PRECAST', tex: 'CONC', soot: 'SOOT', armour: 'ARMOUR', nozzle: 'NOZZLE', striae: 'STRIAE', rivets: 'RIVETS', finrust: 'FINRUST', speckle: 'SPECKLE', foliage: 'FOLIAGE', waves: 'WAVES', terrain: 'TERRAIN', grating: 'GRATING', foil: 'FOIL' }, UV = new Set(['dome', 'ribs', 'armour', 'nozzle', 'striae', 'rivets', 'terrain']), cache = new Map();
/** env: {tex:{booster:{col,orm},…}}; vol: {tex, lo, sz} sky-visibility volume of the part, or null */
export function material(name, env, volKey, vol) {
  const id = name + '|' + volKey; if (cache.has(id)) return cache.get(id); const d = MAT[name] || MAT.default, k = name === 'tile_felt' ? 'FELT' : KEY[d.k], phys = d.spec !== undefined, m = new (phys ? T.MeshPhysicalMaterial : T.MeshStandardMaterial)({ color: new T.Color(...d.c), roughness: d.r, metalness: d.m, vertexColors: true, side: k === 'FOLIAGE' || k === 'GRATING' ? T.DoubleSide : T.FrontSide });
  if (phys) m.specularIntensity = d.spec * 2; if (d.emit) { m.emissive = new T.Color(...d.emit); m.emissiveIntensity = d.es * .35; } const hull = k === 'HULL'; if (hull) { const t = env.tex[d.tex]; m.map = t.col; m.roughnessMap = t.orm; m.metalnessMap = t.orm; m.bumpMap = t.orm; m.bumpScale = .0045; m.color.set(1, 1, 1); m.roughness = 1; m.metalness = 1; }
  if (k === 'WAVES') m.roughness = .09; const uvk = UV.has(d.k), cv = !!(d.cv || d.rv); m.defines = { ...(m.defines || {}) }; if (k) m.defines['K_' + k] = ''; if (cv) m.defines.HAS_CV = ''; if (uvk) m.defines.KUV = '';
  const u = { uC: { value: new T.Vector3(...d.c) }, uC2: { value: new T.Vector3(...(d.c2 || d.c)) }, uNoise: { value: new T.Vector4(d.cv || 0, d.rv || 0, d.ns || 4, 0) }, uKind: { value: new T.Vector4(d.fs ?? d.st ?? .5, d.fa ?? d.nc ?? 0, d.vm || 1, 0) }, uAO: { value: vol ? vol.tex : blank }, uAOlo: { value: vol ? vol.lo : new T.Vector3() }, uAOsz: { value: vol ? vol.sz : new T.Vector3(1, 1, 1) }, uAOon: { value: vol ? 1 : 0 }, ...shared }; m.userData.u = u;
  m.onBeforeCompile = s => { Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT).replace("#include <color_vertex>", '#include <color_vertex>\n#ifdef K_TERRAIN\n vMask = vColor.rgb * 2.; vColor.rgb = vec3(.5);\n#endif').replace('#include <project_vertex>', `#include <project_vertex>
      { vec4 lp = vec4(transformed, 1.); vec3 ln = objectNormal; vRnd = 0.;
      #ifdef USE_INSTANCING
        lp = instanceMatrix * lp; ln = normalize(mat3(instanceMatrix) * ln); vRnd = fract(dot(instanceMatrix[3].xyz, vec3(12.9898, 78.233, 37.719)) * .013);
      #endif
      vLP = lp.xyz; vLN = ln; vec3 w = (modelMatrix * lp).xyz; vWP = vec3(w.x, -w.z, w.y); vec3 wn = normalize(mat3(modelMatrix) * ln); vWN = vec3(wn.x, -wn.z, wn.y);
      #ifdef KUV
        vUvK = uv;
      #endif
      }`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform mat3 normalMatrix;\n#ifdef K_TERRAIN\nvarying vec3 vMask;\n#endif\n#ifdef KUV\nvarying vec2 vUvK;\n#endif\n' + LIB)
      .replace('#include <color_fragment>', `#ifdef K_GRATING\n { vec2 q = vLP.xy; vec2 fw = fwidth(q) * vec2(30., 10.); float cov = max(step(fract(q.x * 30.), .3), step(fract(q.y * 10.), .16)); if (max(fw.x, fw.y) > .6) cov = step(h13(vec3(gl_FragCoord.xy, 1.)), .41); if (cov < .5) discard; }\n#endif\n diffuseColor.rgb *= vColor.rgb * 2.; weather(diffuseColor.rgb);`)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = clamp(roughnessFactor + gRough, .06, 1.);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        #if defined(K_HULL) || defined(K_WAVES)
          { vec3 gl = gGrad; float fade = 1.; 
          #ifdef K_WAVES
            fade = clamp(60. / length(vViewPosition), .15, 1.);
          #endif
          vec3 gv = normalMatrix * gl * fade; normal = normalize(normal - (gv - dot(gv, normal) * normal)); }
        #elif defined(K_FOIL)
          { vec3 fq = vLP + (vec3(fbm(vLP * uKind.x * .55), fbm(vLP * uKind.x * .55 + 7.3), fbm(vLP * uKind.x * .55 + 19.1)) - .5) * 1.1 / uKind.x; float fd = clamp(1.6 - fwidth(vLP.z) * uKind.x * 1.5, 0., 1.); vec3 ft = facet(fq * uKind.x) + .5 * facet(fq * uKind.x * 2.7); normal = normalize(normal + normalMatrix * ft * uKind.y * fd); }
        #elif defined(K_RIBS) || defined(K_STRIAE) || defined(K_TERRAIN)
          { vec3 sx = dFdx(vViewPosition), sy = dFdy(vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1); vec3 gr = sign(det) * (dFdx(gH) * r1 + dFdy(gH) * r2); normal = normalize(abs(det) * normal - clamp(gr, -abs(det) * .5, abs(det) * .5)); }
        #endif`)
      .replace('#include <aomap_fragment>', `{ vec2 o = occl(); reflectedLight.indirectDiffuse *= o.x; reflectedLight.indirectSpecular *= o.y; }`)
      .replace('#include <opaque_fragment>', `{ float hz = 1. - exp(-length(vViewPosition) / uHaze); outgoingLight = mix(outgoingLight, vec3(1.22, 1.40, 1.48), hz); }\n#include <opaque_fragment>`); };
  m.customProgramCacheKey = () => [k || '-', cv, phys, hull, uvk].join(); if (name === 'stencil') { m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -4; } cache.set(id, m); return m;
}
export const eachMaterial = f => { for (const m of cache.values()) f(m); };

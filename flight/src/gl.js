// gl.js - small helpers around three.js for full-screen passes and render targets
import * as T from 'three';
export const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const tri = new T.BufferGeometry(); tri.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); const ocam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
export const VS = 'in vec3 position; out vec2 uv; void main() { uv = position.xy * .5 + .5; gl_Position = vec4(position.xy, 0., 1.); }';
export class Pass { constructor(fs, uniforms = {}, o = {}) { this.u = uniforms; this.m = new T.RawShaderMaterial({ glslVersion: T.GLSL3, vertexShader: VS, fragmentShader: 'precision highp float; precision highp int; precision highp sampler2D; precision highp sampler3D; in vec2 uv; ' + (o.mrt ? '' : 'layout(location=0) out vec4 o;\n') + fs, uniforms, depthTest: false, depthWrite: false, blending: T.NoBlending, ...o.mat }); this.mesh = new T.Mesh(tri, this.m); this.mesh.frustumCulled = false; this.scene = new T.Scene(); this.scene.add(this.mesh); }
  run(r, target = null, layer = 0) { r.setRenderTarget(target, layer); const a = r.autoClear; r.autoClear = false; r.render(this.scene, ocam); r.autoClear = a; }
  /* the same in tiles that are sent one by one: a long draw call makes the driver reset the GPU */
  tiles(r, target, nx = 4, ny = 4) { const g = r.getContext(), w = target.width, h = target.height, a = r.autoClear, X = Math.ceil(w / nx), Y = Math.ceil(h / ny); r.autoClear = false; target.scissorTest = true; for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { target.scissor.set(x * X, y * Y, Math.min(X, w - x * X), Math.min(Y, h - y * Y)); r.setRenderTarget(target); r.render(this.scene, ocam); g.flush(); } target.scissorTest = false; target.scissor.set(0, 0, w, h); r.setRenderTarget(target); r.autoClear = a; } }
export const rt = (w, h, o = {}) => new T.WebGLRenderTarget(w, h, { type: T.HalfFloatType, format: T.RGBAFormat, minFilter: T.LinearFilter, magFilter: T.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o });
export const image = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error('image ' + src)); i.src = src; });
export const texture = async (src, o = {}) => { const im = await image(src), t = new T.Texture(im); t.colorSpace = T.SRGBColorSpace; t.wrapS = o.wrap || T.ClampToEdgeWrapping; t.wrapT = T.ClampToEdgeWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.anisotropy = o.an || 16; t.needsUpdate = true; return t; };
export const NOISE = /* glsl */`
float h13(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec3 x) { vec3 i = floor(x), w = fract(x), u = w * w * (3. - 2. * w); return mix(mix(mix(h13(i), h13(i + vec3(1, 0, 0)), u.x), mix(h13(i + vec3(0, 1, 0)), h13(i + vec3(1, 1, 0)), u.x), u.y), mix(mix(h13(i + vec3(0, 0, 1)), h13(i + vec3(1, 0, 1)), u.x), mix(h13(i + vec3(0, 1, 1)), h13(i + vec3(1)), u.x), u.y), u.z); }
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
`;

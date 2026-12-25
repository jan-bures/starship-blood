# Writes scenes for the renderer (.star): chunks of a four-letter name, the length in bytes and the data, everything little-endian and padded to 8 bytes. The world has Z up.
#   VERT 28 bytes a corner: place, normal on an octahedron (2 x 16 bits), picture coordinates, tint 0..2 (3 x 10 bits)
#   TRIS a, b, c, material;  PART first corner, corners, first triangle, triangles;  BODY part, holes, random number, index
#   MATS 48 bytes a material, see Mat in core/scene.blood;  NUMS numbers of the material programs
#   PICn a picture file, first a word: 1 = colour;  FRAM the pictures of the film, see frames();  SKYS panorama per picture in RGBE
import struct, numpy as np
def oct16(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-12); a, b = n[:, 0].copy(), n[:, 1].copy(); s = lambda x: np.where(x < 0, -1., 1.); f = n[:, 2] < 0
    a[f], b[f] = ((1 - np.abs(n[:, 1])) * s(n[:, 0]))[f], ((1 - np.abs(n[:, 0])) * s(n[:, 1]))[f]; q = lambda x: (np.clip(x * .5 + .5, 0, 1) * 65535 + .5).astype(np.uint32); return q(a) | q(b) << 16
def tint10(c): q = (np.clip(c * .5, 0, 1) * 1022 + .5).astype(np.uint32); return q[:, 0] | q[:, 1] << 10 | q[:, 2] << 20
def corners(p, n, uv, tint): # (N, 7) words
    r = np.empty((len(p), 7), np.uint32); r[:, :3] = np.ascontiguousarray(p, np.float32).view(np.uint32); r[:, 3] = oct16(np.asarray(n, np.float64)); r[:, 4:6] = np.ascontiguousarray(uv, np.float32).view(np.uint32); r[:, 6] = tint10(tint); return r
def weld(r, corner): # drops corners that occur twice; corner: list of rows for every triangle corner
    v = np.ascontiguousarray(r[corner]).view(np.dtype((np.void, 28))).ravel(); _, fi, inv = np.unique(v, return_index=True, return_inverse=True); return r[corner][fi], inv.astype(np.uint32).reshape(-1, 3)
class Star:
    def __init__(s, path): s.f = open(path, 'wb')
    def put(s, name, *data):
        b = b''.join(bytes(d) if isinstance(d, (bytes, bytearray)) else np.ascontiguousarray(d).tobytes() for d in data); s.f.write(name.encode().ljust(4)[:4] + b'\0' * 4 + struct.pack('<Q', len(b)) + b + b'\0' * (-len(b) % 8))
    def scene(s, meshes, bodies): # meshes: (corner rows, triangles a b c, material per triangle); bodies: part, holes, random, index
        V, T, P, nv, nt = [], [], [], 0, 0
        for r, t, m in meshes: V.append(r); T.append(np.concatenate([t + nv, m[:, None]], 1).astype(np.uint32)); P.append((nv, len(r), nt, len(t))); nv += len(r); nt += len(t)
        s.put('VERT', *V); s.put('TRIS', *T); s.put('PART', np.array(P, np.uint32)); s.put('BODY', b''.join(struct.pack('<IIff', *b) for b in bodies))
    def mats(s, rows): s.put('MATS', b''.join(struct.pack('<8f4I', *r) for r in rows))
    def picture(s, data, colour): s.put('PICT', struct.pack('<II', 1 if colour else 0, 0), data)
    def frames(s, F, nbodies): # each: no, sun direction, irradiance, half angle in degrees; two cameras (4x4 rows of the matrix without the last, height angle in degrees), lamps (place, radius, radiance, pull), bodies open and closed (n, 3, 4), own values (n, 4)
        two = any('lamps2' in f for f in F); L = max([len(f['lamps']) for f in F] + [0]); b = [struct.pack('<4I', len(F), nbodies, L, int(two))]
        for f in F:
            b.append(struct.pack('<IIff', f['no'], len(f['lamps']), f['half'], 0) + np.array([*f['sun'], 0, *f['light'], 0], np.float32).tobytes())
            for m, fov in f['cam']: b.append(np.array([*np.asarray(m)[:3].ravel(), fov, 0, 0, 0], np.float32).tobytes())
            for g in [f['lamps']] + ([f.get('lamps2', f['lamps'])] if two else []): b.append(np.array([list(q) for q in g] + [[0] * 8] * (L - len(g)), np.float32).reshape(-1, 8).tobytes())
            b += [np.ascontiguousarray(f[k], np.float32).tobytes() for k in ('open', 'shut', 'own')]
        s.put('FRAM', *b)
    def skies(s, P): # panoramas (h, w, 4) RGBE, first row = zenith, turned so that u = atan(x, y) / 2 pi + 1/2
        s.put('SKYS', struct.pack('<4I', len(P), P[0].shape[1], P[0].shape[0], 0), *P)
    def close(s): s.f.close()
def rgbe(a):
    m = np.maximum(a.max(2), 1e-32); e = np.floor(np.log2(m)) + 1; q = np.clip(a / (2. ** e)[..., None] * 256, 0, 255); return np.concatenate([q, np.where(m > 1e-30, e + 128, 0)[..., None]], 2).astype(np.uint8)
def read_hdr(path): # flat RGBE file
    d = open(path, 'rb').read(); i = d.index(b'\n\n') + 2; j = d.index(b'\n', i); q = d[i:j].split(); h, w = int(q[1]), int(q[3]); a = np.frombuffer(d, np.uint8, offset=j + 1); assert len(a) == w * h * 4, 'packed HDR'; return a.reshape(h, w, 4)
def lamp(p, r, radiance): return [*p, r, *radiance, float(np.dot(radiance, (.2126, .7152, .0722))) * r * r]

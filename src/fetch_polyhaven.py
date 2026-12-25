"""Download CC0 HDRIs / PBR maps from Poly Haven. usage: fetch_polyhaven.py outdir res kind id..."""
import sys, json, urllib.request, pathlib
out, res, kind, ids = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4:]
UA = {'User-Agent': 'Mozilla/5.0 (asset-fetch)'}
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
for i in ids:
    f = json.loads(get(f'https://api.polyhaven.com/files/{i}'))
    if kind == 'hdri':
        e = f['hdri'][res]['hdr']; p = out / f'{i}_{res}.hdr'
        if not p.exists(): p.write_bytes(get(e['url']))
        print(p, p.stat().st_size)
    else:
        for m in ('Diffuse', 'nor_gl', 'Rough'):
            if m not in f: continue
            e = f[m][res]['jpg']; p = out / f'{i}_{m}_{res}.jpg'
            if not p.exists(): p.write_bytes(get(e['url']))
            print(p, p.stat().st_size)

"""CC0 scans from Poly Haven for the studio test, into AH_ASSETS/tex/studio/<id>/ (diffuse, nor_gl, arm). Never overwrites.

  python art/studio/fetch_textures.py

Prints author, real size and whether the asset's own page says CC0. art/studio/SOURCES.md keeps the record."""
import json, os, sys, urllib.request
ASSETS = os.path.abspath(os.path.expanduser(os.environ.get('AH_ASSETS') or '~/Projects/stoley-assets'))
WANT = {'smooth_concrete_floor': '2k', 'black_walnut_veneer_02': '2k', 'oak_veneer_01': '2k', 'concrete_wall_007': '2k', 'white_plaster_02': '2k', 'beige_wall_001': '2k',
        'poly_wool_herringbone': '1k', 'hessian_380': '1k', 'caban': '1k', 'wool_boucle': '1k'}

def get(url): return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=60).read()

for name, size in WANT.items():
    out = f'{ASSETS}/tex/studio/{name}'
    if os.path.exists(out + '/diffuse.jpg'): print(name, 'is here'); continue
    files = json.loads(get('https://api.polyhaven.com/files/' + name)); os.makedirs(out, exist_ok=True)
    for k in files:
        if k.lower() in ('diffuse', 'nor_gl', 'arm'): open(f'{out}/{k.lower()}.jpg', 'wb').write(get(files[k][size]['jpg']['url']))
    info = json.loads(get('https://api.polyhaven.com/info/' + name)); page = get('https://polyhaven.com/a/' + name).decode('utf8', 'ignore')
    print(name, size, list(info['authors']), [round(d / 1000, 3) for d in info['dimensions']], sorted(os.listdir(out)), 'CC0 on its page:', 'CC0' in page, flush=True)

"""lm_*.npy (linear) -> 8-bit sRGB webp plus a scale factor, and the zone's data file. args: <zone build dir> <public zone dir> <zone json out>"""
import sys, os, glob, json, shutil, numpy as np
from PIL import Image, ImageFilter
b, out, data = sys.argv[1:4]; d = json.load(open(b + '/scene-data.json')); d['lightmaps'] = {}; white = d.pop('white')
for f in sorted(glob.glob(b + '/lm_*.npy')):
    g = os.path.basename(f)[3:-4]; a = np.load(f); s = white.get(g) or float(np.clip(np.percentile(a.max(2), 99.6), .5, 12))
    # firefly guard: clamp texels far above their 3x3 median neighbourhood
    n = np.clip(a / s, 0, 1); e = np.where(n <= .0031308, n * 12.92, 1.055 * n ** (1 / 2.4) - .055)
    im = Image.fromarray((e * 255 + .5).astype('uint8')); med = im.filter(ImageFilter.MedianFilter(3))
    x, m = np.asarray(im).astype(int), np.asarray(med).astype(int)
    Image.fromarray(np.where(abs(x - m) > 10, m, x).astype('uint8')).save(f'{out}/lightmap-{g}.webp', quality=90, method=6)
    d['lightmaps'][g] = {'path': f'/after-hours/zones/{d["id"]}/lightmap-{g}.webp', 'scale': round(s, 4)}
d['model'] = f'/after-hours/zones/{d["id"]}/model.glb'
json.dump(d, open(data, 'w'), indent=2); print(d['lightmaps'])
if os.path.exists(b + '/room.hdr'): shutil.copy(b + '/room.hdr', out + '/../../textures/room.hdr')

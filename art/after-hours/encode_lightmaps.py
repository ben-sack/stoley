"""lm_*.npy (linear) -> 8-bit sRGB webp plus a scale factor. args: <build dir> <textures dir> <scene-data.json out>"""
import sys, json, shutil, numpy as np
from PIL import Image, ImageFilter
b, out, data = sys.argv[1:4]; d = json.load(open(b + '/scene-data.json')); d['lightmaps'] = {}
for g in ('shell', 'hifi', 'props'):
    a = np.load(f'{b}/lm_{g}.npy'); s = float(np.clip(np.percentile(a.max(2), 99.6), .5, 12))
    # firefly guard: clamp texels far above their 3x3 median neighbourhood
    n = np.clip(a / s, 0, 1); e = np.where(n <= .0031308, n * 12.92, 1.055 * n ** (1 / 2.4) - .055)
    im = Image.fromarray((e * 255 + .5).astype('uint8')); med = im.filter(ImageFilter.MedianFilter(3))
    x, m = np.asarray(im).astype(int), np.asarray(med).astype(int)
    Image.fromarray(np.where(abs(x - m) > 10, m, x).astype('uint8')).save(f'{out}/lightmap-{g}.webp', quality=90, method=6)
    d['lightmaps'][g] = {'path': f'/after-hours/textures/lightmap-{g}.webp', 'scale': round(s, 4)}
json.dump(d, open(data, 'w'), indent=2); shutil.copy(b + '/room.hdr', out + '/room.hdr'); print(d['lightmaps'])

"""lm_*.npy (linear) -> 8-bit sRGB webp plus a scale factor, and the zone's data file. args: <zone build dir> <public zone dir> <zone json out>"""
import sys, os, glob, json, shutil, struct, numpy as np
from PIL import Image
def beyond_z(glb, group, size, z0, soft=.5):
    """For every pixel of a group's lightmap, how far (0 to 1) the surface there lies past runtime z0, from the exported model."""
    d = open(glb, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); raw = d[28 + n:]; out = np.zeros((size, size), 'f4')
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = {5123: 'u2', 5125: 'u4', 5126: 'f4'}[a['componentType']]
        assert not v.get('byteStride'); return np.frombuffer(raw, t, a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    node = next(x for x in j['nodes'] if x.get('name') == 'static_' + group); assert not {'rotation', 'scale', 'matrix'} & set(node); dz = node.get('translation', [0, 0, 0])[2]
    for p in j['meshes'][node['mesh']]['primitives']:
        P, T, I = acc(p['attributes']['POSITION'])[:, 2] + dz, acc(p['attributes']['TEXCOORD_1']) * size - .5, acc(p['indices']).reshape(-1, 3)
        for t in I:
            a, b, c = T[t]; det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(det) < 1e-9 or P[t].max() < z0: continue
            lo, hi = np.maximum(np.floor(T[t].min(0)) - 2, 0).astype(int), np.minimum(np.ceil(T[t].max(0)) + 2, size - 1).astype(int); y, x = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / det; v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / det; w = 1 - u - v
            edge = 2 / np.sqrt(abs(det)); inside = (u > -edge) & (v > -edge) & (w > -edge); z = u * P[t[0]] + v * P[t[1]] + w * P[t[2]]      # a little over the edge, as the bake's margin is
            k = np.clip((z - z0) / soft, 0, 1) * inside; q = out[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; np.maximum(q, k, out=q)
    return out
b, out, data = sys.argv[1:4]; d = json.load(open(b + '/scene-data.json')); d['lightmaps'] = {}; white = d.pop('white'); hue = d.pop('hue', {})
for f in sorted(glob.glob(b + '/lm_*.npy')):
    g = os.path.basename(f)[3:-4]; a = np.load(f); s = white.get(g) or float(np.clip(np.percentile(a.max(2), 99.6), .5, 12))
    if g in hue:      # what is brighter than the map can hold keeps its colour: cut channel by channel, warm lamplight turns grey-green
        kept = a / np.maximum(a.max(2, keepdims=True) / s, 1); k = 1 if hue[g] is None else beyond_z(b + '/scene_raw.glb', g, a.shape[0], hue[g])[..., None]; a = np.minimum(a, s) * (1 - k) + kept * k
    # no median filter: the bake is denoised already, and a median eats strips a few texels wide and darkens the whole map by up to 7%
    n = np.clip(a / s, 0, 1); e = np.where(n <= .0031308, n * 12.92, 1.055 * n ** (1 / 2.4) - .055)
    Image.fromarray((e * 255 + .5).astype('uint8')).save(f'{out}/lightmap-{g}.webp', quality=90, method=6)
    d['lightmaps'][g] = {'path': f'/after-hours/zones/{d["id"]}/lightmap-{g}.webp', 'scale': round(s, 4)}
d['model'] = f'/after-hours/zones/{d["id"]}/model.glb'
json.dump(d, open(data, 'w'), indent=2); print(d['lightmaps'])
if os.path.exists(b + '/room.hdr'): shutil.copy(b + '/room.hdr', out + '/../../textures/room.hdr')

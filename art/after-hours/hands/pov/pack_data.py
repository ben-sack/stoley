"""Third step: the arm as plain arrays, its skin pictures, and the poses. AH_ASSETS/venv/bin/python pack_data.py <work folder>. Then pack.mjs."""
import sys, os, json, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from body import *
from PIL import Image, ImageDraw, ImageFilter
import nails
D = sys.argv[1]; A = Arm(D + '/arm.npz'); at = json.load(open(D + '/atlas.json')); size = at['size']; Z = np.load(D + '/arm.npz')
SRC = os.path.expanduser(os.environ.get('AH_ASSETS', '~/Projects/stoley-assets')) + '/hands/makehuman-skins02/x/skins/mindfront_aksel_skin/Aksel_Skin_'
idx = np.argsort(-A.W, 1)[:, :4]; w = np.take_along_axis(A.W, idx, 1); w /= w.sum(1, keepdims=True)
for n, a, t in (('position', A.v, 'f4'), ('normal', A.n, 'f4'), ('uv', Z['uv'], 'f4'), ('joints', idx, 'u2'), ('weights', w, 'f4'), ('index', A.tri, 'u4')): np.asarray(a).astype(t).tofile(f'{D}/arm.{n}.bin')

# the shape each hand has instead of the shared one, round the thumb: number, change in position (micrometres), normal
blob, shapes = b'', {}
for h in ('left', 'right'):
    q = np.load(f'{D}/shape_{h}.npz'); i = np.where(q['on'])[0]; shapes[h] = [len(blob), len(i)]
    blob += i.astype('<u2').tobytes() + b'\0' * (len(i) % 2 * 2) + ((q['v'][i] - A.v[i]) * 1e6).round().clip(-32767, 32767).astype('<i2').tobytes() + b'\0' * (len(i) % 2 * 2) + (q['n'][i] * 127).round().astype('i1').tobytes(); blob += b'\0' * (-len(blob) % 4)
open(D + '/shape.bin', 'wb').write(blob)

used = Image.new('L', size); dr = ImageDraw.Draw(used); uv = Z['uv'] * size
for t in A.tri: dr.polygon([tuple(uv[i]) for i in t], fill=255)
used = used.filter(ImageFilter.MaxFilter(9))                              # nothing of the body but the arm is kept
for name, f, k, flat in (('skin_color', 'diffuse.png', 2, (190, 140, 115)), ('skin_normal', 'NRM.png', 1, (128, 128, 255))):
    im = Image.open(SRC + f).convert('RGB'); assert im.size == (2048, 2048); base = Image.new('RGB', size, flat); out = base.copy()
    for x0, y0, x1, y1, x in at['rects']: out.paste(im.crop((x0, y0, x1, y1)), (x, 0))
    im = Image.composite(out, base, used).resize((size[0] * k, size[1] * k), Image.LANCZOS)
    if 'color' in name: im = im.filter(ImageFilter.UnsharpMask(14, 28, 0)).filter(ImageFilter.UnsharpMask(3, 45, 0))       # nails, creases and veins read from arm's length
    if 'color' in name: im = nails.paint(im)
    im.save(f'{D}/{name}.png')
nails.smooth(tuple(size)).save(f'{D}/skin_rough.png')

head = {'hand': 'wrist', 'cuff': 'wrist', 'fore': 'elbow', 'upper': 'elbow'}; bones = []
for b in A.bones:
    p = A.j['elbow'] * .5 if b == 'mid' else A.j[head.get(b, b)]; up = None if b[0] != 'f' or b == 'fore' else 'hand' if b[2] == '1' else b[:2] + str(int(b[2]) - 1)
    bones.append({'name': b, 'parent': up, 'head': p.round(6).tolist()})
def but(p, **k):
    q = p.copy(); n = {'spread': 0, 'base': 1, 'twist': 2, 'middle': 3, 'end': 4, 'k2': 6, 'm2': 7}
    for a, d in k.items():
        if a in n: q[n[a]] += np.radians(d)
        elif a == 'knuckles': q[[9, 12, 15]] += np.radians(d)
        elif a == 'middles': q[[10, 13, 16]] += np.radians(d)
    return q
hands = {}
for h in ('left', 'right'):
    f = np.load(f'{D}/hold_{h}.npz'); p = f['p'][6:]; s = {'left': 1., 'right': 1.12}[h]
    rest = p * .55 + .45 * np.radians([18, 8, 0, 10, 14, 0, 24, 26, 0, 32 * s, 36, 0, 36 * s, 40, -2, 40, 40])
    # letting go: the thumb lifts off the edge and back, the pointer finger straight back, with as little bending as that takes
    pads = [A.pad[1], A.pad[2]]; at_ = lambda q: A.skin(A.matrices(A.local(q), f['root']), pads); v0 = at_(p); go = [unit(x * (1, 0, 1)) for x in v0]
    want = v0 + np.array((go[0] * .007 + (0, .010, 0), go[1] * .009 + (0, .002, 0))); w_ = np.r_[[1, 1, 1.5, 1, 1], [1.5, .8, .8], [3] * 9]
    opened, _ = lm(lambda q: np.r_[((at_(q) - want) * 300).ravel(), (q - p) * w_ * 1.2], p, 40); opened[[9, 12, 15]] += np.radians(3); opened[[10, 13, 16]] += np.radians(4)        # the free fingers tuck away from the platter
    P = {'hold': p, 'open': opened, 'soft': but(p, knuckles=4 * s, middles=5), 'rest': rest}
    hands[h] = {'grip': {'position': f['root'][:3, 3].round(6).tolist(), 'rotation': quat(f['root'][:3, :3])}, 'poses': {k: {b: quat(R) for b, R in A.local(q).items()} for k, q in P.items()}}
def loosened(p, root, go):
    """The same hand with thumb and pointer finger moved off by these vectors, with as little bending as that takes."""
    pads = [A.pad[1], A.pad[2]]; at_ = lambda q: A.skin(A.matrices(A.local(q), root), pads); want = at_(p) + np.array(go); w_ = np.r_[[1, 1, 1.5, 1, 1], [1.5, .8, .8], [3] * 9]
    return lm(lambda q: np.r_[((at_(q) - want) * 300).ravel(), (q - p) * w_ * 1.2], p, 40)[0]
grips = {}
for name, g in (json.load(open(D + '/grips.json')) if os.path.exists(D + '/grips.json') else {}).items():
    p = np.array(g['angles']); I = np.eye(4); M = A.matrices(A.local(p), I); go = [-(M[f'f{f}3'][:3, :3] @ A.paddir[f]) * (.008 if f == 1 else .0025 if name == 'tonearm' else .008) for f in (1, 2)]
    opened = loosened(p, I, go)
    if name.startswith('sleeve'): opened[[6, 9, 12, 15]] -= np.radians(3); opened[[7, 10, 13, 16]] -= np.radians(4); opened[1] -= np.radians(8)          # a little wider, so that it leaves the row without brushing the card
    if name in ('sleeve-left', 'sleeve-right'): opened = p.copy(); opened[[1, 0]] += np.radians((-12, 6)); opened[[7, 10, 13, 16]] = np.radians((0, 2, 2, 2))          # the fingers are behind the card: they straighten, and the hand draws them out along their own length
    P = {'hold': p, 'open': opened, 'soft': p, 'rest': p * .5 + .5 * np.radians([18, 8, 0, 10, 14, 0, 26, 28, 0, 34, 38, 0, 38, 42, -2, 42, 42])}
    Mo = A.matrices(A.local(opened), I); at3 = lambda k, j: (Mo[f'f{k}{3 if j == "t" else j}'] @ np.append(A.j[f'f{k}{j}'], 1))[:3]; g['extra']['straight'] = unit(np.mean([at3(k, 1) - at3(k, 't') for k in (2, 3, 4, 5)], 0)).round(5).tolist()          # the way the fingers slide back out
    grips[name] = {'position': g['position'], 'rotation': g['rotation'], 'extra': g['extra'], 'poses': {k: {b: quat(R) for b, R in A.local(q).items()} for k, q in P.items()}}
up = unit(A.j['shoulder'] - A.j['elbow'])
json.dump({'bones': bones, 'shapes': shapes, 'hands': hands, 'grips': grips, 'forearm': A.L, 'axis': A.el.round(6).tolist(), 'upperAxis': up.round(6).tolist(), 'fwd': A.fwd.round(6).tolist(), 'side': A.side.round(6).tolist(), 'palm': A.palm.round(6).tolist(),
           'skinTile': [round(s * at['metresPerPixel'] / .014, 2) for s in size]}, open(D + '/pov.json', 'w')); print('packed', D, len(A.v), 'vertices', len(A.tri), 'triangles')

# fine lines of the skin, our own: a small repeating relief, one tile is 14 mm
N = 256; g = np.random.default_rng(7); y, x = np.mgrid[:N, :N] / N
def cells(count, squash):
    d1 = np.full((N, N), 9.); d2 = d1.copy()
    for a, b in g.random((count, 2)):
        dx, dy = np.abs(x - a), np.abs(y - b); d = np.hypot(np.minimum(dx, 1 - dx) * squash, np.minimum(dy, 1 - dy)); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d2 - d1
h = np.minimum(cells(170, 1.25) * 26, 1) * .75 + np.minimum(cells(620, 1) * 46, 1) * .25; F = np.fft.fft2(h); k = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))); h = np.fft.ifft2(F * np.exp(-(k * 5.5) ** 2)).real
r = np.stack((-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 2.2, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 2.2, np.ones_like(h)), -1); r /= np.linalg.norm(r, axis=-1, keepdims=True)
Image.fromarray(((r * .5 + .5) * 255).round().astype('uint8')).save(D + '/skin_detail.png')

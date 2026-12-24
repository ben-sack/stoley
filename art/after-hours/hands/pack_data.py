"""Second step: sleeve mesh, its relief as a normal map, and the textures. No Blender. AH_ASSETS/venv/bin/python -I pack_data.py <folder from export_hand.py>
The skin detail map is our own: small cells like the fine lines on real skin. The site repeats it over the hand."""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
D = sys.argv[1]; A = os.path.expanduser(os.environ.get('AH_ASSETS', '~/Projects/stoley-assets')); r = json.load(open(D + '/raw.json'))
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
img = lambda n: Image.fromarray(((n * .5 + .5) * 255).round().clip(0, 255).astype('uint8'))

# ---- skin
src = A + '/hands/makehuman-skins02/x/skins/mindfront_aksel_skin/Aksel_Skin_'
used = Image.new('L', r['atlas']['size']); dr = ImageDraw.Draw(used); uv = np.fromfile(D + '/skin.uv.bin', 'f4').reshape(-1, 2) * r['atlas']['size']
for q in np.fromfile(D + '/skin.index.bin', 'u4').reshape(-1, 3): dr.polygon([tuple(uv[i]) for i in q], fill=255)
used = used.filter(ImageFilter.MaxFilter(9))                     # nothing of the body but the hand is kept
for name, f in (('skin_color', 'diffuse.png'), ('skin_normal', 'NRM.png')):
    im = Image.open(src + f).convert('RGB'); assert im.size == (2048, 2048), im.size
    flat = Image.new('RGB', r['atlas']['size'], (190, 140, 115) if 'color' in name else (128, 128, 255)); out = flat.copy()
    for x0, y0, x1, y1, x in r['atlas']['rects']: out.paste(im.crop((x0, y0, x1, y1)), (x, 0))
    out = Image.composite(out, flat, used); k = 2 if 'color' in name else 1; out.resize((out.width * k, out.height * k), Image.LANCZOS).save(f'{D}/{name}.png')

n = 256; g = np.random.default_rng(7); y, x = np.mgrid[:n, :n] / n      # one tile is 14 mm
def cells(count, squash):
    p = g.random((count, 2)); d1 = np.full((n, n), 9.); d2 = d1.copy()
    for a, b in p:
        dx, dy = np.abs(x - a), np.abs(y - b); d = np.hypot(np.minimum(dx, 1 - dx) * squash, np.minimum(dy, 1 - dy)); d2 = np.where(d < d1, d1, np.minimum(d2, d)); d1 = np.minimum(d1, d)
    return d2 - d1
h = np.minimum(cells(170, 1.25) * 26, 1) * .75 + np.minimum(cells(620, 1) * 46, 1) * .25
F = np.fft.fft2(h); k = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))); h = np.fft.ifft2(F * np.exp(-(k * 5.5) ** 2)).real
dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)), (np.roll(h, -1, 0) - np.roll(h, 1, 0)); img(unit(np.stack((-dx * 2.2, dy * 2.2, np.ones_like(h)), -1))).save(D + '/skin_detail.png')
Image.open(A + '/gen/cloth_nor.png').convert('RGB').resize((256, 256), Image.LANCZOS).save(D + '/cloth_detail.png')

# ---- sleeve: the settled cloth, every STEP-th thread. What that loses goes into the normal map
S, T, st = np.load(D + '/cloth.npy'), np.load(D + '/along.npy'), r['sleeve']['step']; na, nr = S.shape[:2]
def normals(P):
    du = np.roll(P, -1, 1) - np.roll(P, 1, 1); dv = np.gradient(P, axis=0); return unit(np.cross(du, dv)), unit(du)
s = r['sleeve']; ax = np.array(r['axis']); mid = S.mean(1, keepdims=True); N, _ = normals(S); flip = np.sign((N * (S - mid)).sum()); N *= flip
keep = np.unique(np.r_[0:na:st, na - 1]); P = S[keep][:, ::st]; Nl, Tl = normals(P); Nl *= flip
def up(a, rows, w, hh):                                    # rows x around -> hh x w, wrapping around
    v = np.linspace(0, 1, hh) * (T[-1] - T[0]) + T[0]; i = np.interp(v, T[rows], np.arange(len(rows))); i0 = np.clip(i.astype(int), 0, len(rows) - 2); fi = (i - i0)[:, None, None]
    u = (np.arange(w) + .5) / w * a.shape[1]; u0 = u.astype(int); fu = (u - u0)[None, :, None]; u1 = (u0 + 1) % a.shape[1]; u0 %= a.shape[1]
    b = a[i0] * (1 - fi) + a[i0 + 1] * fi; return b[:, u0] * (1 - fu) + b[:, u1] * fu
w, hh = 512, 1024; hi, lo, tg = unit(up(N, np.arange(na), w, hh)), unit(up(Nl, keep, w, hh)), up(Tl, keep, w, hh); tg = unit(tg - lo * (tg * lo).sum(-1, keepdims=True)); bt = np.cross(lo, tg)
t = np.stack([(hi * tg).sum(-1), (hi * bt).sum(-1), (hi * lo).sum(-1)], -1)
v = np.linspace(0, 1, hh) * (T[-1] - T[0]); fade = 1 - np.clip((v - s['cuff']) / .003, 0, 1); a = (np.arange(w) + .5) / w * 2 * np.pi
t[..., 0] += .62 * np.sin(a * s['ribs'])[None] * fade[:, None]                          # knit ribs of the cuff
t = unit(np.maximum(t, (-9, -9, .15)))
# v runs down the image, so the green axis (up the image) points towards the hand
towards = np.sign((bt * np.gradient(up(S, np.arange(na), w, hh), axis=0)).sum()); t[..., 1] *= -towards; img(t).save(D + '/sleeve_normal.png')

# past the elbow: no wider than there, and long enough that its open end stays out of every picture
x = T[keep] - .016; c = P.mean(1, keepdims=True); t_ = np.clip((x - r['forearm'] + .06) / .2, 0, 1)[:, None, None]; P = c + (P - c) * (1 - .2 * t_ * t_ * (3 - 2 * t_)); length = T[-1] - T[0]
more = np.array((.14, .32, .55)); P = np.concatenate((P, P[-1] + more[:, None, None] * ax)); rows_v = np.r_[(T[keep] - T[0]) / length, 1 - more / length]
c0 = P[0].mean(0)                        # the cuff turns inside, so no edge is paper thin
rows = [c0 + (P[0] - c0) * k + ax * d for d, k in ((.022, .90), (.006, .915), (.0002, .955))] + list(P); P = np.stack(rows); m = P.shape[1]
Nn, _ = normals(P); Nn *= flip; Nn[:2] *= -1; Nn[2] = -ax; rows_v = np.r_[.022 / length, .006 / length, .0002 / length, rows_v]
P2 = np.concatenate((P, P[:, :1]), 1); N2 = np.concatenate((Nn, Nn[:, :1]), 1); q = m + 1
uv = np.stack(np.broadcast_arrays(np.arange(q)[None] / m, rows_v[:, None]), -1); idx = np.arange(len(P) * q).reshape(len(P), q)
a_, b_, c_, d_ = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel(); tri = np.concatenate((np.stack((a_, b_, c_), 1), np.stack((a_, c_, d_), 1)))
fn = np.cross(P2.reshape(-1, 3)[tri[:, 1]] - P2.reshape(-1, 3)[tri[:, 0]], P2.reshape(-1, 3)[tri[:, 2]] - P2.reshape(-1, 3)[tri[:, 0]])
if (fn * N2.reshape(-1, 3)[tri[:, 0]]).sum() < 0: tri = tri[:, ::-1]
# weights by distance past the wrist: hand, cuff, middle of the forearm, elbow end, upper arm
x = (P2 @ ax).reshape(-1); L = r['forearm']; names = [b['name'] for b in r['bones']]; W = np.zeros((len(x), len(names))); ss = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
hand = .55 * (1 - ss(-.018, .022)); m1, m2, m3 = ss(.03, L * .5), ss(L * .5, L * .9), ss(L - .05, L + .05)
for n_, w_ in (('hand', hand), ('cuff', (1 - hand) * (1 - m1)), ('mid', (1 - hand) * m1 * (1 - m2)), ('fore', (1 - hand) * m2 * (1 - m3)), ('upper', m3 * m2)): W[:, names.index(n_)] = w_
W /= W.sum(1, keepdims=True); j = np.argsort(-W, 1)[:, :4]; ww = np.take_along_axis(W, j, 1); ww /= ww.sum(1, keepdims=True)
for k, arr, dt in (('position', P2, 'f4'), ('normal', unit(N2), 'f4'), ('uv', uv, 'f4'), ('joints', j, 'u2'), ('weights', ww, 'f4'), ('index', tri, 'u4')): np.asarray(arr).reshape(-1, arr.shape[-1]).astype(dt).tofile(f'{D}/sleeve.{k}.bin')
print('sleeve', len(x), 'vertices', len(tri), 'triangles; metres per skin pixel', r['metresPerPixel'], 'atlas', r['atlas'])

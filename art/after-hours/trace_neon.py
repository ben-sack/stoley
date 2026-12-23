"""The neon's tubes, traced from public/logo.png: the middle line of every brush stroke. Writes neon_stoley.json next to this file.
   $AH_ASSETS/venv/bin/python trace_neon.py [overlay.png]
The points below only say which stroke is which and which way it runs. Each is then moved to the middle between the two edges of the brush mark,
measured across the stroke, so the letter shapes, the upward slant, the tail of the S and the leg of the Y are the logo's own."""
import os, sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); im = Image.open(H + '/../../public/logo.png').convert('RGBA'); W, HH = im.size
M = np.asarray(im.getchannel('A').filter(ImageFilter.GaussianBlur(4)), float) / 255        # closes the bristle marks
STROKES = {   # logo pixels
    'S':  [(308, 165), (265, 148), (205, 165), (188, 200), (230, 225), (300, 240), (338, 285), (295, 325), (190, 352), (50, 372)],
    'T1': [(350, 180), (405, 172), (460, 162)], 'T2': [(402, 175), (398, 260), (393, 352)],
    'O':  [(485, 128), (525, 108), (565, 160), (565, 225), (525, 280), (475, 295), (460, 250), (478, 200), (498, 178)],
    'L':  [(626, 115), (617, 190), (608, 258), (640, 252), (678, 238)],
    'E1': [(685, 110), (755, 97), (822, 88)], 'E2': [(721, 122), (712, 190), (712, 240), (750, 226), (793, 211)], 'E3': [(718, 166), (752, 160), (788, 153)],
    'Y1': [(848, 65), (862, 95), (877, 122)], 'Y2': [(944, 52), (905, 105), (870, 170), (830, 260), (795, 345), (760, 430)]}
PLAIN = ('T1', 'T2', 'E1', 'E3', 'Y1')
CORNER = {'L': 2, 'E2': 2}                                                   # these turn sharply there: bent in two runs
def resample(p, n):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], n); return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
def curve(p, n):
    """Catmull-Rom through the points, evenly spaced."""
    p = np.asarray(p, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for t in np.linspace(0, 1, 24, endpoint=False): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return resample(out + [p[-1]], n)
def ink(p): x, y = np.clip(p[..., 0], 0, W - 1.01), np.clip(p[..., 1], 0, HH - 1.01); return M[y.round().astype(int), x.round().astype(int)]
def middle(p, rounds=10):
    n = len(p); wide = np.zeros(n)
    for _ in range(rounds):
        t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; nrm = np.c_[-t[:, 1], t[:, 0]]; r = np.arange(0, 40, .5)
        edge = []
        for s in (1, -1): v = ink(p[:, None] + s * nrm[:, None] * r[None, :, None]) < .5; edge.append(np.where(v.any(1), v.argmax(1) * .5, 40.))
        good = (ink(p) > .5) & (edge[0] < 32) & (edge[1] < 32) & (np.arange(n) > 1) & (np.arange(n) < n - 2); wide = np.where(good, edge[0] + edge[1], 0)
        p = p + nrm * np.where(good, (edge[0] - edge[1]) / 2, 0)[:, None] * .6
        q = p.copy(); q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4; q[2:-2] = (p[:-4] + 4 * p[1:-3] + 6 * p[2:-2] + 4 * p[3:-1] + p[4:]) / 16; p = resample(q, n)
    return p, wide
out, widths = {}, []
for k, s in STROKES.items():
    runs = [s] if k not in CORNER else [s[:CORNER[k] + 1], s[CORNER[k]:]]; got = []
    for r in runs:
        L = float(np.hypot(*np.diff(np.asarray(r, float), axis=0).T).sum()); p, w = middle(curve(r, max(8, int(L / 7)))); widths += [v for v in w if v]; got.append(p)
    p = got[0]
    if k in PLAIN:                                                            # bristles make short bars wobble: one even bend through the same middle line
        t = np.linspace(-1, 1, len(p)); p = np.c_[np.polyval(np.polyfit(t, p[:, 0], 2), t), np.polyval(np.polyfit(t, p[:, 1], 2), t)]
    if len(got) == 2:                                                         # where the two middle lines cross, rounded as a glass bender would
        a, b = got; m = (a[-1] + b[0]) / 2; p = np.vstack([a[:-2], [(a[-3] + 2 * m) / 3], [m + (a[-3] + b[2] - 2 * m) * .18], [(b[2] + 2 * m) / 3], b[2:]])
    out[k] = resample(p, max(6, int(np.hypot(*np.diff(p, axis=0).T).sum() / 9)))
a = np.vstack(list(out.values())); x0, y0, x1, y1 = a[:, 0].min(), a[:, 1].min(), a[:, 0].max(), a[:, 1].max(); w = x1 - x0
on = float(np.mean(ink(a) > .5)); print(f'{len(out)} strokes, {len(a)} points, {100 * on:.1f}% on the ink, brush {np.median(widths):.0f} px wide, height/width {(y1 - y0) / w:.3f}')
json.dump({'source': 'public/logo.png', 'height': round((y1 - y0) / w, 4), 'strokes': {k: [[round(float((x - x0) / w), 4), round(float((y1 - y) / w), 4)] for x, y in p] for k, p in out.items()}}, open(H + '/neon_stoley.json', 'w'), separators=(',', ':'))
if len(sys.argv) > 1:
    b = Image.new('RGBA', im.size, (40, 40, 40, 255)); b.alpha_composite(im); d = ImageDraw.Draw(b)
    for p in out.values(): d.line([tuple(q) for q in p], fill='white', width=5, joint='curve')
    b.convert('RGB').save(sys.argv[1])

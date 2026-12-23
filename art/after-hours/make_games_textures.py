"""Atlas for the games wall and the clutter on the floor. Everything is drawn here except the snapshots, which are small crops of Stoley's own
supplied photos (AH_ASSETS/stoley-media/photos), and the wood, which is cut from the room's walnut scan. Marks on stickers, stubs and board are shapes and scribble: no words, names, dates or places.
   $AH_ASSETS/venv/bin/python make_games_textures.py <assets folder>      writes gen/games/{props.png, rough.png, glow.png, atlas.json}"""
import os, sys, json, glob, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
A = sys.argv[1].rstrip('/'); G = A + '/gen/games/'; os.makedirs(G, exist_ok=True); rng = np.random.default_rng(107); W, H = 2048, 1280
D = np.zeros((H, W, 3)); RO = np.full((H, W), .7); CELL = {}
def blur(h, s):
    s = (s, s) if np.isscalar(s) else s; f = [np.exp(-2 * (np.pi * np.fft.fftfreq(n) * q) ** 2) for n, q in zip(h.shape, s)]; return np.fft.ifft2(np.fft.fft2(h) * f[0][:, None] * f[1][None]).real
def noise(h, w, s): n = blur(rng.normal(0, 1, (h, w)), s); return (n - n.mean()) / n.std()
def put(name, x, y, a, rough=.7, inset=2):
    h, w = a.shape[:2]; assert x + w <= W and y + h <= H, name; D[y:y + h, x:x + w] = a[..., :3]; RO[y:y + h, x:x + w] = rough; CELL['g_' + name] = [(x + inset) / W, (y + inset) / H, (x + w - inset) / W, (y + h - inset) / H]
rgb = lambda *c: np.array(c, float)
S = 3
def sheet(w, h, bg): im = Image.new('RGB', (w * S, h * S), bg); d = ImageDraw.Draw(im); return im, lambda k, box, **o: getattr(d, k)([q * S for q in box], **{a: (b * S if a == 'width' else b) for a, b in o.items()})
def done(im): return np.asarray(im.resize((im.width // S, im.height // S), Image.LANCZOS), float)

# ---------------------------------------------------------------- rug: a flat weave in bands, faded, with the warp showing where people walk
w, h = 640, 864; y, x = np.mgrid[0:h, 0:w].astype(float); u, v = x / w, y / h
IND, RUST, OCH, CRM, BRN = rgb(34, 62, 60), rgb(112, 108, 74), rgb(170, 116, 46), rgb(184, 170, 138), rgb(52, 42, 34)      # teal, sage, ochre: the lounge's Persian rugs are red and blue
step = 9; X, Y = (x // step), (y // step); cw, ch = w // step, h // step                 # a weave is made of small steps
mx = np.minimum(X, cw - X); my = np.minimum(Y, ch - Y); e = np.minimum(mx, my); a = np.empty((h, w, 3)); a[:] = RUST
band = ((Y - 9) % 26); cx = np.abs((X + 2 * ((Y - 9) // 26 % 2) * 4.5) % 18 - 9); dy = np.abs(band - 13)
a[(cx + dy * .8 < 9.4)] = IND; a[(cx + dy * .8 < 7)] = CRM; a[(cx + dy * .8 < 5.2)] = RUST; a[(cx + dy * .8 < 2.6)] = OCH; a[(band < 2)] = BRN; a[(band == 2) | (band == 25)] = OCH
a[e < 9] = IND; a[(e < 9) & (np.abs(((X + Y) % 10) - 5) + np.abs(e - 5) < 3)] = CRM; a[(e == 8) | (e == 1)] = OCH; a[e < 1] = BRN
tone = 1 + .05 * noise(h, w, (.7, 5)) + .06 * noise(h, w, (3, 120)) + .035 * np.sin(y * np.pi / 1.5); wear = np.clip(.55 * noise(h, w, 70) + 1.1 * np.exp(-((u - .42) / .26) ** 2) - .1, 0, 1)
a = a * tone[..., None]; g = a.mean(2, keepdims=True); a = (a * .60 + g * .40) * .86; a = a * (1 - .62 * wear[..., None]) + rgb(134, 114, 88) * .62 * wear[..., None] * (1 + .10 * noise(h, w, (.6, 3)))[..., None]
stain = np.clip(noise(h, w, 46) - 1.9, 0, 1)[..., None]; a *= (1 - .45 * stain) * (1 - .16 * np.clip(noise(h, w, 24), 0, 1))[..., None]; put('rug', 0, 0, a, .95)

# ---------------------------------------------------------------- chalkboard: tallies under little signs, doodles, wiped marks
w, h = 456, 552; im = Image.new('L', (w * S, h * S), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(5)
def ln(p, k=3.2, f=215):
    for _ in range(2): d.line([((a + r.normal(0, .7)) * S, (b + r.normal(0, .7)) * S) for a, b in p], fill=int(f * r.uniform(.8, 1)), width=int(k * S * r.uniform(.6, 1)), joint='curve')
arc = lambda cx, cy, rx, ry, t0=0, t1=6.4, n=30: [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.linspace(t0, t1, n)]
ln([(228, 40), (232, 330)]); ln([(26, 104), (430, 96)])
ln(arc(96, 62, 22, 22)); ln(arc(96, 62, 8, 8)); ln([(300, 80), (330, 38), (360, 80), (292, 80)]); ln([(330, 80), (330, 92)])       # a ball and a tree stand for the two sides
def tally(x, y, n):
    for k in range(n):
        q, i = divmod(k, 5); ox = x + q * 76
        if i < 4: ln([(ox + i * 13 + r.normal(0, 1.5), y + r.normal(0, 3)), (ox + i * 13 + r.normal(0, 2.5), y + 40 + r.normal(0, 3))])
        else: ln([(ox - 9, y + 33), (ox + 48, y + 8)])
tally(44, 126, 9); tally(44, 194, 10); tally(44, 262, 3); tally(262, 124, 10); tally(262, 192, 6)
for i in range(4):
    for j in range(i + 1): ln(arc(100 + (j - i / 2) * 27, 400 + i * 23, 11, 11, n=18), 2.4)                                    # a rack
ln(arc(100, 520, 10, 10, n=18), 2.4); ln([(100, 506), (100, 484)], 2.2); ln([(93, 492), (100, 482), (107, 492)], 2.2)
ln([(262, 372), (330, 372), (296, 420), (262, 372)], 2.8); ln([(296, 420), (296, 462)], 2.8); ln([(274, 464), (318, 464)], 2.8); ln(arc(312, 366, 9, 9, n=14), 2.4)     # a drink
ln(arc(392, 420, 32, 32), 2.6); ln(arc(382, 410, 3, 5, n=8), 3); ln(arc(402, 410, 3, 5, n=8), 3); ln(arc(392, 420, 17, 15, .3, 2.8, 12), 2.6)                        # a face
ln([(252, 508), (276, 494), (300, 514), (324, 494), (348, 514), (372, 494), (396, 512), (420, 498)], 2.4, 150); ln([(262, 286), (408, 270)], 2.4, 120); ln([(262, 304), (380, 294)], 2.4, 110)
c = np.asarray(im.resize((w, h), Image.LANCZOS), float) / 255; grain = np.clip(.78 + .34 * noise(h, w, .8), 0, 1.1); c = c * grain; ghost = blur(np.roll(np.roll(c, 26, 0), -30, 1), (3, 16)) * .8
dust = np.clip(.10 + .055 * noise(h, w, (10, 44)) + .02 * noise(h, w, 1), 0, 1) + .22 * np.clip(ghost, 0, 1); a = rgb(34, 40, 37)[None, None] * (1 + .05 * noise(h, w, 2))[..., None] + dust[..., None] * rgb(150, 152, 144) + np.clip(c, 0, 1)[..., None] * rgb(188, 186, 174)
put('chalk', 644, 0, a, .92)

# ---------------------------------------------------------------- snapshots: supplied photos, printed small, with a pale border
PH = A + '/stoley-media/photos/'
SHOTS = [('1.2. *', (.44, .10, .98, .88), 'p'), ('10. *', (.0, .30, 1, 1), 'q'), ('12. *', (.05, .30, .98, 1), 'q'), ('13. *', (.0, .32, 1, 1), 'q'), ('3. *', (.18, .0, .86, 1), 'p'), ('5. *', (.10, .05, .95, 1), 'p'),
         ('7. *', (.05, .22, 1, 1), 'q'), ('1. *', (.18, .0, .82, .96), 'p'), ('11. *', (.12, .0, .88, .96), 'p'), ('6. *', (.0, .0, .8, 1), 'p'), ('2. *', (.22, .28, .78, 1), 'q')]
for i, (f, (x0, y0, x1, y1), kind) in enumerate(SHOTS):
    im = ImageOps.exif_transpose(Image.open(sorted(q for q in glob.glob(PH + f) if q.lower().endswith(('jpg', 'jpeg', 'png')))[0])).convert('RGB'); im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
    w, h = (208, 160) if kind == 'p' else (168, 204); bw = (9, 9, 9, 9) if kind == 'p' else (11, 11, 11, 42); p = np.asarray(ImageOps.fit(im, (w - bw[0] - bw[2], h - bw[1] - bw[3]), Image.LANCZOS), float)
    p = p * rgb(1.0, .95, .86) * .90 + rgb(16, 11, 8) if i % 3 else p.mean(2, keepdims=True) * .35 + p * .60 + rgb(20, 14, 8)
    a = np.empty((h, w, 3)); a[:] = rgb(214, 204, 182); a *= (1 + .02 * noise(h, w, 9))[..., None]; a[bw[1]:h - bw[3], bw[0]:w - bw[2]] = p; put(f'shot_{i}', 1104 + (i % 4) * 212, (i // 4) * 208, a, .38)
SHAPE = {i: k[2] for i, k in enumerate(SHOTS)}

# ---------------------------------------------------------------- stickers and stubs. Shapes only
PAL = ['#c8432e', '#e0d5b8', '#23211f', '#2d4a63', '#d39a34', '#46705a', '#d9775a', '#8d3b54']
def scuff(a, k=1.0):
    h, w = a.shape[:2]; m = np.clip(noise(h, w, 2.2) + .7 * noise(h, w, 9) - 1.75, 0, 1)[..., None] * k; a = a * (1 - m) + rgb(196, 184, 160) * m; g = a.mean(2, keepdims=True); return (a * .84 + g * .16) * .92 + 8
def sticker(i):
    c = [PAL[(i * 3 + j) % 8] for j in range(3)]; c[1] = c[1] if c[1] != c[0] else PAL[1]; im, p = sheet(96, 96, c[0]); k = i % 12
    if k == 0: p('ellipse', (14, 14, 82, 82), outline=c[1], width=6); p('polygon', (50, 20, 34, 52, 47, 52, 42, 78, 64, 42, 51, 42), fill=c[1])
    if k == 1: [p('ellipse', (48 - q, 48 - q, 48 + q, 48 + q), fill=(c[1] if n % 2 == 0 else c[0])) for n, q in enumerate((40, 32, 24, 16, 8))]
    if k == 2: [p('polygon', (48, 48, 48 + 60 * np.cos(t), 48 + 60 * np.sin(t), 48 + 60 * np.cos(t + .26), 48 + 60 * np.sin(t + .26)), fill=c[1]) for t in np.arange(0, 6.2, .5236)]; p('ellipse', (32, 32, 64, 64), fill=c[2])
    if k == 3: p('ellipse', (10, 10, 86, 86), fill=c[1]); p('ellipse', (34, 34, 62, 62), fill=c[0]); p('ellipse', (44, 44, 52, 52), fill=c[1])
    if k == 4: [p('rectangle', (0, j * 16, 96, j * 16 + 8), fill=c[1]) for j in range(6)]
    if k == 5: p('ellipse', (18, 18, 78, 78), fill=c[1]); [p('ellipse', (48 + sx * 13 - 5, 34, 48 + sx * 13 + 5, 48), fill=c[2]) for sx in (-1, 1)]; p('arc', (32, 34, 64, 66), start=20, end=160, fill=c[2], width=5)
    if k == 6: p('rectangle', (10, 10, 86, 86), outline=c[1], width=5); [p('line', (22, 26 + j * 12, 74 - (j * 17) % 23, 26 + j * 12), fill=c[1], width=4) for j in range(5)]
    if k == 7: [p('line', [q for x in range(0, 100, 6) for q in (x, 20 + j * 14 + 6 * np.sin(x / 9 + j))], fill=c[1], width=5) for j in range(5)]
    if k == 8: p('polygon', (48, 12, 84, 78, 12, 78), fill=c[1]); p('polygon', (48, 34, 66, 68, 30, 68), fill=c[0])
    if k == 9: [p('rectangle', (12 * j, 12 * q, 12 * j + 12, 12 * q + 12), fill=c[1]) for j in range(8) for q in range(8) if (j + q) % 2]
    if k == 10: p('ellipse', (12, 12, 84, 84), fill=c[1]); p('ellipse', (30, 6, 96, 78), fill=c[0])
    if k == 11: [p('ellipse', (14 + 24 * j - 7, 14 + 24 * q - 7, 14 + 24 * j + 7, 14 + 24 * q + 7), fill=c[1]) for j in range(4) for q in range(4)]
    return scuff(done(im))
for i in range(18): put(f'sticker_{i}', 1104 + (i % 9) * 100, 628 + (i // 9) * 100, sticker(i), .5)
for i in range(10):                                                       # the oldest ones: bleached, half scratched off
    a = sticker((i * 5 + 3) % 18); g = a.mean(2, keepdims=True); put(f'old_{i}', 1040 + i * 100, 1014, scuff((a * .45 + g * .55) * .50 + rgb(182, 164, 132) * .50, 1.0), .85)
def stub(i):
    bg = ['#d2c39c', '#c98f80', '#a9b5a2', '#d6a95c', '#b9b2a6', '#c7b08d'][i]; im, p = sheet(150, 66, bg); ink = ['#5a3226', '#3b2e2a', '#2f4238', '#54301c', '#2b3346', '#6b2a22'][i]
    p('rectangle', (6, 6, 144, 60), outline=ink, width=2); [p('line', (112, y, 112, y + 4), fill=ink, width=2) for y in range(6, 60, 8)]; [p('line', (120 + x, 14, 120 + x, 52), fill=ink, width=(1, 2, 3, 1, 2)[x // 4 % 5]) for x in range(0, 20, 4)]
    if i % 3 == 0: p('polygon', (30, 16, 48, 48, 12, 48), fill=ink)
    if i % 3 == 1: p('ellipse', (14, 18, 44, 48), fill=ink); p('ellipse', (22, 26, 36, 40), fill=bg)
    if i % 3 == 2: [p('rectangle', (14 + 8 * j, 20 + (j % 3) * 5, 18 + 8 * j, 48), fill=ink) for j in range(4)]
    [p('line', (56, 20 + j * 9, 102 - (j * 13) % 21, 20 + j * 9), fill=ink, width=2) for j in range(4)]; return scuff(done(im), .7)
for i in range(6): put(f'stub_{i}', 644 + (i % 3) * 153, 560 + (i // 3) * 70, stub(i), .85)

# ---------------------------------------------------------------- coasters, wood of the crates, flight case, small plain cells
def coaster(i): im, p = sheet(80, 80, ['#cbb78e', '#7d3326', '#2f4a4a', '#c6bda6'][i]); c = ['#7d3326', '#d8c9a2', '#cdb98b', '#38332e'][i]; p('ellipse', (8, 8, 72, 72), outline=c, width=3); [p('ellipse', (40 - q, 40 - q, 40 + q, 40 + q), outline=c, width=2) for q in (22, 14 - 3 * i, 8)]; a = scuff(done(im), .5); y, x = np.mgrid[0:80, 0:80]; return a * (1 - .3 * np.exp(-((np.hypot(x - 46, y - 36) - 26) / 1.6) ** 2))[..., None]
for i in range(4): put(f'coaster_{i}', 644 + i * 84, 704, coaster(i), .9)
def wood(h, w, base, k=1): n = noise(h, w, (1.0, 60)) * .10 + noise(h, w, (4, 160)) * .10 + noise(h, w, .8) * .03; a = base * (1 + k * n)[..., None]; return a * (1 - .30 * np.clip(noise(h, w, (7, 26)) - 1.1, 0, 1))[..., None]
for i, b in enumerate((rgb(118, 88, 56), rgb(104, 80, 54), rgb(94, 40, 28))): put(f'crate_{i}', 0, 872 + i * 72, wood(68, 512, b, 1.1), .8)
put('case', 520, 872, rgb(27, 27, 29) * (1 + .10 * noise(200, 260, 1.0) + .05 * noise(200, 260, 20))[..., None] + np.clip(noise(200, 260, (.8, 11)) - 2.5, 0, 1)[..., None] * rgb(92, 88, 82), .55)
cue = np.asarray(Image.open(A + '/gen/pool_cue.png').convert('RGB').rotate(90, expand=True).resize((1024, 40), Image.LANCZOS), float)   # tip on the left; our own drawing for the pool table
for i, t in enumerate((rgb(1, 1, 1), rgb(.86, .80, .72), rgb(1.02, .90, .74))): put(f'cue_{i}', 0, 1092 + i * 44, cue * t, .34)
V = np.asarray(Image.open(A + '/tex/walnut_veneer/diffuse.jpg').convert('RGB').rotate(90, expand=True), float) / 255; V = np.where(V <= .04045, V / 12.92, ((V + .055) / 1.055) ** 2.4) * np.array([.25, .155, .095])   # the bar's own tint
V = np.where(V <= .0031308, V * 12.92, 1.055 * np.clip(V, 1e-9, 1) ** (1 / 2.4) - .055) * 255
for i, (y, x) in enumerate(((300, 100), (1180, 700))): put(f'wood_{i}', 1040, 1118 + i * 78, np.asarray(Image.fromarray(V[y:y + 104, x:x + 1300].clip(0, 255).astype('uint8')).resize((1000, 74), Image.LANCZOS), float), .45)
PLAIN = {'napkin': ('#cfc7b4', .95), 'tube': ('#2a0805', .2), 'blackout': ('#2b120d', .6), 'glassgrey': ('#b7aca0', .15), 'porcelain': ('#cfc8ba', .35), 'cable': ('#1a1716', .75), 'box': ('#2a2a2b', .5), 'alu': ('#9c9a95', .38), 'steel': ('#6f6c68', .4), 'brass': ('#8a6c3e', .4), 'tape': ('#c9b98e', .8),
         'blue': ('#3f6f8e', .95), 'paper': ('#b9aa88', .9), 'fringe': ('#9a8a6c', .95), 'dark': ('#120e0c', .9), 'triangle': ('#2b2320', .4), 'grime': ('#3a2c22', .9)}
for i, (k, (c, r_)) in enumerate(PLAIN.items()): put(k, 1040 + (i % 9) * 68, 872 + (i // 9) * 68, np.ones((64, 64, 3)) * rgb(*[int(c[j:j + 2], 16) for j in (1, 3, 5)]) * (1 + (.0 if k == 'tube' else .05) * noise(64, 64, 2))[..., None], r_, 6)
px = lambda a: np.clip(a, 0, 255).round().astype('uint8'); Image.fromarray(px(D)).save(G + 'props.png'); Image.fromarray(px(np.dstack([np.ones_like(RO), RO, np.zeros_like(RO)])[::4, ::4] * 255)).save(G + 'rough.png')
# the tubes: deep red at their sides, a little paler where the glass faces you. U 0 is the side, U 1 the front
g = np.zeros((320, 512, 3)); x0, y0, x1, y1 = CELL['g_tube']; X0, X1 = int(x0 * 512), int(np.ceil(x1 * 512)); k = (np.linspace(0, 1, X1 - X0) ** 2.2)[None, :, None]; g[int(y0 * 320):int(np.ceil(y1 * 320)), X0:X1] = rgb(184, 16, 5) * (1 - k) + rgb(255, 66, 36) * k; Image.fromarray(px(g)).save(G + 'glow.png')
json.dump({'cells': {k: [round(q, 6) for q in v] for k, v in CELL.items()}, 'shots': SHAPE}, open(G + 'atlas.json', 'w'), indent=1); print(len(CELL), 'cells')

"""Draws the bar's textures from nothing: bottle glass, labels, leather, metals, clear glass, wear. Own work, no source images, no words, no fonts.
   $AH_ASSETS/venv/bin/python make_bar_textures.py <assets folder>
   tex/bar_props/diffuse.jpg, arm.jpg   1024 px atlas for everything that is not wood or clear glass. Published once and shared by both zones
   tex/bar_props/atlas.json             cell name: [x0, y0, x1, y1] as shares of the picture, y down
   gen/bar/glow.png                     64 px, same layout: what shines by itself
   gen/bar/clear.png, clear_glint.png   glasses, rings and wear, with alpha. Cells are in atlas.json too, as clear_*"""
import os, sys, json, numpy as np
from PIL import Image, ImageDraw
from bar_bottles import SHAPES, FINISH, LABELS
A = sys.argv[1].rstrip('/'); T, G = A + '/tex/bar_props/', A + '/gen/bar/'; os.makedirs(T, exist_ok=True); os.makedirs(G, exist_ok=True)
rng = np.random.default_rng(83); N = 1024
D = np.zeros((N, N, 3)); RO = np.full((N, N), .5); ME = np.zeros((N, N)); GL = np.zeros((64, 64, 3)); CELL = {}

def blur(h, s):
    s = (s, s) if np.isscalar(s) else s; f = [np.exp(-2 * (np.pi * np.fft.fftfreq(n) * q) ** 2) for n, q in zip(h.shape, s)]
    return np.fft.ifft2(np.fft.fft2(h) * f[0][:, None] * f[1][None]).real
def noise(h, w, s): n = blur(rng.normal(0, 1, (h, w)), s); return ((n - n.mean()) / n.std())[..., None]
def put(name, x, y, a, rough, metal=0, inset=3):
    """Cells keep a margin, so that neighbours do not bleed into small versions of the picture."""
    h, w = a.shape[:2]; D[y:y + h, x:x + w] = a; RO[y:y + h, x:x + w] = rough; ME[y:y + h, x:x + w] = metal
    CELL[name] = [(x + inset) / N, (y + inset) / N, (x + w - inset) / N, (y + h - inset) / N]
rgb = lambda *c: np.array(c, float)

# ---------------------------------------------------------------- bottle glass: one upright strip per finish, foot at the bottom, all the way round across
GLASS = {'spirit': (rgb(150, 70, 16), rgb(96, 80, 58)), 'green': (rgb(24, 50, 22), rgb(54, 80, 44)), 'black': (rgb(24, 16, 12), rgb(44, 32, 24)), 'clear': (rgb(128, 126, 114), rgb(98, 96, 88)),
         'teal': (rgb(18, 62, 68), rgb(40, 84, 88)), 'red': (rgb(142, 22, 12), rgb(104, 62, 50)), 'gold': (rgb(178, 118, 26), rgb(108, 94, 66))}
CAP = {'black': (rgb(24, 22, 21), .45, 0), 'oxblood': (rgb(92, 20, 18), .42, 0), 'wood': (rgb(124, 80, 44), .6, 0), 'steel': (rgb(168, 166, 160), .34, .35), 'brass': (rgb(122, 86, 34), .36, .35), 'cream': (rgb(206, 192, 162), .6, 0)}
W, H = 64, 256
for i, (name, (shape, glass, fill, cap, cz)) in enumerate(FINISH.items()):
    top = SHAPES[shape][0][-1][1]; v = 1 - (np.arange(H)[:, None] + .5) / H; z = v * top; u = (np.arange(W)[None] + .5) / W; c = np.cos(2 * np.pi * u)
    liquid, empty = GLASS[glass]; full = (v < fill)[..., None]
    # light gathers in the liquid towards the sides, and in two thin upright streaks where the glass bends it. Periodic, so there is no seam
    streak = np.exp(-((u - .30) / .035) ** 2) * .55 + np.exp(-((u - .67) / .020) ** 2) * .35
    k = .80 + .24 * np.abs(c) ** 2 + streak * np.clip((v - .04) / .05, 0, 1)
    a = np.where(full, liquid, empty) * k[..., None]
    a = np.where(full, a * (1.16 - .42 * v / fill)[..., None], a)                                      # deeper towards the top of the liquid
    a += np.exp(-((v - fill) / .006) ** 2)[..., None] * liquid * .55                                    # its surface, seen from the side
    a += np.exp(-(z / .006) ** 2)[..., None] * empty * .8                                              # thick foot
    r, m = np.full((H, W), .10), np.zeros((H, W))
    if cap:
        co, ro, me = CAP[cap]; on = np.broadcast_to(z > cz, (H, W)); knurl = 1 + .10 * np.cos(2 * np.pi * u * 16) * (cap in ('black', 'steel')) + .05 * noise(H, W, (1, 1))[..., 0]
        a = np.where(on[..., None], co * knurl[..., None], a); r = np.where(on, ro, r); m = np.where(on, me, m)
        a *= 1 - .45 * np.exp(-((z - cz) / .0016) ** 2)[..., None]
    put('glass_' + name, i * W, 0, a, r, m, 2)

# ---------------------------------------------------------------- labels: shapes and rules only
S = 4; lw, lh = 144, 192
CREAM, BLACK, NAVY, OCHRE, OX, GREEN, WHITE, SAND, RUST = '#e2d6b8', '#1b1918', '#1d2b42', '#c08a2e', '#7a231d', '#2b4a35', '#ece6d6', '#c8b48a', '#a8502a'
def sheet(bg): im = Image.new('RGB', (lw * S, lh * S), bg); d = ImageDraw.Draw(im); return im, lambda k, box, **o: getattr(d, k)([q * S for q in box], **o)
def rules(p, x0, x1, y, n, col, step=7, w=2):
    for j in range(n): m = (0, 14, 5, 22, 9)[j % 5]; p('line', (x0 + m, y + j * step, x1 - m, y + j * step), fill=col, width=w * S)
def edge(p, col, i=7, w=2): p('rectangle', (i, i, lw - i, lh - i), outline=col, width=w * S)
def label(i):
    if i == 0:  im, p = sheet(CREAM); edge(p, BLACK); p('ellipse', (42, 28, 102, 88), fill=OX); p('rectangle', (24, 108, 120, 116), fill=BLACK); rules(p, 34, 110, 132, 5, '#7d7159')
    if i == 1:  im, p = sheet(BLACK); edge(p, OCHRE, 8); edge(p, OCHRE, 14, 1); p('polygon', (72, 34, 104, 82, 72, 130, 40, 82), outline=OCHRE, width=3 * S); p('polygon', (72, 58, 88, 82, 72, 106, 56, 82), fill=OCHRE); rules(p, 40, 104, 150, 3, '#8a6a34')
    if i == 2:  im, p = sheet(NAVY); [p('rectangle', (0, 112 + j * 14, lw, 118 + j * 14), fill=CREAM) for j in range(4)]; p('ellipse', (50, 30, 94, 74), fill=CREAM); p('ellipse', (62, 24, 104, 66), fill=NAVY)
    if i == 3:  im, p = sheet(OCHRE); p('polygon', (0, 150, 46, 66, 84, 130, 108, 92, 144, 150, 144, 192, 0, 192), fill=BLACK); p('ellipse', (88, 26, 118, 56), fill=CREAM)
    if i == 4:  im, p = sheet(WHITE); p('rectangle', (0, 0, lw, 58), fill=GREEN); p('rectangle', (0, 64, lw, 68), fill=GREEN); rules(p, 28, 116, 92, 4, '#57604f', 9); p('ellipse', (60, 142, 84, 166), outline=GREEN, width=3 * S)
    if i == 5:  im, p = sheet(OX); edge(p, SAND, 9, 2); [p('arc', (72 - r, 92 - r, 72 + r, 92 + r), start=180, end=360, fill=SAND, width=4 * S) for r in (46, 35, 24, 13)]; p('line', (22, 94, 122, 94), fill=SAND, width=3 * S); rules(p, 42, 102, 116, 5, '#a87a5e', 9)
    if i == 6:  im, p = sheet(SAND); [p('line', (x, 0, x, lh), fill='#a08a5e', width=3 * S) for x in range(8, lw, 16)]; p('rectangle', (26, 46, 118, 138), fill=CREAM, outline=BLACK, width=2 * S); rules(p, 42, 102, 66, 7, BLACK, 9, 2)
    if i == 7:  im, p = sheet(CREAM); p('polygon', (0, 0, lw, 0, 0, lh), fill=RUST); p('ellipse', (44, 68, 100, 124), fill=BLACK); p('ellipse', (56, 80, 88, 112), fill=CREAM)
    if i == 8:  im, p = sheet(GREEN); edge(p, CREAM, 8, 2); p('polygon', (72, 26, 112, 120, 32, 120), outline=CREAM, width=3 * S); p('line', (72, 40, 72, 140), fill=CREAM, width=3 * S); rules(p, 44, 100, 156, 2, CREAM)
    if i == 9:  im, p = sheet(BLACK); [p('rectangle', (18 + 28 * (j % 4), 24 + 28 * (j // 4), 38 + 28 * (j % 4), 44 + 28 * (j // 4)), fill=(CREAM, RUST, CREAM, OCHRE, CREAM)[(j * 3) % 5]) for j in range(16)]; rules(p, 28, 116, 154, 3, '#8f8570')
    if i == 10: im, p = sheet(WHITE); edge(p, NAVY, 6, 3); p('rectangle', (52, 26, 92, 126), fill=NAVY); p('ellipse', (60, 34, 84, 58), fill=WHITE); rules(p, 30, 114, 144, 4, '#55607a')
    if i == 11: im, p = sheet(RUST); [p('ellipse', (72 - r, 80 - r, 72 + r, 80 + r), outline=CREAM, width=3 * S) for r in (54, 40, 26)]; p('ellipse', (62, 70, 82, 90), fill=CREAM); p('rectangle', (0, 154, lw, 172), fill=CREAM)
    if i == 12: im, p = sheet(CREAM); [p('line', (-20 + j * 18, 100, 20 + j * 18, 20), fill=NAVY, width=5 * S) for j in range(9)]; p('rectangle', (0, 104, lw, lh), fill=CREAM); p('rectangle', (0, 102, lw, 106), fill=NAVY); rules(p, 24, 120, 126, 6, '#6e6a5e', 9)
    if i == 13: im, p = sheet('#d9c7a0'); edge(p, OX, 7, 4); p('ellipse', (28, 46, 84, 102), outline=OX, width=6 * S); p('ellipse', (60, 46, 116, 102), fill=OX); rules(p, 44, 100, 130, 4, OX)
    a = np.asarray(im.resize((lw, lh), Image.LANCZOS), float); y, x = np.mgrid[0:lh, 0:lw]; e = np.minimum(np.minimum(x, lw - 1 - x), np.minimum(y, lh - 1 - y))
    a = a * (1 + .025 * noise(lh, lw, 1.2) + .035 * noise(lh, lw, 22)) * (.93 + .07 * np.clip(e / 9, 0, 1))[..., None]
    return a * (.90, .87, .79)                                                                          # paper that has stood in a bar for years
for i in range(LABELS): put(f'label_{i}', (i % 7) * 146, 258 + (i // 7) * 194, label(i), .62)

# ---------------------------------------------------------------- leather seat from above: worn pale in the middle, with fine creases
n = 256; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; q = np.hypot(x, y); base = rgb(44, 14, 10)
pts = rng.uniform(0, n, (1500, 2)); yy, xx = np.mgrid[0:n, 0:n]; f1 = np.full((n, n), 1e9); f2 = f1.copy()
for px, py in pts: dd = np.hypot(xx - px, yy - py); f2 = np.where(dd < f1, f1, np.minimum(f2, dd)); f1 = np.minimum(f1, dd)
crease = np.clip((f2 - f1) / 1.6, 0, 1); wear = np.exp(-(q / .62) ** 4)
a = base * (.86 + .14 * crease + .20 * wear * (.7 + .3 * noise(n, n, 9)[..., 0]))[..., None] + wear[..., None] * rgb(13, 5, 2) * (.6 + .4 * noise(n, n, 14))
seam = np.exp(-((q - .855) / .012) ** 2); stitch = np.exp(-((q - .82) / .008) ** 2) * (np.sin(np.arctan2(y, x) * 70) > -.2)
a = a * (1 - .55 * seam)[..., None] + stitch[..., None] * rgb(34, 22, 13)
put('leather', 0, 646, a, .66 - .10 * wear); put('leather_side', 896, 0, base * (.88 + .05 * noise(128, 128, 1.4)), .66)

# ---------------------------------------------------------------- plain cells
PLAIN = {   # colour, roughness, metal. Metal stays at .35: the bar has no real light, and full metal would show nothing but black there
    'brass': (rgb(164, 128, 74), .26, .35), 'brass_worn': (rgb(136, 104, 60), .40, .35), 'steel': (rgb(176, 174, 168), .30, .35), 'steel_dark': (rgb(38, 36, 34), .42, .35), 'rubber': (rgb(26, 25, 25), .80, 0),
    'black': (rgb(22, 20, 19), .35, 0), 'lamp_inner': (rgb(214, 194, 158), .6, 0), 'bulb': (rgb(255, 226, 180), .5, 0), 'strip': (rgb(255, 222, 176), .5, 0), 'towel': (rgb(206, 198, 180), .95, 0),
    'ice': (rgb(190, 196, 196), .12, 0), 'beer': (rgb(196, 122, 26), .10, 0), 'whisky': (rgb(170, 84, 18), .08, 0), 'foam': (rgb(228, 214, 186), .85, 0), 'cork': (rgb(150, 108, 66), .85, 0), 'gap': (rgb(12, 9, 7), .9, 0)}
t = (np.arange(64) + .5 - 6) / 52; near = lambda c, w: np.exp(-((((t - c + .5) % 1) - .5) / w) ** 2)
bands = 1 + .55 * near(.70, .035) + .25 * near(.80, .06) - .38 * near(.58, .06) - .30 * near(.93, .07) + .22 * near(.25, .10) - .25 * near(.42, .05)   # polished metal shows the room as bright and dark stripes
# Aged brass. Nothing in the bar gives metal anything to reflect, so the reflections are painted: twice round a bar (t runs over the cell without its margin, so the ends meet), a dark side, a brown-gold
# middle and a narrow light. All soft, or a round column looks as if it had flat sides
k = .5 + .5 * np.cos(4 * np.pi * (t - .19)); lit = k ** 9; dim = (1 - k) ** 2.2
BRASS = rgb(116, 78, 26)[None] * (1 - .62 * dim)[:, None] + lit[:, None] * rgb(112, 88, 48)
SOFT = {'brass': .03, 'brass_worn': .10, 'steel': .025, 'towel': .05, 'cork': .03, 'rubber': .06}
for i, (name, (c, ro, me)) in enumerate(PLAIN.items()):
    a = np.broadcast_to(c, (64, 64, 3)) * (1 + SOFT.get(name, 0) * noise(64, 64, (.8, 5) if name.startswith(('brass', 'steel')) else 1.3))
    if name.startswith('steel') and name != 'steel_dark': a = a * bands[None, :, None]
    if name.startswith('brass'): a = BRASS[None] * (1 if name == 'brass' else .78) * (1 + (.03 if name == 'brass' else .09) * noise(64, 64, (6, .9)) + .05 * noise(64, 64, 9))
    if name == 'towel': a = a * np.where((np.abs(np.arange(64) - 14) < 4) | (np.abs(np.arange(64) - 25) < 2), .42, 1)[:, None, None]
    put(name, 262 + (i % 8) * 66, 646 + (i // 8) * 66, a, ro, me, 6)
g = np.arange(128); bar = lambda k, w: (g % k) < w
slots = np.where((bar(16, 9)[None] & ~((g < 8) | (g > 119))[:, None] & ~((g < 6) | (g > 121))[None])[..., None], rgb(30, 29, 28), rgb(158, 156, 150)); put('tray', 262, 780, slots, .36, .35)
ribs = np.where((bar(8, 4)[:, None] & bar(8, 4)[None])[..., None], rgb(40, 38, 37), rgb(22, 21, 21)); put('mat', 392, 780, ribs, .82)

def lamp(name, c):
    x0, y0, x1, y1 = [q * 64 for q in CELL[name]]; GL[int(y0):int(np.ceil(y1)), int(x0):int(np.ceil(x1))] = c
lamp('bulb', rgb(255, 206, 142)); lamp('strip', rgb(96, 70, 42))

# ---------------------------------------------------------------- clear glass, V up its height; and marks on the counter. Colour, alpha, glint
C = 512; RGBA = np.zeros((C, C, 4)); GLINT = np.zeros((C, C, 3)); bump = lambda x, w: np.exp(-(x / w) ** 2)
def clear(name, x, y, a, glint):
    h, w = a.shape[:2]; RGBA[y:y + h, x:x + w] = a; GLINT[y:y + h, x:x + w] = glint; CELL['clear_' + name] = [(x + 1) / C, (y + 1) / C, (x + w - 1) / C, (y + h - 1) / C]
h, w = 256, 128; v = 1 - (np.arange(h)[:, None] + .5) / h; u = (np.arange(w)[None] + .5) / w
for i, (name, foot, wall) in enumerate((('outer', .075, .10), ('inner', .0, .04), ('stem', .0, .30))):
    streak = (.85 * bump(u - .26, .022) + .45 * bump(u - .33, .010) + .55 * bump(u - .70, .035)) * np.clip((v - .06) / .1, 0, 1) * np.clip((.97 - v) / .06, 0, 1)
    k = np.clip(.95 * bump(v - 1, .014) + (.75 * bump(v, foot) if foot else 0) + .50 * streak * (name != 'inner') + (.25 if name == 'stem' else 0), 0, 1) * np.ones((h, w))
    col = np.dstack([150 + 90 * k, 146 + 84 * k, 134 + 72 * k]); clear(name, i * 130, 0, np.dstack([col, 255 * (wall + .58 * k)]), k[..., None] * rgb(255, 214, 166) * .55)
n = 128; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; q, t = np.hypot(x, y), np.arctan2(y, x)
gate = np.clip(.5 + .9 * np.sin(t * 1.0 + .7) + .4 * np.sin(3 * t), 0, 1); ring = bump(q - .84, .030) * gate + .5 * bump(q - .77, .015) * np.roll(gate, 40, 1)
clear('ring', 0, 260, np.dstack([np.full((n, n), 26.), np.full((n, n), 14.), np.full((n, n), 8.), 255 * .68 * ring * (.8 + .2 * noise(n, n, 2)[..., 0])]), 0)
w, h = 512, 96; y, x = np.mgrid[0:h, 0:w]; e = y / h                                                     # wear along the front edge: 0 is the edge
band = np.clip(1.15 - e * 1.6 + .20 * noise(h, w, (4, 26))[..., 0], 0, 1) * np.clip((1 - e) / .3, 0, 1); ends = np.clip(np.minimum(x, w - 1 - x) / 40, 0, 1)
clear('wear', 0, 400, np.dstack([np.full((h, w), 214.), np.full((h, w), 164.), np.full((h, w), 112.), 255 * np.clip(.24 * band * ends * (1 + .25 * noise(h, w, (.8, 9))[..., 0]), 0, 1)]), 0)
im = Image.new('L', (256 * 4, 128 * 4), 0); d = ImageDraw.Draw(im)                                        # fine scratches, mostly along the counter
for _ in range(46):
    x0, y0 = rng.uniform(60, 900), rng.uniform(40, 470); L, an = rng.exponential(110) + 20, rng.normal(0, .35); d.line((x0, y0, min(x0 + L * np.cos(an), 1010), y0 + L * np.sin(an)), fill=int(rng.uniform(50, 170)), width=int(rng.integers(1, 4)))
s = np.asarray(im.resize((256, 128), Image.LANCZOS), float); clear('scratch', 132, 260, np.dstack([np.full(s.shape, 206.), np.full(s.shape, 160.), np.full(s.shape, 112.), s * .34]), 0)

px = lambda a: np.clip(a, 0, 255).round().astype('uint8')
Image.fromarray(px(D)).save(T + 'diffuse.jpg', quality=95, subsampling=0)
Image.fromarray(px(np.dstack([np.ones((N, N)), RO, ME]) * 255)).save(T + 'arm.jpg', quality=95, subsampling=0)
Image.fromarray(px(GL)).save(G + 'glow.png'); Image.fromarray(px(RGBA), 'RGBA').save(G + 'clear.png'); Image.fromarray(px(GLINT)).save(G + 'clear_glint.png')
json.dump({k: [round(q, 6) for q in v] for k, v in CELL.items()}, open(T + 'atlas.json', 'w'), indent=1)
for f in (T + 'diffuse.jpg', T + 'arm.jpg', G + 'glow.png', G + 'clear.png', G + 'clear_glint.png'):
    print(f.split('/')[-1], os.path.getsize(f))

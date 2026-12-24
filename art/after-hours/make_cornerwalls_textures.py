"""Draws the texture sheet of scene/modules/corner_walls.py. Runs in Blender's own Python, because it needs only numpy and an image reader:

  Blender -b --factory-startup --python art/after-hours/make_cornerwalls_textures.py

Reads  AH_ASSETS/tex/cornerwalls/cma_164666.jpg (Cleveland Museum of Art 2006.152, CC0), two of Stoley's covers and two of his photos in public/
Writes AH_ASSETS/gen/cornerwalls-r2/props.png, glow.png and atlas.json (cells as x0, y0, x1, y1, rows downwards)

Everything else is drawn here. Marks on papers, spines and dials are strokes and ticks: no words, names, numbers or dates."""
import bpy, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ASSETS
SRC, OUT = ASSETS + '/tex/cornerwalls/', os.environ.get('AH_CORNERWALLS', ASSETS + '/gen/cornerwalls-r2') + '/'
PUBLIC = os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../../public') + '/'
os.makedirs(OUT, exist_ok=True)
SIZE = 1408
rng = np.random.default_rng(4121); CELLS, GLOW = {}, {}
rgb = lambda *c: np.array(c, np.float32) / 255
grey = lambda A: (A @ np.array([.3, .59, .11], np.float32))[..., None]
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (b - a) * (k[..., None] if np.ndim(k) else k)

def load(path):
    i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; w, h = i.size
    q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(h, w, 4)[::-1, :, :3].copy()
def save(name, A):
    h, w, _ = A.shape; i = bpy.data.images.new(name, w, h); i.colorspace_settings.name = 'Non-Color'
    q = np.ones((h, w, 4), np.float32); q[..., :3] = np.clip(A, 0, 1)[::-1]; i.pixels.foreach_set(q.ravel()); i.filepath_raw = OUT + name + '.png'; i.file_format = 'PNG'; i.save()
def noise(h, w, sy, sx=None):
    """Smooth noise about 0, standard deviation 1. sy and sx are its grain in pixels."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; sx = sx or sy
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2)), (h, w)); return ((n - n.mean()) / n.std()).astype(np.float32)
def warp(A, quad, w, h, ss=2):
    """The four corners (top left, top right, bottom right, bottom left) of something photographed, pulled straight to w x h, area averaged."""
    ss = max(ss, int(np.ceil(np.hypot(*np.subtract(quad[1], quad[0])) / w))); u, v = np.meshgrid((np.arange(w * ss) + .5) / (w * ss), (np.arange(h * ss) + .5) / (h * ss)); q = np.array(quad, float)
    p = q[0] * ((1 - u) * (1 - v))[..., None] + q[1] * (u * (1 - v))[..., None] + q[2] * (u * v)[..., None] + q[3] * ((1 - u) * v)[..., None]
    x, y = (np.clip(np.rint(p[..., i]), 0, A.shape[1 - i] - 1).astype(int) for i in (0, 1)); return A[y, x].reshape(h, ss, w, ss, 3).mean((1, 3)).astype(np.float32)
def fit(path, w, h, part=(0, 0, 1, 1)):
    A = load(PUBLIC + path); H, W = A.shape[:2]; x0, y0, x1, y1 = part[0] * W, part[1] * H, part[2] * W, part[3] * H; return warp(A, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w, h)
def put(name, A, glow=None): CELLS[name] = np.clip(A, 0, 1).astype(np.float32); GLOW.update({name: glow} if glow is not None else {})
def flat(h, w, c, *n):
    """An even colour with noise: pairs of (strength, grain) or (strength, grain y, grain x)."""
    A = np.empty((h, w, 3), np.float32); A[:] = c
    for s, *g in n: A *= (1 + s * noise(h, w, *g))[..., None]
    return A
class Pen:
    """Soft-edged shapes on a picture, in its own pixels."""
    def __init__(s, A): s.A = A; s.y, s.x = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(np.float32) + .5
    def ink(s, d, c, k=1): m = np.clip(.5 - d, 0, 1) * k; s.A[:] = mix(s.A, np.asarray(c, np.float32), m)
    def disc(s, cx, cy, r, c, k=1): s.ink(np.hypot(s.x - cx, s.y - cy) - r, c, k)
    def ring(s, cx, cy, r, t, c, k=1): s.ink(np.abs(np.hypot(s.x - cx, s.y - cy) - r) - t / 2, c, k)
    def box(s, x0, y0, x1, y1, c, r=0, k=1): qx, qy = np.abs(s.x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(s.y - (y0 + y1) / 2) - (y1 - y0) / 2 + r; s.ink(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r, c, k)
    def line(s, pts, t, c, k=1):
        d = np.full(s.x.shape, 1e9, np.float32)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]): vx, vy = bx - ax, by - ay; q = np.clip(((s.x - ax) * vx + (s.y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1); d = np.minimum(d, np.hypot(s.x - ax - q * vx, s.y - ay - q * vy))
        s.ink(d - t / 2, c, k)
    def scrawl(s, x0, y, x1, size, c, t=1.1, k=.85):
        """A line of handwriting that says nothing: loops of uneven height, with gaps."""
        x = x0
        while x < x1 - size:
            n = rng.integers(3, 8); w = min(n * size * .55, x1 - x); m = int(n * 3); q = np.linspace(0, 1, m); s.line(list(zip(x + q * w, y + rng.normal(0, .32, m) * size)), t, c, k); x += w + size * .8

# ================================================================== the hanging: silk ikat, bleached by a window for years
T = load(SRC + 'cma_164666.jpg'); k = T.shape[1] / 400                       # corners were read off a picture 400 px wide
W, H = 496, 660; A = warp(T, [(16 * k, 19 * k), (384 * k, 25 * k), (383 * k, 514 * k), (22 * k, 508 * k)], W, H)
g = grey(A); A = g + (A - g) * .80; A = A * .80 + rgb(160, 116, 80) * .18; y, x = np.mgrid[0:H, 0:W] / np.array([H, W]).reshape(2, 1, 1)
A = mix(A, grey(A) * rgb(255, 226, 190) * 1.02 + .02, .26 * step(.35, 1, 1 - y + .20 * noise(H, W, 90))); A *= (1 - .10 * np.clip(np.cos(x * 6.283 * 5.5), 0, 1) ** 8 + .03 * noise(H, W, 1, 30))[..., None]     # folds it was stored in
A[:5] *= .55; A[-5:] *= .55; A[:, :4] *= .6; A[:, -4:] *= .6; put('textile', A)

# ================================================================== real pictures
def print_(path, w, h, part, e): A = flat(h + e * 2, w + e * 2, rgb(214, 204, 184), (.012, 20)); A[e:-e, e:-e] = fit(path, w, h, part) * .92 + .02; return A
def used(A, ring=True):
    """A cover after years in and out of the shelf."""
    h, w = A.shape[:2]; y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); A = A * .90 + .015
    if ring: r = np.hypot(x - w * .5, y - h * .5) / w; A = mix(A, rgb(200, 186, 160), .16 * np.exp(-((r - .455) / .008) ** 2) * (noise(h, w, 12) > -.4))
    return mix(A, rgb(186, 170, 142), np.clip(.5 * np.exp(-e / 1.3) * (.7 + .3 * noise(h, w, 9)), 0, 1))
put('cover_0', used(fit('covers/shake-that-thang.jpg', 232, 232))); put('cover_1', used(fit('covers/here-we-go-again.jpg', 184, 184), False))
put('photo_0', print_('after-hours/posters/pinnacle-2.webp', 150, 100, (0, 0, 1, 1), 6)); put('photo_1', print_('after-hours/posters/london-1.webp', 92, 116, (0, .08, 1, 1), 6))

# ================================================================== records and sleeves
INKS = [rgb(*c) for c in ((148, 62, 40), (196, 138, 58), (58, 92, 90), (42, 46, 58), (206, 190, 156), (92, 60, 44), (120, 128, 98), (158, 98, 72), (28, 26, 25), (178, 166, 140))]
A = np.zeros((150, 512, 3), np.float32); P = Pen(A)
for i in range(64):
    c = INKS[rng.integers(len(INKS))] * rng.uniform(.65, 1.1); A[:, i * 8:i * 8 + 8] = c; A[:, i * 8] *= .5; A[:, i * 8 + 7] *= .62; t = INKS[4] if c.mean() < .45 else INKS[8]; y0 = rng.uniform(12, 40)
    if rng.random() < .8: P.box(i * 8 + 3.1, y0, i * 8 + 4.9, y0 + rng.uniform(20, 66), t, 0, .55)
    if rng.random() < .3: A[116:122, i * 8 + 1:i * 8 + 7] = INKS[rng.integers(5)] * .7
A *= (1 + .10 * noise(150, 512, 24, 2))[..., None]; A[:4] = mix(A[:4], rgb(176, 160, 132), .5); A[-4:] = mix(A[-4:], rgb(176, 160, 132), .5); put('spines', A)
for n, (bg, a, b) in enumerate(((rgb(188, 134, 66), rgb(98, 44, 32), rgb(222, 204, 166)), (rgb(54, 74, 76), rgb(196, 176, 134), rgb(162, 82, 48)))):
    A = flat(152, 152, bg, (.03, 1.2), (.05, 40)); P = Pen(A)
    if n == 0:
        for j in range(5): P.ring(76, 152, 30 + j * 24, 11, a if j % 2 else b)
    else: P.disc(62, 66, 40, a); P.disc(92, 92, 34, b, .9); P.box(18, 128, 134, 131, a)
    put(f'sleeve_{n}', used(A))

# ================================================================== paper on the noticeboard
A = flat(224, 344, rgb(150, 112, 74), (.07, .8), (.05, 1.8), (.035, 50)); A = mix(A, rgb(92, 62, 40), .5 * step(1.5, 2.1, noise(224, 344, 1.1))); A = mix(A, rgb(190, 152, 106), .4 * step(1.6, 2.2, noise(224, 344, 1.0))); put('cork', A)
def sheet(w, h, c): return flat(h, w, rgb(*c), (.012, 1), (.03, 30))
A = sheet(104, 140, (208, 198, 174)); P = Pen(A); PEN = rgb(44, 46, 62)
for i in range(9): P.scrawl(12, 18 + i * 12.5, rng.uniform(56, 94), 4.2, PEN)
put('note', A)
A = sheet(60, 150, (214, 208, 194)); P = Pen(A)
for i in range(11):
    P.scrawl(7, 26 + i * 9, rng.uniform(22, 38), 2.2, rgb(70, 66, 66), .8, .7)
    if i % 4 != 3: P.box(45, 24 + i * 9, 53, 26.5 + i * 9, rgb(70, 66, 66), 0, .7)
P.box(7, 132, 53, 134, rgb(70, 66, 66), 0, .6); put('receipt', A)
A = sheet(156, 208, (212, 200, 170)); P = Pen(A); INK = rgb(36, 32, 30)
for s in range(6):
    y0 = 20 + s * 31
    for l in range(5): P.box(10, y0 + l * 3.6, 146, y0 + l * 3.6 + .8, INK, 0, .6)
    P.line([(15, y0 + 15), (17, y0 - 3), (19, y0 + 4), (13, y0 + 11), (18, y0 + 12)], 1.1, INK, .9); xs = np.sort(rng.uniform(26, 142, 15))
    for a in xs[np.diff(xs, prepend=0) > 5]: q = y0 + rng.integers(0, 9) * 1.8; P.disc(a, q, 1.9, INK, .95); P.line([(a + 1.6, q), (a + 1.6, q - 10)], .8, INK, .9)
    for a in (55, 100, 146): P.box(a, y0, a + .9, y0 + 15, INK, 0, .7)
P.scrawl(70, 116, 130, 4, rgb(150, 50, 40), 1.2); P.ring(92, 150, 13, 1.4, rgb(150, 50, 40), .8); put('score', A)
A = sheet(116, 60, (176, 84, 54)); P = Pen(A); P.box(0, 20, 116, 40, rgb(208, 188, 150), 0, .9); P.line([(88, 0), (88, 60)], 1.2, rgb(110, 50, 34), .7)
for y0 in range(4, 60, 9): P.disc(0, y0, 2.6, rgb(120, 84, 54)); P.disc(116, y0, 2.6, rgb(120, 84, 54))
put('ticket', A)
A = sheet(116, 82, (120, 146, 140)); P = Pen(A); P.box(0, 52, 116, 82, rgb(70, 84, 70)); P.disc(84, 28, 11, rgb(226, 186, 120)); P.line([(0, 54), (26, 34), (44, 48), (70, 26), (116, 56)], 12, rgb(84, 100, 96)); A[:4] = A[-4:] = A[:, :4] = A[:, -4:] = rgb(212, 202, 180); put('postcard', A)

# ================================================================== the electric piano
A = flat(92, 720, rgb(214, 204, 180), (.02, 40)); P = Pen(A); n = 43; kw = 720 / n
for i in range(n + 1): P.box(i * kw - .8, 0, i * kw + .8, 92, rgb(48, 40, 34))
for i in range(n):
    if i % 7 in (0, 1, 3, 4, 5) and i < n - 1: q = (i + 1) * kw; P.box(q - 5, 0, q + 5, 56, rgb(16, 15, 15), 1.5); P.box(q - 3, 2, q + 3, 50, rgb(38, 36, 36), 1.5, .7)
A[-5:] *= .72; put('keys', A)
A = flat(44, 560, rgb(142, 136, 124), (.05, .7, 60), (.03, 30)); P = Pen(A)
for x in (40, 92, 466, 518): P.disc(x, 22, 13, rgb(28, 26, 25)); P.disc(x, 22, 9.5, rgb(158, 150, 134)); P.line([(x, 22), (x + 5, 15)], 2, rgb(30, 28, 27))
P.disc(430, 22, 4, rgb(186, 52, 28))
for x in (40, 92, 466, 518):
    for q in np.linspace(2.4, 7, 9): P.line([(x + 15 * np.cos(q), 22 + 15 * np.sin(q)), (x + 18 * np.cos(q), 22 + 18 * np.sin(q))], 1, rgb(40, 36, 33))
put('rail', A)

# ================================================================== amplifiers and speakers
# A pixel is 5 mm wide on the big cabinet: real pebbles are finer. So the grain is only hinted at. At three times this strength it looked like camouflage
def tolex(w, h, c): A = flat(h, w, c, (.045, 1.0), (.035, 30)); return A
A = tolex(144, 144, rgb(46, 43, 41)); P = Pen(A)
for _ in range(16): a, b = rng.uniform(0, 144, 2); q = rng.uniform(0, 6.3); l = rng.uniform(4, 16); P.line([(a, b), (a + l * np.cos(q), b + l * np.sin(q))], .8, rgb(112, 104, 94), .4)
put('tolex', A); put('tolex_red', flat(96, 96, rgb(112, 42, 33), (.03, .8), (.03, 30)))
A = flat(340, 128, rgb(48, 44, 41), (.13, .9), (.06, 30)); P = Pen(A)                       # the guitar case: pebbled, scuffed where it stands and at the shoulders
for _ in range(46): a, b = rng.uniform(0, 128), rng.choice((rng.uniform(270, 340), rng.uniform(0, 340))); q = rng.normal(.4, .5); l = rng.uniform(3, 14); P.line([(a, b), (a + l * np.cos(q), b + l * np.sin(q))], .9, rgb(120, 110, 98), rng.uniform(.15, .45))
put('case', A)
y = np.linspace(1, 0, 48)[:, None]; x = np.linspace(0, 1, 32)[None]; k = step(.72, .80, y); A = (rgb(34, 28, 24) * (1 - k[..., None]) + rgb(120, 116, 108) * k[..., None]) * (.6 + .9 * np.exp(-((x - .3) / .08) ** 2))[..., None]; put('valve', A, (np.exp(-((y - .28) / .16) ** 2) * np.ones_like(x))[..., None] * rgb(255, 104, 26) * .5)
def grille(w, h, a, b, cones):
    y, x = np.mgrid[0:h, 0:w]; m = ((x + y) // 2 % 4 < 2).astype(np.float32) * .6 + ((x - y) // 2 % 4 < 2) * .4; A = mix(np.broadcast_to(a, (h, w, 3)).copy(), b, m); d = np.ones((h, w), np.float32)
    for cx, cy, r in cones: q = np.hypot(x - cx, y - cy) / r; d *= 1 - .34 * step(1.03, .95, q) + .16 * step(.36, .30, q)
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); return A * (d * (.55 + .45 * step(0, 9, e)) * (1 + .06 * noise(h, w, 30)))[..., None]
put('grille_0', grille(232, 312, rgb(98, 92, 82), rgb(52, 48, 44), [(116, 88, 72), (116, 226, 72)])); put('grille_1', grille(240, 150, rgb(172, 142, 92), rgb(112, 84, 50), [(120, 75, 64)])); put('grille_2', grille(120, 120, rgb(70, 52, 40), rgb(38, 30, 26), [(60, 60, 46)]))
A = flat(40, 240, rgb(36, 34, 33), (.06, 2)); P = Pen(A)
for i in range(7): x = 60 + i * 24; P.disc(x, 20, 8, rgb(190, 178, 150)); P.disc(x, 20, 6, rgb(24, 23, 23)); a = rng.uniform(-2.4, .4); P.line([(x, 20), (x + 6 * np.cos(a), 20 + 6 * np.sin(a))], 1.6, rgb(220, 208, 180))
for x in (16, 32): P.ring(x, 20, 5, 2.5, rgb(160, 152, 138))
P.disc(228, 20, 5, rgb(230, 90, 40)); put('panel', A)
A = flat(120, 344, rgb(168, 160, 146), (.05, .6, 80), (.03, 40)); P = Pen(A); P.box(18, 14, 226, 58, rgb(18, 17, 16), 3); W_ = rgb(212, 170, 92)      # an old tuner, its scale without numbers
for i in range(33): P.box(28 + i * 5.9, 24, 29 + i * 5.9, 32 + 6 * (i % 4 == 0), W_, 0, .9)
P.box(28, 46, 216, 47.4, W_, 0, .8); P.box(150, 18, 152, 54, rgb(210, 60, 34)); P.disc(286, 40, 27, rgb(52, 48, 44)); P.disc(286, 40, 23, rgb(192, 184, 168)); P.line([(286, 40), (300, 26)], 2.4, rgb(50, 46, 42))
for i in range(6): P.disc(34 + i * 38, 92, 9.5, rgb(52, 48, 44)); P.disc(34 + i * 38, 92, 7.5, rgb(186, 178, 162))
G = np.zeros_like(A); Pen(G).box(20, 16, 224, 56, rgb(255, 176, 84), 3); G *= np.clip(grey(A) * 1.6, .16, 1) * .55; put('tuner', A, G)
A = flat(150, 150, rgb(22, 21, 21), (.04, 1)); P = Pen(A)
for r in range(26, 72, 3): P.ring(75, 75, r, 1, rgb(46, 44, 43), .5)
P.disc(75, 75, 24, rgb(170, 92, 46)); P.ring(75, 75, 20, 1, rgb(70, 36, 22), .7); P.disc(75, 75, 2.4, rgb(16, 15, 15)); put('disc', A)

# ================================================================== surfaces
def turned(w, h, c, lo=.35, hi=1.5): x = np.linspace(0, 1, w); k = lo + (hi - lo) * (.55 * np.exp(-((x - .32) / .10) ** 2) + .30 * np.exp(-((x - .74) / .16) ** 2) + .18); return np.clip(flat(h, w, c, (.03, 20, 2)) * k[None, :, None], 0, 1)
put('chrome', turned(64, 32, rgb(176, 170, 160))); put('brass', turned(64, 32, rgb(148, 112, 66), .45, 1.3)); put('steel', turned(64, 32, rgb(84, 80, 76)))
for n, c, s in (('black', (20, 19, 19), .05), ('paper', (206, 196, 172), .02), ('cream', (206, 184, 146), .02), ('soil', (40, 29, 22), .25), ('red', (150, 48, 34), .05), ('teal', (40, 78, 80), .06), ('ochre', (178, 122, 48), .06), ('stem', (74, 84, 44), .10), ('bark', (84, 66, 48), .16), ('white', (222, 212, 190), .02), ('leather', (96, 56, 34), .10)): put(n, flat(32, 32, rgb(*c), (s, 1.4)))
A = flat(128, 128, rgb(150, 112, 72), (.05, 1), (.06, 30)); P = Pen(A); P.box(0, 58, 128, 70, rgb(176, 146, 100), 0, .75); put('carton', A)
A = flat(96, 96, rgb(170, 96, 62), (.05, 2), (.06, 14)); A = mix(A, rgb(196, 160, 130), .32 * step(.7, 2, noise(96, 96, 9))); put('terracotta', A)
y, x = np.mgrid[0:96, 0:192]; b = ((x // 12 + y // 8) % 2).astype(np.float32); A = mix(flat(96, 192, rgb(166, 128, 80), (.10, .8, 5)), rgb(110, 78, 44), b * .55); A *= (.62 + .38 * np.sin((y % 8 + .5) / 8 * np.pi) ** .6)[..., None]; put('basket', A)
for i, c in enumerate(((44, 72, 38), (66, 92, 44))):                          # a rubber plant's leaf, tip to the right
    h, w = 64, 128; y, x = np.mgrid[0:h, 0:w]; v = np.abs(y - h / 2 + .5) / (h / 2); A = flat(h, w, rgb(*c), (.06, 6)); A *= (1 + .10 * np.sin((x - v * 26) * .55) * v + .10 * (1 - v))[..., None]; A = mix(A, rgb(156, 160, 96), np.exp(-(v / .05) ** 2) * .8); A = mix(A, rgb(110, 84, 40), .5 * step(.86, 1, v + .10 * noise(h, w, 9))); put(f'leaf_{i}', A)
# the column lamp's paper: hoops show through as thin shadows, and the bulb sits a little below the middle
h, w = 300, 128; y, x = np.mgrid[0:h, 0:w]; A = flat(h, w, rgb(216, 192, 152), (.03, 3, 9), (.02, 1)); hoop = np.exp(-(((y + 1.6 * np.sin(x * .09)) % 15 - 7.5) / .95) ** 2); A *= (1 - .22 * hoop)[..., None]
f = np.exp(-((y / h - .56) / .34) ** 2) * .86 + .16; G = f[..., None] ** np.array([.55, 1, 1.75], np.float32) * rgb(255, 178, 98) * (1 - .30 * hoop + .07 * noise(h, w, 4, 10))[..., None]; put('lantern', A, G * .72)
v = np.linspace(0, 1, 64)[:, None, None]; put('dome', flat(64, 64, rgb(196, 96, 44), (.02, 9)), np.broadcast_to((.05 + .55 * v ** 2.2) ** np.array([.7, 1, 1.5]) * rgb(255, 128, 50), (64, 64, 3)) * .60)
put('bulb', flat(24, 24, rgb(255, 220, 170)), np.broadcast_to(rgb(255, 190, 110), (24, 24, 3)))

# ================================================================== pack in rows, tallest first, with the edges repeated outwards
B = 3; out = np.zeros((SIZE, SIZE, 3), np.float32) + rgb(60, 48, 38); lit = np.zeros_like(out); at = {}; x = y = row = 0
for n, A in sorted(CELLS.items(), key=lambda q: -q[1].shape[0]):
    h, w = A.shape[:2]
    if x + w + 2 * B > SIZE: x = 0; y += row; row = 0
    if y + h + 2 * B > SIZE: sys.exit(f'{n} does not fit')
    pad = lambda Q: np.pad(Q, ((B, B), (B, B), (0, 0)), 'edge'); out[y:y + h + 2 * B, x:x + w + 2 * B] = pad(A)
    if n in GLOW: lit[y:y + h + 2 * B, x:x + w + 2 * B] = pad(GLOW[n])
    at[n] = [(x + B + .5) / SIZE, (y + B + .5) / SIZE, (x + B + w - .5) / SIZE, (y + B + h - .5) / SIZE]; x += w + 2 * B; row = max(row, h + 2 * B)
save('props', out); save('glow', lit); json.dump(at, open(OUT + 'atlas.json', 'w'), indent=0); print('[cornerwalls]', len(at), 'cells,', y + row, 'of', SIZE, 'rows used')

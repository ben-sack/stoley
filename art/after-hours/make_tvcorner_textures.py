"""Draws the two texture sheets of scene/modules/tv_corner.py. Runs in Blender's own Python, because it needs only numpy and an image reader:

  $B art/after-hours/make_tvcorner_textures.py

Reads  AH_ASSETS/tex/tvcorner/cma_137340.jpg, cma_130363.jpg (Cleveland Museum of Art, CC0) and two of Stoley's real flyers in public/after-hours/posters
Writes AH_ASSETS/gen/tvcorner/rugs.png (with alpha: only the fringes are cut out), props.png, glow.png and atlas.json (cells as x0, y0, x1, y1, rows downwards)

The red carpet is 7.7 m long and the blue one is a fragment without its lower end. Both are cut on a row of motifs and mirrored there, so each
has a whole border round it at the size of a living room rug. Fading and wear are added afterwards, so that the halves differ."""
import bpy, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ASSETS
SRC, OUT = ASSETS + '/tex/tvcorner/', ASSETS + '/gen/tvcorner/'
FLYERS = os.path.normpath(os.path.dirname(os.path.abspath(__file__)) + '/../../public/after-hours/posters') + '/'
rng = np.random.default_rng(2323); CELL = {}
rgb = lambda *c: np.array(c, np.float32) / 255

def load(path):
    i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; w, h = i.size
    q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(h, w, 4)[::-1, :, :3]
def save(name, A):
    h, w, k = A.shape; i = bpy.data.images.new(name, w, h, alpha=k == 4); i.colorspace_settings.name = 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'
    q = np.ones((h, w, 4), np.float32); q[..., :k] = np.clip(A, 0, 1)[::-1]; i.pixels.foreach_set(q.ravel()); i.filepath_raw = OUT + name + '.png'; i.file_format = 'PNG'; i.save()
def noise(h, w, sy, sx=None):
    """Smooth noise about 0, standard deviation 1. sy and sx are its grain in pixels."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; sx = sx or sy
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2)), (h, w)); return ((n - n.mean()) / n.std()).astype(np.float32)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, k: a + (b - a) * (k[..., None] if np.ndim(k) else k)
def warp(A, quad, w, h, ss=2):
    """The four corners (top left, top right, bottom right, bottom left) of a photographed carpet, pulled straight to w x h."""
    u, v = np.meshgrid((np.arange(w * ss) + .5) / (w * ss), (np.arange(h * ss) + .5) / (h * ss)); q = np.array(quad, float)
    p = (q[0] * ((1 - u) * (1 - v))[..., None] + q[1] * (u * (1 - v))[..., None] + q[2] * (u * v)[..., None] + q[3] * ((1 - u) * v)[..., None])
    x, y = np.clip(p[..., 0], 0, A.shape[1] - 1.01), np.clip(p[..., 1], 0, A.shape[0] - 1.01); i, j = x.astype(int), y.astype(int); a, b = (x - i)[..., None], (y - j)[..., None]
    r = (A[j, i] * (1 - a) + A[j, i + 1] * a) * (1 - b) + (A[j + 1, i] * (1 - a) + A[j + 1, i + 1] * a) * b
    return r.reshape(h, ss, w, ss, 3).mean((1, 3)).astype(np.float32)

# ================================================================== the rugs
RW, RED_H, BLUE_H, FR = 832, 528, 552, 34                 # 2.3 mm to a pixel. Every byte here is a byte of the zone's 600 KB
def worn(A, path, amount, warp_colour):
    """Bare warp where people walk, in patches; threads run across the width."""
    h, w = A.shape[:2]; y, x = np.mgrid[0:h, 0:w]; m = noise(h, w, 26) * .6 + noise(h, w, 8) * .35 + noise(h, w, 1.2, 5) * .32
    walked = sum(np.exp(-(((x / w - cx) / rx) ** 2 + ((y / h - cy) / ry) ** 2)) for cx, cy, rx, ry in path)
    k = step(1.45, 2.7, m + 1.35 * walked) * amount; threads = 1 + .10 * np.sin(x * 2.1) * np.sin(y * .9) + .05 * noise(h, w, .7, 3)
    return mix(A, warp_colour * threads[..., None], k)
grey = lambda A: (A @ np.array([.3, .59, .11], np.float32))[..., None]
def rugs():
    P = load(SRC + 'cma_137340.jpg'); s = P.shape[1] / 1415                          # corner points were read off a picture 1415 px wide
    half = warp(P, [(29 * s, 33 * s), (463 * s, 29 * s), (463 * s, 578 * s), (29 * s, 579 * s)], RW // 2, RED_H); red = np.concatenate([half, half[:, ::-1]], 1)
    g = grey(red); red = g + (red - g) * 1.12; red = red * rgb(250, 156, 184)
    red = np.clip(red, 0, 1) * (1 + .055 * noise(RED_H, RW, 90, 14))[..., None]                   # stripes of differently dyed wool
    red = worn(red, [(.30, .55, .16, .22), (.74, .30, .10, .16), (.52, .95, .25, .10)], .62, rgb(158, 122, 92))
    P = load(SRC + 'cma_130363.jpg'); s = P.shape[1] / 1152; q = lambda x, y: ((x - 1424) * s, y * s)
    half = warp(P, [q(1461, 38), q(2537, 26), q(2537, 394), q(1455, 394)], RW, BLUE_H // 2); blue = np.concatenate([half, half[::-1]], 0)
    g = grey(blue); dark = 1 - step(.10, .42, g[..., 0]); blue = g + (blue - g) * .92
    blue = mix(blue, rgb(64, 106, 112) * (.62 + 1.5 * g), dark * .78)                                                                 # the navy ground, bleached by years of sun to a grey blue-green
    blue = blue * .86 + rgb(96, 112, 104) * .10; blue = blue * (1 + .07 * noise(BLUE_H, RW, 14, 120) + .05 * noise(BLUE_H, RW, 60))[..., None]
    blue = worn(blue, [(.62, .52, .20, .16), (.20, .80, .10, .14), (.36, .20, .12, .10)], .66, rgb(164, 148, 120))
    for A in (red, blue):                                                                                             # dirt towards the edges, wool grain
        h = A.shape[0]; y, x = np.mgrid[0:h, 0:RW]; e = np.minimum(np.minimum(x, RW - 1 - x), np.minimum(y, h - 1 - y))
        A *= ((.80 + .20 * step(0, 26, e)))[..., None]
    H = RED_H + BLUE_H + 2 * FR + 12 + 5 * 6; S = np.zeros((H, RW, 4), np.float32); S[..., :3] = rgb(150, 128, 98); S[..., 3] = 1; y0 = 0
    def put(n, A):
        nonlocal y0; h = A.shape[0]; S[y0:y0 + h, :, :A.shape[2]] = A; CELL[n] = [1.5 / RW, (y0 + 1.5) / H, 1 - 1.5 / RW, (y0 + h - 1.5) / H]; y0 += h + 6
    put('red', red); put('blue', blue)
    for n, c in (('red_fringe', rgb(196, 170, 128)), ('blue_fringe', rgb(178, 164, 134))):              # tassels: knotted at the rug, open and uneven at the end
        a = np.zeros((FR, RW), np.float32); sh = np.ones((FR, RW), np.float32); y, x = np.mgrid[0:FR, 0:RW].astype(np.float32); t = y / FR
        for c0 in np.arange(5, RW - 3, 9.2):
            if rng.random() < .05: continue                                                                    # some are gone
            lean, L = rng.normal(0, 5), rng.uniform(.62, 1.0) if rng.random() < .85 else rng.uniform(.2, .5); d = np.abs(x - c0 - lean * t ** 1.6 - rng.normal(0, 1.2) * np.sin(t * 7)); r = 3.9 - .9 * np.exp(-((t - .16) / .07) ** 2) + .4 * t
            k = np.clip(r - d + .5, 0, 1) * (t < L); a = np.maximum(a, k); sh = np.where(k > .4, (.70 + .30 * np.clip(1 - d / r, 0, 1)) * rng.uniform(.82, 1.08) * (1 - .25 * np.exp(-((t - .2) / .06) ** 2)), sh)
        a[:3] = 1; put(n, np.dstack([c * sh[..., None] * (1 + .06 * noise(FR, RW, 3, .8))[..., None], a]))
    put('back', np.dstack([mix(rgb(120, 82, 66), rgb(96, 88, 78), step(-.5, .5, noise(12, RW, 2, 9)))]))
    save('rugs', S); print('rugs', S.shape, y0)

# ================================================================== everything on the brick
N = 1024; D = np.full((N, N, 3), .1, np.float32); G = np.zeros((N, N, 3), np.float32); shelf_y = shelf_x = row_h = 0
def place(name, A, glow=None, pad=3):
    """Next free place, rows from the top. The rim is repeated outwards, so that small mip levels do not mix neighbours."""
    global shelf_x, shelf_y, row_h
    h, w = A.shape[:2]
    if shelf_x + w + 2 * pad > N: shelf_x = 0; shelf_y += row_h; row_h = 0
    x, y = shelf_x, shelf_y; assert y + h + 2 * pad <= N, name
    ext = lambda Q: np.pad(Q, ((pad, pad), (pad, pad), (0, 0)), 'edge'); D[y:y + h + 2 * pad, x:x + w + 2 * pad] = ext(np.clip(A, 0, 1))
    if glow is not None: G[y:y + h + 2 * pad, x:x + w + 2 * pad] = ext(np.clip(glow, 0, 1))
    CELL[name] = [(x + pad + .5) / N, (y + pad + .5) / N, (x + pad + w - .5) / N, (y + pad + h - .5) / N]; shelf_x += w + 2 * pad; row_h = max(row_h, h + 2 * pad)
class Draw:
    """Shapes with soft edges, coordinates in pixels, y downwards."""
    def __init__(s, w, h, c): s.a = np.broadcast_to(np.asarray(c, np.float32), (h, w, 3)).copy(); s.g = np.zeros((h, w, 3), np.float32); s.y, s.x = np.mgrid[0:h, 0:w] + .5
    def on(s, d, c, glow=None, k=1):
        m = np.clip(.5 - d, 0, 1) * k; s.a = mix(s.a, np.asarray(c, np.float32), m)
        if glow is not None: s.g = mix(s.g, np.asarray(glow, np.float32), m)
    def rect(s, x0, y0, x1, y1, c, r=0, **k):
        qx, qy = np.abs(s.x - (x0 + x1) / 2) - (x1 - x0) / 2 + r, np.abs(s.y - (y0 + y1) / 2) - (y1 - y0) / 2 + r
        s.on(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r, c, **k)
    def disc(s, x, y, r, c, **k): s.on(np.hypot(s.x - x, s.y - y) - r, c, **k)
    def ring(s, x, y, r, t, c, **k): s.on(np.abs(np.hypot(s.x - x, s.y - y) - r) - t / 2, c, **k)

def photo(path, w, h):
    P = load(path); H, W = P.shape[:2]; return warp(P, [(0, 0), (W, 0), (W, H), (0, H)], w, h)
def paper(A):
    h, w = A.shape[:2]; f = np.zeros((h, w), np.float32); y, x = np.mgrid[0:h, 0:w]
    for p in (h * .5,): f += .16 * np.exp(-((y - p - 1.2 * noise(h, w, 30, 30)) / 1.3) ** 2) - .10 * np.exp(-((y - p - 4) / 3) ** 2)         # folded once in a pocket
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)); scuff = step(.9, 2.2, .5 * noise(h, w, 2.5) + 2.0 * np.exp(-e / 2.2)) * .6
    return mix(np.clip(A * .90 + .03, 0, 1) * (1 + f)[..., None], rgb(196, 186, 166), scuff)
def wood(w, h, a, b, seed_grain=1.0):
    n = noise(h, w, 1.1 * seed_grain, 70) * .5 + noise(h, w, 5 * seed_grain, 160) * .6; A = mix(rgb(*a), rgb(*b), step(-1.6, 1.6, n)); k = step(2.0, 3.0, np.abs(noise(h, w, .8, 40))) * .45
    return mix(A, A * .35, k)
def metal(w, h, c, soft=.03):
    """Painted-in reflections across the height: there is nothing in this corner for real metal to show."""
    t = (np.arange(h) + .5) / h; near = lambda m, s: np.exp(-((t - m) / s) ** 2); b = .55 + .95 * near(.28, .07) + .35 * near(.45, .12) - .30 * near(.62, .10) + .45 * near(.86, .06)
    return np.broadcast_to((rgb(*c) * b[:, None])[:, None], (h, w, 3)) * (1 + soft * noise(h, w, .8, 12))[..., None]
def plain(name, c, v=.05, size=28, glow=None): place(name, rgb(*c) * (1 + v * noise(size, size, 3))[..., None], None if glow is None else np.broadcast_to(np.array(glow, np.float32), (size, size, 3)))

def boombox():
    W, H = 392, 214; d = Draw(W, H, rgb(150, 150, 146)); d.a *= (1 + .03 * noise(H, W, .7, 30))[..., None]; dark, mid, hi = rgb(24, 24, 26), rgb(64, 64, 66), rgb(206, 204, 198)
    d.rect(5, 46, W - 5, H - 6, rgb(38, 38, 41), 7); d.rect(8, 8, W - 8, 41, rgb(28, 28, 30), 4)
    # tuning scale: marks without any figures
    d.rect(118, 13, 330, 36, rgb(226, 178, 96), 2, glow=(.24, .17, .07))
    for i in range(34): d.rect(124 + i * 6, 17, 125 + i * 6, 23 if i % 4 else 27, rgb(58, 34, 18))
    d.rect(124, 30, 324, 31, rgb(58, 34, 18)); d.rect(252, 14, 254, 35, rgb(200, 30, 18))
    for x in (24, 46, 68, 90): d.rect(x - 7, 15, x + 7, 34, mid, 2); d.rect(x - 1, 14, x + 1, 35, dark); d.rect(x - 5, 17 + (x * 7) % 11, x + 5, 22 + (x * 7) % 11, hi, 1)
    d.disc(350, 24, 11, mid); d.disc(350, 24, 8, rgb(170, 168, 160)); d.rect(349, 15, 351, 23, dark); d.disc(373, 24, 3.4, rgb(230, 44, 24), glow=(.62, .12, .06))
    for cx in (74, W - 74):                                                                                                     # woofers behind perforated metal; the rings are geometry
        d.disc(cx, 128, 64, rgb(16, 16, 17)); d.ring(cx, 128, 61, 4, hi); d.disc(cx, 128, 55, rgb(40, 38, 36)); d.ring(cx, 128, 48, 7, rgb(20, 19, 19)); d.disc(cx, 128, 20, rgb(56, 54, 52)); d.disc(cx - 5, 122, 7, rgb(96, 93, 88), k=.7)
        gx, gy = (d.x % 5) - 2.5, (d.y % 5) - 2.5; hole = np.clip(1.6 - np.hypot(gx, gy) + .5, 0, 1); d.a = mix(d.a, d.a * .45, hole * (np.hypot(d.x - cx, d.y - 128) < 54))
        for sx in (-1, 1):
            for sy in (-1, 1): d.disc(cx + sx * 56, 128 + sy * 62, 2.6, rgb(150, 148, 142))
    d.rect(148, 56, 244, 144, rgb(92, 92, 92), 4); d.rect(152, 60, 240, 140, rgb(14, 14, 16), 3); d.rect(162, 76, 230, 118, rgb(196, 182, 150), 3); d.rect(168, 81, 224, 88, rgb(196, 70, 40)); d.rect(168, 91, 224, 92, rgb(120, 110, 90))
    d.rect(176, 97, 216, 112, rgb(26, 24, 24), 5)
    for x in (184, 208): d.disc(x, 104.5, 5.4, rgb(214, 208, 196)); d.disc(x, 104.5, 2.6, dark)
    d.on(np.abs(d.x + d.y * .7 - 262) - 7, rgb(255, 255, 255), k=.07 * ((d.x > 152) & (d.x < 240) & (d.y > 60) & (d.y < 140)))
    for i in range(6): d.rect(150 + i * 15.6, 154, 163 + i * 15.6, 172, rgb(188, 186, 180) if i != 1 else rgb(178, 44, 30), 1.5); d.rect(150 + i * 15.6, 168, 163 + i * 15.6, 172, rgb(90, 88, 84), 1)
    for i in range(5): d.rect(156 + i * 19, 182, 158 + i * 19, 202, dark); d.rect(152 + i * 19, 186 + (i * 5) % 9, 162 + i * 19, 190 + (i * 5) % 9, hi, 1)
    edge = np.minimum(np.minimum(d.x, W - d.x), np.minimum(d.y, H - d.y)); scuff = step(1.9, 3.0, .6 * noise(H, W, 1.0, 2) + .4 * noise(H, W, 20) + 1.9 * np.exp(-edge / 3)) * .5; place('boombox', mix(d.a, rgb(150, 144, 134), scuff), d.g)
def tapes():
    for i, (body, label, band) in enumerate((((22, 21, 22), (206, 196, 172), (186, 58, 36)), ((26, 24, 24), (196, 190, 176), (40, 92, 120)), ((20, 20, 22), (214, 190, 120), (60, 50, 44)),
                                                                    ((30, 26, 24), (188, 180, 160), (96, 122, 70)), ((22, 22, 24), (204, 200, 190), (130, 60, 110)), ((24, 22, 22), (180, 160, 128), (214, 130, 34)))):
        d = Draw(188, 25, rgb(*body)); d.rect(18, 3, 166, 22, rgb(*label), 1); d.rect(18, 3, 40, 22, rgb(*band), 1); d.rect(46, 18, 160, 19, rgb(*band), k=.7); x = 50           # a hand-drawn line, not writing
        while x < 118 + 6 * i: d.rect(x, 9 + rng.uniform(-1, 1), x + rng.uniform(3, 9), 11.5 + rng.uniform(-1, 1), rgb(38, 40, 62), .8, k=.8); x += rng.uniform(7, 13)
        place(f'tape_{i}', d.a * (1 + .06 * noise(25, 188, 2, 9))[..., None])
    d = Draw(188, 102, rgb(26, 25, 26)); d.rect(52, 14, 136, 76, rgb(190, 182, 160), 2); d.rect(52, 14, 136, 24, rgb(178, 62, 40), 1)
    for x in (28, 160): d.rect(x - 15, 24, x + 15, 66, rgb(52, 48, 46), 3); d.disc(x, 45, 11, rgb(196, 192, 184)); d.disc(x, 45, 5, rgb(30, 30, 30))
    d.rect(2, 90, 186, 92, rgb(12, 12, 12)); place('tape_top', d.a)
def lava():
    w, h = 128, 224; y, x = np.mgrid[0:h, 0:w]; t = y[:, :] / h; base = mix(rgb(150, 26, 40), rgb(250, 124, 30), step(.15, 1, t)); f = np.zeros((h, w), np.float32)
    for cx, cy, rx, ry in ((.22, .90, .5, .13), (.70, .95, .5, .12), (.30, .62, .13, .12), (.36, .76, .06, .09), (.80, .44, .10, .085), (.20, .30, .09, .10), (.62, .17, .12, .06), (.55, .74, .07, .05), (.92, .20, .05, .04), (.88, .70, .08, .07)):
        dx = (x / w - cx + .5) % 1 - .5; f += np.exp(-1.4 * ((dx / rx) ** 2 + ((t - cy) / ry) ** 2))
    b = step(.30, .52, f); core = step(.5, 1.4, f); A = mix(base, mix(np.broadcast_to(rgb(255, 120, 34), (h, w, 3)), rgb(255, 196, 84), core), b)
    glow = A ** 2.2 * (.20 + .52 * b + .22 * core)[..., None] * (.55 + .45 * step(0, .9, t))[..., None]; place('lava', A, glow ** (1 / 2.2))         # images are stored as sRGB
def flat():
    """Flat things for the bare brick beside the shelf. Nothing on them can be read."""
    n = 224; d = Draw(n, n, rgb(24, 22, 21)); c = n / 2; q = np.hypot(d.x - c, d.y - c) / (n / 2); a = np.arctan2(d.y - c, d.x - c); k = np.floor((a / (2 * np.pi) * 20 + .5) % 20).astype(int) % 2
    dark, pale, red, green = rgb(44, 38, 34), rgb(190, 164, 118), rgb(150, 38, 28), rgb(36, 84, 52); A = np.where((k == 0)[..., None], dark, pale); B = np.where((k == 0)[..., None], red, green)
    for r0, r1 in ((.70, .755), (.425, .475)): A = np.where(((q > r0) & (q < r1))[..., None], B, A)
    A = np.where((q < .075)[..., None], green, A); A = np.where((q < .035)[..., None], red, A); A = np.where((q > .755)[..., None], rgb(30, 27, 25), A)
    pricks = step(1.0, 2.3, noise(n, n, .9) + 1.3 * np.exp(-(q / .5) ** 2)) * (q < .76) * .55; A = mix(A, rgb(148, 122, 86), pricks); A = A * (1 + .10 * noise(n, n, 9))[..., None]          # worn through in the middle, where everybody aims
    w = np.zeros((n, n), np.float32); spoke = np.abs(((a / (2 * np.pi) * 20) % 1) - .5) * 2 * np.pi * q * n / 40
    for r0 in (.035, .075, .425, .475, .70, .755): w = np.maximum(w, np.clip(1.1 - np.abs(q - r0) * n / 2, 0, 1))
    w = np.maximum(w, np.clip(1.0 - spoke, 0, 1) * (q > .075) * (q < .775)); place('dartboard', mix(A, rgb(176, 168, 150), w * .75))
    for i, lab in enumerate(((186, 74, 40), (206, 176, 96))):
        n = 150; d = Draw(n, n, rgb(22, 20, 20)); c = n / 2; q = np.hypot(d.x - c, d.y - c); a = np.arctan2(d.y - c, d.x - c); sheen = np.clip(np.cos(2 * (a - .9 - i)), 0, 1) ** 9; d.a *= (1 + .16 * np.sin(q * 2.4) + 3.0 * sheen * (q > 26))[..., None]
        for x in (38, 51, 63): d.ring(c, c, x, 1.6, rgb(12, 11, 11))
        d.disc(c, c, 25, rgb(*lab)); d.ring(c, c, 20, 1.2, rgb(60, 34, 22), k=.6); d.disc(c, c, 2, rgb(20, 18, 17)); place(f'disc_{i}', mix(d.a, rgb(120, 110, 96), step(1.5, 2.8, noise(n, n, .8, 9)) * .35))
    w, h = 236, 100; y, x = np.mgrid[0:h, 0:w]; t = x / w; A = np.broadcast_to(rgb(48, 92, 104), (h, w, 3)).copy()
    for x0, x1, c in ((0, .07, (214, 190, 142)), (.12, .24, (196, 136, 48)), (.24, .34, (150, 52, 36)), (.46, .50, (214, 190, 142))): A = np.where(((t >= x0) & (t < x1))[..., None], rgb(*c), A)
    A = A * (1 + .07 * noise(h, w, 1.1) + .09 * noise(h, w, 14))[..., None]; place('pennant', mix(A, rgb(150, 150, 132), step(1.2, 2.6, noise(h, w, 10)) * .45))

def props():
    place('flyer_a', paper(photo(FLYERS + 'poster-sound.webp', 336, 248))); place('flyer_b', paper(photo(FLYERS + 'poster-twilight.webp', 256, 320))); boombox(); lava()
    w, h = 144, 200; y, x = np.mgrid[0:h, 0:w]; weave = .80 + .20 * np.sin(x * 2.2) * np.sin(y * 2.2); c = rgb(232, 204, 154) * weave[..., None] * (1 + .10 * noise(h, w, 24))[..., None]
    c = c * (1 - .20 * np.exp(-(((x - 72) / 46) ** 2 + ((y - 120) / 46) ** 2) ** 3))[..., None]; place('cloth', mix(c, rgb(110, 84, 56), step(1.7, 3.0, noise(h, w, 14)) * .35))
    a = wood(560, 72, (120, 84, 52), (66, 42, 26), 1.2); y = np.arange(72)[:, None]; e = np.minimum(y, 71 - y); a = mix(a, rgb(156, 124, 88), step(1.1, 2.6, .7 * noise(72, 560, 1.3, 9) + 1.7 * np.exp(-e / 2.5)) * .55)
    for cx, cy, r in ((388, 40, 21), (430, 31, 17)): q = np.hypot(np.arange(560)[None] - cx, y - cy); a = mix(a, a * .55, np.exp(-((q - r) / 1.5) ** 2) * .8)                             # glasses stood here
    place('plank', a); place('case_wood', wood(200, 60, (112, 70, 40), (66, 38, 22)))
    tapes()
    # leaves: a pale vein down the middle, two kinds
    for i, (a, b) in enumerate((((60, 104, 44), (28, 62, 28)), ((104, 132, 56), (52, 88, 36)))):
        n = 56; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; side = np.abs(np.sin((y * 2.2 - np.abs(x) * 1.4) * 5)); A = mix(rgb(*b), rgb(*a), .55 + .45 * side); place(f'leaf_{i}', mix(A, rgb(176, 190, 116), np.exp(-(x / .055) ** 2) * .8) * (1 + .08 * noise(n, n, 6))[..., None])
    n = 96; a = rgb(168, 88, 54) * (1 + .10 * noise(48, n, 5, 12))[..., None]; a = mix(a, rgb(206, 184, 156), step(1.0, 2.2, noise(48, n, 4, 9)) * .55); place('terracotta', a)
    flat()
    # what a mirror ball shows: mostly dark room, some warm lamps, a little of the television. Each facet takes one patch
    A = np.zeros((32, 256, 3), np.float32); L = np.zeros_like(A); C = [(24, 19, 17)] * 3 + [(58, 42, 32)] * 3 + [(98, 68, 46)] * 3 + [(120, 84, 54), (150, 112, 74), (190, 160, 122), (72, 94, 108), (120, 60, 36), (246, 226, 190), (255, 240, 210)]
    for i, c in enumerate(C):
        g = np.linspace(1.25, .7, 16)[:, None, None] * rgb(*c); A[:, i * 16:i * 16 + 16] = np.repeat(g, 2, 0)
        if i > 13: L[:, i * 16:i * 16 + 16] = (.55, .46, .34)
    place('mirror', A, L)
    place('chrome', metal(64, 48, (196, 192, 184))); place('brass', metal(64, 48, (176, 132, 70), .06)); place('steel', metal(64, 48, (72, 68, 64), .08))
    n = 32; place('tape_strip', rgb(196, 176, 128) * (1 + .07 * noise(n, n, 1.5, 9))[..., None])
    plain('black', (24, 23, 24)); plain('cable', (30, 27, 25)); plain('cable_pale', (150, 136, 112)); plain('soil', (34, 24, 18), .3); plain('stem', (74, 92, 44)); plain('case_grey', (112, 112, 110), .04); plain('bulb', (255, 214, 150), 0, 28, (1, .80, .53))
    save('props', D); save('glow', G.reshape(N // 4, 4, N // 4, 4, 3).mean((1, 3))); print('props used to row', shelf_y + row_h)

os.makedirs(OUT, exist_ok=True); rugs(); props()
json.dump({k: [round(q, 6) for q in v] for k, v in CELL.items()}, open(OUT + 'atlas.json', 'w'), indent=1)

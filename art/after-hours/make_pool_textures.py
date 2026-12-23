"""Draws the pool textures from nothing: cloth nap, leather grain, ball atlas, cue. Own work, no source images and no fonts.
   $AH_ASSETS/venv/bin/python make_pool_textures.py [output folder, default $AH_ASSETS/gen]
   pool_cloth.png / pool_cloth_nor.png  512 px, tiles; meant for about 0.12 m
   pool_leather_nor.png                 256 px, tiles; about 0.06 m
   pool_balls.png                       4 x 4 cells, ball n in cell (n % 4, n // 4) from the top left. See ball()
   pool_cue.png                         128 x 2048; around the cue by tip (top) to butt"""
import os, sys, numpy as np
from paths import ASSETS
from PIL import Image, ImageDraw, ImageFilter
O = (sys.argv[1] if len(sys.argv) > 1 else ASSETS + '/gen') + '/'; os.makedirs(O, exist_ok=True)
rng = np.random.default_rng(71)

def save(a, name): Image.fromarray(np.clip(a, 0, 255).round().astype('uint8')).save(O + name)
def blur(h, s):
    """Gaussian blur that wraps, so the result still tiles. s is a number or (rows, columns)."""
    s = (s, s) if np.isscalar(s) else s
    f = [np.exp(-2 * (np.pi * np.fft.fftfreq(n) * q) ** 2) for n, q in zip(h.shape, s)]
    return np.fft.ifft2(np.fft.fft2(h) * f[0][:, None] * f[1][None]).real
def unit(h): return (h - h.mean()) / h.std()
def normal(h, s):
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    n = np.dstack([-gx * s, gy * s, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return (n * .5 + .5) * 255

# ---------------------------------------------------------------- cloth: short fibres laid mostly along the table, over a tight weave
n = 512; k = 2; im = Image.new('F', (n * k, n * k), 0); d = ImageDraw.Draw(im)
for _ in range(26000):
    x, y = rng.uniform(0, n * k, 2); a = np.pi / 2 + rng.normal(0, .42); L = rng.uniform(8, 30) * k / 2; b = rng.normal(0, .02) * L
    p = [(x + np.cos(a) * L * t - np.sin(a) * b * (4 * t * t - 1), y + np.sin(a) * L * t + np.cos(a) * b * (4 * t * t - 1)) for t in (-.5, -.17, .17, .5)]
    v = float(rng.normal(0, 1))
    for ox in (-n * k, 0, n * k):
        for oy in (-n * k, 0, n * k):
            if -40 < x + ox < n * k + 40 and -40 < y + oy < n * k + 40: d.line([(q[0] + ox, q[1] + oy) for q in p], fill=v, width=2)
fib = unit(np.asarray(im).reshape(n, k, n, k).mean((1, 3)))
yy, xx = np.mgrid[0:n, 0:n]
weave = np.sin(xx * 2 * np.pi / 4) * np.sin(yy * 2 * np.pi / 4)
h = fib + .25 * weave + .35 * unit(blur(rng.normal(0, 1, (n, n)), .7))
soft = unit(blur(rng.normal(0, 1, (n, n)), 5))
v = 1 + .078 * unit(h) + .02 * soft
base = np.array([16, 70, 48.])
lint = np.clip(fib - 2.1, 0, 1)[..., None] * np.array([16, 15, 12.])          # a few pale fibre ends
save(base * v[..., None] + lint, 'pool_cloth.png'); save(normal(blur(h, .5), .24), 'pool_cloth_nor.png')

# ---------------------------------------------------------------- leather: rounded cells with creases between them
n = 256; pts = rng.uniform(0, n, (900, 2)); yy, xx = np.mgrid[0:n, 0:n]; f1 = np.full((n, n), 1e9); f2 = f1.copy()
for px, py in pts:
    dx = np.abs(xx - px); dy = np.abs(yy - py); q = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
    f2 = np.where(q < f1, f1, np.minimum(f2, q)); f1 = np.minimum(f1, q)
h = np.clip((f2 - f1) / 3.2, 0, 1) ** .6 + .12 * unit(blur(rng.normal(0, 1, (n, n)), 1))
save(normal(blur(h, .7), .9), 'pool_leather_nor.png')

# ---------------------------------------------------------------- digits: our own, as thick strokes in a 1 x 1.5 box, y down
def arc(cx, cy, rx, ry, a0, a1, m=28): return [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.radians(np.linspace(a0, a1, m))]
DIGITS = {
    '0': [arc(.5, .75, .40, .66, 0, 360, 48)],
    '1': [[(.24, .36), (.56, .10), (.56, 1.40)]],
    '2': [arc(.5, .47, .38, .37, 195, 385) + [(.12, 1.38), (.90, 1.38)]],
    '3': [arc(.48, .43, .35, .33, 200, 450), arc(.48, 1.05, .39, .35, 270, 520)],
    '4': [[(.70, 1.42), (.70, .10), (.08, 1.02), (.96, 1.02)]],
    '5': [[(.84, .12), (.24, .12), (.17, .68)] + arc(.48, .95, .39, .43, 222, 508)],
    '6': [arc(.5, .98, .37, .42, 0, 360, 40), arc(.80, .96, .67, .86, 180, 262)],
    '7': [[(.10, .12), (.90, .12), (.40, 1.40)]],
    '8': [arc(.5, .43, .31, .32, 0, 360, 40), arc(.5, 1.07, .38, .35, 0, 360, 40)],
}
DIGITS['9'] = [[(1 - x, 1.5 - y) for x, y in s] for s in DIGITS['6']]
def number(text, S):
    """The number, white on black, centred in an S x S square that spans the white circle."""
    im = Image.new('L', (S, S), 0); d = ImageDraw.Draw(im); two = len(text) == 2
    hgt = S * (.50 if two else .58); u = hgt / 1.5; wid = u * (.86 if two else 1); gap = u * (.16 if two else 0); w = hgt * .155
    X = S / 2 - (wid * len(text) + gap * (len(text) - 1)) / 2; Y = S / 2 - hgt / 2
    for i, c in enumerate(text):
        for s in DIGITS[c]:
            p = [(X + i * (wid + gap) + x * wid, Y + y * u) for x, y in s]
            d.line(p, fill=255, width=round(w), joint='curve')
            for x, y in (p[0], p[-1]): d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
    if text in ('6', '9'): d.rounded_rectangle((S * .37, Y + hgt + S * .045, S * .63, Y + hgt + S * .10), S * .02, fill=255)
    return np.asarray(im) / 255.

# ---------------------------------------------------------------- balls. A cell holds one hemisphere, seen along the number's axis; both
# halves of a ball use it. The cap out to CAP degrees gets 42% of the radius, so the number has more pixels. pool.py repeats this mapping.
CAP, CAPR, CELL, RAD = 22., .42, 256, 126
COL = ['#f3ecdb', '#ecaf18', '#275eb6', '#d53422', '#6e408f', '#ed6925', '#1c7852', '#8f2424', '#19171a']   # as in pool/driver.ts, cue ball less yellow
rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
WHITE = rgb('#f1e9d6'); INK = np.array([22, 20, 22.]); CIRCLE = 17.5
def ball(i, ss=4):
    S = CELL * ss; y, x = np.mgrid[0:S, 0:S]; x = (x + .5) / ss - CELL / 2; y = (y + .5) / ss - CELL / 2
    q = np.minimum(np.hypot(x, y) / RAD, 1); al = np.arctan2(y, x)
    rho = np.where(q < CAPR, q / CAPR * CAP, CAP + (q - CAPR) / (1 - CAPR) * (90 - CAP))
    a = np.empty((S, S, 3)); a[:] = rgb(COL[i - 8 if i > 8 else i])
    if i > 8: a[np.abs(np.sin(np.radians(rho)) * np.sin(al)) > .53] = WHITE
    if i == 0: a[rho < 3.4] = rgb('#a3281e')                                   # one small dot each side, so spin can be seen
    else:
        a[rho < CIRCLE] = WHITE
        N = 512; m = number(str(i), N); half = CIRCLE / CAP * CAPR * RAD
        u = np.clip(((x / half * .5 + .5) * N).astype(int), 0, N - 1); v = np.clip(((y / half * .5 + .5) * N).astype(int), 0, N - 1)
        m = (m[v, u] * (rho < CIRCLE))[..., None]; a = a * (1 - m) + INK * m
    return a.reshape(CELL, ss, CELL, ss, 3).mean((1, 3))
save(np.vstack([np.hstack([ball(r * 4 + c) for c in range(4)]) for r in range(4)]), 'pool_balls.png')

# ---------------------------------------------------------------- cue. v is metres / 1.47 from the tip; pool.py uses the same positions
W, Hh, L = 128, 2048, 1.47; v = (np.arange(Hh)[:, None] + .5) / Hh * L; u = (np.arange(W)[None] + .5) / W
def grain(s, seed): return unit(blur(np.random.default_rng(seed).normal(0, 1, (Hh, W)), s))
maple = np.array([206, 164, 108.]) * (1 + .045 * grain((60, .8), 1) + .03 * grain((200, 5), 2))[..., None]
dark = np.array([62, 36, 24.]) * (1 + .16 * grain((40, .8), 3) + .08 * grain((120, 4), 4))[..., None]
tri = np.abs((u * 4) % 1 - .5) * 2                                            # four points, 0 at each centre line
edge = .80 + .30 * tri                                                        # where the dark butt starts at this angle
a = np.where((v > edge)[..., None], dark, maple)
a = np.where((np.abs(v - edge) < .010)[..., None], np.array([24, 19, 17.]), a)  # thin black veneer
a = np.where(((v > 1.10) & (v < 1.112))[..., None], np.array([24, 19, 17.]), a)
for z in (1.365, 1.437): a = np.where((np.abs(v - z) < .0022)[..., None], np.array([196, 160, 98.]), a)
a = np.where((v < .0305)[..., None], np.array([228, 220, 200.]), a)            # ferrule
a = np.where((v < .0065)[..., None], np.array([62, 88, 106.]), a)              # chalked leather tip
a = np.where((v > 1.455)[..., None], np.array([17, 16, 16.]), a)               # rubber bumper
save(a, 'pool_cue.png')
print({f: os.path.getsize(O + f) for f in sorted(os.listdir(O))})

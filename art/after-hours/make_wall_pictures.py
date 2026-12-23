#!/usr/bin/env python3
"""The pictures of the lounge's salon wall, for scene/modules/wall_frames.py.

  $AH_ASSETS/venv/bin/python art/after-hours/make_wall_pictures.py [out folder, default AH_ASSETS/tex/wall]

Real pictures: Stoley's press photos and stills from the live clips, both in AH_ASSETS/stoley-media, supplied by Ben with Stoley's permission.
Everything else is made here: abstract prints, wood, record spines, the faces of old equipment. No names, words or numbers on any of it.
Needs ffmpeg for the stills and sips (macOS) for HEIC and RAF files.

Writes atlas.png, atlas_arm.png (roughness in green, metal in blue) and atlas.json for the module, and lib/after-hours/wall/frames.json: the id, middle,
size and tilt of every real picture in runtime axes, for making them clickable later."""
import glob, json, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageOps
from paths import ASSETS

MEDIA = ASSETS + '/stoley-media/'
P = lambda n: ('photo', n)                      # photos/<n>. ...
S = lambda n, t: ('still', n, t)                # clips/<n>. ... at t seconds
F = lambda path: ('file', path)                  # a flyer or cover in stoley-media
A = lambda k: ('art', k)
# id: source, picture size in metres (w, h), where the crop is centred (0..1 from the top left), frame, width of the mat.
# frame None is a loose print, taped or pinned
PIECES = {
    'pinnacle-stage':    (P('1'), (.66, .44), (.5, .5), 'black', 0),
    'sound-portrait':    (P('13'), (.34, .50), (.55, .55), 'black', .055),
    'daytrip-stage':     (P('2'), (.51, .34), (.5, .5), 'oak', .040),
    'boston-stage':      (P('3'), (.48, .32), (.5, .5), 'walnut', 0),
    'exchange-crowd':    (P('11'), (.45, .30), (.5, .5), 'black', 0),
    'cruise-stage':      (P('9'), (.42, .28), (.5, .5), 'brass', 0),
    'pinnacle-hand':     (P('1.2'), (.39, .26), (.55, .5), 'black', .045),
    'sound-crowd':       (P('5'), (.39, .26), (.5, .6), 'walnut', 0),
    'boston-booth':      (P('4'), (.28, .42), (.5, .6), 'black', 0),
    'sound-applause':    (P('12'), (.30, .40), (.5, .5), 'oak', 0),
    'sound-red':         (P('6'), (.27, .18), (.5, .5), 'brass', .030),
    'brooklyn-blue':     (P('7'), (.24, .36), (.5, .5), 'walnut', 0),
    'brooklyn-red':      (P('8'), (.18, .27), (.6, .6), 'black', .028),
    'london-dusk':       (P('10'), (.24, .32), (.5, .5), 'white', 0),
    'daytrip-crowd':     (P('2.1'), (.20, .25), (.5, .6), None, 0),
    'daytrip-decks':     (S(3, 12.75), (.20, .30), (.5, .6), 'white', .022),
    'bridge-crowd':      (S(1, 23.7), (.13, .18), (.5, .42), None, 0),
    'nashville-green':   (S(4, 17.0), (.20, .25), (.5, .7), None, 0),
    'echo-booth':        (S(6, 8.4), (.13, .19), (.5, .5), None, 0),
    'boston-blue':       (S(8, 11.8), (.15, .21), (.5, .55), 'black', 0),
    'venice-booth':      (S(9, 11.2), (.22, .15), (.6, .5), None, 0),
    'venice-crowd':      (S(9, 18.6), (.19, .13), (.5, .5), None, 0),
    'brooklyn-hall':     (S(12, 14.7), (.15, .22), (.5, .6), None, 0),
    'long-beach':        (S(13, 32.9), (.15, .20), (.5, .5), None, 0),
    'exchange-neon':     (S(15, 11.5), (.16, .24), (.5, .35), 'brass', 0),
    'pinnacle-blue':     (S(5, 47.5), (.17, .13), (.5, .35), None, 0),
    'sound-booth':       (S(14, 12.8), (.13, .19), (.5, .45), None, 0),
    'flyer-bridge':      (F('instagram/6th-street-bridge-live.jpg'), (.20, .25), (.5, .5), None, 0),
    'flyer-artique':     (F('instagram/petite-artique-lightning-in-a-bottle.jpg'), (.18, .225), (.5, .5), None, 0),
    'cover-twilight':    (F('presskit/twilight-zone.jpg'), (.30, .30), (.5, .5), None, 0),
    'art-fields':        (A('fields'), (.36, .48), (.5, .5), 'oak', .045),
    'art-tiles':         (A('tiles'), (.28, .28), (.5, .5), 'black', 0),
    'art-bars':          (A('bars'), (.40, .28), (.5, .5), 'white', 0),
    'art-stones':        (A('stones'), (.22, .30), (.5, .5), 'walnut', .030),
    'art-rings':         (A('rings'), (.18, .18), (.5, .5), 'brass', .020),
    'art-waves':         (A('waves'), (.24, .32), (.5, .5), None, 0),
    'sleeve-disc':       (A('sleeve1'), (.315, .315), (.5, .5), None, 0),
    'sleeve-square':     (A('sleeve3'), (.315, .315), (.5, .5), None, 0),
    'art-scribble':      (A('scribble'), (.148, .21), (.5, .5), None, 0),
}
MOULDING = dict(black=.016, oak=.024, walnut=.030, brass=.010, white=.020)
def outer(n): _, (w, h), _, f, m = PIECES[n]; e = 2 * (m + MOULDING[f]) if f else 0; return w + e, h + e

# where they hang: middle along the wall (plan y) and above the floor, tilt in degrees. Big ones went up first and loose prints last, so a print lies
# over whatever comes before it here. Found by trying many hangings (AH_ASSETS/wall/scripts/salon.py); from here on it is just a list
HANG = {
    'pinnacle-stage':    (4.440, 1.460, -2.1),
    'sound-portrait':    (3.835, 1.459, -0.4),
    'art-fields':        (5.058, 1.520, -0.3),
    'daytrip-stage':     (4.254, 0.873, -1.1),
    'sound-applause':    (4.278, 1.934, +0.9),
    'pinnacle-hand':     (4.914, 0.992, -1.5),
    'boston-stage':      (5.064, 2.056, +0.2),
    'art-stones':        (3.892, 2.005, -0.9),
    'daytrip-decks':     (3.425, 1.559, -0.1),
    'london-dusk':       (3.442, 1.133, +2.2),
    'cruise-stage':      (4.953, 2.411, +1.3),
    'exchange-crowd':    (5.427, 0.990, -0.8),
    'art-tiles':         (4.621, 2.061, +0.4),
    'brooklyn-blue':     (3.555, 2.016, +0.6),
    'sound-crowd':       (4.305, 2.405, -4.0),
    'art-bars':          (3.828, 2.418, +0.9),
    'boston-booth':      (5.492, 1.536, +4.6),
    'sound-red':         (3.738, 0.784, -1.6),
    'brooklyn-red':      (5.502, 2.024, +1.8),
    'clock':             (3.389, 0.782, -1.7),
    'boston-blue':       (3.284, 1.914, +0.9),
    'exchange-neon':     (3.269, 2.180, +0.1),
    'cover-twilight':    (3.475, 2.341, +5.3),
    'sleeve-disc':       (5.318, 2.368, -0.7),
    'sleeve-square':     (5.562, 2.344, -1.0),
    'flyer-bridge':      (4.526, 1.792, -0.2),
    'art-waves':         (4.638, 2.348, +3.0),
    'flyer-artique':     (4.672, 1.823, +1.9),
    'nashville-green':   (3.647, 1.025, -1.1),
    'brooklyn-hall':     (5.365, 1.235, -2.2),
    'venice-booth':      (4.151, 1.168, -4.6),
    'daytrip-crowd':     (3.868, 1.043, +0.3),
    'bridge-crowd':      (4.603, 1.150, +3.9),
    'sound-booth':       (4.770, 1.780, +3.5),
    'art-scribble':      (3.736, 0.985, +0.5),
    'venice-crowd':      (5.740, 1.700, -5.0),
    'long-beach':        (5.790, 2.370, +3.5),
    'echo-booth':        (5.790, 1.020, -3.0),
    'art-rings':         (5.860, 1.960, -1.6),
    'pinnacle-blue':     (5.885, 1.455, +4.0),
}
WALL = -3.2                                     # plan x of the plaster

# ------------------------------------------------------------------ sources
TMP = tempfile.mkdtemp(prefix='ah-wall-')
def number(folder, n): return next(f for f in glob.glob(MEDIA + folder + '/*') if os.path.basename(f).startswith((f'{n}. ', f'{n} ')))
def source(s):
    if s[0] == 'art': return swatches()[s[1]][0] if s[1].startswith('sleeve') else art(s[1])
    if s[0] == 'file': return Image.open(MEDIA + s[1]).convert('RGB')
    out = f'{TMP}/{s[0]}{"_".join(map(str, s[1:]))}.png'
    if s[0] == 'still': subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(s[2]), '-i', number('clips', s[1]), '-frames:v', '1', out], check=True)
    else:
        f = number('photos', s[1])
        if not f.lower().endswith(('heic', 'raf')): return ImageOps.exif_transpose(Image.open(f)).convert('RGB')
        subprocess.run(['sips', '-s', 'format', 'png', '-Z', '2400', f, '--out', out], check=True, capture_output=True)
    return ImageOps.exif_transpose(Image.open(out)).convert('RGB')
def picture(n, px_per_m):
    """The crop of one piece at this many pixels to the metre."""
    s, (w, h), at, _, _ = PIECES[n]; return ImageOps.fit(source(s), (round(w * px_per_m), round(h * px_per_m)), Image.LANCZOS, centering=at)

# ------------------------------------------------------------------ our own prints: shapes only, in inks that have faded a little
INK = dict(cream=(226, 212, 184), ochre=(196, 138, 52), rust=(160, 66, 36), teal=(44, 88, 88), night=(30, 32, 40), rose=(190, 120, 100), olive=(98, 98, 56))
def art(k):
    seed = sum(map(ord, k)); r = np.random.default_rng(seed); W, H = dict(fields=(600, 800), tiles=(700, 700), bars=(800, 560), stones=(600, 818), rings=(600, 600), waves=(600, 800), scribble=(564, 800))[k]
    y, x = np.mgrid[0:H, 0:W].astype(float); a = np.empty((H, W, 3)); a[:] = INK['cream']; u, v = x / W, y / H
    wob = sum(np.sin(x / W * f + y / H * g + p) for f, g, p in r.uniform(3, 14, (6, 3))) / 6
    def put(mask, ink, cover=.93):
        m = np.clip(mask, 0, 1)[..., None] * cover * (1 - .04 * np.clip(r.normal(0, 1, (H, W, 1)), 0, 2)); a[:] = a * (1 - m) + np.array(INK[ink]) * m
    soft = lambda d: np.clip(d * W / 1.6 + .5, 0, 1)
    if k == 'fields':                           # two soft blocks of colour, rolled on by hand
        lane = np.convolve(r.normal(0, 1, W + 60), np.ones(38) / 6, 'same')[30:W + 30]; roll = np.repeat(lane[None, :], H, 0) * .10 + .10 * np.sin(y / H * 9 + 3 * wob)      # the lanes of a roller
        for v0, v1, ink in ((.07, .46, 'night'), (.51, .92, 'rust')):
            d = np.minimum(np.minimum(u - .08, .92 - u), np.minimum(v - v0, v1 - v) * H / W) + .022 * wob; put(np.clip(d / .022 + .3, 0, 1) * np.clip(.90 + roll + .16 * wob, .45, 1), ink)
    if k == 'tiles':                            # quarter circles turned at random, printed with a worn block
        n = 6; i, j = np.clip((v * n).astype(int), 0, n - 1), np.clip((u * n).astype(int), 0, n - 1); turn = r.integers(0, 4, (n, n))[i, j]; fu, fv = u * n - j, v * n - i
        q = np.hypot(np.where(turn % 2, 1 - fu, fu), np.where(turn > 1, 1 - fv, fv)); worn = np.clip(1.25 + .9 * wob, 0, 1)
        put(soft((.93 - q) / n) * worn, 'teal'); put(soft((.42 - q) / n) * worn, 'ochre')
    if k == 'bars':
        e = np.cumsum(r.uniform(.03, .11, 14)); names = list(INK)
        for i in range(12): put(soft(np.minimum(np.minimum(u - e[i] / e[-1] * .92 - .02, e[i + 1] / e[-1] * .92 + .008 - u), np.minimum(v - r.uniform(.06, .4), r.uniform(.65, .94) - v) * H / W) + .002 * wob), names[1 + r.integers(6)])
    if k == 'stones':
        for cy, rx, ry, ink in ((.80, .33, .105, 'night'), (.60, .26, .085, 'olive'), (.44, .20, .070, 'rose'), (.30, .13, .055, 'ochre'), (.205, .07, .035, 'rust')): put(soft((1 - np.sqrt(((u - .5 - r.uniform(-.03, .03)) / rx) ** 2 + ((v - cy) / ry) ** 2)) * ry + .004 * wob), ink)
    if k == 'rings':
        d = np.hypot(u - .5, v - .5) + .004 * wob
        for i, q in enumerate(np.linspace(.44, .06, 9)): put(soft(q - d), ('night', 'cream', 'rust', 'cream', 'teal', 'cream', 'ochre', 'cream', 'night')[i])
    if k == 'waves':
        for i in range(15): c = .10 + i * .057; put(soft(.013 + .006 * np.sin(u * 4 + i) - abs(v - c - .030 * np.sin(u * 7 + i * .55) - .015 * np.sin(u * 13 + i))), ('teal', 'night', 'teal', 'rust')[i % 4])
    if k == 'scribble':                         # a set list nobody can read any more: loops, not letters
        a[:] = (214, 206, 186); t = np.linspace(0, 1, 9000)
        for line in range(13):
            if line in (4, 9): continue
            n = r.integers(7, 15); x0, x1, cy = .10, r.uniform(.45, .88), .10 + line * .064; ph, am = r.uniform(0, 7, 3), r.uniform(.6, 1.3, 3)
            xs = x0 + (x1 - x0) * t + .011 * np.sin(t * n * 6.28 + ph[0]) * am[0]; ys = cy - .004 * t + .011 * np.sin(t * n * 6.28 * 1.02 + ph[1]) * am[1] + .006 * np.sin(t * n * 2.6 + ph[2])
            keep = np.sin(t * n * 1.9 + ph[2]) > -.86
            for dx in (0, 1, 2): a[np.clip((ys[keep] * H).astype(int) + dx, 0, H - 1), np.clip((xs[keep] * W).astype(int), 0, W - 1)] = (40, 42, 70)
    grain = r.normal(0, 1, (H, W, 1)) * 1.2 + (wob * 4)[..., None]; edge = np.minimum(np.minimum(u, 1 - u) * W, np.minimum(v, 1 - v) * H); a += grain - 16 * np.exp(-edge / 40)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

# ------------------------------------------------------------------ everything that is not a picture
def swatches():
    """name -> (RGB image, roughness, metal). Sizes in pixels, chosen by how close anybody gets."""
    r = np.random.default_rng(12); out = {}
    def add(n, a, rough=.7, metal=0.): out[n] = (Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), rough, metal)
    def flat(w, h, c, noise=4): return np.array(c, float) + r.normal(0, noise / 2, (h, w, 1))
    def wood(w, h, c, lines=.16):
        """Grain along the height."""
        x = np.arange(w)[None, :] + 1.2 * np.sin(np.arange(h) / h * 5 + 1)[:, None]; g = sum(np.sin(x * f + p) for f, p in ((.55, 1), (1.3, 2), (2.2, .5))) / 3
        return np.array(c, float) * (1 + lines * g + .02 * r.normal(0, 1, (h, w)))[..., None]
    add('black', flat(12, 96, (26, 24, 23), 3), .38); add('white', wood(12, 96, (196, 188, 170), .03), .55); add('brass', flat(8, 64, (150, 114, 62), 7), .36, .9)
    add('oak', wood(20, 192, (146, 104, 62)), .5); add('walnut', wood(24, 192, (74, 45, 29)), .42); add('pine', wood(48, 192, (150, 108, 66), .20), .8)
    add('mat', flat(24, 24, (214, 204, 182), 2), .3); add('tape', flat(16, 48, (190, 170, 122), 5), .6); add('pin', flat(6, 6, (150, 34, 26), 0), .3); add('paper', flat(16, 16, (205, 196, 176), 5), .9)
    add('dark', flat(8, 8, (22, 21, 20), 1), .5); add('steel', flat(8, 8, (40, 38, 36), 1), .42, .3); add('silver', flat(8, 8, (176, 172, 164), 2), .34, .8); add('rubber', flat(8, 8, (18, 18, 18), 1), .8)
    c = flat(96, 96, (146, 108, 70), 5); c[44:52] *= .9; c[40:56, 34:62] = np.array((176, 158, 116)); add('carton', c, .9)
    # record spines: 64 of 8 px, worn pale at both ends
    tone = [(196, 178, 146), (58, 54, 50), (112, 50, 40), (66, 86, 84), (134, 96, 52), (178, 160, 130), (44, 50, 62), (92, 66, 48), (150, 140, 120), (84, 34, 32)]; a = np.empty((96, 512, 3))
    for i in range(64):
        c = np.array(tone[r.integers(len(tone))], float) * r.uniform(.75, 1.15); k = a[:, i * 8:i * 8 + 8]; k[:] = c; k[:, 0] *= .55; k[:, 7] *= .55; wear = np.exp(-np.minimum(np.arange(96), 95 - np.arange(96)) / 3.)[:, None, None]; k[:] = k * (1 - .5 * wear) + 190 * .5 * wear
        if r.random() < .55: y0 = r.integers(8, 40); n = r.integers(12, 40); k[y0:y0 + n:1, 3:5] = np.where(r.random((min(n, 96 - y0), 1, 1)) < .6, 1, .0) * (c.mean() < 110) * 150 + k[y0:y0 + n, 3:5] * .6      # flecks where a title was
    add('spines', a + r.normal(0, 1.5, a.shape[:2] + (1,)), .75)
    a = np.empty((64, 512, 3))                  # cassettes seen from the spine: 32 of 16 px, a paper strip in a clear case
    for i in range(32):
        k = a[:, i * 16:i * 16 + 16]; c = np.array(tone[r.integers(len(tone))], float); k[:] = (54, 52, 50); k[3:61, 3:13] = c * 1.05 if r.random() < .6 else (206, 198, 178); k[r.integers(6, 18):r.integers(22, 34), 4:12] = np.array(tone[r.integers(len(tone))]) * 1.1; k[:, 1] = 96
    add('tapes', a, .3)
    y, x = np.mgrid[0:200, 0:200] / 200.; d = np.hypot(x - .5, y - .5)
    for i, (c0, c1) in enumerate((((178, 128, 66), (52, 44, 40)), ((58, 82, 84), (196, 178, 140)), ((122, 48, 38), (208, 190, 150)), ((186, 176, 152), (60, 60, 66)))):       # blank sleeves with a shape, and the ring the record has rubbed
        a = np.empty((200, 200, 3)); a[:] = c0; m = [abs(x - y) < .10, d < .26, (y * 7 % 1 < .45) & (abs(x - .5) < .32), np.maximum(abs(x - .5), abs(y - .5)) < .2][i]; a[m] = c1
        ring = np.exp(-((d - .455) / .008) ** 2) * (.6 + .4 * np.sin(np.arctan2(y - .5, x - .5) * 3 + i)); a += (ring * 46)[..., None]; e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)); a = a * (1 - .5 * np.exp(-e / .012))[..., None] + 95 * np.exp(-e / .012)[..., None]
        add(f'sleeve{i}', a + r.normal(0, 1.5, (200, 200, 1)), .7)
    # equipment faces, 1000 px to the metre. Scales are plain ticks
    def ticks(a, x0, x1, y0, h, n, c, big=5):
        for i in range(n + 1): q = round(x0 + (x1 - x0) * i / n); a[y0 - (h if i % big == 0 else h // 2):y0, q:q + 1] = c
    a = flat(460, 150, (168, 164, 154), 0) + np.repeat(r.normal(0, 5, (150, 1, 1)), 460, 1); a[18:66, 26:300] = (20, 18, 16); ticks(a, 40, 286, 44, 9, 44, (150, 96, 40)); ticks(a, 40, 286, 58, 7, 32, (120, 78, 34)); a[:3] *= .6; a[-3:] *= .6; add('receiver', a, .36, .7)
    a = flat(420, 410, (52, 50, 48), 2); a[300:] = (134, 130, 122); a[300:302] = (20, 20, 20); a[318:372, 40:112] = a[318:372, 126:198] = (206, 190, 150)
    for x0 in (46, 132): ticks(a, x0, x0 + 60, 338, 8, 12, (40, 34, 30)); [a.__setitem__((slice(370 - k, 371 - k), slice(x0 + 30 - k // 3, x0 + 32 - k // 3)), (120, 30, 20)) for k in range(38)]
    add('deck', a, .4, .3)
    y, x = np.mgrid[0:180, 0:180] / 90. - 1; d = np.hypot(x, y); t = np.arctan2(y, x); a = np.empty((180, 180, 3)); a[:] = (150, 148, 142); a[(d < .80) & (d > .33)] = (62, 40, 30); spoke = (d < .92) & (d > .33) & (np.cos(3 * t) > .55); a[spoke] = (166, 163, 156); a[d < .14] = (30, 30, 30); add('reel', a, .35, .4)
    y, x = np.mgrid[0:160, 0:160] / 80. - 1; d = np.hypot(x, y); a = np.empty((160, 160, 3)); a[:] = (24, 22, 20); a[d < .97] = (34, 32, 30); a[(d < .80)] = (54, 47, 40); a *= (1 - .25 * np.clip(d, 0, 1) + .06 * np.sin(d * 60) * (d < .8))[..., None]; a[d < .28] = (66, 58, 50); add('cone', a, .8)
    y, x = np.mgrid[0:260, 0:260] / 130. - 1; d = np.hypot(x, y); t = np.arctan2(x, -y); a = np.empty((260, 260, 3)); a[:] = (206, 194, 164); a -= (18 * d ** 3)[..., None]      # a clock that stopped at ten to two. Ticks, no numbers
    for i in range(60): m = (abs(np.sin(t - i * math.pi / 30)) * d < (.018 if i % 5 == 0 else .007)) & (np.cos(t - i * math.pi / 30) > 0) & (d > (.76 if i % 5 == 0 else .84)) & (d < .90); a[m] = (38, 32, 28)
    for ang, l, w in ((55, .50, .030), (300, .74, .020)): q = math.radians(ang); m = (abs(x * math.cos(q) + y * math.sin(q)) < w) & ((x * math.sin(q) - y * math.cos(q)) > -.12) & ((x * math.sin(q) - y * math.cos(q)) < l); a[m] = (30, 26, 24)
    a[d < .05] = (30, 26, 24); add('clock', a, .3)
    return out

def aged(im, n, loose):
    """Years on a wall: blacks lift, whites yellow. Most loose prints have a white border and a soft crease."""
    r = np.random.default_rng(sum(map(ord, n))); a = np.asarray(im, float); fade = .06 if loose else .03; a = 255 * fade * np.array((1.1, .95, .75)) + a * (1 - fade) * np.array((1.0, .985, .95)); H, W = a.shape[:2]
    if loose and PIECES[n][0][0] in ('photo', 'still'):
        b = round(.006 * W / PIECES[n][1][0]); m = np.ones((H, W), bool); m[b:-b, b:-b] = False; a[m] = (214, 206, 188); x, y = np.meshgrid(np.arange(W), np.arange(H)); c = r.uniform(.15, .85) * W; k = r.uniform(-.3, .3)
        if r.random() < .5: a += 34 * np.exp(-((x - c - k * y) / 1.1) ** 2)[..., None] * np.clip(np.sin(y / H * 5 + c), 0, 1)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def pack(items, W):
    """Rows of falling height, turned to lie flat. Gives x, y, turned and the height that is needed. 6 px between neighbours, for the mipmaps."""
    G = 6; flat = {n: (max(i.size), min(i.size), i.size[1] > i.size[0]) for n, i in items.items()}; at = {}; x = y = G; row = 0; free = []
    for n in sorted(flat, key=lambda n: (-flat[n][1], -flat[n][0])):
        w, h, t = flat[n]; spot = next((f for f in free if f[2] >= w + G and f[3] >= h + G), None)
        if spot: free.remove(spot); at[n] = (spot[0], spot[1], t); free += [(spot[0] + w + G, spot[1], spot[2] - w - G, spot[3]), (spot[0], spot[1] + h + G, w + G, spot[3] - h - G)]; continue
        if x + w + G > W: free.append((x, y, W - x, row)); x, y, row = G, y + row, 0
        at[n] = (x, y, t); row = max(row, h + G); free.append((x, y + h + G, w, row - h - G)); x += w + G
    return at, y + row

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else ASSETS + '/tex/wall'; os.makedirs(out, exist_ok=True); W = 2048
    density = lambda n: PHOTO if PIECES[n][0][0] != 'art' else PRINT
    items = {n: (aged(picture(n, density(n)), n, not PIECES[n][3]), .22 if PIECES[n][3] else .55, 0.) for n in PIECES}; items.update(swatches()); at, need = pack({n: i[0] for n, i in items.items()}, W); H = -(-need // 64) * 64
    col = Image.new('RGB', (W, H), (70, 58, 46)); arm = np.zeros((H, W, 3), np.uint8); arm[..., 0] = 255; arm[..., 1] = 150; uv = {}
    for n, (im, ro, me) in items.items():
        x, y, t = at[n]; im = im.transpose(Image.ROTATE_270) if t else im; w, h = im.size
        for g in (3, 2, 1): col.paste(im.resize((w + 2 * g, h + 2 * g)), (x - g, y - g))          # a border of its own colour, so nothing bleeds in from next door
        col.paste(im, (x, y)); arm[y - 3:y + h + 3, x - 3:x + w + 3, 1:] = round(ro * 255), round(me * 255); uv[n] = dict(uv=[x / W, 1 - (y + h) / H, (x + w) / W, 1 - y / H], turned=t)
    for n in PIECES: _, size, _, frame, m = PIECES[n]; uv[n].update(size=size, frame=frame, mat=m, real=PIECES[n][0][0] != 'art')
    if os.path.exists(out + '/atlas.json') and len(sys.argv) < 2: sys.exit(out + ' exists: shared files are never changed. Give a new folder, and name it in wall_frames.py')
    col.save(out + '/atlas.png'); Image.fromarray(arm).resize((W // 4, H // 4), Image.BOX).save(out + '/atlas_arm.png'); json.dump(dict(pictures=uv, hang=HANG, moulding=MOULDING, wall=WALL), open(out + '/atlas.json', 'w'), indent=0)
    lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lib/after-hours/wall'); os.makedirs(lib, exist_ok=True)
    real = [dict(id='wall-' + n, centre=[round(WALL + .02, 3), HANG[n][1], round(-HANG[n][0], 3)], size=[round(v, 3) for v in outer(n)], normal=[1, 0, 0], tilt=HANG[n][2]) for n in PIECES if PIECES[n][0][0] != 'art']
    open(lib + '/frames.json', 'w').write('[\n' + ',\n'.join('  ' + json.dumps(f) for f in real) + '\n]\n'); print('atlas', W, H, 'used %.0f%%' % (100 * sum(i[0].size[0] * i[0].size[1] for i in items.values()) / W / H), 'real pictures', len(real))
PHOTO, PRINT = 970, 480                        # pixels to the metre
if __name__ == '__main__': main()

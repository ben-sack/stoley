"""The nine posters of the pool room and the atlas that scene/modules/posters.py maps them from.

  $AH_ASSETS/venv/bin/python make_posters.py [--masks] [--sheets <folder>] [--only name,name]

Writes AH_ASSETS/tex/posters/atlas.png and atlas.json (sizes in metres, UV rectangles). --sheets also saves every poster as an image.
--masks first cuts the figures out of the press photos with macOS Vision and stores them in AH_ASSETS/posters-src; needed once, on a Mac.

Real flyers from Stoley's own page, not altered:   twilight, bridge, artique
Designed here from the press photos and real logo: pinnacle, sound, brooklyn, london. The words are only those of the photo and clip file
                                                   names and the press kit: no dates, no other artists
Scenery, free to use (see docs/after-hours/asset-manifest.csv): milton (CC0), street (public domain)"""
import os, sys, json, random, subprocess, tempfile, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from paths import ASSETS

HERE = os.path.dirname(os.path.abspath(__file__))
MEDIA, OUT = ASSETS + '/stoley-media/', ASSETS + '/tex/posters/'
SRC = ASSETS + '/posters-src/'                # not under tex/, which is copied to Studio: it holds cut-outs of the press photos
LOGO = os.path.normpath(HERE + '/../../public/logo.png')
PPM = 2400                                   # pixels per metre while drawing; the atlas is smaller
ATLAS = (2048, 1024)
SIZE = {                                     # printed size in metres. The module adds frames and mats
    'twilight': (.56, .7015), 'bridge': (.60, .75), 'artique': (.50, .6255),
    'pinnacle': (.56, .75), 'sound': (.88, .65), 'brooklyn': (.38, .80), 'london': (.60, .90),
    'milton': (.40, .5277), 'street': (.40, .2963),
}
PATCH = {'tape': (.030, .090), 'mat': (.02, .02), 'black': (.02, .06), 'oak': (.02, .06), 'pin': (.012, .012), 'back': (.02, .02)}

# ------------------------------------------------------------------ cut-outs
SWIFT = '''import Vision; import CoreImage; import Foundation
let a = CommandLine.arguments, ci = CIImage(contentsOf: URL(fileURLWithPath: a[1]), options: [.applyOrientationProperty: true])!
let s = 2000 / max(ci.extent.width, ci.extent.height), im = ci.transformed(by: .init(scaleX: s, y: s)), c = CIContext()
let h = VNImageRequestHandler(ciImage: im), r = VNGenerateForegroundInstanceMaskRequest(); try h.perform([r])
let m = CIImage(cvPixelBuffer: try r.results!.first!.generateScaledMaskForImage(forInstances: r.results!.first!.allInstances, from: h))
try c.writePNGRepresentation(of: im, to: URL(fileURLWithPath: a[2] + ".png"), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
try c.writePNGRepresentation(of: m, to: URL(fileURLWithPath: a[2] + "-mask.png"), format: .L8, colorSpace: CGColorSpace(name: CGColorSpace.linearGray)!)
'''
PHOTO = {'pinnacle': '1.2. The Pinnacle - Nashville, TN.jpg', 'sound': '13. Sound Nightclub - with Deeper Purpose.jpg',
         'brooklyn': '7. Teksupport - FISHER Tour.jpeg', 'london': '10. Gunnersbury Park - FISHER Tour.jpeg'}

def masks():
    with tempfile.TemporaryDirectory() as t:
        open(t + '/m.swift', 'w').write(SWIFT); subprocess.run(['swiftc', '-O', t + '/m.swift', '-o', t + '/m'], check=True)
        for k, f in PHOTO.items(): subprocess.run([t + '/m', MEDIA + 'photos/' + f, SRC + 'cut-' + k], check=True)

# ------------------------------------------------------------------ drawing helpers. Pictures are float RGB arrays, 0..1
F = '/System/Library/Fonts/'; FS = F + 'Supplemental/'
FONT = {'futura': (FS + 'Futura.ttc', 'Condensed ExtraBold'), 'din': (FS + 'DIN Condensed Bold.ttf', None), 'avenir': (F + 'Avenir Next Condensed.ttc', 'Heavy'),
        'clarendon': (FS + 'SuperClarendon.ttc', 'Black'), 'helvetica': (F + 'HelveticaNeue.ttc', 'Bold')}
def font(name, px):
    path, style = FONT[name]
    for i in range(24):
        f = ImageFont.truetype(path, px, index=i)
        if style is None or f.getname()[1] == style: return f
    raise SystemExit(f'{name}: no style {style}')

def lettering(txt, name, width, track=0.0):
    """Coverage of one line of capitals, trimmed to its ink and scaled to exactly `width` pixels. track is letterspacing in ems."""
    f = font(name, 400); x = 0; im = Image.new('L', (400 * len(txt) + 800, 800))
    d = ImageDraw.Draw(im)
    for ch in txt: d.text((200 + x, 100), ch, 255, f); x += f.getlength(ch) + track * 400
    im = im.crop(im.getbbox()); return im.resize((int(width), max(1, round(im.height * width / im.width))), Image.LANCZOS)

def logo(width, turn=0):
    im = Image.open(LOGO).getchannel('A'); im = im.crop(im.getbbox())
    if turn: im = im.rotate(turn, Image.BICUBIC, expand=True); im = im.crop(im.getbbox())
    return im.resize((int(width), round(im.height * width / im.width)), Image.LANCZOS)

def rgb(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
def paper(name, colour):
    w, h = (round(s * PPM) for s in SIZE[name]); return np.broadcast_to(rgb(colour), (h, w, 3)).copy()
def full(p, mask, x, y):
    """Place a coverage image on a sheet the size of p."""
    s = Image.new('L', (p.shape[1], p.shape[0])); s.paste(mask, (round(x), round(y))); return np.asarray(s, np.float32) / 255
def ink(p, cover, colour, over=False):
    """Print one colour. over: translucent ink that multiplies with what is under it, like an overprint."""
    c = rgb(colour); c = p * c if over else c; p += (c - p) * cover[..., None]
def art(name, box, size, soft=0):
    """Greyscale and mask of a cut-out: `box` of the 2000 px photo, scaled to `size`."""
    g = Image.open(SRC + f'cut-{name}.png').convert('RGB').crop(box).resize(size, Image.LANCZOS)
    m = Image.open(SRC + f'cut-{name}-mask.png').convert('L').crop(box).resize(size, Image.LANCZOS)
    if soft: m = m.filter(ImageFilter.GaussianBlur(soft)).point(lambda v: max(0, min(255, (v - 128) * 4 + 128)))
    return np.asarray(g, np.float32) / 255, m
def contour(m, px):
    """The line just inside a cut-out's edge, so light skin does not dissolve into the paper."""
    a = np.asarray(m, np.float32) / 255; b = np.asarray(m.filter(ImageFilter.GaussianBlur(px)), np.float32) / 255
    return a * np.clip((.90 - b) * 4, 0, 1)
def curve(g, lo, hi, gamma=1.0): return np.clip((g - lo) / (hi - lo), 0, 1) ** gamma
def halftone(g, cell, angle):
    """Ink coverage for a grey picture: round dots that join into the shadows."""
    h, w = g.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); a = np.radians(angle); k = 2 * np.pi / cell
    u, v = (x * np.cos(a) + y * np.sin(a)) * k, (-x * np.sin(a) + y * np.cos(a)) * k
    s = .5 + .25 * (np.cos(u) + np.cos(v))                                   # 0..1 threshold screen
    return np.clip((s - g) * cell / 2.6 + .5, 0, 1)
def noise(rng, h, w, cell, octaves=1):
    t = np.zeros((h, w), np.float32); amp = 1.0
    for _ in range(octaves):
        n = rng.random((max(2, int(h / cell) + 2), max(2, int(w / cell) + 2))).astype(np.float32)
        t += amp * (np.asarray(Image.fromarray(n).resize((w, h), Image.BICUBIC)) - .5); amp *= .5; cell = max(2, cell / 2)
    return t

def wear(p, seed, stock, folds=(), edge=.012, fade=.0, wrinkles=0, dry=.035):
    """Age of a sheet we printed ourselves: uneven ink, rubbed edges and folds showing the paper, and the creases of a pasted sheet."""
    rng = np.random.default_rng(seed); h, w, _ = p.shape; c = rgb(stock); y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = noise(rng, h, w, 5, 2); blot = noise(rng, h, w, 420, 3)
    d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) / PPM + noise(rng, h, w, 90, 4) * edge * .9
    rub = np.clip(1.25 - 2.2 * d / edge, 0, 1) * np.clip(.8 + 1.5 * grain, 0, 1)
    for axis, at in folds:                                                   # a fold loses ink along a broken line and tips the light either side
        q = (x / w if axis == 'x' else y / h) - at; q = q * (w if axis == 'x' else h) / PPM
        rub = np.maximum(rub, np.exp(-(q / .0012) ** 2) * np.clip(.62 + 2.2 * noise(rng, h, w, 24, 2), 0, 1))
        p *= (1 + .05 * np.sign(q) * np.exp(-np.abs(q) / .035))[..., None]
    p += (c - p) * np.clip(rub, 0, .9)[..., None]
    p += (c * .93 - p) * np.clip(dry * (1 + 5 * grain) + fade, 0, 1)[..., None]
    for _ in range(int(wrinkles)):                                           # creases left by the pasting brush: short, nearly upright, tapering out
        cx, cy, slope, ln = rng.uniform(.05, .95) * w, rng.uniform(.1, .9) * h, rng.uniform(-.22, .22), rng.uniform(.10, .28) * PPM * .6
        q = (x - cx - slope * (y - cy) - 14 * np.sin((y - cy) / ln * 2 + cx)) / PPM * 1000; along = np.clip(1 - ((y - cy) / ln) ** 2, 0, 1)
        p *= (1 + .16 * along * q * np.exp(-(q / 2.2) ** 2))[..., None]; p += (c - p) * (.35 * along * np.exp(-(q / .5) ** 2))[..., None]
    p *= (1 + .10 * blot - .03)[..., None]
    return np.clip(p, 0, 1, out=p)

# ------------------------------------------------------------------ Stoley's own flyers, untouched
def twilight(): return Image.open(MEDIA + 'instagram/twilight-zone-out-now.jpg').convert('RGB').crop((4, 246, 926, 1401))
def bridge(): return Image.open(MEDIA + 'instagram/6th-street-bridge-live.jpg').convert('RGB')
def artique(): return Image.open(MEDIA + 'instagram/petite-artique-lightning-in-a-bottle.jpg').convert('RGB')

# ------------------------------------------------------------------ our gig posters
def pinnacle():
    """Two inks on marigold stock: a red sun and one coarse black halftone. Once folded in four."""
    p = paper('pinnacle', '#e3a236'); H, W, _ = p.shape; K = '#17120e'
    y, x = np.mgrid[0:H, 0:W]; ink(p, np.clip((.455 * W - np.hypot(x - .565 * W, y - .445 * H)) / 2, 0, 1).astype(np.float32), '#c23a22')
    t = lettering('THE PINNACLE', 'futura', W - 120); ink(p, full(p, t, 60, 62), K)
    s = 1.98; box = (995, 375, 1565, 1145); size = (round(570 * s), round(770 * s))
    g, m = art('pinnacle', box, size, 5); g = curve(g.mean(2), .02, .80, .72); x0, y0 = W - size[0] - 34, 62 + t.height + 40
    dots = np.maximum(halftone(g, 17, 45) * np.asarray(m, np.float32) / 255, contour(m, 4))
    ink(p, full(p, Image.fromarray((np.asarray(m, np.float32) * .999).astype('uint8')), x0, y0), '#e3a236')      # the figure is knocked out of the sun
    ink(p, full(p, Image.fromarray((dots * 255).astype('uint8')), x0, y0), K)
    foot = 168; band = np.zeros((H, W), np.float32); band[H - foot:] = 1; ink(p, band, K)
    n = lettering('NASHVILLE', 'futura', W * .60, .16); ink(p, full(p, n, (W - n.width) / 2, H - foot / 2 - n.height / 2), '#e3a236')
    l = logo(W - 90); ink(p, full(p, l, 45, H - foot - l.height - 34), '#f4e6c8')
    return wear(p, 1, '#ecc27a', folds=(('x', .5), ('y', .5)), edge=.010)

def sound():
    """Big landscape sheet, two overprinted inks on cream: blue halftone, red logo over the white shirt. Pasted to the wall."""
    p = paper('sound', '#eadfc4'); H, W, _ = p.shape; B, R = '#1d3f86', '#d8402c'
    s = 1.36; box = (165, 840, 1175, 1975); size = (round(1010 * s), round(1135 * s))
    g, m = art('sound', box, size, 3); g = g @ np.array([.5, .45, .05], np.float32)
    local = np.asarray(Image.fromarray(g).resize((size[0] // 40, size[1] // 40), Image.BOX).resize(size, Image.BICUBIC))
    g = curve(g + .75 * (g - local), .04, .74, .78)                          # local contrast keeps the laugh readable in two inks
    dots = np.maximum(halftone(g, 12, 22) * np.asarray(m, np.float32) / 255, contour(m, 5))
    ink(p, full(p, Image.fromarray((dots * 255).astype('uint8')), W - size[0] - 36, H - size[1] + 20), B)
    x = 78; y = 74
    for txt, w in (('SOUND', 1010), ('NIGHTCLUB', 1010)):
        t = lettering(txt, 'avenir', w); ink(p, full(p, t, x, y), B); y += t.height + 34
    t = lettering('LOS ANGELES', 'avenir', 620, .10); ink(p, full(p, t, x + 2, y + 8), R)
    l = logo(W - 130); ink(p, full(p, l, 65, H - l.height - 48), R, over=True)
    return wear(p, 2, '#efe6d0', edge=.008, wrinkles=9, dry=.04)

def brooklyn():
    """Tall narrow bill in flat cut-paper shapes, three inks: rays from the raised hand and the red rim light of the photograph."""
    p = paper('brooklyn', '#15535a'); H, W, _ = p.shape; N, C, L = '#0e1420', '#e2593c', '#f0e2c2'
    s = .93; box = (280, 680, 1210, 2000); size = (round(930 * s), round(1320 * s)); x0, y0 = (W - size[0]) / 2 + 14, H - size[1]
    hand = x0 + (1075 - 280) * s, y0 + (760 - 680) * s
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); a = np.arctan2(y - hand[1], x - hand[0]) * 13 / np.pi
    d = np.hypot(x - hand[0], y - hand[1]); ink(p, np.clip((np.sin(a * np.pi)) * d / 26 + .5, 0, 1), '#2f8a86')
    ink(p, np.clip((165 - d) / 2 + .5, 0, 1), C)
    g, m = art('brooklyn', box, size, 5); red = np.asarray(Image.fromarray((g[..., 0] * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    blue = np.asarray(Image.fromarray((g[..., 2] * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    M = np.asarray(m, np.float32) / 255; ink(p, full(p, m, x0, y0), N)
    rim = np.clip((red - blue * .55 - .27) * 26 + .5, 0, 1) * M; ink(p, full(p, Image.fromarray((rim * 255).astype('uint8')), x0, y0), C)
    l = logo(W - 84); ink(p, full(p, l, 42, 58), L)
    foot = np.zeros((H, W), np.float32); foot[H - 318:] = 1; ink(p, foot, N); y = H - 292
    for txt, col in (('BROOKLYN', L), ('STORE HOUSE', L), ('NEW YORK', C)):
        t = lettering(txt, 'clarendon', W - 100); t = t.resize((t.width, 78), Image.LANCZOS); ink(p, full(p, t, 50, y), col); y += 92
    return wear(p, 3, '#d9cdb0', folds=(('y', .335), ('y', .665)), edge=.009)

def london():
    """Full-bleed photograph with the lettering standing behind the trees."""
    H, W = round(.90 * PPM), round(.60 * PPM); im = Image.open(SRC + 'cut-london.png').convert('RGB').crop((167, 0, 1500, 2000)).resize((W, H), Image.LANCZOS)
    p = np.asarray(im, np.float32) / 255; p = np.clip(p * 1.10, 0, 1) ** .86
    # sky: smooth in every row, and nothing but sky above it
    b = np.asarray(im.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255; row = np.median(b[:, :W // 3], axis=1, keepdims=True)
    row[int(.36 * H):] = row[int(.36 * H)]; sky = np.minimum.accumulate((np.abs(b - row).max(2) < .16).astype(np.float32), axis=0)
    sky = np.asarray(Image.fromarray((sky * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    t = lettering('LONDON', 'avenir', W - 110); t = t.resize((t.width, round(t.height * 1.12)), Image.LANCZOS)
    ink(p, full(p, t, 55, .432 * H - t.height) * sky, '#d9452a')
    l = logo(W * .80); ink(p, full(p, l, (W - l.width) / 2, 70), '#ffffff')
    g = lettering('GUNNERSBURY PARK', 'avenir', W - 110, .04); ink(p, full(p, g, 55, H - g.height - 62), '#fbe9cd')
    return wear(p, 4, '#d8d0c4', edge=.004, dry=.0)

# ------------------------------------------------------------------ scenery
def milton(): return Image.open(SRC + 'may-milton-cma-1952.10.jpg').convert('RGB')
def street(): return Image.open(SRC + '52nd-street-4977075418.jpg').convert('RGB')

def patches():
    r = np.random.default_rng(9); o = {}
    def flat(k, c, n, stretch=(1, 1)):
        w, h = (round(s * PPM) for s in PATCH[k]); t = noise(r, max(4, h // stretch[1]), max(4, w // stretch[0]), 3, 2)
        t = np.asarray(Image.fromarray(t).resize((w, h), Image.BICUBIC)); return np.clip(rgb(c) * (1 + n * t[..., None]), 0, 1)
    o['tape'] = flat('tape', '#c9b184', .5, (1, 6)); o['mat'] = flat('mat', '#d9cfb8', .06); o['black'] = flat('black', '#1a1613', .5, (1, 8))
    o['oak'] = flat('oak', '#6b4426', .8, (1, 10)); o['pin'] = flat('pin', '#b98a3e', .1); o['back'] = flat('back', '#b9ab90', .1)
    return o

# ------------------------------------------------------------------ atlas
def pack(items, W, H, tries=4000):
    """Largest common scale at which every (w, h) in metres fits. Best short side fit, several random orders, quarter turns allowed."""
    rnd = random.Random(5); best = (0, None); pad = 6
    def fit(order, k):
        free = [(0, 0, W, H)]; put = {}
        for n in order:
            w0, h0 = (round(s * k) + pad for s in items[n]); c = None
            for fx, fy, fw, fh in free:
                for w, h, t in ((w0, h0, 0), (h0, w0, 1)):
                    if w <= fw and h <= fh and (c is None or min(fw - w, fh - h) < c[0]): c = (min(fw - w, fh - h), fx, fy, w, h, t)
            if c is None: return None
            _, x, y, w, h, t = c; put[n] = (x, y, w - pad, h - pad, t); new = []
            for fx, fy, fw, fh in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: new.append((fx, fy, fw, fh)); continue
                if x > fx: new.append((fx, fy, x - fx, fh))
                if x + w < fx + fw: new.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy: new.append((fx, fy, fw, y - fy))
                if y + h < fy + fh: new.append((fx, y + h, fw, fy + fh - y - h))
            free = [a for i, a in enumerate(new) if not any(j != i and a[0] >= b[0] and a[1] >= b[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3] and (a != b or j < i) for j, b in enumerate(new))]
        return put
    names = sorted(items, key=lambda n: -items[n][0] * items[n][1]); k = 300.0
    for i in range(tries):
        order = names if i == 0 else sorted(names, key=lambda n: -items[n][0] * items[n][1] * rnd.uniform(.4, 1.6))
        while (p := fit(order, k)): best = (k, p); k *= 1.004
    return best

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('--masks', action='store_true'); a.add_argument('--sheets'); a.add_argument('--only'); a = a.parse_args()
    os.makedirs(SRC, exist_ok=True)
    if a.masks: masks()
    pics = {}
    for n in SIZE:
        if a.only and n not in a.only.split(','): continue
        im = globals()[n](); im = im if isinstance(im, Image.Image) else Image.fromarray((im * 255 + .5).astype('uint8')); pics[n] = im
        if a.sheets: os.makedirs(a.sheets, exist_ok=True); ImageOps.contain(im, (1600, 1600)).save(f'{a.sheets}/{n}.jpg', quality=90)
    if a.only: sys.exit()
    pics.update({n: Image.fromarray((p * 255).astype('uint8')) for n, p in patches().items()})
    k, put = pack({**SIZE, **PATCH}, *ATLAS); W, H = ATLAS; sheet = Image.new('RGB', ATLAS, (60, 50, 40)); rects = {}
    for n, (x, y, w, h, t) in put.items():
        im = pics[n].transpose(Image.Transpose.ROTATE_90) if t else pics[n]; im = im.resize((w, h), Image.LANCZOS, reducing_gap=3)
        sheet.paste(im.resize((w + 6, h + 6)), (x, y)); sheet.paste(im, (x + 3, y + 3))       # stretched copy underneath: gutter for the mipmaps
        rects[n] = dict(size=SIZE.get(n) or PATCH[n], uv=[(x + 3) / W, 1 - (y + 3 + h) / H, (x + 3 + w) / W, 1 - (y + 3) / H], turned=bool(t))
    sheet.save(OUT + 'atlas.png'); json.dump(rects, open(OUT + 'atlas.json', 'w'), indent=1)
    sheet.save(os.path.join(tempfile.gettempdir(), 'atlas-q82.webp'), quality=82, method=6)
    print(f'{k:.0f} px per metre, atlas {W}x{H}, about {os.path.getsize(os.path.join(tempfile.gettempdir(), "atlas-q82.webp")) // 1024} KB as webp')

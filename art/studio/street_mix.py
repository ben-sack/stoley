"""From street.py's linear layers to the pictures the page uses: glow in the mist, tone, brightness, clean edges.

  Blender -b --factory-startup --python street_mix.py -- <work> <plates folder> [mean brightness, linear]

street-back.png    everything that stands still, also behind the plants
street-plants.png  palms and trees, straight alpha (not premultiplied); their colour runs on past their edges
street-move.png    8 bit, linear, no dither: R how far a spot follows the wind, G a value of its own per plant, B wet ground that mirrors
street-full.png    back x (1 - alpha) + plants x alpha in linear light, made from the two files above, as the page does it
street-night.jpg   the same for Blender's room (shell.py) and the older web export"""
import os, struct, sys, zlib
import numpy as np
import bpy

work, plates, *rest = sys.argv[sys.argv.index('--') + 1:]; MEAN = float(rest[0]) if rest else .0355       # the plate before this one had .0361
MOST = .47                                                               # nothing brighter: 1.6 times the old lit windows (.29)
EVEN = np.array((.2126, .7152, .0722))
def load(name):
    i = bpy.data.images.load(os.path.abspath(f'{work}/{name}.exr')); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].astype(np.float64)
def soft(a, s):
    """Gauss, edges mirrored."""
    p = int(s * 3.5) + 1; a = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), 'symmetric'); h, w = a.shape[:2]; f = np.exp(-2 * (np.pi * s) ** 2 * (np.fft.fftfreq(h)[:, None] ** 2 + np.fft.rfftfreq(w)[None] ** 2)); f = f[..., None] if a.ndim > 2 else f; return np.fft.irfft2(np.fft.rfft2(a, axes=(0, 1)) * f, (h, w), axes=(0, 1))[p:-p, p:-p]
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, 1) ** (1 / 2.4) - .055); line = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def png(name, a):
    a = np.ascontiguousarray(a); h, w, n = a.shape; d = np.diff(a.astype(np.int16), axis=1, prepend=0).astype(np.uint8); raw = np.concatenate([np.full((h, 1), 1, np.uint8), d.reshape(h, -1)], 1).tobytes(); c = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b)); p = f'{plates}/{name}.png'
    open(p, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[n], 0, 0, 0)) + (c(b'sRGB', b'\0') if name != 'street-move' else b'') + c(b'IDAT', zlib.compress(raw, 9)) + c(b'IEND', b'')); print(f'{name}.png {w}x{h}x{n} {os.path.getsize(p) / 1e6:.2f} MB')

back, plants = load('back')[..., :3], load('plants'); alpha = np.clip(plants[..., 3], 0, 1); plants = plants[..., :3]; h, w = alpha.shape; px = w / 2048
full = back * (1 - alpha[..., None]) + plants
# rain mist round everything bright: a narrow rim and a wide breath
hot = np.minimum(full, 4.0); hot = hot * sm(.20, .9, hot @ EVEN)[..., None]; glow = .055 * soft(hot, 5 * px) + .040 * soft(hot, 17 * px) + .030 * soft(hot, 55 * px)
Y, X = np.mgrid[0:h, 0:w]
for x, z, far in np.load(f'{work}/spots.npy'):                                  # the lamps' own halo; x, z are slopes, the picture runs from -.067 to .948 and from -.370 to .411
    r = np.hypot((X + .5) / w * 1.015625 - .0671875 - x, .4109375 - (Y + .5) / h * .78125 - z); glow = glow + ((.050 * np.exp(-r / .0065) + .020 * np.exp(-r / .024)) * min(1.2, 45 / far))[..., None] * np.array((1.0, .62, .33))
def tone(c, gain):
    """A little more contrast round the middle, a soft end for what is bright."""
    c = np.maximum(c, 0) * gain; y = np.maximum(c @ EVEN, 1e-6); t = MEAN * (y / MEAN) ** 1.10; k = .20; t = np.where(t > k, k + (MOST - k) * (1 - np.exp(-(t - k) / (MOST - k))), t); c = c * (t / y)[..., None]; q = sm(.25, MOST, t)[..., None] * .25; c = c + (t[..., None] - c) * q; return np.clip(c, 0, .80)
lo, hi = .3, 2.5
for _ in range(18):
    g = (lo + hi) / 2; m = (tone(full + glow, g) @ EVEN).mean(); lo, hi = (g, hi) if m < MEAN else (lo, g)
r = np.random.default_rng(1); grain = lambda: (r.random((h, w, 1)) - .5) * .9                       # below one step of 255: dark, even sky would otherwise fall into bands
B = np.clip(np.round(srgb(tone(back + glow, g)) * 255 + grain()), 0, 255).astype(np.uint8)
own = tone(plants / np.maximum(alpha, 1e-3)[..., None] + glow, g); sure = np.where(alpha > .35, alpha, 0) ** 2; fill = own.copy(); weight = sm(.15, .6, alpha)[..., None]; wide = None
for s in (40, 12, 4, 1.5): d = soft(sure, s * px)[..., None]; v = soft(own * sure[..., None], s * px) / np.maximum(d, 1e-9); k = np.clip(d / 2e-3, 0, 1); wide = v * k + (wide if wide is not None else (own * sure[..., None]).sum((0, 1)) / sure.sum()) * (1 - k)
own = own * weight + wide * (1 - weight); P = np.dstack([np.clip(np.round(srgb(np.clip(own, 0, 1)) * 255), 0, 255), np.round(alpha * 255)]).astype(np.uint8)
png('street-back', B); png('street-plants', P)
k = P[..., 3:] / 255; F = line(B / 255) * (1 - k) + line(P[..., :3] / 255) * k; full8 = np.clip(np.round(srgb(F) * 255), 0, 255).astype(np.uint8); png('street-full', full8)

move = load('move'); cover = np.clip(move[..., 3], 0, 1); d1 = soft(cover, 4.5 * px); near = np.maximum(d1, 1e-12); R1, G1 = (soft(move[..., i], 4.5 * px) / near for i in (0, 1)); ok = np.clip(d1 / 1e-3, 0, 1); d2 = np.maximum(soft(cover, 70 * px), 1e-12); G2 = soft(move[..., 1], 70 * px) / d2
disc = int(round(12 * px)); yy, xx = np.ogrid[-disc:disc + 1, -disc:disc + 1]; on = cover > .02; reach = np.zeros_like(on)                                                  # everything within 12 px of a plant
for dy in range(-disc, disc + 1):
    n = int((disc * disc - dy * dy) ** .5); row = np.roll(on, dy, 0); c = np.cumsum(np.pad(row, ((0, 0), (n + 1, n))), 1); reach |= (c[:, 2 * n + 1:] - c[:, :w]) > 0
fade = np.clip(soft(reach.astype(float), 5 * px) * 2, 0, 1); R1 = R1 * fade ** 1.5 * np.clip(d1 / 1e-9, 0, 1); wet = load('ground')[..., 2]
png('street-move', np.clip(np.round(np.dstack([R1, G1 * ok + G2 * (1 - ok), wet]) * 255), 0, 255).astype(np.uint8))

j = bpy.data.images.new('n', w, h); j.pixels.foreach_set((np.dstack([full8, np.full((h, w, 1), 255)])[::-1] / 255).astype(np.float32).ravel()); j.filepath_raw = os.path.abspath(f'{plates}/street-night.jpg'); j.file_format = 'JPEG'; bpy.context.scene.render.image_settings.quality = 93; j.save(quality=93)
y = F @ EVEN; print('gain %.3f mean %.4f p99 %.3f p99.9 %.3f most %.3f; plants cover %.1f %%; in reach R from %.2f to %.2f' % (g, y.mean(), np.percentile(y, 99), np.percentile(y, 99.9), y.max(), cover.mean() * 100, R1[on].min(), R1[on].max()), '| top row', full8[0].min(0), full8[0].max(0), 'at its middle', full8[int(h * .01), w // 2])

"""Rain on the window: python art/studio/drops.py OUT.avif

Drops land on a sheet of glass, run together and, once too heavy, run down and take along what is in their way. What is left standing gets the
surface water has: constant pressure inside an outline (Poisson's equation), a little more below, where the weight hangs. The sheet repeats.
Red and green are the slope to the right and upwards (128 is flat, 127 steps are SLOPE), blue is where there is water. No picture is used."""
import sys, numpy as np
from PIL import Image
N, SIDE, SLOPE = 2048, .45, 1.6; MM = N / SIDE / 1000; rng = np.random.default_rng(23)

# ---- landing, merging, running. A drop: x, y (down), radius in mm, and the lobes of its outline
W = SIDE * 1000; D = np.zeros((0, 3)); HEAVY = 3.0
wrap = lambda d: (d + W / 2) % W - W / 2
def land(D, x, y, r):
    while len(D):
        d = np.hypot(wrap(D[:, 0] - x), wrap(D[:, 1] - y)); hit = d < (D[:, 2] + r) * .93
        if not hit.any(): break
        v = D[hit, 2] ** 3; x = (x + (wrap(D[hit, 0] - x) * v).sum() / (v.sum() + r ** 3)) % W; y = (y + (wrap(D[hit, 1] - y) * v).sum() / (v.sum() + r ** 3)) % W; r = (r ** 3 + v.sum()) ** (1 / 3); D = D[~hit]
    if r > HEAVY * rng.uniform(.8, 1.15):                                       # off it goes, and leaves a line of small ones
        near = np.abs(wrap(D[:, 0] - x)) < r * 1.5; down = (D[:, 1] - y) % W < W * .75; D = D[~(near & down)]; n = int(rng.uniform(5, 14)); yy = (y + np.sort(rng.uniform(0, W * .7, n))) % W
        return np.vstack([D, np.c_[(x + rng.normal(0, .35, n)) % W, yy, rng.uniform(.25, .85, n)]])
    return np.vstack([D, [x, y, r]])
for _ in range(5200): D = land(D, *rng.uniform(0, W, 2), min(2.4, .30 + rng.exponential(.36)))
fine = np.c_[rng.uniform(0, W, (700, 2)), .10 + rng.exponential(.10, 700)]        # the mist between them
fine = fine[[not (np.hypot(wrap(D[:, 0] - a), wrap(D[:, 1] - b)) < D[:, 2] + c + .3).any() for a, b, c in fine]]; D = np.vstack([D, fine])
print(len(D), 'drops, radius in mm: median %.2f, 95%% %.2f, largest %.2f' % (np.median(D[:, 2]), np.quantile(D[:, 2], .95), D[:, 2].max()))

# ---- outlines: small ones round, larger ones pinned to the glass in odd shapes, some of two or three run together, all a little longer than wide
push = np.zeros((N, N), 'f4')
for x, y, r in D:
    big = np.clip((r - .5) / 1.6, 0, 1); parts = [(0, 0, r)]
    if big > .15:
        for _ in range(int(rng.integers(0, 3))): a = rng.normal(-np.pi / 2, 1.0); parts.append((np.cos(a) * r * .8, np.sin(a) * r * 1.0, r * rng.uniform(.45, .75)))
    R = int(np.ceil(r * 2.6 * MM)) + 2; cx, cy = x * MM, y * MM; ix, iy = int(cx), int(cy); q = np.arange(-R, R + 1); X, Y = np.meshgrid((q + ix - cx) / MM, (q + iy - cy) / MM); inside = np.zeros(X.shape, bool)
    for px, py, pr in parts:
        u, v = X - px, (Y - py) * (1 - .16 * big); t = np.arctan2(v, u); w = 1 + sum(rng.normal(0, (.02 + .10 * big) / k ** .6) * np.cos(k * t + rng.uniform(0, 6.3)) for k in (2, 3, 4, 5)); inside |= np.hypot(u, v) < pr * w
    s = np.ix_((q + iy) % N, (q + ix) % N); p = 2 * 1.05 / (r * MM) * (1 + .45 * np.clip(Y / r, -1.2, 1.6) * (.3 + big)); push[s] = np.where(inside, np.maximum(p, .1 / (r * MM)), push[s])

# ---- the surface: relax until the largest drop stands
wet = push > 0; h = np.zeros((N, N), 'f4'); red = (np.add.outer(np.arange(N), np.arange(N)) % 2).astype(bool); w = 1.86
for _ in range(260):
    for half in (wet & red, wet & ~red): h += half * w * (.25 * (np.roll(h, 1, 0) + np.roll(h, -1, 0) + np.roll(h, 1, 1) + np.roll(h, -1, 1) + push) - h)
sx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; sy = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; cut = lambda a: a.reshape(N // 2, 2, N // 2, 2).mean((1, 3)); water = cut(wet.astype('f4'))
flat = lambda a: np.clip(cut(a * wet) / np.maximum(water, .25) / SLOPE, -1, 1); print('slope 95%%: %.2f, water covers %.1f%%' % (np.quantile(np.hypot(sx, sy)[wet], .95), 100 * water.mean()))
Image.fromarray(np.dstack([128 + 127 * flat(sx), 128 + 127 * flat(sy), 255 * water]).round().astype('u1')).save(sys.argv[1], quality=68, speed=2, subsampling='4:4:4')

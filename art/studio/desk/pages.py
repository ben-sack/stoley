"""The writing in the notebook on the desk: real titles from his discography on the left page, the beat the machine opens with on the right.

    python art/studio/desk/pages.py ReenieBeanie.ttf gear_color.avif OUT.avif

Writes public/studio/ink.webp (both pages, black on white, multiplied over the baked paper by models.ts) and OUT.avif, the shared colour
picture with the drawn squiggles wiped, which pages.mjs puts back into the two gear files. The titles are those of lib/after-hours/books/content.ts,
the beat that of lib/studio/groove/state.ts."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
font, source, wiped = sys.argv[1:4]
rng = np.random.default_rng(11); W, H, LINE, TOP = 1024, 1452, 88, 190; INK = (24, 26, 44)
sheet = Image.new('RGB', (2 * W, H), 'white'); draw = ImageDraw.Draw(sheet)
for page in (0, W):
    for y in range(TOP, H - 40, LINE): draw.line([(page, y), (page + W, y)], fill=(196, 206, 214), width=3)

def stroke(points, width=5, ink=INK):
    """A pen line: a little unsteady, round at both ends."""
    p = np.array(points, float); t = np.linspace(0, 1, 60); s = np.linspace(0, 1, len(p)); x, y = (np.interp(t, s, p[:, k]) for k in (0, 1)); wave = np.cumsum(rng.normal(0, .35, 60)); y += wave - np.linspace(wave[0], wave[-1], 60)
    q = list(zip(x, y)); draw.line(q, fill=ink, width=width, joint='curve')
    for a in (q[0], q[-1]): draw.ellipse([a[0] - width / 2, a[1] - width / 2, a[0] + width / 2, a[1] + width / 2], fill=ink)

def write(x, base, text, size=112, slope=None):
    """Letter by letter, each a bit higher, larger or turned, so that no two of the same are alike. Returns where the pen stops."""
    slope = rng.normal(-.006, .006) if slope is None else slope; x0 = x
    for c in text:
        f = ImageFont.truetype(font, int(size * rng.normal(1, .035))); w = f.getlength(c)
        if c != ' ':
            cell = Image.new('L', (int(w) + 120, size * 2)); ImageDraw.Draw(cell).text((60, size * 1.3), c, 255, f, anchor='ls', stroke_width=1); cell = cell.rotate(rng.normal(0, 2.2), Image.BICUBIC, center=(60, size * 1.3))
            press = rng.uniform(.86, 1); sheet.paste(Image.new('RGB', cell.size, INK), (int(x - 60), int(base - size * 1.3 + (x - x0) * slope + rng.normal(0, 2.2))), cell.point(lambda v: int(v * press)))
        x += w * rng.normal(1, .03) + 2
    return x

at = lambda n: TOP + n * LINE - 8
songs = ['Yesu', 'Forget Her', 'Kilimanjro', 'Kilimanjaro', 'Brrr', 'Two Times / Pow Pow', 'Push That', 'Annie', 'Seeking Pleasure', 'Twilight Zone']
end = write(120, at(0), 'tracks', 124); stroke([(112, at(0) + 20), (end + 14, at(0) + 13)], 6)
for n, title in enumerate(songs, 2):
    x = 130 + rng.normal(0, 7); stroke([(x - 44, at(n) - 25), (x - 20, at(n) - 27)], 5); end = write(x, at(n), title)
    if title == 'Kilimanjro': stroke([(x - 16, at(n) - 22), (x + 150, at(n) - 36), (end + 16, at(n) - 30)], 6); stroke([(end + 8, at(n) - 14), (x + 170, at(n) - 20), (x - 6, at(n) - 8)], 5)

beat = [('kick', 'x...x...x...x...'), ('hats', '..x..xx...x..xxx'), ('clap', '....x.......x...'), ('bass', '...x..x..x.x..x.')]
write(W + 90, at(0), '128', 124)
for r, (name, steps) in enumerate(beat):
    b = at(2 + r); write(W + 80, b, name, 100)
    for i, on in enumerate(steps):
        x, y = W + 262 + i * 43 + (i // 4) * 9, b - 26
        if on == 'x': stroke([(x - 13, y - 14), (x + 13, y + 14)], 6); stroke([(x + 12, y - 15), (x - 13, y + 13)], 6)
        else: draw.ellipse([x - 3, y - 1, x + 3, y + 5], fill=(70, 72, 88))
    if not r:
        for i in (4, 8, 12): stroke([(W + 262 + i * 43 + (i // 4) * 9 - 26, b - 66), (W + 262 + i * 43 + (i // 4) * 9 - 28, at(5) + 14)], 3, (110, 112, 126))
sheet.save('public/studio/ink.webp', quality=72, method=6)

# The old drawing, wiped to plain paper. The pencil has its own colours in the same place, so whatever is coloured stays.
im = np.array(Image.open(source).convert('RGB')).astype(int); x0, y0, x1, y1 = 1584, 1601, 1730, 1808; f = im[y0:y1, x0:x1]
paper = np.median(f[(f.min(2) > 185)], 0); warm = (f.max(2) - f.min(2)) > 45; yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
# the metal and the hollow of the pencil are grey: keep everything within its width, from the tip to the eraser
a = np.array((112.5, 70.)); b = np.array((19.5, 192.)); d = b - a; t = np.clip(((xx - a[0]) * d[0] + (yy - a[1]) * d[1]) / (d @ d), 0, 1); near = np.hypot(xx - a[0] - t * d[0], yy - a[1] - t * d[1]) < 3.2
f[~(warm | near)] = paper; im[y0:y1, x0:x1] = f; Image.fromarray(im.astype('uint8')).save(wiped, quality=82, speed=2, subsampling='4:4:4'); print('paper', paper)

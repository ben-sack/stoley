"""Ben's two crops, before and after, at three moments.   $AH_ASSETS/venv/bin/python -I before_after.py <old frames, 240 per second> <new stills> <crops.json> <out.png>"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
OLD, NEW, C, OUT = sys.argv[1:]; crops = json.load(open(C)); f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20); T = (1.25, 2.87, 3.05); H = 470; B = 34
name = {1.25: 'held above the spindle', 2.87: 'lies flat, still held', 3.05: 'left letting go, right about to'}
def cut(p, side): x, y, w, h = crops[side]; im = Image.open(p).convert('RGB'); k = im.width / 1440; c = im.crop([round(v * k) for v in (x, y, x + w, y + h)]); return c.resize((round(c.width * H / c.height), H), Image.LANCZOS)
rows = [[cut(f'{OLD}/{round(t * 240):04d}.jpg', s) if o else cut(f'{NEW}/{t:.2f}.jpg', s) for s in ('left', 'right') for o in (1, 0)] for t in T]; W = sum(c.width for c in rows[0]) + 30
im = Image.new('RGB', (W, (H + B) * 3), (20, 18, 16)); d = ImageDraw.Draw(im)
for i, (t, r) in enumerate(zip(T, rows)):
    x = 0
    for j, c in enumerate(r): im.paste(c, (x, i * (H + B))); d.text((x + 8, i * (H + B) + H + 6), f"{('left', 'right')[j // 2]}, {('BEFORE', 'AFTER')[j % 2]}" + (f'   {t:.2f} s  {name[t]}' if j == 0 else ''), font=f, fill=(255, 200, 120) if j % 2 else (200, 200, 200)); x += c.width + (6 if j % 2 == 0 else 24)
im.save(OUT); print(im.size)

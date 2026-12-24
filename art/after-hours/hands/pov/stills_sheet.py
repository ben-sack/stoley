"""Labelled sheet of stills named by time.   $AH_ASSETS/venv/bin/python -I stills_sheet.py <folder> <out> <columns> <width> <time=label,...>"""
import sys
from PIL import Image, ImageDraw, ImageFont
D, OUT, C, W, L = sys.argv[1:]; C, W = int(C), int(W); it = [x.split('=') for x in L.split(',')]; im = [Image.open(f'{D}/{float(t):.2f}.jpg') for t, _ in it]; H = round(W * im[0].height / im[0].width); B = 32
s = Image.new('RGB', (C * W, -(-len(im) // C) * (H + B)), (20, 18, 16)); d = ImageDraw.Draw(s); f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17)
for i, (m, (t, n)) in enumerate(zip(im, it)): x, y = i % C * W, i // C * (H + B); s.paste(m.resize((W, H), Image.LANCZOS), (x, y)); d.text((x + 10, y + H + 7), f'{float(t):.2f} s  {n}', font=f, fill=(225, 215, 200))
s.save(OUT, quality=91)

"""Contact sheet from capture_pov.mjs frames.   $AH_ASSETS/venv/bin/python -I contact.py <frames folder> <out.jpg> <columns> <width of one> <time=label,...>"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
D, OUT, C, W, L = sys.argv[1:]; C, W = int(C), int(W); fps = json.load(open(D + '/times.json'))['fps']; items = [x.split('=') for x in L.split(',')]
im = [Image.open(f'{D}/{round(float(t) * fps):04d}.jpg') for t, _ in items]; H = round(W * im[0].height / im[0].width); B = 34
s = Image.new('RGB', (C * W, -(-len(im) // C) * (H + B)), (20, 18, 16)); d = ImageDraw.Draw(s); f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17)
for i, (m, (t, n)) in enumerate(zip(im, items)): x, y = i % C * W, i // C * (H + B); s.paste(m.resize((W, H), Image.LANCZOS), (x, y)); d.text((x + 10, y + H + 8), f'{float(t):.2f} s  {n}', font=f, fill=(225, 215, 200))
s.save(OUT, quality=90); print(s.size)

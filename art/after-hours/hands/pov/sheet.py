"""Labelled comparison from lineup.py's pictures.   $AH_ASSETS/venv/bin/python -I sheet.py <lineup folder> <out.png>"""
import sys
from PIL import Image, ImageDraw, ImageFont
D, OUT = sys.argv[1:3]
ROWS = [('makehuman', 'Our present hand', 'MakeHuman, skin by Mindfront', 'CC0', '14,600 triangles, forearm', 'BEST. The only believable skin:\nveins, knuckles, nails.'),
        ('antonia', 'Antonia', 'Olaf Delgado-Friedrichs and others', 'CC BY 3.0', '7,400 triangles, forearm', 'Second. Clean bending, but painted,\norange skin and long nails.'),
        ('mhr', 'Momentum Human Rig', 'Meta', 'Apache 2.0', '5,700 triangles, forearm', 'Best shape and thumb, but no skin\ntexture and no nails at all.'),
        ('reom', 'Reom', 'ComplexAce, Hope', 'CC BY, version not stated', '7,800 triangles, forearm', 'Waxy, wrist kinks, knuckles\nvanish when the fingers bend.'),
        ('godot', 'Godot XR Tools hand', 'Miodrag Sejic (DigitalN8m4r3)', 'CC0', '20,400 triangles, no forearm', 'Leathery, faceted, ends\nat the wrist.')]
f = lambda s: ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', s)
L, H, W = 370, 384, 1280; sh = Image.new('RGB', (L + W, 50 + H * len(ROWS)), (58, 58, 58)); d = ImageDraw.Draw(sh)
for i, t in enumerate(('Relaxed', 'Thumb and pointer finger', 'Fingers curled', 'Wrist bent 50°')): d.text((L + i * W // 4 + 40, 16), t, font=f(20), fill=(235, 235, 235))
for r, (n, a, b, c, e, g) in enumerate(ROWS):
    y = 50 + r * H
    for i in (0, 1): sh.paste(Image.open(f'{D}/{n}-{i}.png').convert('RGB').resize((640, 384), Image.LANCZOS), (L + i * 640, y))
    d.text((24, y + 70), a, font=f(27), fill=(255, 255, 255)); d.text((24, y + 110), f'{b}\n{c}\n{e}', font=f(17), fill=(200, 200, 200), spacing=7); d.text((24, y + 200), g, font=f(18), fill=(255, 214, 150), spacing=6)
    d.line((0, y, L + W, y), fill=(90, 90, 90))
sh.save(OUT); print(sh.size)

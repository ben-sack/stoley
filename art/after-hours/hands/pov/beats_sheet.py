"""The storyboard on one sheet.   $AH_ASSETS/venv/bin/python -I beats_sheet.py <stills folder> <out.png>"""
import sys
from PIL import Image, ImageDraw, ImageFont
N = [('pick-sleeve', '1  Picking a sleeve: thumbs in front, pointer fingers behind'), ('slide-record', '2  Sliding the record out: left holds the sleeve, right has the rim'), ('lift-old-record', '3  Lifting the old record: the tested rim grip, near edge low'), ('move-tonearm', '4  Moving the tonearm: thumb and pointer finger on its lift')]
W, H, B = 960, 640, 44; s = Image.new('RGB', (2 * W, 2 * (H + B)), (20, 18, 16)); d = ImageDraw.Draw(s); f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
for i, (n, t) in enumerate(N): x, y = i % 2 * W, i // 2 * (H + B); s.paste(Image.open(f'{sys.argv[1]}/{n}.jpg').resize((W, H), Image.LANCZOS), (x, y)); d.text((x + 14, y + H + 10), t, font=f, fill=(225, 215, 200))
s.save(sys.argv[2]); print(s.size)

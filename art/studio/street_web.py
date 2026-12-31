"""The three layers of the street for the page: python art/studio/street_web.py FOLDER_WITH_PNGS. The full pictures (4 MB) are on codex/ss-instrument b294e3d."""
import sys, numpy as np
from PIL import Image
src, out = sys.argv[1], 'public/studio/street/'
import os; os.makedirs(out, exist_ok=True)
Image.open(f'{src}/street-back.png').convert('RGB').save(out + 'back.avif', quality=66, speed=2, subsampling='4:4:4')
p = np.array(Image.open(f'{src}/street-plants.png').convert('RGBA')); a = p[..., 3] > 8; p[~a, :3] = np.median(p[a][:, :3], 0)      # no other colour may creep in at the edges
Image.fromarray(p).save(out + 'plants.avif', quality=62, speed=2, subsampling='4:4:4')
Image.open(f'{src}/street-move.png').convert('RGB').resize((1024, 788), Image.LANCZOS).save(out + 'move.avif', quality=60, speed=2, subsampling='4:4:4')
for f in ('back', 'plants', 'move'): print(f, os.path.getsize(out + f + '.avif'))

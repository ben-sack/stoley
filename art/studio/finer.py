"""The desk and the console are seen from a hand's width away: puts the full-size wood into room.glb, after pack.mjs.
The small file for modest phones stays as it is.   python finer.py <tex folder> public/studio/room.glb"""
import io, json, struct, sys
import numpy as np
from PIL import Image
tex, path = sys.argv[1:]
WOOD = {'web_walnut': ('walnut_veneer/diffuse.jpg', 2048, 82), 'web_walnut_nor': ('walnut_veneer/nor_gl.jpg', 2048, 82),
        'web_oak': ('studio/oak_veneer_01/diffuse.jpg', 2048, 80), 'web_oak_nor': ('studio/oak_veneer_01/nor_gl.jpg', 2048, 80)}
b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); old = b[28 + n:]
data = {}
for i in j['images']:
    if i['name'] not in WOOD: continue
    f, side, q = WOOD[i['name']]; v = j['bufferViews'][i['bufferView']]; o = v.get('byteOffset', 0)
    was = Image.open(io.BytesIO(old[o:o + v['byteLength']])).convert('RGB'); new = Image.open(f'{tex}/{f}').convert('RGB').resize((side, side), Image.LANCZOS)
    off = np.abs(np.asarray(new.resize(was.size, Image.BOX), float) - np.asarray(was, float)).mean(); print(i['name'], was.size, '->', new.size, 'differs from the old one by', off.round(2), 'of 255'); assert off < 6
    s = io.BytesIO(); new.save(s, 'WEBP', quality=q, method=6); data[i['bufferView']] = s.getvalue()
# lay the views of the one real buffer out again; meshopt's own offsets live in its extension
spans = []
for k, v in enumerate(j['bufferViews']):
    for w in [v] + list((v.get('extensions') or {}).values()):
        if w.get('buffer') == 0: spans.append((w.get('byteOffset', 0), k, w))
out = bytearray()
for at, k, w in sorted(spans, key=lambda s: s[0]):
    part = data.get(k) or old[at:at + w['byteLength']]
    out += b'\0' * (-len(out) % 16); w['byteOffset'], w['byteLength'] = len(out), len(part); out += part
j['buffers'][0]['byteLength'] = len(out); out += b'\0' * (-len(out) % 4)
t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + out)
print(len(b), '->', 28 + len(t) + len(out))

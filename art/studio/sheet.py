"""Put pictures side by side on one sheet, with a line of text under each. Blender only because it is the one image tool on every machine here.

  Blender -b --factory-startup --python sheet.py -- <out.jpg|png> <columns> <cell width> <picture=label> ..."""
import bpy, sys, os
import numpy as np

def load(path, w):
    """sRGB rows from the top, w wide, averaged down so that nothing flickers."""
    i = bpy.data.images.load(os.path.abspath(path)); i.colorspace_settings.name = 'Non-Color'; W, H = i.size; a = np.empty(W * H * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(H, W, 4)[::-1, :, :3]
    bpy.data.images.remove(i); h = round(w * H / W); k = max(1, W // w)
    if k > 1: a = a[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
    y = np.linspace(0, a.shape[0] - 1, h); x = np.linspace(0, a.shape[1] - 1, w); y0, x0 = y.astype(int), x.astype(int); y1, x1 = np.minimum(y0 + 1, a.shape[0] - 1), np.minimum(x0 + 1, a.shape[1] - 1); fy, fx = (y - y0)[:, None, None], (x - x0)[None, :, None]
    return (a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx) * (1 - fy) + (a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx) * fy

def words(text, px, colour=(.12, .12, .12), back=(.93, .92, .89), font=None):
    """A line of text as an array, drawn by Blender's own font module into an image buffer."""
    import blf, imbuf
    f = blf.load(font) if font else 0; blf.size(f, px); w, h = blf.dimensions(f, text); w, h = int(w) + 8, int(px * 1.5); b = imbuf.new((w, h))
    with blf.bind_imbuf(f, b, display_name='sRGB'): blf.position(f, 2, px * .35, 0); blf.color(f, 1, 1, 1, 1); blf.draw_buffer(f, text)
    p = os.path.join(bpy.app.tempdir, 'words.png'); imbuf.write(b, filepath=p); i = bpy.data.images.load(p); i.colorspace_settings.name = 'Non-Color'; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); a = a.reshape(h, w, 4)[::-1]
    k = a[..., :1] * a[..., 3:]; return np.array(back) * (1 - k) + np.array(colour) * k

def save(a, path):
    h, w = a.shape[:2]; i = bpy.data.images.new('sheet', w, h); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.dstack([np.clip(a[::-1], 0, 1), np.ones((h, w))]).astype(np.float32).ravel())
    i.filepath_raw = os.path.abspath(path); i.file_format = 'JPEG' if path.lower().endswith('jpg') else 'PNG'; os.makedirs(os.path.dirname(i.filepath_raw), exist_ok=True); i.save(quality=92)

def sheet(out, columns, w, items, back=(.93, .92, .89), gap=20, px=20):
    cells = []
    for path, label in items:
        a = load(path, w); t = np.tile(np.array(back), (px * 2, w, 1))
        if label: q = words(label, px)[:, :w]; t[4:4 + q.shape[0], :q.shape[1]] = q[:t.shape[0] - 4]
        cells.append(np.concatenate([a, t]))
    rows = [cells[i:i + columns] for i in range(0, len(cells), columns)]; H = [max(c.shape[0] for c in r) for r in rows]; S = np.tile(np.array(back), (sum(H) + gap * (len(rows) + 1), columns * (w + gap) + gap, 1)); y = gap
    for r, h in zip(rows, H):
        for i, c in enumerate(r): x = gap + i * (w + gap); S[y:y + c.shape[0], x:x + w] = c
        y += h + gap
    save(S, out)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; sheet(a[0], int(a[1]), int(a[2]), [q.split('=', 1) if '=' in q else (q, '') for q in a[3:]])

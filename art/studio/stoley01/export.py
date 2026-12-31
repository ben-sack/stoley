"""STOLEY-01 as a web model. Builds the instrument, gives it ordinary PBR textures and writes art/studio/export/stoley01.glb.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/export.py          (needs node_modules: python ~/Projects/stoley-tools/ah-site.py setup)

Four materials: `s01_metal` (brushed, one tiling normal map), `s01_parts` (every plain colour, from a 16-pixel palette), `s01_pad` (pads and mutes, one
glow map) and `s01_display`. Blender writes shapes and texture coordinates; pack.mjs beside this file writes materials and compresses. Nothing here is random."""
import json, subprocess
from parts import *
import numpy as np
import model, screen

HERE = os.path.dirname(os.path.abspath(__file__)); BUILD = HERE + '/build/'; OUT = ROOT + '/art/studio/export/stoley01.glb'
TILE = (.4, .1)                                                                    # metres that the brushed tile covers, along and across the brushing
SLOPE = 4                                                                          # the normal map is drawn this much too steep and turned down by the material, so 8 bits are enough
GLOW = .0125                                                                       # the light under a pad fades out this far from the middle

def srgb(x): x = np.clip(x, 0, 1); return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def png(name, a):
    """a: rows from the bottom, red green blue from 0 to 1, stored as they are."""
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=False); i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype('f').ravel()); i.filepath_raw = BUILD + name + '.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)

def brushed(w=512, h=1024):
    """The same streaks as in the pictures, 11 cm long and .4 mm wide, as a tile without a seam."""
    f = np.hypot(np.fft.fftfreq(w, 1 / w)[None] / (9 * TILE[0]), np.fft.fftfreq(h, 1 / h)[:, None] / (2600 * TILE[1])); amp = np.where(f > 0, np.minimum((f / .6) ** 2, (np.maximum(f, 1e-6) / .6) ** -1.6), 0)
    n = np.fft.ifft2(np.fft.fft2(np.random.default_rng(1).standard_normal((h, w))) * amp).real; n *= .12 / n.std()
    s = (np.roll(n, -1, 0) - np.roll(n, 1, 0)) / (2 * TILE[1] / h) * .0001 * .35 * SLOPE; s = np.clip(s, -1.5, 1.5); z = 1 / np.sqrt(1 + s * s); print('brushed: slope', round(float(s.std()) / SLOPE, 3))
    png('metal_normal', np.dstack([np.full_like(s, .5), .5 - .5 * s * z, .5 + .5 * z]))

def glow(n=96):
    """Brightness of a lit pad seen from above: full in the middle, a third at the edge. The lamp sits 3.9 mm below the top."""
    x = (np.arange(n) + .5) / n * 2 - 1; r = np.sqrt((x[None] ** 2 + x[:, None] ** 2) * GLOW ** 2 + .0035 ** 2); t = np.clip((r - .001) / (GLOW - .001), 0, 1); t = t * t * (3 - 2 * t); v = srgb(1 - t * (1 - model.EDGE)); png('pad_glow', np.dstack([v] * 3))

def palette(names):
    """One pixel for each plain colour, and one for its roughness and metal."""
    a, b = np.zeros((4, 4, 3)), np.zeros((4, 4, 3)); assert len(names) <= 16
    for i, n in enumerate(names):
        q = bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs; a[i // 4, i % 4] = srgb(np.array(q['Base Color'].default_value[:3])); b[i // 4, i % 4] = (1, q['Roughness'].default_value, q['Metallic'].default_value)
    png('parts_color', a); png('parts_orm', b)

def main():
    os.makedirs(BUILD, exist_ok=True); os.makedirs(os.path.dirname(OUT), exist_ok=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    root = model.build('alu', pattern=['.' * 16] * 4); bpy.data.objects.remove(bpy.data.objects['display_demo']); obs = [o for o in model.everything(root) if o.type == 'MESH']
    special = {'s01_alu_x': 's01_metal', 's01_pad_cream': 's01_pad'}; new = {n: bpy.data.materials.new(n) for n in ('s01_metal', 's01_parts', 's01_pad', 's01_display')}
    for o in obs:
        for s in o.material_slots: s.link = 'DATA'
    plain = sorted({m.name for o in obs if o.name != 'display' for m in o.data.materials} - set(special)); palette(plain); print('palette', plain)
    for me in {o.data for o in obs}:
        if me.name == 'display': me.materials.clear(); me.materials.append(new['s01_display']); continue
        uv = (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data; old = [m.name for m in me.materials]; use = []; idx = []
        for p in me.polygons:
            n = old[p.material_index]; k = special.get(n, 's01_parts')
            if k not in use: use.append(k)
            idx.append(use.index(k)); j = 1 if abs(p.normal.z) > abs(p.normal.y) else 2
            for li in p.loop_indices:
                c = me.vertices[me.loops[li].vertex_index].co
                if k == 's01_metal': uv[li].uv = c.x / TILE[0], c[j] / TILE[1]
                elif k == 's01_pad': uv[li].uv = .5 + c.x / GLOW / 2, .5 + c.y / GLOW / 2
                else: i = plain.index(n); uv[li].uv = (i % 4 + .5) / 4, (i // 4 + .5) / 4
        me.materials.clear()
        for k in use: me.materials.append(new[k])
        me.polygons.foreach_set('material_index', idx); me.update()
    brushed(); glow(); screen.draw(BUILD + 'display.png')
    q = bpy.data.materials['s01_alu_x'].node_tree.nodes['Principled BSDF'].inputs; ptex = dict(normalScale=1 / SLOPE, metal=q['Base Color'].default_value[:3], metalRough=q['Roughness'].default_value, pad=model.CREAM)
    extras = dict(tiltDegrees=model.TILT, sweepDegrees=model.SWEEP, travel=dict(pad=.0033, mute=.0012, transport=.002), tempo=model.BPM, swing=model.SWING, tracks=model.TRACKS,
        looks={k: dict(color=c, emissive=e, intensity=i) for k, (c, e, i) in model.LOOKS.items()},
        display=dict(aspect=3, emissive=(1, .40, .05), intensity=3.2, dim=round(DIM_8, 0)))
    json.dump(dict(extras=extras, **ptex), open(BUILD + 'pack.json', 'w'), indent=1)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [root] + obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=BUILD + 'raw.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_extras=False)
    print('TRIANGLES', model.tris(obs), flush=True); subprocess.run(['node', HERE + '/pack.mjs', BUILD, OUT], check=True)

DIM_8 = float(srgb(np.array(screen.DIM)) * 255)                                    # the grey of a dim step mark on a canvas
main()

"""The published stoley01.glb back in Blender, used the way the runtime will use it: looks from the file's own notes, knobs by angle, pads by travel.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/stoley01/glb.py             compares names, pivots and sizes with the original"""
from parts import *
import model

FILE = ROOT + '/art/studio/export/stoley01.glb'
_look = {}

def load():
    """Into the scene that is open. Returns the root; every node is found by its name."""
    _look.clear()
    for d in (bpy.data.materials, bpy.data.images):                                 # of an earlier load, so that the names below are the new ones
        for x in list(d):
            if not x.users or x.name.startswith(('s01_metal', 's01_parts', 's01_pad', 's01_display')): d.remove(x)
    bpy.ops.import_scene.gltf(filepath=FILE); bpy.context.view_layer.update(); r = bpy.data.objects['stoley01']; r['rest'] = {o.name: [v for row in o.matrix_local for v in row] for o in r.children}; return r

def note(root, *path):
    x = root
    for p in path: x = x[p]
    return x.to_dict() if hasattr(x, 'to_dict') else x

def look(root, name):
    """One of the four looks of a pad, made from the one material in the file: a copy with another colour and another light."""
    if name in _look: return _look[name]
    q = note(root, 'looks', name); m = _look[name] = bpy.data.materials['s01_pad'].copy(); m.name = 's01_pad_' + name; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs; I['Base Color'].default_value = (*q['color'], 1)
    for k in ('Emission Color', 'Emission Strength'):
        for l in list(I[k].links): nt.links.remove(l)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = next(i for i in bpy.data.images if i.name.startswith('pad_glow')); mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; mx.inputs[7].default_value = (*q['emissive'], 1)
    nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(mx.outputs[2], I['Emission Color']); I['Emission Strength'].default_value = q['intensity']; return m

def node_(n): return bpy.data.objects[n]
def rest(root, n): v = list(root['rest'][n]); return Matrix([v[i:i + 4] for i in (0, 4, 8, 12)])
def press(root, n, d): node_(n).matrix_local = rest(root, n) @ Matrix.Translation((0, 0, -d))       # metres along its own axis
def paint(o, m): o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = m
def turn(root, n, v):
    """v from 0 to 1. The angle is set, not added: tilt first, then the turn about the knob's own axis."""
    o = node_(n); o.matrix_local = Matrix.Translation(o.matrix_local.translation) @ Matrix.Rotation(math.radians(root['tiltDegrees']), 4, 'X') @ Matrix.Rotation(math.radians(root['sweepDegrees']) * (1 - 2 * v), 4, 'Z')
def screen_image(path):
    m = bpy.data.materials['s01_display']; t = next(n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'); i = t.image; new = bpy.data.images.load(path); new.colorspace_settings.name = 'sRGB'; t.image = new
    if i.users == 0: bpy.data.images.remove(i)

def state(root, pattern=model.PATTERN, pressed=(), playing=None, muted=()):
    for k, row in enumerate(pattern):
        for i in range(16): n = f'pad_{k}_{i:02d}'; paint(node_(n), look(root, 'off' if row[i] != 'x' else 'playing' if i == playing else 'on')); press(root, n, root['travel']['pad'] if (k, i) in pressed else 0)
        paint(node_(f'mute_{k}'), look(root, 'muted' if k in muted else 'off'))

def compare():
    """Names, places, axes and sizes against model.py, in a scene that holds only the file's own nodes."""
    boxes = lambda obs: {o.name: ([[round(v, 7) for v in row] for row in o.matrix_world], [round(f(c[i] for c in o.bound_box), 7) for i in range(3) for f in (min, max)] if o.type == 'MESH' else [], model.tris([o])) for o in obs}
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    a = boxes(o for o in model.everything(model.build()) if o.name != 'display_demo')
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    r = load(); b = boxes(model.everything(r)); near = lambda p, q: max(abs(x - y) for x, y in zip(p, q)) if p else 0
    print('NODES', len(a), 'in the original,', len(b), 'in the file; missing', sorted(set(a) - set(b)), 'extra', sorted(set(b) - set(a)))
    both = sorted(set(a) & set(b)); print('LARGEST DIFFERENCE  place %.6f mm  axes %.7f  size %.6f mm  triangles %d' % (max(1000 * near([w[3] for w in a[n][0]], [w[3] for w in b[n][0]]) for n in both), max(near(sum([w[:3] for w in a[n][0]], []), sum([w[:3] for w in b[n][0]], [])) for n in both), max(1000 * near(a[n][1], b[n][1]) for n in both), sum(abs(a[n][2] - b[n][2]) for n in both)))
    was = {n: [list(w) for w in node_(n).matrix_world] for n in both if n.startswith('knob')}
    for n, v in dict(knob_tempo=model.dial(128, model.BPM), knob_swing=model.dial(54, model.SWING), knob_level=.70, knob_track_0=.72).items(): turn(r, n, v)
    bpy.context.view_layer.update(); print('SETTING A KNOB BY ANGLE lands %.7f from where it stood' % max(near(sum(was[n], []), sum([list(w) for w in node_(n).matrix_world], [])) for n in ('knob_tempo', 'knob_swing', 'knob_level', 'knob_track_0')))
    p = node_('pad_3_03'); q = p.matrix_world.translation.copy(); press(r, 'pad_3_03', .0033); bpy.context.view_layer.update(); d = p.matrix_world.translation - q; print('PRESSED PAD moves', [round(1000 * v, 3) for v in d], 'mm; notes', {k: note(r, k) for k in ('travel', 'tempo', 'swing', 'tiltDegrees', 'sweepDegrees')}); print('IMAGES', [(i.name, tuple(i.size)) for i in bpy.data.images if i.size[0]])

if __name__ == '__main__': compare()

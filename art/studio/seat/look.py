"""Pictures and measurements of the arms from the chair, in the night room. The .blend comes from room.py, the arms from dump.mjs. Skin and cloth are the site's, the flames are the
site's own drawing in the same place on the sleeve; the site's fibres and knit, and the wrap and extra side light of its skin, are left out.

  python ~/Projects/stoley-tools/ah-blender.py art/studio/seat/look.py -- <room.blend> <dump folder> <out folder> [part of a name, commas] [samples] [scale] [bare]
Samples 0 renders nothing and measures: how near hands and sleeves come to everything else, and how deep the fingertip goes. The pressed control is moved down by as much as the finger pushes it.
`bare`: the same without the arms; the two together give the traced shadow that shade.mjs is measured against."""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; D, out = a[1].rstrip('/') + '/', os.path.abspath(a[2]); which = a[3].split(',') if len(a) > 3 else ['']; spp = int(a[4]) if len(a) > 4 else 64; size = float(a[5]) if len(a) > 5 else .5; BARE = 'bare' in a[6:]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(a[0])); os.makedirs(out, exist_ok=True); scene = bpy.context.scene; HERE = os.path.dirname(os.path.abspath(__file__))
H = json.load(open(D + 'hands.json')); F = np.fromfile(D + 'hands.bin', np.float32); R = lambda x, y, z: (x, -z, y); get = lambda k: F[k[0]:k[0] + k[1]]
def pic(f, plain=False):
    i = bpy.data.images.load(os.path.abspath(D + f)); i.colorspace_settings.name = 'Non-Color' if plain else 'sRGB'; return i
def material(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def skin():
    m, N, L, b = material('seat_skin'); c = N.new('ShaderNodeTexImage'); c.image = pic('skin_color.png'); t = N.new('ShaderNodeMix'); t.data_type = 'RGBA'; t.blend_type = 'MULTIPLY'; t.inputs[0].default_value = 1; t.inputs[7].default_value = (.62, .55, .51, 1)
    L.new(c.outputs[0], t.inputs[6]); L.new(t.outputs[2], b.inputs['Base Color']); n = N.new('ShaderNodeTexImage'); n.image = pic('skin_normal.png', True); k = N.new('ShaderNodeNormalMap'); k.inputs[0].default_value = .8; L.new(k.outputs[0], b.inputs['Normal'])
    r = N.new('ShaderNodeTexImage'); r.image = pic('skin_rough.png', True); s = N.new('ShaderNodeSeparateColor'); L.new(r.outputs[0], s.inputs[0]); L.new(s.outputs[1], b.inputs['Roughness'])
    # the page's fine skin lines: .42 of them on .8 of the relief, not on the nails
    u = N.new('ShaderNodeUVMap'); w = N.new('ShaderNodeVectorMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = (*H['skinTile'], 1); L.new(u.outputs[0], w.inputs[0]); d = N.new('ShaderNodeTexImage'); d.image = pic('skin_detail.png', True); L.new(w.outputs[0], d.inputs[0])
    e = N.new('ShaderNodeMapRange'); e.interpolation_type = 'SMOOTHSTEP'; e.inputs[1].default_value = .5; e.inputs[2].default_value = .58; e.inputs[4].default_value = .42 / .8; L.new(s.outputs[1], e.inputs[0])
    v = [N.new('ShaderNodeVectorMath') for _ in range(4)]; [setattr(q, 'operation', o) for q, o in zip(v, ('SUBTRACT', 'MULTIPLY', 'SCALE', 'ADD'))]; v[0].inputs[1].default_value = (.5, .5, .5); v[1].inputs[1].default_value = (1, 1, 0)
    L.new(d.outputs[0], v[0].inputs[0]); L.new(v[0].outputs[0], v[1].inputs[0]); L.new(v[1].outputs[0], v[2].inputs[0]); L.new(e.outputs[0], v[2].inputs['Scale']); L.new(n.outputs[0], v[3].inputs[0]); L.new(v[2].outputs[0], v[3].inputs[1]); L.new(v[3].outputs[0], k.inputs[1]); return m
def cotton():
    """Black cotton with the flames where Hands.tsx prints them: middle .55 of the way round, from 66 mm up the sleeve, 330 mm round, on a piece 240 x 220 mm. Edge at 128."""
    m, N, L, b = material('seat_cotton'); b.inputs['Roughness'].default_value = .94; u = N.new('ShaderNodeUVMap'); s = N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs[0], s.inputs[0])
    def math_(op, x, y): q = N.new('ShaderNodeMath'); q.operation = op; [L.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((x, y))]; return q.outputs[0]
    x = math_('ADD', math_('MULTIPLY', math_('SUBTRACT', math_('FLOORED_MODULO', math_('ADD', s.outputs[0], -.05), 1.0), .5), .33 / .24), .5); y = math_('DIVIDE', math_('SUBTRACT', s.outputs[1], .066), .22)
    c = N.new('ShaderNodeCombineXYZ'); L.new(x, c.inputs[0]); L.new(math_('SUBTRACT', 1.0, y), c.inputs[1]); i = N.new('ShaderNodeTexImage'); i.image = pic('flames.png', True); i.extension = 'CLIP'; L.new(c.outputs[0], i.inputs[0])
    e = N.new('ShaderNodeMapRange'); e.inputs[1].default_value = .485; e.inputs[2].default_value = .52; L.new(i.outputs[0], e.inputs[0]); k = N.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.inputs[6].default_value = (.0088, .009, .0096, 1); k.inputs[7].default_value = (.5, .47, .42, 1); L.new(e.outputs[0], k.inputs[0]); L.new(k.outputs[2], b.inputs['Base Color']); return m
SKIN, COTTON = skin(), cotton()
def mesh(n, p, faces, uv, m):
    p = p.reshape(-1, 3); me = bpy.data.meshes.new(n); me.from_pydata([R(*q) for q in p.tolist()], [], np.array(faces).reshape(-1, 3).tolist()); u = uv.reshape(-1, 2); l = me.uv_layers.new(name='UVMap').data; ix = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', ix); u = u[ix].copy()
    if m is SKIN: u[:, 1] = 1 - u[:, 1]
    l.foreach_set('uv', u.astype(np.float32).ravel()); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new(n, me); scene.collection.objects.link(o); return o
def pressed(m, on):
    """Pads go straight down. A key turns about its far end; in this .blend all white and all black keys are one mesh each, so its own points are turned."""
    for q in m['press']:
        o = bpy.data.objects.get(q['name'])
        if o: o.matrix_world = o.matrix_world @ Matrix.Translation((0, 0, -on * q['depth']))
        if q['name'].startswith('key_'):
            n = int(q['name'][4:]) - 36; k = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}; U = .789 / 2043; low = -.67 + (284 - 1061.5) * U; b = n % 12 not in k; w = 7 * (n // 12) + k[n % 12 - b]
            z = low + (w + 1) * .0231585 + {0: -7, 2: 2, 5: -9, 7: 0, 9: 9}.get(n % 12 - 1, 0) * U if b else low + (w + .5) * .0231585; o = bpy.data.objects['lk_black_keys' if b else 'lk_white']; hinge = 1.2582 + 352 * U; a = on * math.asin(q['depth'] / (hinge - 1.2582 - (124 if b else 3) * U)); I = o.matrix_world.inverted()
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                if abs(-p.y - z) < (.0068 if b else .0115): x, y = p.x - hinge, p.z - .7945; v.co = I @ Vector((hinge + x * math.cos(a) - y * math.sin(a), p.y, .7945 + x * math.sin(a) + y * math.cos(a)))
            o.data.update()
    bpy.context.view_layer.update()
chosen = [m for m in H['moments'] if any(w in m['name'] for w in which)]
if spp:
    sys.modules['gpu_lock'].acquire('seat look') if 'gpu_lock' in sys.modules else None
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.refresh_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s = scene.cycles; scene.render.engine = 'CYCLES'; s.device = 'GPU'; s.samples = spp; s.use_adaptive_sampling = True; s.use_denoising = True; s.max_bounces = 8; s.sample_clamp_indirect = 5; scene.view_settings.look = 'AgX - Medium High Contrast'; scene.view_settings.exposure = .4; scene.render.use_persistent_data = True
    c = bpy.data.cameras.new('seat'); c.sensor_fit = 'VERTICAL'; c.clip_start = .02; eye = bpy.data.objects.new('seat', c); scene.collection.objects.link(eye); scene.camera = eye
    for m in chosen:
        pressed(m, 1); made = [q for side in ('left', 'right') if side in m and not BARE for q in (mesh('hand', get(m[side]['arm']), H['faces'][side], get(H['uv']), SKIN), mesh('cuff', get(m[side]['cloth']), H['clothFaces'][side], get(m[side]['uv']), COTTON))]
        e = m['eyes']; c.angle = math.radians(e['fov']); eye.location = R(*e['position']); eye.rotation_euler = (Vector(R(*e['target'])) - eye.location).to_track_quat('-Z', 'Y').to_euler(); x, y = e.get('axis', (.5, .5)); w, h = {'tall': (390, 844), 'close': (1400, 875)}.get(m['screen'], (1440, 900)); c.shift_x, c.shift_y = (.5 - x) * w / h, y - .5; px, k = (w, h), size * (1.5 if m['screen'] == 'tall' else 1)
        scene.render.resolution_x, scene.render.resolution_y = (round(q * k) for q in px); scene.render.resolution_percentage = 100; scene.render.filepath = f"{out}/{m['name'].replace('|', '_')}.png"; bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(q) for q in made]; pressed(m, -1)
else:
    # everything within reach of the arms, once; the control under the finger apart, because it moves
    dg = bpy.context.evaluated_depsgraph_get(); V_, P_, own, trees = [], [], [], {}; AREA = [((1.00, -.60, .55), (1.75, .75, 1.10)), ((.60, .10, .60), (1.2, .9, 1.1)), ((.4, -.5, .0), (1.25, .9, .75))]
    def tree(o):
        ev = o.evaluated_get(dg); me = ev.to_mesh(); v = [o.matrix_world @ x.co for x in me.vertices]; p = [q.vertices[:] for q in me.polygons]; ev.to_mesh_clear(); return v, p
    for o in scene.objects:
        if o.type not in ('MESH', 'CURVE') or o.hide_render or o.name.startswith(('floor', 'rug')): continue
        B = [o.matrix_world @ Vector(b) for b in o.bound_box]
        if not any(all(max(b[i] for b in B) > lo[i] and min(b[i] for b in B) < hi[i] for i in range(3)) for lo, hi in AREA): continue
        v, p = tree(o); n = len(V_); V_ += v; P_ += [[i + n for i in q] for q in p]; own += [o.name] * len(p)
        if o.name.startswith(('pad_', 'transport_', 'knob_')): trees[o.name] = BVHTree.FromPolygons(v, p)
    ALL = BVHTree.FromPolygons(V_, P_); rows = []; print('MEASURE', len(own), 'faces,', len(chosen), 'moments')
    for m in chosen:
        name, t, side_ = (m['name'].split('|') + ['', ''])[:3]; q = next((p for p in m['press'] if p['name'] == name), {'name': '', 'depth': 0}); row = dict(name=name, t=t, side=side_, depth=round(q['depth'] * 1000, 2)); near = {}
        for side in ('left', 'right'):
            if side not in m or side_ in ('left', 'right') and side != side_: continue      # the other hand rests, and rest is a moment of its own
            hand = get(m[side]['arm']).reshape(-1, 3); used = np.unique(np.array(H['faces'][side])); cl = get(m[side]['cloth']).reshape(-1, 3)
            for kind, pts in (('skin', hand[used]), ('cloth', cl)):
                for x in pts[pts[:, 1] < .92].tolist():      # nothing within reach of a hand is higher
                    p = Vector(R(*x)); h = ALL.find_nearest(p, .05)
                    if h[0] is None: continue
                    n = own[h[2]]; d = -h[3] if h[1].dot(p - h[0]) < 0 and h[3] < .014 else h[3]; k = (side, kind, n)
                    if d < near.get(k, 9): near[k] = d
            if name in trees and q['name']:      # the finger and its own control, both where they are in this moment
                up = bpy.data.objects[name].matrix_world.to_3x3() @ Vector((0, 0, 1)); top = max(up.dot(bpy.data.objects[name].matrix_world @ v.co) for v in bpy.data.objects[name].data.vertices); row['tip'] = round(1000 * (min(up.dot(Vector(R(*x))) for x in hand[used].tolist()) - top), 2)
        row['near'] = sorted(((round(1000 * d, 1), *k) for k, d in near.items()), key=lambda r: r[0])[:9]; rows.append(row)
    json.dump(rows, open(out + '/measure.json', 'w')); print('MEASURED', len(rows))

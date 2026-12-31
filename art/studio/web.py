"""The whole room for the browser: joins what never moves, gives it a second set of texture coordinates, bakes the light and writes plain GLB files. pack.mjs and light.mjs finish them.

  STUDIO_LITE=1 Blender -b --factory-startup --python web.py -- <raw folder> <night|neon|day> <light map px> <samples> [only,these,groups]
  STUDIO_LITE=1 ... -- <raw folder> model            first: the GLB files and the light's coordinates
  STUDIO_LITE=1 ... -- <raw folder> encode           the maps again, without baking

Groups: shell (walls, floor, ceiling, window), desk (all on and round the desk), rest (furniture, rug, records), and the pieces with files of their own: crt, deck, monitor_l, monitor_r.
`night` is the night without the neon, `neon` is the neon's light alone, to be added to it, `day` holds everything. What moves (records, sleeves, tonearm, platter, the CRT's knobs, the
STOLEY-01's keys and knobs) throws no shadow in any of them. The same script and the same random numbers make the same coordinates every time, so maps and models fit."""
import os, sys, json, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room, shell
from studio.export import Palette, bsdf, textured, look
assert LITE, 'run with STUDIO_LITE=1'

a = argv = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(a[0]); MODE = a[1]; os.makedirs(OUT, exist_ok=True); T0 = time.time(); log = lambda *q: print('[web %s %.0fs]' % (MODE, time.time() - T0), *q, flush=True)
from scene.denoise import denoise
import zlib, struct
TOP = lambda g, m: 9 if m == 'neon' else (1.6 if m == 'night' else 3.2) if g == 'shell' else 6                                  # brighter than this is cut off, or the dark walls would be left with a dozen steps: they came out in blocks
def png(path, q):
    h, w = q.shape[:2]; c = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + c(b'IDAT', zlib.compress(np.hstack([np.zeros((h, 1), np.uint8), q.reshape(h, -1)]).tobytes(), 6)) + c(b'IEND', b''))
def encode(q, g, mode):
    """Linear light -> 8 bit sRGB and the number to multiply it with."""
    lit = q.max(2)[q.max(2) > 1e-4]; k = float(np.clip(np.percentile(lit, 99.97 if (g, mode) == ('shell', 'neon') else 99.7) if lit.size else 1, .02, TOP(g, mode))); q = np.maximum(q, 0) / np.maximum(q.max(2, keepdims=True) / k, 1) / k; q = np.where(q <= .0031308, q * 12.92, 1.055 * q ** (1 / 2.4) - .055)
    png(f'{OUT}/light_{g}_{mode}.png', (q * 255 + np.random.default_rng(1).random(q.shape[:2])[..., None]).clip(0, 255).astype(np.uint8)); json.dump(dict(scale=round(k, 4)), open(f'{OUT}/light_{g}_{mode}.json', 'w')); log(g, mode, 'scale %.3f, cut off %.2f%%' % (k, (lit > k).mean() * 100))
if MODE == 'encode':                                                      # the maps again from the denoised light, without baking
    for f in sorted(os.listdir(OUT)):
        if f.startswith('dn_') and f.endswith('_out.exr'): i = bpy.data.images.load(f'{OUT}/{f}'); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); encode(q.reshape(h, w, 4)[..., :3], *f[3:-8].rsplit('_', 1))
    sys.exit(0)

room.build(MODE != 'day'); bpy.context.view_layer.update(); D = bpy.data.objects; AT = room.places(); under = lambda n: {o.name for o in D[n].children_recursive if o.type == 'MESH'}
import studio.export as E
from studio.table import lite; TABLE = lite.build(OUT, MODE == 'model')      # the DJ console with shelf, photo, crate and bag: a file and a light map of its own, table.glb. Nothing of it may go into room.glb
E.setup(OUT); own = set(lite.LIVE) | {n for r in ('turntable',) for n in under(r)} | {'tv_screen'} | {o.name for r in D if r.name.startswith('sleeve_') and r.type == 'EMPTY' for o in r.children_recursive}
MOVES = {o.name for r in ('tt_tonearm', 'tt_record') for o in D[r].children_recursive} | {o.name for r in D if r.name.startswith('sleeve_') for o in r.children_recursive}      # what leaves its place. Platter, knobs and keys only turn or sink a little where they are
machine = under('stoley01')

import shutil; 'st_crt' in MATS and shutil.copy(next(n.image.filepath for n in MATS['st_crt'].node_tree.nodes if n.type == 'TEX_IMAGE'), OUT + '/crt-still.png')      # for proof.mjs: the page plays its film there
if MODE == 'crt': sys.exit(0)

# ------------------------------------------------------------------ materials that keep a picture. One picture for all colours of a kind: the colour is in the vertices
WHITE_ = (1, 1, 1)
def small(path, w, h=None): i = pixels(path); H, W = i.shape[:2]; h = h or round(w * H / W); y, x = (np.linspace(0, n, m + 1).astype(int) for n, m in ((H, h), (W, w))); return np.add.reduceat(np.add.reduceat(i, y[:-1], 0), x[:-1], 1) / (np.diff(y)[:, None, None] * np.diff(x)[None, :, None])
def web(name, col, nor=None, k=1.0, rough=.9, roughtex=None, tint=True, emit=0.0):
    """A material the glTF exporter understands: picture times vertex colour."""
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; b = bsdf(m); T = lambda p, data=False: (lambda n: (setattr(n, 'image', img(p, data)), n)[1])(t.nodes.new('ShaderNodeTexImage')); c = T(col)
    if tint: v = t.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Color'; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; t.links.new(c.outputs[0], x.inputs[6]); t.links.new(v.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    elif emit: t.links.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    else: t.links.new(c.outputs[0], b.inputs['Base Color'])
    if nor: n = t.nodes.new('ShaderNodeNormalMap'); n.inputs[0].default_value = k; t.links.new(T(nor, True).outputs[0], n.inputs[1]); t.links.new(n.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    if roughtex: q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(T(roughtex, True).outputs[0], q.inputs[0]); t.links.new(q.outputs[1], b.inputs['Roughness'])
    return m
pic = lambda m, k=0: [n.image.filepath for n in MATS[m].node_tree.nodes if n.type == 'TEX_IMAGE'][k]
def grey(name, src, n):
    """A cloth without its colour: the colour's mean goes into the vertices."""
    q = to_linear(small(src, n)); mean = q.reshape(-1, 3).mean(0); L = q.mean(2) / q.mean(); return paint(name, np.repeat((L * .5)[..., None], 3, 2)), tuple(mean / .5)
def tile(name, src, n, data=False): return paint(name, small(src, n, n), False)
TX = C + 'tex/'; wool, _ = grey('web_wool', pic('st_wool_green'), 1024); canvas, olive = grey('web_canvas', pic('st_canvas'), 512); mean = lambda p: tuple(to_linear(small(p, 64)).reshape(-1, 3).mean(0) / .5)
W_ = dict(plaster=web('room_plaster', tile('web_plaster', pic('st_plaster'), 1024), tile('web_plaster_nor', pic('st_plaster', 1), 1024), 1.0, .9, tint=False),
          floor=web('room_floor', tile('web_oak', TX + 'studio/oak_veneer_01/diffuse.jpg', 1024), tile('web_oak_nor', TX + 'studio/oak_veneer_01/nor_gl.jpg', 1024), .55, roughtex=tile('web_oak_arm', TX + 'studio/oak_veneer_01/arm.jpg', 512)),
          walnut=web('room_walnut', tile('web_walnut', TX + 'walnut_veneer/diffuse.jpg', 1024), tile('web_walnut_nor', TX + 'walnut_veneer/nor_gl.jpg', 1024), .5, roughtex=tile('web_walnut_arm', TX + 'walnut_veneer/arm.jpg', 512)),
          wool=web('room_wool', wool, tile('web_wool_nor', TX + 'studio/poly_wool_herringbone/nor_gl.jpg', 1024), 1.6, .96), canvas=web('room_canvas', canvas, tile('web_canvas_nor', TX + 'studio/hessian_380/nor_gl.jpg', 512), .9, .95),
          rug=web('room_rug', paint('web_rug', small(pic('st_rug'), 1024), False), paint('web_rug_nor', small(pic('st_rug', 1), 1024), False), 1.0, .97, tint=False))
# prints: four pictures on one sheet, 2 x 2 fields of 512
sheet = np.zeros((1024, 1024, 3)); FIELD = {}
for i, n in enumerate(('', '', '', 'st_page')):                             # the covers are in the table's own picture
    if n in MATS: x, y = i % 2 * 512, i // 2 * 512; sheet[y:y + 512, x:x + 512] = small(pic(n), 512, 512); FIELD[n] = (x / 1024, y / 1024)
W_['prints'] = web('room_prints', paint('web_prints', sheet, False), rough=.5, tint=False); W_['photo'] = web('room_photo', paint('web_photo', small(pic('st_photo_pinnacle'), 1280), False), rough=.32, tint=False)
KIND = {'st_plaster': ('plaster', WHITE_), 'st_walnut': ('walnut', (.62, .60, .62)), 'walnut': ('walnut', (.36, .235, .145)), 'st_wool': ('wool', mean(pic('st_wool'))), 'st_wool_rust': ('wool', mean(pic('st_wool_rust'))), 'st_wool_green': ('wool', mean(pic('st_wool_green'))), 'st_canvas': ('canvas', olive), 'st_rug': ('rug', WHITE_), 'st_photo_pinnacle': ('photo', WHITE_)}
MATS['outside'].name = 'outside_picture'; W_['outside'] = web('outside', next(n.image.filepath for n in MATS['outside'].node_tree.nodes if n.type == 'TEX_IMAGE'), tint=False, emit=1.0 if MODE != 'day' else 1.75, rough=1); 'st_display' in MATS and W_.__setitem__('display', web('room_display', paint('web_display', small(pic('st_display'), 1024), False), tint=False, emit=next(n for n in MATS['st_display'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value, rough=.28))
W_['table'] = lite.MAT['table_atlas']; KIND |= {'outside': ('outside', WHITE_), 'st_display': ('display', WHITE_), 'table_atlas': ('table', WHITE_)}
KIND |= {f'st_board_{i}': ('floor', tuple(next(n for n in MATS[f'st_board_{i}'].node_tree.nodes if n.type == 'MIX').inputs[7].default_value[:3])) for i in range(5)} | {n: ('prints', WHITE_) for n in FIELD}
def flat(m):
    """Colour and roughness of a material whose picture is left out: the mean of what is wired to its colour, times its tint."""
    c, *rest = look(m), ; l = bsdf(m).inputs['Base Color'].links; todo, tex, tint = [l[0].from_node] if l else [], None, (1, 1, 1)
    while todo:
        n = todo.pop()
        if n.type == 'TEX_IMAGE': tex = tex or n
        if n.type == 'MIX': tint = [q for q in n.inputs[7].default_value[:3]] if not n.inputs[7].links else tint
        todo += [k.from_node for q in n.inputs for k in q.links]
    return (*(round(float(q), 4) for q in to_linear(small(tex.image.filepath, 8)).reshape(-1, 3).mean(0) * np.array(tint)), .7, 0.0, 0.0, 0.0, 0.0) if tex else c

# ------------------------------------------------------------------ groups
BIG = ('shell', 'desk', 'rest', 'table')
SHELL = ('wall_', 'floor_', 'ceiling', 'skirting', 'window_s', 'window_p', 'window_c', 'socket', 'ac_', 'hk_', 'cable_sign', 'sign_box')
DESK = ('desk_', 'bridge_', 'rack_', 'dis_', 'dl_', 'kb_', 'mouse', 'kc_', 'hp_', 'nb_', 'mug', 'cable_')
AWAY = ('wall_front', 'door_', 'floor_under', 'cr_lp_back', 'ak_', 'ap_', 'at_', 'cable_speaker', 'cable_display', 'cable_mains', 'cable_keys', 'cable_interface', 'cable_crt', 'ch_', 'display_picture', 'dp_', 'fc_', 'gn_', 'hd_', 'la_', 'lk_', 'mouse', 'mug', 'nb_', 'rk_', 'tv_', 'ua_', 'vu_')                # behind every camera: they throw light back in the bake, and stay out of the file
ALONE = {'outside': 'outside', 'window_pane': 'glass', 'pl_strip': 'glow_picture'}      # no light map: they shine, or are seen through
TEXELS = lambda n, c: .35 if n.startswith('wall_left') else .45 if n.startswith('ceiling') else .5 if n.startswith(('floor', 'wall_right')) and c.y < -.9 else 1.35 if n.startswith(('wall_back', 'rug', 'desk_top')) else 1
def group(n): return next((v for k, v in ALONE.items() if n.startswith(k)), None) or ('' if n.startswith(AWAY) else 'table' if n in TABLE else 'desk' if n.startswith(DESK) and not n.startswith(SHELL) else 'shell' if n.startswith(SHELL) else 'rest')
G_ = {}
for o in [o for o in D if o.type == 'MESH' and o.name not in own | machine and not o.name.startswith(('nf_', 'neon_')) and not o.hide_render]:
    g = group(o.name)
    if g: G_.setdefault(g, []).append(o)
    if o.name.startswith(('cable_sign', 'sign_box')): G_[g].remove(o)     # they are in neon.glb
tris = lambda o: sum(len(p.vertices) - 2 for p in o.evaluated_get(E.dg).to_mesh().polygons); log({k: (len(v), sum(map(tris, v))) for k, v in G_.items()})
if MODE == 'model':
    for k, v in G_.items(): t = {}; [t.__setitem__(o.name.split('.')[0].rstrip('0123456789_'), t.get(o.name.split('.')[0].rstrip('0123456789_'), 0) + tris(o)) for o in v]; log(k, sorted(t.items(), key=lambda q: -q[1])[:14])
pal = Palette('room'); seams = []
def gather(name, obs):
    """One mesh in the room's own axes, with the web's materials, the colours in the vertices, and how fine its light has to be."""
    mats, parts = [], []
    for o in obs: o.name = 'src_' + o.name if o.name == name or o.name.startswith(name + '.') else o.name
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(E.dg)); me.transform(o.matrix_world); slots = [s.material for s in o.material_slots]; layer = me.uv_layers.active or me.uv_layers.new(name='UVMap'); layer.name = 'UVMap'
        for l in [l for l in me.uv_layers if l.name != 'UVMap']: me.uv_layers.remove(l)
        layer = me.uv_layers['UVMap']; col = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER') if 'Color' not in me.color_attributes else me.color_attributes['Color']; fine = me.attributes.new('fine', 'FLOAT', 'FACE'); index = []
        for p in me.polygons:
            m = slots[min(p.material_index, len(slots) - 1)]; tint = WHITE_
            if m.name in KIND: k, tint = KIND[m.name]; w = W_[k]
            elif name in ALONE.values(): w = m
            else:
                c = pal.uv(flat(m) if textured(m) else look(m)); w = pal.m
                for i in p.loop_indices: layer.data[i].uv = c
            if m.name in FIELD:
                for i in p.loop_indices: u = layer.data[i].uv; layer.data[i].uv = (FIELD[m.name][0] + min(max(u.x, .004), .996) / 2, FIELD[m.name][1] + min(max(u.y, .004), .996) / 2)
            for i in p.loop_indices: col.data[i].color = (*tint, 1)
            fine.data[p.index].value = .05 if o.name.startswith('lp_') and p.area > .02 else .12 if o.name.startswith(('rs_lp', 'cr_lp')) and p.area > .02 and m.name not in FIELD else 2.2 if o.name.startswith(('rs_lp', 'cr_lp')) and m.name not in FIELD else 1.6 if o.name.startswith(('kc_', 'kb_', 'rack_', 'fc_')) else TEXELS(o.name, p.center)      # of a shelved cover only the edge is seen
            if w not in mats: mats.append(w)
            index.append(mats.index(w))
        me.color_attributes.active_color = col; q = bpy.data.objects.new('part', me); COL.objects.link(q); parts.append((q, index))
    for q, index in parts: q.data.materials.clear(); [q.data.materials.append(m) for m in mats]; q.data.polygons.foreach_set('material_index', index)
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q, _ in parts]; bpy.context.view_layer.objects.active = parts[0][0]; len(parts) > 1 and bpy.ops.object.join(); j = bpy.context.view_layer.objects.active; j.name = j.data.name = name; return j
def second_uv(o, margin=.0016):
    """Coordinates for the light: every face once, islands in proportion to `fine`."""
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; lm = o.data.uv_layers.new(name='Lightmap'); o.data.uv_layers.active = lm
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); f = o.data.attributes.get('fine')
    if f:
        uv = o.data.uv_layers['Lightmap'].data
        for p in o.data.polygons:
            k = f.data[p.index].value
            for i in p.loop_indices: uv[i].uv = uv[i].uv * k
        o.data.attributes.remove(o.data.attributes['fine'])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale() if not f else None; bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin); bpy.ops.object.mode_set(mode='OBJECT'); o.data.uv_layers.active = o.data.uv_layers['UVMap']; o.data.uv_layers['UVMap'].active_render = True

def eyes():
    """Where a camera can be on its way through the room: every view, between any two of them, a little to all sides, and where the eyes are while a record is changed."""
    from studio import cams
    S_ = np.array(cams.SEAT) + np.array([(0, 0, 0)] + [(x, y, z) for z in (-.06, .06) for x, y in ((.12, 0), (-.12, 0), (0, .12), (0, -.12))])      # first: whoever sits in the chair, and leans
    here = np.array((-.36, .62, 1.62)); S_ = np.vstack([S_, [here + (x, y, z) for x in (-.5, -.25, 0, .25, .5) for y, z in ((0, 0), (.12, -.08))], [here + (np.array(cams.SEAT) - here) * t for t in (.25, .5, .75)]])      # then: whoever stands at the machines, and the way there
    R = np.random.default_rng(3); E_ = []
    for k in ('wide', 'tall'):
        P = [np.array(v[k][0]) for v in cams.VIEWS.values()]; E_ += P + [p + R.uniform(-.25, .25, 3) for p in P for _ in range(3)] + [p + (q - p) * t + R.uniform(-.25, .25, 3) for i, p in enumerate(P) for q in P[i + 1:] for t in (.3, .7)]
    E_ = np.array(E_ + [np.array(v[0]) for v in cams.NEAR] + [np.array(q) for q in ((-1.065, 1.24, 1.24), (-.745, 1.06, 1.65), (-.745, .84, 1.76), (-.62, .86, 1.70), (-.87, .82, 1.72))] + [R.uniform((-1.2, .85, 1.1), (.15, 1.4, 1.5)) for _ in range(20)] + [R.uniform((-.66, -1.2, 1.25), (-.06, .3, 1.7)) for _ in range(20)]); W_ = [np.array(q).tolist() for k in ('wide', 'tall') for t in (.15, .3, .42) for q in [np.array(cams.ROOM[k][0]) * (1 - t) + np.array(cams.GLASS) * t]]; E_ = np.vstack([E_, W_]); return np.vstack([S_, E_[R.permutation(len(E_))]])
def sides(me, tree, E_):
    """For every face: 1 if its front can be seen, plus 2 if its back can. A browser draws fronts only, Blender both: an open sheet, or one that was made inside out, would be missing."""
    out = np.zeros(len(me.polygons), int)
    for p in me.polygons:
        c, n = p.center, p.normal; d = (E_ - np.array(c)) @ np.array(n); V_ = [me.vertices[i].co for i in p.vertices]; hit = lambda q, e: tree.ray_cast(q, e - q, (e - q).length)[0] is not None
        spots = [c] + [v.lerp(c, .12) for v in V_] + ([a.lerp(b, t).lerp(c, u) for a, b in zip(V_, V_[1:] + V_[:1]) for t in (.25, .5, .75) for u in (.015, .1, .5)] + [v.lerp(c, .015) for v in V_] if p.area > .02 else [])
        out[p.index] = any(not hit(q + n * 4e-4, Vector(e)) for e in E_[d > 0] for q in spots) + 2 * any(not hit(c - n * 4e-4, Vector(e)) for e in E_[d < 0][:40])
    return out
def bvh(obs):
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in obs: k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[k + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
def turn(o, side, drop=True):
    """Turns round what is seen from behind only, gives a back to what is seen from both sides, and takes out what is never seen; that comes back as an object of its own, which throws its shadow in the bake."""
    b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); F = list(b.faces); both = [f for f, k in zip(F, side) if k == 3]; bmesh.ops.reverse_faces(b, faces=[f for f, k in zip(F, side) if k == 2])
    if both:
        new = [g for g in bmesh.ops.duplicate(b, geom=both)['geom'] if isinstance(g, bmesh.types.BMFace)]; bmesh.ops.reverse_faces(b, faces=new); b.normal_update()
        for v in {v for f in new for v in f.verts}: v.co += v.normal * 4e-4
    gone = [f for f, k in zip(F, side) if k == 0]; h = None
    if gone and drop:
        h = o.copy(); h.data = o.data.copy(); h.name = 'unseen_' + o.name; COL.objects.link(h); q = bmesh.new(); q.from_mesh(h.data); q.faces.ensure_lookup_table(); bmesh.ops.delete(q, geom=[f for f, k in zip(list(q.faces), side) if k], context='FACES'); q.to_mesh(h.data); q.free(); bmesh.ops.delete(b, geom=gone, context='FACES')
    b.to_mesh(o.data); b.free(); return h
def keep(name, o):
    """The light's coordinates are made once, by `model`; every bake takes those."""
    f = f'{OUT}/uv_{name}.npy'; q = np.empty(len(o.data.loops) * 2, np.float32)
    if MODE == 'model': lite.charts(o, .004 if name == 'deck' else .0016) if 'lightat' in o.data.attributes else second_uv(o, .004) if name in ('crt', 'deck', 'monitor') else second_uv(o); o.data.uv_layers['Lightmap'].data.foreach_get('uv', q); np.save(f, q)
    else:
        z = np.load(f); assert len(z) == len(q), f'{name}: the model has changed, run `model` again'; l = o.data.uv_layers.new(name='Lightmap'); l.data.foreach_set('uv', z)
        for k in ('fine', 'lightat'):
            if k in o.data.attributes: o.data.attributes.remove(o.data.attributes[k])

# ------------------------------------------------------------------ the pieces with files of their own
BAKE, EYES = {}, eyes()
def pieces(piece, made):
    for o in list(made):
        if o.name.split('.')[0] in ('static_tv', 'static_deck', 'monitor') and o.type == 'MESH':
            if piece == 'monitor':
                A_ = [AT[k] for k in ('monitor_l', 'monitor_r')]; near = np.array([tuple(m.inverted() @ Vector(e)) for m in A_ for e in EYES]); q = sides(o.data, bvh([o]), near); log(piece, 'inside out %d, open %d' % ((q == 2).sum(), (q == 3).sum())); turn(o, q, False)
            keep(piece, o)
            for k in (('monitor_l', 'monitor_r') if piece == 'monitor' else (piece,)):
                M = AT[k] if piece == 'monitor' else o.matrix_world if piece == 'deck' else AT['crt'] @ o.matrix_world; c = bpy.data.objects.new('bake_' + k, o.data.copy()); COL.objects.link(c); c.matrix_world = M.copy(); BAKE[k] = c
E.hook = pieces; E.FILES = MODE == 'model'; lamp = D['tv_screen'].copy(); lamp.data = D['tv_screen'].data.copy(); COL.objects.link(lamp); lamp.matrix_world = D['tv_screen'].matrix_world.copy(); lamp.parent = None; lamp.matrix_world = D['tv_screen'].matrix_world.copy(); lamp.name = 'screen_light'
for w in ('neon', 'deck'): getattr(E, w)()
pane = bpy.data.materials.new('room_glass'); pane.use_nodes = True; q = bsdf(pane); q.inputs['Base Color'].default_value = (.02, .025, .025, 1); q.inputs['Roughness'].default_value = .03; q.inputs['Alpha'].default_value = .08
S = {g: gather('room_' + g if g not in ALONE.values() else g, obs) for g, obs in G_.items()}
if MODE == 'model':
    tree = bvh([o for o in list(S.values()) + list(BAKE.values()) if o.name != 'glass']); SIDE = {g: sides(S[g].data, tree, EYES) for g in BIG}; np.savez(f'{OUT}/sides.npz', **SIDE)
    for g, v in SIDE.items(): log(g, 'of %d faces %d never seen, %d inside out, %d open' % (len(v), *((v == k).sum() for k in (0, 2, 3))))
else: SIDE = np.load(f'{OUT}/sides.npz')
for g in BIG:
    h = turn(S[g], SIDE[g]); keep(g, S[g]); BAKE[g] = S[g]
    if MODE == 'model' and h: D.remove(h)
pal.done(); S['glass'].data.materials.clear(); S['glass'].data.materials.append(pane)
for g, n in (('glow_picture', 'lamp_picture'),): m = S[g].data.materials[0].copy(); m.name = n; S[g].data.materials.clear(); S[g].data.materials.append(m)
for g in BIG: me = S[g].data; me.calc_loop_triangles(); uv = me.uv_layers['Lightmap'].data; used = sum(abs((uv[t.loops[1]].uv - uv[t.loops[0]].uv).cross(uv[t.loops[2]].uv - uv[t.loops[0]].uv)) / 2 for t in me.loop_triangles); log(g, 'covers %.0f%% of its map, %.0f points a metre at 2048' % (used * 100, 2048 * (used / sum(p.area for p in me.polygons)) ** .5))
log('coordinates', {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in S.items()}, len(pal.cells), 'palette cells')
if MODE == 'model':
    for o in S.values():
        if o.name in ALONE.values() and 'Color' in o.data.color_attributes: o.data.color_attributes.remove(o.data.color_attributes['Color'])
    own_ = [S['table'], lite.split(S['table']), S['glow_picture'], *(D[n] for n in lite.LIVE)]
    for name, obs in (('table', own_), ('room', [o for o in S.values() if o not in own_])): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_image_format='AUTO', export_vertex_color='MATERIAL', export_all_vertex_colors=False); log('WROTE', name, os.path.getsize(f'{OUT}/{name}.glb') // 1024, 'KB raw')
    sys.exit(0)

# ------------------------------------------------------------------ the light
PX, SPP = int(a[2]), int(a[3]); ONLY = a[4].split(',') if len(a) > 4 else list(BAKE); SIZE = dict(crt=.5, deck=.25, table=.75, monitor_l=.25, monitor_r=.25)
for g, obs in G_.items():
    for o in list(obs):
        if g not in ALONE.values(): D.remove(o)                           # the joined mesh stands in its place
for g in ALONE.values():
    if g in S: S[g].hide_render = True
for n in own:
    if n in D and n not in MOVES and D[n].name != 'screen_light' and not any(q and q.name in ('tt_platter', 'tv_knob_power', 'tv_knob_channel', 'tv_knob_volume') for q in (D[n].parent, D[n].parent and D[n].parent.parent)): D.remove(D[n])
for o in [o for o in D if o.name.startswith('nf_')]: D.remove(o)
for n in MOVES: D[n].hide_render = True
gpu(f'studio light {MODE} {PX}px')
def pano(name, where, w, spp):
    """The room all round, its middle at +x, where three.js looks for it."""
    c = bpy.data.cameras.new('pano'); c.type = 'PANO'; (c if hasattr(c, 'panorama_type') else c.cycles).panorama_type = 'EQUIRECTANGULAR'; o = link(D.new(name, c)); o.location = where; o.rotation_euler = (math.pi / 2, 0, -math.pi / 2); scene.camera = o; r = scene.render; r.resolution_x, r.resolution_y = w, w // 2; r.image_settings.file_format = 'HDR'; r.filepath = f'{OUT}/{name}.hdr'; scene.cycles.samples = spp; bpy.ops.render.render(write_still=True); D.remove(o); r.image_settings.file_format = 'PNG'
    i = bpy.data.images.load(f'{OUT}/{name}.hdr', check_existing=False); q = np.empty(w * (w // 2) * 4, np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(w // 2, w, 4)[..., :3]
if MODE in ('night', 'day') and len(a) < 5:
    seat = [o for o in D if o.name.startswith('ch_')]; [setattr(o, 'hide_render', True) for o in seat]; pano('room-' + MODE, (.35, .35, 1.25), 256, 256); B = {}      # without the chair: it stands right there
    for k, p in dict(sleeves=(-.36, 1.70, 1.45), deck=(-.795, 1.62, 1.05), instrument=(1.35, .01, 1.05), crt=(1.0, 1.35, .85)).items():
        q = pano('b', p, 64, 128); t = (np.arange(32) + .5) / 32 * math.pi; up = -np.cos(t)[:, None, None]; w = np.sin(t)[:, None, None]; f = lambda s: [round(float(c), 4) for c in (q * np.maximum(0, up * s) * w).sum((0, 1)) / (np.maximum(0, up * s) * w).sum() / 64]; B[k] = dict(up=f(1), down=f(-1))      # light that arrives from above and from below, without the lamps themselves, as irradiance / pi
    json.dump(B, open(f'{OUT}/bounce_{MODE}.json', 'w')); log('bounce', B); [setattr(o, 'hide_render', False) for o in seat]
[D.remove(o) for o in list(D) if o.type == 'LIGHT' and o.light_linking.receiver_collection]      # lamps for one piece alone (desk/web.py has them): a bake does not know light linking, they would light the whole room
glass_ = MATS['st_neon'] if 'st_neon' in MATS and MATS['st_neon'].name in bpy.data.materials else bpy.data.materials['neon_glass']
if MODE == 'night':
    [D.remove(o) for o in list(D) if o.type == 'LIGHT' and o.name.startswith('L_neon')]; bsdf(glass_).inputs['Emission Strength'].default_value = 0
if MODE == 'neon':
    [D.remove(o) for o in list(D) if o.type == 'LIGHT' and not o.name.startswith('L_neon')]
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree and m != glass_ else ()):
            if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = 0
for m in bpy.data.materials:                                              # light only: no relief, and metal as if it were matt
    for n in [n for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == 'BSDF_PRINCIPLED']:
        for k in ('Normal', 'Metallic'):
            for l in list(n.inputs[k].links): m.node_tree.links.remove(l)
        n.inputs['Metallic'].default_value = 0
s = scene.cycles; s.samples = SPP; s.use_adaptive_sampling = False; s.max_bounces = 8; s.diffuse_bounces = 6; s.transparent_max_bounces = 12; s.sample_clamp_indirect = 5
for g in ONLY:
    o = BAKE[g]; n_ = max(32, int(PX * SIZE.get(g, 1))); im = bpy.data.images.new('lm_' + g, n_, n_, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; o.data.uv_layers.active = o.data.uv_layers['Lightmap']; tmp = []; o.hide_render = False
    for m in {m for m in o.data.materials if m}: n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n; tmp.append((m, n))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=max(3, n_ // 256), use_clear=True)
    q = np.empty(n_ * n_ * 4, np.float32); im.pixels.foreach_get(q); np.save(f'{OUT}/raw_{g}_{MODE}.npy', q.reshape(n_, n_, 4)[::-1, :, :3]); [m.node_tree.nodes.remove(n) for m, n in tmp]; log('baked', g, n_, 'mean %.3f max %.2f' % (q.reshape(-1, 4)[:, :3].mean(), q.max()))
for g in ONLY: encode(denoise(np.load(f'{OUT}/raw_{g}_{MODE}.npy'), f'{OUT}/dn_{g}_{MODE}'), g, MODE)
log('done')

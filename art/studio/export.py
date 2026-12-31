"""The room's main pieces as web models, first half: from the approved room to plain GLB files. pack.mjs then compresses them, proof.py shows them beside the originals.

  Blender -b --factory-startup --python export.py -- <folder for the raw files> [crt,neon,monitor,deck]
  STUDIO_NODE=<a checkout with node_modules> node art/studio/pack.mjs <that folder> art/studio/export

Each piece is taken from the whole room, so what is exported is what was approved. crt, neon and monitor have their own origin (placements.json says where they stand);
deck stands in the room's coordinates, like the live corner. Materials without a picture become cells of one small palette per piece, so a piece is one or two draw calls."""
import os, sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room

CELL, GRID, D = 4, 8, bpy.data.objects
def setup(out):
    """Call it when the room stands."""
    global OUT, AT, dg
    OUT = os.path.abspath(out); os.makedirs(OUT, exist_ok=True); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); AT = room.places()
FILES = True
hook = lambda piece, made: None                                           # web.py adds the light map's coordinates here, before a piece is written

# ------------------------------------------------------------------ materials
bsdf = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
textured = lambda m: any(n.type == 'TEX_IMAGE' for n in m.node_tree.nodes)
def look(m):
    b = bsdf(m); v = lambda k: b.inputs[k].default_value; e = v('Emission Strength'); return (*(round(c, 5) for c in v('Base Color')[:3]), round(v('Roughness'), 3), round(v('Metallic'), 3), *(round(c * e, 5) for c in v('Emission Color')[:3]))
class Palette:
    """Every plain colour of a piece as one cell of three 32 px pictures: colour, roughness and metal, glow."""
    def __init__(s, name): s.name, s.cells = name, []; s.m = bpy.data.materials.new(name + '_palette')
    def uv(s, c):
        if c not in s.cells: s.cells.append(c); assert len(s.cells) <= GRID * GRID
        i = s.cells.index(c); return ((i % GRID + .5) / GRID, (i // GRID + .5) / GRID)
    def done(s):
        n = CELL * GRID; A = np.zeros((3, n, n, 3)); top = max([max(c[5:]) for c in s.cells] + [0])
        for i, c in enumerate(s.cells): y, x = i // GRID * CELL, i % GRID * CELL; q = np.s_[y:y + CELL, x:x + CELL]; A[0][q] = c[:3]; A[1][q] = (1, c[3], c[4]); A[2][q] = [e / top if top else 0 for e in c[5:]]
        m = s.m; m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; b = bsdf(m); T = []
        for k, (nm, a_, lin) in enumerate((('color', A[0], True), ('orm', A[1], False), ('glow', A[2], True))):
            if k == 2 and not top: continue
            i = t.nodes.new('ShaderNodeTexImage'); i.image = img(paint(f'{s.name}_{nm}', a_, lin), k == 1); i.interpolation = 'Closest'; T.append(i)
        t.links.new(T[0].outputs[0], b.inputs['Base Color']); q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(T[1].outputs[0], q.inputs[0]); t.links.new(q.outputs[1], b.inputs['Roughness']); t.links.new(q.outputs[2], b.inputs['Metallic'])
        if top: t.links.new(T[2].outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = top

made = set()
def join(name, obs, M, pal, parent=None, keep=(), flat=None):
    """obs as one mesh in the space of M. A material without a picture goes into the palette unless it is in keep. flat(face middle in uv) gives the look of a face whose picture is an atlas of plain colours."""
    mats, parts = [], []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(M.inverted() @ o.matrix_world); slots = [s.material for s in o.material_slots] or [None]; index = []; layer = me.uv_layers.new(name='tmp') if not me.uv_layers else me.uv_layers.active; layer.name = 'UVMap'
        for p in me.polygons:
            m = slots[min(p.material_index, len(slots) - 1)]
            if textured(m) and flat: c = pal.uv(flat(m, sum((Vector(layer.data[i].uv) for i in p.loop_indices), Vector((0, 0))) / len(p.loop_indices))); m = pal.m; [setattr(layer.data[i], 'uv', c) for i in p.loop_indices]
            elif not textured(m) and m.name not in keep: c = pal.uv(look(m)); m = pal.m; [setattr(layer.data[i], 'uv', c) for i in p.loop_indices]
            if m not in mats: mats.append(m)
            index.append(mats.index(m))
        o2 = bpy.data.objects.new('part', me); COL.objects.link(o2); parts.append((o2, index))
    for o2, index in parts: o2.data.materials.clear(); [o2.data.materials.append(m) for m in mats]; o2.data.polygons.foreach_set('material_index', index)      # clearing the list resets the faces, so they come last
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o, _ in parts]; bpy.context.view_layer.objects.active = parts[0][0]
    if len(parts) > 1: bpy.ops.object.join()
    j = bpy.context.view_layer.objects.active; j.name = name; j.data.name = name; j.parent = parent; j.matrix_parent_inverse = Matrix(); j.matrix_basis = Matrix(); made.add(j); return j
def node(name, M, parent=None): e = bpy.data.objects.new('new_' + name, None); COL.objects.link(e); e.parent = parent; e.matrix_basis = M; made.add(e); return e
def plain(m, name, color, rough=.5, **k): q = mat(name, color=color, rough=rough, **k); return q

def write(piece, pal):
    """Only what was made for this piece, under its final names."""
    hook(piece, made); pal and pal.done(); bpy.context.view_layer.update(); old = [o for o in D if o not in made]; names = {o.name.replace('new_', '').split('.')[0]: o for o in made if o.type == 'EMPTY'}
    for o in old:
        if o.name in names or any(o.name == q.name.split('.')[0] for q in made): o.name = 'was_' + o.name
    for n, o in names.items(): o.name = n
    for o in made: o.name = o.name.split('.')[0]
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in made]; f = f'{OUT}/{piece}.glb'
    FILES and bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_image_format='AUTO', export_extras=False); FILES and print('WROTE', piece, os.path.getsize(f) // 1024, 'KB raw,', len(pal.cells) if pal else 0, 'palette cells', sorted(o.name for o in made))
    for o in list(made): bpy.data.objects.remove(o)
    made.clear()
    for o in D:
        if o.name.startswith('was_'): o.name = o.name[4:]

kids = lambda o: [c for c in o.children_recursive if c.type == 'MESH']
def crt():
    pal = Palette('crt'); M = AT['crt']; t = D['tv']; r = node('tv', M.inverted() @ t.matrix_world); own = {}; still = {'tv_screen'}
    for k in ('tv_knob_power', 'tv_knob_channel', 'tv_knob_volume'): own[k] = kids(D[k]); still |= {o.name for o in own[k]}
    join('static_tv', [o for o in kids(t) if o.name not in still], t.matrix_world, pal, r, ('tv_glass',))
    for k, obs in own.items(): join(k + '_mesh', obs, D[k].matrix_world, pal, node(k, t.matrix_world.inverted() @ D[k].matrix_world, r))
    s = D['tv_screen']; s.data.materials.clear(); s.data.materials.append(plain(None, 'tv_screen', (.01, .012, .011), .1)); join('tv_screen', [s], t.matrix_world, pal, r, ('tv_screen',)); write('crt', pal)
def neon():
    pal = Palette('neon'); M = AT['neon']; r = node('neon', Matrix()); g = D['neon_tubes']; g.data.materials[0].name = 'neon_glass'; join('neon_glass_mesh', [g], M, pal, r, ('neon_glass',)); cache = {}
    def atlas(m, uv):                                                     # the black ends and glass stand-offs take their colour from the games atlas
        for k, p in (('c', 'props'), ('r', 'rough')):
            if k not in cache: cache[k] = pixels(f'{C}gen/games/{p}.png')
        a = cache['c']; h, w = a.shape[:2]; c = to_linear(a[int(uv.y % 1 * h) % h, int(uv.x % 1 * w) % w]); b = cache['r']; h, w = b.shape[:2]; return (*(round(float(q), 4) for q in c), round(float(b[int(uv.y % 1 * h) % h, int(uv.x % 1 * w) % w, 1]), 2), 0.0, 0.0, 0.0, 0.0)
    join('neon_mounts', [D['neon_ends']], M, pal, r, flat=atlas); join('neon_lead', [D['cable_sign'], D['sign_box']], M, pal, r); write('neon', pal)
def monitor():
    pal = Palette('monitor'); M, N = AT['monitor_l'], AT['monitor_r']; mid = lambda o: o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8); obs = [o for o in D if o.type == 'MESH' and o.name.startswith('nf_') and (mid(o) - M.translation).length < (mid(o) - N.translation).length]
    join('monitor', obs, M, pal); write('monitor', pal)
def deck():
    pal = Palette('deck'); t = D['turntable']; W = lambda o: o.matrix_world.copy(); r = node('turntable', W(t)); p, a_, s = D['tt_platter'], D['tt_tonearm'], D['tt_record']; pk, ak, sk = ({o.name for o in kids(q)} for q in (p, a_, s)); pp = node('tt_platter', W(t).inverted() @ W(p), r)
    join('static_deck', [o for o in kids(t) if o.name not in pk | ak], W(t), pal, r); join('tt_platter_mesh', [o for o in kids(p) if o.name not in sk], W(p), pal, pp); join('tt_tonearm_mesh', kids(a_), W(a_), pal, node('tt_tonearm', W(t).inverted() @ W(a_), r)); ss = node('tt_record', W(p).inverted() @ W(s), pp); disc = label = None
    for rec in [o for o in s.children if o.name.startswith('record_')]:   # seven discs, one mesh
        n = rec.name[7:]; e = node(rec.name, W(s).inverted() @ W(rec), ss); d, l = D['disc_' + n], D['label_' + n]
        for o, q, first in ((d, 'disc_', disc), (l, 'label_', label)):
            if first is None:
                j = join(q + n, [o], W(rec), pal, e, ('vinyl',))
                if q == 'disc_': disc = j
                else: label = j
            else: j = bpy.data.objects.new(q + n, first.data); COL.objects.link(j); j.parent = e; made.add(j)
    write('deck', pal)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; room.build(True); setup(a[0])
    json.dump({k: yup(M) for k, M in AT.items()} | dict(deck=dict(position=[0, 0, 0], quaternion=[0, 0, 0, 1])), open(f'{OUT}/placements.json', 'w'), indent=1)
    for w in a[1].split(',') if len(a) > 1 else ('crt', 'neon', 'monitor', 'deck'): globals()[w]()

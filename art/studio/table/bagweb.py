"""The backpack for the browser. Only the bag inside table.glb is exchanged; machines, shelf, records and crate keep every number they have.

  B = python ~/Projects/stoley-tools/ah-blender.py, N = STUDIO_NODE=<checkout with node_modules> node, <old> = a folder with the last raw table.glb of ../web.py, <bag> = a work folder
  B art/studio/table/bagweb.py -- <bag> make                 the same builder as the stills, with fewer sides; folds, zips and seams baked from the full model
  N art/studio/table/bagweb.mjs <old>/table.glb <bag>        takes the old bag out, puts this one in; <bag>/wide and <bag>/tall hold the raw files for computers and for phones
  N art/studio/pack.mjs <bag>/wide <bag>/pack && N art/studio/pack.mjs <bag>/tall <bag>/pack-tall        table.glb from the first, table-small.glb from the second
  B art/studio/table/bagweb.py -- <bag> light <room-plain.glb> <table-plain.glb> old|new <samples> <groups>       the night's light on those very meshes; once with the old bag, once with the new one
  B art/studio/table/bagweb.py -- <bag> map <folder of the last bake> <folder of old_*.npz> <folder of new_*.npz>      the last bake plus the difference between the two; then N bagweb.mjs light <bag> <folder>

One material, room_bag: a small picture of the weave that repeats, and relief and shade in coordinates of their own. The weave uses the same coordinates, enlarged (KHR_texture_transform): the
pieces lie there as the pattern was cut, at one scale. Label, pulls and buckles sit in the console's picture. Light: the large pieces have a place of their own in the light map, in the
empty middle; what is sewn on borrows from the cloth beneath it."""
import os, sys, json, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.common import *
from studio.desk.parts import *
from studio.desk import soft
from studio import room, cams
from studio.export import bsdf
from studio.table import bag, console, lite

a = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(a[0]).replace('\\', '/'); MODE = a[1]; os.makedirs(OUT, exist_ok=True); T0 = time.time(); D = bpy.data.objects
log = lambda *q: print('[bag %s %.0fs]' % (MODE, time.time() - T0), *q, flush=True); base = lambda o: o.name.split('.')[0]
def borrow(of, *names):
    """Functions of a script that runs at once and so cannot be imported."""
    import ast; tree = ast.parse(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), of), encoding='utf-8').read()); tree.body = [n for n in tree.body if getattr(n, 'name', None) in names or (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) in names)]; exec(compile(tree, of, 'exec'), globals())
import zlib, struct
borrow('web.py', 'TOP', 'png', 'encode', 'eyes', 'sides', 'bvh'); borrow('desk/web.py', 'near', 'rim', 'grow', 'fill', 'GEAR')
S_, PX = .80, 1024                                                        # metres of cloth on one picture, and its points
TILE, YARNS = .0432, 48                                                   # metres of the weave's picture
PLAIN = (.348, .274, .108, .150)                                          # a smooth piece of the picture, for what has no relief of its own
LIGHT = (2, 384, 500)                                                     # where in the light map of 1536 the pieces lie, counted from the top, and how wide

# ------------------------------------------------------------------ the builder, with fewer sides
@contextmanager
def fewer():
    real = {k: getattr(bag, k) for k in ('cord', 'prism', 'band', 'strip', 'teeth', 'seam', 'boxes', 'label', 'body_sheet', 'pocket_sheet')}; obj, st = bag.Sheet.object, soft.stitches
    def cord(name, P, r, m, sides=8, closed=False):
        if name in ('bag_label_edge', 'bag_bridge'): return
        P = np.asarray(P); n = len(P); i = np.unique(np.linspace(0, n - (1 if not closed else 0), round(n * np.linalg.norm(P[1] - P[0]) / .0125) + 1).round().astype(int)[:None if not closed else -1]) if closed else np.array(lite.thin(P, .0006)); r = np.broadcast_to(r, n)[i]; return real['cord'](name, P[i], r, m, 4, closed)
    def band(name, C, B, N, hw, th, m, lip=0., k=15):
        n = len(C); i = sorted(set(lite.thin(C, .0014)) | set(np.linspace(0, n - 1, max(3, round(n * .0025 / .028))).round().astype(int))); f = lambda q: np.broadcast_to(q, n)[i]; return real['band'](name, C[i], B[i], N[i], f(hw), f(th), m, lip, 7 if lip else 3)
    def label(S): pass
    def keep(f):
        def g(b, level): s = f(b, level); s.of = b; return s
        return g
    def coarse(s, name, m):
        F = s.of['f']; uv = bag.body_uv(s.of) if name == 'bag_body' else s.of['uv'][F]; V = np.zeros((F.max() + 1, 3)); seen = set()
        for f, u in zip(F, uv):
            for i, q in zip(f, u):
                if i not in seen: seen.add(i); V[i] = s.at(q)
        o = new(name, V, [tuple(map(int, f)) for f in F], m, None, None); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32).ravel()); return o
    none = lambda *q, **k: None; new_ = dict(cord=cord, prism=lambda n, p, z0, z1, m, bev=0, seg=1, **k: real['prism'](n, p, z0, z1, m, 0, 1, **k), band=band, strip=none, teeth=none, seam=none, boxes=lambda n, p, m, *q: real['boxes'](n, p, m, 0, 1), label=label, body_sheet=keep(real['body_sheet']), pocket_sheet=keep(real['pocket_sheet']))
    for k, f in new_.items(): setattr(bag, k, f)
    bag.Sheet.object, soft.stitches = coarse, none
    try: yield
    finally:
        for k, f in real.items(): setattr(bag, k, f)
        bag.Sheet.object, soft.stitches = obj, st

# ------------------------------------------------------------------ where each piece lies on the picture, in metres
L0, L1 = .05, 1.32; SEG = (L1 - L0) / 3; ZIP_ = [.24, 1.13]              # the pieces of the band, and where along it the main zip begins and ends
def lay(name, u, v, mid):
    """Pattern -> place on the picture, and the number of the piece; None: no place of its own."""
    if name == 'bag_body':
        if mid[1] < 1.5: return (u + .166 + .003, v + .003, 1) if mid[0] < .5 else None
        k = int((mid[0] - L0) // SEG); s, t = u - L0 - k * SEG + .013, v - 2
        if not 0 <= k < 3: return None
        return [(.003 + s, .436 + t, 2), (.003 + s, .604 + t, 3), (.470 + .160 - t, .272 + s, 4)][k]
    if name == 'bag_pocket': return u + .157 + .345, v + .007, 5
    if name.startswith('bag_strap'): return (u + .031 + (.735 if '.' in name else .667), v + .003, 7 if '.' in name else 6) if mid[0] < .05 else None
    if name.startswith('bag_tail'): return (u + .0125 + .637, v + (.530 if '.' in name else .272), 9 if '.' in name else 8) if mid[0] < .05 else None
    if name.startswith('bag_webbing'): return (v + (.335 if '.' in name else .003), u + .0125 + .770, 11 if '.' in name else 10) if mid[0] < .05 else None
ATLAS = {'bag_pull', 'bag_slider', 'bag_buckle', 'bag_label'}; SPOT = dict(label=(918, 1967, 276, 78), metal=(1210, 1967, 30, 30), hard=(1250, 1967, 30, 30))      # in the console's picture, points from its bottom; the row of single colours leaves that room

def weave():
    """600D, 48 yarns each way, grey: the colour is in the material."""
    n = 256; r = np.random.default_rng(5); y, x = (np.mgrid[0:n * 3, 0:n * 3] + .5) / (n * 3) * YARNS; ix, iy = x.astype(int), y.astype(int); hump = lambda f: np.sqrt(np.maximum(np.sin(f * math.pi), 0)); A, B = hump(x - ix), hump(y - iy); up = (ix // 2 + iy) % 2 == 1; h = np.where(up, A * (.6 + .4 * B), B * (.6 + .4 * A)); warp, weft = (q - q.mean() for q in r.random((2, YARNS))); tone = np.where(up, warp[ix], weft[iy]); q = (.42 + .8 * h) * (1 + .12 * tone); q = q.reshape(n, 3, n, 3).mean((1, 3)); q = q / q.mean() * .42; return np.clip(q, 0, 1)
sm_ = lambda a_, b_, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a_) / (b_ - a_), 0, 1))
srgb = lambda q: np.where(q <= .0031308, q * 12.92, 1.055 * np.maximum(q, 1e-9) ** (1 / 2.4) - .055); q8 = lambda q: (np.clip(q, 0, 1) * 255 + .5).astype(np.uint8); rgb = lambda q: np.repeat(np.asarray(q)[..., None], 3, 2)

if MODE == 'make':
    room.build(True, wood='walnut'); console.build('oak'); bpy.context.view_layer.update(); full = [o for o in D if o.name.startswith('bag_')]; M = D['bag_body'].matrix_world.copy(); lab = np.array([v.co[:] for v in D['bag_label'].data.vertices]).reshape(27, 47, 3)
    for o in full: o.name = 'F_' + o.name
    with fewer(): placed(bag.build, M)
    pick = lab[np.linspace(0, 26, 5).round().astype(int)][:, np.linspace(0, 46, 9).round().astype(int)]; t = np.stack(np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 5)), 2); c = bag.grid('bag_label', pick, bag.hard(), t); f = D['F_bag_label'].data.polygons[0].normal; c.data.polygons[0].normal.dot(f) < 0 and c.data.flip_normals(); c.matrix_world = M; c.data.transform(Matrix.Translation(f * .0004)); bpy.context.view_layer.update(); low = [o for o in D if o.name.startswith('bag_')]
    # what nobody sees goes: from the page's cameras, from everywhere on the floor one can walk to, and from close by
    E_ = np.vstack([eyes()] + [np.array([(x, -z, h) for x in np.linspace(-1.2, .3, 7) for z in np.linspace(-.95, 1.6, 7) for h in (1.25, 1.62)])] + [np.array([(-.20, .80, .42), (.06, 1.0, .46), (-.55, .85, .6), (.45, .9, .6), (.1, .85, 1.6), (-.32, .98, .62)])]); solid = [o for o in D if o.type == 'MESH' and o.name.startswith(('dj_', 'lp_', 'floor', 'cr_'))]; tree = bvh(low + solid); E_ = E_[np.r_[-104:0, 0:len(E_) - 104]]; P, count = [], {}
    for o in low:
        me = o.data; me.transform(o.matrix_world); o.matrix_world = Matrix(); q = sides(me, tree, E_); b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); F = list(b.faces); bmesh.ops.reverse_faces(b, faces=[f for f, k in zip(F, q) if k == 2]); bmesh.ops.delete(b, geom=[f for f, k in zip(F, q) if k == 0], context='FACES'); bmesh.ops.triangulate(b, faces=b.faces); b.to_mesh(me); b.free(); me.update(); count[o.name] = (len(q), int((q == 2).sum()), len(me.polygons))
    log('faces, turned, triangles left', count, 'all', sum(k[2] for k in count.values()))
    low = [o for o in low if len(o.data.polygons)]; owners, V_, T_, own_uv = [], [], [], []
    for o in low:                                                         # places on the picture
        me = o.data; me.shade_smooth(); base(o) in ('bag_slider', 'bag_pull', 'bag_buckle') and me.set_sharp_from_angle(angle=math.radians(35)); uv = me.uv_layers['UVMap'].data if me.uv_layers else None; o['n'] = 0
        for p in me.polygons:
            q = [tuple(uv[i].uv) for i in p.loop_indices] if uv else [(0, 0)] * 3; mid = np.mean(q, 0); at_ = [lay(o.name, *c, mid) for c in q]; ok = at_[0] is not None and base(o) not in ATLAS and not (at_[0][2] > 5 and np.ptp([e[0] for e in q]) > .05)      # a strap's edge, between its front and its back, has no width of its own
            P.append((o, p.index, at_ if ok else None, q))
            if ok: k = len(V_); V_ += [tuple(me.vertices[i].co) for i in p.vertices]; T_.append((k, k + 1, k + 2)); own_uv.append(at_)
    from mathutils.bvhtree import BVHTree; from mathutils.interpolate import poly_3d_calc; tree = BVHTree.FromPolygons(V_, T_)
    def beneath(p, c=None):
        """The place on the picture of the cloth nearest to p; within piece c, if that is given and near."""
        best = [(i, q) for q, _, i, d in (tree.find_nearest_range(p, tree.find_nearest(p)[3] + .012) if c else [tree.find_nearest(p)]) if c is None or own_uv[i][0][2] == c]
        if not best: return None
        i, q = min(best, key=lambda e: (Vector(p) - e[1]).length); w = poly_3d_calc([Vector(V_[j]) for j in T_[i]], q); return (sum(k * e[0] for k, e in zip(w, own_uv[i])), sum(k * e[1] for k, e in zip(w, own_uv[i])), own_uv[i][0][2])
    parts = dict(cloth=[], atlas=[]); mine = []; spot = lambda n, x, y: ((SPOT[n][0] + .5 + x * (SPOT[n][2] - 1)) / 2048, (SPOT[n][1] + .5 + y * (SPOT[n][3] - 1)) / 2048); lx = lambda x, y: ((LIGHT[0] + x / S_ * LIGHT[2]) / 1536, (LIGHT[1] + LIGHT[2] - y / S_ * LIGHT[2]) / 1536); done = {}
    for o, i, at_, q in P:
        me = o.data; p = me.polygons[i]; n_ = [tuple(me.corner_normals[j].vector) for j in p.loop_indices]; co = [me.vertices[j].co for j in p.vertices]
        if at_ is None: c = beneath(p.center); lt = [(beneath(v, c[2]) or c)[:2] for v in co]
        else: lt = [e[:2] for e in at_]
        if base(o) in ATLAS: k = 'atlas'; uv0 = [spot('label', *e) if base(o) == 'bag_label' else spot('hard' if base(o) == 'bag_buckle' else 'metal', .5, .5) for e in q]; uv0 = [(x, 1 - y) for x, y in uv0]
        else:
            k = 'cloth'
            if at_ is None or at_[0][2] > 5:                              # straps, webbing, piping: no relief. A long strip begins again every 11 cm; folding it back there gave faces without a direction, and those came out black
                s_ = min(e[1] for e in q) // .11 * .11; uv0 = [((PLAIN[0] + (e[0] if o.name.startswith(('bag_p', 'bag_l', 'bag_k')) else e[0] + .032 - (.1 if np.mean(q, 0)[0] > .05 else 0))) / S_, 1 - (PLAIN[1] + e[1] - s_) / S_) for e in q]
            else: uv0 = [(e[0] / S_, 1 - e[1] / S_) for e in at_]
        parts[k] += [(*(v.x, v.z, -v.y), *(n[0], n[2], -n[1]), *u, *lx(*l)) for v, n, u, l in zip(co, n_, uv0, lt)]; done[k, base(o)] = done.get((k, base(o)), 0) + 1; k == 'cloth' and mine.append(at_ is not None)
    for k, v in parts.items(): np.array(v, np.float32).tofile(f'{OUT}/{k}.bin')
    np.save(f'{OUT}/mine.npy', np.array(mine)); log('triangles', {k: len(v) // 3 for k, v in parts.items()}, done)
    # the relief: each piece against its own full model, so that no ray ends on a neighbour
    neutral = bpy.data.materials.new('bake'); neutral.use_nodes = True; im = bpy.data.images.new('bake', PX * 2, PX * 2, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; n = neutral.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; neutral.node_tree.nodes.active = n; gpu('bag relief'); s = scene.cycles; s.use_adaptive_sampling = False; s.max_bounces = 0; scene.world.light_settings.distance = .022; acc = {}
    for o in D:
        if o.type in ('MESH', 'CURVE', 'LIGHT') and not o.name.startswith('F_bag_'): o.hide_render = True
    B_ = np.load(bag.DATA); r_ = B_['body_ring'].astype(float); r_ = np.vstack([r_, r_[:1]]); d_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r_, axis=0), axis=1))]; h_ = (len(r_) - 1) // 2; ZIP_[:] = [float(np.interp(.085, r_[4:h_, 1], d_[4:h_])), float(np.interp(-.085, -r_[h_:-1, 1], d_[h_:-1]))]; log('main zip', np.round(ZIP_, 3))
    PIECES = [((1, 2, 3, 4), ('body', 'zip_lip', 'zip_tape', 'zip_coil', 'zip_sewn')), ((5,), ('pocket', 'hood', 'pocket_lip', 'pocket_tape', 'pocket_coil', 'hood_sewn', 'lip_sewn'))]
    for num, names in PIECES:
        V, F, U, N_ = [], [], [], []
        for o, i, at_, q in P:
            if at_ and at_[0][2] in num: k = len(V); p = o.data.polygons[i]; V += [tuple(o.data.vertices[j].co) for j in p.vertices]; F.append((k, k + 1, k + 2)); U += [(e[0] / S_, e[1] / S_) for e in at_]; N_ += [tuple(o.data.corner_normals[j].vector) for j in p.loop_indices]
        if not F: continue
        me = bpy.data.meshes.new('target'); me.from_pydata(V, [], F); me.materials.append(neutral); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(U, np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set(N_); t = bpy.data.objects.new('target', me); COL.objects.link(t); high = [o for o in full if base(o)[6:] in names]
        for o in high:
            for sl in o.material_slots:                                    # the relief of the cloth, not of its yarns
                if sl.material and sl.material.node_tree: [sl.material.node_tree.links.remove(l) for l in list(bsdf(sl.material).inputs['Normal'].links)]
        for kind, spp in (('NORMAL', 4), ('AO', 48)):
            for o in full: o.hide_render = kind == 'NORMAL' and o not in high
            s.samples = spp; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in high]; t.select_set(True); bpy.context.view_layer.objects.active = t; bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.0055, max_ray_distance=.013, margin=0, use_clear=True, **({'normal_space': 'TANGENT'} if kind == 'NORMAL' else {}))
            q = np.empty(PX * PX * 16, np.float32); im.pixels.foreach_get(q); q = q.reshape(PX * 2, PX * 2, 4)[::-1]; w = rim(q[..., 3] > .5, 1)[..., None].astype(np.float32); k = acc.setdefault(kind, [np.zeros((PX * 2, PX * 2, 3), np.float32), np.zeros((PX * 2, PX * 2, 1), np.float32)]); k[0] += q[..., :3] * w; k[1] += w
        D.remove(t); log('relief', names[0])
    half = lambda q: q.reshape(PX, 2, PX, 2, -1).sum((1, 3))
    y0, x0 = int((1 - (PLAIN[1] + PLAIN[3]) / S_) * PX), int(PLAIN[0] / S_ * PX); box_ = (slice(y0 - 6, y0 + int(PLAIN[3] / S_ * PX) + 6), slice(x0 - 6, x0 + int(PLAIN[2] / S_ * PX) + 6))
    for kind, flat in (('NORMAL', (.5, .5, 1)), ('AO', (.8, .8, .8))):
        q, w = half(acc[kind][0]), half(acc[kind][1]); q[box_], w[box_] = flat, 1; q = fill(q, w)
        if kind == 'NORMAL': q = q * 2 - 1; q[..., 2] = np.maximum(q[..., 2], .15); q = q / np.linalg.norm(q, axis=2, keepdims=True) * .5 + .5
        else:                                                              # the coil and its tape lie in the dark between the lips
            Y, X = (np.mgrid[0:PX, 0:PX] + .5) / PX * S_; Y = S_ - Y; groove = lambda d, w: 1 - .72 * (1 - sm_(w, w + .0016, abs(d))); hood = lambda x, a_, b_: sm_(a_ - .002, a_ + .002, x) * (1 - sm_(b_ - .002, b_ + .002, x)); cut_ = np.ones((PX, PX)); on = lambda g_, h_: cut_.__imul__(1 - (1 - g_) * h_)
            on(groove(Y - (.215 + .007), .0040), hood(X, .345 + .157 - .1035, .345 + .157 + .1035)); on(groove(Y - (.436 + bag.ZIP), .0036), hood(X, .003 + .013 + ZIP_[0] - L0, .44)); on(groove(Y - (.604 + bag.ZIP), .0036), hood(X, .003, .44)); on(groove(X - (.470 + .160 - bag.ZIP), .0036), hood(Y, .272, .272 + .013 + ZIP_[1] - L0 - 2 * SEG)); q = q * cut_[..., None]; q = q.reshape(PX // 2, 2, PX // 2, 2, 3).mean((1, 3)); q = np.clip(.06 + .98 * q, 0, 1)
        png(f'{OUT}/bag_{dict(NORMAL="normal", AO="shade")[kind]}.png', q8(q)); log(kind, q.mean((0, 1)).round(3), 'covered %.0f%%' % ((w > 0).mean() * 100))
    png(f'{OUT}/bag_weave.png', q8(srgb(rgb(weave()))))
    # the label, flat, as it is drawn for the stills; .007 is its sheen
    class Flat:
        def at(s, p, h=0., n=False): q = np.array((p[0] + 60, 60 - h, p[1] + 60)); return (q, np.array((0., -1, 0))) if n else q
    for o in full: o.hide_render = True
    was = set(D); bag.label(Flat(), 0., 0.); obs = [o for o in D if o not in was]; bpy.context.view_layer.update(); lite.OUT = OUT; x, y, w, h = SPOT['label']; lite.picture('label', obs, Vector((60, 59.5, 60)), 92, 52, w * 2, h * 2, True); q = np.load(f'{OUT}/at_label.npy')[..., :3].reshape(h, 2, w, 2, 3).mean((1, 3)); png(f'{OUT}/label.png', q8(srgb(q + .007))[::-1]); json.dump(dict(side=S_ / TILE, spot=SPOT), open(f'{OUT}/bag.json', 'w')); log('done')

# ------------------------------------------------------------------ the light, on the meshes of the page. The same room twice, once with each bag: only what differs goes into the maps
SIZE = dict(table=1536, shell=2048, desk=2048, rest=2048)
if MODE == 'light':
    room_, table_, NAME, SPP, ONLY = os.path.abspath(a[2]), os.path.abspath(a[3]), a[4], int(a[5]), a[6].split(','); room.REAL = True; room.build(True, wood='walnut'); console.build('oak'); bpy.context.view_layer.update()
    for r in [D['tt_tonearm'], D['tt_record']] + [o for o in D if o.name.startswith('sleeve_')]:
        for o in r.children_recursive: o.hide_render = True
    [D.remove(o) for o in list(D) if o.type == 'LIGHT' and o.light_linking.receiver_collection]      # lamps for one piece alone
    was = set(D); [bpy.ops.import_scene.gltf(filepath=f) for f in (room_, table_)]; new_ = [o for o in D if o not in was and o.type == 'MESH']; have = {n: [o for o in new_ if base(o) in q] for n, q in dict(shell=['room_shell'], desk=['room_desk'], rest=['room_rest'], table=['room_table', 'table_crate']).items()}
    for o in new_:
        if not any(o in q for q in have.values()): D.remove(o)
    stay = GEAR + ('tv_', 'gn_', 'ch_', 'outside', 'window_pane', 'pinnacle_glass', 'pl_strip', 'neon_', 'cable_sign', 'sign_box', 'tt_', 'platter', 'arm_', 'hs_', 'wall_front', 'door_', 'floor_under', 'sleeve'); live = {o.name for r in ('turntable', 'stoley01') for o in D[r].children_recursive}
    for o in [o for o in was if o.type == 'MESH' and o.name not in live and not o.name.startswith(stay)]: D.remove(o)
    for m in bpy.data.materials:                                          # light only: no relief, no metal, colours times what is in the corners
        if not m.node_tree: continue
        t = m.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        for k in ('Normal', 'Metallic'): [t.links.remove(l) for l in list(b.inputs[k].links)]
        b.inputs['Metallic'].default_value = 0; l = b.inputs['Base Color'].links
        if m.name.startswith(('room_wool', 'room_canvas', 'room_floor', 'room_walnut')) and l and l[0].from_node.type == 'TEX_IMAGE': v = t.nodes.new('ShaderNodeVertexColor'); x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; f = l[0].from_socket; t.links.new(f, x.inputs[6]); t.links.new(v.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    from mathutils.kdtree import KDTree
    bpy.context.view_layer.update(); [(o.data.transform(M_), setattr(o, 'parent', None), setattr(o, 'matrix_world', Matrix())) for o, M_ in [(o, o.matrix_world.copy()) for o in have['table']]]
    for o in have['table']:                                               # what is sewn on borrows the light of the cloth beneath: so it is not there while that is baked, or it would stand in its own shadow
        k = next((i for i, m in enumerate(o.data.materials) if m.name.startswith('room_bag')), None)
        if k is None: continue
        m = o.data.materials[k]; z = np.fromfile(f'{OUT}/atlas.bin', np.float32).reshape(-1, 10)[:, :3]; kd = KDTree(len(z)); [kd.insert((x, -z_, y), i) for i, (x, y, z_) in enumerate(z.tolist())]; kd.balance(); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == k or all(kd.find(v.co)[2] < 3e-4 for v in f.verts)], context='FACES'); b.to_mesh(o.data); b.free(); q = np.fromfile(f'{OUT}/cloth.bin', np.float32).reshape(-1, 3, 10); mine = np.load(f'{OUT}/mine.npy')
        r = q[mine].reshape(-1, 10); me = bpy.data.meshes.new('bag_large'); me.from_pydata([(x, -z, y) for x, y, z in r[:, :3].tolist()], [], [(i, i + 1, i + 2) for i in range(0, len(r), 3)]); me.materials.append(m); [me.uv_layers.new(name=n_).data.foreach_set('uv', np.stack([r[:, c], 1 - r[:, c + 1]], 1).ravel()) for n_, c in (('UVMap', 6), ('L', 8))]; me.shade_smooth(); me.normals_split_custom_set([(x, -z, y) for x, y, z in r[:, 3:6].tolist()]); have['table'] = have['table'] + [link(D.new('bag_large', me))]
        bsdf(m).inputs['Base Color'].links and [m.node_tree.links.remove(l) for l in list(bsdf(m).inputs['Base Color'].links)]; bsdf(m).inputs['Base Color'].default_value = (.022, .022, .023, 1); break
    log('meshes', {k: [len(o.data.polygons) for o in v] for k, v in have.items()}); gpu('bag light'); s = scene.cycles; s.samples = SPP; s.use_adaptive_sampling = False; s.max_bounces = 8; s.diffuse_bounces = 6; s.transparent_max_bounces = 12; s.sample_clamp_indirect = 5; from scene.denoise import denoise
    for g in ONLY:
        n = SIZE[g]; im = bpy.data.images.new('lm', n, n, float_buffer=True, alpha=True); im.colorspace_settings.name = 'Non-Color'; S, W = np.zeros((n, n, 3), np.float32), np.zeros((n, n, 1), np.float32)
        for o in have[g]:
            me = o.data; me.uv_layers.active = me.uv_layers[1]; tmp = []
            for m in {m for m in o.data.materials if m}: k = m.node_tree.nodes.new('ShaderNodeTexImage'); k.image = im; m.node_tree.nodes.active = k; tmp.append((m, k))
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True); q = np.empty(n * n * 4, np.float32); im.pixels.foreach_get(q); [m.node_tree.nodes.remove(k) for m, k in tmp]; q = q.reshape(n, n, 4)[::-1]; w = (q[..., 3:] > .5); S += q[..., :3] * w; W += w
        q = np.where(W > 0, S / np.maximum(W, 1), 0); np.savez_compressed(f'{OUT}/{NAME}_{g}.npz', q=q.astype(np.float32), w=(W[..., 0] > 0)); log('baked', g, n, 'mean %.3f' % (q.sum() / max(1, W.sum() * 3)))

# ------------------------------------------------------------------ the last maps plus the difference
if MODE == 'map':
    LAST, OLD, NEW = (os.path.abspath(p) for p in a[2:5]); from scene.denoise import denoise; lin = lambda q: np.where(q <= .04045, q / 12.92, ((q + .055) / 1.055) ** 2.4)
    def eight(f): i = bpy.data.images.load(f, check_existing=False); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return (q.reshape(h, w, 4)[::-1, :, :3] * 255).round().astype(np.uint8)
    def soft_(q, k):
        for ax in (0, 1): c = np.cumsum(np.pad(q, [(k + 1, k) if i == ax else (0, 0) for i in range(q.ndim)], 'edge'), ax, dtype=np.float64); q = (np.take(c, range(2 * k + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * k - 1), ax)) / (2 * k + 1)
        return q
    for g in SIZE:
        if not os.path.exists(f'{NEW}/new_{g}.npz') or not os.path.exists(f'{OLD}/old_{g}.npz'): continue
        o, n = np.load(f'{OLD}/old_{g}.npz'), np.load(f'{NEW}/new_{g}.npz'); wo, wn = o['w'], n['w']; f8 = eight(f'{LAST}/light_{g}_night.png'); k = json.load(open(f'{LAST}/light_{g}_night.json'))['scale']
        if g == 'table':                                                  # one map holds the neon's share, too, as publish.mjs adds it
            kb = json.load(open(f'{LAST}/light_{g}_neon.json'))['scale']; s = k + kb; f8 = (srgb((lin(f8 / 255.) * k + lin(eight(f'{LAST}/light_{g}_neon.png') / 255.) * kb) / s) * 255).round().astype(np.uint8); k = round(s, 4)
        # the same cloth of light over both: denoised on whole islands, compared where both have one
        clean = lambda z, w, t: denoise(fill(z * w[..., None], w[..., None].astype(np.float32)).astype(np.float32), f'{OUT}/dn_{t}_{g}'); new = clean(n['q'], wn, 'new'); both = wo & wn; d = np.where(both[..., None], new - clean(o['q'], wo, 'old'), 0); amount = soft_(abs(d).max(2) * both, 4) / np.maximum(soft_(both.astype(float), 4), .02); there = near(both, 3, np.logical_or); m = sm_(.006, .016, amount) * there; full_ = fill(d * both[..., None], both[..., None].astype(np.float32)); L = lin(f8 / 255.) * k; out = np.where(m[..., None] > 0, np.maximum(0, L + full_ * m[..., None]), L)
        res = np.where(m[..., None] > 0, (srgb(np.minimum(out / k, 1)) * 255).round(), f8).astype(np.uint8)
        if g == 'table': x, y, s_ = LIGHT; box_ = (slice(y - 2, y + s_ + 2), slice(max(0, x - 2), x + s_ + 2)); mine = np.where(near(wn[box_] & ~wo[box_], 6, np.logical_or)[..., None], new[box_], 0); res[box_] = (srgb(np.minimum(mine / k, 1)) * 255).round()
        png(f'{OUT}/map_{g}.png', res); on = np.where(both, amount, 0); log(g, 'scale', k, 'points changed %.2f%%' % ((m > .5).sum() / both.sum() * 100), 'darker by up to %.3f, lighter by up to %.3f' % (-d.min(), d.max()), 'noise where nothing changed %.4f' % np.median(on[both]), 'mean light %.3f' % L[both].mean()); png(f'{OUT}/diff_{g}.png', q8(.5 + 2 * d * both[..., None]))

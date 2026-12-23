"""The lounge chair: black tufted sling cushion on a walnut slab frame. The shape is a Tripo Studio model Ben picked and owns (id
f791ed9c-7ca4-4802-94f2-476f3b82b578), cleaned, cut down, unwrapped and textured here by script. The original file is never changed.

make() reads AH_ASSETS/models/chair-tripo-sling/original and writes the low-polygon mesh and the leather atlas to .../<REV>. build() only
reads those, so a machine without the original can build the room. To make them again, choose a new REV (shared files are never changed)
and run from the worktree root. It uses the CPU only and takes a few minutes:

  $B --python-expr "import sys; sys.path.insert(0, 'art/after-hours'); from scene.modules import lounge_chair as c; c.make()"

AH_CHAIR=<folder> reads and writes another folder, for trials. Leather grain comes from the scan in tex/fabric_leather_02.

The floor lamp stands behind the chair and the browser gives it no shadow, so leather on the front of the back cushion that tilts up
lights as a hard white line. unlit() prevents that where the lamp cannot really reach, and sheen() puts the soft light of the record wall in the colour instead.

Source and chair space are the same: metres, origin on the floor, front to -Y."""
import glob
import numpy as np
from mathutils.bvhtree import BVHTree
from ..kit import *
from ..materials import *

GROUP = 'props'
REV = 'r3'
SRC = C + 'models/chair-tripo-sling/'
DATA = os.environ.get('AH_CHAIR', SRC + REV) + '/'
PLACE = (1.20, .52, .012), math.radians(-38)            # where the first chair stood; the legs rest on the rug
SCALE = .92                                              # the export is 0.94 m high; this gives a low lounge chair, 0.87 m
FOCUS = np.array([0, -.25, .95])                         # about where the sitter's chest is: the cushion curves round this point
PX = 2048
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# ------------------------------------------------------------------ the source, cleaned
class Part:
    """A loose piece: vertices, faces (lists of indices), and what it is."""
    def __init__(self, V, F, kind=''): self.V, self.F, self.kind = np.asarray(V, float), [list(map(int, f)) for f in F], kind
    lo = property(lambda s: s.V.min(0)); hi = property(lambda s: s.V.max(0))
    def bm(self):
        b = bmesh.new(); v = [b.verts.new(p) for p in self.V]
        for f in self.F:
            try: b.faces.new([v[i] for i in f])
            except ValueError: pass                      # the same face twice
        return b
    def take(self, b):
        b.verts.index_update(); self.V = np.array([v.co[:] for v in b.verts]); self.F = [[v.index for v in f.verts] for f in b.faces]; b.free(); return self

def pieces():
    before = set(bpy.data.objects); bpy.ops.wm.fbx_import(filepath=glob.glob(SRC + 'original/unzipped/*.fbx')[0])
    o = next(o for o in bpy.data.objects if o not in before and o.type == 'MESH'); m = np.array(o.matrix_world)
    V = np.array([v.co[:] for v in o.data.vertices]) @ m[:3, :3].T + m[:3, 3]; F = [list(p.vertices) for p in o.data.polygons]
    for x in [x for x in bpy.data.objects if x not in before]: bpy.data.objects.remove(x)
    root = np.arange(len(V))
    def find(i):
        while root[i] != i: root[i] = root[root[i]]; i = root[i]
        return i
    for f in F:
        for i in f[1:]: root[find(i)] = find(f[0])
    group = {}
    for f in F: group.setdefault(find(f[0]), []).append(f)
    out = []
    for fs in group.values():
        k = sorted({i for f in fs for i in f}); at = {i: n for n, i in enumerate(k)}; out.append(Part(V[k], [[at[i] for i in f] for f in fs]))
    return out

def sort(p):
    """Name a piece by its place and size. None: not wanted."""
    lo, hi = p.lo, p.hi; w, mid = hi - lo, (lo + hi) / 2
    if (lo > (-.37, .26, .73)).all() and (hi < (.37, .38, .82)).all() and (w[0] > .1 or len(p.V) < 12): return None   # the hidden slat that broke through at the top buttons
    if w[0] > .7 and w[2] > .6: return 'cushion'
    if w[2] > .8 and w[1] > .9: return 'side'
    if w[1] > .5 and w[0] < .15 and w[2] < .3: return 'arm'
    if w[0] > .7:                                        # cross rails. Two spare bars beside the lower back rail have no use and are not in the photo
        return None if w[2] < .06 else 'rail'
    if w[2] > .15: return None                           # webbing that dips in and out of the cushion: webbing() replaces it
    if w[0] > .2: return 'strap' if w[2] > .04 else 'slot'
    return 'stud' if len(p.V) > 60 else 'button'

def clean(P):
    """Close small holes, drop stray flaps and make sure that every piece faces outwards."""
    log = {}
    for p in P:
        b = p.bm(); bmesh.ops.dissolve_degenerate(b, dist=1e-6, edges=b.edges)
        for e in [e for e in b.edges if len(e.link_faces) > 2]:                    # three faces on an edge: the smallest is a stray flap
            if e.is_valid and len(e.link_faces) > 2: bmesh.ops.delete(b, geom=[min(e.link_faces, key=lambda f: f.calc_area())], context='FACES_ONLY')
        bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS')
        new = bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=24)['faces'] if p.kind in ('cushion', 'arm') else []
        filled = len(new)
        for f in new:                                    # turn each patch the way its neighbours face. The source's own directions are right
            if sum(1 if e.is_contiguous else -1 for e in f.edges if len(e.link_faces) == 2) < 0: f.normal_flip()
        vol = sum(f.verts[0].co.dot(f.normal) * f.calc_area() for f in b.faces)
        if vol < 0: bmesh.ops.reverse_faces(b, faces=b.faces)
        l = log.setdefault(p.kind, [0, 0, 0, 0]); l[0] += 1; l[1] += filled; l[2] += sum(e.is_boundary for e in b.edges); l[3] += sum(len(e.link_faces) > 2 for e in b.edges); p.take(b)
    print('[chair] kind: pieces, holes closed, open edges left, edges with 3 faces left', log, flush=True)

def tree(P):
    V, F, n = [], [], 0
    for p in P: V.append(p.V); F += [[i + n for i in f] for f in p.F]; n += len(p.V)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), F)

def smooth(A, axis, n=1, wrap=False):
    for _ in range(n):
        p = np.take(A, range(-1, A.shape[axis] + 1), axis, mode='wrap' if wrap else 'clip'); s = lambda i: np.take(p, range(i, i + A.shape[axis]), axis)
        A = (s(0) + 2 * s(1) + s(2)) / 4
    return A

def webbing(cushion):
    """Two plain leather straps under the seat and up the back, laid on the cushion, at the places of the two wide ones in the source."""
    t = tree([cushion]); out = []
    for cx in (-.165, .165):
        Q = []
        for a in np.radians(np.linspace(-108, -6, 90)):
            d = np.array([0, math.cos(a), math.sin(a)]); hit = [t.ray_cast(Vector(FOCUS + (x, 0, 0) + d * 1.6), Vector(-d))[0] for x in cx + np.linspace(-.06, .06, 7)]
            r = [(np.array(h) - FOCUS) @ d for h in hit if h]
            if r: Q.append(np.append(d[1:] * (max(r) + .003), 0) + (FOCUS[1], FOCUS[2], 0))
        Q = np.array(Q)[:, :2]; Q = smooth(Q, 0, 10); s = np.append(0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))); k = np.linspace(.01, s[-1] - .012, 34)
        q = np.stack([np.interp(k, s, Q[:, i]) for i in (0, 1)], -1); n = unit(q - FOCUS[1:])
        rows = [(-.066, 0), (-.066, .0045), (.066, .0045), (.066, 0)]; V = np.array([[(cx + x, *(q[i] + n[i] * h)) for x, h in rows] for i in range(len(q))]).reshape(-1, 3)
        F = [[4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4] for i in range(len(q) - 1) for j in range(3)] + [[0, 1, 2, 3], [4 * len(q) - 4 + j for j in (3, 2, 1, 0)]]
        p = Part(V, F, 'web'); c = V[4 * 17:4 * 18].mean(0); f = p.F[17 * 3 + 1]; N = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
        if N @ (c - FOCUS) < 0: p.F = [f[::-1] for f in p.F]
        out.append(p)
    return out

def flatten(p):
    """The source's buttons are round knobs. Press them flatter, as covered buttons are."""
    b = p.bm(); ring = np.array([v.co[:] for v in b.verts if any(e.is_boundary for e in v.link_edges)]); b.free()
    c = ring.mean(0); a = unit(p.V.mean(0) - c); h = (p.V - c) @ a; p.V = p.V + a * (np.clip(h, 0, None) * -.38 - .0015)[:, None]

def source():
    P = pieces()
    for p in P: p.kind = sort(p)
    print('[chair] pieces', len(P), 'dropped', [(p.lo.round(3).tolist(), p.hi.round(3).tolist()) for p in P if not p.kind], flush=True)
    P = [p for p in P if p.kind]; clean(P)
    for p in P:
        if p.kind == 'button': flatten(p)
    return P + webbing(next(p for p in P if p.kind == 'cushion'))

# ------------------------------------------------------------------ the low-polygon chair
KEEP_FACES = {'cushion': .68, 'arm': .56, 'stud': .55, 'strap': .40, 'slot': .30, 'side': 1, 'rail': 1, 'button': 1, 'web': 1}
WOODEN = ('side', 'rail')

def seen(P):
    """Drop faces nobody can see: ends inside the frame, the lining of the arm pads, the feet of the buttons."""
    t = tree(P); r = np.random.default_rng(5); D = unit(r.normal(size=(160, 3)))
    for p in P:
        keep = []
        for f in p.F:
            v = p.V[f]; n = np.cross(v[1] - v[0], v[2] - v[0]) if len(f) == 3 else np.cross(v[2] - v[0], v[3] - v[1])
            n = unit(n); pts = [v.mean(0)] + [v.mean(0) * .25 + q * .75 for q in v]
            keep.append(n[2] > -.9 and v[:, 2].max() < .005 or any(t.ray_cast(Vector(q + n * .0006), Vector(d))[0] is None for q in pts for d in D[D @ n > .08][:44]))
        n = len(p.F); p.F = [f for f, k in zip(p.F, keep) if k]; b = p.bm(); bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS'); p.take(b)
    return P

def lighter(p):
    k = KEEP_FACES[p.kind]; b = p.bm(); bmesh.ops.triangulate(b, faces=b.faces)
    if k < 1:
        me = bpy.data.meshes.new('d'); b.to_mesh(me); b.free(); o = link(bpy.data.objects.new('d', me)); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = k
        b = bmesh.new(); b.from_mesh(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data); bpy.data.objects.remove(o)
        bmesh.ops.triangulate(b, faces=b.faces)
    return p.take(b)

def normals(p): F = np.array(p.F); return np.cross(p.V[F[:, 1]] - p.V[F[:, 0]], p.V[F[:, 2]] - p.V[F[:, 0]])

def charts(p):
    """Which sheet of leather each face belongs to. Seams go where the two meet, near the piping."""
    F = np.array(p.F); n = normals(p); area = np.linalg.norm(n, axis=1); n = unit(n); c = p.V[F].mean(1)
    if p.kind == 'cushion': d = FOCUS - c; d[:, 0] = 0; score = (n * unit(d)).sum(1)
    elif p.kind == 'arm': d = c - (math.copysign(.376, c[0, 0]), 0, 0); d[:, 1] = 0; d[:, 2] = c[:, 2] - np.interp(c[:, 1], (-.35, -.1, .05, .18), (.47, .48, .53, .60)); score = (n * unit(d)).sum(1)
    elif p.kind in ('web', 'strap'): return np.zeros(len(F), int) + (n[:, 2] < -.5) * (p.kind == 'strap')
    else: return np.zeros(len(F), int)
    near = {}
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): near.setdefault((min(f[a], f[b]), max(f[a], f[b])), []).append(i)
    E = np.array([q for q in near.values() if len(q) == 2]); w = area.copy()
    for _ in range(60):                                  # blur the choice so that the border runs smoothly
        s = score * w; t = w.copy(); np.add.at(s, E[:, 0], (score * w)[E[:, 1]]); np.add.at(s, E[:, 1], (score * w)[E[:, 0]]); np.add.at(t, E[:, 0], w[E[:, 1]]); np.add.at(t, E[:, 1], w[E[:, 0]]); score = s / t
    return (score < 0).astype(int)

def mesh(name, V, F, U, m, sharp):
    """The same mesh for the bake and for the room, so that the normal map fits."""
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist()); me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype(np.float32).ravel())
    me.materials.append(m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); return bpy.data.objects.new(name, me)

def join(P):
    V, F, n = [], [], 0
    for p in P: V.append(p.V); F.append(np.array(p.F) + n); n += len(p.V)
    return np.concatenate(V), np.concatenate(F)

def unwrap(P):
    """Leather: a seam between the sheets of each piece, then a low-stretch unwrap, all at one scale except what faces the floor or the back."""
    V, F = join(P); L = np.concatenate([charts(p) for p in P]); K = np.concatenate([np.full(len(p.F), i) for i, p in enumerate(P)]); me = bpy.data.meshes.new('u'); me.from_pydata(V.tolist(), [], F.tolist())
    b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table()
    for e in b.edges:
        q = [f.index for f in e.link_faces]; e.seam = bool(len(q) != 2 or L[q[0]] != L[q[1]] or (P[K[q[0]]].kind in ('web', 'strap', 'slot') and e.calc_face_angle(0) > 1.0))
    b.to_mesh(me); b.free(); me.uv_layers.new(name='UVMap'); o = link(bpy.data.objects.new('u', me)); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    op = bpy.ops; op.object.mode_set(mode='EDIT'); op.mesh.select_all(action='SELECT'); op.uv.unwrap(method='MINIMUM_STRETCH', iterations=60, margin=.002); op.uv.select_all(action='SELECT'); op.uv.average_islands_scale(); op.object.mode_set(mode='OBJECT')
    U = np.empty(len(F) * 6, np.float32); me.uv_layers[0].data.foreach_get('uv', U); U = U.reshape(-1, 3, 2)
    small = (L == 1) | np.isin(K, [i for i, p in enumerate(P) if p.kind in ('web', 'slot')]); U[small] *= .55; me.uv_layers[0].data.foreach_set('uv', U.ravel())
    op.object.mode_set(mode='EDIT'); op.mesh.select_all(action='SELECT'); op.uv.select_all(action='SELECT'); op.uv.pack_islands(rotate=True, scale=True, margin=.004, shape_method='CONCAVE'); op.object.mode_set(mode='OBJECT')
    me.uv_layers[0].data.foreach_get('uv', q := np.empty(len(F) * 6, np.float32)); U = q.reshape(-1, 3, 2); bpy.data.objects.remove(o)
    a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); e, f = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; t = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); big = ~small
    size = math.sqrt(a[big].sum() / t[big].sum()); s = np.sqrt(a[big] / np.maximum(t[big], 1e-12)) / size
    print('[chair] atlas: %.2f m across, %.0f%% used, texel %.2f mm, stretch 5..95%% of area %s' % (size, 50 * t.sum(), size / PX * 1e3, np.round(np.interp((.05, .95), np.cumsum(a[big][np.argsort(s)]) / a[big].sum(), np.sort(s)), 2)), flush=True)
    return V, F, U.reshape(-1, 2), size, small

def timber(P):
    """Wood: each side is a front post, a back post and a sloping arm between them, as in the photo, with the grain along each."""
    out = []
    for k, p in enumerate(P):
        b = p.bm(); front = back = None
        if p.kind == 'side':
            foot = p.V[p.V[:, 2] < .10]; front = foot[foot[:, 1] < 0][:, 1].max() - .004; back = foot[foot[:, 1] > 0][:, 1].min() + .004
            for y in (front, back): bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=(0, y, 0), plane_no=(0, 1, 0), dist=1e-4)
        bmesh.ops.triangulate(b, faces=b.faces); p.take(b); F = np.array(p.F); n = np.abs(unit(normals(p))); T = p.V[F]; c = T.mean(1); U = np.empty((len(F), 3, 2)); r = np.random.default_rng(20 + k); o = r.random((3, 2))
        if p.kind == 'side':
            ys = np.linspace(front, back, 30); t = tree([p]); x = p.V[:, 0].mean(); up = np.array([(t.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))[0] or Vector((0, 0, .5)))[2] for y in ys]); lo = np.array([(t.ray_cast(Vector((x, y, 0)), Vector((0, 0, 1)))[0] or Vector((0, 0, .5)))[2] for y in ys])
            mid = smooth(np.minimum((up + lo) / 2, up - .05), 0, 12); s = np.append(0, np.cumsum(np.hypot(np.diff(ys), np.diff(mid)))); slope = np.gradient(mid, ys)
            for i in range(len(F)):
                q = T[i]; y = np.clip(q[:, 1], front, back)
                if front < c[i, 1] < back: m_ = np.interp(y, ys, mid); g = np.interp(y, ys, s); u = (q[:, 2] - m_) / np.hypot(1, np.interp(y, ys, slope)); j = 0
                else: g, u, j = q[:, 2], q[:, 1], 1 if c[i, 1] < 0 else 2
                U[i] = np.stack([(u if n[i].argmax() == 0 else q[:, 0] + .4), g], -1) / GRAIN + o[j]
        else:
            for i in range(len(F)): U[i] = np.stack([T[i][:, 1 if n[i].argmax() == 2 else 2], T[i][:, 0]], -1) / GRAIN + o[0]
        out.append(U)
    V, F = join(P); return V, F, np.concatenate(out).reshape(-1, 2)
GRAIN = 1.3                                              # metres across the veneer scan

# ------------------------------------------------------------------ the leather atlas
def in_chair(p):
    """A point in the room, in chair space."""
    d = np.array(p, float) - PLACE[0]; c, k = math.cos(-PLACE[1]), math.sin(-PLACE[1]); return np.array([d[0] * c - d[1] * k, d[0] * k + d[1] * c, d[2]]) / SCALE
room = lambda p: unit(in_chair(p) - (0, 0, .64))         # the direction to it from the middle of the chair
VIEW, GLOW = room((.42, -2.85, 1.50)), room((-.70, 1.70, 1.35))      # the arrival camera, and the lit wall over the records

def image(name, px=PX):
    i = bpy.data.images.new(name, px, px, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; return i
def read(i): q = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(i.size[1], i.size[0], 4)[..., :3]      # rows run up, like texture coordinates
def fill(i, A): i.pixels.foreach_set(np.dstack([A, np.ones(A.shape[:2])]).astype(np.float32).ravel()); i.update()
def pixels(path): return read(img(path, True))
def write(name, A):
    h, w = A.shape[:2]; i = bpy.data.images.new(name, w, h); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()); i.filepath_raw = DATA + name + '.png'; i.file_format = 'PNG'; i.save()

class Bench:
    """Bakes onto the low-polygon leather, on the CPU."""
    def __init__(self, V, F, U):
        scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 1; self.m = bpy.data.materials.new('bench'); self.m.use_nodes = True
        self.low = link(mesh('bench', V, F, U, self.m, 75))
    def bake(self, kind, normal=None, space='OBJECT', high=None, spp=1, reach=.012):
        nt = self.m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); im = image(kind); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        if kind == 'POSITION':
            g = nt.nodes.new('ShaderNodeNewGeometry'); e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(g.outputs['Position'], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
        else:
            b = nt.nodes.new('ShaderNodeBsdfDiffuse'); nt.links.new(b.outputs[0], out.inputs[0])
            if normal is not None:
                a = image('in'); fill(a, normal * .5 + .5); s = nt.nodes.new('ShaderNodeTexImage'); s.image = a; n = nt.nodes.new('ShaderNodeNormalMap'); n.space = 'OBJECT' if space == 'TANGENT' else 'TANGENT'; nt.links.new(s.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs['Normal'])
        nt.nodes.active = t; scene.cycles.samples = spp; bpy.ops.object.select_all(action='DESELECT'); self.low.select_set(True); bpy.context.view_layer.objects.active = self.low
        if high: high.select_set(True)
        kw = dict(margin=10, use_clear=True)
        if kind == 'NORMAL': kw['normal_space'] = space
        if high: kw.update(use_selected_to_active=True, cage_extrusion=reach, max_ray_distance=reach * 2.2)
        bpy.ops.object.bake(type='EMIT' if kind == 'POSITION' else kind, **kw); A = read(im); return A * 2 - 1 if kind == 'NORMAL' else A

def detailed(P):
    """The full-detail leather, one object per kind so that a button never prints itself on the cushion under it."""
    out = {}
    for k in ('cushion', 'arm', 'rest'):
        q = [p for p in P if (p.kind if p.kind in ('cushion', 'arm') else 'rest') == k]; V, n, F = [], 0, []
        for p in q: V.append(p.V); F += [[i + n for i in f] for f in p.F]; n += len(p.V)
        me = bpy.data.meshes.new('hi_' + k); me.from_pydata(np.concatenate(V).tolist(), [], F); me.shade_smooth(); o = link(bpy.data.objects.new('hi_' + k, me)); me.materials.append(bpy.data.materials.new('hi'))
        if k != 'rest': m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 1
        out[k] = o
    return out

def waves(P, seed, size, n=22, warp=0):
    """Smooth noise at 3D points, about -1..1, with features of the given size in metres."""
    r = np.random.default_rng(seed); D = unit(r.normal(size=(n, 3))) * (2 * math.pi / size) * r.uniform(.6, 1.4, (n, 1)); f = r.uniform(0, 7, n); out = np.zeros(P.shape[:2], np.float32)
    if warp: P = P + warp * np.stack([waves(P, seed + 50 + i, size * 2.2, 8) for i in range(3)], -1)
    for d, k in zip(D.astype(np.float32), f): out += np.sin(P @ d + k)
    return out / math.sqrt(n / 2) / 1.6

def creases(P, N, buttons, studs):
    """Fine folds the model is too coarse for: gathers that run out from every button, and slack creases between them. Height in metres."""
    h = np.zeros(P.shape[:2], np.float32)
    for k, (c, a, big) in enumerate([(*b, 1) for b in buttons] + [(*b, 0) for b in studs]):
        d = P - c; r = np.linalg.norm(d, axis=-1); R = .055 if big else .042; on = r < R * 3.2
        if not on.any(): continue
        t = unit(np.cross(a, (.3, .9, .2))); q = d[on]; g = np.arctan2(q @ np.cross(a, t), q @ t); z = r[on]; rr = np.random.default_rng(90 + k); s = np.zeros(len(z))
        for f in (5, 7, 9, 12, 16): s += np.sin(f * g + rr.uniform(0, 7) + 9 * rr.uniform(-1, 1) * z / R * .4) * (9 / f) ** .4
        s = 1 - np.abs(np.clip(s / 2.6, -1, 1)); h[on] += (.0017 if big else .0017) * (s ** 2 - .4) * ss(.010, .024, z) * np.exp(-(z / R) ** 1.6)
    n = waves(P, 3, .085, warp=.022); m = np.clip(waves(P, 4, .22, 12) * .7 + .55, 0, 1); h += .0006 * m * (1 - np.minimum(np.abs(n) * 1.6, 1)) ** 2
    n = waves(P, 8, .034, warp=.010); m = np.clip(waves(P, 9, .16, 12) * .8 + .35, 0, 1); h -= .00025 * m * (1 - np.minimum(np.abs(n) * 2.4, 1)) ** 2
    return h + .0005 * waves(P, 12, .05)

def textures(low, hi, woods, size, small, buttons, studs):
    V, F, U = low; B = Bench(V, F, U); H = detailed(hi); kinds = [p.kind if p.kind in ('cushion', 'arm') else 'rest' for p in LOWS]; face = np.concatenate([np.full(len(p.F), i) for i, p in enumerate(LOWS)])
    # which piece owns each texel: paint it by triangles through the position bake of one-kind meshes
    P = B.bake('POSITION'); N = B.bake('NORMAL'); plain = N.copy(); own = np.zeros((PX, PX), bool)
    for k, o in H.items():
        f = np.isin(face, [i for i, q in enumerate(kinds) if q == k]); full = B.low; u = U.reshape(-1, 3, 2)[f].reshape(-1, 2); B.low = link(mesh('part', V, F[f], u, B.m, 75)); a = B.bake('NORMAL', high=o, reach=.010 if k == 'cushion' else .006); c = B.bake('POSITION')
        bpy.data.objects.remove(B.low); B.low = full; got = (np.abs(c).sum(-1) > 1e-6) & (np.linalg.norm(a, axis=-1) > .5) & (np.linalg.norm(a, axis=-1) < 1.5) & ((a * N).sum(-1) > .1); N[got] = a[got]; own |= got
    print('[chair] fine normals on %.0f%% of the used atlas' % (100 * own.sum() / max((np.abs(P).sum(-1) > 1e-6).sum(), 1)), flush=True)
    N = unit(N); on = np.abs(P).sum(-1) > 1e-6
    for o in H.values(): o.hide_render = True
    bpy.ops.object.select_all(action='DESELECT'); w = scene.world or bpy.data.worlds.new('w'); scene.world = w; w.light_settings.distance = .16; wood = [link(mesh('w', *WOOD_LOW, B.m, 40))]; ao = B.bake('AO', spp=48)[..., 0]; [bpy.data.objects.remove(o) for o in wood]
    n = B.bake('NORMAL', normal=N, space='TANGENT'); mm = size / PX; y, x = np.mgrid[0:PX, 0:PX] * mm
    step = np.linalg.norm(np.stack([np.gradient(P[..., i], axis=1) for i in range(3)], -1), axis=-1); k = np.where(np.clip(smooth(smooth(step, 0, 3), 1, 3), .5 * mm, 2.4 * mm) > 1.4 * mm, 1 / .55, 1.)      # metres per texel: the small islands
    h = creases(P.astype(np.float32), N, buttons, studs); h = smooth(smooth(h, 0, 2), 1, 2); gy, gx = np.gradient(h, mm); gx, gy = np.clip(gx / k, -.6, .6), np.clip(gy / k, -.6, .6)
    edge = ~on; e = smooth(smooth(edge.astype(np.float32), 0, 3), 1, 3) > .01; gx[e] = gy[e] = 0
    # scanned grain (0.5 m square). Column 0.39 of the scan is a stitched seam, so mirror the clean part instead of tiling across it
    scan = C + 'tex/fabric_leather_02/'; X, Y = x * k * 1.15 / .5, y * k * 1.15 / .5; q = np.abs(X % 1.8 - .9); sign = np.where(X % 1.8 < .9, -1, 1); iu = ((.43 + q) * 2048).astype(int) % 2048; iv = (Y * 2048).astype(int) % 2048
    g = pixels(scan + 'nor_gl.jpg')[iv, iu] * 2 - 1; g[..., 0] *= sign; arm = pixels(scan + 'arm.jpg')[iv, iu, 1]; dif = pixels(scan + 'diffuse.jpg')[iv, iu].mean(-1)
    def pack(grain): nz = np.maximum(n[..., 2:], .2); return unit(np.concatenate([n[..., :2] / nz + grain * g[..., :2] / np.maximum(g[..., 2:], .3) - np.stack([gx, gy], -1), np.ones((PX, PX, 1))], -1))
    full = unit(B.bake('NORMAL', normal=pack(.35)))       # object space again, with the folds: for the light
    lamp = lit(P, on, [*hi, *woods]); fine = unit(B.bake('NORMAL', normal=pack(GRIT))); f = unlit(fine, plain, P, lamp)[0]; full, matt = unlit(full, plain, P, lamp); f = unit(B.bake('NORMAL', normal=f, space='TANGENT'))
    write('leather_nor', f * .5 + .5); half = lambda A: A.reshape(PX // 2, 2, PX // 2, 2, -1).mean((1, 3))
    lap = lambda a: (np.gradient(a[..., 0], axis=1) + np.gradient(a[..., 1], axis=0)); m_ = pack(.0); fold = np.clip(lap(smooth(smooth(m_, 0, 6), 1, 6)) * 14, -1, 1); fold[e] = 0
    glow = sheen(full, P, small); glow = smooth(smooth(glow, 0, 3), 1, 3); glow = glow / (1 + .7 * glow); worn = (dif - dif.mean()) / dif.std(); dark = .30 + .70 * np.clip(ao, 0, 1) ** 1.2
    ro = np.clip(.49 + (arm - arm.mean()) * .18 - .05 * fold + .14 * (1 - ao), .34, .78); matt = smooth(smooth(matt, 0, 3), 1, 3); ro = ro + (.93 - ro) * matt; write('leather_arm', half(np.dstack([np.ones_like(ro), ro, np.zeros_like(ro)])))
    col = (1 + .06 * np.clip(worn, -2, 2))[..., None] * LEATHER_TINT; col = ((np.maximum(col, 0) ** 2.2 * (np.exp(.40 * fold) * dark)[..., None] + (glow * dark)[..., None] * GLOSS)) ** (1 / 2.2); write('leather_col', half(col))
LEATHER_TINT = np.array([.082, .079, .076]); GLOSS = np.array([.102, .095, .087]); GRIT = .55      # colours, and the strength of the scanned grain

def lit(P, on, everything):
    """How much of the floor lamp really reaches each texel, 0..1: rays past the whole chair to its shade opening, on a coarse grid."""
    n = 8; Q = P[n // 2::n, n // 2::n]; O = on[n // 2::n, n // 2::n]; t = tree(everything); c = in_chair((1.60, 1.38, 1.36)); r = np.random.default_rng(6); spots = c + r.normal(size=(10, 3)) * .05; out = np.zeros(O.shape)
    for i, j in zip(*np.nonzero(O)):
        q = Q[i, j]
        for a in spots: d = unit(a - q); out[i, j] += t.ray_cast(Vector(q + d * .012), Vector(d))[0] is None
    k = smooth(smooth(O.astype(float), 0, 2), 1, 2); out = np.where(O, out / len(spots), 0); out = smooth(smooth(out, 0, 2), 1, 2) / np.maximum(k, 1e-3)
    return np.clip(smooth(smooth(np.repeat(np.repeat(out, n, 0), n, 1), 0, 6), 1, 6), 0, 1)
def unlit(N, low, P, lamp):
    """Where the chair itself keeps the lamp off, the browser still shines it on. Two things follow there: the crease must face the lamp just
    as much as the smooth surface under it, or the site's shader lightens or darkens it with a hard edge; and the leather must be matt.
    Gives the new normals and how matt, 0..1."""
    L = unit(in_chair((1.60, 1.38, 1.40)) - P); g = (low * L).sum(-1); w = 1 - ss(.15, .75, lamp); M = N
    for _ in range(3): M = unit(M + L * (w * (g - (M * L).sum(-1)))[..., None])
    return M, ss(-.25, -.02, np.maximum(g, (N * L).sum(-1))) * np.maximum(w, .45 * (1 - ss(.10, .50, g)))      # and matt where it only grazes
def sheen(N, P, small):
    """The soft light the lit wall leaves on polished leather, seen from the arrival camera. The runtime dims reflections where the bake is
    dark, which leaves black leather looking like felt, so this goes into the colour."""
    c = np.clip((N * unit(VIEW + GLOW)).sum(-1), 0, 1); up = np.clip((N * unit(VIEW + np.array([0, -.2, 1.]))).sum(-1), 0, 1); return .85 * c ** 26 + .50 * up ** 18

LOWS, WOOD_LOW = [], ()
def make():
    global WOOD_LOW
    os.makedirs(DATA, exist_ok=True)
    if os.path.exists(DATA + 'chair.bin') and 'AH_CHAIR' not in os.environ: sys.exit(DATA + ' exists: choose a new REV')
    hi = source(); low = seen([Part(p.V.copy(), p.F, p.kind) for p in hi]); low = [lighter(p) for p in low]; count = {}
    for p in low: count[p.kind] = count.get(p.kind, 0) + len(p.F)
    leather = [p for p in low if p.kind not in WOODEN]; wood = [p for p in low if p.kind in WOODEN]; LOWS[:] = leather
    V, F, U, size, small = unwrap(leather); WOOD_LOW = timber(wood); print('[chair] triangles', count, 'total', len(F) + len(WOOD_LOW[1]), flush=True)
    with open(DATA + 'chair.bin', 'wb') as f: np.savez_compressed(f, **{a + b: v.astype(np.int32 if b == 'F' else np.float32) for a, q in (('leather', (V, F, U)), ('wood', WOOD_LOW)) for b, v in zip('VFU', q)})
    def spot(p):
        q = p.V.mean(0); return q, unit((FOCUS - q) * (0, 1, 1)) if p.kind == 'button' else (q, unit(q - (math.copysign(.376, q[0]), q[1], q[2])))[1]
    textures((V, F, U), [p for p in hi if p.kind not in WOODEN], [p for p in hi if p.kind in WOODEN], size, small, [spot(p) for p in hi if p.kind == 'button'], [spot(p) for p in hi if p.kind == 'stud'])

# ------------------------------------------------------------------ the chair
def build():
    with open(DATA + 'chair.bin', 'rb') as f: D = dict(np.load(f))
    m = {'leather': mat('chair_leather', col=DATA + 'leather_col.png', roughtex=DATA + 'leather_arm.png', nortex=DATA + 'leather_nor.png'), 'wood': mat('chair_walnut', 'walnut_veneer', (.27, .220, .155), nor=.9)}
    r = empty('lounge_chair', *PLACE); r.scale = (SCALE,) * 3
    for k, sharp in (('leather', 75), ('wood', 40)): o = link(mesh('chair_' + k, D[k + 'V'], D[k + 'F'], D[k + 'U'], m[k], sharp), r)
    w = o.modifiers.new('flat', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100        # long thin triangles would shade the slabs in wedges

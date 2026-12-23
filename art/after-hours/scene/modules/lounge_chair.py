"""The lounge chair: our own design. Two walnut ply shells with a gap between them, a pair of bent-ply loop arms carried on a steel
rail, black leather pads (a seat with a front roll, a back in four rows, a loose head roll) and a swivel column on a floor ring.

build() bends flat pads onto the shells. The pads are inflated once by a cloth simulation and stored with their texture atlas in
AH_ASSETS/chair/<REV>, because simulating them takes minutes and is not bit-for-bit repeatable. To make them again, choose a new REV
(shared files are never changed) and run from the worktree root. It uses the CPU only:

  $B --python-expr "import sys; sys.path.insert(0, 'art/after-hours'); from scene.modules import lounge_chair as c; c.make()"

AH_CHAIR=<folder> reads and writes another folder, for trials. The grain comes from the scan in tex/fabric_leather_02.

Chair space: origin on the floor under the column, front to -Y. Pad space: x across, s up the shell, w out of it."""
import numpy as np
from ..kit import *
from ..materials import *

GROUP = 'props'
REV = 'r1'
DATA = os.environ.get('AH_CHAIR', C + 'chair/' + REV) + '/'
PLACE = (1.20, .52, .012), math.radians(-38)            # where the first chair stood; the ring rests on the rug

# ------------------------------------------------------------------ the two shell surfaces
class Surface:
    """A profile curve in the YZ plane, given by its direction at stations along its length, with a cross curve on top."""
    def __init__(self, start, stations, cross):
        s = np.linspace(-.2, 1.2, 2801); a = np.radians(np.interp(s, *zip(*stations)))
        k = np.hanning(161); a = np.convolve(np.pad(a, 80, 'edge'), k / k.sum(), 'valid')
        d = s[1] - s[0]; y = np.cumsum(np.cos(a)) * d; z = np.cumsum(np.sin(a)) * d; i = np.searchsorted(s, 0)
        self.s, self.y, self.z, self.cross = s, y - y[i] + start[0], z - z[i] + start[1], cross
    def at(self, x, s):
        dy, dz = self.cross(x, s)
        return np.stack([x, np.interp(s, self.s, self.y) + dy, np.interp(s, self.s, self.z) + dz], -1)
    def bend(self, P):
        x, s, w = P[..., 0], P[..., 1], P[..., 2]; e = .004
        n = np.cross(self.at(x + e, s) - self.at(x - e, s), self.at(x, s + e) - self.at(x, s - e))
        return self.at(x, s) + n / np.linalg.norm(n, axis=-1, keepdims=True) * w[..., None]
SEAT = Surface((-.478, .290), [(0, 26), (.07, 0), (.13, -8), (.7, -8)], lambda x, s: (0, .062 * np.abs(x / .325) ** 2.7))
BACK = Surface((.185, .285), [(0, 52), (.16, 59), (.36, 65), (.58, 70), (.8, 78)], lambda x, s: (-x * x / (2 * (.60 + .40 * s)) - .045 * np.abs(x / .335) ** 6, 0))
_s = np.linspace(-.1, .95, 211); _w = np.interp(_s, (0, .18, .42, .62, .8), (.292, .322, .343, .325, .272))
WING = _s[20:-20], np.convolve(_w, np.ones(41) / 41, 'valid')      # half width of the back shell: widest at the shoulders
TH = .014                                                # shell and arm thickness

# ------------------------------------------------------------------ pads: size, seams across (fractions of the length), softness
PADS = {   # w, h: size; edge: height of the side; t: height of the middle before inflating; at: s of the lower end, x scale is 1
    'seat': dict(w=.620, h=.585, edge=.088, t=.118, seams=(.250,), deep=.066, on='SEAT', at=.026, press=3.2, grow=.018, g=(0, 0, -.5)),
    'back': dict(w=.560, h=.560, edge=.054, t=.092, seams=(.240, .485, .735), deep=.034, on='BACK', at=.062, press=4.2, grow=.018, g=(0, -1.6, -.5)),
    'head': dict(w=.430, h=.158, edge=.040, t=.094, seams=(), deep=0, on='BACK', at=.634, press=5.5, grow=.016, g=(0, -2, -.5)),
}
ATLAS = 1.26                                             # metres across the texture square
# island origins in the atlas, metres: top panel, then the side in two halves
SPOT = {'seat': [(.60, .02), (.01, .635), (.01, .733)], 'back': [(.01, .02), (.01, .831), (.01, .895)], 'head': [(.01, .965), (.45, .965), (.45, 1.019)]}
STEP = .0065                                             # simulation grid
LOW = 3                                                  # every third grid line goes into the exported mesh
K = 8                                                    # rows up the side
P = 9                                                    # corner tightness

def outline(a, b, w, h):
    """Unit square to a rounded rectangle centred on 0."""
    k = 1 / (1 + P); return a * (1 - k * np.abs(b) ** P) * w / 2, b * (1 - k * np.abs(a) ** P) * h / 2
def rim(A):
    """The border of a grid [rows, cols, ...], anticlockwise from the front left corner."""
    return np.concatenate([A[0, :-1], A[:-1, -1], A[-1, :0:-1], A[:0:-1, 0]])
def counts(d): return round(d['w'] / STEP / 4) * 4, round(d['h'] / STEP / 4) * 4

def simulate(name):
    """Inflate one pad over a flat shell. Seam rows are held down, and the leather is cut slightly too large so it puckers."""
    d = PADS[name]; nu, nv = counts(d); a, b = np.meshgrid(np.linspace(-1, 1, nu + 1), np.linspace(-1, 1, nv + 1))
    x, y = outline(a, b, d['w'], d['h']); m = np.maximum(np.abs(a), np.abs(b))
    r = np.random.default_rng(sum(map(ord, name)))
    z = d['edge'] + (d['t'] - d['edge']) * (1 - m ** 4)
    rows = [round((q + 1) / 2 * nv) for q in (2 * np.array(d['seams']) - 1)] if d['seams'] else []
    for q in rows: z -= (z - d['deep']) * np.exp(-((np.arange(nv + 1) - q) / 1.6) ** 2)[:, None] * (1 - np.abs(a) ** 14)
    nz = sum(np.sin(a * r.uniform(-9, 9) + b * r.uniform(-9, 9) + r.uniform(0, 7)) for _ in range(14)) / 14
    z += .0022 * nz * (m < .97)
    top = np.stack([x, y, z], -1); T = (nv + 1) * (nu + 1); idx = np.arange(T).reshape(nv + 1, nu + 1); R = rim(idx); M = len(R)
    V = [top.reshape(-1, 3)]; ring = rim(top)
    for k in range(1, K + 1):
        q = ring.copy(); q[:, 2] *= 1 - k / K; q[:, :2] *= 1 + .012 * math.sin(math.pi * k / K); V.append(q)
    V.append(np.zeros((1, 3))); V = np.concatenate(V); sid = np.vstack([R] + [T + (k - 1) * M + np.arange(M) for k in range(1, K + 1)])
    F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(nv) for i in range(nu)]
    F += [(sid[k + 1, i], sid[k + 1, (i + 1) % M], sid[k, (i + 1) % M], sid[k, i]) for k in range(K) for i in range(M)]
    F += [(len(V) - 1, sid[K, (i + 1) % M], sid[K, i]) for i in range(M)]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], [tuple(map(int, f)) for f in F]); ob = link(bpy.data.objects.new(name, me))
    pin = ob.vertex_groups.new(name='pin'); pin.add([int(i) for i in sid[K]] + [len(V) - 1], 1, 'REPLACE'); pin.add([int(i) for i in R], .35, 'REPLACE')
    for q in rows: pin.add([int(i) for i in idx[q, 2:-2]], .9, 'REPLACE')
    gr = ob.vertex_groups.new(name='grow')
    for i, v in enumerate(np.concatenate([(np.clip(.5 + 1.6 * nz, 0, 1) * (m < 1)).ravel(), np.append(r.uniform(.2, .8, (K, M // 6 + 1)).repeat(6, 1)[:, :M].ravel(), 0)])): gr.add([i], float(v), 'REPLACE')
    c = ob.modifiers.new('c', 'CLOTH'); s = c.settings; c.point_cache.frame_end = 90
    s.quality = 12; s.mass = .12; s.air_damping = 4; s.vertex_group_mass = 'pin'; s.pin_stiffness = 6
    s.tension_stiffness = s.compression_stiffness = 60; s.shear_stiffness = 25; s.bending_stiffness = 2.2
    s.tension_damping = s.compression_damping = 12; s.shear_damping = 8; s.bending_damping = 1.5
    s.use_pressure = True; s.uniform_pressure_force = d['press']; s.use_pressure_volume = False
    s.vertex_group_shrink = 'grow'; s.shrink_min = -d['grow'] * .4; s.shrink_max = -d['grow'] * 1.6
    s.effector_weights.gravity = 1; scene.gravity = d['g']; c.collision_settings.use_collision = False
    for f in range(1, 91): scene.frame_set(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); O = np.empty(len(V) * 3); e.data.vertices.foreach_get('co', O); O = O.reshape(-1, 3)
    print('[chair]', name, 'top', O[:T, 2].max().round(4), 'moved', np.abs(O - V).max().round(4), flush=True)
    bpy.data.objects.remove(ob)
    return dict(top=O[:T].reshape(nv + 1, nu + 1, 3), side=O[sid], rest=top[..., :2], rows=np.array(rows, int))

# ------------------------------------------------------------------ building meshes from grids of points
class Mesh:
    def __init__(self): self.v, self.f, self.uv, self.m, self.n = [], [], [], [], 0
    def grid(self, Q, U, mat=0, close=False, flip=False):
        """Rows x columns of points. Seen from outside, columns run right and rows run up."""
        r, c = Q.shape[:2]; i = self.n + np.arange(r * c).reshape(r, c); self.v.append(Q.reshape(-1, 3)); self.n += r * c
        if close: i = np.hstack([i, i[:, :1]])
        u = np.broadcast_to(U, (i.shape[0], i.shape[1], 2))
        o = [(0, 0), (0, 1), (1, 1), (1, 0)][::-1 if flip else 1]
        k = [np.s_[y:i.shape[0] - 1 + y, x:i.shape[1] - 1 + x] for y, x in o]
        self.f.append(np.stack([i[q] for q in k], -1).reshape(-1, 4)); self.uv.append(np.stack([u[q] for q in k], 2).reshape(-1, 2))
        self.m.append(np.full(len(self.f[-1]), mat)); return self
    def make(self, name, mats, parent, sharp=50, weld=1e-5):
        V = np.concatenate(self.v); F = np.concatenate(self.f); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], F.tolist())
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(self.uv).astype(np.float32).ravel())
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', np.concatenate(self.m).astype(np.int32))
        bm = bmesh.new(); bm.from_mesh(me)
        if weld: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=weld)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges); bm.to_mesh(me); bm.free()
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        return link(bpy.data.objects.new(name, me), parent)

def along(Q): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
def resample(Q, n):
    t = along(Q); return np.stack([np.interp(np.linspace(0, t[-1], n), t, Q[:, i]) for i in range(Q.shape[1])], -1)
def fillet(pts, r, n=8):
    """A polyline with rounded corners."""
    pts = [np.array(p, float) for p in pts]; out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); h = math.acos(np.clip(u @ v, -1, 1)) / 2
        t = r / math.tan(h); o = b + (u + v) / np.linalg.norm(u + v) * r / math.sin(h); p, q = b + u * t - o, b + v * t - o; w = math.pi - 2 * h
        out += [o + (p * math.sin((1 - k / n) * w) + q * math.sin(k / n * w)) / math.sin(w) for k in range(n + 1)]
    return np.array(out + [pts[-1]])

def sweep(name, Q, side, width, th, mats, parent, bevel=.002, seg=2, ply=False, round_ends=0, off=(0, 0)):
    """A flat bar along points Q. `side` is the direction of its width; plies show on the narrow edges."""
    Q = np.asarray(Q, float); n = len(Q); t = np.gradient(Q, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    S = np.broadcast_to(np.asarray(side, float), Q.shape); S = S - (S * t).sum(1, keepdims=True) * t; S = S / np.linalg.norm(S, axis=1, keepdims=True); N = np.cross(S, t)
    w = np.broadcast_to(np.asarray(width, float), (n,)) / 2; L = along(Q)
    if round_ends:
        e = np.minimum(L, L[-1] - L); w = w * np.sqrt(np.clip(1 - (1 - np.minimum(e / round_ends, 1)) ** 2, .02, 1))
    b = min(bevel, th / 2 - 1e-4); arc = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.pi / 2, seg + 1)]
    sec = [(1, 1, c, s) for c, s in arc] + [(-1, 1, -s, c) for c, s in arc] + [(-1, -1, -c, -s) for c, s in arc] + [(1, -1, s, -c) for c, s in arc]
    G = np.stack([Q + S * (sx * (w - b) + b * cx)[:, None] + N * (sy * (th / 2 - b) + b * cy) for sx, sy, cx, cy in sec], 1)
    G = np.concatenate([G, G[:, :1]], 1); m = Mesh(); g = seg + 1
    face = lambda i, j: np.stack([np.broadcast_to(((G[:, i:j] - Q[:, None]) * S[:, None]).sum(-1) / 1.8 + off[0], (n, j - i)), np.broadcast_to(L[:, None] / 1.8 + off[1], (n, j - i))], -1)
    edge = lambda i, j: np.stack([np.broadcast_to(L[:, None] / .16, (n, j - i)), ((G[:, i:j] - Q[:, None]) * N[:, None]).sum(-1) / th + .5], -1)
    if ply:
        for i, j, k in ((g - 1, g + 1, 0), (g, 2 * g, 1), (2 * g - 1, 3 * g, 1), (3 * g - 1, 3 * g + 1, 0), (3 * g, 4 * g + 1, 1), (0, g, 1)):
            m.grid(G[:, i:j], edge(i, j) if k else face(i, j), k, flip=True)
    else: m.grid(G, face(0, G.shape[1]), flip=True)
    for i, f in ((0, False), (-1, True)):                # end caps: a strip between the two broad sides
        h = len(sec) // 2; A = G[i, :h]; B_ = G[i, h:2 * h][::-1]; m.grid(np.stack([A, B_]), np.full((2, h, 2), .5), 1 if ply else 0, flip=f)
    return m.make(name, mats, parent)

def pipe(name, Q, r, m, parent, uv=(.93, .93), seg=6):
    """A closed welt cord. It takes a plain patch of the leather atlas."""
    t = np.roll(Q, -1, 0) - np.roll(Q, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); mid = Q.mean(0); o = Q - mid
    a = o - (o * t).sum(1, keepdims=True) * t; a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(t, a)
    q = 2 * np.pi * np.arange(seg) / seg; G = Q[:, None] + r * (np.cos(q)[None, :, None] * a[:, None] + np.sin(q)[None, :, None] * b[:, None])
    G = np.concatenate([G, G[:1]]); G = np.concatenate([G, G[:, :1]], 1); L = np.linspace(0, 1, len(G))
    U = np.stack(np.broadcast_arrays(uv[0] + .05 * np.abs((L * 24) % 2 - 1)[:, None], uv[1] + .012 * np.abs(np.linspace(-1, 1, seg + 1))[None]), -1)
    return Mesh().grid(G, U).make(name, [m], parent, 80)

def shell(name, srf, L, hw, m, ply, parent, nu, nv, corner):
    """A moulded ply sheet. hw(s) is its half width."""
    a, b = np.meshgrid(np.sin(np.linspace(-1, 1, nu + 1) * 1.25) / math.sin(1.25), np.sin(np.linspace(-1, 1, nv + 1) * 1.25) / math.sin(1.25)); k = 1 / (1 + corner)
    def sheet(inset, w):
        s = L / 2 + b * (1 - k * np.abs(a) ** corner) * (L / 2 - inset); x = a * (1 - k * np.abs(b) ** corner) * (hw(s) - inset)
        return np.stack([x, s, np.full_like(x, w)], -1)
    h, e = TH / 2, .0024; M = Mesh(); f = sheet(e, h); uv = lambda Q: Q[..., :2] / 1.8 + (rng.random(), rng.random())
    M.grid(srf.bend(f), uv(f), 0); g = sheet(e, -h); M.grid(srf.bend(g), uv(g), 0, flip=True)
    prof = [(e, h), (e * .29, h - e * .29), (0, h - e), (0, 0), (0, e - h), (e * .29, e * .29 - h), (e, -h)]
    R = np.stack([rim(srf.bend(sheet(*q))) for q in prof[::-1]]); l = np.append(along(R[3]), 0); R = np.concatenate([R, R[:, :1]], 1); l[-1] = l[-2] + .02
    M.grid(R, np.stack(np.broadcast_arrays(l[None] / .16, np.array([w / TH + .5 for _, w in prof[::-1]])[:, None]), -1), 1)
    return M.make(name, [m, ply], parent)

# ------------------------------------------------------------------ pads as low-polygon meshes
def smooth(A, axis, n=1, wrap=False):
    for _ in range(n):
        p = np.take(A, range(-1, A.shape[axis] + 1), axis, mode='wrap' if wrap else 'clip'); s = lambda i: np.take(p, range(i, i + A.shape[axis]), axis)
        A = (s(0) + 2 * s(1) + s(2)) / 4
    return A
def picks(n, step, keep=()):
    """Grid lines to keep: regular spacing between the kept lines, with a close pair either side of a seam."""
    k = [0, *keep, n]; out = set(k)
    for a, b in zip(k, k[1:]):
        lo, hi = a + (2 if a else 1), b - (2 if b < n else 1); q = max(1, round((hi - lo) / step)); out |= {lo + round(i * (hi - lo) / q) for i in range(q + 1)}
    return sorted(out)
def pad_grids(name, D, step):
    """Low-polygon top and side of a pad, in pad space with s from 0, and their atlas positions in metres."""
    d = PADS[name]; top, side, rest = D['top'], D['side'], D['rest']; nv, nu = top.shape[0] - 1, top.shape[1] - 1; rows = [int(r) for r in D['rows']]
    if step > 1:
        q = smooth(smooth(top, 0), 1); q[0], q[-1], q[:, 0], q[:, -1] = top[0], top[-1], top[:, 0], top[:, -1]
        for r in rows: q[r] = smooth(top, 1)[r]
        top = q
    I, J = (picks(nv, step, rows), picks(nu, step)) if step > 1 else (range(nv + 1), range(nu + 1)); I, J = list(I), list(J)
    T = top[np.ix_(I, J)]; UT = rest[np.ix_(I, J)] + (d['w'] / 2 + SPOT[name][0][0], d['h'] / 2 + SPOT[name][0][1])
    g = rim(np.arange((nv + 1) * (nu + 1)).reshape(nv + 1, nu + 1)); want = set(rim(np.arange((nv + 1) * (nu + 1)).reshape(nv + 1, nu + 1)[np.ix_(I, J)]).tolist())
    cols = [i for i, v in enumerate(g) if v in want] + [0]; up = [0, 2, 5, 8] if step > 1 else range(K + 1)
    S = side[list(up)][::-1][:, cols]; l = np.append(along(rim(rest)), 0); l[-1] = l[-2] + STEP; l = l[[*cols[:-1], -1]]; wv = np.array([d['edge'] * (1 - k / K) for k in up])[::-1]
    half = len(cols) // 2; out = [(T, UT)]
    for (ou, ov), s in zip(SPOT[name][1:], (np.s_[:half + 1], np.s_[half:])):
        out.append((S[:, s], np.stack(np.broadcast_arrays(l[s][None] - l[s][0] + ou, wv[:, None] + ov), -1)))
    lift = np.array([0, d['h'] / 2, 0]); return [(q + lift, u) for q, u in out]

def pad_mesh(name, D, step, place):
    m = Mesh()
    for q, u in pad_grids(name, D, step): m.grid(place(q), u / ATLAS)
    return m

SAG = {'seat': lambda x, s: 1 - .15 * np.exp(-(x / .17) ** 2 - ((s - .37) / .16) ** 2), 'back': lambda x, s: 1 - .08 * np.exp(-(x / .19) ** 2 - ((s - .24) / .22) ** 2), 'head': lambda x, s: 1 - .10 * np.exp(-(x / .10) ** 2)}
def seated(name, lift=0):
    """Pad space to chair space: the dent where people sit, then the curve of the shell."""
    d = PADS[name]; srf = globals()[d['on']]
    def f(q):
        q = q.copy(); q[..., 2] = q[..., 2] * SAG[name](q[..., 0], q[..., 1]) + TH / 2 + .001 + lift; q[..., 1] += d['at']; return srf.bend(q)
    return f

# ------------------------------------------------------------------ texture atlas
def bake_normals(D, px):
    """Creases of the simulated leather as a tangent-space map for the low-polygon pads. Both share one atlas, so nothing is ray cast:
    the fine mesh bakes its own object-space normals, then the coarse mesh converts them."""
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 1; out = None
    im = [bpy.data.images.new('atlas_%d' % i, px, px, float_buffer=True) for i in (0, 1)]
    for i in im: i.colorspace_settings.name = 'Non-Color'
    flat = {n: (lambda o: lambda q: q + (o * 2., 0, 0))(k) for k, n in enumerate(D)}
    for i, step in enumerate((1, LOW)):
        obs = []
        m = bpy.data.materials.new('bake%d' % i); m.use_nodes = True; nt = m.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im[i]
        if i:
            s = nt.nodes.new('ShaderNodeTexImage'); s.image = im[0]; n = nt.nodes.new('ShaderNodeNormalMap'); n.space = 'OBJECT'
            nt.links.new(s.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], nt.nodes['Principled BSDF'].inputs['Normal'])
        nt.nodes.active = t
        for n in D: obs.append(pad_mesh(n, D[n], step, flat[n]).make('b_' + n, [m], None, 180))
        bpy.ops.object.select_all(action='DESELECT')
        for o in obs: o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
        bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT' if i else 'OBJECT', margin=12, use_clear=True); bpy.data.objects.remove(o)
        q = np.empty(px * px * 4, np.float32); im[i].pixels.foreach_get(q); out = q.reshape(px, px, 4)[..., :3] * 2 - 1
    return out                                           # rows run up, like texture coordinates

def pixels(path):
    i = img(path, True); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(h, w, 4)[..., :3]
def write(name, A):
    h, w = A.shape[:2]; i = bpy.data.images.new(name, w, h); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()); i.filepath_raw = DATA + name + '.png'; i.file_format = 'PNG'; i.save()

def atlas(D, px=2048):
    n = bake_normals(D, px); mm = ATLAS / px; y, x = np.mgrid[0:px, 0:px] * mm
    # scanned grain (0.5 m square). Column 0.39 of the scan is a stitched seam, so mirror the clean part instead of tiling across it
    scan = C + 'tex/fabric_leather_02/'; q = np.abs((x * 1.15 / .5) % 1.8 - .9); u = .43 + q; sign = np.where((x * 1.15 / .5) % 1.8 < .9, -1, 1)
    iu = (u * 2048).astype(int) % 2048; iv = (y * 1.15 / .5 * 2048).astype(int) % 2048
    g = pixels(scan + 'nor_gl.jpg')[iv, iu] * 2 - 1; g[..., 0] *= sign; arm = pixels(scan + 'arm.jpg')[iv, iu, 1]; dif = pixels(scan + 'diffuse.jpg')[iv, iu].mean(-1)
    h = np.zeros((px, px)); thread = np.zeros((px, px))
    def stitches(o, lo, hi, c, axis):
        """A row of stitches sunk into the leather. o: island origin; c: position across; lo..hi: range along."""
        s, t = (x - o[0], y - o[1]) if axis == 0 else (y - o[1], x - o[0]); on = (s > lo) & (s < hi) & (np.abs(t - c) < .008); f = (s / .0062) % 1
        dash = np.clip(1 - (np.abs(f - .5) / .36) ** 4, 0, 1) * np.clip(1 - ((t - c) / .0012) ** 2, 0, 1)
        h[on] += (.0007 * dash - .0011 * np.exp(-((t - c) / .0022) ** 2))[on]; thread[on] = np.maximum(thread, dash)[on]
    for k, d in PADS.items():
        o = SPOT[k][0]; w_, h_ = d['w'], d['h']
        for q in d['seams']:
            for e in (-.0085, .0085): stitches(o, .02, w_ - .02, q * h_ + e, 0)
        for i in (1, 2): stitches(SPOT[k][i], 0, w_ + h_, d['edge'] - .010, 0)
        for c in (.011, h_ - .011): stitches(o, .035, w_ - .035, c, 0)
        for c in (.011, w_ - .011): stitches(o, .035, h_ - .035, c, 1)
    gy, gx = np.gradient(h, mm)
    nz = np.maximum(n[..., 2:], .2); f = np.concatenate([n[..., :2] / nz + 1.1 * g[..., :2] / np.maximum(g[..., 2:], .3) - np.stack([gx, gy], -1), np.ones((px, px, 1))], -1)
    f /= np.linalg.norm(f, axis=-1, keepdims=True); write('leather_nor', f * .5 + .5)
    crease = np.clip(np.hypot(n[..., 0], n[..., 1]) * .9, 0, 1); worn = (dif - dif.mean()) / dif.std()
    half = lambda A: A.reshape(px // 2, 2, px // 2, 2, -1).mean((1, 3))
    ro = np.clip(.46 + (arm - arm.mean()) * .32 + .05 * crease + .15 * thread, .36, .72); write('leather_arm', half(np.dstack([np.ones_like(ro), ro, np.zeros_like(ro)])))
    col = (1 + .07 * np.clip(worn, -2, 2) + .25 * crease)[..., None] * (.186, .170, .157) + thread[..., None] * .022; write('leather_col', half(col))

def make():
    os.makedirs(DATA, exist_ok=True); D = {}
    if os.path.exists(DATA + 'leather_nor.png') and 'AH_CHAIR' not in os.environ: sys.exit(DATA + ' exists: choose a new REV')
    for n in PADS: D[n] = simulate(n); np.savez_compressed(DATA + n + '.npz', **{k: v.astype(np.float32 if v.dtype.kind == 'f' else np.int32) for k, v in D[n].items()})
    atlas(D)
    # laminated edge: nine plies, the faces dark like the veneer
    t = np.random.default_rng(3); r = np.arange(64) / 64 * 9; i = r.astype(int); c = np.where((i % 2 == 0)[:, None], (.36, .22, .13), (.66, .49, .32)) * (1 - .55 * np.exp(-(np.minimum(r % 1, 1 - r % 1) / .10) ** 2))[:, None]
    a = c[:, None] * (1 + .10 * np.repeat(np.cumsum(t.normal(0, .3, (9, 512)), 1) * .3, 8, 0)[:64, :, None]); write('ply_edge', a)

# ------------------------------------------------------------------ the chair
def build():
    D = {n: dict(np.load(DATA + n + '.npz')) for n in PADS}
    LEATHER = mat('chair_leather', col=DATA + 'leather_col.png', roughtex=DATA + 'leather_arm.png', nortex=DATA + 'leather_nor.png')
    WOOD = mat('chair_walnut', 'walnut_veneer', (.44, .26, .15), nor=.6); PLY = mat('chair_ply_edge', col=DATA + 'ply_edge.png', color=(.62, .50, .40), rough=.55)
    STEEL = mat('chair_steel', color=(.085, .078, .070), rough=.36, metal=1)
    r = empty('lounge_chair', *PLACE)

    shell('chair_seat_shell', SEAT, .635, lambda s: .328 - .012 * np.clip(s / .6, 0, 1), WOOD, PLY, r, 18, 16, 7)
    shell('chair_back_shell', BACK, .800, lambda s: np.interp(s, WING[0], WING[1]), WOOD, PLY, r, 18, 22, 6)
    for n in PADS:
        place = seated(n); g = pad_grids(n, D[n], LOW); m = Mesh()
        for q, u in g: m.grid(place(q), u / ATLAS)
        m.make('chair_pad_' + n, [LEATHER], r, 60)
        t = rim(g[0][0]).copy(); o = t[:, :2] - (0, PADS[n]['h'] / 2); t[:, :2] += o / np.linalg.norm(o, axis=1, keepdims=True) * .0015; pipe('chair_welt_' + n, place(t), .0042, LEATHER, r)

    for x in (-.115, .115):                              # the head roll hangs from two straps over the top edge
        s_, w_ = zip((.760, .040), (.786, .030), (.8022, .008), (.8026, -.004), (.790, -.0095), (.70, -.0095)); q = BACK.bend(np.column_stack([np.full(6, x), s_, w_]))
        sweep('chair_head_strap', resample(q, 22), (1, 0, 0), .024, .003, [LEATHER], r, .001, 1, off=(.94, .93))
    F = (math.pi, 0, 0); ease = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
    under = lambda x, y: np.interp(y, SEAT.y, SEAT.z) + SEAT.cross(x, 0)[1] - TH / 2
    foot = lambda y: .250 + (.02 - y) * .137              # middle of the arm strip where it runs under the seat
    bolt = lambda n, p, rot, k=1: lathe(n, [(0, .0045), (.0055 * k, .0045), (.0085 * k, .0030), (.0090 * k, 0)], p, STEEL, 14, parent=r, rot=rot)
    out = lambda x, s: Vector(BACK.bend(np.array([x, s, 1.])) - BACK.bend(np.array([x, s, 0.]))).to_track_quat('Z', 'Y').to_euler()

    # loop arms: one bent ply strip each. A broad foot under the seat shell, which stands on it; up outside the shell and back; then
    # in behind the wing of the back shell, which is bolted to it
    PLAN = np.array([(.408, .06), (.408, .13), (.401, .20), (.378, .264), (.338, .309), (.287, .343), (.238, .361)])
    for sx in (-1, 1):
        q = resample(fillet([(.02, foot(.02)), (-.345, foot(-.345)), (-.375, .580), (.05, .5575)], .092), 34); low = np.arange(34) <= np.argmax(q[:, 1] > .40)
        u = np.where(low, ease((.02 - q[:, 0]) / .27), 1); a, b = .212 + .156 * u, .335 + .112 * u; t = along(q) / along(q)[-1]
        g = resample(smooth(resample(PLAN, 60), 0, 20), 18); L = along(g) / along(g)[-1]; w = np.concatenate([b - a + .012 * np.exp(-((t - .82) / .16) ** 2) * ~low, .079 - .008 * ease(L * 1.6)])
        q = np.vstack([np.column_stack([(a + b) / 2, q]), np.column_stack([g, .557 - .009 * L])]) * (sx, 1, 1); keep = np.append(True, np.linalg.norm(np.diff(q, axis=0), axis=1) > .004)
        sweep('chair_arm', q[keep], (1, 0, 0), w[keep], TH, [WOOD, PLY], r, .0024, 2, True, .03, (rng.random(), rng.random()))
        for x, y in ((.265, -.020), (.312, -.115)):       # steel bushings carry the edge of the seat shell on the foot
            z = foot(y) + TH / 2; lathe('chair_bushing', [(.0135, 0), (.0135, under(x, y) - z + .003)], (sx * x, y, z - .001), STEEL, 16, parent=r); bolt('chair_bolt', (sx * x, y, z - TH - .008), F)
        # steel angle: one leaf against the back shell, one under the arm
        x = np.linspace(.205, .322, 9); k = lambda s, w_: BACK.bend(np.stack([x, np.full(9, s), np.full(9, w_)], -1)) * (sx, 1, 1)
        sweep('chair_angle', k(.296, -TH / 2 - .0028), k(.32, 0)[4] - k(.27, 0)[4], .058, .005, [STEEL], r, .0014, 1)
        f = np.column_stack([smooth(resample(PLAN, 60), 0, 20)[30:58:3], np.full(10, .557 - .009 - TH / 2 - .0015)]) * (sx, 1, 1)
        sweep('chair_angle', f - (sx * .006, .008, 0), (1, 0, 0), .060, .005, [STEEL], r, .0014, 1)
        for s_ in (.272, .314): bolt('chair_bolt', BACK.bend(np.array([sx * .309, s_, TH / 2 - .0004])), out(sx * .309, s_), .95)
        for i in (22, 27): bolt('chair_bolt', (q[-18 + i - 12][0], q[-18 + i - 12][1], q[-18 + i - 12][2] + TH / 2 - .0004), (0, 0, 0), .95)

    # steel under the seat: two rails that carry the arms, and two straps up the back shell
    for y, w in ((-.115, .335), (-.020, .295)):
        z = foot(y) - TH / 2 - .004; sweep('chair_rail', [(-w, y, z), (-.15, y, z), (.15, y, z), (w, y, z)], (0, 1, 0), .036, .008, [STEEL], r, .0018, 1)
        for x in (-.12, .12): lathe('chair_spacer', [(.012, 0), (.012, max(.002, under(x, y) - z - .003))], (x, y, z + .004), STEEL, 14, parent=r)
    for sx in (-1, 1):
        s = np.linspace(.06, .40, 9); up = BACK.bend(np.stack([np.full(9, sx * .105), s, np.full(9, -TH / 2 - .012)], -1))
        q = np.concatenate([fillet([(sx * .105, -.10, .215), (sx * .105, .215, .205), tuple(up[1])], .06), up[2:]])
        sweep('chair_strap', resample(q, 26), (1, 0, 0), .034, .007, [STEEL], r, .0016, 1)
        for v in (.17, .35):
            p = BACK.bend(np.array([sx * .105, v, -TH / 2 - .0155])); n = -Vector(BACK.bend(np.array([sx * .105, v, 1.])) - p)
            rot = n.to_track_quat('Z', 'Y').to_euler(); bolt('chair_bolt', p, rot); lathe('chair_spacer', [(.010, -.010), (.010, .004)], p, STEEL, 12, parent=r, rot=rot)

    # column, swivel and floor ring
    lathe('chair_column', [(0, .088), (.040, .088), (.043, .092), (.043, .118), (.040, .122), (.027, .126), (.027, .168), (.034, .170), (.036, .173), (.036, .186), (.034, .189), (.060, .191), (.062, .194), (.062, .200), (0, .201)], (0, -.02, 0), STEEL, 36, parent=r)
    box('chair_head', (.25, .30, .014), (0, -.06, .213), STEEL, .003, 2, r, None, rot=(math.radians(-6), 0, 0))
    R = .325; a = np.linspace(0, 2 * np.pi, 73); c = [(math.cos(t) * .016, math.sin(t) * .0075) for t in np.linspace(0, 2 * np.pi, 11)]
    G = np.stack([np.stack([(R + dx) * np.cos(a), (R + dx) * np.sin(a) - .02, np.full_like(a, .0078 + dz)], -1) for dx, dz in c], 0)
    Mesh().grid(G, np.zeros((11, 73, 2))).make('chair_ring', [STEEL], r, 80)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2; d = np.array([math.cos(t), math.sin(t)]); q = np.array([(.030, .105), (.085, .103), (.150, .085), (.215, .052), (.275, .024), (.318, .011)])
        u = np.linspace(0, 1, 14); q = resample(q, 40); q = smooth(q, 0, 12); q = resample(q, 14)
        sweep('chair_spoke', np.column_stack([q[:, 0] * d[0], q[:, 0] * d[1] - .02, q[:, 1]]), (-d[1], d[0], 0), .044 - .016 * u, .013, [STEEL], r, .003, 2)

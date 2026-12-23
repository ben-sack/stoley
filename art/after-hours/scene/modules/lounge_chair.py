"""The lounge chair: our own design. One moulded walnut shell wraps the sitter from arm to arm. Its rim carries a broad solid walnut
rail that is both arms and the back's shoulder, and two loose, deep leather cushions sit inside. Low swivel base in dark steel.

build() bends flat cushions into the shell. They are inflated once by a cloth simulation and stored with their texture atlas in
AH_ASSETS/chair/<REV>, because simulating them takes minutes and is not bit-for-bit repeatable. To make them again, choose a new REV
(shared files are never changed) and run from the worktree root. It uses the CPU only:

  $B --python-expr "import sys; sys.path.insert(0, 'art/after-hours'); from scene.modules import lounge_chair as c; c.make()"

AH_CHAIR=<folder> reads and writes another folder, for trials. The grain comes from the scan in tex/fabric_leather_02.

The floor lamp stands behind the chair and the browser gives it no shadow, so any leather that faces up on the front of the back
cushion lights up as a hard white line. That is why the back has no rolls or cross seams: its front stays turned away from the lamp.

Chair space: origin on the floor under the column, front to -Y. Pad space: x across, s up the cushion, w out of it."""
import numpy as np
from ..kit import *
from ..materials import *

GROUP = 'props'
REV = 'r2'
DATA = os.environ.get('AH_CHAIR', C + 'chair/' + REV) + '/'
PLACE = (1.20, .52, .012), math.radians(-38)            # where the first chair stood; the feet rest on the rug

# ------------------------------------------------------------------ what the cushions rest on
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
SEAT = Surface((-.395, .236), [(0, -3), (.7, -5)], lambda x, s: (0, .10 * x * x))
BACK = Surface((.168, .352), [(0, 60), (.25, 66), (.6, 72)], lambda x, s: (-.62 * x * x, 0))
TH = .016                                                # shell thickness

# ------------------------------------------------------------------ cushions: size, softness and rest shape
PADS = {   # w, h: size; edge: height of the side; t: height of the middle before inflating; at: s of the lower end; fall: fuller at the low end
    'seat': dict(w=.690, h=.645, edge=.130, t=.195, seams=(), deep=0, on='SEAT', at=0, press=6.0, grow=.030, fall=0, g=(0, 0, -.5)),
    'back': dict(w=.690, h=.520, edge=.112, t=.185, seams=(), deep=0, on='BACK', at=0, press=4.5, grow=.038, fall=.20, g=(0, -2.2, -.6)),
}
ATLAS = 1.42                                             # metres across the texture square
# island origins in the atlas, metres: top panel, then the side in two halves
SPOT = {'seat': [(.02, .02), (.02, .70), (.02, .84)], 'back': [(.72, .02), (.02, .98), (.02, 1.10)]}
STEP = .0065                                             # simulation grid
LOW = 3                                                  # every third grid line goes into the exported mesh
K = 12                                                   # rows up the side
P = 7                                                    # corner tightness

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
    z = d['edge'] + (d['t'] - d['edge']) * (1 - m ** 4) * (1 - d['fall'] * b)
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
    s.tension_stiffness = s.compression_stiffness = 60; s.shear_stiffness = 25; s.bending_stiffness = 1.2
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

# ------------------------------------------------------------------ the shell: one profile carried round a rounded plan
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
HALF, FRONT, REAR = .425, .372, .385                     # plan, at the start of the lean
START = .15                                              # the profile starts this far inside the plan
rise = lambda f: .172 + .292 * ss(.150, .300, f) + .062 * ss(.45, .95, f)      # length of the profile: low lip in front, arms, back
lean = lambda f: np.radians(38 + 45 * ss(.12, .27, f) - 9 * ss(.55, .95, f))   # how upright the wall stands
def plan(n):
    """n + 1 points round the chair from the front centre, anticlockwise from above, with outward normals and f: 0 front, 1 back."""
    a = np.linspace(0, 2 * np.pi, 6001); s, c = np.sin(a), -np.cos(a); e = np.where(c < 0, 3.6, 2.5); b = np.where(c < 0, FRONT, REAR)
    r = (np.abs(s / HALF) ** e + np.abs(c / b) ** e) ** (-1 / e); Q = np.stack([r * s, r * c], -1); L = along(Q); k = np.linspace(0, L[-1], n + 1)
    T = np.stack([np.interp(k, L, np.gradient(Q[:, i], L)) for i in (0, 1)], -1); T[0] = T[-1] = (1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    return np.stack([np.interp(k, L, Q[:, i]) for i in (0, 1)], -1), np.stack([T[:, 1], -T[:, 0]], -1), 1 - np.abs(k / k[-1] * 2 - 1), k
def wall(n, u, d, trim=0, z0=.208):
    """The shell surface at offset d from its middle. u: 0 under the cushion .. 1 at the rim."""
    Q, N, f, k = plan(n); H, W = rise(f) - trim, lean(f); fine = np.linspace(0, 1, 121); G = np.empty((len(u), n + 1, 3))
    for i in range(n + 1):
        q = fine * H[i]; al = W[i] * ss(.045, .225, q); t = np.diff(q, prepend=0); o = np.cumsum(np.cos(al) * t) - START - np.sin(al) * d; z = np.cumsum(np.sin(al) * t) + z0 + np.cos(al) * d
        o, z = np.interp(u, fine, o), np.interp(u, fine, z); G[:, i] = np.stack([Q[i, 0] + N[i, 0] * o, Q[i, 1] + N[i, 1] * o, z], -1)
    return G, f, k, H
def shell(name, m, ply, parent, n=104):
    h, e = TH / 2, .0028; M = Mesh(); off = rng.random(), rng.random(); uv = lambda u, H, k: np.stack(np.broadcast_arrays(u[:, None] * H[None] / 1.8 + off[0], k[None] / 1.8 + off[1]), -1)
    u = np.linspace(0, 1, 17) ** .9; G, f, k, H = wall(n, u, -h, e); M.grid(G, uv(u, H, k), 0)
    c = G[0].mean(0); M.grid(np.stack([c + (G[0] - c) * t for t in (.02, 1)]), uv(np.array([-.9, 0]), H, k), 0)
    v = np.linspace(.30, 1, 11); G, f, k, H = wall(n, v, h, e); M.grid(G, uv(v, H, k), 0, flip=True)
    prof = [(e, -h), (e * .29, e * .29 - h), (0, e - h), (0, h - e), (e * .29, h - e * .29), (e, h)]
    R = np.stack([wall(n, np.array([1.]), w, t)[0][0] for t, w in prof])
    M.grid(R, np.stack(np.broadcast_arrays(k[None] / .16, np.array([w / TH + .5 for _, w in prof])[:, None]), -1), 1)
    return M.make(name, [m, ply], parent, 50)
def rail(name, m, parent, n=58, seg=24, nose=.066):
    """The solid walnut band on the rim: broad at the arms, narrower round the back, with soft noses in front."""
    G, f, k, _ = wall(720, np.array([1.]), 0); on = f > .287; Q = G[0][on]; f = f[on]; d = np.array([0, -1, -.10]); d = d / np.linalg.norm(d)
    Q = np.vstack([Q[0] + d * t for t in (.05, .025)] + [Q] + [Q[-1] + d * t for t in (.025, .05)]); f = np.r_[f[0], f[0], f, f[-1], f[-1]]; Q = smooth(resample(Q, 400), 0, 60)
    f = np.interp(np.linspace(0, 1, 400), np.linspace(0, 1, len(f)), f); L = along(Q); x = nose * (1 - np.cos(np.linspace(.10, math.pi / 2, 12))); x = np.concatenate([x, np.linspace(nose, L[-1] - nose, n)[1:-1], L[-1] - x[::-1]])
    q = np.stack([np.interp(x, L, Q[:, i]) for i in range(3)], -1); f = np.interp(x, L, f); T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    S = np.cross(T, (0, 0, 1.)); S /= np.linalg.norm(S, axis=1, keepdims=True); S = S - np.array([0, 0, .05]); N = np.cross(S, T); e = np.minimum(x, L[-1] - x)
    a = np.linspace(0, 2 * np.pi, seg + 1); p = lambda v: np.sign(v) * np.abs(v) ** .55
    w = (.124 - .046 * ss(.50, .85, f)) / 2 * np.sqrt(np.clip(1 - (1 - np.minimum(e / nose, 1)) ** 2, 0, 1)); t = .036 / 2 * (.74 + .26 * np.sqrt(1 - (1 - np.minimum(e / .012, 1)) ** 2))
    G = q[:, None] + S[:, None] * (p(np.cos(a))[None] * w[:, None] + .004)[..., None] + N[:, None] * (p(np.sin(a))[None] * t[:, None])[..., None] + (0, 0, .010)
    U = np.stack(np.broadcast_arrays(p(np.cos(a))[None] * w[:, None] / 1.8 + rng.random(), x[:, None] / 1.8 + rng.random()), -1)
    M = Mesh().grid(G, U, flip=True)
    for i, b in ((0, True), (-1, False)): M.grid(np.stack([np.broadcast_to(G[i, :-1].mean(0), G[i].shape), G[i]]), np.stack([U[i], U[i]]), flip=b)
    return M.make(name, [m], parent, 60)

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
    cols = [i for i, v in enumerate(g) if v in want] + [0]; up = [0, 2, 5, 9, 12] if step > 1 else range(K + 1)
    S = side[list(up)][::-1][:, cols]; l = np.append(along(rim(rest)), 0); l[-1] = l[-2] + STEP; l = l[[*cols[:-1], -1]]; wv = np.array([d['edge'] * (1 - k / K) for k in up])[::-1]
    half = len(cols) // 2; out = [(T, UT)]
    for (ou, ov), s in zip(SPOT[name][1:], (np.s_[:half + 1], np.s_[half:])):
        out.append((S[:, s], np.stack(np.broadcast_arrays(l[s][None] - l[s][0] + ou, wv[:, None] + ov), -1)))
    lift = np.array([0, d['h'] / 2, 0]); return [(q + lift, u) for q, u in out]

def pad_mesh(name, D, step, place):
    m = Mesh()
    for q, u in pad_grids(name, D, step): m.grid(place(q), u / ATLAS)
    return m

SAG = {'seat': lambda x, s: 1 - .13 * np.exp(-(x / .19) ** 2 - ((s - .36) / .19) ** 2) - .03 * np.exp(-((x - .12) / .10) ** 2 - ((s - .20) / .12) ** 2),
       'back': lambda x, s: 1 - .10 * np.exp(-((x + .02) / .20) ** 2 - ((s - .27) / .17) ** 2)}
def seated(name, lift=0):
    """Pad space to chair space: narrower at the foot, dented where people sit, slumped at the top, then laid in the shell."""
    d = PADS[name]; srf = globals()[d['on']]
    def f(q):
        q = q.copy(); x, s, w = q[..., 0], q[..., 1], q[..., 2]; k = 1 - (.13 if name == 'seat' else .10) * np.clip(1 - w / d['edge'], 0, 1) ** 1.4; v = s / d['h']
        w = w * SAG[name](x, s); x = x * k; s = (s - d['h'] / 2) * k + d['h'] / 2
        if name == 'back': s = s - (.020 * np.exp(-((x - .03) / .20) ** 2) + .010 * x / .3) * np.clip(v, 0, 1) ** 2; x = x * (1 + .035 * (1 - v)) + .008 * v
        return srf.bend(np.stack([x, s + d['at'], w + lift], -1))
    return f

# ------------------------------------------------------------------ texture atlas
def room(p, q=(0, 0, 0)):
    """A direction in the room, from the middle of the chair (or q) to p, in chair space."""
    d = np.array(p, float) - ((PLACE[0][0], PLACE[0][1], .60) if q == (0, 0, 0) else q); c, k = math.cos(-PLACE[1]), math.sin(-PLACE[1]); d = np.array([d[0] * c - d[1] * k, d[0] * k + d[1] * c, d[2]]); return d / np.linalg.norm(d)
LAMP = room((1.60, 1.38, 1.40))                          # the floor lamp, behind the chair
VIEW, GLOW = room((.42, -2.85, 1.50)), room((-.70, 1.70, 1.35))      # the arrival camera, and the lit wall over the records
def laid(v, name, x):
    """Direction v from chair space to the pad space of a cushion lying in place, at x across it."""
    a = math.radians(66 if name == 'back' else -4); b = np.arctan(1.24 * x) if name == 'back' else 0 * x
    s, w = v[1] * math.cos(a) + v[2] * math.sin(a), -v[1] * math.sin(a) + v[2] * math.cos(a)
    return np.stack(np.broadcast_arrays(v[0] * np.cos(b) + w * np.sin(b), s, w * np.cos(b) - v[0] * np.sin(b)), -1)
def panels(px):
    """Each cushion's top panel in the atlas: name, pixel window, x across from the middle, s up."""
    for n, d in PADS.items():
        (u, v), k = SPOT[n][0], px / ATLAS; j, i = (np.arange(int(o * k), int((o + l) * k)) for o, l in ((u, d['w']), (v, d['h'])))
        yield n, np.s_[i[0]:i[-1] + 1, j[0]:j[-1] + 1], *np.meshgrid(j / k - u - d['w'] / 2, i / k - v)
def unlit(N, px):
    """Turn creases on the front of the back cushion away from the floor lamp. The browser lets that lamp shine through the chair."""
    for n, at, x, s in panels(px):
        if n == 'back':
            L = laid(LAMP, n, x); q = N[at]; over = np.maximum((q * L).sum(-1) + .04, 0) * (1 - ss(.80, .93, s / PADS[n]['h'])); q = q - L * over[..., None]; N[at] = q / np.linalg.norm(q, axis=-1, keepdims=True)
    return N
def sheen(N, px):
    """The soft light the lit wall leaves on polished leather, seen from the arrival camera. The runtime dims reflections where the
    bake is dark, which leaves black leather looking like felt, so this goes into the colour."""
    out = np.zeros((px, px))
    for n, at, x, s in panels(px):
        h = VIEW + GLOW; c = (N[at] * laid(h / np.linalg.norm(h), n, x)).sum(-1); m = np.minimum(1 - np.abs(x) / PADS[n]['w'] * 2, np.minimum(s, PADS[n]['h'] - s) / PADS[n]['h'] * 2)
        out[at] = np.clip(c, 0, 1) ** 26 * np.clip(m * 14, 0, 1) * (1 if n == 'back' else .5)
    return out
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
        q = np.empty(px * px * 4, np.float32); im[i].pixels.foreach_get(q); q = q.reshape(px, px, 4); out = q[..., :3] * 2 - 1
        if not i: fine = unlit(out, px); q[..., :3] = fine * .5 + .5; im[0].pixels.foreach_set(q.ravel()); im[0].update()
    return out, fine                                           # rows run up, like texture coordinates

def pixels(path):
    i = img(path, True); w, h = i.size; q = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(h, w, 4)[..., :3]
def write(name, A):
    h, w = A.shape[:2]; i = bpy.data.images.new(name, w, h); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.dstack([np.clip(A, 0, 1), np.ones((h, w))]).astype(np.float32).ravel()); i.filepath_raw = DATA + name + '.png'; i.file_format = 'PNG'; i.save()

def atlas(D, px=2048):
    n, fine = bake_normals(D, px); mm = ATLAS / px; y, x = np.mgrid[0:px, 0:px] * mm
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
    crease = np.clip(np.hypot(n[..., 0], n[..., 1]) * .9, 0, 1); e = smooth(smooth(n, 0, 12), 1, 12)
    fold = np.clip((np.gradient(e[..., 0], axis=1) + np.gradient(e[..., 1], axis=0)) * 26, -1, 1); glow = smooth(smooth(sheen(fine, px), 0, 4), 1, 4); glow = glow / (1 + .7 * glow)     # fold: 1 on a ridge, -1 in a valley
    worn = (dif - dif.mean()) / dif.std()
    half = lambda A: A.reshape(px // 2, 2, px // 2, 2, -1).mean((1, 3))
    ro = np.clip(.46 + (arm - arm.mean()) * .32 + .05 * crease + .15 * thread, .36, .72); write('leather_arm', half(np.dstack([np.ones_like(ro), ro, np.zeros_like(ro)])))
    col = (1 + .07 * np.clip(worn, -2, 2) + .25 * crease)[..., None] * (.158, .140, .126) + thread[..., None] * .022; col = (np.maximum(col, 0) ** 2.2 * np.exp(.45 * fold)[..., None] + glow[..., None] * (.110, .088, .068)) ** (1 / 2.2); write('leather_col', half(col))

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
    WOOD = mat('chair_walnut', 'walnut_veneer', (.52, .32, .19), nor=.6); PLY = mat('chair_ply_edge', col=DATA + 'ply_edge.png', color=(.62, .50, .40), rough=.55)
    STEEL = mat('chair_steel', color=(.15, .138, .124), rough=.34, metal=1)
    r = empty('lounge_chair', *PLACE)
    shell('chair_shell', WOOD, PLY, r); rail('chair_arm_rail', WOOD, r)
    for n in PADS:
        place = seated(n); g = pad_grids(n, D[n], LOW); m = Mesh()
        for q, u in g: m.grid(place(q), u / ATLAS)
        if n == 'back':                                  # its rear shows above the rail from the next room: a plain, slightly full panel
            b = np.vstack([g[1][0][0], g[2][0][0][1:]]); c = b[:-1].mean(0); m.grid(np.stack([place(c + (b - c) * k - (0, 0, .042 * (1 - k ** 3))) for k in (1, .86, .55, .02)]), np.stack([(b[:, :2] - c[:2]) * k * .30 / ATLAS + (.80, .90) for k in (1, .86, .55, .02)]), flip=True)
        m.make('chair_pad_' + n, [LEATHER], r, 60)
        t = rim(g[0][0]).copy(); o = t[:, :2] - (0, PADS[n]['h'] / 2); t[:, :2] += o / np.linalg.norm(o, axis=1, keepdims=True) * .0015; pipe('chair_welt_' + n, place(t), .0045, LEATHER, r)

    # swivel: a plate under the shell, a short column and four tapered blades on glides
    lathe('chair_column', [(0, .060), (.040, .060), (.046, .064), (.046, .092), (.041, .097), (.030, .101), (.030, .150), (.037, .152), (.039, .155), (.039, .172), (.037, .175), (.125, .186), (.128, .189), (.128, .199), (0, .201)], (0, 0, 0), STEEL, 36, parent=r)
    for k in range(4):
        t = math.pi / 4 + k * math.pi / 2; d = np.array([math.cos(t), math.sin(t)]); q = np.array([(.030, .078), (.10, .076), (.18, .060), (.27, .034), (.345, .017)])
        q = resample(smooth(resample(q, 40), 0, 12), 14); u = np.linspace(0, 1, 14)
        sweep('chair_leg', np.column_stack([q[:, 0] * d[0], q[:, 0] * d[1], q[:, 1]]), (-d[1], d[0], 0), .066 - .026 * u, .015, [STEEL], r, .0035, 2, round_ends=.016)
        lathe('chair_glide', [(0, 0), (.013, 0), (.014, .002), (.014, .008), (0, .010)], (d[0] * .325, d[1] * .325, 0), STEEL, 16, parent=r)

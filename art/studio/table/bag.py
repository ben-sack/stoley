"""The black backpack: a JanSport SuperBreak in shape and size, 42 x 33 x 21 cm, half full, leaning on the shelves.

The cloth was sewn and dropped in sew.py; bag.npz holds how it came to rest, as a coarse net with the pattern of every piece. Here it gets its smooth surface, seams, piping,
zips, label, webbing and buckles. All of it is drawn here: no photograph, no scan, no maker's file. The label's word is set in the site's own typeface.

  build()   everything round the middle of the foot, front to -Y, floor at z 0. The shelf stands 6 degrees askew behind it."""
from ..desk.parts import *
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bag.npz')
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
bell = lambda d, s: np.exp(-(np.asarray(d) / s) ** 2)
ZIP = .034                                                                # the main zip's middle, from the front seam

class Sheet:
    """Cloth that knows its pattern: at((u, v), h) is the place h above the pattern's point (u, v)."""
    def __init__(s, v, f, uv, level=2, crease=()):
        me = bpy.data.meshes.new('t'); me.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(uv, np.float32).ravel()); me.update(); o = bpy.data.objects.new('t', me); COL.objects.link(o)
        if len(crease):
            c = {tuple(sorted(map(int, e))): k for e, k in crease}; a = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); a.data.foreach_set('value', np.array([c.get(tuple(sorted(e.vertices)), 0.) for e in me.edges], np.float32))
        if level: q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = level; q.uv_smooth = 'NONE'; q.boundary_smooth = 'PRESERVE_CORNERS'
        G_ = bpy.context.evaluated_depsgraph_get(); d = bpy.data.meshes.new_from_object(o.evaluated_get(G_), preserve_all_data_layers=True, depsgraph=G_); bpy.data.objects.remove(o); d.calc_loop_triangles(); s.me = d
        g = lambda c, k, n, t=np.float32: (lambda a: (c.foreach_get(k, a), a.reshape(-1, n) if n > 1 else a)[1])(np.empty(len(c) * n, t)); s.v = g(d.vertices, 'co', 3).astype(float); s.lv = g(d.loops, 'vertex_index', 1, np.int32); s.uv = g(d.uv_layers['UVMap'].data, 'uv', 2).astype(float); s.t = g(d.loop_triangles, 'loops', 3, np.int32); s.index(); s.pat = np.zeros((len(s.v), 2)); s.pat[s.lv] = s.uv
    def index(s):
        from mathutils.bvhtree import BVHTree
        s.me.vertices.foreach_set('co', s.v.astype(np.float32).ravel()); s.me.update(); n = np.empty(len(s.v) * 3, np.float32); s.me.vertices.foreach_get('normal', n); s.n = n.reshape(-1, 3).astype(float); s.tree = BVHTree.FromPolygons([(u, w, 0) for u, w in s.uv], [tuple(map(int, q)) for q in s.t])
    def at(s, p, h=0., n=False):
        q, _, i, _ = s.tree.find_nearest(Vector((p[0], p[1], 0))); a, b, c = s.uv[s.t[i]]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]); w1 = ((q.x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (q.y - a[1])) / d; w2 = ((b[0] - a[0]) * (q.y - a[1]) - (q.x - a[0]) * (b[1] - a[1])) / d; w = np.array((1 - w1 - w2, w1, w2)); k = s.lv[s.t[i]]; N = w @ s.n[k]; N /= np.linalg.norm(N); P = w @ s.v[k] + N * h; return (P, N) if n else P
    def many(s, pts, h=0.): return np.array([s.at(p, k) for p, k in zip(pts, np.broadcast_to(h, len(pts)))])
    def object(s, name, m): s.me.materials.clear(); s.me.materials.append(m); s.me.shade_smooth(); s.me.name = name; return link(bpy.data.objects.new(name, s.me))

def ring_at(ring, long, s):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1))]; R = np.vstack([ring, ring[:1]]); s = np.mod(s, 1) * d[-1]; return np.stack([np.interp(s, d, R[:, 0]), np.interp(s, d, R[:, 1])], -1)

def body_uv(b):
    """Front (x, z); back (x + 1, z); band (s, 2 + t), s in metres along the seam, open under the foot."""
    f, part, pat, n, k, m, off, D = b['f'], b['part'], b['pat'], int(b['n']), int(b['k']), int(b['m']), int(b['off']), float(b['deep']); L = float(b['long']); uv = np.zeros((len(f), 3, 2)); uv[part == 0] = pat[f[part == 0]]; q = f[part == 1] - k; uv[part == 1] = pat[q] + (1, 0)
    g = f[part == 2]; j = np.where(g < k, 0, np.where(g < 2 * k, m, (g - off) // n + 1)); i = np.where(g < k, g, np.where(g < 2 * k, g - k, (g - off) % n)); i = np.where((i.max(1, keepdims=True) - i.min(1, keepdims=True) > n / 2) & (i < n / 2), i + n, i); uv[part == 2] = np.stack([i * L / n, 2 + j * D / m], 2); return uv
def body_sheet(b, level): n, k = int(b['n']), int(b['k']); return Sheet(b['v'], b['f'], body_uv(b), level, [((i, (i + 1) % n), .45) for i in range(n)] + [((k + i, k + (i + 1) % n), .45) for i in range(n)])
def pocket_sheet(p, level): r, n = p['f'], int(p['n']); return Sheet(p['v'], r, p['uv'][r], level, [((2 * n + i, 2 * n + (i + 1) % n), .4) for i in range(n)])

# ------------------------------------------------------------------ what it is made of
def wave(q, u, v, pitch, two=1):
    """Plain weave at `pitch`; two=2 takes the yarns in pairs, as 600D cloth does. Height, and a tone for each yarn."""
    wob = lambda k: q.math('MULTIPLY', q.math('SUBTRACT', q.n('TexNoise', {0: q.n('UVMap').outputs[0], 'Scale': k, 'Detail': 2.}).outputs[0], .5), .9)
    x, y = (q.math('ADD', q.math('DIVIDE', a, pitch), q.math('ADD', wob(k), 4000.)) for a, k in ((u, 120.), (v, 111.))); fx, fy = q.math('FRACT', x), q.math('FRACT', y); ix, iy = q.math('FLOOR', x), q.math('FLOOR', y); hump = lambda f: q.math('SQRT', q.math('MAXIMUM', q.math('SINE', q.math('MULTIPLY', f, math.pi)), 0.)); a, b = hump(fx), hump(fy)
    up = q.math('GREATER_THAN', q.math('MODULO', q.math('ADD', q.math('FLOOR', q.math('DIVIDE', ix, two)), iy), 2.), .5); dn = q.math('SUBTRACT', 1., up); h = q.math('ADD', q.math('MULTIPLY', q.math('MULTIPLY', a, q.math('ADD', .6, q.math('MULTIPLY', b, .4))), up), q.math('MULTIPLY', q.math('MULTIPLY', b, q.math('ADD', .6, q.math('MULTIPLY', a, .4))), dn))
    t = q.math('ADD', q.math('MULTIPLY', q.n('TexWhiteNoise', {1: ix}, noise_dimensions='1D').outputs[0], up), q.math('MULTIPLY', q.n('TexWhiteNoise', {1: q.math('ADD', iy, 977.)}, noise_dimensions='1D').outputs[0], dn)); return h, t
def cloth():
    """Black 600D polyester: a yarn every 0.9 mm, deep black in the gaps, a broad soft sheen on the yarns. A little lint, a little paler where it has rubbed."""
    def make():
        q = Look('bag_cloth', spec=.50); uv = q.n('SeparateXYZ', {0: q.n('UVMap').outputs[0]}); h, t = wave(q, uv.outputs[0], uv.outputs[1], .0009); slow = q.noise(16., 3.); c = q.mix(t, (.0095, .0096, .0103, 1), (.0145, .0145, .0156, 1)); c = q.mix(q.ramp(h, .15, .85, .90, 0.), c, (.0025, .0025, .003, 1)); c = q.mix(q.ramp(slow, .42, .70, 0., .30), c, (.020, .0197, .0202, 1))
        lint = q.math('MULTIPLY', q.ramp(q.noise(620., 1.), .745, .78), q.ramp(q.up(), .1, .9, .10, .55)); c = q.mix(lint, c, (.15, .14, .13, 1)); q.set('Base Color', c); q.set('Roughness', q.math('ADD', .42, q.math('MULTIPLY', q.ramp(slow, .35, .65), .10))); q.set('Sheen Weight', .34); q.set('Sheen Roughness', .42); q.set('Sheen Tint', (.80, .84, .92, 1))
        q.set('Normal', q.n('Bump', {'Strength': .85, 'Distance': .00032, 'Height': q.math('ADD', h, q.math('MULTIPLY', t, .25))}).outputs[0]); return q.m
    return once('bag_cloth', make)
def web():
    """Nylon webbing: ribs across, a little shinier than the cloth."""
    def make(): q = Look('bag_web', spec=.45); uv = q.n('SeparateXYZ', {0: q.n('UVMap').outputs[0]}); h, t = wave(q, uv.outputs[0], uv.outputs[1], .0016); q.set('Base Color', q.mix(q.ramp(h, .1, .7), (.004, .004, .0045, 1), q.mix(t, (.014, .014, .0148, 1), (.024, .024, .0252, 1)))); q.set('Roughness', .44); q.set('Sheen Weight', .15); q.set('Normal', q.n('Bump', {'Strength': .7, 'Distance': .0004, 'Height': h}).outputs[0]); return q.m
    return once('bag_web', make)
tape = lambda: once('bag_tape', lambda: Look('bag_tape', (.009, .009, .0095), .72, spec=.35).grain(2200., .4, .0002).m)
coil = lambda: plain('bag_coil', (.012, .012, .013), .34, spec=.5)
thread = lambda: plain('bag_thread', (.022, .022, .024), .50)
metal = lambda: once('bag_metal', lambda: Look('bag_metal', metal=1.).used((.19, .19, .195), .33, .03, .08, edge=(.46, .45, .43)).m)
hard = lambda: once('bag_plastic', lambda: Look('bag_plastic', spec=.45).used((.013, .013, .014), .40, .10, .06).grain(2400., .15, .0001).m)

# ------------------------------------------------------------------ sewing
def grid(name, P, m, uv=None, closed=False, sharp=None):
    """Faces over rows of points (n, k, 3); closed joins the last point of a row with its first."""
    n, k = P.shape[:2]; K = k if closed else k - 1; F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(K)]; o = new(name, P.reshape(-1, 3), F, m, None, sharp)
    if uv is not None: U = uv.reshape(n, -1, 2); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array([U[a, b] for i in range(n - 1) for j in range(K) for a, b in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))], np.float32).ravel())
    return o
def outward(o, C):
    """Turns a skin the right way round: away from its middle line C."""
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
def smooth(a, k):
    w = np.exp(-(np.arange(-3 * k, 3 * k + 1) / k) ** 2 / 2); w /= w.sum(); q = np.concatenate([2 * a[:1] - a[3 * k:0:-1], a, 2 * a[-1:] - a[-2:-3 * k - 2:-1]]) if len(a) > 3 * k + 1 else a; return np.stack([np.convolve(q[:, i], w, 'valid') for i in range(a.shape[1])], 1) if len(q) > len(a) else a
def along(P, step, closed=False):
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(2, round(d[-1] / step)); s = np.linspace(0, d[-1], n + 1); return np.stack([np.interp(s, d, P[:, i]) for i in range(P.shape[1])], 1), s
def cord(name, P, r, m, sides=8, closed=False):
    """A round cord along points that lie close together."""
    n = len(P); T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    if not closed: T[0], T[-1] = P[1] - P[0], P[-1] - P[-2]
    T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(T[0], (.31, .17, .93)); U = []
    for t in T: u = u - t * (u @ t); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); W = np.cross(T, U); a = 2 * math.pi * np.arange(sides) / sides; r = np.broadcast_to(r, n)[:, None, None]; Q = P[:, None] + (U[:, None] * np.cos(a)[None, :, None] + W[:, None] * np.sin(a)[None, :, None]) * r; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if closed: Q = np.concatenate([Q, Q[:1]]); s = np.r_[s, s[-1] + .002]
    uv = np.stack(np.broadcast_arrays(np.arange(sides + 1)[None] / sides * 2 * math.pi * float(r[0, 0, 0]), s[:, None]), 2); return outward(grid(name, Q, m, uv, True), P)
def band(name, C, B, N, hw, th, m, lip=0., k=15):
    """A flat strip: middle line, side and face at each place, half width, thickness. lip: a thin sewn edge round a padded middle."""
    a = np.sin(np.linspace(-1, 1, k) * math.pi / 2); hw, th = (np.broadcast_to(q, len(C)) for q in (hw, th)); e = np.minimum(1, ((1 - abs(a)) / .06) + .25) ** .5
    H = th[:, None] / 2 * e[None] if not lip else np.minimum(th[:, None] / 2, .0011 + (th[:, None] / 2 - .0011) * (1 - sm(1 - lip * 2.6, 1 - lip, abs(a)))[None]); p = C[:, None] + B[:, None] * (hw[:, None] * a[None])[..., None]; Q = np.concatenate([p + N[:, None] * H[..., None], (p - N[:, None] * H[..., None])[:, ::-1]], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; x = np.concatenate([hw[:, None] * a, (hw[:, None] * a)[:, ::-1] + .1], 1); uv = np.stack([x, np.broadcast_to(s[:, None], x.shape)], 2); uv = np.concatenate([uv, uv[:, :1]], 1); o = grid(name, Q, m, uv, True)
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); K = 2 * k; [bm.faces.new([bm.verts[r * K + i] for i in range(K)]) for r in (0, len(C) - 1)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50)); return o
def strip(S, name, path, cross, m, end=.006):
    """Cloth laid on cloth: `path` is a line of pattern points with the direction across; cross is a row of (across, height)."""
    n = len(path); f = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / max(1, end / .003)) ** .5; P = np.array([[S.at((u + a * du, v + a * dv), .0002 + h * q) for a, h in cross] for (u, v, du, dv), q in zip(path, f)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(path)[:, :2], axis=0).T))]; uv = np.stack(np.broadcast_arrays(np.array([c[0] for c in cross])[None], s[:, None]), 2); o = grid(name, P, m, uv); N = S.at(path[n // 2][:2], 0, True)[1]
    if np.dot(o.data.polygons[(n // 2) * (len(cross) - 1) + 1].normal, N) < 0: o.data.flip_normals()
    return o
def teeth(S, name, path, pitch=.0020):
    """The coil: one bent wire a tooth, left and right by turns."""
    Q, _ = along(path, pitch); V, F = [], []; ring = [(math.cos(a), math.sin(a)) for a in np.arange(6) * math.pi / 3]
    for i, (u, v, du, dv) in enumerate(Q):
        P, N = S.at((u, v), .0009, True); A = S.at((u + du * .003, v + dv * .003), .0009) - P; A /= np.linalg.norm(A); T = np.cross(N, A); k = len(V); w = .0004 * (1 if i % 2 else -1)
        for x, r in ((-.0026, .35), (-.0021, .9), (.0021, .9), (.0026, .35)): V += [P + A * (x + w) + T * (c * .00068 * r) + N * (s * .0009 * r) for c, s in ring]
        F += [(k + 6 * j + c, k + 6 * j + (c + 1) % 6, k + 6 * j + 6 + (c + 1) % 6, k + 6 * j + 6 + c) for j in range(3) for c in range(6)] + [tuple(range(k, k + 6))[::-1], tuple(range(k + 18, k + 24))]
    return outward(new(name, V, F, coil(), None, None), None)
def slider(S, p, turn=1, swing=0., loop=.030):
    """Slider, its pull and a loop of cord that hangs from it. p: pattern point and the direction across; turn: which way it closes."""
    u, v, du, dv = p; P, N = S.at((u, v), .0004, True); A = S.at((u + du * .004, v + dv * .004), .0004) - P; A /= np.linalg.norm(A); T = np.cross(N, A) * turn; A = np.cross(T, N); M = Matrix(np.c_[A, T, N].tolist()).to_4x4(); M.translation = Vector(P); m = metal()
    prism('bag_slider', [(-.0042, -.0062), (.0042, -.0062), (.0056, .0010), (.0046, .0062), (-.0046, .0062), (-.0056, .0010)], .0004, .0036, m, .0009, 3, M=M); arch = np.array([(0, -.0044, .0030), (0, -.0040, .0058), (0, -.0010, .0068), (0, .0024, .0060), (0, .0032, .0032)]); w = lambda q: np.array([M @ Vector(c) for c in q]); cord('bag_bridge', along(w(arch), .0008)[0], .0011, m, 8)
    g = np.array((swing, -.10, -1.)); d = g - N * min(0, g @ N) * 1.0; d = d + N * .05; d /= np.linalg.norm(d); O = np.array(M @ Vector((0, -.0006, .0062))); side = np.cross(d, N); side /= np.linalg.norm(side); face = np.cross(side, d); H = Matrix(np.c_[side, d, face].tolist()).to_4x4(); H.translation = Vector(O)
    o = prism('bag_pull', [(-.0030, -.0015), (.0030, -.0015), (.0033, .012), (.0026, .0185), (-.0026, .0185), (-.0033, .012)], -.0007, .0007, m, .0004, 2, M=H); hang = O + d * .0155; down = np.array((swing * .6, -.12, -1.)); down = down - N * min(0, down @ N) + N * .03; down /= np.linalg.norm(down); fall = lambda z: down * z + (np.array((0, -.06, -1.)) - down) * (z * z / loop * .55 if z > 0 else 0); L = [hang + side * x + fall(z) + N * y for x, y, z in ((0, .0012, 0), (.0036, .0014, .006), (.0042, .0012, loop * .6), (.0024, .001, loop * .93), (0, .001, loop), (-.0024, .001, loop * .93), (-.0040, .0012, loop * .6), (-.0034, .0008, .006), (0, -.0010, 0))]
    c = np.array(tuple(tuple(q) for q in L)); c = smooth(along(c, .0012)[0], 2); cord('bag_loop', c, .00125, web(), 8); cord('bag_knot', along(np.array([hang + fall(loop * .80) + N * .001, hang + fall(loop + .004) + N * .001]), .002)[0], np.array([.0026, .0034, .0036, .0034, .0024]) if len(along(np.array([hang + fall(loop * .80), hang + fall(loop + .004)]), .002)[0]) == 5 else .0032, hard(), 10)
def seam(S, name, pts, h=.0004, long=.0030, gap=.0011, r=.00030):
    from ..desk.soft import stitches
    return stitches(name, [Vector(S.at(p, h)) for p in along(pts, .0015)[0]], thread(), long, gap, r)

# ------------------------------------------------------------------ the pieces
def live(S, ring, L, seed, amount=1.):
    """Puckers beside the seams and the small crumples of cloth that has been carried about. In the pattern, before anything is sewn on."""
    r = np.random.default_rng(seed); u, v = S.pat.T; front, back, side = (v < 1) & (u < .5), (v < 1) & (u >= .5), v >= 1.5; d = np.full(len(u), 1.); s = np.zeros(len(u)); fine, q = along(ring, .002, True)
    for m_, dx in ((front, 0.), (back, 1.)):
        i = np.nonzero(m_)[0]
        for c in np.array_split(i, max(1, len(i) // 4000)): e = np.hypot(u[c, None] - dx - fine[None, :, 0], v[c, None] - fine[None, :, 1]); k = e.argmin(1); d[c] = e[np.arange(len(c)), k]; s[c] = q[k]
    t = v - 2; d[side] = np.minimum(abs(t), abs(DEEP - t))[side]; s[side] = u[side]; line = lambda step: (lambda a: np.interp(s, np.arange(len(a)) * step, a))(r.normal(0, 1, int(L * 1.6 / step))); pk = line(.0085) + .5 * line(.0045); h = .00085 * pk * bell(d - .007, .008) - .0007 * bell(d - .0055, .0022) * (d > .001)
    z = d * 0; z[side] = .0007 * (line(.010) * bell(abs(t - ZIP) - .019, .007))[side]; h += z
    n = lambda k, o: np.array([noise.noise(Vector((a * k + o, b * k, o))) for a, b in zip(u, v)]); from mathutils import noise; c1, c2 = n(24, 3.1), n(52, 8.7); h += amount * (.0011 * (.35 - abs(c1)) + .0005 * (.35 - abs(c2))) * (1 - bell(d, .004)); S.v += S.n * h[:, None]; S.index()
DEEP = .160
def label(S, cx=0., cz=.331, w=.092, h=.052):
    """A woven label, sewn on with one round of thread. The name in the site's own letters."""
    nu, nv = 47, 27; U, V = np.linspace(-w / 2, w / 2, nu), np.linspace(-h / 2, h / 2, nv); P = np.array([[S.at((cx + x, cz + z), .0008) for x in U] for z in V]); N = np.array([[S.at((cx + x, cz + z), 0, True)[1] for x in U] for z in V]); n0 = N.mean((0, 1)); n0 /= np.linalg.norm(n0); X, Z = np.meshgrid(U / w, V / h); B = np.stack([X * 0 + 1, X, Z, X * X, X * Z, Z * Z, X ** 3, X * X * Z, X * Z * Z, Z ** 3], 2).reshape(-1, 10); H = P.reshape(-1, 3) @ n0; f = B @ np.linalg.lstsq(B, H, rcond=None)[0]; up = np.maximum(f, H - .0004) * .88 + H * .12; Q = (P.reshape(-1, 3) + (np.maximum(up, H) - H)[:, None] * n0 + .0003 * n0).reshape(nv, nu, 3)      # stiffer than the cloth: it does not go down into small folds
    ribs = lambda name, c, c2: once(name, lambda: (lambda q: (lambda uv: (lambda ht: q.set('Base Color', q.mix(q.ramp(ht[0], .1, .7), tuple(k * .45 for k in c) + (1,), q.mix(ht[1], (*c, 1), (*c2, 1)))).set('Normal', q.n('Bump', {'Strength': .5, 'Distance': .0002, 'Height': ht[0]}).outputs[0]).set('Sheen Weight', .2).m)(wave(q, uv.outputs[0], uv.outputs[1], .00055)))(q.n('SeparateXYZ', {0: q.n('UVMap').outputs[0]})))(Look(name, rough=.55, spec=.4)))
    uv = np.stack(np.meshgrid(U, V), 2); o = grid('bag_label', Q, ribs('bag_label', (.016, .019, .058), (.025, .030, .080)), uv)
    if o.data.polygons[0].normal.dot(Vector(n0)) < 0: o.data.flip_normals()
    edge = [(x, z) for x, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2))]; spot = lambda x, z: (lambda i, j: (lambda a, b, c, d, e, f: (a * (1 - e) + b * e) * (1 - f) + (c * (1 - e) + d * e) * f)(Q[j, i], Q[j, i + 1], Q[j + 1, i], Q[j + 1, i + 1], (x + w / 2) / w * (nu - 1) - i, (z + h / 2) / h * (nv - 1) - j))(min(max(int((x + w / 2) / w * (nu - 1)), 0), nu - 2), min(max(int((z + h / 2) / h * (nv - 1)), 0), nv - 2))
    cord('bag_label_edge', np.array([spot(*p) for p in along(edge, .002)[0]]), .0006, o.data.materials[0], 6); from ..desk.soft import stitches; stitches('bag_label_sewn', [Vector(spot(x * .955, z * .92) + n0 * .0002) for x, z in along(edge, .0015)[0]], thread(), .0026, .0011, .00028)
    for k, (m, grow, lift) in enumerate(((ribs('bag_label_white', (.58, .57, .54), (.68, .66, .63)), .00095, .00022), (ribs('bag_label_red', (.33, .022, .028), (.42, .034, .040)), 0., .00040))):
        t = words('bag_word', 'JANSPORT', .0150, m, Matrix(), 'expanded', res=4); me = t.data; X = np.array([v.co[:] for v in me.vertices]); sx = .0755 / np.ptp(X[:, 0]); bpy.data.objects.remove(t); c = bpy.data.curves.new('t', 'FONT'); c.body = 'JANSPORT'; c.font = FONT_('expanded'); c.size = CAP_('expanded', .0150); c.align_x = 'CENTER'; c.resolution_u = 4; c.offset = grow; c.fill_mode = 'FRONT'; c.space_character = 1.06
        q = bpy.data.objects.new('t', c); COL.objects.link(q); me = bpy.data.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(q); bm = bmesh.new(); bm.from_mesh(me)
        for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .004], cuts=1); bmesh.ops.triangulate(bm, faces=bm.faces)
        for v in bm.verts: x, y = v.co.x * sx * .955, v.co.y - .0075; v.co = spot(x, y) + n0 * lift
        l = bm.loops.layers.uv.get('UVMap') or bm.loops.layers.uv.new('UVMap')
        bm.normal_update()
        for f_ in bm.faces:
            if f_.normal.dot(Vector(n0)) < 0: f_.normal_flip()
            for lp in f_.loops: lp[l].uv = (lp.vert.co.x, lp.vert.co.z)
        bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(m); me.name = 'bag_word'; link(bpy.data.objects.new('bag_word', me))
def FONT_(f): words('t', 'H', .01, web(), Matrix(), f).name = 'bag_t'; bpy.data.objects.remove(bpy.data.objects['bag_t']); from ..desk import parts; return parts._font[f]
def CAP_(f, cap): from ..desk import parts; return cap / parts._font[f, 'cap']

def frames(R, step=.0025):
    """Middle line, side and face of a dropped strip, evenly stepped and without the sim's small steps."""
    q = np.stack([smooth(R[:, 0], 3), smooth(R[:, 2], 2), smooth(R[:, -1], 3)], 1).reshape(len(R), 9); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, 3:6], axis=0), axis=1))]; n = round(d[-1] / step); s = np.linspace(0, d[-1], n + 1); q = smooth(np.stack([np.interp(s, d, q[:, i]) for i in range(9)], 1), 4); C = q[:, 3:6]; B = q[:, 6:] - q[:, :3]; B /= np.linalg.norm(B, axis=1)[:, None]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, B); N /= np.linalg.norm(N, axis=1)[:, None]; return C, np.cross(N, T), N, s
def strap(R, share, tail):
    C, B, N, s = frames(R); L = s[-1]; pad = share * L; i = s <= pad
    if N[i][len(N[i]) // 2][1] > 0: N, B = -N, -B
    hw = .031 - .0185 * sm(pad - .040, pad, s); th = .0110 - .0066 * sm(pad - .030, pad - .004, s); o = band('bag_strap', C[i], B[i], N[i], hw[i], th[i], cloth(), .10, 25); from ..desk.soft import stitches
    for e in (-1, 1): stitches('bag_strap_sewn', [Vector(c + b * e * (w - .0052) + n * (min(t / 2, .0032) + .0004)) for c, b, n, w, t in zip(C[i], B[i], N[i], hw[i], th[i])], thread(), .0030, .0011, .0003)
    j = s >= pad - .012; band('bag_webbing', C[j] + N[j] * .0004, B[j], N[j], .0125, .0017, web()); k = int(np.searchsorted(s, pad + .020)); M = Matrix(np.c_[B[k], -np.cross(N[k], B[k]) * -1, N[k]].tolist()).to_4x4(); M.translation = Vector(C[k] + N[k] * .0012)
    if M.to_3x3().determinant() < 0: M = Matrix(np.c_[-B[k], np.cross(N[k], -B[k]), N[k]].tolist()).to_4x4(); M.translation = Vector(C[k] + N[k] * .0012)
    [boxes('bag_buckle', [((.0042, .030, .0052), (e * .0158, 0, .0004)) for e in (-1, 1)] + [((.030, .0044, .0040), (0, y, z)) for y, z in ((-.0128, .0006), (-.001, .0022), (.0128, .0006))], hard(), .0010, 2)]; bpy.data.objects[-1] if False else None; b = [o for o in bpy.data.objects if o.name.startswith('bag_buckle')][-1]; b.matrix_world = M @ b.matrix_world
    t0 = (C[k + 4] - C[k - 4]) / np.linalg.norm(C[k + 4] - C[k - 4]); p0 = C[k] + N[k] * .0030; p1 = p0 + t0 * .022 + N[k] * .0050; W = np.array([p0 - t0 * .010 - N[k] * .001, p0, p0 + t0 * .010 + N[k] * .003, p1] + [p1 + np.array(q) for q in tail]); W[:, 2] = np.maximum(W[:, 2], .0012); W = smooth(along(W, .0025)[0], 6); T = np.gradient(W, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; f = (1 - sm(.004, .05, W[:, 2]))[:, None]; n = N[k] * (1 - f) + np.array((.1, 0, 1.)) * f; n -= (n * T).sum(1)[:, None] * T; n /= np.linalg.norm(n, axis=1)[:, None]; m = len(W); th = np.where(np.arange(m) > m - 7, .0036, .0016); band('bag_tail', W + n * .0004, np.cross(T, n), n, .0125, th, web())

def build(level=3):
    b = dict(np.load(DATA)); part = lambda n: {k[len(n) + 1:]: v for k, v in b.items() if k.startswith(n + '_')}; B, Q, R = part('body'), part('pocket'), part('straps'); ring, L, n = B['ring'].astype(float), float(B['long']), int(B['n']); m = cloth()
    S = body_sheet(B, level); live(S, ring, L, 4); S.object('bag_body', m); q = Q['uv'][2 * int(Q['n']):3 * int(Q['n'])].astype(float); K = pocket_sheet(Q, 2)
    r = np.random.default_rng(9); from mathutils import noise; f = np.array([noise.noise(Vector((u * 30, v * 30, 1.7))) for u, v in K.pat]); fine = along(q, .002, True); e = np.hypot(K.pat[:, None, 0] - fine[0][None, :, 0], K.pat[:, None, 1] - fine[0][None, :, 1]); i = e.argmin(1); a = r.normal(0, 1, 200); K.v += K.n * (.0010 * (.3 - abs(f)) + .0008 * np.interp(fine[1][i], np.arange(200) * .0085, a) * bell(e.min(1) - .008, .008))[:, None]; K.index(); K.object('bag_pocket', m)
    edge = lambda sheet, pts, name, h, rad: cord(name, smooth(sheet.many(along(pts, .003, True)[0][:-1], h), 1), rad, m, 8, True)
    edge(S, ring, 'bag_piping', .0010, .0023); edge(S, ring + (1, 0), 'bag_piping_back', .0008, .0026); edge(K, q, 'bag_pocket_piping', .0005, .0016); from ..desk.soft import stitches
    # the main zip, over the top from one side to the other, a little wavy
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([ring, ring[:1]]), axis=0), axis=1))]; z_ = np.r_[ring[:, 1], ring[0, 1]]; h = n // 2; s0 = float(np.interp(.085, z_[4:h], d[4:h])); s1 = float(np.interp(-.085, -z_[h:n], d[h:n])); s = np.arange(s0, s1, .003); w = .0011 * np.sin(s * 47) + .0007 * np.sin(s * 113 + 1); path = np.stack([s, 2 + ZIP + w, s * 0, s * 0 + 1], 1)
    for g in (-1, 1): strip(S, 'bag_zip_lip', path, [(g * c, t) for c, t in ((.0185, .0001), (.0180, .0010), (.0140, .0015), (.0080, .0019), (.0058, .0018), (.0050, .0012), (.0052, .0001))], m); stitches('bag_zip_sewn', [Vector(S.at((a_, v_ + g * .0088), .0022)) for a_, v_ in path[2:-2, :2]], thread(), .0030, .0011, .0003)
    strip(S, 'bag_zip_tape', path, [(c, .0003) for c in (-.0062, -.003, 0, .003, .0062)], tape()); teeth(S, 'bag_zip_coil', path); at_ = lambda t: path[int(np.searchsorted(s, t))]; k = float(np.interp(.352, z_[4:h], d[4:h])); slider(S, at_(k), 1, .10, .021); slider(S, at_(k + .0135), -1, -.12, .024)
    # the pocket's zip, straight, under a fold of cloth
    x = np.arange(-.1035, .1036, .003); up = np.stack([x, x * 0 + .2150 + .0006 * np.sin(x * 60), x * 0, x * 0 + 1], 1); wide = np.stack([np.linspace(-.1115, .1115, 75), np.full(75, .2150), np.zeros(75), np.ones(75)], 1)
    strip(K, 'bag_hood', wide, [(.0285, .0001), (.0275, .0010), (.0180, .0020), (.0085, .0034), (.0062, .0037), (.0050, .0032), (.0052, .0020), (.0075, .0010)], m, .02); strip(K, 'bag_pocket_lip', up, [(-.0135, .0001), (-.0130, .0010), (-.0085, .0014), (-.0052, .0015), (-.0046, .0008), (-.0048, .0001)], m); strip(K, 'bag_pocket_tape', up, [(-.0055, .0003), (0, .0003), (.0065, .0003)], tape()); teeth(K, 'bag_pocket_coil', up); slider(K, up[-5], 1, .06); seam(K, 'bag_hood_sewn', np.stack([wide[4:-4, 0], wide[4:-4, 1] + .0225], 1), .0021); seam(K, 'bag_lip_sewn', np.stack([up[2:-2, 0], up[2:-2, 1] - .0095], 1), .0016)
    label(S)
    # the loop to carry it by, and the straps
    top = [S.at((c + 1, float(np.interp(abs(c), ring[h:n // 4:-1, 0], ring[h:n // 4:-1, 1]))), .001) for c in (-.034, .034)]; a, c = top; P = np.array([a + (.004, .002, -.020), a + (0, -.002, .004), a + (.003, -.010, .024), a * .72 + c * .28 + (0, -.017, .037), a * .4 + c * .6 + (0, -.018, .035), c + (-.002, -.011, .021), c + (0, -.002, .002), c + (-.004, .002, -.020)]); W = smooth(along(P, .002)[0], 5); T = np.gradient(W, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; e = np.array((.10, .80, .60)); e = e - (T @ e)[:, None] * T; e /= np.linalg.norm(e, axis=1)[:, None]; band('bag_haul', W, e, np.cross(e, T), .0120, .0019, web())
    strap(R['strap_right'].astype(float), float(R['pad_right']), [(.006, -.008, -.022), (.010, -.014, -.050), (.012, -.022, -.080), (.020, -.040, -.2), (.034, -.066, -.2), (.044, -.092, -.2)]); strap(R['strap_left'].astype(float), float(R['pad_left']), [(-.004, -.006, -.022), (-.007, -.012, -.050), (-.012, -.030, -.2), (-.022, -.056, -.2)])

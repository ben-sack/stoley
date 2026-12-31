"""Sews the backpack: pattern pieces, half-full contents, gravity, floor and shelf. Writes bag.npz, which bag.py reads; run it again only to change the shape.

  ah-blender.py art/studio/table/sew.py -- <out folder> [body,pocket,straps]

Axes of the bag: origin in the middle of its foot, front to -Y, floor at z 0. The shelf behind it stands 6 degrees askew, as in the room.
Pattern coordinates, metres: a point on the front or back panel is (x, z); on the band between them (s along the seam, t from front to back)."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, noise
from mathutils.geometry import delaunay_2d_cdt
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from studio.table import bag
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[0]); DO = A[1].split(',') if len(A) > 1 else ['body', 'pocket', 'straps']; os.makedirs(OUT, exist_ok=True)
SET = dict(bend=12., stiff=40., g=.6, press=.25, shrink=.02, tall=.37, up=.070, frames=60, step=.013, tension=28., mass=.18, hold=.20, drop=.026, back=.032, deep=.132, ppress=.15, pbend=8., pad=.385, foot=.96, edge=.20, pg=.5, arch=3.0); SET.update({q.split('=')[0]: float(q.split('=')[1]) for q in A[2:]})
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
scene = bpy.context.scene; COL = scene.collection
H, W0, W1, D = .425, .166, .157, .160                                     # height, half the width at the foot and at the shoulders, depth
STEP = SET['step']; LEAN = math.radians(4.5); YB = .080; TURN = math.radians(-6); SHELF = .1125     # the shelf's front edge, from the bag's middle

# ------------------------------------------------------------------ pattern
def outline(step):
    """The arch, from the middle of the foot anticlockwise seen from the front, evenly stepped."""
    r, z1, p = .026, .245, SET['arch']; P = [(0., 0.)]
    P += [(W0 - r, 0.)] + [(W0 - r + r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(.1, math.pi / 2, 8)]
    P += [(W0 + (W1 - W0) * (z - r) / (z1 - r), z) for z in np.linspace(r + .01, z1, 12)]
    P += [(W1 * math.cos(a) ** (2 / p), z1 + (H - z1) * math.sin(a) ** (2 / p)) for a in np.linspace(.02, math.pi / 2, 90)]
    P = np.array(P); P = np.vstack([P, P[-2::-1] * (-1, 1)]); return even(P, step)
def even(P, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = round(d[-1] / step); s = np.arange(n) * d[-1] / n; return np.stack([np.interp(s, d, P[:, k]) for k in range(P.shape[1])], 1), d[-1]
def fill(ring, step, seed):
    """Triangles of one size inside a ring; the ring's points come first."""
    r = np.random.default_rng(seed); lo, hi = ring.min(0), ring.max(0); pts = [(x + (step / 2 if j % 2 else 0), z) for j, z in enumerate(np.arange(lo[1], hi[1], step * .866)) for x in np.arange(lo[0], hi[0], step)]; pts = np.array(pts) + r.uniform(-.12, .12, (len(pts), 2)) * step
    a, b = ring, np.roll(ring, -1, 0); d = b - a; q = pts[:, None] - a[None]; t = np.clip((q * d).sum(2) / (d * d).sum(1), 0, 1); near = np.linalg.norm(q - t[..., None] * d, axis=2).min(1)
    x, z = pts.T; side = ((a[:, 1] > z[:, None]) != (b[:, 1] > z[:, None])) & (x[:, None] < (b[:, 0] - a[:, 0]) * (z[:, None] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0]); pts = pts[(side.sum(1) % 2 == 1) & (near > step * .62)]
    V = np.vstack([ring, pts]); n = len(ring); v, _, f, *_ = delaunay_2d_cdt([Vector(p) for p in V], [], [list(range(n))], 1, 1e-7); assert len(v) == len(V), (len(v), len(V)); return V, np.array([list(q) for q in f])

def mesh(name, V, F):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); me.update(); o = bpy.data.objects.new(name, me); COL.objects.link(o); return o
def group(o, name, w):
    g = o.vertex_groups.new(name=name)
    for k in np.unique(np.round(w, 2)):
        if k > 0: g.add([int(i) for i in np.nonzero(np.abs(w - k) < .006)[0]], float(k), 'REPLACE')
def solid(o, out=.0015, fr=8.):
    m = o.modifiers.new('hit', 'COLLISION'); s = o.collision; s.thickness_outer = out; s.thickness_inner = .004; s.cloth_friction = fr; s.damping = .5; s.use_culling = False; return o
def read(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get('co', q); return q.reshape(-1, 3).astype(float)
def sew(o, frames, mass=.18, tension=28, bend=1.2, bend_max=None, press=0., own=True, dist=.0018, quality=9, air=2., gravity=1., pin=1., shrink=0., stiff=None):
    m = o.modifiers.new('cloth', 'CLOTH'); s, c = m.settings, m.collision_settings; s.quality = quality; s.mass = mass; s.air_damping = air; s.bending_model = 'ANGULAR'
    s.tension_stiffness = s.compression_stiffness = tension; s.shear_stiffness = tension * .5; s.bending_stiffness = bend; s.tension_damping = s.compression_damping = 8; s.shear_damping = 8; s.bending_damping = .8
    if 'pin' in o.vertex_groups: s.vertex_group_mass = 'pin'; s.pin_stiffness = pin
    if stiff: s.vertex_group_bending = 'stiff'; s.bending_stiffness_max = stiff
    if shrink: s.vertex_group_shrink = 'seam'; s.shrink_min = 0.; s.shrink_max = shrink
    if press: s.use_pressure = True; s.uniform_pressure_force = press
    if o.data.shape_keys: s.rest_shape_key = o.data.shape_keys.key_blocks['sewn']
    s.effector_weights.gravity = gravity; c.use_collision = True; c.collision_quality = 4; c.distance_min = dist; c.use_self_collision = own; c.self_distance_min = dist; c.self_friction = 5; m.point_cache.frame_start = 1; m.point_cache.frame_end = frames
    scene.frame_start, scene.frame_end = 1, frames; last = None
    for f in range(1, frames + 1):
        scene.frame_set(f)
        if f % 10 == 0 or f == frames: v = read(o); print('SEW', o.name, f, 'moves %.2f mm' % (1000 * np.abs(v - last).max() if last is not None else 0), 'top %.3f' % v[:, 2].max(), flush=True); last = v
    v = read(o); o.modifiers.remove(m); o.data.shape_keys and o.shape_key_clear(); o.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); o.data.update(); return v
def room_():
    b = mesh('floor', [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)]); solid(b, .001, 30)
    n = Matrix.Rotation(-TURN, 4, 'Z'); V = [n @ Vector(p) for p in ((-.6, SHELF, -.1), (.6, SHELF, -.1), (.6, SHELF, .9), (-.6, SHELF, .9))]; solid(mesh('shelf', V, [(0, 1, 2, 3)]), .001, 12)
def lumps(p, k, seed): return noise.noise(Vector(p) * k + Vector((seed, 0, 0)))
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
BACKLINE = lambda z: YB + math.tan(LEAN) * z                               # the padded back, leaning

SKEW = lambda x, z: np.maximum(0, BACKLINE(np.asarray(z, float)) - ((SHELF - math.sin(TURN) * np.asarray(x, float)) / math.cos(TURN) - .0075))      # how far it would stand in the shelf there

# ------------------------------------------------------------------ the bag
def body():
    ring, L = outline(STEP); n = len(ring); V2, F2 = fill(ring, STEP, 3); k = len(V2); m = round(D / STEP); off = 2 * k
    lean = lambda x, y, z: (x, y - D + BACKLINE(z) - SKEW(x, z), z); V = [lean(x, 0, z) for x, z in V2] + [lean(x, D, z) for x, z in V2]; F = [tuple(f) for f in F2] + [tuple(f[::-1] + k) for f in F2]
    for j in range(1, m): V += [lean(x, D * j / m, z) for x, z in ring]
    row = lambda j: (lambda i: i % n) if j == 0 else (lambda i: k + i % n) if j == m else (lambda i: off + (j - 1) * n + i % n)
    for j in range(m):
        a, b = row(j), row(j + 1)
        for i in range(n): F += [(a(i), b(i), b(i + 1)), (a(i), b(i + 1), a(i + 1))] if (i + j) % 2 else [(a(i), b(i), a(i + 1)), (b(i), b(i + 1), a(i + 1))]
    V = np.array(V); part = np.r_[np.zeros(len(F2), int), np.ones(len(F2), int), np.full(2 * n * m, 2)]
    o = mesh('body', V, F); a, b, c = V[F[0][0]], V[F[0][1]], V[F[0][2]]; out = np.cross(b - a, c - a)[1] < 0; print('front looks out', out, len(V), 'points', len(F), 'triangles')
    if not out: o.data.flip_normals(); F = [f[::-1] for f in F]
    x, z = V2.T; ed = np.full(k, 1.); d = np.sqrt(((V2[:, None] - ring[None]) ** 2).sum(2)).min(1)
    pin = np.zeros(len(V)); pin[k:2 * k] = np.where(z > .30, .85, 1.) * sm(.004, .030, d); top = ring[:, 1] > .395; pin[k:k + n][top] = np.maximum(pin[k:k + n][top], .55)
    # where the arch hangs once the bag is half empty: piping and zip keep a line, the right shoulder has gone down further
    def hang(p, t):
        x, y, z = p.T; u = sm(.20, .42, z) * (1 - t); r_ = sm(-.05, .13, x); q = np.stack([x * (1 - .035 * u) + .004 * u, y + u * (SET['back'] + .012 * r_), z - u * (SET['drop'] + .013 * r_) + u * .004 * np.sin(x * 38 + 1)], 1); low = (1 - sm(.02, .16, z)) * (1 - t); q[:, 1] -= .010 * low * np.cos(x * 9); return q
    T = np.r_[np.zeros(k), np.ones(k), np.repeat(np.arange(1, m) / m, n)]; G = hang(V, T); foot = ring[:, 1] < .012; h = SET['hold']; pin[:n] = np.where(foot, SET['foot'], h)
    for j in range(1, m): pin[off + (j - 1) * n:off + j * n] = np.where(foot, SET['foot'], h * .8 if abs(D * j / m - .034) < STEP * .6 else 0)
    group(o, 'pin', pin); o.shape_key_add(name='Basis'); r0 = o.shape_key_add(name='sewn'); r0.value = 0; o.data.shape_keys.reference_key.data.foreach_set('co', G.astype(np.float32).ravel()); r0.data.foreach_set('co', V.astype(np.float32).ravel()); o.data.vertices.foreach_set('co', G.astype(np.float32).ravel()); o.data.update()
    stiff = np.zeros(len(V)); stiff[:n] = 1; stiff[k:2 * k] = .8; q = np.zeros(len(V)); q[:n] = 1
    for j in range(1, m): t = D * j / m; stiff[off + (j - 1) * n:off + j * n] = max(math.exp(-(t / .010) ** 2), .8 * math.exp(-((t - .034) / .012) ** 2)); q[off + (j - 1) * n:off + j * n] = .6 * math.exp(-((t - .034) / .012) ** 2)      # the piping, and the zip with its tapes
    group(o, 'stiff', stiff); group(o, 'seam', q)
    # what is in it: a few flat things at the back, something soft in front of them, more to the left than to the right
    nu, nv = 72, 60; C = []
    for j in range(nv + 1):
        t = j / nv; z = .009 + (SET['tall'] - .009) * t; f = max(0., 1 - max(0., (t - .55) / .45) ** 2.6) ** .5; g = min(1., (t / .05)) ** .5 if t < .05 else 1.
        for i in range(nu):
            a = 2 * math.pi * i / nu; e = .42; cx, cy = (math.copysign(abs(math.cos(a)) ** e, math.cos(a)), math.copysign(abs(math.sin(a)) ** e, math.sin(a))); wide = .146 * (1 - .10 * t) * (.35 + .65 * f) * (.90 + .10 * g); deep = (SET['deep'] - SET['up'] * sm(.35, .95, t)) * (.30 + .70 * f) * (.90 + .10 * g)
            px = wide * cx - .010 * t; py = BACKLINE(z) - SKEW(px, z) - .007 - deep / 2 + deep / 2 * cy; bump = .0100 * lumps((px, py, z), 13, 2.) + .0045 * lumps((px, py, z), 31, 5.); front = max(0., -cy); C.append((px * (1 + .02 * lumps((0, 0, z), 9, 1.)), py + front * (abs(bump) * -.2 + bump * sm(.10, .30, t) * 1.2 + .012 * sm(.25, .8, t) * (px > 0) * px / .14 - .004), z))
    f = [(j * nu + i, j * nu + (i + 1) % nu, (j + 1) * nu + (i + 1) % nu, (j + 1) * nu + i) for j in range(nv) for i in range(nu)] + [tuple(range(nu))[::-1], tuple(range(nv * nu, nv * nu + nu))]; solid(mesh('inside', C, f), .0015, 6)
    v = sew(o, int(SET['frames']), press=SET['press'], bend=SET['bend'], stiff=SET['stiff'], shrink=SET['shrink'], gravity=SET['g'], tension=SET['tension'], mass=SET['mass'], dist=.003); v[:, 2] = np.where(v[:, 2] < .003, .003 + (v[:, 2] - .003) * .04, v[:, 2]); return dict(v=v, f=np.array(F), part=part, pat=V2, ring=ring, long=L, n=n, k=k, m=m, off=off, deep=D)

def pocket(b):
    """The front pocket: a panel with walls, its edge sewn to the bag, a few things in it."""
    S = bag.body_sheet(b, 2); solid(S.object('body_', None), .001, 10); st = .0095; z0, z1, w0, w1 = .030, .246, .127, .121; P = []
    for cx, cz, r, a0 in ((w0 - .034, z0 + .034, .034, -math.pi / 2), (w1 - .046, z1 - .046, .046, 0), (-w1 + .046, z1 - .046, .046, math.pi / 2), (-w0 + .034, z0 + .034, .034, math.pi)): P += [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.linspace(a0, a0 + math.pi / 2, 9)]
    ring, _ = even(np.array(P + P[:1]), st); n = len(ring); V2, F2 = fill(ring, st, 5); wall = lambda z: .034 - .023 * sm(.06, .235, z)
    rows = [ring, ring]; flat = [np.c_[ring[:, 0], -wall(ring[:, 1]) * t, ring[:, 1]] for t in (0, .5)] + [np.c_[V2[:, 0], -wall(V2[:, 1]), V2[:, 1]]]; hung = [S.many(ring, .0012), S.many(ring, .0012 + wall(ring[:, 1]) * .5), S.many(V2, .0012 + wall(V2[:, 1]) * (1 - .25 * sm(.10, .20, V2[:, 1])) + .001)]
    F = [q for j in range(2) for i in range(n) for q in ((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n), (j * n + i, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))] + [tuple(int(k) + 2 * n for k in f) for f in F2]
    flat, hung = np.vstack(flat), np.vstack(hung); o = mesh('pocket', hung, F); a, c, d = (hung[k] for k in F[-1]); print('pocket looks out', np.cross(c - a, d - a)[1] < 0)
    if np.cross(c - a, d - a)[1] > 0: F = [f[::-1] for f in F]; o.data.flip_normals()
    uv = np.vstack([ring * 1., ring, V2]); mid = ring.mean(0); q = ring - mid; q /= np.linalg.norm(q, axis=1)[:, None]; uv[:n] += q * wall(ring[:, 1])[:, None]; uv[n:2 * n] += q * wall(ring[:, 1])[:, None] * .5
    pin = np.zeros(len(hung)); pin[:n] = 1; pin[n:2 * n] = .25; e = pin[2 * n:3 * n]; e[:] = np.where(ring[:, 1] > .20, .35, SET['edge']); group(o, 'pin', pin); seam = np.zeros(len(hung)); seam[2 * n:3 * n] = 1; group(o, 'seam', seam); group(o, 'stiff', seam)
    o.shape_key_add(name='Basis'); r0 = o.shape_key_add(name='sewn'); r0.value = 0; r0.data.foreach_set('co', flat.astype(np.float32).ravel())
    # what lies in it: something flat on the left, something round beside it
    C, f = [], []
    for cx, cz, rx, rz, t, tilt in ((-.040, .088, .062, .044, .024, .12), (.062, .074, .032, .032, .027, 0)):
        k0 = len(C); nu, nv = 40, 20; c = lambda a, e: math.copysign(abs(math.cos(a)) ** e, math.cos(a)); s_ = lambda a, e: math.copysign(abs(math.sin(a)) ** e, math.sin(a)); e = .5 if tilt else .95
        for j in range(nv + 1):
            for i in range(nu): a, h = 2 * math.pi * i / nu, math.pi * (j / nv - .5); x, z = rx * c(a, e) * c(h, .45), rz * s_(a, e) * c(h, .45); C.append(S.at((cx + x * math.cos(tilt) - z * math.sin(tilt), cz + x * math.sin(tilt) + z * math.cos(tilt)), .004 + t * (.5 + .5 * s_(h, .6))))
        f += [(k0 + j * nu + i, k0 + j * nu + (i + 1) % nu, k0 + (j + 1) * nu + (i + 1) % nu, k0 + (j + 1) * nu + i) for j in range(nv) for i in range(nu)]
    solid(mesh('things', C, f), .001, 6); v = sew(o, 60, press=SET['ppress'], bend=SET['pbend'], stiff=60., shrink=.02, gravity=SET['pg'], tension=28., mass=.18, dist=.002)
    E = np.unique(np.sort(np.vstack([np.array(F)[:, [0, 1]], np.array(F)[:, [1, 2]], np.array(F)[:, [2, 0]]]), 1), axis=0); free = np.arange(len(v)) >= 3 * n
    for _ in range(3): a = np.zeros_like(v); c = np.zeros(len(v)); np.add.at(a, E[:, 0], v[E[:, 1]]); np.add.at(a, E[:, 1], v[E[:, 0]]); np.add.at(c, E.ravel(), 1); v[free] += .5 * (a / c[:, None] - v)[free]      # coated cloth does not pinch to a point
    return dict(v=v, f=np.array(F), uv=uv, n=n)

def straps(b, p):
    """Padded strap, buckle, webbing: one strip each, sewn on above and below, dropped between bag, shelf and floor."""
    S = bag.body_sheet(b, 2); solid(S.object('body_', None), .001, 10); out = {}; ring, n_ = b['ring'], int(b['n']); per = float(b['long'])
    for name, way, side in (('right', [(.050, .1130, .345), (.110, .1190, .356), (.180, .1190, .332), (.222, .1080, .258), (.236, .086, .150), (.238, .078, .066), (.226, .074, .022)], 1), ('left', [(-.050, .1050, .340), (-.105, .1000, .350), (-.162, .0905, .312), (-.186, .0850, .230), (-.196, .074, .130), (-.202, .062, .060), (-.194, .062, .022)], -1)):
        # its lower end is sewn into the seam at the back corner, a hand's width above the floor
        j = int(np.argmin(np.abs(ring[:n_ // 2, 1] - .024) + (ring[:n_ // 2, 0] < .15))); u = j * per / n_ if side > 0 else per - j * per / n_; e, q = S.at((u, 2 + .146), 0, True); way = way + [tuple(e + q * .026 + (0, 0, -.010)), tuple(e + q * .003), tuple(e - q * .012)]
        c = bpy.data.curves.new('c', 'CURVE'); c.dimensions = '3D'; sp = c.splines.new('NURBS'); sp.points.add(len(way) - 1); sp.use_endpoint_u = True; sp.order_u = 4; c.resolution_u = 40
        for q, w in zip(sp.points, way): q.co = (*w, 1)
        t = bpy.data.objects.new('c', c); COL.objects.link(t); me = t.to_mesh(); W = np.array([q.co[:] for q in me.vertices]); bpy.data.objects.remove(t); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]; L = d[-1]; st = .0105; n = round(L / st); s = np.linspace(0, L, n + 1); C = np.stack([np.interp(s, d, W[:, k]) for k in range(3)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        # its face looks into the room where it comes out behind the bag, and turns to the side on the way down, so that the webbing can roll under to the corner
        N = np.tile((side * .25, -1, .1), (n + 1, 1)); N -= (N * T).sum(1)[:, None] * T; N /= np.linalg.norm(N, axis=1)[:, None]; B = np.cross(N, T); tw = sm(.10, .43, s)[:, None]; B = B * (1 - tw) + np.array((.30, side * 1., 0)) * tw; B -= (B * T).sum(1)[:, None] * T; B /= np.linalg.norm(B, axis=1)[:, None]; pad = SET['pad']; hw = np.where(s < pad, .031 - .0185 * sm(pad - .035, pad, s), .0125); cols = 5
        V = np.array([C[i] + B[i] * hw[i] * a for i in range(n + 1) for a in np.linspace(-1, 1, cols)]); V[:, 2] = np.maximum(V[:, 2], .006); F = [q for i in range(n) for j in range(cols - 1) for q in [(i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, (i + 1) * cols + j)]]
        o = mesh('strap_' + name, V, F); w = np.zeros(len(V)); w[:2 * cols] = 1; w[-2 * cols:] = 1; group(o, 'pin', w); k = np.repeat(np.where(s < pad, 1., .10), cols); group(o, 'stiff', k); v = sew(o, 70, bend=2., stiff=160., gravity=.8, tension=60., mass=.3, dist=.0055, own=False, air=3.); out['strap_' + name] = v.reshape(n + 1, cols, 3); out['pad_' + name] = pad / L
    return out

room_(); f = lambda n: f'{OUT}/{n}.npz'; get = lambda n: dict(np.load(f(n)))
if 'body' in DO: np.savez_compressed(f('body'), **body())
if 'pocket' in DO: [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name in ('inside', 'body')]; np.savez_compressed(f('pocket'), **pocket(get('body')))
if 'straps' in DO: [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name in ('inside', 'things', 'body', 'body_')]; np.savez_compressed(f('straps'), **straps(get('body'), None))
if all(os.path.exists(f(n)) for n in ('body', 'pocket', 'straps')):
    q = {f'{n}_{k}': (v.astype(np.float32) if v.dtype == float and v.ndim else v) for n in ('body', 'pocket', 'straps') for k, v in get(n).items()}; np.savez_compressed(f('bag'), **q); print('BAG', os.path.getsize(f('bag')))
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{DO[-1]}.blend')

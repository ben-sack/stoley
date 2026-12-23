"""The entrance's own data. Coats: cut from flat patterns, sewn, and hung on their hooks by a cloth simulation. Textures: painted. CPU only.

  Blender -b --factory-startup --python make_entrance.py -- coats [name]     hang them and store the full meshes (minutes)
  Blender -b --factory-startup --python make_entrance.py -- light            drop what nobody can see, thin out, lay into the texture
  Blender -b --factory-startup --python make_entrance.py -- paint            skin.png, shine.png and glow.png
Results go to AH_ASSETS/entrance/<REV>/ (AH_ENTRANCE overrides it, for trials). A finished revision is never changed: raise REV instead."""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene.kit import *
from mathutils.geometry import delaunay_2d_cdt
from scene.modules import entrance as E
from scene.modules.entrance import DATA

STEP = .0195                                            # distance between cloth points, metres
# Half patterns in metres: x from the middle outwards, v down from the neck. Sleeves are cut at a slant, and gravity brings them down.
COATS = {
    'long': dict(neck=.085, tip=(.225, .055), sleeve=.60, slant=58, cuff=.150, pit=(.275, .285), waist=(.265, .52), hem=(.335, 1.07), over=.045, roll=.40, lapel=.085, collar=.075,
                 mass=.30, bend=2.6, seed=3, lean=.012),
    'short': dict(neck=.080, tip=(.225, .060), sleeve=.59, slant=60, cuff=.120, pit=(.285, .270), waist=(.265, .45), hem=(.262, .70), over=.020, roll=.10, lapel=.040, collar=.082,
                  mass=.30, bend=3.5, seed=8, lean=-.012),
}
# Frames per round. After each round the cloth stands still and falls again from there, which takes the swinging out of it
ROUNDS = [45] + [9] * 34

def line(a, b, step=STEP):
    n = max(1, round(math.dist(a, b) / step)); return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
def path(*p): return [q for a, b in zip(p, p[1:]) for q in line(a, b)] + [p[-1]]
def curve(a, m, b, n=8):
    """From a to b, bulging to m."""
    return [((1 - t) ** 2 * a[0] + 2 * t * (1 - t) * m[0] + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * t * (1 - t) * m[1] + t * t * b[1]) for t in np.linspace(0, 1, n)]

def fill_in(outline, r):
    """Even triangles inside an outline whose own points are kept."""
    P = np.array(outline); lo, hi = P.min(0), P.max(0); pts = []
    for j in range(int((hi[1] - lo[1]) / (STEP * .866)) + 1):
        for i in range(int((hi[0] - lo[0]) / STEP) + 2):
            q = (lo[0] + (i + .5 * (j % 2)) * STEP + r.uniform(-.1, .1) * STEP, lo[1] + (j + .5) * STEP * .866 + r.uniform(-.1, .1) * STEP)
            if inside(q, P) and far(q, P) > STEP * .62: pts.append(q)
    v, e, f, *_ = delaunay_2d_cdt([Vector(q) for q in outline + pts], [], [list(range(len(outline)))], 1, 1e-6)
    if len(v) != len(outline) + len(pts): sys.exit(f'the outline crosses itself: {len(v)} points from {len(outline)} + {len(pts)}; ' + str([tuple(round(k, 4) for k in q) for q in v if min(math.dist(q, o) for o in outline + pts) > 1e-5][:6]) + str([a for i, a in enumerate(outline) if any(math.dist(a, b) < 1e-3 for b in outline[:i])]))
    return [tuple(q) for q in v], [tuple(t) for t in f]
def inside(q, P):
    a, b = P, np.roll(P, -1, 0); c = (a[:, 1] > q[1]) != (b[:, 1] > q[1])
    with np.errstate(divide='ignore', invalid='ignore'): x = (b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (c & (q[0] < x)).sum() % 2 == 1
def far(q, P, closed=True):
    a, b = (P, np.roll(P, -1, 0)) if closed else (P[:-1], P[1:]); d = b - a; t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    return np.hypot(*(a + d * t[:, None] - q).T).min()

def pattern(c, r):
    """Points (x, v), their panel, triangles, and the points on the neck where the loop is. Panels: 0 back, 1 and -1 fronts, 2 and -2 collar with lapels."""
    s = math.radians(c['slant']); d, n = np.array((math.cos(s), math.sin(s))), np.array((-math.sin(s), math.cos(s)))
    tip, pit = np.array(c['tip']), np.array(c['pit']); cuff = tip + d * c['sleeve']; inner = cuff + n * c['cuff']; N = (c['neck'], 0.)
    seam_top = path(N, tuple(tip), tuple(cuff)); hole = path(tuple(cuff), tuple(inner)); seam_low = path(tuple(inner), tuple(pit), c['waist'], c['hem'])
    mirror = lambda L: [(-x, v) for x, v in L]
    pts, pan, tri, key = [], [], [], {}
    def add(q, p, share):
        k = (round(q[0], 5), round(q[1], 5)) if share else (round(q[0], 5), round(q[1], 5), p)
        if k not in key: key[k] = len(pts); pts.append(q); pan.append(p)
        return key[k]
    sewn = {(round(x, 5), round(v, 5)) for L in (seam_top, seam_low) for q in (L, mirror(L)) for x, v in q}
    def panel(outline, p):
        out = []
        for q in outline:
            if not out or math.dist(q, out[-1]) > 1e-4: out.append(q)
        if math.dist(out[0], out[-1]) < 1e-4: out.pop()
        v, f = fill_in(out, r); v[:len(out)] = out        # the seam's own points, not the triangulator's rounded ones, or front and back do not meet
        i = [add(q, p, (round(q[0], 5), round(q[1], 5)) in sewn) for q in v]
        tri.extend([tuple(i[k] for k in (t if p else t[::-1])) for t in f])
    hemb = path(c['hem'], (0., c['hem'][1] + .012)); half = seam_top + hole[1:] + seam_low[1:] + hemb[1:]
    nape = curve((0., .018), (.06, .018), N, 6)
    panel(nape[:-1] + half + mirror(half)[::-1][1:] + mirror(nape)[::-1][:-1], 0)
    fronts = {}
    for sd in (1, -1):
        edge = curve(N, (.045, c['roll'] * .55), (-c['over'], c['roll']), max(6, round(c['roll'] / STEP)))
        hemf = path(c['hem'], (-c['over'], c['hem'][1] + .012)); down = path((-c['over'], c['hem'][1] + .012), (-c['over'], c['roll']))
        o = seam_top + hole[1:] + seam_low[1:] + hemf[1:] + down[1:] + edge[::-1][1:]
        panel([(sd * x, v) for x, v in o], sd); fronts[sd] = [(sd * x, v) for x, v in edge]
    # collar and lapels: a strip that starts on the roll line and lies folded outwards
    roll = [*fronts[-1][::-1], *mirror(nape)[::-1][1:-1], *nape[:-1], *fronts[1]]; k = len(roll); mid = next(i for i, q in enumerate(roll) if abs(q[0]) < 1e-9 and q[1] < .05)
    L = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(roll, roll[1:])])]); L = (L - L[mid]); wide = []
    ends = max(-L[0], L[-1])
    for t in np.abs(L):
        t0 = t / ends; notch = .11 / ends if c['roll'] > .2 else 9
        wide.append(c['collar'] if t0 < notch else c['lapel'] * 1.12 * min(1, (1 - t0) / .55) if t0 < 1 else 0.) if c['roll'] > .2 else wide.append(c['collar'] * (1 if t0 < .97 else .92))
    n1, n2 = len(fronts[-1]), k - len(fronts[1]); A = np.array(pts); first = []           # the same points as on the panels' own edges
    for i, q in enumerate(roll):
        side = -1 if i < n1 else 1 if i >= n2 else 0; d2 = np.hypot(*(A - q).T) + 1e-3 * (np.array(pan) != side); first.append(int(d2.argmin())); assert d2.min() < 2e-3, q
    # cut flat in (length along the roll line, width), so that its triangles are even up to the point where the lapel runs out
    T = np.gradient(np.array(roll), axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; O = []
    for i, (x, v) in enumerate(roll):
        back = abs(L[i]) < c['neck'] * 1.02; o = np.array((T[i][1], -T[i][0])) if not back else np.array((x * 1.5, 1.)) / math.hypot(x * 1.5, 1.)
        O.append(-o if not back and o[0] * L[i] < 0 else o)
    O = np.array(O); R = np.array(roll); lie = [(float(l), 0.) for l in L]; rim = [(float(l), float(w)) for l, w in zip(L, wide) if w > STEP * .45]
    rim = [q for a, b in zip(rim, rim[1:]) for q in line(a, b)] + [rim[-1]]
    v, f = fill_in(lie + ([] if rim[-1][0] < L[-1] - 1e-6 else line(lie[-1], rim[-1])[1:-1]) + rim[::-1] + ([] if rim[0][0] > L[0] + 1e-6 else line(rim[0], lie[0])[1:-1]), r); i = list(first)
    for t, w in v[len(first):]:
        at = lambda A: np.array([np.interp(t, L, A[:, 0]), np.interp(t, L, A[:, 1])]); o = at(O); q = at(R) + o / np.linalg.norm(o) * w
        pts.append(tuple(q)); pan.append(3 if abs(t) < c['neck'] * 1.02 else 2 if t > 0 else -2); i.append(len(pts) - 1)
    tri.extend([tuple(i[k] for k in t) for t in f])
    e = np.sort(np.array([(t[i], t[(i + 1) % 3]) for t in tri for i in range(3)]), 1); _, m = np.unique(e, axis=0, return_counts=True); print('[pattern] edges by number of faces', np.bincount(m))
    loop = [i for i, (q, p) in enumerate(zip(pts, pan)) if p == 0 and abs(q[0]) < .040 and q[1] < .024]
    seams = [np.array(seam_top), np.array(seam_low), np.array(mirror(seam_top)), np.array(mirror(seam_low))]
    return np.array(pts), np.array(pan), tri, loop, seams

def hang(name):
    c = COATS[name]; r = _random_state(c['seed']); P, pan, tri, loop, seams = pattern(c, r)
    d = np.array([min(far(q, s, False) for s in seams) for q in P]); puff = np.minimum(.055, .55 * d ** .9)
    y = np.where(pan == 0, puff, -puff); y[np.abs(pan) == 2] -= .010; y[pan == 3] += .010
    side = np.where((pan == 1) & (P[:, 0] < c['over'] * 1.2), -.006, 0.); y = y + side
    co = np.c_[P[:, 0], y, -P[:, 1]]
    # The wall the coat leans on. The hook holds the collar 46 mm off it; the collar is drawn together while the cloth falls
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, .062, -.5), rotation=(math.pi / 2, 0, 0)); w = bpy.context.object
    w.modifiers.new('c', 'COLLISION'); w.collision.thickness_outer = .004; w.collision.cloth_friction = 12
    held = co.copy()
    for i in loop: held[i] = (co[i][0] * .55, .016, .004 - 2.5 * abs(co[i][0]) ** 1.5)
    # 9.81 down, and enough towards the wall that nothing swings away from it
    scene.gravity = (c['lean'] * 9.81, 1.9, -9.81); now = co; total = 0
    for k, frames in enumerate(ROUNDS):
        me = bpy.data.meshes.new(name); me.from_pydata(now.tolist(), [], tri); ob = link(bpy.data.objects.new(name, me)); g = ob.vertex_groups.new(name='pin'); g.add(loop, 1, 'REPLACE')
        ob.shape_key_add(name='Basis'); q = ob.shape_key_add(name='cut'); q.data.foreach_set('co', co.astype(np.float32).ravel()); q.value = 0       # lengths and folds as cut and sewn
        if k == 0:
            q = ob.shape_key_add(name='held'); q.data.foreach_set('co', held.astype(np.float32).ravel()); q.value = 0; q.keyframe_insert('value', frame=1); q.value = 1; q.keyframe_insert('value', frame=30)
        m = ob.modifiers.new('cloth', 'CLOTH'); s = m.settings; s.vertex_group_mass = 'pin'; s.rest_shape_key = ob.data.shape_keys.key_blocks['cut']; s.quality = 9; s.mass = c['mass']; s.air_damping = 1.5
        s.tension_stiffness = s.compression_stiffness = 500; s.shear_stiffness = 60; s.bending_stiffness = c['bend']; s.tension_damping = s.compression_damping = s.shear_damping = 20; s.bending_damping = .5; s.pin_stiffness = 1
        q = m.collision_settings; q.use_collision = True; q.distance_min = .003; q.use_self_collision = True; q.self_distance_min = .0036; q.collision_quality = 4; q.self_friction = 5
        scene.frame_start, scene.frame_end = 1, frames; m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
        for f in range(1, frames + 1): scene.frame_set(f)
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; new = np.empty(len(P) * 3); e.vertices.foreach_get('co', new); new = new.reshape(-1, 3); total += frames
        if k % 5 == 0 or k == len(ROUNDS) - 1: print(f'[{name}] round {k}', 'moved %.1f mm, half of it under %.1f mm' % tuple(1000 * np.percentile(np.linalg.norm(new - now, axis=1), (100, 50))), 'size', np.ptp(new, 0).round(3), flush=True)
        now = new; scene.frame_set(1); bpy.data.objects.remove(ob)
    os.makedirs(DATA, exist_ok=True)
    np.savez_compressed(f'{DATA}/{name}_full.npz', co=now.astype(np.float32), pattern=P.astype(np.float32), panel=pan.astype(np.int8), tri=np.array(tri, np.int32))
    print(f'[{name}] points {len(P)} triangles {len(tri)}'); bpy.data.objects.remove(w)

def _random_state(seed):
    import random; return random.Random(seed)

# ------------------------------------------------------------------ coats for the site
KEEP = {'long': 1900, 'short': 1550}                    # triangles
EYES = [(x, y, z) for x in (-2.1, -1.4, -.85, -.3, .55, 1.6, 3.6) for y in (-3.45, -2.6, -.8) for z in (1.62,)] + [(-.6, .9, 1.62), (2.4, 4.0, 1.62), (-.9, -3.5, 1.45)]   # relative to the room: where people can stand

CLOTH = {'long': .0055, 'short': .0040}                 # thickness that shows at the edges
BUTTONS = {'long': (.47, .61, .75), 'short': (.17, .29, .41, .53)}

def triangles(me): me.calc_loop_triangles(); return me.loop_triangles
def settle(V, T, k, times):
    """Average neighbours, by a share k per point: takes the last crumple out, most of it in the collar."""
    e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); n = np.zeros(len(V)); np.add.at(n, e.ravel(), 1)
    for _ in range(times):
        s = np.zeros_like(V); np.add.at(s, e[:, 0], V[e[:, 1]]); np.add.at(s, e[:, 1], V[e[:, 0]]); V = V + (s / n[:, None] - V) * k[:, None]
    return V
def two_skins(n, co, F, U, hemmed, eyes, whole_coat):
    """Cloth with a thickness: the outside, the inside, and the edge between them, each only where somebody can see it. The site hides the backs of
    faces, and the bake lights one side, so each skin needs its own."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(co.tolist(), F.tolist()); N = np.cross(co[F[:, 1]] - co[F[:, 0]], co[F[:, 2]] - co[F[:, 0]]); out, ins = np.zeros(len(F), bool), np.zeros(len(F), bool)
    for i, f in enumerate(F):
        c = co[f].mean(0)
        for q in (c, *(c * .25 + co[f] * .75)):
            for e in eyes:
                w = e - Vector(q); L = w.length; w.normalize(); d = np.dot(N[i], w)
                if (out if d > 0 else ins)[i] or tree.ray_cast(Vector(q) + w * .0012, w, L)[0] is not None or whole_coat.ray_cast(Vector(q) + w * .014, w, L)[0] is not None: continue
                (out if d > 0 else ins)[i] = True
    def grow(k, rings):
        for _ in range(rings): v = np.zeros(len(co), bool); v[F[k].ravel()] = True; k = v[F].any(1)
        return k
    ins = islands(F, ins, len(co), 16)                  # at the outline, rounding makes specks of false insides
    out, ins = grow(out, 1), grow(ins, 1); vn = np.zeros_like(co); [np.add.at(vn, F[:, k], N) for k in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12
    lay = E.SKIN_AT['plain_' + n]; col = (U[:, :, 1] < 1 - (lay[1] - 2) / E.SKIN).all(1) & (U[:, :, 0] > (lay[0] - 2) / E.SKIN).all(1)
    x, _, w, _ = E.SKIN_AT[n]; near = np.abs((U[:, :, 0].mean(1) * E.SKIN - x) / w - .5) * E.PATTERN[n][0] < .085            # the front edges are faced with the coat's own cloth
    Ui = U.copy(); Ui[~col & ~near] = E.spot('lining_' + n, .5, .5); k = len(co); V = np.r_[co, co - vn * CLOTH[n]]; fs, us = [F[out], (F[ins] + k)[:, ::-1]], [U[out], Ui[ins][:, ::-1]]
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); ue = np.concatenate([U[:, [0, 1]], U[:, [1, 2]], U[:, [2, 0]]]); _, i, m = np.unique(np.sort(e, 1), axis=0, return_index=True, return_counts=True)
    i = i[m == 1]; i = i[hemmed[e[i]].all(1) & (out | ins)[i % len(F)]]; a, b = e[i].T; ua, ub = ue[i, 0], ue[i, 1]          # the cloth's own edges
    # the edge has points of its own, so that it shades as an edge
    r = len(V); V = np.r_[V, V]; fs += [np.c_[b, a, a + k] + r, np.c_[b, a + k, b + k] + r]; us += [np.stack([ub, ua, ua], 1), np.stack([ub, ua, ub], 1)]; F, U = np.concatenate(fs), np.concatenate(us)
    print(f'[{n}] outside {out.sum()}, inside {ins.sum()}, edge {2 * len(i)}'); i, F = np.unique(F, return_inverse=True); return V[i], F.reshape(-1, 3), U.reshape(-1, 2)
def buttons(n, co, F, U, V, T, P, pan, tree):
    """Horn buttons along the front edge that lies on top."""
    best = []
    for side in (1, -1):
        row = []
        for v in BUTTONS[n]:
            i = np.flatnonzero(pan == side); i = i[np.hypot(P[i, 0] - side * (.030 - COATS[n]['over']), P[i, 1] - v).argmin()]; t = T[(T == i).any(1)][:6]; N = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]).sum(0); N = Vector(N).normalized(); N = -N if N.y > 0 else N
            if tree.ray_cast(Vector(V[i]) + N * .002, Vector((0, -1, 0)))[0] is None: row.append((Vector(V[i]), N))
        if len(row) > len(best): best = row
    for p, N in best:
        a = N.orthogonal().normalized(); b = N.cross(a); r = .0125; k = len(co); at = lambda q, h: p + N * h + (a * math.cos(q) + b * math.sin(q)) * r
        ring = [at(2 * math.pi * i / 10, .0005) for i in range(10)] + [at(2 * math.pi * i / 10, .0045) for i in range(10)] + [p + N * .0036]; co = np.r_[co, np.array(ring)]
        f = [t for i in range(10) for t in ((k + i, k + (i + 1) % 10, k + 10 + (i + 1) % 10), (k + i, k + 10 + (i + 1) % 10, k + 10 + i), (k + 10 + i, k + 10 + (i + 1) % 10, k + 20))]
        F = np.r_[F, np.array(f)]; U = np.r_[U, np.tile(E.spot('horn', .5, .5), (len(f) * 3, 1))]
    print(f'[{n}] {len(best)} buttons'); return co, F, U

def islands(T, keep, n, least):
    """Drop connected pieces with fewer than `least` triangles."""
    keep = keep.copy(); root = np.arange(n)
    while True:                                         # smallest point number of each island
        low = root[T[keep]].min(1); new = root.copy()
        for k in range(3): np.minimum.at(new, T[keep][:, k], low)
        if (new == root).all(): break
        root = new
    size = np.bincount(root[T[keep][:, 0]], minlength=n); keep[keep] = size[root[T[keep][:, 0]]] >= least; return keep
def whole(T, keep, n):
    """Grow what is seen by one ring, then drop islands: single triangles would hang in the air."""
    near = np.zeros(n, bool); near[T[keep].ravel()] = True; return islands(T, near[T].sum(1) >= 2, n, 150)

def lighten():
    out = {}
    from mathutils.bvhtree import BVHTree
    for n, hx in E.COATS.items():
        d = np.load(f'{DATA}/{n}_full.npz'); V, T, P, pan = d['co'].astype(float), d['tri'], d['pattern'], d['panel']; V = settle(V, T, np.where(np.abs(pan) > 1, .5, .34), 9)
        q = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, m = np.unique(q, axis=0, return_counts=True); hem = np.unique(u[m == 1])        # the cloth's own edges
        tree = BVHTree.FromPolygons(V.tolist(), T.tolist()); eyes = [Vector((x - hx, -(y - E.WALL), z - E.HOOK)) for x, y, z in EYES]      # into the coat's space, whose wall is at +y
        eyes = [Vector((-e.x, e.y, e.z)) for e in eyes]; keep = []
        for t in T:
            c = V[t].mean(0); hit = False
            for q in (c, c * .3 + V[t[0]] * .7, c * .3 + V[t[1]] * .7, c * .3 + V[t[2]] * .7):
                for e in eyes:
                    w = e - Vector(q); L = w.length; w.normalize()
                    if tree.ray_cast(Vector(q) + w * .0015, w, L)[0] is None: hit = True; break
                if hit: break
            keep.append(hit)
        T1 = T[whole(T, np.array(keep), len(V))]; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], T1.tolist())
        # flat pattern to texture. Back and front lie on the same place; the collar has cloth of its own
        W, H_ = E.PATTERN[n]; uv = me.uv_layers.new(name='UVMap').data
        for f in me.polygons:
            col = max(abs(int(pan[v])) for v in f.vertices) > 1
            for l in f.loop_indices:
                x, v = P[me.loops[l].vertex_index]; uv[l].uv = E.spot('plain_' + n, (x + .16) / .32, 1 - (v + .06) / .50) if col else E.spot(n, x / W + .5, 1 - (v + .01) / H_)
        o = link(bpy.data.objects.new(n, me)); o.vertex_groups.new(name='hem').add([int(i) for i in hem], 1, 'REPLACE')
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        front = np.array([(pan[list(f.vertices)] ** 2 == 1).all() for f in me.polygons]); N = np.array([f.normal for f in me.polygons])
        if N[front, 1].mean() > 0: me.flip_normals()                            # the front looks towards -y here
        print(f'[{n}] front faces outwards: {abs(N[front, 1].mean()):.2f} on average, {(np.sign(N[front, 1]) == np.sign(N[front, 1].mean())).mean():.0%}')
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, KEEP[n] / len(me.polygons)); m.use_collapse_triangulate = True
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); co = np.array([v.co for v in me.vertices]); U = np.array([l.uv for l in me.uv_layers[0].data])[[i for t in triangles(me) for i in t.loops]]; F = np.array([t.vertices for t in triangles(me)])
        hemmed = np.array([any(g.weight > .5 for g in v.groups) for v in me.vertices]); co, F, U = two_skins(n, co, F, U.reshape(-1, 3, 2), hemmed, eyes, tree)
        co, F, U = buttons(n, co, F, U, V, T, P, pan, tree)
        # the simulation hangs coats on a wall at +y, seen from -y. Turn them about Z so that they hang on this wall and face the room
        co[:, 0] *= -1; co[:, 1] = E_WALL - co[:, 1]
        out.update({n + '_V': co.astype(np.float32), n + '_F': F.astype(np.int32), n + '_U': U.astype(np.float32)})
        print(f'[{n}] {len(T)} triangles, {len(T1)} seen, {len(F)} kept; x {co[:, 0].min():.3f} to {co[:, 0].max():.3f}, out {co[:, 1].min():.3f} to {co[:, 1].max():.3f}, z {co[:, 2].min():.3f} to {co[:, 2].max():.3f}')
    with open(f'{DATA}/coats.bin', 'wb') as f: np.savez_compressed(f, **out)
E_WALL = .062                                           # the simulation's wall, see hang()

# ------------------------------------------------------------------ paint
def noise(h, w, cell, r, across=1.):
    """Smooth noise around 0, about 1 high; `across` stretches it along the height."""
    f = r.normal(size=(h, w)); fy, fx = np.fft.fftfreq(h)[:, None] * across, np.fft.rfftfreq(w)[None]
    a = np.fft.irfft2(np.fft.rfft2(f) * np.exp(-((fx * cell) ** 2 + (fy * cell) ** 2) * 4), s=(h, w)); return a / a.std()
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def put(sheet, at, a): x, y, w, h = at; sheet[y:y + h, x:x + w] = a; 
def bleed(sheet, places, k=4):
    """Carry the edges on into the gaps, so that small versions of the texture do not pull in the background."""
    for x, y, w, h in places:
        x0, y0, x1, y1 = max(x - k, 0), max(y - k, 0), min(x + w + k, sheet.shape[1]), min(y + h + k, sheet.shape[0])
        yy, xx = np.mgrid[y0:y1, x0:x1]; sheet[y0:y1, x0:x1] = sheet[np.clip(yy, y, y + h - 1), np.clip(xx, x, x + w - 1)]
def save(name, a, data=False):
    a = np.clip(a, 0, 1); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h); i.pixels.foreach_set(np.dstack([a[::-1], np.ones((h, w))]).astype(np.float32).ravel()); i.filepath_raw = f'{DATA}/{name}.png'; i.file_format = 'PNG'; i.save()
mix = lambda a, b, t: a + (b - a) * t[..., None]
C3 = lambda *c: np.array(c, float)

def door_paint(r):
    """Old bottle-green gloss, repainted often: brush marks, dirt in the joints, wear where hands and feet go."""
    _, _, w, h = E.SKIN_AT['door']; x0, x1, z0, z1 = E.LEAF; X = x1 - (np.arange(w) + .5) / w * (x1 - x0); Z = z1 - (np.arange(h) + .5) / h * (z1 - z0); X, Z = np.meshgrid(X, Z)
    a, b, lo0, lo1, up0, up1 = x0 + E.STILE, x1 - E.STILE, z0 + E.KICK, E.LOCK[0], E.LOCK[1], z1 - E.TOP
    paint = C3(.050, .098, .070); col = np.ones((h, w, 3)) * paint
    col *= (1 + .10 * noise(h, w, 60, r) + .05 * noise(h, w, 5, r, .12))[..., None]                      # uneven coats, brush marks along the height
    inlow, inup = (X > a) & (X < b) & (Z > lo0) & (Z < lo1), (X > a) & (X < b) & (Z > up0) & (Z < up1); panel = inlow | inup
    def edge(p0, p1, q0, q1): return np.maximum(np.maximum(p0 - X, X - p1), np.maximum(q0 - Z, Z - q1))          # distance outside a rectangle
    e = np.where(Z < (lo1 + up0) / 2, edge(a, b, lo0, lo1), edge(a, b, up0, up1)); g = edge(*E.GLASS_AT)
    dirt = np.exp(-((e + .019) / .0045) ** 2) + np.exp(-((g - .045) / .005) ** 2) * inup + .7 * np.exp(-((g + .001) / .004) ** 2)
    s = (b - a - .036) / 6; j = np.abs((X - a - .018 + s / 2) % s - s / 2); joint = np.exp(-(j / .0026) ** 2) * panel * (e < -.022) * ~((g < .045) & inup); near = np.exp(-(j / .010) ** 2) * panel * (e < -.022) * ~((g < .045) & inup)
    # joints between stiles and rails, a hair wide
    hair = np.zeros((h, w))
    for zz in (lo0, lo1, up0, up1): hair += np.exp(-((Z - zz) / .0016) ** 2) * ((X < a) | (X > b)) * .0
    for xx in (a, b): hair += np.exp(-((X - xx) / .0013) ** 2) * ((Z < lo0) | ((Z > lo1) & (Z < up0)) | (Z > up1))
    col = mix(col, C3(.008, .010, .008), np.clip(.85 * joint + .55 * dirt + .6 * hair + .25 * near, 0, .92))
    # wear, down to an older cream coat and then to wood. Strongest on raised edges, round the handle and low down
    n = noise(h, w, 7, r) + .6 * noise(h, w, 2.2, r, .5); big = noise(h, w, 40, r)
    hx, hz = E.LEAF[1] - .056, 1.02; hand = np.exp(-(((X - hx + .02) / .085) ** 2 + ((Z - hz) / .20) ** 2)); feet = np.exp(-((Z - z0) / .20) ** 2)
    rim = np.exp(-((e + .004) / .005) ** 2) + np.exp(-((g - .018) / .008) ** 2) * inup + 1.1 * np.exp(-((X - x0) / .006) ** 2) + .6 * np.exp(-((X - x1) / .006) ** 2)
    w1 = step(n * .5 + .55 * big + 2.1 * hand + 1.1 * feet + 1.5 * rim, 2.15, 2.65); w2 = step(n * .5 + .55 * big + 2.1 * hand + 1.1 * feet + 1.5 * rim, 2.65, 3.1)
    col = mix(col, C3(.115, .125, .085), w1 * .8); col = mix(col, C3(.115, .062, .030) * 1.0, w2 * .9)
    col *= (1 - .42 * hand * step(-n, -1.2, 1.2))[..., None]                                               # grease round the handle
    col *= (1 - .30 * np.exp(-((Z - z0) / .35) ** 2) * (1 + .3 * big))[..., None]
    return col

def cloth_paint(n, r, plain=False):
    """A coat's cloth in its flat pattern: weave, seams, hems, pockets, and a little wear."""
    _, _, w, h = E.SKIN_AT[n]; W, H_ = E.PATTERN[n]; X, V = np.meshgrid(((np.arange(w) + .5) / w - .5) * W, (np.arange(h) + .5) / h * H_ - .01); c = COATS[n]
    A = np.abs(X); soft = noise(h, w, 45, r); fine = noise(h, w, 1.2, r)
    if n == 'long':                                     # tobacco herringbone
        col = np.ones((h, w, 3)) * C3(.235, .150, .083); k = (A / .024) % 2; up = np.where(k < 1, 1, -1); tw = np.sin((V * up + (A % .024)) / .0065 * 2 * np.pi * .5)
        col *= (1 + .085 * tw + .07 * soft + .025 * fine)[..., None]
    else:                                               # washed navy canvas
        col = np.ones((h, w, 3)) * C3(.062, .084, .124); col *= (1 + .11 * soft + .035 * fine + .05 * noise(h, w, 9, r))[..., None]
    if plain: return col
    s = math.radians(c['slant']); d, m = np.array((math.cos(s), math.sin(s))), np.array((-math.sin(s), math.cos(s))); tip = np.array(c['tip'])
    along, across = (A - tip[0]) * d[0] + (V - tip[1]) * d[1], (A - tip[0]) * m[0] + (V - tip[1]) * m[1]; sleeve = A - (c['tip'][0] + (c['pit'][0] - c['tip'][0]) * np.clip((V - tip[1]) / (c['pit'][1] - tip[1]), 0, 1))
    band = lambda q, t: np.exp(-(q / t) ** 2)
    seam = band(sleeve, .0028) * (V < c['pit'][1] + .01) * (V > tip[1] - .01) + .8 * band(along - c['sleeve'] + .035, .0022) * (sleeve > 0)
    body = sleeve < 0; hem = c['hem'][1] - .028 - V; seam += .7 * band(hem, .0022) * body; front = c['over'] - .020
    side = np.where(X > 0, X + c['over'] - .020, 0); seam += .6 * band(X - .0 + (c['over'] - .018) * np.where(X < .1, 1, 0), .0020) * 0
    # pockets: a flap on the coat, patches on the jacket
    if n == 'long': pk = np.maximum(np.abs(A - .150) - .072, np.abs(V - .640) - .026)
    else: pk = np.maximum(np.abs(A - .130) - .066, np.abs(V - .500) - .080)
    seam += .9 * band(pk, .0024) * body; lift = step(-pk, 0, .006) * body; col *= (1 + .10 * lift)[..., None]
    if n == 'short': seam += .8 * band(np.maximum(np.abs(A - .130) - .055, np.abs(V - .215) - .055), .0022) * body
    col *= (1 - .55 * np.clip(seam, 0, 1))[..., None]
    if n == 'short':                                    # pale wear beside the seams of canvas
        col = mix(col, C3(.115, .135, .165), .45 * np.clip(band(np.abs(sleeve) - .007, .004) * (V < c['pit'][1]) + band(hem + .012, .008) * body + band(np.abs(pk) - .006, .004) * body, 0, 1) * step(fine + soft, -1.5, 1.5))
    return col

def mat_paint(r):
    """Coir, trodden pale in the middle, with a dark woven border."""
    _, _, w, h = E.SKIN_AT['mat']; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); e = np.minimum(np.minimum(u, 1 - u) * .90, np.minimum(v, 1 - v) * .58)
    col = np.ones((h, w, 3)) * C3(.150, .092, .046); f = r.normal(size=(h, w)); col *= np.clip(1 + .12 * f + .12 * noise(h, w, 6, r), .3, 2)[..., None]
    b = step(e, .052, .046) * step(e, .008, .012); col = mix(col, C3(.030, .022, .016) * 1.0, b * .85)
    foot = np.exp(-((u - .5) / .24) ** 2 - ((v - .48) / .30) ** 2) * (1 + .25 * noise(h, w, 22, r)); col = mix(col, C3(.120, .088, .056), np.clip(foot, 0, 1) * .55)
    return col * (1 - .25 * step(noise(h, w, 30, r), .6, 2))[..., None]

def shine_paint(r):
    sheet = np.zeros((E.SHINE, E.SHINE, 3)); glow = np.zeros_like(sheet); brass = C3(.52, .335, .135)
    def metal(k, cell):
        _, _, w, h = E.SHINE_AT[k]; t = noise(h, w, cell, r); a = np.ones((h, w, 3)) * brass; a = mix(a, C3(.20, .125, .055), step(t, .1, 2.2) * .65); return a * (1 + .05 * noise(h, w, 2, r))[..., None]
    k = metal('kick', 34); _, _, w, h = E.SHINE_AT['kick']; yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(150):                                # scuffs from shoes, mostly low and in the middle
        x, y, L, a = r.normal(w / 2, w * .22), h * (1 - abs(r.normal(0, .38))), r.uniform(8, 60), r.normal(0, .35); dx, dy = math.cos(a), math.sin(a)
        s, c = (xx - x) * dx + (yy - y) * dy, (yy - y) * dx - (xx - x) * dy; m = np.exp(-(c / .7) ** 2) * (np.abs(s) < L / 2); k = k * (1 + m[..., None] * r.uniform(-.45, .40))
    ex, ey = np.minimum(xx, w - 1 - xx) / w * .814, np.minimum(yy, h - 1 - yy) / h * .240
    k = mix(k, C3(.12, .078, .036), np.exp(-(np.minimum(ex, ey) / .008) ** 2) * .7)
    px, py = np.abs((xx / w * .814 - .012) / .1580 % 1 - .5) * 2, np.minimum(np.abs(yy / h * .24 - .012), np.abs(yy / h * .24 - .228))
    sx = (xx / w * .814 - .012 + .079) % .158 - .079; screw = np.hypot(sx, py); k = mix(k, C3(.42, .28, .12), step(screw, .0052, .0040)); k = mix(k, C3(.05, .032, .015), step(np.abs(screw - .0052), .0012, .0004) + step(np.abs(sx * .8 + py * .6), .0009, .0003) * (screw < .004))
    put(sheet, E.SHINE_AT['kick'], k); put(sheet, E.SHINE_AT['brass'], metal('brass', 40))
    # Reeded glass: every rib squeezes the same slice of street behind it, turned round, so lights break into upright streaks
    _, _, w, h = E.SHINE_AT['glass']; W, H_ = E.GLASS_AT[1] - E.GLASS_AT[0], E.GLASS_AT[3] - E.GLASS_AT[2]; X, Z = np.meshgrid((np.arange(w) + .5) / w * W, (1 - (np.arange(h) + .5) / h) * H_); rib = .0155
    i = np.floor(X / rib); t = X / rib - i - .5; S = (i + .5) * rib - t * .075
    lamps = [(.085, .335, .034, .060, C3(1, .40, .085), 1.5), (.300, .270, .028, .045, C3(1, .36, .07), .85), (.215, .120, .10, .035, C3(1, .42, .15), .42), (.335, .095, .025, .03, C3(.95, .20, .07), .45), (.035, .150, .030, .05, C3(.22, .50, .60), .30)]
    street = np.ones((h, w, 3)) * C3(.012, .0058, .0022) * (1 + .9 * Z / H_)[..., None]
    for x, z, sx, sz, c, p in lamps: street += np.exp(-((S - x) / sx) ** 2 - ((Z - z) / sz) ** 2)[..., None] * c * p * .24 + np.exp(-((S - x) / (sx * 3)) ** 2 - ((Z - z) / (sz * 2.6)) ** 2)[..., None] * c * p * .026
    street *= (.55 + .45 * np.sqrt(np.clip(1 - (2 * t) ** 2, 0, 1)) + .16 * np.exp(-((t - .28) / .06) ** 2))[..., None] * (1 + .03 * noise(h, w, 3, r, .1))[..., None]
    edge = np.minimum(np.minimum(X, W - X), np.minimum(Z, H_ - Z)); street *= (.45 + .55 * step(edge, 0, .022))[..., None]; put(glow, E.SHINE_AT['glass'], street); put(sheet, E.SHINE_AT['glass'], np.ones((h, w, 3)) * C3(.020, .016, .012))
    _, _, w, h = E.SHINE_AT['globe']; v = (1 - (np.arange(h) + .5) / h)[:, None]; g = np.repeat(.62 + .38 * np.exp(-((v - .46) / .30) ** 2) - .25 * step(v, .84, 1), w, 1); put(glow, E.SHINE_AT['globe'], g[..., None] * C3(1, .70, .40)); put(sheet, E.SHINE_AT['globe'], np.ones((h, w, 3)) * .05)
    bleed(sheet, E.SHINE_AT.values()); bleed(glow, [E.SHINE_AT['glass'], E.SHINE_AT['globe']]); return sheet, glow

def paint():
    r = np.random.default_rng(21); os.makedirs(DATA, exist_ok=True); s = np.zeros((E.SKIN, E.SKIN, 3)) + .03
    put(s, E.SKIN_AT['door'], door_paint(r))
    for n in COATS:
        c = cloth_paint(n, r); put(s, E.SKIN_AT[n], c); x, y, w, h = E.SKIN_AT['plain_' + n]; put(s, E.SKIN_AT['plain_' + n], cloth_paint(n, r, True)[60:60 + h, 200:200 + w])
    put(s, E.SKIN_AT['mat'], mat_paint(r)); put(s, E.SKIN_AT['horn'], np.ones((60, 60, 3)) * C3(.030, .017, .010)); [put(s, E.SKIN_AT['lining_' + n], np.ones((60, 60, 3)) * c) for n, c in (('long', C3(.085, .040, .024)), ('short', C3(.040, .050, .066)))]; bleed(s, E.SKIN_AT.values()); save('skin', s); a, g = shine_paint(r); save('shine', a); save('glow', g)
    print('[paint]', {n: os.path.getsize(f'{DATA}/{n}.png') // 1024 for n in ('skin', 'shine', 'glow')}, 'KB as PNG')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; made = {'coats': 'long_full.npz', 'light': 'coats.bin', 'paint': 'skin.png'}[a[0]]
    if 'AH_ENTRANCE' not in os.environ and os.path.exists(f'{DATA}/{made}'): sys.exit(f'{DATA}/{made} exists and other worktrees read it: raise REV in modules/entrance.py')
    if a[0] == 'coats':
        for n in a[1:] or COATS: hang(n)
    elif a[0] == 'light': lighten()
    elif a[0] == 'paint': paint()

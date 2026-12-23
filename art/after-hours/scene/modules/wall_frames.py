"""The lounge's left plaster wall, filled up over ten years: frames, loose prints and record sleeves, and beside the television an overfull shelf of
records, tapes and old equipment, with a crate on the floor.

What hangs where, and every picture, comes from make_wall_pictures.py (AH_ASSETS/tex/wall: atlas.png, atlas_arm.png, atlas.json). AH_WALL=<folder> reads
another folder, for trials. Three materials: the atlas for everything small, the room's walnut for the shelf, and one glow for bulbs and the dial.

The three small lamps are baked only. Nothing here has a brand, a name or a number, apart from what is on Stoley's own pictures.

Everything is built in wall space: a along the wall to the right (plan y), b up, n out of the wall."""
import json
from ..kit import *
from ..materials import *

GROUP = 'wall'
PREVIEW = dict(angle=(68, 6))
A = os.environ.get('AH_WALL', C + 'tex/wall') + '/'
WALL = -3.2
DEPTH = dict(black=.022, oak=.026, walnut=.032, brass=.014, white=.023)       # how far each frame stands out
SHELF = dict(y0=2.28, y1=3.08, deep=.32, top=2.04, at=(.08, .44, .80, 1.10, 1.55, 1.80), board=.022)

def MATERIALS():
    # paper white is about 80 percent, and one factor dims the whole wall without touching the artwork
    m = mat('wall_things', col=A + 'atlas.png', roughtex=A + 'atlas_arm.png', color=(.80, .78, .74)); nt = m.node_tree
    if not m.get('ah_metal'): m['ah_metal'] = 1; nt.links.new(next(n for n in nt.nodes if n.type == 'SEPARATE_COLOR').outputs[2], nt.nodes['Principled BSDF'].inputs['Metallic'])
    return m, mat('wall_glow', color=(.2, .1, .04), rough=.5, emit=(1, .44, .12), emit_strength=2.4)

class Pile:
    """Loose polygons on the atlas, joined into one object."""
    def __init__(self, atlas): self.at = atlas; self.v, self.f, self.uv, self.m = [], [], [], []
    def st(self, name, u, v):
        r = self.at[name]; s0, t0, s1, t1 = r['uv']; u, v = min(max(u, .004), .996), min(max(v, .004), .996)
        return (s0 + v * (s1 - s0), t0 + (1 - u) * (t1 - t0)) if r['turned'] else (s0 + u * (s1 - s0), t0 + v * (t1 - t0))
    def face(self, pts, uvs, m=0): i = len(self.v); self.v += [tuple(p) for p in pts]; self.f.append(tuple(range(i, i + len(pts)))); self.uv += uvs; self.m.append(m)
    def grid(self, M, name, pos, nx, ny, back=None, thick=.0006):
        """Shared vertices, so a curl shades smoothly. pos(u, v) gives the place. With `back`, whatever stands out further than that gets a reverse side
        of plain paper: the site draws no face from behind."""
        i = len(self.v); k = [(x / nx, y / ny) for y in range(ny + 1) for x in range(nx + 1)]; self.v += [tuple(M @ Vector(pos(*q))) for q in k]
        for y in range(ny):
            for x in range(nx):
                q = [y * (nx + 1) + x, y * (nx + 1) + x + 1, (y + 1) * (nx + 1) + x + 1, (y + 1) * (nx + 1) + x]; turned = back and max(pos(*k[j])[2] for j in q) > back
                for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):            # cut the same way on both sides, or one side would come through the other
                    self.f.append(tuple(i + j for j in t)); self.uv += [self.st(name, *k[j]) for j in t]; self.m.append(0)
                    if turned: self.face([M @ (Vector(pos(*k[j])) - Vector((0, 0, thick))) for j in t[::-1]], [self.st('paper', .5, .5)] * 3)
    def block(self, M, size, name, front=None, part=(0, 0, 1, 1), bevel=0, skip='kb', m=0):
        """A box, middle at M's origin. `front` is the swatch of the side that faces the room, `part` the piece of it. Grain runs along the longer side.
        skip leaves out sides nobody sees: k back, b bottom, t top, l and r left and right."""
        w, h, d = (q / 2 for q in size); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=1, affect='EDGES', profile=.5)
        out = dict(k=(0, 0, -1), b=(0, -1, 0), t=(0, 1, 0), l=(-1, 0, 0), r=(1, 0, 0)); gone = [Vector(out[c]) for c in skip]
        for f in bm.faces:
            f.normal_update(); n = f.normal
            if any(n.dot(g) > .9 for g in gone): continue
            x = max(range(3), key=lambda i: abs(n[i])); i, j = [(1, 2), (0, 2), (0, 1)][x]; S = (w, h, d); on = front if front and x == 2 and n.z > 0 else name; uvs = []
            for v in f.verts:
                p, q = (v.co[i] / S[i] + 1) / 2, (v.co[j] / S[j] + 1) / 2
                if on != front and S[i] > S[j]: p, q = q, p
                if on == front: p, q = part[0] + p * (part[2] - part[0]), part[1] + q * (part[3] - part[1])
                elif name in ('spines', 'tapes'): p = part[0] + (part[2] - part[0]) * (.3 + .4 * p); q = .5 + .1 * q
                uvs.append(self.st(on, p, q))
            self.face([M @ v.co for v in f.verts], uvs, m)
        bm.free()
    def turn(self, M, prof, name, n=20, cap=None, m=0):
        """Revolve (radius, height) round the local n axis. With `cap`, faces that look out of the wall show that swatch flat."""
        R = max(r for r, _ in prof)
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            for i in range(n):
                a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; q = [(r0, a, z0), (r0, b, z0), (r1, b, z1), (r1, a, z1)]
                if r0 < 1e-6: q = [q[0], q[2], q[3]]
                elif r1 < 1e-6: q = q[:3]
                p = [Vector((r * math.cos(t), r * math.sin(t), z)) for r, t, z in q]; flat = cap and abs(z1 - z0) < abs(r1 - r0) * .7
                self.face([M @ c for c in p], [self.st(cap, c.x / R / 2 + .5, c.y / R / 2 + .5) for c in p] if flat else [self.st(name, .5, .15 + .7 * abs(2 * i / n - 1))] * len(p), m)
    def tube(self, pts, rad, name='rubber', n=5, smooth=3):
        """A cable or rod through wall-space points."""
        P = [Vector(p) for p in pts]
        for _ in range(smooth): P = [P[0]] + [q for a, b in zip(P, P[1:]) for q in (a.lerp(b, .25), a.lerp(b, .75))] + [P[-1]]
        keep = [P[0]]
        for p in P[1:]:
            if (p - keep[-1]).length > max(rad * 5, .034): keep.append(p)
        rows = []; s = self.st(name, .5, .5)
        for i, p in enumerate(keep):
            d = (keep[min(i + 1, len(keep) - 1)] - keep[max(i - 1, 0)]).normalized(); e = d.cross(Vector((.3, .2, .93))).normalized(); f = d.cross(e); rows.append([W @ (p + (e * math.cos(2 * math.pi * k / n) + f * math.sin(2 * math.pi * k / n)) * rad) for k in range(n)])
        for a, b in zip(rows, rows[1:]):
            for k in range(n): self.face([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], [s] * 4)
    def make(self, name, angle=38):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); [me.materials.append(m) for m in MATERIALS()]; l = me.uv_layers.new(name='UVMap').data
        for i, c in enumerate(self.uv): l[i].uv = c
        me.polygons.foreach_set('material_index', self.m); b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); b.to_mesh(me); b.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(angle)); return link(bpy.data.objects.new(name, me))

W = Matrix(((0, 0, 1, WALL), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))                          # wall space to the room
def at(a, b, n=0., tilt=0., turn=0., tip=0.):
    """A place in wall space. tilt: in the plane of the wall; turn: about the upright; tip: forwards. Degrees."""
    r = math.radians; return W @ Matrix.Translation((a, b, n)) @ Matrix.Rotation(r(turn), 4, 'Y') @ Matrix.Rotation(r(tip), 4, 'X') @ Matrix.Rotation(r(tilt), 4, 'Z')

# ------------------------------------------------------------------ the wall
def framed(g, M, name, p, face):
    """A picture behind glass, mitred: mat, then a moulding with its own section for each wood."""
    (w, h), m = p['size'], p['mat']; a, b, d = w / 2, h / 2, DEPTH[p['frame']]; z = d - .005; full = ((0, 0), (1, 0), (1, 1), (0, 1))
    g.face([M @ Vector((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [g.st(name, *c) for c in full])
    def rim(prof, sw):
        for (o0, n0), (o1, n1) in zip(prof, prof[1:]):
            for i in range(4):
                c = ((-1, -1), (1, -1), (1, 1), (-1, 1)); s, t = c[i], c[(i + 1) % 4]; q = lambda k, o, n: M @ Vector((k[0] * (a + o), k[1] * (b + o), n))
                g.face([q(s, o1, n1), q(t, o1, n1), q(t, o0, n0), q(s, o0, n0)], [g.st(sw, *c) for c in ((.9, 0), (.9, 1), (.1, 1), (.1, 0))])
    if m: rim([(0, z), (m - .0015, z), (m, z - .001)], 'mat')
    # few and wide faces: a strip narrower than a texel of the lightmap comes out blotched
    k, f = m, face; rim([(k, z), (k + .005, d), (k + f, d), (k + f, 0)] if p['frame'] in ('black', 'brass', 'white') else [(k, z), (k + f * .45, d), (k + f, d - .004), (k + f, 0)], p['frame'])

def loose(g, name, p, y, z, tilt, order, frames):
    """Paper: taped or pinned, a little curled, and standing off where it lies over a frame."""
    w, h = p['size']; M = at(y, z, 0, tilt); t = math.radians(tilt); card = name.startswith(('sleeve', 'cover')); base = .0022 + order * .0011 + (.003 if card else 0)
    corners = {c: (rng.uniform(.004, .016), rng.uniform(.05, .11)) for c in ((0, 0), (1, 0), (0, 1), (1, 1)) if rng.random() < (.15 if card else .55)}; ph = rng.uniform(0, 6)
    def out(u, v):
        a, b = (u - .5) * w, (v - .5) * h; Y, Z = y + a * math.cos(t) - b * math.sin(t), z + a * math.sin(t) + b * math.cos(t); n = base + .0006 * (1 + math.sin(u * 6 + ph) * math.sin(v * 5 + ph))
        for fy, fz, fw, fh, d in frames:                                    # held out by a frame under it, level until its mesh is well clear of the edge, then sloping back
            q = max(abs(Y - fy) - fw / 2, abs(Z - fz) - fh / 2) - .042
            if q < .12: n = max(n, (d + base) * min(1, 1 - max(q, 0) / .12))
        for (cu, cv), (top, reach) in corners.items():
            s = 1 - (abs(u - cu) * w + abs(v - cv) * h) / reach
            if s > 0: n += top * s * s
        return n
    nx, ny = max(4, round(w / .045)), max(4, round(h / .045)); g.grid(M, name, lambda u, v: ((u - .5) * w, (v - .5) * h, out(u, v)), nx, ny, .002 if card else .004, .004 if card else .0006)
    if card:                                                                # the open edge of a sleeve, so that it is not a sheet of nothing
        for u0, v0, u1, v1 in ((0, 0, 1, 0), (1, 0, 1, 1), (1, 1, 0, 1), (0, 1, 0, 0)):
            P = [((u0 + (u1 - u0) * k - .5) * w, (v0 + (v1 - v0) * k - .5) * h, out(u0 + (u1 - u0) * k, v0 + (v1 - v0) * k)) for k in [i / (nx if v0 == v1 else ny) for i in range((nx if v0 == v1 else ny) + 1)]]
            for p0, p1 in zip(P, P[1:]): g.face([M @ Vector((p0[0], p0[1], p0[2] - .004)), M @ Vector((p1[0], p1[1], p1[2] - .004)), M @ Vector(p1), M @ Vector(p0)], [g.st('paper', .5, .5)] * 4)
    if card or rng.random() < .3:
        for cu, cv in ((.08, .95), (.92, .95)) + (((.5, .05),) if card else ()): pin(g, M @ Matrix.Translation(((cu - .5) * w, (cv - .5) * h, out(cu, cv))))
    else:
        for cu, cv in rng.choice((((0, 1), (1, 1)), ((.5, 1), (.12, 0)), ((0, 1), (1, 1), (0, 0), (1, 0)), ((.5, 1),))):
            a = 0 if cu in (.5, .12) else (-45 if (cu > .5) == (cv > .5) else 45); T = M @ Matrix.Translation(((cu - .5) * w * .96, (cv - .5) * h * .985, 0)) @ Matrix.Rotation(math.radians(a + 90 * (cu in (.5, .12)) + rng.uniform(-14, 14)), 4, 'Z'); L = rng.uniform(.045, .075); I = M.inverted() @ T
            def strip(u, v, I=I, L=L):
                q = I @ Vector(((v - .5) * L, -(u - .5) * .019, 0)); U, V = q.x / w + .5, q.y / h + .5; return (v - .5) * L, -(u - .5) * .019, (out(U, V) + .0009) if 0 <= U <= 1 and 0 <= V <= 1 else max(.0012, out(min(max(U, 0), 1), min(max(V, 0), 1)) * .55)
            g.grid(T, 'tape', strip, 1, 4)
def pin(g, M): g.turn(M, [(.0050, .0004), (.0046, .0030), (.0028, .0052), (0, .0060)], 'pin', 8)

def pictures(g, D):
    P, H = D['pictures'], D['hang']; frames = []; k = 0
    for name, (y, z, tilt) in H.items():
        if name == 'clock':
            M = at(y, z, 0, tilt); g.turn(M, [(.140, 0), (.140, .030), (.134, .036), (.127, .036), (.125, .027)], 'dark', 30); g.turn(M, [(.125, .027), (0, .0271)], 'dark', 30, cap='clock'); frames.append((y, z, .27, .27, .036)); continue
        p = P[name]; w, h = p['size']
        if p['frame']: f = D['moulding'][p['frame']]; framed(g, at(y, z, .001, tilt), name, p, f); e = 2 * (p['mat'] + f); frames.append((y, z, w + e, h + e, DEPTH[p['frame']]))
        else: loose(g, name, p, y, z, tilt, k, frames); k += 1
    # what is left of things that hung here before: torn tape, forgotten pins, holes
    for y, z, a in ((5.52, 1.92, 40), (5.90, 2.20, -50), (5.60, .98, 10), (5.93, 1.22, 80), (4.25, .62, -35), (4.45, .58, 48), (3.90, 2.60, 5), (5.62, 2.52, -20)): L = rng.uniform(.02, .045); g.grid(at(y, z, 0, a), 'tape', lambda u, v, L=L: ((v - .5) * L, -(u - .5) * .018, .0012 + .003 * v * v), 1, 2)
    for y, z in ((5.55, 2.21), (5.66, 1.29), (5.95, 1.74), (4.60, .66), (4.34, .70)): pin(g, at(y, z))
    for y, z in ((5.68, 2.13), (5.93, 2.44), (5.50, .92), (5.84, 1.28), (4.12, .58), (3.72, .56), (5.97, .95), (5.62, 1.52)): g.turn(at(y, z), [(.0035, .0008), (0, .0009)], 'dark', 6)

def picture_lamp(g, i, y, watt):
    """A small hood on a thin arm, over the frames. Its light is baked."""
    q = Vector((y, 2.52, .44)); g.turn(at(y, 2.62), [(.034, 0), (.034, .010), (.030, .014), (0, .015)], 'brass', 20); g.tube([(y, 2.62, .012), (y, 2.665, .14), (y, 2.65, .33), (y, 2.565, .432)], .0055, 'brass', 8)
    aim = (Vector((y, 1.32, 0)) - q).normalized(); M = W @ Matrix.Translation(q) @ (-aim).to_track_quat('Z', 'Y').to_matrix().to_4x4(); g.turn(M, [(.078, -.020), (.030, .050), (.020, .062), (0, .064)], 'steel', 24); g.turn(M, [(0, .040), (.028, .046), (.076, -.019)], 'brass', 24); g.turn(M, [(0, -.010), (.014, -.006), (.020, .004)], 'white', 10, m=1); g.turn(M, [(.020, .004), (0, .02)], 'white', 10, m=1)
    light(f'L_wall_{i}', 'SPOT', W @ (q + aim * .024), watt, .03, WARM, W @ Vector((y, 1.32, 0)), 124, .8)

# ------------------------------------------------------------------ the shelf
STRAIGHT = (0, 0, 0, 0, .6, -.7)                     # most stand straight. An angle of its own for each would double the size of the normals
def records(g, z, a, end, lean_from=None, h=.315):
    """Upright from a, then from lean_from tipping back against the rest."""
    i = 0
    while a < (lean_from or end):
        w = rng.choice((.0036, .0042, .005, .007, .011)); c = rng.randrange(64); d = .315; back = rng.choice((0, .002, .004, .008, .012, .03 if rng.random() < .2 else .003)); n = SHELF['deep'] - d / 2 - back; g.block(at(a + w / 2, z + h / 2, n + .006, rng.choice(STRAIGHT)), (w * .93, h * rng.uniform(.985, 1), d), 'spines', 'spines', (c / 64, 0, (c + 1) / 64, 1), skip='kb' if i == 0 or back < .003 else 'kblr'); a += w; i += 1
    if lean_from:
        th = rng.uniform(9, 13); a += h * math.sin(math.radians(th)) + .002
        while a < end: w = rng.choice((.0042, .005, .007)); c = rng.randrange(64); M = at(a, z, 0, th + rng.choice(STRAIGHT)); M = M @ Matrix.Translation((w / 2, h / 2, SHELF['deep'] - .16 + rng.uniform(-.012, .012))); g.block(M, (w * .93, h, .315), 'spines', 'spines', (c / 64, 0, (c + 1) / 64, 1), skip='k'); a += w / math.cos(math.radians(th)) + .0006
def tapes(g, z, a, end, gaps=.06):
    fresh = True
    while a < end:
        if rng.random() < gaps: a += rng.uniform(.012, .05); fresh = True; continue
        c = rng.randrange(32); g.block(at(a + .0087, z + .0545, SHELF['deep'] - .055 - rng.choice((0, .003, .008)), rng.choice(STRAIGHT)), (.0168, .109, .070), 'tapes', 'tapes', (c / 32, 0, (c + 1) / 32, 1), skip='kb' if fresh else 'kbl'); a += .0175; fresh = False
def tape_stack(g, a, z, n, d, k):
    """Cassettes lying flat, spines to the room."""
    for i in range(k): c = rng.randrange(32); M = at(a + rng.uniform(-.004, .004), z + .0087 + i * .0175, n, 0, rng.uniform(-9, 9)) @ Matrix.Rotation(math.pi / 2, 4, 'Z'); g.block(M, (.0168, .109, .070), 'tapes', 'tapes', (c / 32, 0, (c + 1) / 32, 1), skip='k')
def flat_records(g, a, z, n, k, top='sleeve0', spread=6):
    for i in range(k): c = rng.randrange(64); w = rng.choice((.0042, .005, .007)); g.block(at(a + rng.uniform(-.012, .012), z + w / 2, n + rng.uniform(-.010, .010), 0, rng.uniform(-spread, spread)), (.315, w * .92, .315), 'spines', 'spines', (c / 64, .2, (c + 1) / 64, .8), skip='k'); z += w
    M = at(a, z + .0005, n, 0, 4, -90); g.face([M @ Vector((x * .157, y * .157, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [g.st(top, *q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))]); return z
def knob(g, a, b, n, r, d=.014, sw='silver'): g.turn(at(a, b, n), [(r * 1.08, 0), (r, .002), (r * .94, d), (0, d + .0006)], sw, 14)
def speaker(g, M, w, h, d):
    g.block(M, (w, h, d), 'walnut', 'dark', bevel=.003, skip='k'); F = M @ Matrix.Translation((0, 0, d / 2))
    for y, r in ((-h * .16, w * .39), (h * .28, w * .16)): D_ = F @ Matrix.Translation((0, y, 0)); g.turn(D_, [(r * 1.12, .0002), (r * 1.10, .004), (r, .004)], 'steel', 22); g.turn(D_, [(r, .004), (r * .92, .008), (r * .84, .003), (0, .0032)], 'cone', 22, cap='cone')

def receiver(g, a, z):
    n = SHELF['deep'] - .016; g.block(at(a, z + .087, n - .145), (.46, .150, .29), 'walnut', 'walnut', bevel=.003); g.block(at(a, z + .087, n + .004), (.440, .134, .010), 'silver', 'receiver', bevel=.0015)
    f = n + .010; g.block(at(a - .05, z + .122, f), (.225, .0022, .001), 'white', skip='kbtlr', m=1); g.block(at(a - .022, z + .118, f), (.0016, .030, .0016), 'pin', skip='k')
    knob(g, a + .155, z + .108, f, .026, .022); [knob(g, a - .195 + i * .046, z + .044, f, r) for i, r in enumerate((.013, .011, .011, .013, .009))]; [g.block(at(a + .062 + i * .021, z + .044, f + .006), (.0045, .014, .012), 'silver') for i in range(5)]
    for x in (-.19, .19): g.turn(at(a + x, z, n - .04, 0, 0, -90), [(.014, 0), (.014, .013)], 'rubber', 10)
def reel_deck(g, a, z):
    n = SHELF['deep'] - .03; g.block(at(a, z + .206, n - .085), (.42, .41, .17), 'walnut', 'deck', bevel=.003); f = n + .001
    for s, k in ((-1, .083), (1, .066)):
        c = (a + s * .096, z + .290, f); g.turn(at(*c), [(k * .72, .003), (k * .72, .008), (0, .0081)], 'rubber', 20); g.turn(at(*c, rng.uniform(0, 90)), [(.089, .009), (.089, .0105), (0, .0106)], 'silver', 24, cap='reel'); g.turn(at(*c), [(.013, .0106), (.011, .021), (0, .022)], 'silver', 12)
    g.block(at(a, z + .150, f + .012), (.115, .040, .024), 'silver', bevel=.004); [g.turn(at(a + x, z + .172, f), [(.007, 0), (.007, .016), (0, .0165)], 'silver', 12) for x in (-.112, .112)]
    g.tube([(a - .096 - .055, z + .240, f + .009), (a - .118, z + .172, f + .010), (a - .05, z + .166, f + .020)], .0012, 'dark', 4, 1); g.tube([(a + .096 + .045, z + .245, f + .009), (a + .118, z + .172, f + .010), (a + .05, z + .166, f + .020)], .0012, 'dark', 4, 1)
    [knob(g, a + .03 + i * .042, z + .070, f, .013) for i in range(4)]; [g.block(at(a - .165 + i * .033, z + .030, f + .008), (.026, .017, .016), 'dark' if i % 3 else 'pin', bevel=.002) for i in range(5)]
def headphones(g, a, b, n):
    pts = [(a + .072 * math.sin(t), b + .055 * math.cos(t) - .02, n + .004) for t in [math.radians(k) for k in range(-100, 101, 20)]]; g.tube(pts, .006, 'dark', 7, 1)
    for s in (-1, 1): M = at(a + s * .074, b - .062, n + .004, 6 * s, 90 * s); g.turn(M, [(.034, -.016), (.040, -.008), (.040, .006), (.030, .016), (0, .018)], 'dark', 18); g.turn(M, [(0, -.017), (.034, -.016)], 'rubber', 18)
    g.tube([(a - .074, b - .10, n), (a - .05, b - .24, n + .012), (a + .03, b - .20, n + .015), (a + .01, b - .36, n + .008), (a - .06, b - .30, n + .004)], .0022)

def shelf(g):
    S = SHELF; y0, y1, D_, t = S['y0'], S['y1'], S['deep'], S['board']; mid = (y0 + y1) / 2; o = lambda: (.5 + rng.uniform(-.25, .25), .5 + rng.uniform(-.01, .01)); x = WALL + D_ / 2 + .004
    for i, y in enumerate((y0, y1)): box(f'wall_shelf_side_{i}', (D_, .024, S['top']), (x, y, S['top'] / 2), WALNUT_D, .002, 1, scale=2.12, grain='z', offs=o())           # texture places stay between 0 and 1, or the whole mesh compresses worse
    for i, z in enumerate((*S['at'], S['top'])): box(f'wall_shelf_{i}', (D_ - .002, y1 - y0 - .02, t), (x, mid, z), WALNUT_D, .002, 1, scale=2.12, grain='y', offs=o(), rot=(math.radians((.25, -.2, .1, -.3, .2, -.15, 0)[i]), 0, 0))      # none of them quite level any more
    box('wall_shelf_foot', (.02, y1 - y0 - .02, .06), (x + D_ / 2 - .03, mid, .035), WALNUT_D, 0, scale=2.12, grain='y', offs=o()); up = lambda i: S['at'][i] + t / 2 + .001; a, e = y0 + .015, y1 - .015
    records(g, up(0), a, e, 2.90); records(g, up(1), a, e - .10, 2.74); flat_records(g, e - .16, .0 + up(1), D_ - .16, 0)
    # equipment
    receiver(g, y0 + .255, up(2)); tape_stack(g, y0 + .10, up(2) + .163, D_ - .07, 0, 4); tape_stack(g, y0 + .24, up(2) + .163, D_ - .08, 0, 2); [tape_stack(g, y0 + .56 + i * .115, up(2), D_ - .05 - .012 * i, 0, k) for i, k in enumerate((11, 8))]
    reel_deck(g, y0 + .230, up(3)); speaker(g, at(y1 - .145, up(3) + .165, D_ - .125, 0, -5), .205, .33, .22); [g.block(at(y0 + .468 + i * .024, up(3) + .094, D_ - .11 - .01 * i, -3 - i), (.021, .188, .188), 'carton', 'paper' if i else 'carton', skip='kb') for i in range(3)]
    tapes(g, up(4), a, e - .16); tapes(g, up(4) + .1095, a, 2.72, .16); tape_stack(g, e - .06, up(4), D_ - .06, 0, 9); g.turn(at(e - .13, up(4), D_ - .05, 0, 0, -90), [(.030, 0), (.034, .06), (.034, .085), (.031, .086), (.031, .02), (0, .02)], 'white', 18); [g.tube([(e - .13 + s * .012, up(4) + .025, D_ - .05), (e - .13 + s * .028, up(4) + .15 + .01 * i, D_ - .055 + .01 * i)], .0033, k, 6, 0) for i, (s, k) in enumerate(((-1, 'pin'), (.3, 'brass'), (1, 'dark')))]
    g.block(at(y0 + .17, up(5) + .092, D_ - .15, 0, 4), (.27, .184, .27), 'carton', 'carton', bevel=.002); a2 = y0 + .325
    while a2 < y0 + .55: w = rng.uniform(.010, .028); c = rng.randrange(64); hh = rng.uniform(.15, .195); g.block(at(a2 + w / 2, up(5) + hh / 2, D_ - .10 - rng.uniform(0, .02), rng.uniform(-1, 1)), (w * .95, hh, .15), 'spines', 'spines', (c / 64, 0, (c + 1) / 64, 1)); a2 += w
    for k in range(4): r = .060 - .004 * k; g.tube([(e - .11 + r * math.cos(q), up(5) + .006 + .008 * k + .003 * math.sin(3 * q + k), D_ - .10 + r * math.sin(q)) for q in [i * math.pi / 6 + k for i in range(13)]], .0038, 'rubber', 6, 1)
    # the roof
    z = flat_records(g, y0 + .20, S['top'] + t / 2 + .001, .165, 17, 'sleeve2', 7); g.block(at(y0 + .21, z + .036, .16, 0, 24), (.21, .070, .15), 'carton', 'carton', bevel=.002); speaker(g, at(y1 - .20, S['top'] + t / 2 + .104, .16, 90, 8), .205, .33, .21)
    for i, (q, r, sw) in enumerate(((.05, .024, 'paper'), (.10, .030, 'white'), (.075, .020, 'paper'))): h = S['top'] + .222 + r + (.052 if i == 2 else 0); M = at(y1 - .47 + .02 * i, h, q, 0, 90 + (3, -4, 7)[i]); g.turn(M, [(r * .9, 0), (r, 0), (r, .62 - .05 * i), (r * .9, .62 - .05 * i), (r * .9, .02)], sw, 14)
    g.tube([(y1 - .06, S['top'] + .13, .26), (y1 - .03, S['top'] + .03, D_ + .012), (y1 - .05, 1.72, D_ + .016), (y1 - .02, 1.40, D_ + .012), (y1 + .018, 1.12, D_ - .02), (y1 + .020, .55, D_ - .05), (y1 + .03, .03, D_ - .04), (y1 + .12, .006, D_ + .03)], .0030)
    g.tube([(y0 + .43, up(3) + .06, D_ - .05), (y0 + .455, up(3) + .012, D_ + .008), (y0 + .47, up(3) - .06, D_ + .014), (y0 + .45, up(2) + .10, D_ + .004), (y0 + .49, up(2) + .02, D_ - .06)], .0028)
    headphones(g, y1 + .002, 1.52, D_ + .022); g.tube([(y1, 1.555, D_), (y1, 1.555, D_ + .03), (y1, 1.565, D_ + .036)], .003, 'brass', 6, 0)
    # a clamp lamp on the roof's edge. Its light is baked
    q = Vector((mid + .06, 2.30, .60)); g.block(at(mid + .22, S['top'], D_ + .006), (.030, .055, .040), 'steel', bevel=.004, skip=''); g.tube([(mid + .22, S['top'] + .02, D_ + .012), (mid + .20, 2.24, D_ + .03), (mid + .13, 2.36, D_ + .16), (q.x, q.y + .055, q.z - .01)], .0045, 'steel', 7)
    aim = (Vector((mid - .02, 1.05, D_ - .02)) - q).normalized(); M = W @ Matrix.Translation(q) @ (-aim).to_track_quat('Z', 'Y').to_matrix().to_4x4(); g.turn(M, [(.066, -.028), (.056, .012), (.026, .050), (0, .054)], 'pin', 24); g.turn(M, [(0, .030), (.026, .034), (.064, -.027)], 'white', 24); g.turn(M, [(0, -.012), (.015, -.008), (.022, .004)], 'white', 10, m=1)
    light('L_shelf', 'SPOT', W @ (q + aim * .026), 36, .025, WARM, W @ Vector((mid - .02, 1.05, D_ - .02)), 158, .6)

def crate(g):
    """Slats, and records facing the room, more than fit. Beside it a pile on the floor and two sleeves against the wall."""
    a, w, d, h, tn = 3.345, .365, .37, .27, -5; C_ = at(a, 0, .215, 0, tn)
    for x in (-1, 1):
        for z in (-1, 1): g.block(C_ @ Matrix.Translation((x * (w / 2 - .016), h / 2, z * (d / 2 - .016))), (.030, h, .030), 'pine', skip='b')
        for i in range(3): g.block(C_ @ Matrix.Translation((0, .046 + i * .089, x * (d / 2 + .004))), (w + .01, .070, .009), 'pine', bevel=.0012, skip=''); g.block(C_ @ Matrix.Translation((x * (w / 2 + .003), .046 + i * .089, 0)), (.009, .070, d), 'pine', bevel=.0012, skip='')
    z = -d / 2 + .035
    for i in range(30):
        t_ = rng.choice((.0042, .005, .007)); c = rng.randrange(64); tip = -8 + i * .55; hop = rng.choice((0, 0, .004, .012, .03 if i % 7 == 3 else 0)); M = C_ @ Matrix.Translation((rng.uniform(-.007, .007), .012 + hop, z)) @ Matrix.Rotation(math.radians(tip), 4, 'X') @ Matrix.Translation((0, .1575, 0))
        g.block(M, (.315, .315, t_ * .9), 'spines', f'sleeve{(1, 3, 0, 2)[i % 4]}', skip='b'); z += t_ + .0045
    top = flat_records(g, 3.80, .001, .19, 22, 'sleeve3', 8); tape_stack(g, 3.74, top, .22, 0, 3)
    for k, (y, th, s) in enumerate(((3.98, 13, 'sleeve0'), (4.10, 17, 'sleeve2'))): M = at(y, 0, .012 + .315 * math.sin(math.radians(th)) + .008 * k, 0, 0, -th) @ Matrix.Translation((0, .158, 0)); g.block(M, (.315, .315, .004), 'paper', s, skip='kb')

def build():
    with open(A + 'atlas.json') as f: D = json.load(f)
    for name, make in (('wall_pictures', lambda g: (pictures(g, D), picture_lamp(g, 0, 3.98, 85), picture_lamp(g, 1, 5.12, 70))), ('wall_gear', shelf), ('wall_crate', crate)):
        g = Pile(D['pictures'])
        with stream(name): make(g); g.make(name)

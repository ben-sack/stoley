"""The bar of floor plan A: the part that belongs to the first view. Counter, back bar and wall shelf, three stools, two pendants, and the shelf of
bottles over the posters, which is all the arrival camera sees of it. barware.py adds what stands on it and in it, and loads afterwards.

Why the split runs here: somebody who walks straight to the opening can see the counter before the later zones are in. So everything large is
here and nothing large can pop up.

Places come from docs/after-hours/plans/layout.json, option "a". Nothing stands out of the plan's boxes: counter y 7.10 to 7.65, back bar from
y 8.57, so 0.9 m stay free to walk between them. The front of the counter is set back under its top, which leaves room for knees and the foot rail.
CARDS is a clear spot on the counter for the booking cards: keep it empty.

Four materials in all: walnut (tops), bar_walnut (joinery), bar_props (an atlas for everything else) and, in barware.py, bar_clear (glass).
Textures: art/after-hours/make_bar_textures.py. Bottles: art/after-hours/bar_bottles.py."""
import json
from ..kit import *
from ..materials import *
from .pool import Geo
from bar_bottles import SHAPES, FINISH, LABELS

GROUP = 'bar'
PREVIEW = dict(hide=('far_shelf', 'pendant_bar'), angle=(24, 14))

X0, X1 = -3.20, -.70                                   # left wall, free end
FRONT, BACK, TOP = 7.10, 7.65, 1.07                    # counter: edges and height of its top
FACE, END = 7.285, -.76                                # its panelled front and end, set back under the top
BB, WALL, BB_TOP = 8.57, 8.90, .95                     # back bar: edge of its top, brick wall, height
SHELF, SHELF_D = 1.6375, .22                           # upper face and depth of both wall shelves
STOOLS = [(-2.75, 6.80), (-2.00, 6.80), (-1.25, 6.80)]
CARDS = (-1.24, 7.22, -.90, 7.48)                      # x0, y0, x1, y1 on the counter
SLAB = .05

CELL = json.load(open(C + 'tex/bar_props/atlas.json'))
def materials():
    global WOOD, PROPS
    WOOD = mat('bar_walnut', 'walnut_veneer', (.25, .155, .095), nor=.6)
    if 'bar_props' in MATS: PROPS = MATS['bar_props']; return
    PROPS = mat('bar_props', 'bar_props', nor=0, emit=(1, 1, 1), emit_tex=C + 'gen/bar/glow.png', emit_strength=14)
    nt = PROPS.node_tree; nt.links.new(next(n for n in nt.nodes if n.type == 'SEPARATE_COLOR').outputs[2], nt.nodes['Principled BSDF'].inputs['Metallic'])

# ------------------------------------------------------------------ building blocks
def cell(name, u=.5, v=.5):
    """A point in an atlas cell, v upwards."""
    x0, y0, x1, y1 = CELL[name]; return x0 + (x1 - x0) * u, 1 - (y1 + (y0 - y1) * v)
def at(x=0, y=0, z=0, rz=0, rx=0, ry=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
def revolve(g, prof, m, tex, segs=16, section=(2, 1), slot=0, label=None):
    """Turn (radius, z) round the Z axis of m. The profile runs up the outside, so that every face looks away from the solid. tex is a cell name, or
    (cell, z of its foot, z of its top). label is (z0, z1, share of the way round, cell): those faces show the label instead, on the -Y side."""
    name, lo, hi = tex if isinstance(tex, tuple) else (tex, None, None); n, sq = section; R = max(r for r, _ in prof); zs = [f(z for _, z in prof) for f in (min, max)]; rot = m.to_3x3()
    def ring(r, z):
        out = []
        for i in range(segs):
            a = 2 * math.pi * (i + .5) / segs; c, s = math.cos(a), math.sin(a); k, q = 1, 1
            if n != 2 and r > .001: t = min(max((r / R - .45) / .35, 0), 1); k = 1 + t * ((abs(c) ** n + abs(s) ** n) ** (-1 / n) - 1); q = 1 + t * (sq - 1)
            out.append(m @ Vector((r * k * c, r * k * s * q, z)))
        return out
    rows = [ring(r, z) for r, z in prof]; mid = segs * .75 - .5
    for (r0, z0), (r1, z1), a, b in zip(prof, prof[1:], rows, rows[1:]):
        d = math.hypot(r1 - r0, z1 - z0)
        if d < 1e-7: continue
        nr, nz = (z1 - z0) / d, (r0 - r1) / d
        for i in range(segs):
            j = (i + 1) % segs; an = 2 * math.pi * (i + 1) / segs; want = rot @ Vector((nr * math.cos(an), nr * math.sin(an), nz)); u0, u1 = i / segs, (i + 1) / segs
            if label and z0 >= label[0] - 1e-6 and z1 <= label[1] + 1e-6 and abs(i + .5 - mid - .5) < label[2] * segs / 2:
                w = max(2, 2 * int(label[2] * segs / 2 + .499)); s0 = (i - (mid + .5 - w / 2)) / w; L = lambda u, z: cell(label[3], u, (z - label[0]) / (label[1] - label[0]))
                uv = [L(s0, z0), L(s0 + 1 / w, z0), L(s0 + 1 / w, z1), L(s0, z1)]
            else:
                f = (lambda u, z, r: cell(name, u, (z - lo) / (hi - lo))) if lo is not None else (lambda u, z, r: cell(name, u, .15 + .7 * (z - zs[0]) / ((zs[1] - zs[0]) or 1)))
                uv = [f(u0, z0, r0), f(u1, z0, r0), f(u1, z1, r1), f(u0, z1, r1)]
            g.face([a[i], a[j], b[j], b[i]], uv, lambda c, w=want: w, slot)
def block(g, size, m, tex, bevel=0, slot=0, full=False, skip=()):
    """A box about the origin of m, its edges cut at 45 degrees if bevel is given. Every side shows the middle of the cell, or all of it with full.
    skip names the sides nobody can see: -x, +x, -y, +y, -z, +z."""
    h = [s / 2 for s in size]; rot = m.to_3x3(); uv = lambda u, v: cell(tex, u, v) if full else cell(tex, .2 + .6 * u, .2 + .6 * v)
    def pt(i, s, a, b):
        o = [k for k in range(3) if k != i]; p = [0, 0, 0]; p[i] = s * h[i]; p[o[0]] = a * (h[o[0]] - bevel); p[o[1]] = b * (h[o[1]] - bevel); return m @ Vector(p)
    for i in range(3):
        for s in (-1, 1):
            if '-+'[s > 0] + 'xyz'[i] in skip: continue
            nrm = Vector([s * (k == i) for k in range(3)]); g.face([pt(i, s, *c) for c in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uv(*c) for c in ((0, 0), (1, 0), (1, 1), (0, 1))], lambda c, w=rot @ nrm: w, slot)
    if not bevel: return
    for i in range(3):
        j, k = [q for q in range(3) if q != i]                                # edges along axis i, between sides j and k
        for sj in (-1, 1):
            for sk in (-1, 1):
                def e(side, t):
                    o = [q for q in range(3) if q != side]; s = {j: sj, k: sk}; return pt(side, s[side], *[t if q == i else s[q] for q in o])
                w = Vector([0 if q == i else (sj if q == j else sk) for q in range(3)]); g.face([e(j, -1), e(j, 1), e(k, 1), e(k, -1)], [uv(0, 0), uv(1, 0), uv(1, .1), uv(0, .1)], lambda c, w=rot @ w: w, slot)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): g.face([pt(0, sx, sy, sz), pt(1, sy, sx, sz), pt(2, sz, sx, sy)], [uv(.5, .5)] * 3, lambda c, w=rot @ Vector((sx, sy, sz)): w, slot)
def pipe(g, pts, r, tex, segs=8, slot=0, closed=False):
    """A round bar through the given points."""
    P = [Vector(p) for p in pts]; n = len(P); rows = []; up = None
    for i, p in enumerate(P):
        d = ((P[(i + 1) % n] if closed or i < n - 1 else p) - (P[i - 1] if closed or i else p)).normalized()
        if up is None: up = d.orthogonal().normalized()
        up = (up - d * up.dot(d)).normalized(); q = d.cross(up); rows.append([p + (up * math.cos(2 * math.pi * k / segs) + q * math.sin(2 * math.pi * k / segs)) * r for k in range(segs)])
    for i in range(n if closed else n - 1):
        a, b = rows[i], rows[(i + 1) % n]; c0 = (P[i] + P[(i + 1) % n]) / 2
        for k in range(segs): l = (k + 1) % segs; g.face([a[k], a[l], b[l], b[k]], [cell(tex, k / segs, .2), cell(tex, (k + 1) / segs, .2), cell(tex, (k + 1) / segs, .8), cell(tex, k / segs, .8)], lambda c, o=c0: c - o, slot)
    if not closed:
        for row, s in ((rows[0], P[0] - P[1]), (rows[-1], P[-1] - P[-2])): g.face(row, [cell(tex)] * segs, lambda c, w=s: w, slot)

# ------------------------------------------------------------------ joinery
TILE = 1.8                                             # the walnut scan is 1.8 m wide
def wood_uv(grain_z=True):
    a, b = rng.random(), rng.random(); return (lambda x, z: (x / TILE + a, z / TILE + b)) if grain_z else (lambda x, z: (z / TILE + a, x / TILE + b))
def board(g, m, x0, x1, z0, z1, y=0, grain_z=True, out=-1):
    """A flat piece in the XZ plane of m, seen from -Y."""
    uv = wood_uv(grain_z); w = m.to_3x3() @ Vector((0, out, 0)); g.face([m @ Vector((x, y, z)) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], [uv(x, z) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))], lambda c: w)
FIELD = ((0, 0), (.003, -.005), (.010, -.006), (.015, 0), (.020, .010), (.024, .012), (.050, .012), (.074, .002))   # how far in from the opening, how deep: bead, groove, raised field
def panel(g, m, x0, x1, z0, z1, field=FIELD):
    uv = wood_uv(); rot = m.to_3x3(); k = min(1, (x1 - x0) / .2, (z1 - z0) / .2)
    ring = lambda d, y: [Vector((x, y, z)) for x, z in ((x0 + d * k, z0 + d * k), (x1 - d * k, z0 + d * k), (x1 - d * k, z1 - d * k), (x0 + d * k, z1 - d * k))]
    side = [Vector(v) for v in ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))]
    for (d0, y0), (d1, y1) in zip(field, field[1:]):
        a, b = ring(d0, y0), ring(d1, y1)
        for i in range(4):
            j = (i + 1) % 4; w = rot @ (Vector((0, -1, 0)) * (d1 - d0) + side[i] * (y0 - y1) * -1); q = [a[i], a[j], b[j], b[i]]; g.face([m @ p for p in q], [uv(p.x, p.z) for p in q], lambda c, w=w: w)
    q = ring(*field[-1]); g.face([m @ p for p in q], [uv(p.x, p.z) for p in q], lambda c: rot @ Vector((0, -1, 0)))
def panelled(g, m, w, z0, z1, bays, stile=.085, foot=.12, head=.11, field=FIELD):
    """Frame and panels, w wide from the origin of m to its +X, seen from -Y. Returns the middles of the stiles."""
    pitch = (w - stile) / bays; edges = [i * pitch for i in range(bays + 1)]
    for e in edges: board(g, m, e, e + stile, z0, z1)
    for i in range(bays):
        a, b = edges[i] + stile, edges[i + 1]; board(g, m, a, b, z0, z0 + foot, grain_z=False); board(g, m, a, b, z1 - head, z1, grain_z=False); panel(g, m, a, b, z0 + foot, z1 - head, field)
    return [e + stile / 2 for e in edges]
def plank(name, x0, x1, y0, y1, z0, z1, m=None, bevel=0, seg=1, grain='x', skip=()):
    """A solid piece of wood by its corners. skip works as in block()."""
    o = box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), m or WOOD, bevel, seg, grain=grain)
    if skip:
        dirs = [Vector([(1 if s[0] == '+' else -1) * (a == s[1]) for a in 'xyz']) for s in skip]; bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(f.normal.dot(d) > .9 for d in dirs)], context='FACES'); bm.to_mesh(o.data); bm.free()
    return o

# ------------------------------------------------------------------ bottles
def bottle(g, x, y, z, finish, label, yaw=0, segs=16):
    shape, *_ = FINISH[finish]; prof, l0, l1, share, section = SHAPES[shape]
    revolve(g, prof[1:], at(x, y, z, yaw), ('glass_' + finish, 0, prof[-1][1]), segs, section, label=(l0, l1, share, f'label_{label}') if share else None)
def width(finish): return max(r for r, _ in SHAPES[FINISH[finish][0]][0])
def row(g, x0, x1, y, z, kinds, segs, depth=.012, first=0):
    """Bottles side by side between x0 and x1, with uneven gaps, each turned a little."""
    gap = (x1 - x0 - 2 * sum(map(width, kinds))) / max(len(kinds) - 1, 1); x = x0
    for i, k in enumerate(kinds):
        x += width(k); bottle(g, x + (rng.uniform(-.3, .3) * gap if 0 < i < len(kinds) - 1 else 0), y + rng.uniform(-depth, depth), z, k, (first + i * 5) % LABELS, rng.uniform(-.35, .35), segs); x += width(k) + gap

# ------------------------------------------------------------------ the pieces
def counter():
    g = Geo(); w = END - X0; stiles = panelled(g, at(X0, FACE), w, .09, TOP - SLAB, 5)
    panelled(g, at(END, FACE, 0, math.pi / 2), BACK - .02 - FACE, .09, TOP - SLAB, 1, .07)
    # brackets carry the overhang. A quarter curve, 4 cm thick
    for s in stiles:
        x = X0 + s; n = 6; top, reach, drop, t = TOP - SLAB, FACE - FRONT - .035, .20, .02; uv = wood_uv()
        arc = [(FACE - reach + (reach - .016) * math.sin(a), top - .022 - (drop - .022) * (1 - math.cos(a))) for a in (math.pi / 2 * i / n for i in range(n + 1))]
        for sx in (-1, 1): g.face([(x + sx * t, y, z) for y, z in [(FACE, top), (FACE - reach, top), *arc, (FACE, top - drop)]], [uv(y, z) for y, z in [(FACE, top), (FACE - reach, top), *arc, (FACE, top - drop)]], lambda c, sx=sx: (sx, 0, 0))
        edge = [(FACE - reach, top), *arc, (FACE, top - drop)]
        for (y0, z0), (y1, z1) in zip(edge, edge[1:]): g.face([(x - t, y0, z0), (x + t, y0, z0), (x + t, y1, z1), (x - t, y1, z1)], [uv(x - t, z0), uv(x + t, z0), uv(x + t, z1), uv(x - t, z1)], lambda c, a=z0 - z1, b=y1 - y0: (0, -a - .001, -b))
    g.make('counter_front', [WOOD])
    plank('counter_plinth', X0, END - .03, FACE + .03, BACK - .06, 0, .10, bevel=0, skip=('-z', '+z', '-x'))
    plank('counter_mould', X0, END + .012, FACE - .012, FACE + .01, TOP - SLAB - .022, TOP - SLAB, bevel=.006, skip=('-x', '+z', '+y'))
    plank('counter_mould_end', END - .01, END + .012, FACE, BACK - .02, TOP - SLAB - .022, TOP - SLAB, bevel=.006, grain='y', skip=('+z', '-x'))
    plank('counter_top', X0, X1, FRONT, BACK, TOP - SLAB, TOP, WALNUT, .014, 3, skip=('-x',))
    # the working side: open shelves between a cupboard on the left, for the kegs, and one with a drawer on the right
    y0, y1 = FACE + .025, BACK - .046; g = Geo(); board(g, at(0, y0), X0, END, .10, TOP - SLAB, grain_z=False, out=1); g.make('counter_lining', [WOOD])
    for i, x in enumerate(BAYS): plank(f'counter_upright_{i}', x - .011, x + .011, y0, y1, .10, TOP - SLAB, bevel=.002, grain='z', skip=('-y', '-z', '+z') + (('-x',) if i == 0 else ()))
    plank('counter_floor', X0, END, y0, y1, .10, .122, skip=('-y', '-z'))
    for i in (1, 2): plank(f'counter_shelf_{i}', BAYS[i] + .011, BAYS[i + 1] - .011, y0, y1, WORK_SHELF - .022, WORK_SHELF, bevel=.002, skip=('-y', '-x', '+x'))
    plank('counter_rail', X0, END, y1 - .02, y1, TOP - SLAB - .055, TOP - SLAB, bevel=.002, skip=('+z', '-x'))
    g = Geo(); p = Geo(); back = lambda x: at(x, y1 + .004, 0, math.pi)
    door(g, p, back(BAYS[1] - .014), BAYS[1] - BAYS[0] - .02, .128, TOP - SLAB - .06, 1)
    w = BAYS[4] - BAYS[3] - .02; door(g, p, back(BAYS[4] - .008), w, .128, .755, -1); door(g, p, back(BAYS[4] - .008), w, .765, TOP - SLAB - .06, 0)
    g.make('counter_doors', [WOOD])
    block(p, (END - X0 - .1, .012, .008), at((X0 + END) / 2, y1 - .028, TOP - SLAB - .005), 'strip', skip=('+z',)); p.make('counter_fittings', [PROPS])
BAYS = (X0 + .014, -2.60, -1.985, -1.37, END - .012); WORK_SHELF = .60

def door(g, p, m, w, z0, z1, hinge, t=.018):
    """A panelled door or drawer front, w wide from the origin of m and standing out of it, with a brass knob. hinge -1 left, 1 right, 0 is a drawer."""
    f = m @ Matrix.Translation((0, -t, 0)); s = .062 if hinge else .04
    panelled(g, f, w, z0, z1, 1, s, s, s)
    for a, b, d in (((0, z0), (0, z1), (-1, 0, 0)), ((w, z0), (w, z1), (1, 0, 0)), ((0, z1), (w, z1), (0, 0, 1)), ((0, z0), (w, z0), (0, 0, -1))):
        uv = wood_uv(); g.face([f @ Vector((a[0], 0, a[1])), f @ Vector((b[0], 0, b[1])), f @ Vector((b[0], t, b[1])), f @ Vector((a[0], t, a[1]))], [uv(*a), uv(*b), uv(b[0] + t, b[1]), uv(a[0] + t, a[1])], lambda c, d=m.to_3x3() @ Vector(d): d)
    x, z = (w / 2, (z0 + z1) / 2) if not hinge else ((w - s / 2, z1 - .16) if hinge < 0 else (s / 2, z1 - .16))
    if hinge == 0: pipe(p, [f @ Vector((x + dx, dy, z)) for dx, dy in ((-.05, .002), (-.046, -.020), (.046, -.020), (.05, .002))], .0045, 'brass', 6)
    else: revolve(p, [(.0085, 0), (.0055, .004), (.0055, .010), (.0125, .015), (.0125, .019), (0, .023)], f @ at(x, 0, z, rx=math.pi / 2), 'brass', 12)

def foot_rail():
    p = Geo(); y, z, r = FRONT + .07, .20, .019; x1 = END - .005
    pipe(p, [(X0, y, z), (x1, y, z)], r, 'brass', 10); revolve(p, [(.034, 0), (.034, .006), (.024, .010), (.020, .018)], at(X0, y, z, ry=math.pi / 2), 'brass', 16)
    revolve(p, [(.019, -.02), (.025, -.018), (.025, -.004), (.021, 0), (.027, .010), (.029, .020), (.025, .034), (.014, .043), (0, .046)], at(x1, y, z, ry=math.pi / 2), 'brass', 16)
    pitch = (END - X0 - .085) / 5
    for i in range(6):
        x = X0 + .0425 + i * pitch
        if i == 0: continue                                                   # the wall carries that end
        pipe(p, [(x, FACE + .002, z + .06), (x, FACE - .05, z + .052), (x, y + .035, z + .034), (x, y + .012, z + .012)], .0095, 'brass', 7)
        revolve(p, [(.026, 0), (.026, .004), (.018, .008), (.011, .010)], at(x, FACE, z + .06, rx=math.pi / 2), 'brass', 14)
        revolve(p, [(.0195, -.016), (.0235, -.014), (.0235, .014), (.0195, .016)], at(x, y, z, ry=math.pi / 2), 'brass', 12)
    p.make('foot_rail', [PROPS])

def back_bar():
    f = BB + .042; plank('back_top', X0, X1, BB, WALL, BB_TOP - .036, BB_TOP, WALNUT, .008, 2, skip=('-x', '+y'))
    plank('back_plinth', X0, X1 - .05, f + .03, WALL, 0, .10, skip=('-x', '+y', '-z', '+z'))
    g = Geo(); x1 = X1 - .022; m = at(X0, f); n = 5; pitch = (x1 - X0 - .03) / n; z0, z1 = .10, BB_TOP - .036
    board(g, m, 0, x1 - X0, z0, z1); p = Geo()                                # the frame behind the doors
    panelled(g, at(x1, f, 0, math.pi / 2), WALL - f, z0, z1, 1, .05, .07, .07)
    for i in range(n): door(g, p, at(X0 + .015 + i * pitch + .004, f), pitch - .008, z0 + .018, z1 - .022, (-1, 1, -1, 1, -1)[i])
    g.make('back_doors', [WOOD]); p.make('back_knobs', [PROPS])

def shelf(name, x0, x1):
    y0, y1 = WALL - SHELF_D, WALL
    plank(name, x0, x1, y0, y1, SHELF - .035, SHELF, WALNUT, .004, 1, skip=())
def brackets(name, x0, x1):
    p = Geo(); n = 4; y0 = WALL - SHELF_D
    for i in range(n):                                                        # flat steel brackets on the brick
        x = x0 + .12 + (x1 - x0 - .24) * i / (n - 1); z = SHELF - .035
        block(p, (.026, .185, .005), at(x, WALL - .0925, z - .0025), 'steel_dark', skip=('+z',)); block(p, (.026, .005, .15), at(x, WALL - .0025, z - .080), 'steel_dark', skip=('+y',))
        pipe(p, [(x, WALL - .165, z - .004), (x, WALL - .004, z - .140)], .005, 'steel_dark', 6)
    block(p, (x1 - x0 - .06, .012, .008), at((x0 + x1) / 2, y0 + .022, SHELF - .039), 'strip', skip=('+z',))
    p.make(name + '_iron', [PROPS]); plank(name + '_lip', x0, x1, y0, y0 + .011, SHELF - .051, SHELF - .034, WALNUT, .002, skip=('+z',))   # hides the strip from the front

SEAT = .75
def stool(i, x, y):
    g = Geo(); m = at(x, y, 0, rng.uniform(-.5, .5)); P = lambda *q: m @ Vector(q); w = Geo(); s = 24
    side = [(.150, .668), (.163, .672), (.171, .684), (.173, .700), (.170, .718), (.160, .732)]; crown = [(.160, .732), (.147, .7405), (.137, .7400), (.120, .7450), (.060, .7490), (0, SEAT)]
    revolve(g, side, m, ('leather_side', .668, .734), s)
    disc = lambda r, a: cell('leather', .5 + .5 * r / .163 * math.cos(a), .5 + .5 * r / .163 * math.sin(a))
    for (r0, z0), (r1, z1) in zip(crown, crown[1:]):
        for k in range(s): a, b = (2 * math.pi * (k + q + .5) / s for q in (0, 1)); g.face([P(r0 * math.cos(a), r0 * math.sin(a), z0), P(r0 * math.cos(b), r0 * math.sin(b), z0), P(r1 * math.cos(b), r1 * math.sin(b), z1), P(r1 * math.cos(a), r1 * math.sin(a), z1)], [disc(r0, a), disc(r0, b), disc(r1, b), disc(r1, a)], lambda c: (0, 0, 1))
    revolve(g, [(.1655, .663), (.1685, .665), (.1685, .673), (.1645, .675)], m, 'brass', s)
    w.loft([[P(r * math.cos(2 * math.pi * k / s), r * math.sin(2 * math.pi * k / s), z) for k in range(s)] for r, z in ((.02, .626), (.142, .626), (.150, .632), (.158, .652), (.164, .664))], lambda c: (c.x - x, c.y - y, -.2), TILE, True)
    top, foot, ring_z = .098, .160, .245
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2; d = Vector((math.cos(a), math.sin(a), 0)); rows = []; o = rng.random()
        for z, r in ((0, .0105), (.05, .012), (.30, .0165), (.55, .0175), (.632, .0155)):
            c = d * (foot + (top - foot) * z / .632); rows.append([P(c.x + r * math.cos(t), c.y + r * math.sin(t), z) for t in (2 * math.pi * q / 8 for q in range(8))])
        axis = lambda c, d=d: c - m @ Vector((*(d * (foot + (top - foot) * c.z / .632)).xy, c.z)); w.loft(rows, axis, TILE, True, along='u', offs=(o, o))
        g.loft([[m @ (d * (foot + (top - foot) * z / .632) + Vector((.0132 * math.cos(2 * math.pi * q / 8), .0132 * math.sin(2 * math.pi * q / 8), z))) for q in range(8)] for z in (0, .038)], axis, 1e4, True, offs=cell('brass'))
    rr = foot + (top - foot) * ring_z / .632; pipe(g, [P(rr * math.cos(2 * math.pi * k / 20), rr * math.sin(2 * math.pi * k / 20), ring_z) for k in range(20)], .0075, 'brass_worn', 6, closed=True)
    g.make(f'stool_{i}', [PROPS]); w.make(f'stool_wood_{i}', [WOOD])

def pendant(i, x, y, z=1.88):
    p = Geo(); m = at(x, y, z); s = 24
    revolve(p, [(.175, 0), (.170, .020), (.060, .100), (.045, .145), (.022, .150), (.010, .158), (0, .160)], m, 'steel_dark', s)
    revolve(p, [(.020, .128), (.052, .094), (.165, .018), (.1735, 0), (.175, 0)], m, 'lamp_inner', s)
    revolve(p, [(0, -.004), (.016, .001), (.027, .022), (.022, .046), (.013, .064), (.013, .10)], m, 'bulb', 12)
    pipe(p, [(x, y, z + .155), (x, y, H)], .003, 'rubber', 5); revolve(p, [(.030, -.022), (.034, -.018), (.034, 0)], at(x, y, H), 'steel_dark', 16)
    p.make(f'pendant_bar_{i}', [PROPS]); light(f'L_pendant_bar_{i}', 'SPOT', (x, y, z + .02), 110, .03, WARM, (x, y, 0), 120, .5)

def strip_light(name, x0, x1, y, z, tilt, power, width=.02):
    """A light strip for the bake only. tilt 0 shines down, positive towards +Y."""
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = x1 - x0, width; l.energy = power; l.color = WARM
    o = link(bpy.data.objects.new(name, l)); o.location = ((x0 + x1) / 2, y, z); o.rotation_euler = (math.radians(tilt), 0, 0)

FAR_ROW = ('burgundy_dark', 'whisky_amber', 'slim_gold', 'gin_clear', 'bubbly_foil', 'bourbon_cork', 'slim_red', 'burgundy_red', 'flask_rye', 'vermouth_green', 'gin_teal', 'whisky_full', 'decanter', 'burgundy_red', 'slim_gold')
def build():
    materials()
    counter(); foot_rail(); back_bar(); shelf('back_shelf', -3.0, -.9); brackets('back_shelf', -3.0, -.9)
    shelf('far_shelf', 1.9, 4.1)                                             # no brackets: posters hang right below it
    for i, (x, y) in enumerate(STOOLS): stool(i, x, y)
    for i, x in enumerate((-2.55, -1.35)): pendant(i, x, 7.375)
    g = Geo()
    with stream('far shelf bottles'): row(g, 1.98, 4.02, 8.79, SHELF, FAR_ROW, 12)
    g.make('far_shelf_bottles', [PROPS])
    light('L_shelf', 'POINT', (3.0, 8.40, 1.50), 14, .1)                      # as it was: it also lights the posters under the shelf
    strip_light('L_bar_strip', X0 + .1, END - .05, FACE - .105, TOP - SLAB - .012, 20, 15)              # hidden under the overhang, down the panels
    strip_light('L_work_strip', X0 + .1, END - .05, BACK - .058, TOP - SLAB - .016, -30, 5)            # under the back edge, into the open shelves
    strip_light('L_back_shelf', -2.95, -.95, 8.705, SHELF - .046, 14, 12)                              # under the wall shelf, onto bottles, back bar and brick
    strip_light('L_back_glow', -2.95, -.95, 8.885, SHELF + .006, 172, 2)
    l = bpy.data.lights.new('L_bottle_fill', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = 2.4, .5; l.energy = 9; l.color = (1, .72, .48)     # bake only: what comes back from
    o = link(bpy.data.objects.new('L_bottle_fill', l)); o.location = (-1.95, 7.75, 2.25); o.rotation_euler = (Vector((-1.95, 8.78, 1.75)) - o.location).to_track_quat('-Z', 'Y').to_euler()   # counter and ceiling, so that labels can be read                               # behind the bottles on the shelf, up the brick

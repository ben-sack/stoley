"""Seven foot pool table and its lamp, with low-detail balls for the view from the listening corner. Built at the origin with the long
side on Y; break towards +Y; zones.py places it. The real balls and the cue come from here too, but pool_play.py builds them, so that they
load only when somebody walks over.

Every playing measurement comes from lib/after-hours/pool/dimensions.json, which the physics reads too. In plan a pocket is a slot:
a half circle of dropRadius about the pocket centre on the nose lines, then the same width outwards into the rail. So the edge a
ball falls over is exactly the line where the physics lets it fall.
The table and lamp are baked. The balls and cue are separate nodes that rest where free play starts.
Textures are drawn by art/after-hours/make_pool_textures.py."""
import json
from ..kit import *
from ..materials import *

GROUP = {'pool_table': 'pool', 'pool_lamp': 'pool'}
PIVOTS = ('pool_balls_far',)                           # one mesh, lit like the real balls it stands in for
HIDE_IN_BAKE = PIVOTS                                  # balls move, so none may leave a baked shadow
PREVIEW = {'angle': (-38, 20)}

D = json.load(open(os.path.join(HERE, '../../lib/after-hours/pool/dimensions.json')))
T, CUE, P, CU = D['table'], D['cue'], D['pocket'], D['cushion']
W, L, BED, TOP = T['playWidth'] / 2, T['playLength'] / 2, T['bedHeight'], T['railTop']         # W, L: nose lines
X, Y = T['outerWidth'] / 2, T['outerLength'] / 2
R, DROP, DEPTH, NOSE = D['ball']['diameter'] / 2, P['dropRadius'], CU['depth'], CU['noseHeightAboveBed']
CORNER, SIDE = P['cornerMouth'] / math.sqrt(2), P['sideMouth'] / 2                             # nose tip to pocket centre, along the rail
RISE = TOP - BED
LAMP_Z = 1.80                                          # underside of the lamp
LAMP_W = 45                                            # each of three bulbs. Low enough that the cloth stays dimmer than the record sleeves
S2 = math.sqrt(.5)

TEX = C + 'gen/'
CLOTH_T, LEATHER_T, WOOD_T = .12, .06, 1.8             # metres per texture tile
def materials():
    global BAIZE, LEATHER, INNER, BALLS, CUE_M
    BAIZE = mat('pool_cloth', col=TEX + 'pool_cloth.png', nortex=TEX + 'pool_cloth_nor.png', nor=.7, rough=1.0)
    LEATHER = mat('pool_leather', color=(.020, .014, .011), rough=.52, nortex=TEX + 'pool_leather_nor.png', nor=.6)
    INNER = mat('pool_lamp_inner', color=(.80, .70, .54), rough=.6)
    BALLS = mat('pool_balls', col=TEX + 'pool_balls.png', rough=.10)
    CUE_M = mat('pool_cue', col=TEX + 'pool_cue.png', rough=.30)

# ------------------------------------------------------------------ mesh builder
class Geo:
    """Faces given as points with texture coordinates. `want` returns the way a face should look, given its centre."""
    def __init__(s): s.v, s.i, s.f = [], {}, []
    def vert(s, p):
        k = tuple(round(c, 6) for c in p)
        if k not in s.i: s.i[k] = len(s.v); s.v.append(k)
        return s.i[k]
    def face(s, pts, uvs, want, slot=0):
        q = []
        for p, uv in zip(map(s.vert, pts), uvs):
            if not q or (p != q[-1][0] and p != q[0][0]): q.append((p, uv))
        if len(q) < 3: return
        co = [Vector(s.v[p]) for p, _ in q]; n = Vector()
        for a, b in zip(co, co[1:] + co[:1]): n += (a - co[0]).cross(b - co[0])
        if n.dot(Vector(want(sum(co, Vector()) / len(co)))) < 0: q.reverse()
        s.f.append((q, slot))
    def loft(s, rows, want, tile, closed=False, along='v', offs=(0, 0), slot=0):
        """Quads between rows of equally many points. Texture runs in real lengths; `along` is the axis that follows a row."""
        if closed: rows = [[*r, r[0]] for r in rows]
        rows = [[Vector(p) for p in r] for r in rows]; m = rows[len(rows) // 2]; a = [0]; b = [0]
        for p, q in zip(m, m[1:]): a.append(a[-1] + (p - q).length)
        for r, t in zip(rows, rows[1:]): b.append(b[-1] + max((p - q).length for p, q in zip(r, t)))
        uv = lambda i, j: ((b[i] / tile + offs[0], a[j] / tile + offs[1]) if along == 'v' else (a[j] / tile + offs[0], b[i] / tile + offs[1]))
        for i in range(len(rows) - 1):
            for j in range(len(m) - 1):
                k = ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)); s.face([rows[x][y] for x, y in k], [uv(*x) for x in k], want, slot)
    def flat(s, pts, want, uv, slot=0): s.face(pts, [uv(p) for p in pts], want, slot)
    def make(s, name, mats, parent=None, smooth=35):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], [[p for p, _ in q] for q, _ in s.f])
        uv = me.uv_layers.new(name='UVMap').data
        for p, (q, slot) in zip(me.polygons, s.f):
            p.material_index = slot
            for li, (_, c) in zip(p.loop_indices, q): uv[li].uv = c
        for m in mats: me.materials.append(m)
        me.shade_smooth()
        if smooth: me.set_sharp_from_angle(angle=math.radians(smooth))
        ob = link(bpy.data.objects.new(name, me), parent)
        if smooth:                                     # rounded edges must not tilt the shading of the flat beside them
            w = ob.modifiers.new('flat', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100
        return ob

def turn(a): a = math.radians(a); return math.cos(a), math.sin(a)
UP, DOWN = (lambda c: (0, 0, 1)), (lambda c: (0, 0, -1))
def spin(g, prof, at, want, segs=36, slot=0, tile=1):
    """Revolve (radius, z) about the vertical through `at`."""
    g.loft([[(at[0] + r * math.cos(2 * math.pi * i / segs), at[1] + r * math.sin(2 * math.pi * i / segs), at[2] + z) for i in range(segs)] for r, z in prof],
           want, tile, True, slot=slot)
def around(at, sign=1): return lambda c: (sign * (c.x - at[0]), sign * (c.y - at[1]), sign * (c.z - at[2]))

# ------------------------------------------------------------------ pockets. s runs outwards from the pocket centre, t across it
SIDES = [(sx, 0) for sx in (-1, 1)]; CORNERS = [(sx, sy) for sx in (-1, 1) for sy in (-1, 1)]
def pocket(sx, sy):
    """Slot back centre, plan position of (s, t), and the s where the wood of the rail starts at a given t."""
    if sy:
        o = Vector((sx * W, sy * L)); a = Vector((sx, sy)) * S2; b = Vector((-sx, sy)) * S2 * sx * sy
        return .030, (lambda s, t: o + a * s + b * t), (lambda t: DEPTH / S2 - abs(t))
    o = Vector((sx * W, 0)); a = Vector((sx, 0)); b = Vector((0, sx))
    return .034, (lambda s, t: o + a * s + b * t), (lambda t: DEPTH)
def back(s0, r, edge, n=14):
    """Path round the back of a slot of half width r, from the wood's inner edge on one side to the other."""
    if edge(r) < s0: return [(edge(r), r)] + [(s0 + r * c, r * s) for c, s in (turn(90 - 180 * i / n) for i in range(n + 1))] + [(edge(r), -r)]
    a = math.degrees(math.acos((edge(r) - s0) / r)); return [(s0 + r * c, r * s) for c, s in (turn(a - 2 * a * i / (n + 2)) for i in range(n + 3))]
def front(s0, r, edge, n=16):
    """Path round the playing side of the same slot: the edge a ball falls over."""
    p = [(r * c, r * s) for c, s in (turn(90 + 180 * i / n) for i in range(n + 1))]
    if edge(r) < s0: return [(edge(r), r)] + p + [(edge(r), -r)]
    a = math.degrees(math.acos((edge(r) - s0) / r)); q = [(s0 + r * c, r * s) for c, s in (turn(a + (90 - a) * i / 3) for i in range(4))]
    return q + p + [(s, -t) for s, t in reversed(q)]

COLLAR = .016                                          # width of the leather round a pocket
def pockets(root):
    g = Geo()
    for sx, sy in SIDES + CORNERS:
        s0, at, edge = pocket(sx, sy); xyz = lambda q, z: (*at(*q), BED + z)
        # leather collar let into the rail, a little proud of the wood
        sec = [(0, -.014), (0, RISE - .006), (.0012, RISE - .0008), (.004, RISE + .0018), (.008, RISE + .0026), (.012, RISE + .0018), (.0155, RISE + .0003), (COLLAR, RISE - .004)]
        rows = [[xyz(q, z) for q in back(s0, DROP + o, edge)] for o, z in sec]
        mid = at(s0, 0)
        def out(c, mid=mid, s0=s0, at=at):             # away from the middle of the collar's own section
            v = c.xy - mid; v = v.normalized() * (DROP + COLLAR / 2) if v.length else v
            return (*(c.xy - mid - v), c.z - BED - RISE + .010)
        g.loft(rows, out, LEATHER_T)
        for k, j in ((0, 1), (-1, -1)):                # its two ends, beside the cushions
            e = [r[k] for r in rows]; inwards = at(0, 0) - at(.05, 0)
            g.flat(e, lambda c, v=inwards: (*v, 0), lambda p: (p[0] / LEATHER_T, p[2] / LEATHER_T))
        # leather cup below the bed
        ring = lambda r: [(s0 + r * c, r * s) for c, s in (turn(90 - 20 * i) for i in range(10))] + [(r * c, r * s) for c, s in (turn(270 - 20 * i) for i in range(10))]
        cup = [[xyz(q, z) for q in ring(r)] for r, z in ((DROP + .001, -.012), (DROP + .001, -.06), (DROP - .003, -.11), (DROP - .010, -.138), (DROP - .024, -.150))]
        c0 = (*at(s0 / 2, 0), BED); g.loft(cup, lambda c, c0=c0: (c0[0] - c.x, c0[1] - c.y, .02), LEATHER_T, True)
        g.flat(cup[-1], UP, lambda p: (p[0] / LEATHER_T, p[1] / LEATHER_T))
    g.make('pool_pockets', [LEATHER], root)

# ------------------------------------------------------------------ bed and cushions
def bed(root):
    from mathutils.geometry import delaunay_2d_cdt
    g = Geo(); line = []; uv = lambda p: (p[0] / CLOTH_T, p[1] / CLOTH_T)
    for sx, sy in ((1, -1), (1, 0), (1, 1), (-1, 1), (-1, 0), (-1, -1)):      # anticlockwise round the table
        s0, at, edge = pocket(sx, sy); path = [at(*q) for q in front(s0, DROP, edge)]
        a0, a1 = (math.atan2(p.y / L, p.x / W) for p in (path[0], path[-1]))
        line += path if (a1 - a0 + math.pi) % (2 * math.pi) > math.pi else path[::-1]
        # the cloth rolls over the edge of the slate
        rows = [[(*at(*q), BED - z) for q in front(s0, DROP - e, edge)] for e, z in [(.004 * (1 - c), .004 * s) for c, s in map(turn, (0, 30, 60, 90))] + [(.004, .016)]]
        mid = at(s0 / 2, 0); g.loft(rows, lambda c, m=mid: (m.x - c.x, m.y - c.y, .02), CLOTH_T)
    n = 14; spot = [Vector((.007 * math.cos(2 * math.pi * i / n), L / 2 + .007 * math.sin(2 * math.pi * i / n))) for i in range(n)]
    v, _, f, _, _, of = delaunay_2d_cdt(line + spot, [], [list(range(len(line))), list(range(len(line), len(line) + n))], 1, 1e-7)
    for q, o in zip(f, of): g.flat([(*v[i], BED) for i in q], UP, uv, 1 if 1 in o else 0)      # foot spot, flush so balls still rest on the bed
    g.make('pool_bed', [BAIZE, BLACK], root)

# depth behind the nose line, height above the bed: from the wood, over the top, round the nose and back underneath
PROFILE = [(DEPTH, RISE - .0010), (.034, .0462), (.016, .0424), (.006, .0400), (.0022, .0386), (.0005, .0375), (0, NOSE), (.0004, .0351), (.0022, .0333), (.008, .0275), (.017, .0165), (.024, .0060), (.026, .0002)]
SOFT = .0012                                           # rounding where the nose meets the pocket jaw
def cushion(g, place, u0, k0, u1, k1):
    """One cushion with its nose from u0 to u1. Its ends move by k metres per metre of depth, which gives the pocket jaws."""
    mid = Vector((.030, .024)); inner = [Vector(p) + (mid - Vector(p)).normalized() * SOFT for p in PROFILE]
    row = lambda u, k, sgn, pr, cut: [place(u + sgn * (k * d0 - cut), d, h) for (d0, _), (d, h) in zip(PROFILE, pr)]
    ends = [row(u0, k0, -1, inner, 0), row(u0, k0, -1, PROFILE, SOFT), row(u1, k1, 1, PROFILE, SOFT), row(u1, k1, 1, inner, 0)]
    c0 = Vector(place((u0 + u1) / 2, *mid)); along = (Vector(place(u1, 0, 0)) - Vector(place(u0, 0, 0))).normalized()
    def want(c): v = c - c0; return v - along * v.dot(along)
    g.loft(ends, want, CLOTH_T, along='u', offs=(rng.random(), rng.random()))
    for e, s in ((ends[0], -1), (ends[-1], 1)): g.flat(e, lambda c, s=s: along * s, lambda p: ((p[0] + p[1]) / CLOTH_T, p[2] / CLOTH_T))

def cushions(root):
    g = Geo(); jaw = -math.tan(math.radians(14))       # corner jaws at 45 degrees, side jaws 14 degrees off square
    for s in (-1, 1):
        cushion(g, lambda u, d, h, s=s: (u, s * (L + d), BED + h), -(W - CORNER), 1, W - CORNER, 1)
        for t in (-1, 1):
            place = lambda u, d, h, s=s, t=t: (s * (W + d), t * u, BED + h)
            cushion(g, place, SIDE, -jaw, L - CORNER, 1)
    g.make('pool_cushions', [BAIZE], root)

# ------------------------------------------------------------------ woodwork
ROUND, UNDER, SKIRT = .060, .735, (.612, 1.107)        # corner radius of the rail, its underside, outside of the cabinet at the top
def rail(g, place, U0, V0, U1, V1, side):
    """One rail, mitred at both ends. u runs along it, v outwards; U0, V0 is the pocket centre and U1, V1 the outside corner."""
    offs = (rng.random(), rng.random()); uv = lambda p: (p[1] / WOOD_T + offs[0], p[0] / WOOD_T + offs[1])
    def outer(i):
        q = [(U1 - ROUND + (ROUND - i) * c, V1 - ROUND + (ROUND - i) * s) for c, s in (turn(45 + 45 * k / 5) for k in range(6))]
        return q + [(-u, v) for u, v in reversed(q)]
    r = DROP + COLLAR; h = [(U0 + (s - t) * S2, V0 + (s + t) * S2) for s, t in back(.030, r, lambda t: DEPTH / S2 - abs(t)) if t > -1e-9][::-1]
    if side: h += [(t, V0 + s) for s, t in back(.034, r, lambda t: DEPTH)]
    half = [(-u, v) for u, v in reversed(h[:len(h) - (17 if side else 0)])]; inner = h + half
    # inner runs from the mitre at +u to the mitre at -u, as outer does
    want = lambda c: Vector(place(0, 1, 0)) - Vector(place(0, 0, 0))
    b = .012; sec = [(.004, UNDER), (0, UNDER + .004)] + [(b * (1 - c), TOP - b + b * s) for c, s in map(turn, (0, 30, 60, 90))]
    g.loft([[place(*q, z) for q in outer(i)] for i, z in sec], lambda c: c - Vector(place(0, V0, UNDER + .03)), WOOD_T, offs=offs)
    top = outer(b) + inner[::-1]; g.face([place(*q, TOP) for q in top], [uv(q) for q in top], UP)
    v = SKIRT[0] - X + V1 - .012; e = U1 - V1 + v; low = outer(.004) + [(-e, v), (e, v)]
    g.face([place(*q, UNDER) for q in low], [uv(q) for q in low], DOWN)
    lip = [q for q in inner if abs(q[1] - V0 - DEPTH) < 1e-6]
    for p, q in zip(lip[::2], lip[1::2]): g.loft([[place(*p, z), place(*q, z)] for z in (TOP, TOP - .006)], lambda c: -want(c), WOOD_T, offs=offs)

def rounded(ex, ey, r, z, cx=0, cy=0, n=3):
    return [(cx + sx * (ex - r) + r * c, cy + sy * (ey - r) + r * s, z) for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for c, s in (turn(90 * q + 90 * i / n) for i in range(n + 1))]

def woodwork(root):
    g = Geo()
    for s in (-1, 1):
        rail(g, lambda u, v, z, s=s: (s * v, s * u, z), L, W, Y, X, True)
        rail(g, lambda u, v, z, s=s: (-s * u, s * v, z), W, L, X, Y, False)
    outwards = lambda c: (c.x / X ** 2, c.y / Y ** 2, 0)
    def faces(c):                                      # outward normal of a rounded box, from which side is nearest
        return (c.x, 0, 0) if SKIRT[0] - abs(c.x) < SKIRT[1] - abs(c.y) else (0, c.y, 0)
    ex, ey = SKIRT; low = .010
    g.loft([rounded(ex - i, ey - i, .014 - min(i, .004), z) for i, z in ((.012, .727), (.002, .727), (0, .725), (low, .504), (low + .003, .501))], lambda c: Vector(faces(c)) + Vector((0, 0, .2 if c.z > .7265 else 0)), WOOD_T, True, offs=(rng.random(), rng.random()))
    g.flat(rounded(ex - low - .003, ey - low - .003, .010, .501), DOWN, lambda p: (p[0] / WOOD_T, p[1] / WOOD_T))
    brass, black = Geo(), Geo()
    for sx in (-1, 1):
        for sy in (-1, 1):
            def leg(z, grow=0):                        # square, tapering mostly on the inside
                k = (.503 - z) / .503; a, b = .594 - .004 * k, .464 + .032 * k; h = (a - b) / 2 + grow
                return (h, h, .008, z, sx * (a + b) / 2, sy * ((a + b) / 2 + SKIRT[1] - SKIRT[0]))
            mid = leg(.25); want = around((mid[4], mid[5], 0)); flat = lambda c, w=want: (*w(c)[:2], 0)
            g.loft([rounded(*leg(z)) for z in (.503, .052)], flat, WOOD_T, True, 'u', (rng.random(), rng.random()))
            brass.loft([rounded(*leg(z, i)) for z, i in ((.054, 0), (.053, .0012), (.013, .0012), (.012, 0))], flat, 1, True)
            brass.flat(rounded(*leg(.012)), DOWN, lambda p: p[:2])
            at = (mid[4], mid[5], 0); spin(black, [(.028, .013), (.028, .002), (.026, 0)], at, flat, 16)
    black.loft([rounded(ex - .012, ey - .012, .010, z) for z in (.737, .725)], faces, 1, True)           # shadow gap under the rail
    g.make('pool_wood', [WALNUT], root); brass.make('pool_shoes', [BRASS], root); black.make('pool_black', [BLACK], root)
    # sights: eighths of the length and quarters of the width, 3 11/16 in behind the nose
    g = Geo(); d = .0937; spots = [(s * (W + d), t * L * k / 4) for s in (-1, 1) for t in (-1, 1) for k in (1, 2, 3)] + [(W * k / 2, s * (L + d)) for s in (-1, 1) for k in (-1, 0, 1)]
    for x, y in spots: g.flat([(x + .0055 * c, y + .0055 * s, TOP + .0004) for c, s in (turn(30 * i) for i in range(12))], UP, lambda p: p[:2])
    g.make('pool_sights', [PAPER], root)

# ------------------------------------------------------------------ lamp
def lamp():
    root = empty('pool_lamp'); black, inner, bulb, brass = Geo(), Geo(), Geo(), Geo(); z = LAMP_Z; bar = z + .29
    for y in (-.56, 0, .56):
        at = (0, y, z); mid = (0, y, z + .03)
        spin(black, [(.1785, 0), (.180, 0), (.1805, .004), (.152, .046), (.114, .086), (.078, .115), (.047, .138), (.045, .172), (.041, .178), (.008, .180)], at,
             lambda c, m=mid: (c.x, c.y - m[1], c.z - m[2] if c.z > z + 1e-4 else -1), 32)
        spin(inner, [(.1785, 0), (.150, .044), (.112, .084), (.076, .113), (0, .127)], at, around(mid, -1), 32)
        spin(bulb, [(0, .024)] + [(.042 * math.sin(math.radians(a)), .066 - .042 * math.cos(math.radians(a))) for a in (30, 60, 90, 120, 150)] + [(.016, .127)], at, around((0, y, z + .066)), 12)
        spin(brass, [(.008, .178), (.008, .29)], at, lambda c, y=y: (c.x, c.y - y, 0), 10)
        light(f'L_pool_{"abc"[round(y / .56) + 1]}', 'POINT', (0, y, z + .066), LAMP_W, .046, (1, .74, .50))
    e = [(.0, -.694), (.009, -.692), (.013, -.685), (.013, -.675), (.009, -.668), (.009, .668), (.013, .675), (.013, .685), (.009, .692), (0, .694)]
    brass.loft([[(r * c, y, bar + r * s) for c, s in (turn(36 * i) for i in range(10))] for r, y in e], lambda c: (c.x, c.y - (.68 if c.y > .67 else -.68 if c.y < -.67 else c.y), c.z - bar), 1, True)
    for y in (-.36, .36):
        spin(black, [(.0028, bar - z), (.0028, H - z - .02)], (0, y, z), lambda c, y=y: (c.x, c.y - y, 0), 6)
        spin(brass, [(0, bar - z + .034), (.007, bar - z + .032), (.0125, bar - z + .012), (.0125, bar - z - .012), (0, bar - z - .0135)], (0, y, z), around((0, y, bar)), 12)
        spin(black, [(0, H - z - .026), (.040, H - z - .024), (.048, H - z - .016), (.048, H - z)], (0, y, z), around((0, y, H)), 20)
    for g, n, m in ((black, 'pool_lamp_shades', BLACK), (inner, 'pool_lamp_inner', INNER), (bulb, 'pool_lamp_bulbs', BULB), (brass, 'pool_lamp_brass', BRASS)): g.make(n, [m], root)

# ------------------------------------------------------------------ balls and cue
RACK = (1, 10, 3, 4, 8, 12, 9, 5, 14, 7, 6, 15, 2, 11, 13)                    # the order the physics racks them in
def rest():
    """Ball centres at the start of play, as in physics.ts."""
    p = {0: (0, -L / 2)}; n = 0; gap = 2 * R + D['ball']['rackGap']
    for row in range(5):
        for col in range(row + 1): p[RACK[n]] = ((col - row / 2) * gap, L / 2 + row * math.sqrt(3) * gap / 2); n += 1
    return p

def balls(far=None):
    """Sixteen nodes, or with `far` one coarse mesh under that parent. Numbers face the same way in both."""
    cap, capr = 22, .42    # texture mapping as in make_pool_textures.py
    for i, (x, y) in rest().items():
        root = empty('far_ball' if far else f'pool_ball_{i}', (x, y, BED + R), parent=far); g = Geo()
        ring, segs = ((0, 11, 22, 33, 44, 56, 67, 79, 90), 36) if i == 0 else ((0, 12, 22, 35, 49, 63, 76, 90), 22)      # the cue ball fills the aiming view
        if far: ring, segs = (0, 22, 56, 90), 10
        a = Vector((rng.uniform(-.55, .55), -1, rng.uniform(.45, 1.5))).normalized()             # number towards the player, never lined up
        b = (Vector((0, 0, 1)) - a * a.z).normalized(); b = Matrix.Rotation(rng.uniform(-.8, .8), 3, a) @ b
        for a_ in (a, -a):
            right = b.cross(a_)
            def at(rho, k):
                c, s = turn(360 * k / segs); q = rho / cap * capr if rho <= cap else capr + (rho - cap) / (90 - cap) * (1 - capr); cr, sr = turn(rho)
                uv = ((i % 4 * 256 + 128 + 126 * q * c) / 1024, 1 - (i // 4 * 256 + 128 + 126 * q * s) / 1024)
                return (a_ * cr + (right * c - b * s) * sr) * R, uv
            for r0, r1 in zip(ring, ring[1:]):
                for k in range(segs): g.face(*zip(at(r0, k), at(r0, k + 1), at(r1, k + 1), at(r1, k)), lambda c: c)
        g.make(f'ball_{i}', [BALLS], root, None)

PITCH = .09                                            # as in pool/stroke.ts, which sets the whole pose at runtime
def cue():
    gap = CUE['readyGap']; k = CUE['length'] / 1.47; a, b = CUE['tipDiameter'] / 2, CUE['buttDiameter'] / 2; segs = 16; g = Geo()
    root = empty('pool_cue', (0, -L / 2 - R - gap, BED + R + gap * math.tan(PITCH))); root.rotation_euler = (-PITCH, 0, 0)
    prof = [(0, 0), (.55 * a, .0007), (.88 * a, .0026), (a, .0062), (a, .0310), (a * 1.06, .33)] + [(a + (b - a) * f, d) for f, d in ((.40, .74), (.72, 1.10), (.94, 1.362), (1, 1.440), (1, 1.4550), (.97, 1.4635), (.82, 1.4695), (0, 1.47))]
    at = lambda r, d, j: ((r * turn(360 * j / segs)[0], -d * k, r * turn(360 * j / segs)[1]), (j / segs, 1 - d / 1.47))
    for (r0, d0), (r1, d1) in zip(prof, prof[1:]):
        for j in range(segs): g.face(*zip(at(r0, d0, j), at(r0, d0, j + 1), at(r1, d1, j + 1), at(r1, d1, j)), lambda c: (c.x, -.01 if c.y < -1.469 * k else .01 if c.y > -.004 else 0, c.z))
    g.make('cue', [CUE_M], root, 50)

def table():
    root = empty('pool_table')
    for part in (bed, cushions, pockets, woodwork): part(root)

def build():
    materials(); table(); lamp()
    with stream('pool balls'): balls(empty('pool_balls_far'))

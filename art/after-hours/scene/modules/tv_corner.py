"""Round the television: two worn Persian rugs that overlap in front of the sofa, and a collection of things on the brick behind the set.

Nobody bumps into any of it. The rugs are flat. On the brick, what sticks out hangs over the stand (tv.py), or above head height, except the
shelf: SHELF is on the walking map. The picture wall's shelf, crate and records stand at x below -2.78, so everything here stays right of LEFT.

Two materials, so two draw calls: tvc_rugs (cut out along the fringes) and tvc_props, an atlas for everything else.
Textures: art/after-hours/make_tvcorner_textures.py.

The light is real in the bake only: a small lamp in every bulb and one in the lava lamp. They light the brick, so `beyond` and `lounge` have to
be baked again whenever they change."""
import json
from ..kit import *
from ..materials import *
from .pool import Geo

GROUP = 'rugwall'                                      # not tv...: no group's name may be the start of another
PREVIEW = dict(angle=(180, 14))                        # everything looks away from the brick, to +Y
BRICK = 2.22                                           # face of the wall
LEFT = -2.76
SHELF = (-1.66, -.64, 1.272, .205)                     # x from, x to, top, depth
SET = (-2.088, 2.50, .868)                             # top of the television
STAND = .42

A = C + 'gen/tvcorner/'
CELL = json.load(open(A + 'atlas.json'))
def materials():
    global RUGS, PROPS
    RUGS = mat('tvc_rugs', col=A + 'rugs.png', rough=.95)
    PROPS = mat('tvc_props', col=A + 'props.png', rough=.55, emit=(1, 1, 1), emit_tex=A + 'glow.png', emit_strength=2.6)             # bulbs stay a little darker than the television's picture, which is drawn without tone mapping
    nt = RUGS.node_tree; b = nt.nodes['Principled BSDF']
    if not b.inputs['Alpha'].is_linked: nt.links.new(next(n for n in nt.nodes if n.type == 'TEX_IMAGE').outputs['Alpha'], b.inputs['Alpha'])

# ------------------------------------------------------------------ building blocks
def cell(name, u=.5, v=.5):
    """A point in an atlas cell, v upwards."""
    x0, y0, x1, y1 = CELL[name]; return x0 + (x1 - x0) * u, 1 - (y1 + (y0 - y1) * v)
def at(x=0, y=0, z=0, rz=0, rx=0, ry=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
def wall(x, z, out=0, tilt=0):
    """On the brick: local x to the right for somebody who looks at it, z up, -y out of the wall."""
    return at(x, BRICK + out, z, math.pi) @ Matrix.Rotation(tilt, 4, 'Y')
def revolve(g, prof, m, tex, segs=12):
    """Turn (radius, z) round the Z axis of m. The profile runs up the outside. The cell goes once round and up the whole height."""
    zs = [z for _, z in prof]; lo, hi = min(zs), max(zs); rot = m.to_3x3()
    p = lambda r, z, i: m @ Vector((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z))
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        d = math.hypot(r1 - r0, z1 - z0) or 1; nr, nz = (z1 - z0) / d, (r0 - r1) / d; v0, v1 = ((z - lo) / ((hi - lo) or 1) for z in (z0, z1))
        for i in range(segs):
            a = 2 * math.pi * (i + .5) / segs; w = rot @ Vector((nr * math.cos(a), nr * math.sin(a), nz)); u0, u1 = i / segs, (i + 1) / segs
            g.face([p(r0, z0, i), p(r0, z0, i + 1), p(r1, z1, i + 1), p(r1, z1, i)], [cell(tex, u0, v0), cell(tex, u1, v0), cell(tex, u1, v1), cell(tex, u0, v1)], lambda c, w=w: w)
SIDES = ('-x', '+x', '-y', '+y', '-z', '+z')
def block(g, size, m, tex, bevel=0, skip=(), show=()):
    """A box about the origin of m. tex is a cell, or a dict from side to cell with '' for the rest. Sides in `show` use the whole cell, upright."""
    h = [s / 2 for s in size]; rot = m.to_3x3(); T = lambda k: tex if isinstance(tex, str) else tex.get(k, tex.get('')); k = [x - bevel for x in h]
    def pt(i, s, a, b): o = [j for j in range(3) if j != i]; p = [0, 0, 0]; p[i] = s * h[i]; p[o[0]] = a * k[o[0]]; p[o[1]] = b * k[o[1]]; return m @ Vector(p)
    for i in range(3):
        for s in (-1, 1):
            n = '-+'[s > 0] + 'xyz'[i]
            if n in skip: continue
            q = ((-1, -1), (1, -1), (1, 1), (-1, 1)); flip = -1 if n in ('+y', '-x') else 1
            long = i == 1 or i == 2; uv = [cell(T(n), .5 + .5 * a * flip * (1 if n in show or long else .9), .5 + .5 * b * (1 if n in show else .9)) for a, b in q]
            g.face([pt(i, s, *c) for c in q], uv, lambda c, w=rot @ Vector([s * (j == i) for j in range(3)]): w)
    if bevel:
        for i in range(3):
            a, b = [j for j in range(3) if j != i]
            for sa in (-1, 1):
                for sb in (-1, 1):
                    if any('-+'[s > 0] + 'xyz'[j] in skip for s, j in ((sa, a), (sb, b))): continue
                    def q(e, first): p = [0, 0, 0]; p[i] = e * k[i]; p[a] = sa * (h[a] if first else k[a]); p[b] = sb * (k[b] if first else h[b]); return m @ Vector(p)
                    w = Vector((0, 0, 0)); w[a], w[b] = sa, sb; g.face([q(-1, 1), q(1, 1), q(1, 0), q(-1, 0)], [cell(T(''), .1, .5), cell(T(''), .9, .5), cell(T(''), .9, .6), cell(T(''), .1, .6)], lambda c, w=rot @ w: w)
def tube(g, pts, r, tex, n=5, ends=False):
    """A cable through the points. r is one radius or one for each point."""
    pts = [Vector(p) for p in pts]; rows = []; e = None; R = r if isinstance(r, (list, tuple)) else [r] * len(pts)
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); e = (e - d * e.dot(d)).normalized() if e else d.orthogonal().normalized(); f = d.cross(e)
        rows.append([p + (e * math.cos(2 * math.pi * k / n) + f * math.sin(2 * math.pi * k / n)) * R[i] for k in range(n)])
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for k in range(n):
            j = (k + 1) % n; mid = (pts[i] + pts[i + 1]) / 2; g.face([a[k], a[j], b[j], b[k]], [cell(tex, k / n, .3), cell(tex, (k + 1) / n, .3), cell(tex, (k + 1) / n, .7), cell(tex, k / n, .7)], lambda c, m=mid: c - m)
    if ends: d = pts[-1] - pts[-2]; g.face(rows[-1], [cell(tex)] * n, lambda c: d)
def curve(pts, steps=6):
    """Smooth line through the points."""
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(steps): t = i / steps; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]
def sag(a, b, drop, n=14):
    a, b = Vector(a), Vector(b); return [a.lerp(b, i / n) - Vector((0, 0, drop * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]

# ------------------------------------------------------------------ the rugs
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(max((x - a) / (b - a), 0), 1))
class Rug:
    """Laid out in its own plane, long side on x. `under` is a rug it partly lies on."""
    PILE = .010
    def __init__(s, name, size, centre, turn, under=None, curl=None, ridge=None):
        s.name, (s.w, s.l), s.c, s.t, s.under, s.curl, s.ridge = name, size, centre, math.radians(turn), under, curl, ridge; s.ph = [rng.uniform(0, 6.28) for _ in range(4)]
    def plan(s, x, y): c, n = math.cos(s.t), math.sin(s.t); return s.c[0] + x * c - y * n, s.c[1] + x * n + y * c
    def depth(s, X, Y):
        """How far inside its edge a place on the floor is. Negative outside."""
        c, n = math.cos(s.t), math.sin(s.t); a, b = X - s.c[0], Y - s.c[1]; return min(s.w / 2 - abs(a * c + b * n), s.l / 2 - abs(b * c - a * n))
    def at(s, x, y, up):
        """Where a point of the rug ends up, `up` above its lower face."""
        lift = .0016 * (1 + math.sin(x * 5 + s.ph[0]) * math.sin(y * 6 + s.ph[1]))
        if s.ridge: x0, y0, a, ln, h = s.ridge; u, v = (x - x0) * math.cos(a) + (y - y0) * math.sin(a), (y - y0) * math.cos(a) - (x - x0) * math.sin(a); lift += h * math.exp(-(v / .030) ** 2) * smooth(ln, ln * .3, abs(u))
        X, Y = s.plan(x, y)
        if s.under: lift += (Rug.PILE + .0035) * smooth(-.080, -.004, s.under.depth(X, Y))
        z = .0005 + lift + up
        if s.curl:                                     # rolled up about a line across one corner
            sx, sy, reach, R = s.curl; d = (sx * x + sy * y - (s.w / 2 + s.l / 2)) / math.sqrt(2) + reach
            if d > 0: a = d / R; q = math.sin(a) * (R - up) - d; x += q * sx / math.sqrt(2); y += q * sy / math.sqrt(2); X, Y = s.plan(x, y); z = .0005 + lift + R - (R - up) * math.cos(a)
        return X, Y, z
    def lines(s, half, step, side):
        """Grid lines, closer together where the corner curls."""
        n = math.ceil(2 * half / step); v = [-half + 2 * half * i / n for i in range(n + 1)]
        if s.curl: v = sorted({round(q, 5) for q in v + [side * (half - s.curl[2] * 1.4 * i / 5) for i in range(6)]}); v = [q for i, q in enumerate(v) if i in (0, len(v) - 1) or q - v[i - 1] > .012]
        return v
    def build(s, g):
        W, L, P = s.w / 2, s.l / 2, Rug.PILE; xs, ys = s.lines(W, .078, s.curl[0] if s.curl else 1), s.lines(L, .078, s.curl[1] if s.curl else 1); uv = lambda x, y: cell(s.name, .5 + x / s.w, .5 + y / s.l); up = lambda c: (0, 0, 1)
        wav = lambda x, y: (x + (.004 * math.sin(y * 21 + s.ph[2]) if abs(x) > W - .001 else 0), y + (.005 * math.sin(x * 13 + s.ph[3]) if abs(y) > L - .001 else 0))      # no edge is quite straight
        hollow = lambda x, y: s.curl and (s.curl[0] * x + s.curl[1] * y - (W + L)) / math.sqrt(2) + s.curl[2] > -.02
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; g.face([s.at(*wav(*c), P) for c in q], [uv(*c) for c in q], up)
                if hollow(x1 if s.curl and s.curl[0] > 0 else x0, y1 if s.curl and s.curl[1] > 0 else y0): g.face([s.at(*wav(*c), 0) for c in q], [cell('back', .5 + c[0] / s.w, .5) for c in q], lambda c: (0, 0, -1))
        rim = [(x, -L) for x in xs] + [(W, y) for y in ys[1:]] + [(x, L) for x in xs[-2::-1]] + [(-W, y) for y in ys[-2:0:-1]]                 # the cut edge: what makes one rug lie on the other
        for a, b in zip(rim, rim[1:] + rim[:1]):
            inn = lambda c: (c[0] * (1 - .010 / W), c[1] * (1 - .010 / L)); out = Vector((*s.plan((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 0)) - Vector((*s.plan(((a[0] + b[0]) / 2) * (1 if abs(a[1] + b[1]) > 2 * L - .01 else 0), ((a[1] + b[1]) / 2) * (0 if abs(a[1] + b[1]) > 2 * L - .01 else 1)), 0))
            g.face([s.at(*wav(*a), 0), s.at(*wav(*b), 0), s.at(*wav(*b), P), s.at(*wav(*a), P)], [uv(*a), uv(*b), uv(*inn(b)), uv(*inn(a))], lambda c, o=out: o)
        F = .062                                       # fringes on the short ends, one strip each. They leave the rug halfway up its edge and come to rest on whatever is below
        for e in (-1, 1):
            rows = [[s.at(wav(e * W, y)[0] + e * (F * k + .0005), wav(0, y)[1], P * .45 - (P * .45 - .0040) * smooth(0, .5, k) + .001) for y in ys] for k in (0, .35, 1)]
            for i, (a, b) in enumerate(zip(rows, rows[1:])):
                v0, v1 = 1 - (0, .35, 1)[i], 1 - (0, .35, 1)[i + 1]
                for j in range(len(ys) - 1):
                    t0, t1 = .5 + ys[j] / s.w, .5 + ys[j + 1] / s.w; t0, t1 = (t0, t1) if e > 0 else (1 - t0, 1 - t1); n = s.name + '_fringe'; quad = [a[j], a[j + 1], b[j + 1], b[j]]; st = [cell(n, t0, v0), cell(n, t1, v0), cell(n, t1, v1), cell(n, t0, v1)]
                    g.face(quad, st, up)
                    if hollow(e * W, ys[j + 1] if s.curl and s.curl[1] > 0 else ys[j]): g.face([Vector(p) - Vector((0, 0, .0012)) for p in quad], st, lambda c: (0, 0, -1))

def rugs():
    g = Geo(); red = Rug('red', (1.90, 1.206), (-1.325, 3.930), 84); blue = Rug('blue', (1.40, .929), (-1.915, 3.560), 9, red, curl=(1, 1, .105, .150), ridge=(-.34, -.12, .5, .34, .010))
    red.build(g); blue.build(g); return g.make('tvc_rugs', [RUGS], smooth=50)

# ------------------------------------------------------------------ on the brick
HOOKS = [(.84, 2.26), (-.52, 2.44), (-1.66, 2.25), (-2.70, 2.42)]
BULB_W, SHELF_W = 4.4, 2.4
def bulb(g, M, name, power):
    revolve(g, [(.0112, -.033), (.0120, -.004), (0, .004)], M, 'black', 7)
    revolve(g, [(0, -.082), (.0135, -.077), (.0212, -.060), (.0165, -.044), (.0095, -.033)], M, 'bulb', 9)
    light(name, 'POINT', M @ Vector((0, 0, -.058)) + Vector((0, .035, 0)), power, .022, (1, .60, .28))
def string(g):
    """A sagging string of warm bulbs over nails, and its plug lead down the brick to the back of the stand."""
    n = 0
    for (x0, z0), (x1, z1), drop in zip(HOOKS, HOOKS[1:], (.27, .19, .24)):
        p = sag((x0, BRICK + .030, z0), (x1, BRICK + .030, z1), drop); tube(g, p, .0032, 'cable', 4); m = 5 if abs(x1 - x0) > 1.1 else 4
        for i in range(m):
            q = p[0].lerp(p[-1], t := (i + .5) / m); q.z -= drop * 4 * t * (1 - t); a = rng.uniform(-.14, .14); M = at(q.x, q.y + .004, q.z, rng.uniform(0, 6), rng.uniform(-.05, .10), a)
            bulb(g, M, f'L_string_{n}', BULB_W); n += 1
    # its tail runs down to the shelf and along under the front edge, where it lights the flyers
    x0, x1, z, d = SHELF; y = BRICK + d - .004; tail = [(-.52, BRICK + .03, 2.44), (-.565, BRICK + .010, 2.15), (-.555, BRICK + .010, 1.62), (-.60, BRICK + .03, z + .03), (x1 + .010, y - .02, z - .030)]
    tube(g, curve(tail, 4), .0032, 'cable', 4); row = [x1 - .02, -.86, -1.11, -1.36, -1.60]
    for a, b in zip(row, row[1:]): tube(g, sag((a, y, z - .036), (b, y, z - .036), .012, 4), .0032, 'cable', 4)
    for i, x in enumerate(row[1:]): bulb(g, at(x, y, z - .040, rng.uniform(0, 6), rng.uniform(-.08, .08), rng.uniform(-.12, .12)), f'L_shelf_{i}', SHELF_W)
    for x, z in HOOKS: tube(g, [(x, BRICK, z + .004), (x, BRICK + .045, z + .012)], .0030, 'steel', 5, True)
    tube(g, curve([(-2.70, BRICK + .03, 2.42), (-2.735, BRICK + .012, 2.20), (-2.70, BRICK + .009, 1.70), (-2.735, BRICK + .009, 1.15), (-2.69, BRICK + .010, .62), (-2.60, BRICK + .016, .34)], 4), .0032, 'cable', 4)

def shelf(g):
    x0, x1, z, d = SHELF; w = x1 - x0; M = at((x0 + x1) / 2, BRICK + .004 + d / 2, z - .016, .0, 0, -.006); block(g, (w, d, .032), M, 'plank', .0035, show=('-z', '+z', '+y'))
    for x in (x0 + .16, x1 - .15):                     # hand-bent iron brackets
        block(g, (.026, .006, .19), at(x, BRICK + .003, z - .128), 'steel', skip=('-y',)); block(g, (.026, d - .03, .005), at(x, BRICK + (d - .03) / 2, z - .0355), 'steel')
        tube(g, [(x, BRICK + .008, z - .205), (x, BRICK + .06, z - .150), (x, BRICK + d - .06, z - .040)], .0055, 'steel', 5)

def boombox(g, m):
    W, H, D = .460, .250, .118; F = -D / 2; block(g, (W, D, H), m @ at(0, 0, H / 2 + .006), {'-y': 'boombox', '': 'case_grey'}, .006, show=('-y',))
    px = W / 392
    for s in (-1, 1):
        c = m @ at(s * (W / 2 - 74 * px), F, .006 + H - 128 * H / 214, 0, math.pi / 2); revolve(g, [(.0755, -.001), (.0755, .006), (.0730, .009), (.0690, .009), (.0660, .002)], c, 'chrome', 20)
        for y in (-.035, .035): revolve(g, [(.010, 0), (.010, .007), (0, .007)][::1], m @ at(s * .19, y, 0), 'black', 6)
        block(g, (.016, .020, .040), m @ at(s * .195, 0, H + .022), 'black', .003, ('-z',))
    block(g, (.406, .018, .020), m @ at(0, 0, H + .050), 'black', .005)
    k = m @ at(W / 2 - 42 * px, F, .006 + H - 24 * H / 214, 0, math.pi / 2); revolve(g, [(.0135, 0), (.0125, .012), (0, .0125)], k, 'chrome', 14)
    for i in range(6): block(g, (.0150, .008, .018), m @ at(-W / 2 + (156.5 + i * 15.6) * px, F - .003, .006 + H - 163 * H / 214), 'case_grey', .002, ('+y',))
    a = m @ Vector((-.20, D / 2 - .016, H + .004)); tube(g, [a, a + (m.to_3x3() @ Vector((-.13, .0, .27)))], [.0026, .0014], 'chrome', 5, True)

def tape(g, i, m): block(g, (.188, .102, .025), m, {'-y': f'tape_{i}', '-z': 'black', '+z': 'tape_top', '': 'black'}, .0012, show=('-y', '+z'))
def tapes(g):
    z = SHELF[2]
    for k, (i, dx, a) in enumerate(((0, 0, .04), (3, .008, -.07), (1, -.006, .10), (5, .004, -.02))): tape(g, i, at(-1.530 + dx, BRICK + .115, z + .0135 + k * .0256, math.pi + a))
    x = -1.408
    for i, lean in ((2, 0), (4, 0), (0, .16)): tape(g, i, at(x, BRICK + .110, z + .094 + .001, math.pi) @ Matrix.Rotation(lean, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Y')); x += .0262 + .10 * lean
    for k, (i, a) in enumerate(((4, .30), (1, .16))): tape(g, i, at(-1.622, 2.560, STAND + .0135 + k * .0256, math.pi + a))      # beside the set

def leaf(g, p, d, face, size, kind):
    """A heart-shaped leaf from p along d, folded a little along its vein. Only its side towards the room: the other would double its cost."""
    d = d.normalized(); s = d.cross(face).normalized(); n = s.cross(d); w = size * .42; pt = lambda a, b, c: p + d * a * size + s * b * w + n * c * size
    A = [((0, 0, 0), (.5, .06)), ((-.07, .60, .06), (.80, .02)), ((.20, 1, .10), (1, .25)), ((.58, .70, .05), (.85, .60)), ((1, 0, -.14), (.5, 1)), ((.42, 0, -.03), (.5, .45))]; B = [((a, -b, c), (1 - u, v)) for (a, b, c), (u, v) in A]
    for S in (A, B):
        for tri in ((0, 1, 5), (1, 2, 5), (2, 3, 5), (3, 4, 5)): g.face([pt(*S[i][0]) for i in tri], [cell(f'leaf_{kind}', *S[i][1]) for i in tri], lambda c: n if n.y > 0 else -n)
def plant(g):
    """A trailing plant at the free end of the shelf. Its longest shoots hang beside the flyers."""
    x, y, z = SHELF[1] - .125, BRICK + .112, SHELF[2]; revolve(g, [(.040, 0), (.052, .072), (.060, .074), (.062, .098), (.055, .099), (.053, .086)], at(x, y, z), 'terracotta', 16); revolve(g, [(.054, .087), (0, .090)], at(x, y, z), 'soil', 16)
    top = Vector((x, y, z + .088)); front = BRICK + SHELF[3] + .022
    vines = [((x + .035, front + .012, z + .02), (x + .050, front, z - .22), (x + .015, front - .03, z - .44), (x + .045, front - .06, z - .66)), ((x - .055, front + .010, z + .03), (x - .080, front + .002, z - .16), (x - .050, front - .02, z - .35)),
             ((SHELF[1] + .035, y + .02, z + .03), (SHELF[1] + .055, y + .01, z - .18), (SHELF[1] + .030, y - .02, z - .42), (SHELF[1] + .060, y - .04, z - .60), (SHELF[1] + .035, y - .05, z - .80)), ((SHELF[1] + .020, y - .05, z + .05), (SHELF[1] + .045, y - .07, z - .13), (SHELF[1] + .025, y - .08, z - .27)), ((x - .02, y, z + .16), (x - .075, y + .03, z + .20)), ((x + .03, y + .02, z + .17), (x + .070, y + .05, z + .165))]
    for v in vines:
        p = curve([top + Vector((rng.uniform(-.02, .02), rng.uniform(-.015, .015), 0)), top + Vector((rng.uniform(-.02, .02), .02, .05)), *v], 5); tube(g, p, .0022, 'stem', 3); run = 0; side = 1
        for a, b in zip(p[3:], p[4:]):
            run += (b - a).length
            if run > .034: run = 0; side = -side; out = Vector((side * rng.uniform(.5, 1), rng.uniform(.25, .8), rng.uniform(-.75, .05))); leaf(g, b, out, Vector((rng.uniform(-.3, .3), .9, .55)), rng.uniform(.034, .058), int(rng.random() < .35))
        leaf(g, p[-1], p[-1] - p[-3], Vector((0, 1, .3)), .045, 1)

def lava_lamp(g):
    m = at(-2.548, 2.565, STAND); revolve(g, [(.058, 0), (.056, .008), (.034, .060), (.030, .075), (.046, .118), (.048, .124)], m, 'brass', 18)
    revolve(g, [(.0465, .122), (.0480, .150), (.0445, .215), (.0345, .290), (.0265, .322)], m, 'lava', 18); revolve(g, [(.0285, .320), (.0275, .326), (.0185, .372), (.015, .376), (0, .377)], m, 'brass', 18)
    light('L_lava', 'POINT', (-2.548, 2.565, STAND + .20), 5.5, .045, (1, .30, .09))            # inside its own glass: see build()
    tube(g, curve([(-2.560, 2.508, STAND + .006), (-2.60, 2.40, STAND + .005), (-2.59, 2.262, STAND + .004), (-2.60, 2.235, STAND - .06)], 4), .0026, 'cable', 4)

def aerial(g):
    x, y, z = SET; x += .03; revolve(g, [(.052, 0), (.050, .010), (.030, .022), (.012, .030), (0, .031)], at(x, y, z), 'black', 16)
    for s, a, l in ((-1, .72, .44), (1, .50, .50)):
        p = Vector((x, y, z + .026)); d = Vector((s * math.sin(a), -.10 * s, math.cos(a))); tube(g, [p, p + d * l * .5, p + d * l * .505, p + d * l], [.0032, .0032, .0020, .0020], 'chrome', 6); revolve(g, [(0, -.005), (.0045, 0), (0, .005)], at(*(p + d * l)), 'chrome', 6)
    tube(g, curve([(x, y - .04, z + .008), (x + .06, y - .14, z + .004), (x + .09, BRICK + .03, z - .12), (x + .05, BRICK + .02, z - .30)], 4), .0022, 'cable_pale', 4)

def mirror_ball():
    """Every facet shows one patch of a painted room, picked at random: a real one would have nothing to reflect here."""
    g = Geo(); R, x, y, z = .115, -2.450, BRICK + .165, 1.60; m = at(x, y, z, .3, .06); rows, segs = 12, 20; rot = m.to_3x3()
    f = lambda i, j: Vector((math.sin(math.pi * i / rows) * math.cos(2 * math.pi * j / segs), math.sin(math.pi * i / rows) * math.sin(2 * math.pi * j / segs), math.cos(math.pi * i / rows))) * R
    for i in range(rows):
        for j in range(segs):
            w = (f(i, j) + f(i + 1, j + 1)) / 2; k = min(int(rng.betavariate(1.1, 1.05 if w.z > 0 else 2.2) * 16), 15); a, b = (k + .2) / 16, (k + .8) / 16; g.face([m @ f(i, j), m @ f(i + 1, j), m @ f(i + 1, j + 1), m @ f(i, j + 1)], [cell('mirror', a, .9), cell('mirror', a, .1), cell('mirror', b, .1), cell('mirror', b, .9)], lambda c, w=rot @ w: w)
    ob = g.make('tvc_mirror_ball', [PROPS], smooth=4); g = Geo()
    revolve(g, [(.020, R - .004), (.018, R + .014), (0, R + .015)], at(x, y, z), 'chrome', 10); tube(g, [(x, y, z + R + .012), (x, y, z + .325)], .0016, 'chrome', 4)
    tube(g, [(x, BRICK, z + .315), (x, BRICK + .09, z + .335), (x, y + .004, z + .335), (x, y + .010, z + .318), (x, y - .004, z + .312)], .0045, 'steel', 6); block(g, (.030, .005, .070), at(x, BRICK + .0025, z + .315), 'steel', skip=('-y',)); return g

def speaker(g):
    """An old wooden box above head height, tipped towards the sofa. Its lead goes to the boombox."""
    w, h, d = .235, .345, .150; m = at(-.33, BRICK + .115, 1.975, math.pi - .10) @ Matrix.Rotation(.05, 4, 'X'); block(g, (w, d, h), m, 'case_wood', .004)
    F = -d / 2; block(g, (w - .030, .006, h - .030), m @ at(0, F - .001, 0), {'-y': 'cloth', '': 'black'}, .002, ('+y',), ('-y',)); revolve(g, [(.013, 0), (.012, .004), (0, .005)], m @ at(.075, F - .003, -.135, 0, math.pi / 2), 'brass', 12)
    block(g, (.05, .09, .09), at(-.33, BRICK + .040, 1.99), 'steel', skip=('-y',))
    tube(g, curve([(-.36, BRICK + .03, 1.84), (-.42, BRICK + .010, 1.62), (-.60, BRICK + .010, 1.44), (-.86, BRICK + .012, 1.42), (-.96, BRICK + .030, 1.33)], 5), .0024, 'cable_pale', 4)

def flyers(g):
    """Two small prints of real shows, taped up. The picture wall has others."""
    for name, W, H, x, z, tilt, up, tape_at in (('flyer_a', .300, .2215, -1.235, .900, .030, (1, -1), ((-1, 1), (1, 1))), ('flyer_b', .216, .270, -.940, .790, -.050, (-1, -1), ((-1, 1), (1, 1), (1, -1)))):
        m = wall(x, z, .0015, tilt); n = 6
        def p(u, v):
            a, b = 2 * u - 1, 2 * v - 1; r = max(0, 1 - ((1 - a * up[0]) * W / 2 + (1 - b * up[1]) * H / 2) / .10); return m @ Vector((a * W / 2, -(.0022 + .0012 * (1 + math.sin(u * 5 + x * 9) * math.sin(v * 4)) + .016 * r * r), b * H / 2))
        for i in range(n):
            for j in range(n): q = [(i / n, j / n), ((i + 1) / n, j / n), ((i + 1) / n, (j + 1) / n), (i / n, (j + 1) / n)]; g.face([p(*c) for c in q], [cell(name, *c) for c in q], lambda c: (0, 1, 0))
        for sx, sy in tape_at:
            t = m @ at(sx * (W / 2 - .008), -.0062, sy * (H / 2 - .006)) @ Matrix.Rotation(sx * sy * .78 + rng.uniform(-.15, .15), 4, 'Y'); q = ((-1, -1), (1, -1), (1, 1), (-1, 1)); g.face([t @ Vector((a * .036, 0, b * .0105)) for a, b in q], [cell('tape_strip', .5 + .45 * a, .5 + .45 * b) for a, b in q], lambda c: (0, 1, 0))

def nail(g, m): revolve(g, [(.0045, 0), (.0045, .003), (0, .004)], m @ at(rx=math.pi / 2), 'steel', 6)
def round_flat(g, m, R, thick, tex, segs, rim='black', warp=0):
    """A disc on the wall, its picture upright. A warped record does not lie flat."""
    p = lambda i, r, y: m @ Vector((r * math.cos(2 * math.pi * i / segs), -y - warp * (r / R) ** 2 * math.sin(4 * math.pi * i / segs + 1), r * math.sin(2 * math.pi * i / segs))); st = lambda i, k: cell(tex, .5 + .5 * k * math.cos(2 * math.pi * i / segs), .5 + .5 * k * math.sin(2 * math.pi * i / segs))
    for i in range(segs):
        j = i + 1; g.face([p(i, 0, thick), p(i, R, thick), p(j, R, thick)], [cell(tex), st(i, 1), st(j, 1)], lambda c: (0, 1, 0)); a = 2 * math.pi * (i + .5) / segs
        g.face([p(i, R, 0), p(j, R, 0), p(j, R, thick), p(i, R, thick)], [cell(rim)] * 4, lambda c, w=m.to_3x3() @ Vector((math.cos(a), 0, math.sin(a))): w)
def flat_things(g):
    """The brick beside the way to the sofa stays clear: nothing here stands out more than 4 cm. A worn dartboard, two warped records, a felt pennant."""
    round_flat(g, wall(.415, 1.500, 0, .06), .225, .034, 'dartboard', 32); m = wall(-.085, 1.395, .006, .5); round_flat(g, m, .150, .002, 'disc_0', 28, warp=.004); nail(g, m @ at(0, -.003, 0)); m = wall(.075, 1.090, .006, -.8); round_flat(g, m, .150, .002, 'disc_1', 28, warp=.005); nail(g, m @ at(0, -.003, 0))
    W, H = .56, .235; m = wall(.640, 1.010, .004, .12); n = 10; p = lambda u, v: m @ Vector(((u - .5) * W, -(.004 + .006 * (1 + math.sin(u * 13)) * (.3 + u) * .6), (v - .5) * H * (1 - .93 * u) - .012 * math.sin(math.pi * u)))
    for i in range(n):
        for j in range(2): q = [(i / n, j / 2), ((i + 1) / n, j / 2), ((i + 1) / n, (j + 1) / 2), (i / n, (j + 1) / 2)]; g.face([p(*c) for c in q], [cell('pennant', *c) for c in q], lambda c: (0, 1, 0))
    for u, v in ((.03, .90), (.03, .10), (.97, .5)): nail(g, Matrix.Translation(p(u, v)) @ Matrix.Rotation(math.pi, 4, 'Z'))

def cables(g):
    x0, z = SHELF[0], SHELF[2]                         # from the boombox round the end of the shelf and behind the set
    tube(g, curve([(-1.17, BRICK + .03, z + .02), (-1.20, BRICK + .010, z - .06), (-1.38, BRICK + .010, z - .20), (-1.42, BRICK + .010, z - .46), (-1.47, BRICK + .012, z - .70), (-1.52, BRICK + .02, STAND - .05)], 5), .0030, 'cable', 4)
    block(g, (.075, .028, .115), at(-1.405, BRICK + .014, .30), 'cable_pale', .004, ('-y',)); tube(g, curve([(-1.405, BRICK + .026, .29), (-1.44, BRICK + .055, .22), (-1.52, BRICK + .04, .20)], 4), .0032, 'cable', 4)

def build():
    materials(); rugs(); g = Geo(); string(g); shelf(g); boombox(g, at(-1.115, BRICK + .108, SHELF[2], math.pi + .05)); tapes(g); aerial(g); speaker(g); flyers(g); flat_things(g); cables(g); g.make('tvc_wall', [PROPS])
    mirror_ball().make('tvc_ball_fittings', [PROPS]); g = Geo(); plant(g); g.make('tvc_plant', [PROPS], smooth=60)
    g = Geo(); lava_lamp(g); lamp = g.make('tvc_lava_lamp', [PROPS]); lamp.visible_shadow = False         # its light is inside it

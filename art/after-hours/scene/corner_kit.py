"""Building blocks of modules/corner_walls.py. Everything lands in one Geo with two slots: the painted sheet (0) and the room's walnut (1).
A piece is built facing its own -Y, standing on z 0, and placed by a matrix. `tex` names a cell of the sheet; None is walnut."""
import json
from .kit import *
from .modules.pool import Geo

A = (os.environ.get('AH_CORNERWALLS') or C + 'gen/cornerwalls-r2') + '/'
CELL = json.load(open(A + 'atlas.json')) if os.path.exists(A + 'atlas.json') else {}
GRAIN = 1.8                                             # metres of walnut in one repeat

def cell(name, u=.5, v=.5):
    """A point in a cell, v upwards."""
    x0, y0, x1, y1 = CELL[name]; return x0 + (x1 - x0) * min(max(u, 0), 1), 1 - (y1 + (y0 - y1) * min(max(v, 0), 1))
def at(x=0, y=0, z=0, rz=0, rx=0, ry=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')

class Kit(Geo):
    def block(s, M, size, tex, front=None, back=None, top=None, bevel=0, skip='', taper=1):
        """A box standing on M. Sides: f(ront) k (back) l r t b; `skip` leaves some out. front, back and top may show a cell of their own, whole.
        `taper` is how wide the top is compared with the foot. bevel cuts the upright and the upper edges."""
        w, d, h = size[0] / 2, size[1] / 2, size[2]; R = M.to_3x3(); long = max(range(3), key=lambda i: size[i]); o = (rng.random(), rng.random()); b = bevel
        q = lambda x, y, z: M @ Vector((x * (1 + (taper - 1) * z / h), y * (1 + (taper - 1) * z / h), z))
        def side(pts, n, pic=None):
            n = Vector(n); i = max(range(3), key=lambda k: abs(n[k])); u, v = [k for k in range(3) if k != i]
            if tex is None and not pic:
                if long == u: u, v = v, u
                uv = [(p[u] / GRAIN + o[0], p[v] / GRAIN + o[1]) for p in pts]; slot = 1
            else:
                lo = [min(p[k] for p in pts) for k in range(3)]; hi = [max(p[k] for p in pts) for k in range(3)]; f = lambda p, k: (p[k] - lo[k]) / ((hi[k] - lo[k]) or 1); m = .06 if not pic else 0
                flip = n.y > .5 or n.x < -.5; su, sv = (1, 1) if pic or tex != 'tolex' else [(hi[k] - lo[k]) / max(hi[u] - lo[u], hi[v] - lo[v]) for k in (u, v)]      # its grain must not be drawn out on a long side
                uv = [cell(pic or tex, m + (1 - 2 * m) * su * (1 - f(p, u) if flip else f(p, u)), m + (1 - 2 * m) * sv * f(p, v)) for p in pts]; slot = 0
            W = R @ n; s.face([q(*p) for p in pts], uv, lambda c: W, slot)
        z1 = h - b; x, y = w - b, d - b
        if 'f' not in skip: side([(-x, -d, 0), (x, -d, 0), (x, -d, z1), (-x, -d, z1)], (0, -1, 0), front)
        if 'k' not in skip: side([(-x, d, 0), (x, d, 0), (x, d, z1), (-x, d, z1)], (0, 1, 0), back)
        if 'l' not in skip: side([(-w, -y, 0), (-w, y, 0), (-w, y, z1), (-w, -y, z1)], (-1, 0, 0))
        if 'r' not in skip: side([(w, -y, 0), (w, y, 0), (w, y, z1), (w, -y, z1)], (1, 0, 0))
        if 't' not in skip: side([(-x, -y, h), (x, -y, h), (x, y, h), (-x, y, h)], (0, 0, 1), top)
        if 'b' not in skip: side([(-x, -d, 0), (x, -d, 0), (w, -y, 0), (w, y, 0), (x, d, 0), (-x, d, 0), (-w, y, 0), (-w, -y, 0)] if b else [(-w, -d, 0), (w, -d, 0), (w, d, 0), (-w, d, 0)], (0, 0, -1))
        if not b: return
        for i, j, k in ((-1, -1, 'fl'), (1, -1, 'fr'), (1, 1, 'kr'), (-1, 1, 'kl')):                       # upright edges, then the ones round the top
            if not any(c in skip for c in k): side([(i * w, j * y, 0), (i * x, j * d, 0), (i * x, j * d, z1), (i * w, j * y, z1)], (i * .71, j * .7, 0))
        if 't' in skip: return
        for i in (-1, 1):
            if 'kf'[i < 0] not in skip: side([(-x, i * d, z1), (x, i * d, z1), (x, i * y, h), (-x, i * y, h)], (0, i * .7, .71))
            if 'rl'[i < 0] not in skip: side([(i * w, -y, z1), (i * w, y, z1), (i * x, y, h), (i * x, -y, h)], (i * .7, 0, .71))
    def turn(s, M, prof, tex, n=12, cap=None, wrap=1):
        """Revolve (radius, z) about M's z. The profile runs so that its left side is outside when it goes up. `cap` shows a cell flat on level faces."""
        zs = [z for _, z in prof]; lo, hi = min(zs), max(zs); R = M.to_3x3(); top = max(r for r, _ in prof)
        P = lambda r, i, z: M @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z))
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            l = math.hypot(r1 - r0, z1 - z0) or 1; nr, nz = (z1 - z0) / l, (r0 - r1) / l; v0, v1 = ((z - lo) / ((hi - lo) or 1) for z in (z0, z1)); level = cap and abs(nz) > .8
            for i in range(n):
                a = 2 * math.pi * (i + .5) / n; W = R @ Vector((nr * math.cos(a), nr * math.sin(a), nz)); u = lambda j: abs((j / n * wrap * 2) % 2 - 1) if wrap != 1 else j / n
                f = lambda r, j: cell(cap, .5 + .5 * r / top * math.cos(2 * math.pi * j / n), .5 + .5 * r / top * math.sin(2 * math.pi * j / n))
                s.face([P(r0, i, z0), P(r0, i + 1, z0), P(r1, i + 1, z1), P(r1, i, z1)], [f(r0, i), f(r0, i + 1), f(r1, i + 1), f(r1, i)] if level else [cell(tex, u(i), v0), cell(tex, u(i + 1), v0), cell(tex, u(i + 1), v1), cell(tex, u(i), v1)], lambda c, W=W: W)
    def rod(s, pts, r, tex, n=6, ends=True, M=None):
        """A rod or cable through points. r is one radius, or one for each point."""
        P = [(M @ Vector(p)) if M else Vector(p) for p in pts]; rad = r if isinstance(r, (list, tuple)) else [r] * len(P); rows = []; e = None
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); e = (e - d * e.dot(d)).normalized() if e else d.orthogonal().normalized(); f = d.cross(e); rows.append([p + (e * math.cos(2 * math.pi * k / n) + f * math.sin(2 * math.pi * k / n)) * rad[i] for k in range(n)])
        for i, (a, b) in enumerate(zip(rows, rows[1:])):
            m = (P[i] + P[i + 1]) / 2
            for k in range(n): j = (k + 1) % n; s.face([a[k], a[j], b[j], b[k]], [cell(tex, k / n, .2), cell(tex, (k + 1) / n, .2), cell(tex, (k + 1) / n, .8), cell(tex, k / n, .8)] if tex else [(k * .02, a[k].z / GRAIN), (k * .02 + .02, a[j].z / GRAIN), (k * .02 + .02, b[j].z / GRAIN), (k * .02, b[k].z / GRAIN)], lambda c, m=m: c - m, 0 if tex else 1)
        if ends:
            for row, d in ((rows[0], P[0] - P[1]), (rows[-1], P[-1] - P[-2])): s.face(row, [cell(tex) if tex else (.3, .3)] * n, lambda c, d=d: d, 0 if tex else 1)
    def sheet(s, pos, tex, nx, ny, want, back=None, thick=.0012):
        """A cloth or paper: pos(u, v) gives its place. `back` is the cell of its other side, for what can be seen from behind."""
        for i in range(nx):
            for j in range(ny):
                q = [(i / nx, j / ny), ((i + 1) / nx, j / ny), ((i + 1) / nx, (j + 1) / ny), (i / nx, (j + 1) / ny)]; p = [Vector(pos(*c)) for c in q]; s.face(p, [cell(tex, *c) for c in q], lambda c: want)
                if back: n = -Vector(want).normalized(); s.face([c + n * thick for c in p], [cell(back, *c) for c in q], lambda c: n)
    def leaf(s, p, d, face, size, tex, width=.40, both=True):
        """A pointed leaf from p along d, folded along its vein and bending down. `both` also gives it an underside."""
        d = Vector(d).normalized(); e = d.cross(Vector(face)).normalized(); n = e.cross(d); w = size * width
        X = lambda a, b, c: p + d * a * size + e * b * w + n * c * size - Vector((0, 0, .22 * size * a * a)); rim = ((.16, .62, .03), (.45, 1, .06), (.76, .62, .02)); mid = [(0, 0, 0), (.30, 0, -.02), (.62, 0, -.03), (1, 0, -.02)]
        for k in (-1, 1):
            R = [(a, b * k, c) for a, b, c in rim]; T = [(mid[0], R[0], mid[1]), (mid[1], R[0], R[1]), (mid[1], R[1], mid[2]), (mid[2], R[1], R[2]), (mid[2], R[2], mid[3])]
            for t in T:
                q = [X(*c) for c in t]; uv = [cell(tex, a, .5 + .5 * b) for a, b, _ in t]; s.face(q, uv, lambda c: n)
                if both: s.face([c - n * .0012 for c in q], uv, lambda c: -n)
def curve(pts, steps=5):
    """Smooth line through the points."""
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1], *P, 2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(steps): t = i / steps; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]
def near(o, side, none):
    """Keep a baked lamp's direct light in this end of the room. Ben approved the arrival view without these lamps, and everything it shows lies
    further towards +Y. Light fades out by the direction it leaves in: nothing from `none` on, as a share of +Y, and whole a little below that. `none`
    is measured: the least share of any lightmap texel that the widest arrival picture can show. What soon meets the
    wall beside the lamp (`side`: -1 or 1, along x) or the floor may lean further that way, or the wall would show the cut."""
    l = o.data; l.use_nodes = True; nt = l.node_tree; e = next(n for n in nt.nodes if n.type == 'EMISSION'); g, v, r = (nt.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange')); r.interpolation_type = 'SMOOTHSTEP'
    def math_(op, a, b): m = nt.nodes.new('ShaderNodeMath'); m.operation = op; [nt.links.new(q, m.inputs[k]) if hasattr(q, 'node') else setattr(m.inputs[k], 'default_value', q) for k, q in enumerate((a, b))]; return m.outputs[0]
    for k, x in (('From Min', none - .35), ('From Max', none), ('To Min', 1), ('To Max', 0)): r.inputs[k].default_value = x
    nt.links.new(g.outputs['Incoming'], v.inputs[0]); wall = math_('MAXIMUM', math_('MULTIPLY', v.outputs['X'], 1.5 * side), 0); floor = math_('MAXIMUM', math_('MULTIPLY', v.outputs['Z'], -.25), 0)
    nt.links.new(math_('SUBTRACT', math_('SUBTRACT', v.outputs['Y'], wall), floor), r.inputs['Value']); nt.links.new(r.outputs['Result'], e.inputs['Strength'])
    l.cycles.max_bounces = 0; return o                                                                 # direct light only: what bounced off the walls here lifted the whole arrival view by 0.6 of 255 levels

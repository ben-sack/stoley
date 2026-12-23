"""Nine posters on the far brick wall and the right wall of the pool room: three framed, the rest pasted, taped or pinned.
The pictures, their sizes and their places in the atlas come from make_posters.py (AH_ASSETS/tex/posters/atlas.png and atlas.json).

The pool camera sees the far wall only between z 0.36, above the table's end rail, and z 1.62, the underside of the bottle shelf. So this wall
hangs lower than eye level.
On a phone the table's lamp covers x 1.95 to 2.85 above z 1.08, so only the street photograph hangs there. The right wall is inside the cue space: nothing there may stand out more than STAND_OFF_RIGHT."""
import json
from ..kit import *
from ..materials import *
from .room_shell import FAR

GROUP = 'posters'
PREVIEW = dict(angle=(-12, 6))
RIGHT = 4.5                                          # inside face of the right wall
STAND_OFF_RIGHT = .008
A = C + 'tex/posters/'
PICTURE_LIGHT = True                                 # a baked lamp over the dark left end. Not a real-time light. See picture_light()
FLYER_LIGHT = os.environ.get('AH_FLYER_LIGHT', '1') == '1'   # the same lamp, weaker, over the two flyers on the right wall. 0 bakes without it

# name: wall, middle along the wall (x, or y on the right wall), middle z, tilt in degrees, how it hangs
HANG = {
    'milton':   ('far', .37, .755, -.6, dict(frame='oak', mat=.030)),
    'london':   ('far', 1.01, 1.080, .5, dict(tape=('tl', 'tr', 'br'), lift={'bl': (.016, .16)})),
    'brooklyn': ('far', 1.60, 1.045, -1.1, dict(tape=('tl', 'tr'), lift={'bl': (.012, .13), 'br': (.018, .17)}, torn='bl')),
    'sound':    ('far', 2.34, .745, .3, dict(lift={'tl': (.013, .11), 'br': (.010, .09)}, torn='tr')),
    'street':   ('far', 2.50, 1.325, .4, dict(frame='black', mat=.040)),
    'bridge':   ('far', 3.18, 1.100, .3, dict(frame='black', mat=0)),
    'pinnacle': ('far', 3.84, 1.030, 1.3, dict(pins=('tl', 'tr', 'bl'), lift={'br': (.020, .20)})),
    'twilight': ('right', 8.12, .960, -.7, dict(tape=('tl', 'tr', 'bl', 'br'))),
    'artique':  ('right', 7.27, .900, 1.0, dict(pins=('tl', 'tr', 'bl', 'br'))),
}
MOULDING, DEPTH, GLASS = .018, .020, .010             # frame: face width, how far it stands out, where the picture sits
SHEET = .0025                                        # paper in front of the wall's flat mesh

class Sheet:
    """One poster as loose polygons in wall coordinates: a to the right, b up, n out of the wall, from the poster's middle."""
    def __init__(self, atlas): self.at = atlas; self.v, self.f, self.uv, self.m = [], [], [], []
    def st(self, name, u, v):
        r = self.at[name]; s0, t0, s1, t1 = r['uv']
        return (s0 + (1 - v) * (s1 - s0), t0 + u * (t1 - t0)) if r['turned'] else (s0 + u * (s1 - s0), t0 + v * (t1 - t0))
    def face(self, pts, uvs, m=0):
        i = len(self.v); self.v += pts; self.f.append(tuple(range(i, i + len(pts)))); self.uv += uvs; self.m.append(m)
    def grid(self, name, pos, nx, ny, u0=lambda v: 0, u1=lambda v: 1, m=0):
        """Shared vertices, so a curl shades smoothly."""
        i = len(self.v); ks = []
        for j in range(ny + 1):
            v = j / ny
            for k in range(nx + 1): u = u0(v) + (u1(v) - u0(v)) * k / nx; self.v.append(pos(u, v)); ks.append(self.st(name, u, v))
        for j in range(ny):
            for k in range(nx):
                q = [j * (nx + 1) + k, j * (nx + 1) + k + 1, (j + 1) * (nx + 1) + k + 1, (j + 1) * (nx + 1) + k]
                self.f.append(tuple(i + x for x in q)); self.uv += [ks[x] for x in q]; self.m.append(m)
    def make(self, name, right, normal, centre, tilt):
        t = math.radians(tilt); R, N, U = Vector(right), Vector(normal), Vector((0, 0, 1)); M = Vector(centre)
        a, b = R * math.cos(t) + U * math.sin(t), U * math.cos(t) - R * math.sin(t)
        me = bpy.data.meshes.new(name); me.from_pydata([M + a * p[0] + b * p[1] + N * p[2] for p in self.v], [], self.f)
        for x in MATERIALS(): me.materials.append(x)
        l = me.uv_layers.new(name='UVMap').data
        for i, c in enumerate(self.uv): l[i].uv = c
        me.polygons.foreach_set('material_index', self.m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35)); me.update()
        return link(bpy.data.objects.new(name, me))

def MATERIALS():
    # paper white is about 80 percent, and one factor dims the whole wall without touching the artwork
    d = dict(col=A + 'atlas.png', color=(.80, .78, .74))
    return mat('poster_paper', rough=.86, **d), mat('poster_glazed', rough=.24, **d)

CORNER = {'tl': (0, 1), 'tr': (1, 1), 'bl': (0, 0), 'br': (1, 0)}

def pasted(g, name, w, h, lift=None, torn=None, tape=(), pins=()):
    """A sheet of paper. lift: corner -> (height, reach) of its curl. torn: a corner that is missing."""
    lift = lift or {}; nx, ny = max(8, round(w / .05)), max(10, round(h / .05)); ph = [rng.uniform(0, 6.28) for _ in range(6)]
    nick = [rng.uniform(-.0011, .0011) for _ in range(ny + 1)], [rng.uniform(-.0011, .0011) for _ in range(ny + 1)]
    rag = [rng.uniform(.75, 1.25) for _ in range(ny + 1)]
    def edge(side):
        def f(v):
            e = nick[side][round(v * ny)] / w
            if torn and CORNER[torn][0] == side:
                d = abs(v - CORNER[torn][1]) * h                             # the tear runs across the corner, a little ragged
                if d < .085: e += (.085 - d) / w * .72 * rag[round(v * ny)]
            return e if side == 0 else 1 - e
        return f
    def out(u, v):
        n = SHEET + .0009 * (1 + math.sin(u * 7 + ph[0]) * math.sin(v * 6 + ph[1]))
        for c, (top, reach) in lift.items():
            cu, cv = CORNER[c]; s = 1 - (abs(u - cu) * w + abs(v - cv) * h) / reach
            if s > 0: n += top * s * s
        return n
    g.grid(name, lambda u, v: ((u - .5) * w, (v - .5) * h, out(u, v)), nx, ny, edge(0), edge(1))
    for c in tape:                                                          # masking tape across the corner, from the paper down to the wall
        cu, cv = CORNER[c]; sx, sy = (1 if cu else -1), (1 if cv else -1); L, W = rng.uniform(.075, .095), .022
        x0, y0 = sx * (w / 2 - .006), sy * (h / 2 - .006); t = math.radians(-45 * sx * sy + rng.uniform(-11, 11)); dx, dy = math.cos(t), math.sin(t)
        def strip(u, v):
            a, b = x0 + dx * (v - .5) * L - dy * (u - .5) * W, y0 + dy * (v - .5) * L + dx * (u - .5) * W
            on = abs(a) < w / 2 and abs(b) < h / 2
            return a, b, SHEET + .0030 if on else .0012
        # u runs across the strip, so its winding is turned over: list the rows from the far end
        g.grid('tape', lambda u, v: strip(1 - u, v), 2, 6)
    for c in pins:
        cu, cv = CORNER[c]; x, y = (cu - .5) * (w - .030), (cv - .5) * (h - .030); z = out(cu, cv); s = g.st('pin', .5, .5)
        ring = [(x + .0052 * math.cos(i * math.pi / 4), y + .0052 * math.sin(i * math.pi / 4)) for i in range(8)]
        for i in range(8):
            p, q = ring[i], ring[(i + 1) % 8]; g.face([(*p, z), (*q, z), (x, y, z + .0042)], [s] * 3)

def framed(g, name, w, h, frame, mat):
    """A picture behind glass in a mitred frame, with a mat of the given width around it."""
    a, b = w / 2, h / 2; uv = lambda n, *c: [g.st(n, *q) for q in c]; full = ((0, 0), (1, 0), (1, 1), (0, 1))
    g.face([(-a, -b, GLASS), (a, -b, GLASS), (a, b, GLASS), (-a, b, GLASS)], uv(name, *full), 1)
    def rim(prof, n, m):
        """Sweep (outwards, height) points round the four sides with mitred corners."""
        for (o0, n0), (o1, n1) in zip(prof, prof[1:]):
            for i in range(4):
                sg = ((-1, -1), (1, -1), (1, 1), (-1, 1)); p, q = sg[i], sg[(i + 1) % 4]
                at = lambda s, o, z: (s[0] * (a + o), s[1] * (b + o), z)
                g.face([at(p, o1, n1), at(q, o1, n1), at(q, o0, n0), at(p, o0, n0)], uv(n, (0, 0), (0, 1), (1, 1), (1, 0)), m)
    if mat: rim([(0, GLASS), (mat, GLASS)], 'mat', 1)
    k = mat; f = MOULDING; rim([(k, GLASS), (k + .002, DEPTH - .003), (k + .005, DEPTH), (k + f - .003, DEPTH), (k + f, DEPTH - .003), (k + f, 0)], frame, 0)

def picture_light(g, name, right, normal, foot, power, aside=0):
    """Black swan-neck sign lamp on the brick, above the pool camera's frame. It uses the atlas, so it costs no draw call."""
    s = g.st('black', .5, .5); foot, out, along = Vector(foot), Vector(normal), Vector(right)
    def tube(pts, rad, n=8):
        rows = []
        for i, p in enumerate(pts):
            d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized(); e = Vector((1, 0, 0)); f = d.cross(e); R = rad[i] if isinstance(rad, list) else rad
            rows.append([tuple(Vector(p) + (e * math.cos(2 * math.pi * k / n) + f * math.sin(2 * math.pi * k / n)) * R) for k in range(n)])
        for p, q in zip(rows, rows[1:]):
            for k in range(n): g.face([p[k], q[k], q[(k + 1) % n], p[(k + 1) % n]], [s] * 4)
    # points are (along the wall, up, out)
    tube([(0, .02, 0), (0, .02, .014)], .035, 12); tube([(0, .02, .014), (0, .02, .0141)], [.035, .001], 12)
    tube([(0, .02, .01), (0, .05, .08), (0, .11, .16), (0, .13, .23), (0, .10, .285), (0, .055, .30)], .008)
    tube([(0, .062, .302), (0, .055, .300), (0, .03, .295), (0, -.05, .27)], [.001, .024, .034, .085], 20); tube([(0, -.05, .27), (0, .025, .293)], [.083, .030], 20)
    light('L_' + name, 'SPOT', foot + out * .28 - Vector((0, 0, .01)), power, .03, WARM, foot + along * aside - Vector((0, 0, 1.05)), 118, .8)
    g.make(name, right, normal, foot, 0)

def build():
    atlas = json.load(open(A + 'atlas.json'))
    for name, (wall, along, z, tilt, how) in HANG.items():
        g = Sheet(atlas); w, h = atlas[name]['size']
        with stream('poster ' + name): (framed if 'frame' in how else pasted)(g, name, w, h, **how)
        if wall == 'right' and max(p[2] for p in g.v) > STAND_OFF_RIGHT: raise ValueError(f'{name} stands {max(p[2] for p in g.v) * 1000:.0f} mm into the cue space')
        g.make('poster_' + name, *(((1, 0, 0), (0, -1, 0), (along, FAR, z)) if wall == 'far' else ((0, -1, 0), (-1, 0, 0), (RIGHT, along, z))), tilt)
    if PICTURE_LIGHT: picture_light(Sheet(atlas), 'poster_lamp', (1, 0, 0), (0, -1, 0), (1.05, FAR, 1.98), 26, -.05)
    # above head height, so it does not take anything from the cue space
    if FLYER_LIGHT: picture_light(Sheet(atlas), 'poster_lamp_right', (0, -1, 0), (-1, 0, 0), (RIGHT, 7.70, 1.98), 16)

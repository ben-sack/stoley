"""Helpers for the DJ console: surfaces that have been touched, printed marks, knobs, planks. Lengths in millimetres, as in stoley01/parts.py, which gives the meshes.

Everything readable is drawn here, from the site's own typeface or stroke by stroke. No photograph, logo file or foreign picture is used anywhere in this folder."""
import os, sys
HERE_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE_))); sys.path.insert(0, os.path.join(os.path.dirname(HERE_), 'stoley01'))
from studio.common import *
from parts import Geo, rrect, circle, fillet, SIDEWAYS, FONTS, MM, shade
import parts

# ------------------------------------------------------------------ surfaces
_R = {}
def real(name, color, rough=.5, metal=0., grain=0, bump=.12, brush=None, smudge=.08, dust=.0, coat=0., spin=0., emit=None, strength=0., clear=0., tint=0.):
    """A surface as hands and air leave it. grain: size of a paint or moulding texture in mm. brush: axis of the brushing. smudge: how far fingers change the roughness.
    dust: share of grey lint on what faces up. spin: turned metal, its lines run round the axis. tint: how much one object differs from the next."""
    if name in _R: return _R[name]
    m = _R[name] = bpy.data.materials.new('dj_' + name); m['look'] = [*map(float, color), float(rough), float(metal), *(float(q * strength) for q in emit or (0, 0, 0))]; m.use_nodes = True; t = m.node_tree;      # look: the same surface as one plain colour, for lite.py
    N, L = t.nodes, t.links.new; b = N['Principled BSDF']; I = b.inputs; m.use_backface_culling = False
    def new(k, **v):
        n = N.new('ShaderNode' + k)
        for a, c in v.items(): n.inputs[a].default_value = c
        return n
    def math_(op, a, b_, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b_)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    c = new('TexCoord').outputs['Object']
    def noise(scale, detail=3, dist=0, src=None): n = new('TexNoise', Scale=scale, Detail=detail, Distortion=dist); L(src or c, n.inputs['Vector']); return n.outputs[0]
    I['Base Color'].default_value = (*color, 1); I['Metallic'].default_value = metal; r = rough; h = None
    if smudge: r = math_('ADD', r, math_('MULTIPLY', math_('SUBTRACT', noise(38, 4, .6), .42), smudge * 1.7)); r = math_('ADD', r, math_('MULTIPLY', math_('SUBTRACT', noise(420, 2), .5), smudge * .8), True)
    if grain: h = noise(1000 / grain, 2)
    if brush is not None:
        s = new('Mapping'); s.inputs['Scale'].default_value = [14 if i == brush else 3200 for i in range(3)]; L(c, s.inputs[0]); h = noise(1, 4, 0, s.outputs[0]); r = math_('ADD', r, math_('MULTIPLY', math_('SUBTRACT', h, .5), .22))
    if h: u = new('Bump', Strength=bump, Distance=.0001); L(h, u.inputs['Height']); L(u.outputs[0], I['Normal'])
    base = None
    if tint: o = N.new('ShaderNodeObjectInfo'); q = new('HueSaturation'); q.inputs['Color'].default_value = (*color, 1); L(math_('ADD', 1 - tint / 2, math_('MULTIPLY', o.outputs['Random'], tint)), q.inputs['Value']); base = q.outputs[0]
    if dust:
        g = N.new('ShaderNodeNewGeometry'); z = N.new('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], z.inputs[0]); k = math_('MULTIPLY', math_('MULTIPLY', math_('SUBTRACT', noise(1500, 1), .56, True), 9, True), math_('SUBTRACT', noise(26, 3), .34, True)); k = math_('MULTIPLY', math_('ADD', math_('MULTIPLY', k, 3.2), .10), math_('MULTIPLY', math_('MAXIMUM', z.outputs[2], 0), dust), True)
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*color, 1); x.inputs[7].default_value = (.36, .33, .29, 1); L(k, x.inputs[0]); base and L(base, x.inputs[6]); base = x.outputs[2]; r = math_('ADD', r, math_('MULTIPLY', k, .5), True)
        if metal: L(math_('MULTIPLY', math_('SUBTRACT', 1, k), metal), I['Metallic'])
    if base: L(base, I['Base Color'])
    if isinstance(r, (int, float)): I['Roughness'].default_value = r
    else: L(math_('MAXIMUM', r, .03), I['Roughness'])
    if coat: I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .06
    if spin: I['Anisotropic'].default_value = spin; a = N.new('ShaderNodeTangent'); a.direction_type = 'UV_MAP'; a.uv_map = 'UVMap'; L(a.outputs[0], I['Tangent'])
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = strength
    if clear: I['Transmission Weight'].default_value = clear; I['IOR'].default_value = 1.45
    return m

def lit(name, color, strength, base=None): return real('lit_' + name, base or tuple(.02 + .22 * c for c in color), .35, smudge=0, emit=color, strength=strength)

INK = real('ink_white', (.62, .62, .60), .55, smudge=0)
INK_GREY = real('ink_grey', (.30, .30, .30), .55, smudge=0)
INK_DARK = real('ink_dark', (.030, .030, .032), .5, smudge=0)
GAP = real('gap', (.004, .004, .004), .9, smudge=0)
SCREW = real('screw', (.035, .035, .037), .38, .8, smudge=.05)
GOLD = real('gold', (.83, .60, .25), .22, 1, smudge=.04)

def join(a, b):
    """Put the points and faces of b into a."""
    k = len(a.v); a.v += b.v; a.f += [[i + k for i in f] for f in b.f]; j = [a.slot(m) for m in b.mats]; a.m += [j[i] for i in b.m]

# ------------------------------------------------------------------ meshes with a direction for turned metal
def around(me, z=2):
    """u runs round the z axis, v outwards: the tangent of turned metal."""
    uv = (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data
    for p in me.polygons:
        a = [math.atan2(me.vertices[me.loops[i].vertex_index].co.y, me.vertices[me.loops[i].vertex_index].co.x) for i in p.loop_indices]; mid = math.atan2(p.center.y, p.center.x)
        for i, q in zip(p.loop_indices, a):
            co = me.vertices[me.loops[i].vertex_index].co
            if co.xy.length < 1e-6: q = mid
            q = mid + (q - mid + math.pi) % (2 * math.pi) - math.pi; uv[i].uv = (q / 2 / math.pi, co.xy.length * 20 + co.z * 20)
    return me

def put(name, geo, M=Matrix(), parent=None, sharp=30, spin=False):
    """M in millimetres; the mesh keeps its own origin."""
    me = geo.mesh(name, sharp, False, None if spin else .25)
    if spin: around(me)
    o = bpy.data.objects.new(name, me); o.parent = parent; o.matrix_local = Matrix.Translation(M.translation * MM) @ M.to_3x3().to_4x4(); COL.objects.link(o); return o

def disc(g, r, m, M=Matrix(), n=48, dip=0, rows=5, r0=.6):
    """A turned face, hollowed by dip: rings, so that the light can run round it."""
    k = len(g.v); j = g.slot(m)
    for a in range(rows + 1):
        q = r0 + (r - r0) * a / rows; g.v += [M @ Vector((x, y, -dip * (1 - (q / r) ** 2))) for x, y in circle(q, n)]
    for a in range(rows):
        for i in range(n): p = (i + 1) % n; g.f.append([k + a * n + i, k + (a + 1) * n + i, k + (a + 1) * n + p, k + a * n + p]); g.m.append(j)
    g.f.append([k + i for i in range(n)]); g.m.append(j)

def flutes(r, n, depth, per=6, turn=0): return [(q * math.cos(a), q * math.sin(a)) for a in (2 * math.pi * i / (n * per) + turn for i in range(n * per)) for q in (r - depth * (.5 + .5 * math.cos(n * (a - turn))) ** 3,)]

def knob(g, x, y, r, h, m, z=0, angle=0, n=12, depth=.55, skirt=None, skirt_m=None, cap=None, line=INK, taper=.90, line_w=1.0, M=Matrix(), line_from=.25):
    """A moulded knob with finger grooves: skirt, body, crown, and the pointer, which runs over the crown and down the side. angle in degrees, 0 to the back, clockwise as seen."""
    T = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(-math.radians(angle), 4, 'Z')
    if skirt: g.turned([(skirt, 0), (skirt, .9), (skirt - .5, 1.5), (r * .98, 1.7)], skirt_m or m, T, 40, False, True)
    f = lambda s, d=1: flutes(r * s, n, depth * d); g.rings([(f(1), .6), (f((1 + taper) / 2), h * .5), (f(taper), h - .9), (f(taper - .035), h - .25), (f(taper - .11, .4), h)], m, T, False, True)
    if cap: disc(g, r * (taper - .14), cap, T @ Matrix.Translation((0, 0, h + .06)), 40, 0)
    if line:
        w = line_w; a, e = r * line_from, r * (taper - .10); g.slab(w, e - a, h - .05, h + .14, line, T, 0.05, .05, 1, 0, (a + e) / 2, False); k = r * 1.0
        g.face([T @ Vector(p) for p in ((-w / 2, k + .12, 1.8), (-w / 2, e, h + .14), (w / 2, e, h + .14), (w / 2, k + .12, 1.8))], line)

def screw(g, x, y, r=2.6, z=0, M=Matrix(), m=None, slot=0.):
    """Countersunk cross-head."""
    T = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(slot, 4, 'Z'); g.turned([(r * 1.18, .03), (r, .03)], GAP, T, 24, False, False); g.turned([(r, .02), (r * .96, .16), (r * .55, .30)], m or SCREW, T, 24, False, True)
    for a in (0, math.pi / 2): g.slab(r * 1.05, r * .22, .30, .33, GAP, T @ Matrix.Rotation(a, 4, 'Z'), .1, .01, 1, 0, 0, False)

# ------------------------------------------------------------------ lettering
_font, _cap, _text = {}, {}, {}
def text(body, cap, font='text', align='CENTER', track=1.0, res=2):
    """Flat lettering in millimetres, baseline at y 0. font: text, condensed or expanded, the site's own typeface."""
    key = (body, round(cap, 3), font, align, track, res)
    if key in _text: return _text[key]
    if font not in _font: _font[font] = bpy.data.fonts.load(FONTS + font + '.woff2')
    def make(t, size):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = _font[font]; c.size = size; c.align_x = align; c.resolution_u = res; c.fill_mode = 'FRONT'; c.space_character = track; o = bpy.data.objects.new('t', c); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); return me
    if font not in _cap: _cap[font] = max(v.co.y for v in make('H', 1).vertices)
    me = make(body, cap / _cap[font])
    if not me or not me.polygons: raise RuntimeError(f'{font} has no letters for {body!r}')
    _text[key] = me; return me

def ell(cx, cy, rx, ry, a0, a1, n=14): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def pen(g, pts, w, m, M=Matrix(), w1=None):
    """A stroke of even width along a line, corners mitred; w1 lets it swell or thin to its end."""
    P = [Vector(p) for p in pts]; n = len(P); A, B = [], []
    for i, p in enumerate(P):
        a = (p - P[i - 1]).normalized() if i else None; b = (P[i + 1] - p).normalized() if i < n - 1 else None; t = ((a or b) + (b or a)).normalized(); q = Vector((-t.y, t.x)); k = 1 / max(.45, q.dot(Vector((-(b or a).y, (b or a).x)))); h = (w + ((w1 or w) - w) * i / (n - 1)) / 2 * k; A.append(p + q * h); B.append(p - q * h)
    for i in range(n - 1): g.face([M @ Vector((*q, 0)) for q in (B[i], B[i + 1], A[i + 1], A[i])], m)
def lens(g, cx, cy, ox, oy, ix, iy, a0, a1, m, M=Matrix(), n=26, dx=0):
    """A bowl whose sides are heavier than its top: outer and inner ellipse, from angle a0 to a1."""
    o, i = ell(cx, cy, ox, oy, a0, a1, n), ell(cx + dx, cy, ix, iy, a0, a1, n)
    for k in range(n): g.face([M @ Vector((*q, 0)) for q in (o[k], o[k + 1], i[k + 1], i[k])], m)
def bar(g, x0, y0, x1, y1, m, M=Matrix()): g.face([M @ Vector((*q, 0)) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], m)

def slab_word(g, cap, m, M=Matrix()):
    """The turntable's name in a wide Egyptian: heavy stems, flat square serifs. Drawn by hand, 6.05 capitals long. Starts at x 0, baseline 0."""
    S = M @ Matrix.Diagonal((cap, cap, cap, 1)); x = 0; s, h, X = .235, .115, .70; ln = lambda *a: bar(g, *a, m, S); rg = lambda *a, **k: lens(g, *a, m, S, **k)
    ln(0, 1 - h, 1.02, 1); ln(0, .72, .10, 1 - h); ln(.92, .72, 1.02, 1 - h); ln(.51 - s / 2, h, .51 + s / 2, 1 - h); ln(.22, 0, .80, h); x = 1.02
    def bowl(x, a0, a1): rg(x + .37, X / 2, .37, X / 2 + .02, .145, X / 2 - .085, a0, a1)
    bowl(x, 0, 328); ln(x + .20, X / 2 - .035, x + .735, X / 2 + .045); x += .755
    bowl(x, 34, 326); ln(x + .56, .43, x + .665, .60); x += .72
    def stem(x, top): ln(x + .09, h, x + .09 + s, top); ln(x, top - h, x + .09, top); ln(x, 0, x + .40, h)
    def arch(x): rg(x + .47, X - .30, .275, .32, .045, .215, 0, 128); ln(x + .745 - s, h, x + .745, X - .30); ln(x + .745 - s - .085, 0, x + .745 + .085, h)
    stem(x, 1.0); arch(x); x += .87; stem(x, X); arch(x); x += .87; stem(x, X); g.face([S @ Vector((*q, 0)) for q in circle(.135, 20, x + .20, .90)], m); x += .43
    bowl(x, 34, 326); ln(x + .56, .43, x + .665, .60); x += .74
    c = x + .30; pen(g, ell(c, .50, .215, .150, 28, 180, 10) + [(c - .10, .395), (c + .10, .315)] + ell(c, .205, .215, .150, 0, -152, 10)[0:], .135, m, S); ln(x + .47, .47, x + .565, .70); ln(x + .02, 0, x + .115, .235)
SLAB_LONG = 6.02

def player_word(g, cap, m, M=Matrix()):
    """The players' name: wide, slanted, round-shouldered strokes of one weight; its i has no dot and its j hangs. Drawn by hand, 9.4 capitals long, middle at x 0."""
    S = M @ Matrix.Diagonal((cap * 1.5, cap, cap, 1)) @ Matrix(((1, .19, 0, -3.20), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); w = .19; H, X = 1 - w / 2, .60; y = X / 2; q = lambda pts, w=w, w1=None: pen(g, pts, w, m, S, w1)
    q([(.11, 0), (.11, .56)] + ell(.41, .56, .30, H - .56, 180, 90, 8)[1:] + ell(.60, .655, .25, H - .655, 90, -90, 14) + [(.36, .655 - (H - .655))])
    q([(1.08, 0), (1.08, X)])
    lens(g, 1.62, y, .37, y + .02, .20, y - .15, 0, 360, m, S, 36)
    q([(2.12, 0), (2.12, X)]); q([(2.12, X - .28)] + ell(2.36, X - .28, .24, .28 - w / 2, 180, 0, 14)[1:] + [(2.60, 0)])
    for x in (3.08, 3.86): lens(g, x, y, .37, y + .02, .20, y - .13, 2, 316, m, S, 32); bar(g, x - .24, y - .035, x + .368, y + .055, m, S)
    q([(4.36, 0), (4.36, X)]); q([(4.36, X - .28)] + ell(4.60, X - .28, .24, .28 - w / 2, 180, 90, 10)[1:] + [(4.78, X - w / 2)])
    q([(5.18, 0), (5.18, 1)]); q([(5.12, H)] + ell(5.42, .5, .40, H - .5, 90, -90, 18) + [(5.12, w / 2)])
    q([(6.10, X)] + ell(5.92, -.06, .18, .17, 0, -90, 8) + [(5.76, -.23)]); bar(g, 5.93, X - .14, 6.10, X, m, S)

def meet(g, x0, y0, x1, y1, w, m, z=.04, M=Matrix()):
    a, b = Vector((x0, y0)), Vector((x1, y1)); d = (b - a).normalized(); q = Vector((-d.y, d.x)) * w / 2; g.face([M @ Vector((*p, z)) for p in (a - q, b - q, b + q, a + q)], m)

# ------------------------------------------------------------------ a panel, drawn from a plan in picture points
class Panel:
    """A flat face with its controls. Positions are read off a plan of k points per millimetre whose x runs right and y down; o is the plan's point at the origin."""
    def __init__(s, k, o, M=Matrix(), squeeze=1.0): s.k, s.o, s.M, s.q = k, o, M, squeeze; s.g = Geo(); s.ink = Geo()
    def at(s, x, y): return ((x - s.o[0]) / s.k, (s.o[1] - y) / s.k * s.q)
    def T(s, x, y, z=0): a, b = s.at(x, y); return s.M @ Matrix.Translation((a, b, z))
    def box(s, x0, y0, x1, y1, z0, z1, m, r=.6, bev=.25, n=2, g=None):
        a, b = s.at(x0, y1), s.at(x1, y0); (g or s.g).slab(b[0] - a[0], b[1] - a[1], z0, z1, m, s.M, r, bev, n, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, False)
    def frame(s, x0, y0, x1, y1, w, m, z=.05, r=.8, n=3, g=None):
        """A printed or lit outline w mm wide."""
        a, b = s.at(x0, y1), s.at(x1, y0); W, H, cx, cy = b[0] - a[0], b[1] - a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; (g or s.ink).rings([(rrect(W, H, r, n, cx, cy), z), (rrect(W - 2 * w, H - 2 * w, max(.05, r - w), n, cx, cy), z)], m, s.M, False, False)
    def fill(s, x0, y0, x1, y1, m, z=.04, r=.4, g=None):
        a, b = s.at(x0, y1), s.at(x1, y0); (g or s.ink).face([s.M @ Vector((*p, z)) for p in rrect(b[0] - a[0], b[1] - a[1], r, 2, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], m)
    def text(s, x, y, body, cap=2.2, m=INK, align='CENTER', font='text', z=.05, track=1.02, g=None):
        """x, y: the middle of the line; with align LEFT or RIGHT its end."""
        (g or s.ink).add(text(body, cap, font, align, track), m, s.T(x, y, z) @ Matrix.Translation((0, -cap / 2, 0)))
    def line(s, *p, w=.3, m=INK, z=.04, g=None):
        for a, b in zip(p, p[1:]): (lambda u, v: meet(g or s.ink, *u, *v, w, m, z, s.M))(s.at(*a), s.at(*b))
    def dot(s, x, y, r, m=INK, z=.04, n=14, g=None): (g or s.ink).face([s.T(x, y, z) @ Vector((*p, 0)) for p in circle(r, n)], m)
    def ring(s, x, y, r1, r0, m, z=.05, n=48, a0=0, a1=360, g=None): lens(g or s.ink, 0, 0, r1, r1, r0, r0, a0, a1, m, s.T(x, y, z), n)
    def turned(s, x, y, prof, m, n=32, g=None): (g or s.g).turned(prof, m, s.T(x, y), n, False, True)
    def tri(s, x, y, w, h, m, way=1, z=.05, g=None): a = w / 2 * way; (g or s.ink).face([s.T(x, y, z) @ Vector(p) for p in ((((-a, -h / 2, 0), (a, 0, 0), (-a, h / 2, 0))[::way]))], m)
    def scale(s, x, y, r, m=INK, n=11, size=.35, span=300, dots=True):
        """The marks round a knob."""
        for i in range(n):
            a = math.radians(-span / 2 + span * i / (n - 1)); u, v = math.sin(a), math.cos(a)
            if dots and 0 < i < n - 1 and i != (n - 1) / 2: s.ink.face([s.T(x, y, .04) @ Vector((u * r + p, v * r + q, 0)) for p, q in circle(size, 8)], m)
            else: meet(s.ink, u * (r - .3), v * (r - .3), u * (r + 1.3), v * (r + 1.3), .32, m, .04, s.T(x, y))

# ------------------------------------------------------------------ solid wood
_W = {}
def timber(kind):
    """Long grain and end grain of one wood. Every plank takes its own piece of the scan and its own tone."""
    if kind in _W: return _W[kind]
    tex, tone, sat, end, ring = {'oak': (S + 'oak_veneer_01', (.98, .865, .72), .86, (.37, .245, .135), (.215, .130, .066)), 'walnut': ('walnut_veneer', (.60, .55, .54), 1.0, (.130, .072, .044), (.060, .032, .020))}[kind]
    m = bpy.data.materials.new('dj_' + kind); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; I = b.inputs; D = C + f'tex/{tex}/'
    def image(f, data): n = N.new('ShaderNodeTexImage'); n.image = img(D + f, data); return n.outputs[0]
    o = N.new('ShaderNodeObjectInfo'); mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1; L(image('diffuse.jpg', False), mul.inputs[6]); mul.inputs[7].default_value = (*tone, 1); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; L(mul.outputs[2], hs.inputs['Color'])
    v = N.new('ShaderNodeMapRange'); v.inputs['To Min'].default_value, v.inputs['To Max'].default_value = .84, 1.13; L(o.outputs['Random'], v.inputs[0]); L(v.outputs[0], hs.inputs['Value']); L(hs.outputs[0], I['Base Color'])
    c = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 16; n.inputs['Detail'].default_value = 5; L(c.outputs['Object'], n.inputs[0]); s = N.new('ShaderNodeSeparateColor'); L(image('arm.jpg', True), s.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = -.10, .10; L(n.outputs[0], r.inputs[0]); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; L(s.outputs[1], a.inputs[0]); a.inputs[1].default_value = .72; L(r.outputs[0], a.inputs[2]); L(a.outputs[0], I['Roughness'])      # oiled: fingers and cloths leave it uneven
    q = N.new('ShaderNodeNormalMap'); q.inputs[0].default_value = .5; L(image('nor_gl.jpg', True), q.inputs[1]); L(q.outputs[0], I['Normal']); I['Specular IOR Level'].default_value = .42
    e = bpy.data.materials.new('dj_' + kind + '_end'); e.use_nodes = True; t = e.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs; c = N.new('ShaderNodeTexCoord'); o = N.new('ShaderNodeObjectInfo'); p = N.new('ShaderNodeVectorMath'); p.operation = 'MULTIPLY_ADD'; L(o.outputs['Random'], p.inputs[0]); p.inputs[1].default_value = (.05, .05, .05); L(c.outputs['Object'], p.inputs[2]); off = N.new('ShaderNodeVectorMath'); off.inputs[1].default_value = (.05, .05, .09); L(p.outputs[0], off.inputs[0])
    w = N.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'SPHERICAL'; w.wave_profile = 'SAW'; w.inputs['Scale'].default_value = 105; w.inputs['Distortion'].default_value = 1.8; w.inputs['Detail'].default_value = 3; w.inputs['Detail Scale'].default_value = .6; L(off.outputs[0], w.inputs[0]); v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 2600; L(off.outputs[0], v.inputs['Vector']); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.use_clamp = True; L(v.outputs[0], k.inputs[0]); k.inputs[1].default_value = -.9; L(w.outputs[1], k.inputs[2])
    x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L(k.outputs[0], x.inputs[0]); x.inputs[6].default_value = (*end, 1); x.inputs[7].default_value = (*ring, 1); L(x.outputs[2], I['Base Color']); I['Roughness'].default_value = .62; u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .25; u.inputs['Distance'].default_value = .0002; L(v.outputs[0], u.inputs['Height']); L(u.outputs[0], I['Normal'])
    _W[kind] = (m, e); return _W[kind]

def oak(grain, end=False):
    """Plain oak as a solid, not a picture: growth rings round a heart that lies beside the board, so its lines run straight along it, close and quiet, and the end shows the same rings and pores cut across.
    It is laid out in the room, so that pieces of one long board go on behind a cut-out. The object's colour carries the board's own number."""
    key = ('oak', grain, end)
    if key in _W: return _W[key]
    m = _W[key] = bpy.data.materials.new('dj_oak_' + grain + ('_end' if end else '')); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs
    def math_(op, a, b=0., c=None, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b, c)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    mul = lambda a, b: math_('MULTIPLY', a, b); add = lambda a, b: math_('ADD', a, b)
    def vec(*v):
        n = N.new('ShaderNodeCombineXYZ')
        for i, q in enumerate(v): L(q, n.inputs[i])
        return n.outputs[0]
    def noise(v, detail=2): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; L(v, n.inputs['Vector']); return n.outputs[0]
    def line(w, detail=1): n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '1D'; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; L(w, n.inputs['W']); return n.outputs[0]
    g = N.new('ShaderNodeNewGeometry'); x = N.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], x.inputs[0]); i = 'xyz'.index(grain); A, P, Q = (x.outputs[k] for k in (i, *(k for k in range(3) if k != i)))
    o = N.new('ShaderNodeObjectInfo'); c = N.new('ShaderNodeSeparateColor'); L(o.outputs['Color'], c.inputs[0]); R, R2 = c.outputs[0], c.outputs[1]; A = add(A, mul(R, 37.0)); P, Q = add(P, mul(R2, 3.0)), add(Q, mul(R, 5.0))
    # the heart: far enough away for straight lines, at a slant to both faces
    hp, hq = math_('SUBTRACT', math_('FLOORED_MODULO', P, .30), -.24), math_('SUBTRACT', math_('FLOORED_MODULO', Q, .30), -.26); r = math_('SQRT', add(mul(hp, hp), mul(hq, hq)))
    r = add(r, mul(math_('SUBTRACT', noise(vec(mul(A, .9), mul(P, 3.), mul(Q, 3.)), 2), .5), .011)); r = add(r, mul(math_('SUBTRACT', noise(vec(mul(A, 5.), mul(P, 25.), mul(Q, 25.)), 2), .5), .0011))
    fine, year, broad = line(mul(r, 780.)), line(mul(r, 190.)), line(mul(r, 24.)); v = add(add(mul(fine, .42), mul(year, .36)), mul(broad, .34)); k = N.new('ShaderNodeMapRange'); k.inputs['From Min'].default_value, k.inputs['From Max'].default_value = .40, .74; L(v, k.inputs[0])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[6].default_value = (.318, .200, .102, 1); mix.inputs[7].default_value = (.505, .345, .193, 1); L(k.outputs[0], mix.inputs[0])
    pores = noise(vec(mul(A, 150.), mul(P, 3000.), mul(Q, 3000.)), 1); d = N.new('ShaderNodeMapRange'); d.inputs['From Min'].default_value, d.inputs['From Max'].default_value = .585, .72; L(pores, d.inputs[0]); dark = mul(d.outputs[0], math_('SUBTRACT', 1.0, mul(fine, .8))); tone = math_('SUBTRACT', add(.955, mul(R2, .09)), mul(dark, .50)); tone = mul(tone, .66) if end else tone
    h = N.new('ShaderNodeHueSaturation'); L(mix.outputs[2], h.inputs['Color']); L(tone, h.inputs['Value']); L(h.outputs[0], I['Base Color']); L(add(add(.40, mul(noise(vec(mul(A, 14.), mul(P, 18.), mul(Q, 18.)), 4), .14)), mul(dark, .2)), I['Roughness']); I['Specular IOR Level'].default_value = .40
    u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .30; u.inputs['Distance'].default_value = .00012; u.invert = True; L(dark, u.inputs['Height']); L(u.outputs[0], I['Normal']); return m

_board = {}
def plank(name, lo, hi, kind, grain='x', ease=.0008, seg=2, scale=1.5, board=None):
    """One solid piece from corner lo to corner hi, in metres, edges eased. What lies across the grain shows end grain. board: pieces with the same name are cut from one board."""
    size = [b - a for a, b in zip(lo, hi)]; mid = [(a + b) / 2 for a, b in zip(lo, hi)]; long, end = (oak(grain), oak(grain, True)) if kind == 'oak' else timber(kind); o = box(name, size, mid, long, min(ease, min(size) * .4), seg, scale=scale, grain=grain); o.data.materials.append(end); g = 'xyz'.index(grain); n = _board.setdefault(board or name, len(_board) + 1); o.color = ((n * .6180) % 1, (n * .7549) % 1, 0, 1)
    for p in o.data.polygons:
        if abs(p.normal[g]) > .8: p.material_index = 1
    return o

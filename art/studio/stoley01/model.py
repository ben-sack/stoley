"""STOLEY-01 (working label): a four-track, 16-step rhythm workstation of our own. Fictional: no maker's product, no claim that it is his.

  import sys; sys.path.insert(0, '<repo>/art/studio/stoley01'); import model
  root = model.build()                     # brushed aluminium, as chosen; build('charcoal') is the other finish. Returns the empty `stoley01`: place and turn that

440 x 290 x 75 mm. Origin at the centre of its underside (the feet stand on z 0), front to -Y, metres. Names, axes and travel: NODES.md.
Four tracks are four steps; the end plates draw the staircase. Drawn in millimetres, parts.py writes metres."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *

TRACKS = ('KICK', 'HAT', 'CLAP', 'BASS')
PATTERN = ('x...x...x...x...', '..x...x...x...xx', '....x.......x...', 'x..x...x..x...x.')      # a plain house beat, only to show the lights
PAD, PRESS, WELL = (15.6, 21, 3.9), 3.3, .6                                          # width, depth, height above the step; travel; gap to the dark well around it
X = [-102.7 + 18.6 * i + 5 * (i // 4) for i in range(16)]                          # middle of each pad. Marked in fours by a gap
BAR = [sum(X[k:k + 4]) / 4 for k in (0, 4, 8, 12)]                                 # middle of each group of four
LEFT, KNOB_X, MUTE_X = -207, -158, -132
TILT, RISE, TREAD = 5, 6.3, 32.5
BPM, SWING = (60, 180), (50, 75)                                                   # what the scales of TEMPO and SWING run over
SCREEN = (69, 23)                                                                  # the lit rectangle of the display, 3 to 1
SWEEP = 140                                                                        # knobs turn this far to either side of the middle


# ------------------------------------------------------------------ the profile, and the planes the controls sit on
def frame(y, z, tilt, x=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
def profile():
    t = math.tan(math.radians(TILT)); y, z = -144, 15.5; F = {'deck': frame(y, z, TILT)}; P = [(-144, 9, 2), (y, z, 3)]
    y, z = -83, z + 61 * t; P.append((y, z, .8))
    for k in (3, 2, 1, 0): P.append((y + .8, z + RISE, 2.1)); F[k] = frame(y + .8, z + RISE, TILT); z += RISE + (TREAD - .8) * t; y += TREAD; P.append((y, z, .8))
    a = math.degrees(math.atan2(74 - z, 48)); F['panel'] = frame(y, z, a); F['hood'] = frame(y + 48, 74, 0)
    return P + [(y + 48, 74, 3), (144, 74, 2), (144, 68, 1.5), (133, 65, 1), (133, 9, 1), (128, 5, 1), (-139, 5, 1)], F
P, F = profile()
BACK = Matrix(((-1, 0, 0, 0), (0, 0, 1, 133), (0, 1, 0, 0), (0, 0, 0, 1)))          # x to the left as seen from the front, y up, z out of the back
def on(f, x, y, z=0): return F[f] @ Matrix.Translation((x, y, z))


# ------------------------------------------------------------------ materials
_M = {}
def material(name, color, rough=.5, metal=0, grain=None, bump=0, brush=None, emit=None, soft=0, coat=0):
    """grain: size of a fine powder-coat texture in mm. brush: axis the metal was brushed along."""
    if name in _M: return _M[name]
    m = _M[name] = bpy.data.materials.new('s01_' + name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; I = b.inputs; new = nt.nodes.new; join = nt.links.new
    I['Base Color'].default_value = (*color, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    if coat: I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .04
    if soft: I['Subsurface Weight'].default_value = soft; I['Subsurface Radius'].default_value = (1, .6, .35); I['Subsurface Scale'].default_value = .0025
    if grain or brush:
        c = new('ShaderNodeTexCoord'); s = new('ShaderNodeMapping'); n = new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = 5; n.inputs['Scale'].default_value = 1
        s.inputs['Scale'].default_value = [9 if i == brush else 2600 for i in range(3)] if brush is not None else (1000 / grain,) * 3
        join(c.outputs['Object'], s.inputs[0]); join(s.outputs[0], n.inputs['Vector']); u = new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .0001; join(n.outputs[0], u.inputs['Height']); join(u.outputs[0], I['Normal'])
        r = new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough - .1; r.inputs['To Max'].default_value = rough + .1; join(n.outputs[0], r.inputs[0]); join(r.outputs[0], I['Roughness'])
    if emit:                                                                       # one lamp under the middle of the pad: the edges are darker
        hot, low, col = emit; I['Emission Color'].default_value = (*col, 1); c = new('ShaderNodeTexCoord'); l = new('ShaderNodeVectorMath'); l.operation = 'LENGTH'; r = new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        for k, v in (('From Min', .001), ('From Max', .0125), ('To Min', hot), ('To Max', low)): r.inputs[k].default_value = v
        join(c.outputs['Object'], l.inputs[0]); join(l.outputs['Value'], r.inputs[0]); join(r.outputs[0], I['Emission Strength'])
    return m

CREAM, INK, RED, AMBER = (.80, .72, .585), (.018, .017, .016), (.56, .035, .018), (1, .27, .010)
LOOKS = dict(off=(CREAM, (0, 0, 0), 0), on=((.80, .15, .006), AMBER, 1.9), playing=((.9, .32, .04), (1, .36, .05), 5.5), muted=((.5, .03, .015), (1, .05, .015), 3.5))      # of a pad or mute: colour, colour of its light, strength in the middle
EDGE = .32                                                                         # the light at the edge of a pad, as a share of the middle
def finish(name):
    # the aluminium is dull enough that the sun does not turn it white
    alu = dict(color=(.47, .463, .448), rough=.48, metal=1, bump=.35); coal = dict(color=(.038, .037, .036), rough=.47, grain=.35, bump=.35)
    inside = material('inside', (.008, .008, .008), .8); lit = {k: material(n, LOOKS[l][0], .5, emit=(LOOKS[l][2], LOOKS[l][2] * EDGE, LOOKS[l][1])) for k, n, l in (('on', 'pad_on', 'on'), ('play', 'pad_playing', 'playing'), ('muted', 'mute_on', 'muted'))}
    same = dict(lit, inside=inside, glass=material('glass', (.004, .004, .005), .12, coat=1), amber=material('amber', (0, 0, 0), .5, emit=(3.2, 3.2, (1, .40, .05))), dim=material('amber_dim', (0, 0, 0), .5, emit=(.35, .35, (1, .40, .05))),
                red=material('play_red', RED, .45, soft=.1), dark=material('stop_dark', (.030, .029, .028), .5), cream=material('print_cream', CREAM, .6), steel=material('steel', (.55, .54, .52), .3, 1), rubber=material('rubber', (.015, .015, .015), .8), shell=material('knob_dark', (.022, .021, .021), .42))
    turned = material('turned', (.70, .69, .665), .37, 1)
    if name == 'alu': return dict(same, body=material('alu_x', brush=0, **alu), plate=material('coal', **coal), pad=material('pad_cream', CREAM, .55, soft=.25), ink=material('print_ink', INK, .6), grip=same['shell'], cap=turned, mark=same['cream'], line=same['cream'])
    return dict(same, body=material('coal', **coal), plate=material('alu_y', brush=1, **alu), pad=material('pad_stone', (.33, .31, .275), .58, soft=.15), ink=same['cream'], grip=turned, cap=turned, mark=material('print_ink', INK, .6), line=material('print_ink', INK, .6))


# ------------------------------------------------------------------ parts that are used more than once
def pad(m, ridge=False):
    """Silicone, slightly crowned. The first pad of every four has a moulded bar that a finger can find."""
    w, d, h = PAD; g = Geo(); R = lambda i: rrect(w - 2 * i, d - 2 * i, 2.4 - i * .6, 3)
    g.rings([(R(0), -4), (R(0), h - 1.05), (R(.3), h - .35), (R(1.05), h)], m, bottom=False)
    if ridge: g.slab(6, 1.5, h - .1, h + .6, m, Matrix(), .74, .3, 1, 0, -6.2, False)
    return g.mesh('pad_first' if ridge else 'pad', 60, uv=.05)
def knob(c, r, h, teeth, cap=False):
    """Plain skirt, knurled band, smooth collar with a chamfer and a dished top, and one line over top and side."""
    g = Geo(); n = 24 if r < 10 else 36 if r < 15 else 56; k = lambda a: knurl(a, .42 if r < 10 else .55, teeth); a, b = c['grip'], c['cap'] if cap else c['grip']
    g.turned([(r + 1.2, .4), (r + 1.2, 1.6), (r + .8, 2), (r - .6, 2.1)], a, n=n, top=False)
    g.rings([(k(r), 2.05), (k(r), h - 2.7), (k(r - .3), h - 2.35)], a, bottom=False)
    g.turned([(r - .35, h - 2.8), (r - .35, h - .8), (r - 1.1, h), (r - 1.9, h - .3)], b, n=n)
    w = 1.0 if r < 10 else 1.5; g.slab(w, r * .62, h - .4, h + .06, c['line'] if not cap else c['mark2'], Matrix(), w * .4, .05, 1, 0, r - 1.6 - r * .31, False)
    g.slab(w, .5, 3, h - 1.2, c['line'], Matrix(), .01, .05, 0, 0, r - .05, False); return g.mesh(f'knob_{round(r * 2)}', 30, uv=.05)
def screw(g, c, M, r=3):
    g.turned([(r, 0), (r, .7), (r * .8, 1.25), (r * .55, 1.4)], c['steel'], M, 10, top=False); g.rings([(circle(r * .55, 10), 1.4), (circle(r * .5, 10), .7)], [c['inside']] * 3, M, False)
def jack(g, c, x, z, r=5.6, hole=3.2): g.turned([(r + 1.2, 0), (r + 1.2, .8), (r, 1.1), (r, 2.7), (r - .3, 3), (hole, 3), (hole, 1)], [c['steel']] * 7 + [c['inside']], BACK @ Matrix.Translation((x, z, 0)), 12)


# ------------------------------------------------------------------ build
def solid(g, poly, half, bev, m, n=4):
    """The profile, bevelled at both ends. poly runs clockwise as written above, so it is turned round here."""
    q = poly[::-1]; o, i = fillet(q, n), fillet(grow(q, -bev), n); g.rings([(i, -half), (o, bev - half), (o, half - bev), (i, half)], m, SIDEWAYS)

def chassis(c):
    g = Geo(); solid(g, P, 214.6, .3, c['body']); body = g.mesh('chassis', uv=0); h = Geo(); D, B = c['inside'], c['body']
    def hole(M, w, d, r, gap=.45, deep=5, n=3): h.rings([(rrect(w + 2 * gap, d + 2 * gap, r + gap, n), -deep), (rrect(w + 2 * gap, d + 2 * gap, r + gap, n), -.35), (rrect(w + 2 * gap + .7, d + 2 * gap + .7, r + gap + .35, n), 0), (rrect(w + 2 * gap + .7, d + 2 * gap + .7, r + gap + .35, n), 2)], [D, D, B, B, B], M)
    for k in range(4):
        for x in X: hole(on(k, x, 15.5), PAD[0], PAD[1], 2.4, WELL, n=2)
        hole(on(k, MUTE_X, 15.5), 10, 10, 5, n=4)
    for x, w in ((-180, 54), (-130.5, 37)): hole(on('deck', x, 33), w, 29, 3)
    hole(on('panel', BAR[3], 32.5), 71.4, 25, 1.6, .25, 3)
    for i in range(15): hole(on('hood', -204.5 + i * 5.2, 24), 1.6, 24, .8, 0, 4, 1)
    me = cut(body, h.mesh('tool', uv=0)); bm = bmesh.new(); bm.from_mesh(me); dark = [i for i, m in enumerate(me.materials) if m == D][0]; row = F[0].to_3x3() @ Vector((0, 0, 1))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == dark and f.normal.dot(row) > .9999 and f.calc_center_median().y < F[0].translation.y * MM + .032], context='FACES')
    for k in range(4):
        f = bm.faces.new([bm.verts.new(on(k, x, y, -5).translation * MM) for x, y in ((MUTE_X - 6, 4), (X[-1] + 9, 4), (X[-1] + 9, 27), (MUTE_X - 6, 27))]); f.material_index = dark
    f = bm.faces.new([bm.verts.new(on('deck', x, y, -5).translation * MM) for x, y in ((-208, 18), (-111, 18), (-111, 48), (-208, 48))]); f.material_index = dark
    bm.to_mesh(me); bm.free(); return shade(me, 24, True)

def lettering(c):
    """Everything printed on the metal, as one mesh .08 mm above it."""
    g = Geo(); ink = c['ink']; t = lambda s, cap, M, **k: g.add(text(s, cap, **k), ink, M @ Matrix.Translation((0, 0, .08)))
    for k, n in enumerate(TRACKS): t(n, 4.1, on(k, LEFT, 13.4), align='LEFT'); dots(g, ink, on(k, KNOB_X, 15.5), 7, 5, .9)
    for i in (0, 4, 8, 12): t(str(i + 1), 5, on('panel', X[i], 7.6), res=3)               # the first of every four, as on the pads
    t('LEVEL', 3.3, on('panel', KNOB_X, 7.6)); t('MUTE', 3.3, on('panel', MUTE_X + 1, 7.6))
    t('STOLEY-01', 8.2, on('panel', LEFT, 35), align='LEFT', res=4); t('Four-track rhythm workstation', 4.5, on('panel', LEFT + .3, 25.2), font='text', align='LEFT', res=1)
    for n, x, r, y in KNOBS: t(n, 3.3, on('deck', x, 6.4)); dots(g, ink, on('deck', x, y), r, 11, 1.2)
    for n, x in BACKSIDE: t(n, 2.5, BACK @ Matrix.Translation((x, 23, 0)), res=1)
    return g.mesh('lettering', uv=.25)
def dots(g, ink, M, r, n, w):
    """Scale round a knob: strokes, longer at both ends and in the middle."""
    for i in range(n):
        a = math.radians(-SWEEP + 2 * SWEEP * i / (n - 1)); l = (3.2 if i in (0, n // 2, n - 1) else 1.9) * (1 if r > 10 else .62); g.face([M @ Matrix.Rotation(-a, 4, 'Z') @ Vector(p) for p in ((-w * .28, r + 2.9, .08), (w * .28, r + 2.9, .08), (w * .28, r + 2.9 + l, .08), (-w * .28, r + 2.9 + l, .08))], ink)

KNOBS = (('TEMPO', BAR[1], 19, 35), ('SWING', BAR[2], 12, 35), ('LEVEL', BAR[3], 12, 35))
BACKSIDE = (('POWER', -190), ('9 V DC', -160), ('USB', -130), ('SYNC', -20), ('PHONES', 30), ('RIGHT', 80), ('LEFT', 110))

def back(c):
    g = Geo(); at_ = lambda x: BACK @ Matrix.Translation((x, 40, 0)); V = {n: x for n, x in BACKSIDE}
    for n in ('SYNC', 'PHONES', 'RIGHT', 'LEFT'): jack(g, c, V[n], 40)
    jack(g, c, V['9 V DC'], 40, 5, 2.8); g.slab(22, 14, 0, 1.2, c['shell'], at_(V['POWER']), 1.5, .4); g.slab(17, 9, 1.2, 2.6, c['rubber'], at_(V['POWER']) @ Matrix.Rotation(.12, 4, 'Y'), 1, .3)
    g.slab(11.5, 5.6, 0, 1, c['steel'], at_(V['USB']), 2.8, .3, 5); g.slab(9, 3.2, .9, 1.05, c['inside'], at_(V['USB']), 1.6, .05, 5)
    for x in (-206, 206):
        for z in (14, 58): screw(g, c, BACK @ Matrix.Translation((x, z, 0)), 2.2)
    return g.mesh('sockets', uv=.1)

def sides(c):
    g = Geo()
    for s in (-1, 1):
        q = Geo(); solid(q, grow(P[::-1], 1)[::-1], 1.8, .7, c['plate'], 2); k = len(g.v); g.v += [v + Vector((s * 216.8, 0, 0)) for v in q.v]; g.f += [[k + i for i in f] for f in q.f]; g.m += [g.slot(c['plate'])] * len(q.f)
        for y, z in ((-128, 12.5), (-62, 17), (4, 22), (70, 22), (122, 16), (118, 62)): screw(g, c, Matrix.Translation((s * 218.6, y, z)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y'))
    return g.mesh('end_plates', 24, True)

def readout(c, tempo, swing, step):
    """What the display shows, drawn. The site draws the same on a canvas."""
    g = Geo(); a = c['amber']; T = lambda s, cap, x, y, **k: g.add(text(s, cap, **k), a, Matrix.Translation((x, y, 0)))
    T('BPM', 2.4, -32, 7.6, align='LEFT'); T('SWING', 2.4, 32, 7.6, align='RIGHT'); T(tempo, 8.6, -32.3, -4.6, align='LEFT', res=3); T(swing, 5.4, 32, -4.6, align='RIGHT', res=3)
    for i in range(16): w, h = 1.3, .9 if i % 4 else 1.3; x = -30.7 + i * 4.093; g.face([Vector((x + u * w, -8.8 + v * h, 0)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], a if i == step else c['dim'])
    return g.mesh('display_demo', uv=0)
def display(c, root, tempo, swing, step):
    """`display_glass` is fixed. `display` is one plain rectangle on it, texture coordinates 0 to 1, 3 to 1. `display_demo` is drawn contents for pictures and is not exported."""
    M = on('panel', BAR[3], 32.5); g = Geo(); g.slab(71.4, 25, -2.4, -.15, c['glass'], Matrix(), 1.6, .2, 3, bottom=False); node('display_glass', g.mesh('display_glass', uv=0), M, root)
    w, h = SCREEN; g = Geo(); g.face([Vector((x * w / 2, y * h / 2, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], c['glass']); me = g.mesh('display', uv=0); uv = me.uv_layers.new(name='UVMap').data
    for l, q in zip(uv, ((0, 0), (1, 0), (1, 1), (0, 1))): l.uv = q
    D = node('display', me, M @ Matrix.Translation((0, 0, -.07)), root); node('display_demo', readout(c, tempo, swing, step), Matrix.Translation((0, 0, .06)), D); return D

def logo(c, wide=71.4):
    """His own logo, once: the outline of public/logo.png, followed to a pixel and a half and filled. As geometry it needs no texture and stays sharp."""
    import numpy as np
    im = img(PUBLIC + 'logo.png'); W, H = im.size; a = np.empty(W * H * 4, 'f'); im.pixels.foreach_get(a); a = np.pad(a.reshape(H, W, 4)[:, :, 3] > .5, 1); go = {}
    for y, x in zip(*np.nonzero(a)):                                                # borders of the filled pixels, filled side on the left
        for dy, dx, p, q in ((-1, 0, (x, y), (x + 1, y)), (0, 1, (x + 1, y), (x + 1, y + 1)), (1, 0, (x + 1, y + 1), (x, y + 1)), (0, -1, (x, y + 1), (x, y))):
            if not a[y + dy, x + dx]: go.setdefault(p, []).append(q)
    loops = []
    while go:
        p = next(iter(go)); l = [p]
        while l[-1] in go:
            n = go[l[-1]]; q = n.pop()
            if not n: del go[l[-1]]
            l.append(q)
        l = np.array(l[:-1], float)
        if abs(np.sum(l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1])) / 2 > 30: loops.append((l + np.roll(l, 1, 0)) / 2)
    def thin(p, tol=1.5):
        if len(p) < 3: return p
        d = p[-1] - p[0]; n = np.hypot(*d); e = np.abs(d[0] * (p[:, 1] - p[0, 1]) - d[1] * (p[:, 0] - p[0, 0])) / n if n else np.hypot(*(p - p[0]).T); k = int(e.argmax())
        return np.vstack([thin(p[:k + 1])[:-1], thin(p[k:])]) if e[k] > tol else p[[0, -1]]
    loops = [np.vstack([thin(l[:len(l) // 2 + 1])[:-1], thin(np.vstack([l[len(l) // 2:], l[:1]]))[:-1]]) for l in loops]; loops = [l for l in loops if len(l) > 3]
    q = np.vstack(loops); lo, hi = q.min(0), q.max(0); k = wide / (hi[0] - lo[0]); cu = bpy.data.curves.new('logo', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'
    for l in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(l) - 1); sp.use_cyclic_u = True
        for t, v in zip(sp.points, (l - (lo + hi) / 2) * k): t.co = (*v, 0, 1)
    o = bpy.data.objects.new('t', cu); COL.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    up = sum(p.normal.z * p.area for p in me.polygons) > 0; g = Geo(); g.add(me, c['ink'])
    if not up: g.f = [f[::-1] for f in g.f]
    return g.mesh('logo', uv=.25)

def angle(v): return math.radians(SWEEP * (1 - 2 * v))                              # of a knob about its own Z, for a value from 0 to 1
def dial(x, scale): return (x - scale[0]) / (scale[1] - scale[0])
def build(finish_='alu', pattern=PATTERN, pressed=(), playing=None, muted=(), level=(.72, .55, .62, .66), bpm=128, swing=54, master=.70, parent=None):
    """pattern: four strings of 16, x is on. pressed: (track, step) pairs held down. playing: the step that sounds now. level, master: 0 to 1.
    The knobs stand where the display's numbers say."""
    c = finish(finish_); c['mark2'] = c['mark'] if finish_ != 'alu' else material('print_ink', INK, .6)
    root = empty('stoley01', (0, 0, 0), 0, parent); N = Matrix()
    for n, me in (('chassis', chassis(c)), ('end_plates', sides(c)), ('sockets', back(c)), ('lettering', lettering(c))): node(n, me, N, root)
    node('logo', logo(c), on('hood', BAR[3], 26.5, .08), root)
    g = Geo()
    for x in (-190, 190):
        for y in (-122, 112): g.turned([(9.5, 0), (10, .6), (10, 5.2)], c['rubber'], Matrix.Translation((x, y, 0)), 16, True)
    node('feet', g.mesh('feet'), N, root)
    A, B = pad(c['pad']), pad(c['pad'], True)
    for k, row in enumerate(pattern):
        for i, x in enumerate(X):
            s = c['pad'] if row[i] != 'x' else c['play'] if i == playing else c['on']; node(f'pad_{k}_{i:02d}', A if i % 4 else B, on(k, x, 15.5, -PRESS if (k, i) in pressed else 0), root, {0: s})
    turn = lambda v: Matrix.Rotation(angle(v), 4, 'Z'); small = knob(c, 7, 11.5, 32)
    for k in range(4): node(f'knob_track_{k}', small, on(k, KNOB_X, 15.5) @ turn(level[k]), root)
    g = Geo(); R = lambda i: circle(5 - i, 20); g.rings([(R(0), -4), (R(0), 1.5), (R(.25), 1.95), (R(.9), 2.2)], c['pad'], bottom=False); me = g.mesh('mute', 60, uv=.05)
    for k in range(4): node(f'mute_{k}', me, on(k, MUTE_X, 15.5), root, {0: c['muted'] if k in muted else c['pad']})
    big, mid = knob(c, 19, 20, 76, True), knob(c, 12, 16, 50, True)
    for (n, x, r, y), v in zip(KNOBS, (dial(bpm, BPM), dial(swing, SWING), master)): node('knob_' + n.lower(), big if r > 15 else mid, on('deck', x, y) @ turn(v), root)
    for n, x, w, m in (('play', -180, 54, c['red']), ('stop', -130.5, 37, c['dark'])):
        g = Geo(); Q = lambda i: rrect(w - 2 * i, 29 - 2 * i, 3 - i * .6, 5); g.rings([(Q(0), -4), (Q(0), 3.6), (Q(.2), 4.2), (Q(.65), 4.65), (Q(1.4), 4.9), (Q(4), 4.75)], m)
        t = text(n.upper(), 4.2, align='LEFT'); tw = width(t); s = 5; x0 = -(tw + 3.2 + s) / 2; Z = 4.80
        g.face([Vector((x0 + a * s, b * 2.4, Z)) for a, b in (((0, -1), (.92, 0), (0, 1)) if n == 'play' else ((0, -.9), (.86, -.9), (.86, .9), (0, .9)))], c['cream']); g.add(t, c['cream'], Matrix.Translation((x0 + s + 3.2, -2.1, Z)))
        node('transport_' + n, g.mesh('transport_' + n, 60, uv=.05), on('deck', x, 33), root)
    display(c, root, f'{bpm:.1f}', f'{swing:.0f}', playing if playing is not None else 0)
    bpy.context.view_layer.update(); return root

def everything(root): return [root] + [q for o in root.children for q in everything(o)]

"""The street outside the window, at dusk in light rain: a real model, photographed in layers. shell.py hangs the picture nine metres off the wall. No place in particular.

  B = python ~/Projects/stoley-tools/ah-blender.py
  B art/studio/street_sky.py -- <work>/sky.exr 3072 192                       the cloud
  B art/studio/street.py -- <work> [width] [samples] [back,plants,move,ground]     one linear EXR for each
  B art/studio/street_mix.py -- <work> art/studio/plates                       light, halo and tone; writes the pictures

The camera stands where the room's own camera stands and its frame is exactly the hanging picture (PLATE), so everything keeps its size and perspective. A side street runs away
from us, a little to the right; houses stand along the cross street below us. `ST` is its frame: x to the right across the side street from its middle, y along it, z as in the room.
back: everything but the plants, which still throw their shadows and stand in the puddles. plants: they alone, with alpha, lit by all the rest. move, ground: the masks for the page.
street-day.jpg comes from the script before this one (d6f6f8a); this one knows no day."""
import os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio.common import *
from studio import room, shell, street_sky

work, *rest = sys.argv[sys.argv.index('--') + 1:]; WIDE = int(rest[0]) if rest else 2048; SPP = int(rest[1]) if len(rest) > 1 else 384; PARTS = rest[2].split(',') if len(rest) > 2 else ['back', 'plants', 'move', 'ground']
X0, Z0, W, H, FAR = shell.PLATE; EYE = Vector(room.CAMS['main'][0]); GROUND = -5.0; R = np.random.default_rng(8)
AXIS, AWAY = (9.87, 33.6), math.atan2(.284, .959); ST = at(*AXIS, 0, -AWAY)
HAZE = (.084, .074, .080); THICK_ = 250                                  # rain mist: its colour, and the metres after which a third of a thing is left

# ------------------------------------------------------------------ materials
class Nodes:
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.n = s.t.nodes; s.L = s.t.links.new
    def __call__(s, kind, inputs=(), **props):
        q = s.n.new('ShaderNode' + kind)
        for k, v in props.items(): setattr(q, k, v)
        for k, v in dict(inputs).items():
            if hasattr(v, 'is_output'): s.L(v, q.inputs[k])
            else: q.inputs[k].default_value = v
        return q
    def calc(s, op, *v): return s('Math', enumerate(v), operation=op).outputs[0]
    def ramp(s, v, a, b, c=0.0, d=1.0, how='SMOOTHSTEP'): return s('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type=how).outputs[0]
    def mix(s, k, a, b, kind='MIX'):
        q = s.n.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = kind
        for i, v in ((0, k), (6, a), (7, b)):
            if hasattr(v, 'is_output'): s.L(v, q.inputs[i])
            else: q.inputs[i].default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v
        return q.outputs[2]
    def times(s, c, k): return s('VectorMath', {0: c, 'Scale': k}, operation='SCALE').outputs[0]
    def place(s): return s('Mapping', {0: s('NewGeometry').outputs['Position'], 'Rotation': (0, 0, AWAY)}).outputs[0]      # world to street, less its origin
    def noise(s, size, detail=6, rough=.55, squash=(1, 1, 1), move=(0, 0, 0)): return s('TexNoise', {'Vector': s('Mapping', {0: s.place(), 1: move, 3: squash}).outputs[0], 'Scale': 1 / size, 'Detail': detail, 'Roughness': rough}).outputs[0]
    def haze(s, shader):
        """Mist between us and the thing; only for the eye, not for light on its way."""
        far = s.calc('EXPONENT', s.calc('DIVIDE', s('CameraData').outputs['View Distance'], -THICK_)); h = s('MixShader', {0: far, 1: s('Emission', {0: (*HAZE, 1)}).outputs[0], 2: shader}).outputs[0]
        z = s('MixShader', {0: s('LightPath').outputs['Is Camera Ray'], 1: shader, 2: h}); s.L(z.outputs[0], s.n['Material Output'].inputs[0]); return z

ALL = {}                                                                 # every material: its node tree, and where its share of wet ground comes from
def stuff(name, color, rough=.8, spread=.12, size=1.6, scan=None, scale=2.0, strong=1.0, nor=.5, soil=None, metal=0.0, thin=0.0, bump=0.0, light=None, wet=None, alpha=1.0, attr=None):
    """wet: ('flat', share of puddles) for what lies under the open sky, ('wall', ) for what only gets some of it. soil: a painted map of a house front, with its frame."""
    if name in ALL: return ALL[name][0]
    m = bpy.data.materials.new(name); s = Nodes(m); b = s.n['Principled BSDF']; mask = None
    if light: s.haze(s('Emission', {0: (*light[0], 1), 1: light[1]}).outputs[0]); ALL[name] = (m, s, None); return m
    q = s.noise(size); c = s.times((color[0], color[1], color[2]), s.ramp(q, .28, .72, 1 - spread, 1 + spread, 'LINEAR')); r = rough
    if scan:
        def pic(f, data): t = s('TexImage', {0: s('VectorMath', {0: s('TexCoord').outputs['Object'], 'Scale': 1 / scale}, operation='SCALE').outputs[0]}, projection='BOX', projection_blend=.15); t.image = img(f'{C}tex/{scan}/{f}.jpg', data); return t.outputs[0]
        d = pic('diffuse', False); a = np.empty(2048 * 2048 * 4, np.float32); img(f'{C}tex/{scan}/diffuse.jpg').pixels.foreach_get(a); mean = to_linear(a.reshape(-1, 4)[::97, :3]).mean(0); tone = s('Gamma', {0: s('VectorMath', {0: d, 1: tuple(1 / float(x) for x in mean)}, operation='MULTIPLY').outputs[0], 1: strong}).outputs[0]
        c = s.mix(1.0, c, tone, 'MULTIPLY'); s.L(s('NormalMap', {0: nor, 1: pic('nor_gl', True)}).outputs[0], b.inputs['Normal'])
    if soil:
        x0, z0, w, h, along, path = soil; p = s('SeparateXYZ', {0: s.place()}).outputs; o = ST.inverted() @ Vector((0, 0, 0)); o = at(0, 0, 0, AWAY) @ Vector((*AXIS, 0)); u = s.calc('DIVIDE', s.calc('SUBTRACT', p['xy'.index(along[0])], x0 + o['xy'.index(along[0])]), w if len(along) == 1 else -w)
        t = s('TexImage', {0: s('CombineXYZ', {0: u, 1: s.calc('DIVIDE', s.calc('SUBTRACT', p[2], z0), h)}).outputs[0]}, extension='EXTEND'); t.image = img(path, True); q = s('SeparateColor', {0: t.outputs[0]}).outputs
        c = s.mix(q[2], c, s.times(c, 1.22)); c = s.mix(q[0], c, s.mix(1.0, c, (.30, .27, .25), 'MULTIPLY')); c = s.mix(q[1], c, s.mix(1.0, c, (.44, .43, .45), 'MULTIPLY')); r = s.ramp(q[1], 0, 1, rough, .30, 'LINEAR')
    if wet and wet[0] == 'flat':                                         # a film of rain over all of it, and puddles where it lies a little lower
        low = s.calc('ADD', s.noise(3.1, 5, .52, (1, .55, 1)), s.calc('MULTIPLY', s.calc('SUBTRACT', s.noise(.55, 4), .5), .16)); mask = s.ramp(low, .60 - wet[1] * .22, .66 - wet[1] * .22); c = s.mix(mask, c, s.times(c, .55)); r = s.ramp(mask, 0, 1, rough, .045, 'LINEAR')
        k = s('Bump', {'Strength': s.ramp(mask, 0, 1, .55, .05, 'LINEAR'), 'Distance': .006, 'Height': s.noise(.028, 3, .7)}); s.L(k.outputs[0], b.inputs['Normal']); mask = s.ramp(mask, 0, 1, .35, 1.0, 'LINEAR')
    elif bump: k = s('Bump', {'Strength': bump, 'Distance': .02, 'Height': q if not soil else s.noise(size)}); s.L(k.outputs[0], b.inputs['Normal'])
    for k, v in (('Base Color', c), ('Roughness', r)): s.L(v, b.inputs[k]) if hasattr(v, 'is_output') else setattr(b.inputs[k], 'default_value', v)
    b.inputs['Metallic'].default_value = metal; b.inputs['Alpha'].default_value = alpha; out = b.outputs[0]
    if thin: out = s('MixShader', {0: thin, 1: out, 2: s('BsdfTranslucent', {0: s.times(c, 1.5)}).outputs[0]}).outputs[0]
    s.haze(out); ALL[name] = (m, s, mask); return m

def pane(name, tint=.55):
    """Window glass from outside: a mirror where one looks along it, behind it the room."""
    if name in ALL: return ALL[name][0]
    m = bpy.data.materials.new(name); s = Nodes(m); f = s('Fresnel', {0: 1.52}).outputs[0]; f = s.ramp(f, 0, 1, .03, 1, 'LINEAR'); g = s('BsdfGlossy', {0: (.95, .97, 1, 1), 'Roughness': .03, 'Normal': s('Bump', {'Strength': .25, 'Distance': .01, 'Height': s.noise(.9, 2)}).outputs[0]}).outputs[0]
    z = s.haze(g); s.L(s('MixShader', {0: f, 1: s('BsdfTransparent', {0: (tint, tint, tint, 1)}).outputs[0], 2: z.outputs[0]}).outputs[0], s.n['Material Output'].inputs[0]); ALL[name] = (m, s, None); return m      # what lies behind it brings its own mist along

TRIM = stuff('trim', (.40, .37, .32), .6, wet=None, spread=.2); FRAME = stuff('frame', (.42, .40, .36), .45); STEEL = stuff('steel', (.23, .24, .25), .35, metal=.6, spread=.25); IRON = stuff('iron', (.030, .029, .030), .38, spread=.3); DARK = stuff('dark', (.012, .012, .014), .8); WOOD = stuff('pole_wood', (.085, .062, .046), .7, bump=.6, spread=.35, size=.3)
ROOF = stuff('roof', (.060, .060, .064), .42, spread=.3, wet=('flat', .55)); COPING = stuff('coping', (.20, .19, .18), .30, wet=('flat', .15)); ROAD = stuff('road', (.026, .026, .028), .25, spread=.35, size=2.4, wet=('flat', .42)); GUTTER = stuff('gutter', (.030, .030, .032), .22, spread=.3, wet=('flat', .95)); WALK = stuff('walk', (.115, .110, .104), .36, spread=.25, size=1.1, wet=('flat', .22)); KERB = stuff('kerb', (.17, .165, .155), .4, spread=.3)
PAINT = stuff('road_paint', (.30, .30, .29), .30, spread=.45, size=.35, wet=('flat', .2)); PAINT_Y = stuff('road_paint_yellow', (.34, .20, .035), .30, spread=.45, size=.35, wet=('flat', .2)); GLASS = pane('glass'); RUBBER = stuff('rubber', (.010, .010, .010), .5)
SHEER = stuff('sheer', (.62, .58, .50), .9, thin=.55, spread=.05); CLOTH = [stuff(f'cloth{i}', c, .95, thin=.38, spread=.10) for i, c in enumerate(((.34, .28, .21), (.16, .17, .19), (.30, .13, .09)))]; BLIND = stuff('blind', (.46, .43, .37), .6, thin=.10)
INSIDE = [stuff(f'inside{i}', c, .9, spread=.08) for i, c in enumerate(((.56, .48, .37), (.42, .44, .42), (.52, .36, .27), (.60, .57, .50)))]; CEIL = stuff('ceil', (.62, .59, .53), .9); THINGS = stuff('things', (.09, .060, .040), .6, spread=.4)

# ------------------------------------------------------------------ shapes
def mesh(name, V, F, m, at_=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).reshape(-1, 3).tolist(), [], [list(map(int, f)) for f in F] if not isinstance(F, np.ndarray) else F.tolist()); me.materials.append(m); return link(bpy.data.objects.new(name, me))
def quads(name, Q, m): Q = np.asarray(Q, float).reshape(-1, 3); return mesh(name, Q, np.arange(len(Q)).reshape(-1, 4), m)
def slab(name, P, z0, z1, m):
    """A flat piece with any outline (anticlockwise)."""
    n = len(P); return mesh(name, [(*p, z1) for p in P] + [(*p, z0) for p in P], [list(range(n))] + [[i, i + n, (i + 1) % n + n, (i + 1) % n] for i in range(n)], m)
def rods(name, S, m, sides=6):
    """Many straight pieces (from, to, radius, radius) as one object."""
    V, F = [], []
    for p, q, r0, r1 in S:
        p, q = Vector(p), Vector(q); d = (q - p).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a); k = len(V)
        for c, r in ((p, r0), (q, r1)): V += [c + (a * math.cos(6.2832 * i / sides) + b * math.sin(6.2832 * i / sides)) * r for i in range(sides)]
        F += [[k + i, k + (i + 1) % sides, k + sides + (i + 1) % sides, k + sides + i] for i in range(sides)]
    o = mesh(name, [tuple(v) for v in V], F, m); o.data.shade_smooth(); return o
def wire(name, p, q, sag, r=.011, m=None, n=22): P = [tuple(Vector(p).lerp(Vector(q), i / n) - Vector((0, 0, 4 * sag * (i / n) * (1 - i / n)))) for i in range(n + 1)]; return rods(name, [(a, b, r, r) for a, b in zip(P, P[1:])], m or IRON, 4)
def folds(x0, x1, z0, z1, y, deep, waves, m, name='curtain'):
    """A hanging cloth: soft pleats, a little uneven."""
    n = max(8, int(waves * 9)); f = R.uniform(0, 6); P = [(x0 + (x1 - x0) * i / n, y + deep * (math.sin(f + i / n * waves * 6.283) + .35 * math.sin(2.3 * f + i / n * waves * 15))) for i in range(n + 1)]; o = quads(name, [[(*a, z0), (*b, z0), (*b, z1), (*a, z1)] for a, b in zip(P, P[1:])], m); o.data.shade_smooth(); return o

# ------------------------------------------------------------------ dirt and rain on a house front, painted: red soil and streaks, green wet, blue lighter patches
PX = 48
def soiled(name, w, h, holes, seed, rainy=1.0):
    r = np.random.default_rng(seed); nx, nz = int(w * PX), int(h * PX); big = max(nx, nz, 512); f1, f2, f3 = (field(big, seed + i, p)[:nz, :nx] for i, p in enumerate((-1.5, -1.1, -.8))); z = np.linspace(0, h, nz)[:, None]; sm = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    s = .12 + .10 * np.clip(f1, -1, 2) + .05 * np.clip(f3, 0, 3); g = .30 * sm(.2, 1.5, f1 * .8 + f2 * .5) * rainy; g += .75 * sm(1.0 + .35 * f1[:1], .05, h - z + .22 * f2) * rainy; g += .55 * sm(.8, .1, z + .25 * f2); s += .30 * sm(1.1, 0, z + .3 * f2)
    def drip(x, top, long, wide, k, wetter=.5):
        i0 = max(0, int((x - 4 * wide) * PX)); i1 = min(nx, int((x + 4 * wide) * PX) + 2); j1 = min(nz, int(top * PX)); j0 = max(0, int((top - long) * PX))
        if i1 <= i0 or j1 <= j0: return
        jj = (np.arange(j0, j1) + .5) / PX; t = (top - jj) / long; xx = (np.arange(i0, i1) + .5) / PX; mid = x + .25 * wide * np.sin(t * 9 + x * 7)[:, None]; q = np.exp(-((xx[None] - mid) / (wide * (.6 + .8 * t[:, None]))) ** 2) * (np.clip(1 - t, 0, 1) ** .7 * np.clip(t * 14, 0, 1))[:, None] * k * (.75 + .25 * f3[j0:j1, i0:i1]); s[j0:j1, i0:i1] += q; g[j0:j1, i0:i1] += q * wetter * rainy
    for x, z0, a, b in holes:
        for e in (x - .06, x + a + .06): drip(e, z0 - .06, r.uniform(.6, 2.2), r.uniform(.03, .07), r.uniform(.45, .95))
        for _ in range(int(a * 5)): drip(x + r.uniform(0, a), z0 - .06, r.uniform(.2, 1.3), r.uniform(.015, .05), r.uniform(.15, .55))
    for _ in range(int(w * 3.2)): drip(r.uniform(0, w), h - r.uniform(0, .5), r.uniform(.4, 1) * r.choice([1, 1, 2.2, 4.5]), r.uniform(.02, .10), r.uniform(.12, .60))
    p = np.zeros((nz, nx))
    for _ in range(int(w * h / 22) + 1): a, b, x, y = r.uniform(.5, 2.2), r.uniform(.4, 1.6), r.uniform(0, w), r.uniform(0, h); X, Z = np.meshgrid(np.linspace(0, w, nx), z[:, 0]); p = np.maximum(p, sm(.06, -.02, np.maximum(abs(X - x) - a / 2, abs(Z - y) - b / 2) + .035 * f3) * r.uniform(.25, .8))      # mended places
    for _ in range(int(w * h / 14)):                                     # cracks
        x, y, a = r.uniform(0, w), r.uniform(0, h), r.uniform(-2.2, -1)
        for _ in range(int(r.uniform(20, 90))): a += r.normal(0, .35); x += math.cos(a) * .022; y += math.sin(a) * .022; i, j = int(x * PX), int(y * PX); s[j % nz, i % nx] += .55
    return paint(name, np.dstack([np.clip(s, 0, 1), np.clip(g, 0, 1), np.clip(p, 0, 1)]), False)

# ------------------------------------------------------------------ windows and houses
GLOW = {'lamp': ((1, .50, .20), 4.2), 'ceil': ((1, .60, .32), 5.5), 'sheer': ((1, .55, .25), 1.9), 'blind': ((1, .57, .28), 2.4), 'cool': ((.78, .90, 1), 3.0), 'tv': ((.30, .46, 1), 1.0), 'dim': ((1, .42, .15), .9)}
def window(x, z, w, h, state, kind='sash', near=True):
    """In a hole of the wall, in the wall's own frame: x along it, y into the house."""
    c = x + w / 2; e = .055; y = .15; fr = [((e, .06, h), (x + e / 2, y, z + h / 2)), ((e, .06, h), (x + w - e / 2, y, z + h / 2)), ((w, .06, e), (c, y, z + e / 2)), ((w, .06, e), (c, y, z + h - e / 2))]
    if kind == 'sash': fr += [((w, .07, .05), (c, y - .01, z + h * .5))]
    elif kind == 'slide': fr += [((.05, .07, h), (c, y - .01, z + h / 2))]
    elif kind == 'steel': fr += [((.03, .05, h), (x + w * i / 4, y, z + h / 2)) for i in (1, 2, 3)] + [((w, .05, .03), (c, y, z + h * i / 3)) for i in (1, 2)]
    m = IRON if kind == 'steel' else FRAME; boxes('win_frame', fr, m, .004 if near else 0); boxes('win_glass', [((w - .06, .008, h - .06), (c, y + .015, z + h / 2))], GLASS, 0); boxes('win_sill', [((w + .20, .20, .07), (c, -.05, z - .035))], COPING, .01)
    lit = state in GLOW; a, b = x - .75, x + w + .75; f, t = z - .95, z + h + .40; d = 3.1 if lit else 1.0; Y = .30; dim = .0
    if lit:
        q = INSIDE[int(R.integers(4))]; quads('room', [[(a, d, f), (b, d, f), (b, d, t), (a, d, t)], [(a, Y, f), (a, d, f), (a, d, t), (a, Y, t)], [(b, d, f), (b, Y, f), (b, Y, t), (b, d, t)]], q); quads('room_top', [[(a, Y, t), (b, Y, t), (b, d, t), (a, d, t)]], CEIL); quads('room_floor', [[(a, Y, f), (b, Y, f), (b, d, f), (a, d, f)]], THINGS)
        X = lambda: a + .3 + R.random() * (b - a - .6); u = X(); boxes('room_things', [((.80, .05, 2.05), (a + .55 if u > c else b - .55, d - .04, f + 1.02)), ((.55, .04, .42), (u, d - .03, z + h * .55)), ((1.1, .35, .8), (X(), d - .25, f + .4)), ((.25, .30, 1.7), (b - .2 if u > c else a + .2, 1.6, f + .85))], THINGS, .01)
        col, k = GLOW[state]; p = {'lamp': (u + .2, 1.9, z + .35), 'ceil': (c, 1.7, t - .45), 'sheer': (c + R.uniform(-.4, .4), 1.6, z + h * .6), 'blind': (c, 1.7, t - .5), 'cool': (c, 1.6, t - .12), 'tv': (X(), 1.3, f + .9), 'dim': (b + .1, 2.6, f + 1.4)}[state]
        light('room_light', 'POINT', p, (70 if near else 125) * k * R.uniform(.75, 1.25), .10, col).visible_glossy = False
        if state in ('lamp', 'ceil'): lathe('lamp_shade', [(.10, .16), (.17, -.10)], (p[0], p[1], p[2]), stuff('shade', (0, 0, 0), light=((1, .60, .28), 1.5)), 16)
    else: quads('room_dark', [[(a, d, f), (b, d, f), (b, d, t), (a, d, t)], [(a, Y, f), (a, d, f), (a, d, t), (a, Y, t)], [(b, d, f), (b, Y, f), (b, Y, t), (b, d, t)], [(a, Y, t), (b, Y, t), (b, d, t), (a, d, t)]], DARK)
    r = R.random(); top = z + h + .04; bot = z - .10; cl = CLOTH[int(R.integers(3))]
    if state == 'sheer': folds(x - .05, x + w + .05, bot, top, .34, .018, w * 5, SHEER)
    elif state == 'blind' or (not lit and r < .30): q = h * R.uniform(.35, .75); boxes('blind', [((w - .05, .012, .034), (c, .26, z + h - .03 - i * .042)) for i in range(int(q / .042))], BLIND, 0)
    elif state == 'cool' or r > .92: pass
    else:
        q, p = (R.uniform(.16, .40) for _ in range(2)); folds(x - .08, x + w * q, bot, top, .32, .022, w * q * 8, cl); folds(x + w * (1 - p), x + w + .08, bot, top, .32, .022, w * p * 8, cl)
        if not lit and r > .62: folds(x, x + w, bot, top, .36, .015, w * 5, SHEER)
def cooler(x, z, w):
    """An air conditioner that hangs in the lower half of a window."""
    boxes('ac', [((.62, .52, .40), (x + w / 2, -.12, z + .22))], TRIM, .02); boxes('ac_fins', [((.54, .012, .012), (x + w / 2, -.385, z + .08 + i * .034)) for i in range(9)], IRON, 0); boxes('ac_leg', [((.03, .40, .03), (x + w / 2 + s * .22, -.10, z - .01)) for s in (-1, 1)], IRON, 0)

def face(name, F, w, top, rows, color, scan=None, seed=1, near=True, scale=2.0, strong=1.0, more=None, foot=GROUND, cap=True):
    """One wall of a house with its windows. F: its frame in the street (left foot of the wall, x along, y inwards). rows: (sill, height, [(x, width, state, kind)])."""
    o = F.translation; way = 'x' if abs(F[0][0]) > .5 else 'y'; way = way if F['xy'.index(way)][0] > 0 else way + '-'; holes = [(x, s - foot, a, h) for s, h, q in rows for x, a, *_ in q]
    m = stuff(name, color, .85, .07, scan=scan, scale=scale, strong=strong, nor=.6, soil=(o['xy'.index(way[0])], foot, w, top - foot, way, soiled(name, w, top - foot, holes, seed)))
    def make():
        t = .28; P = []; z = foot
        for s, h, q in sorted(rows):
            if s - z > .001: P.append(((w, t, s - z), (w / 2, t / 2, (s + z) / 2)))
            x = 0
            for x1, a, *_ in sorted(q): P.append(((x1 - x, t, h), ((x + x1) / 2, t / 2, s + h / 2))); x = x1 + a
            P.append(((w - x, t, h), ((x + w) / 2, t / 2, s + h / 2))); z = s + h
        P.append(((w, t, top - z), (w / 2, t / 2, (top + z) / 2))); boxes(name + '_wall', [p for p in P if min(p[0]) > .001], m, 0)
        if cap: boxes(name + '_cap', [((w + .10, .42, .07), (w / 2, .12, top + .035))], COPING, .012); boxes(name + '_band', [((w + .04, .09, .14), (w / 2, -.03, top - .62)), ((w + .02, .05, .06), (w / 2, -.02, top - .74))], m, .01)
        for s, h, q in rows:
            for x, a, state, kind in q:
                if kind == 'none': continue
                window(x, s, a, h, state, kind, near)
        if more: more()
    placed(make, F)

def downpipe(x, top, bottom=GROUND, y=-.07): rods('downpipe', [((x, y, bottom + .1), (x, y, top - .35), .045, .045), ((x, y, top - .35), (x, y + .12, top - .12), .045, .045)], TRIM, 8); boxes('pipe_clip', [((.15, .07, .03), (x, y + .03, z)) for z in np.arange(bottom + .8, top - .5, 1.6)] + [((.24, .20, .22), (x, y + .02, top - .32))], TRIM, .004)
def escape(x, w, floors, deep=1.05):
    """A fire escape: landings of flat bars, rails, steep ladders between them."""
    S = []; B_ = []
    for i, z in enumerate(floors):
        B_ += [((w, .03, .008), (x + w / 2, -.08 - j * .075, z)) for j in range(int(deep / .075))]; B_ += [((.05, deep, .06), (x + q, -deep / 2 - .02, z - .04)) for q in (0, w / 2, w)] + [((w, .05, .06), (x + w / 2, -deep, z - .04))]
        S += [((x + w * j / 14, -deep, z), (x + w * j / 14, -deep, z + .98), .009, .009) for j in range(15)] + [((x + q, -deep * j / 4, z), (x + q, -deep * j / 4, z + .98), .009, .009) for q in (0, w) for j in range(1, 4)]
        S += [((x, -deep, z + h), (x + w, -deep, z + h), .016, .016) for h in (.98, .5)] + [((x + q, 0, z + .98), (x + q, -deep, z + .98), .016, .016) for q in (0, w)] + [((x + q, -.02, z - .75), (x + q, -deep + .1, z - .06), .016, .016) for q in (.05, w - .05)]
        if i:
            a, b = Vector((x + .5, -.72, floors[i - 1])), Vector((x + w - .7, -.72, z)); a, b = (a, b) if i % 2 else (Vector((x + w - .5, -.72, floors[i - 1])), Vector((x + .7, -.72, z)))
            for y in (-.22, .22): S.append((a + Vector((0, y, 0)), b + Vector((0, y, 0)), .022, .022)); S.append((a + Vector((0, y, .85)), b + Vector((0, y, .85)), .012, .012))
            S += [(a.lerp(b, k / 13) + Vector((0, -.22, 0)), a.lerp(b, k / 13) + Vector((0, .22, 0)), .012, .012) for k in range(1, 13)]
    z = floors[0]; S += [((x + .5 + q, -.8, z - 2.2), (x + .5 + q, -.8, z + .9), .014, .014) for q in (0, .42)] + [((x + .5, -.8, z - 2.1 + k * .3), (x + .92, -.8, z - 2.1 + k * .3), .010, .010) for k in range(10)]
    rods('escape', S, IRON, 5); boxes('escape_flat', B_, IRON, 0)
def balcony(x, w, z, deep=1.1): boxes('balcony', [((w, deep, .14), (x + w / 2, -deep / 2, z))], TRIM, .01); rods('balcony_rail', [((x + w * j / 16, -deep + .04, z), (x + w * j / 16, -deep + .04, z + .95), .010, .010) for j in range(17)] + [((x, -deep + .04, z + .95), (x + w, -deep + .04, z + .95), .020, .020)] + [((x + q, 0, z + .95), (x + q, -deep + .04, z + .95), .020, .020) for q in (0, w)] + [((x + q, -deep * j / 5, z), (x + q, -deep * j / 5, z + .95), .010, .010) for q in (0, w) for j in range(1, 5)], IRON, 5)
def aerial(x, y, z, h=2.2, turn=0.0):
    c = lambda a, b: (x + math.cos(turn) * a, y + math.sin(turn) * a, z + b); S = [((x, y, z), (x, y, z + h), .018, .014), (c(-.7, h - .1), c(.7, h - .1), .010, .010)]
    for i in range(8): a = -.65 + i * .185; l = .42 - i * .028; p = c(a, h - .1); S.append(((p[0] - math.sin(turn) * l, p[1] + math.cos(turn) * l, p[2]), (p[0] + math.sin(turn) * l, p[1] - math.cos(turn) * l, p[2]), .006, .006))
    rods('aerial', S, STEEL, 4)
def roof(name, x0, x1, y0, y1, top, things=()):
    """Flat roof behind a low parapet, with what stands on it: (kind, x, y)."""
    box(name + '_roof', (x1 - x0 - .4, y1 - y0 - .4, .1), ((x0 + x1) / 2, (y0 + y1) / 2, top - .42), ROOF, 0, scale=None); z = top - .37
    boxes(name + '_parapet', [((x1 - x0, .24, .44), ((x0 + x1) / 2, y1 - .12, top - .20)), ((.24, y1 - y0 - .5, .44), (x0 + .12, (y0 + y1) / 2, top - .20)), ((.24, y1 - y0 - .5, .44), (x1 - .12, (y0 + y1) / 2, top - .20))], stuff(name + '_back', (.24, .21, .18)), 0); boxes(name + '_coping', [((x1 - x0 + .1, .36, .06), ((x0 + x1) / 2, y1 - .12, top + .03))] + [((.36, y1 - y0 - .4, .06), (x, (y0 + y1) / 2 + .2, top + .03)) for x in (x0 + .12, x1 - .12)], COPING, .01)
    for kind, x, y in things:
        if kind == 'unit': boxes('unit', [((1.3, .95, .95), (x, y, z + .62)), ((1.4, .10, .12), (x, y - .4, z + .08)), ((1.4, .10, .12), (x, y + .4, z + .08))], STEEL, .02); boxes('unit_fins', [((1.2, .02, .03), (x, y - .485, z + .25 + i * .075)) for i in range(10)], IRON, 0); lathe('unit_fan', [(.02, 0), (.40, .02), (.40, .06), (.02, .08)], (x, y, z + 1.10), IRON, 20)
        elif kind == 'vent': lathe('vent', [(.09, 0), (.09, .75), (.17, .78), (.17, .86), (0, .98)], (x, y, z), STEEL, 12)
        elif kind == 'stack': boxes('stack', [((.55, .55, 1.5), (x, y, z + .75)), ((.68, .68, .10), (x, y, z + 1.5))], stuff('stack_brick', (.20, .115, .085), scan='red_brick_03', scale=1.0), .01); rods('stack_pot', [((x + s * .13, y, z + 1.5), (x + s * .13, y, z + 1.85), .08, .07) for s in (-1, 1)], TRIM, 10)
        elif kind == 'house': boxes('stair_house', [((2.6, 3.0, 2.3), (x, y, z + 1.15))], stuff('stair_wall', (.30, .26, .21), spread=.2), .01); boxes('stair_cap', [((2.8, 3.2, .1), (x, y, z + 2.35))], COPING, .01)
        elif kind == 'aerial': aerial(x, y, z, R.uniform(1.8, 2.6), R.uniform(0, 3))
        elif kind == 'dish': rods('dish_arm', [((x, y, z), (x, y, z + 1.0), .025, .025)], STEEL); lathe('dish', [(0, 0), (.18, .02), (.34, .09)], (x, y - .05, z + 1.05), TRIM, 20, rot=(math.radians(65), 0, .5))

def tower(name, x, y, w, d, top, turn, floors, cols, lit, seed, color, ghost=1.0):
    """A big house far off: one box, its windows painted."""
    r = np.random.default_rng(seed); ny, nx = floors * 24, cols * 20; a = np.zeros((ny, nx, 3)); a[:] = color; a *= (1 + .06 * field(max(ny, nx), seed, -1.2)[:ny, :nx])[..., None]; e = np.zeros((ny, nx, 3)); warm = [(1, .52, .22), (1, .62, .34), (1, .45, .16), (.75, .86, 1)]
    for i in range(floors):
        for j in range(cols):
            y0, x0 = i * 24 + 7, j * 20 + 5; a[y0:y0 + 13, x0:x0 + 10] = (.022, .026, .034)
            if r.random() < lit: q = np.array(warm[r.choice(4, p=(.36, .32, .22, .10))]) * r.uniform(.12, .75); k = r.integers(0, 6); e[y0:y0 + 13 - k, x0:x0 + 10] = q; e[y0:y0 + 13 - k, x0 + 4:x0 + 6] *= .55
            elif r.random() < .3: a[y0 + r.integers(3, 9):y0 + 13, x0:x0 + 10] = (.10, .10, .10)
    m = bpy.data.materials.new(name); s = Nodes(m); uv = s('UVMap').outputs[0]; T = [s('TexImage', {0: uv}) for _ in range(2)]; T[0].image = img(paint(name + '_c', a)); T[1].image = img(paint(name + '_e', e)); b = s.n['Principled BSDF']; s.L(T[0].outputs[0], b.inputs['Base Color']); s.L(T[1].outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = ghost; b.inputs['Roughness'].default_value = .7; s.haze(b.outputs[0]); ALL[name] = (m, s, None)
    z0 = GROUND - 1; P = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; bm = bmesh.new(); u = bm.loops.layers.uv.new('UVMap')
    for i in range(4):
        p, q = P[i], P[(i + 1) % 4]; f = bm.faces.new([bm.verts.new(v) for v in ((*p, z0), (*q, z0), (*q, top), (*p, top))]); n = 1 if i % 2 == 0 else round(d / w * cols) / cols
        for l, c in zip(f.loops, ((0, 0), (n, 0), (n, 1), (0, 1))): l[u].uv = c
    f = bm.faces.new([bm.verts.new((*p, top)) for p in P]); [setattr(l[u], 'uv', (.01, .01)) for l in f.loops]; me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o = link(bpy.data.objects.new(name, me)); o.matrix_world = at(x, y, 0, turn)
    placed(lambda: boxes(name + '_top', [((w * .3, d * .3, 3), (w * r.uniform(-.2, .2), 0, top + 1.5)), ((w * .12, d * .2, 1.6), (w * .32, 0, top + .8))], stuff('far_top', (.12, .11, .11)), 0), at(x, y, 0, turn))

# ------------------------------------------------------------------ in the street
SPOTS = []                                                               # the lamps, for the halo
def street_lamp(x, y, way, power, col, high=7.6, name='street_lamp'):
    """A steel post with a bent arm and a flat head."""
    z = GROUND + .12; P = [(x, y, z + high * i / 6) for i in range(7)] + [(x + way * .35 * i, y, z + high + .42 * math.sin(i / 5 * 1.57)) for i in range(1, 6)]; rods('lamp_post', [(p, q, .085 - .004 * i, .081 - .004 * i) for i, (p, q) in enumerate(zip(P, P[1:]))], STEEL, 10); lathe('lamp_foot', [(.16, 0), (.16, .35), (.09, .5)], (x, y, z), STEEL, 14)
    c = Vector((x + way * 2.05, y, z + high + .40)); cushion('lamp_head', (.72, .26, .15), STEEL, .6, .6, nu=20, nv=10, scale=None).location = c; e = cushion('lamp_glass', (.42, .19, .09), stuff('lamp_light_' + name, (0, 0, 0), light=(col, 9.0)), .6, .7, nu=16, nv=8, scale=None); e.location = c + Vector((way * .06, 0, -.055)); e.visible_diffuse = e.visible_shadow = False
    light(name, 'SPOT', tuple(c + Vector((0, 0, -.16))), power * 3.4, .11, col, tuple(c + Vector((0, 0, -5))), 156, .55); SPOTS.append(tuple(ST @ (c + Vector((way * .06, 0, -.08)))))
def car(x, y, heading, color, van=False):
    """A parked car, seen from above and far off: a body of round sections, glass, wheels."""
    S = [(-2.25, .32, .62, .62, .70, .50), (-2.16, .22, .80, .84, .84, .62), (-1.75, .20, .86, .93, .88, .66), (-1.15, .19, .88, 1.22, .89, .60), (-.70, .19, .89, 1.40, .89, .57), (.25, .19, .89, 1.42, .89, .57), (.62, .19, .89, 1.33, .89, .56), (1.12, .19, .88, .98, .88, .64), (1.65, .20, .80, .85, .87, .66), (2.10, .24, .68, .71, .80, .55), (2.25, .32, .52, .53, .66, .45)]
    if van: S = [(a, b, c, max(d, 1.72 if -2.2 < a < 1.0 else d), e, max(f, .66 if -2.2 < a < 1.0 else f)) for a, b, c, d, e, f in S]
    V, F, G = [], [], []; n = 13
    for a, lo, belt, top, w, r in S:
        half = [(w * .90, lo), (w, lo + .16), (w * 1.0, (lo + belt) / 2 + .05), (w * .97, belt), (r + (w * .97 - r) * .14, belt + (top - belt) * .84), (r * .82, top - .012), (0, top)]; V += [(a, p, z) for p, z in half] + [(a, -p, z) for p, z in half[-2::-1]]
    for i in range(len(S) - 1):
        for j in range(n - 1): f = [i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1]; tall = min(S[i][3] - S[i][2], S[i + 1][3] - S[i + 1][2]); wide = max(S[i][3] - S[i][2], S[i + 1][3] - S[i + 1][2]); (G if (j in (3, 8) and tall > .30) or (3 < j < 8 and wide > .3 and abs(S[i][3] - S[i + 1][3]) > .15) else F).append(f)
    F += [list(range(n))[::-1], [(len(S) - 1) * n + j for j in range(n)]]
    def make():
        c = stuff(f'car_{color}', color, .22, spread=.05, wet=None); o = mesh('car', V, F, c); o.data.shade_smooth(); mesh('car_glass', V, G, stuff('car_glass', (.012, .014, .016), .05, spread=0)).data.shade_smooth()
        for a in (-1.35, 1.38):
            for s in (-1, 1): lathe('wheel', [(0, -.11), (.20, -.11), (.31, -.10), (.32, 0), (.31, .10), (.20, .11), (0, .11)], (a, s * .78, .32), RUBBER, 18, rot=(math.pi / 2, 0, 0)); lathe('rim', [(0, .115), (.19, .115), (.20, .10)], (a, s * .78, .32), STEEL, 14, rot=(-s * math.pi / 2, 0, 0))
        boxes('car_lights', [((.05, .30, .11), (-2.19, s * .62, .70)) for s in (-1, 1)], stuff('tail', (.16, .008, .006), .15), .01); boxes('car_lights', [((.05, .32, .12), (2.13, s * .58, .60)) for s in (-1, 1)], STEEL, .01); boxes('car_plate', [((.01, .30, .15), (-2.245, 0, .52))], TRIM, 0); boxes('car_mirror', [((.16, .16, .11), (.72, s * .98, .98)) for s in (-1, 1)], c, .03)
    placed(make, at(x, y, GROUND, heading))
def pole(x, y, top, turn=0.0):
    c = lambda a, z: (x + math.cos(turn) * a, y + math.sin(turn) * a, z); rods('pole', [((x, y, GROUND), (x, y, top), .16, .11)], WOOD, 12); boxes('pole_arms', [((2.2, .10, .12), (x, y - .13, top - .45), turn), ((1.7, .10, .12), (x, y - .13, top - 1.35), turn)], WOOD, .005); rods('pole_pins', [(c(a, z + .06), c(a, z + .22), .035, .025) for z, A in ((top - .45, (-1, -.55, .55, 1)), (top - 1.35, (-.75, .75))) for a in A], TRIM, 8)
    lathe('transformer', [(0, 0), (.20, 0), (.21, .72), (.13, .80), (0, .82)], (x + .34, y - .05, top - 2.75), STEEL, 18); return [c(a, z + .2) for z, A in ((top - .45, (-1, -.55, .55, 1)), (top - 1.35, (-.75, .75))) for a in A]

def houses():
    N = 'none'
    # the corner house on the right: three floors of stucco, garage doors below. Its left edge is the corner of the side street
    up = [1.0, 3.75, 6.9, 9.75, 12.6, 15.4, 18.2]; a = ('dark', 'sheer', 'dark', 'dark', 'dim', 'dark', 'dark'); b = ('dark', 'lamp', 'dark', 'blind', 'dark', 'dark', 'dark'); ws = (1.15, 1.6, 1.15, 1.15, 1.6, 1.15, 1.15)
    def on():
        escape(6.2, 3.2, (-1.65, 1.45)); downpipe(5.55, 5.0); downpipe(15.0, 5.0); cooler(1.0, -.78, 1.15); boxes('garage', [((2.7, .05, .17), (x + 1.35, .17, GROUND + .12 + i * .185)) for x in (1.6, 11.2, 15.6) for i in range(13)], stuff('garage_door', (.17, .165, .15), .5, spread=.18), .012)
        boxes('door', [((.96, .06, 2.05), (6.95, .16, GROUND + 1.05))], stuff('door_paint', (.055, .075, .070), .45), .01); boxes('door_roof', [((1.7, .75, .07), (6.95, -.36, GROUND + 2.45))], STEEL, .01); e = boxes('door_lamp', [((.13, .10, .17), (7.75, -.08, GROUND + 2.15))], stuff('door_light', (0, 0, 0), light=((1, .55, .24), 2.2)), .02); e.visible_diffuse = e.visible_shadow = False; light('door_lamp', 'POINT', (7.75, -.25, GROUND + 2.12), 22, .06, (1, .55, .24)); boxes('meters', [((.25, .14, .36), (9.9 + i * .34, -.07, GROUND + 1.5)) for i in range(3)], STEEL, .02); rods('conduit', [((9.9 + i * .34, -.05, GROUND + 1.65), (9.9 + i * .34, -.05, -1.5 + i * .1), .016, .016) for i in range(3)] + [((9.9, -.05, -1.5), (13.6, -.05, -1.42), .016, .016)], TRIM)
    g = [(1.6, 2.7, 'dark', N), (6.4, 1.1, 'dark', N), (11.2, 2.7, 'dark', N), (15.6, 2.7, 'dark', N)]
    face('corner', at(5.6, 0, 0), 20.4, 5.0, [(GROUND + .02, 2.42, g), (-.78, 1.5, [(x, w, s, 'sash' if w < 1.3 else 'slide') for x, w, s in zip(up, ws, a)]), (2.35, 1.5, [(x, w, s, 'sash' if w < 1.3 else 'slide') for x, w, s in zip(up, ws, b)])], (.42, .325, .235), 'studio/white_plaster_02', 21, scale=2.6, strong=.8, more=on)
    face('corner_side', at(5.6, 15, 0, -math.pi / 2), 15, 5.0, [(-.78, 1.5, [(x, 1.15, s, 'sash') for x, s in ((1.2, 'dark'), (4.2, 'blind'), (7.4, 'dark'), (10.6, 'dark'), (13.0, 'dark'))]), (2.35, 1.5, [(x, 1.15, s, 'sash') for x, s in ((1.2, 'dark'), (4.2, 'dark'), (7.4, 'lamp'), (10.6, 'dark'), (13.0, 'sheer'))])], (.42, .325, .235), 'studio/white_plaster_02', 22, scale=2.6, strong=.8, more=lambda: (balcony(3.6, 2.4, -.95), balcony(6.8, 2.4, 2.18), downpipe(9.4, 5.0)))
    roof('corner', 5.6, 26, 0, 15, 5.0, (('unit', 10.5, 4), ('vent', 7.4, 2.4), ('vent', 13.2, 3), ('stack', 16.4, 5), ('aerial', 8.6, 6), ('aerial', 18.4, 3), ('dish', 12.1, 1.6), ('unit', 21, 5)))
    # on the left a low brick workshop with a wet roof, behind it four floors of brick whose end wall looks at us
    face('shop', at(-22, 0, 0), 16.4, -.1, [(GROUND + .02, 3.0, [(1.4, 3.2, 'dark', N), (12.0, 3.0, 'dark', N)]), (-3.75, 1.75, [])] if False else [(-3.7, 1.9, [(1.2, 2.6, 'dark', 'steel'), (5.0, 2.6, 'dark', 'steel'), (8.8, 2.6, 'cool', 'steel'), (12.6, 2.6, 'dark', 'steel')])], (.215, .118, .088), 'red_brick_03', 23, scale=1.05, strong=.9, more=lambda: downpipe(4.4, -.1))
    face('shop_side', at(-5.6, 0, 0, math.pi / 2), 13, -.1, [(-3.7, 1.9, [(1.4, 2.6, 'dark', 'steel'), (5.4, 2.6, 'dark', 'steel'), (9.2, 2.6, 'dark', 'steel')])], (.215, .118, .088), 'red_brick_03', 24, scale=1.05, strong=.9)
    roof('shop', -22, -5.6, 0, 13, -.1, (('unit', -9.2, 5), ('vent', -7.2, 3.4), ('vent', -12.4, 4), ('vent', -12.9, 4), ('unit', -15.5, 7), ('dish', -7.0, 9)))
    c4 = (1.6, 4.6, 7.6, 10.4, 13.4)
    face('brick', at(-21.6, 14, 0), 16, 8.4, [(z, 1.55, [(x, 1.15, s, 'sash') for x, s in zip(c4, q)]) for z, q in ((-2.6, ('dark',) * 5), (.45, ('dark', 'dark', 'lamp', 'dark', 'sheer')), (3.35, ('dark', 'dim', 'dark', 'dark', 'dark')), (6.1, ('dark', 'dark', 'dark', 'ceil', 'dark')))], (.235, .130, .096), 'red_brick_03', 25, scale=1.05, strong=.9, more=lambda: (downpipe(12.4, 8.4), escape(6.9, 3.0, (-.45, 2.45, 5.2)), cooler(10.4, 3.35, 1.15)))
    s4 = [(x, 1.15) for x in (1.4, 4.4, 7.4, 10.4, 13.4)]
    face('brick_side', at(-5.6, 14, 0, math.pi / 2), 16, 8.4, [(z, 1.55, [(x, w, s, 'sash') for (x, w), s in zip(s4, q)]) for z, q in ((-2.6, ('dark', 'dark', 'ceil', 'dark', 'dark')), (.45, ('sheer', 'dark', 'dark', 'lamp', 'dark')), (3.35, ('dark', 'lamp', 'dark', 'dark', 'dark')), (6.1, ('dark',) * 5))], (.235, .130, .096), 'red_brick_03', 26, scale=1.05, strong=.9, more=lambda: escape(3.9, 3.4, (-.45, 2.45, 5.2)))
    roof('brick', -21.6, -5.6, 14, 30, 8.4, (('aerial', -7.2, 17), ('stack', -12.6, 17), ('aerial', -15, 18), ('unit', -18, 19)))
    # further along
    face('stucco_l', at(-5.9, 31.5, 0, math.pi / 2), 15, 5.2, [(z, 1.4, [(x, 1.5, s, 'slide') for x, s in zip((1.2, 4.6, 8.0, 11.4), q)]) for z, q in ((-2.9, ('dark', 'dark', 'dark', 'dark')), (-.2, ('dark', 'ceil', 'dark', 'dark')), (2.6, ('dark', 'dark', 'dark', 'sheer')))], (.36, .33, .29), 'studio/white_plaster_02', 27, False, 2.6); face('stucco_l_end', at(-20, 31.5, 0), 14.1, 5.2, [], (.36, .33, .29), 'studio/white_plaster_02', 28, False, 2.6); roof('stucco_l', -20, -5.9, 31.5, 46.5, 5.2, (('unit', -9, 36), ('aerial', -7, 40)))
    face('tall_r', at(5.6, 47, 0, -math.pi / 2), 16, 11.6, [(z, 1.5, [(x, 1.15, s, 'sash') for x, s in zip((1.4, 4.4, 7.4, 10.4, 13.4), q)]) for z, q in ((-1.5, ('dark', 'dark', 'lamp', 'dark', 'dark')), (1.5, ('sheer', 'dark', 'dark', 'dark', 'dark')), (4.5, ('dark', 'dark', 'dark', 'lamp', 'dark')), (7.5, ('dark', 'ceil', 'dark', 'dark', 'dark')))], (.25, .150, .115), 'red_brick_03', 29, False, 1.05, .9)
    face('tall_r_end', at(5.6, 31, 0), 17, 11.6, [(z, 1.5, [(x, 1.15, s, 'sash') for x, s in zip((1.6, 4.4, 7.2, 10.0, 13.2), q)]) for z, q in ((4.5, ('dark',) * 5), (7.4, ('dark', 'sheer', 'dark', 'ceil', 'dark')))], (.25, .150, .115), 'red_brick_03', 30, False, 1.05, .9, more=lambda: downpipe(12.2, 11.6)); roof('tall_r', 5.6, 22.6, 31, 47, 11.6, (('house', 9.5, 35), ('aerial', 13.2, 33), ('aerial', 7.4, 33), ('unit', 17, 34), ('stack', 20.5, 33)))
    face('low_r', at(6.6, 30, 0, -math.pi / 2), 13, 1.6, [(-.9, 1.3, [(2, 1.5, 'dark', 'slide'), (6, 1.5, 'ceil', 'slide'), (10, 1.5, 'dark', 'slide')])], (.38, .30, .25), 'studio/white_plaster_02', 31, False, 2.6); roof('low_r', 6.6, 20, 17, 30, 1.6)
    # across the end of the street
    q = [(1.5 + 3.1 * i, 1.2) for i in range(10)]; lit = {(0, 3): 'lamp', (1, 3): 'sheer', (1, 6): 'lamp', (2, 1): 'dim', (2, 4): 'ceil', (2, 7): 'dark', (3, 5): 'sheer', (0, 6): 'ceil', (3, 2): 'lamp', (1, 8): 'cool'}
    face('end', at(-15.5, 80, 0), 32, 9.8, [(z, 1.6, [(x, w, lit.get((i, j), 'dark'), 'sash') for j, (x, w) in enumerate(q)]) for i, z in enumerate((-2.0, .9, 3.8, 6.7))], (.30, .215, .165), 'red_brick_03', 32, False, 1.05, .8, more=lambda: escape(16.4, 3.6, (-3.1, -.2, 2.7, 5.6))); roof('end', -15.5, 16.5, 80, 94, 9.8, (('unit', -4, 86), ('house', 6, 85), ('aerial', 1, 82), ('aerial', 10, 83)))

def ground():
    arc = lambda cx, cy, r, a0, a1, n=9: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    z = GROUND; box('road_cross', (160, 34, .2), (0, -15, z - .1), ROAD, 0, scale=None); box('road_side', (7.6, 84, .2), (0, 43.9, z - .1), ROAD, 0, scale=None); box('road_end', (160, 9, .2), (0, 74, z - .098), ROAD, 0, scale=None)
    for s in (-1, 1):
        P = [(s * 70, -2.9), (s * 70, 0), (s * 70, 69.5), (s * 3.6, 69.5)]; c = [(s * x, y) for x, y in arc(5.4, -1.1, 1.8, 180, 270)]; P = P + c; slab('walk', P if s > 0 else P[::-1], z, z + .13, WALK); K = [(s * 3.6, 69.5)] + c + [(s * 70, -2.9)]; rods('kerb', [((*p, z + .07), (*q, z + .07), .075, .075) for p, q in zip(K, K[1:])], KERB, 6); quads('gutter', [[(p[0], p[1], z + .003), (q[0], q[1], z + .003), (q[0] - (s * .45 if q[1] > -2.4 else 0), q[1] - (.45 if q[1] < -1.6 else 0), z + .003), (p[0] - (s * .45 if p[1] > -2.4 else 0), p[1] - (.45 if p[1] < -1.6 else 0), z + .003)] for p, q in zip(K, K[1:])], GUTTER)
    boxes('zebra', [((.45, 2.6, .004), (-3.0 + i * .86, -1.2, z + .004)) for i in range(8)] + [((3.1, .35, .004), (1.75, 1.0, z + .004))], PAINT, 0); boxes('middle_line', [((.10, 58, .004), (x, 34, z + .004)) for x in (-.12, .12)] + [((60, .10, .004), (s * 36, -11 + d, z + .004)) for s in (-1, 1) for d in (-.12, .12)], PAINT_Y, 0)
    for x, y in ((.9, 9), (-1.2, 27), (4, -8), (12, -6)): lathe('manhole', [(.36, .006), (.34, .008), (0, .008)], (x, y, z), IRON, 24)
    for i in range(9): x = R.uniform(-3, 3); y = R.uniform(3, 60); slab('patch', [(x, y), (x + R.uniform(.8, 2.2), y + .1), (x + R.uniform(.8, 2.2), y + R.uniform(1.5, 4)), (x - .1, y + R.uniform(1.5, 4))], z, z + .0025, stuff('road_patch', (.018, .018, .019), .26, wet=('flat', .45)))

def things():
    ground(); houses()
    warm, sodium = (1, .66, .36), (1, .52, .20); street_lamp(-4.35, -1.7, 1, 420, warm, name='a'); street_lamp(4.35, 19, -1, 420, warm, name='b'); street_lamp(-4.35, 36, 1, 460, sodium, name='c'); street_lamp(4.35, 54, -1, 460, sodium, name='d'); street_lamp(-9, 70.5, 1, 420, sodium, name='e')
    light('our_side', 'SPOT', (15, -22, GROUND + 9), 1900, 1.6, warm, (9, -14, GROUND), 150, .6).visible_glossy = False      # the lamp under our own window, out of the picture
    car(-2.55, 7.5, math.pi / 2, (.030, .034, .042)); car(-2.55, 20.5, math.pi / 2, (.16, .155, .15)); car(2.60, 12.5, -math.pi / 2, (.085, .016, .014)); car(2.60, 27.5, -math.pi / 2, (.022, .022, .024), True); car(-2.55, 45, math.pi / 2, (.05, .06, .07)); car(14.6, -4.05, 0, (.055, .060, .058)); car(-11.5, -4.05, 0, (.13, .13, .13), True)
    a, b = pole(-4.75, 12.4, 6.6), pole(-4.75, 47, 6.6)
    for i, (p, q) in list(enumerate(zip(a, b)))[1:5]: wire('wire', p, q, .55 + .05 * i); wire('wire', p, (p[0] - .6, -34, 6.1 + .05 * i - (.9 if i > 3 else 0)), .5, .007)
    wire('drop', a[5], (5.6, 9.2, 4.2), .35, .014); wire('drop', a[4], (5.6, 13.6, 4.4), .30); wire('drop', a[4], (-5.6, 17, 6.4), .1)

placed(things, ST)
for i, (x, y, w, d, top, turn, fl, co, lit, c) in enumerate(((82, 172, 24, 18, 33, -.30, 12, 9, .15, (.16, .145, .135)), (38, 205, 20, 20, 36, .1, 13, 8, .13, (.13, .13, .14)), (128, 196, 34, 20, 21, -.5, 8, 13, .12, (.17, .14, .12)), (112, 250, 18, 18, 46, .2, 17, 7, .12, (.12, .12, .135)), (2, 150, 26, 16, 17, .1, 7, 10, .12, (.18, .14, .12)), (172, 240, 40, 20, 26, .4, 9, 14, .10, (.14, .13, .13)))): tower(f'tower{i}', x, y, w, d, top, turn, fl, co, lit, 60 + i, c)
for i in range(46): y = R.uniform(125, 330); x = R.uniform(-.12, 1.02) * y; tower(f'low{i}', x, y, R.uniform(12, 26), 14, R.uniform(1.5, 8.5), R.uniform(-.6, .6), 3, 7, .10, 100 + i, tuple(np.array((.16, .13, .115)) * R.uniform(.6, 1.2)))
box('far_ground', (1400, 1200, .1), (0, 690, GROUND - .3), ROOF, 0, scale=None)
BACK_ = set(bpy.data.objects)

# ------------------------------------------------------------------ plants. Each knows how far every point of it follows the wind: `sway` = (how far, a value of its own)
LEAF = [stuff(f'leaf{i}', c, .42, thin=.30, spread=.30, size=.5) for i, c in enumerate(((.052, .072, .032), (.068, .084, .036), (.040, .060, .032)))]; DRY = stuff('dry', (.125, .088, .052), .7, thin=.18, spread=.35, size=.3); BARK = stuff('bark', (.095, .076, .060), .55, bump=.8, spread=.4, size=.35); PALM_BARK = stuff('palm_bark', (.115, .095, .078), .6, bump=1.0, spread=.35, size=.18)
WIND = Vector((.80, .25, 0)); PLANTS = []
def grown(name, make, x, y, crown, wide, own):
    """crown: height of its middle; wide: half its width. The middle moves with the trunk, the rim most."""
    old = set(bpy.data.objects); make(); new = set(bpy.data.objects) - old; c = Vector(crown)
    for o in new:
        n = len(o.data.vertices); p = np.empty(n * 3); o.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3) + np.array(o.location); up = np.clip((p[:, 2] - GROUND) / (c.z - GROUND), 0, 1.3); dz = p[:, 2] - c.z; out = np.hypot(p[:, 0] - c.x, np.where(dz > 0, dz, dz * .30)) / wide * (not o.name.startswith(('trunk', 'shaft'))); k = .22 * np.minimum(up, 1) ** 1.8 + .78 * np.clip(out, 0, 1) ** 1.25 * np.clip((up - .35) / .4, 0, 1)
        a = o.data.attributes.new('sway', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.column_stack([np.clip(k, 0, 1), np.full(n, own), np.zeros(n)]).astype(np.float32).ravel()); PLANTS.append(o)
def rib(P, D, L, sag, push=1.0, n=14):
    """A leaf's rib that leaves the crown along D and gives way to its own weight and a little to the wind."""
    p = [Vector(P)]; d = Vector(D).normalized(); s = L / n
    for i in range(n): f = (i + 1) / n; d = (d + Vector((0, 0, -sag * (.25 + 1.5 * f) / n * 2.2)) + WIND * push * .10 * f / n * 6).normalized(); p.append(p[-1] + d * s)
    return p
def feather(P, D, L, sag, wild=1.0):
    p = rib(P, D, L, sag, 1.3); F = []; n = len(p) - 1; at_ = lambda s: p[min(int(s * n), n - 1)].lerp(p[min(int(s * n), n - 1) + 1], s * n - min(int(s * n), n - 1)); twist = R.uniform(-.5, .5)
    for i in range(n): d = (p[i + 1] - p[i]).normalized(); q = d.cross(Vector((0, 0, 1))).normalized() * .022 * (1 - i / n * .85); F.append([p[i] - q, p[i] + q, p[i + 1] + q, p[i + 1] - q])
    for i in range(78):
        s = .16 + .84 * i / 78; o = at_(s); T = (at_(min(1, s + .03)) - at_(max(0, s - .03))).normalized(); side = T.cross(Vector((0, 0, 1))).normalized(); up = side.cross(T); l = .62 * L / 3.2 * (math.sin(math.pi * min(1, .16 + s * .86)) ** .6)
        for k in (-1, 1):
            if R.random() < .06 * wild: continue
            lift = R.uniform(-.5, .55); d = (T * R.uniform(.45, .85) + side * k * R.uniform(.7, 1.0) + up * (lift + k * twist * .5)).normalized(); q = T * R.uniform(.012, .019); a = o; b = o + d * l * .5; c = b + (d + Vector((0, 0, -R.uniform(.5, 1.3))) + WIND * .25).normalized() * l * .5 * R.uniform(.8, 1.1); F += [[a - q, a + q, b + q * .9, b - q * .9], [b - q * .9, b + q * .9, c + q * .1, c - q * .1]]
    return F
def leaves(name, G):
    for k, F in G.items():
        if F: quads(name, F, DRY if k == 3 else LEAF[k])
def trunk(x, y, top, r0, r1, lean, m, rings=.0, n=34):
    f = lambda t: Vector((x + lean[0] * t ** 1.7 + .05 * math.sin(t * 5 + x), y + lean[1] * t ** 1.7, GROUND + (top - GROUND) * t)); r = lambda t: (r0 + (r1 - r0) * min(1, t * 1.6) + .10 * max(0, .08 - t) * 6) * (1 + rings * (1 if int(t * n * 2) % 2 else -1)); rods('trunk', [(f(i / n), f((i + 1) / n), r(i / n), r((i + 1) / n)) for i in range(n)], m, 12); return f(1.0)
def feather_palm(x, y, top, size, lean, own):
    def make():
        c = trunk(x, y, top, .17 * size, .125 * size, lean, PALM_BARK, .035); lathe('shaft', [(.13 * size, -.1), (.16 * size, .25), (.10 * size, .9), (.03, 1.1)], tuple(c), LEAF[1], 14); G = {0: [], 1: [], 2: [], 3: []}; o = c + Vector((0, 0, .75 * size)); n = 19
        for i in range(n):
            t = i / (n - 1); a = i * 2.39996 + R.uniform(-.3, .3); e = 1.30 - 1.75 * t ** 1.1 + R.uniform(-.14, .14); d = (math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)); G[3 if t > .93 else int(R.integers(3))] += feather(o - Vector((0, 0, .35 * t)), d, R.uniform(2.7, 3.7) * size * (1 if t > .1 else .7), R.uniform(.75, 1.25) + .25 * t)
        for i in range(3): a = R.uniform(0, 6.3); G[3] += feather(o - Vector((0, 0, .55)), (math.cos(a) * .35, math.sin(a) * .35, -.8), R.uniform(1.8, 2.6) * size, .6, 4)      # old ones, about to fall
        leaves('palm_leaf', G)
    grown('feather', make, x, y, (x + lean[0], y + lean[1], top + .6), 3.0 * size, own)
def fan(o, d, L, r, k, old=False):
    """A stalk and a pleated fan: its blades are joined near the stalk, split further out, and their tips hang."""
    p = rib(o, d, L, .8 if not old else 1.6, .22, 6); hub = p[-1]; d = (p[-1] - p[-2]).normalized(); side = d.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > .05 else Vector((1, 0, 0)); up = side.cross(d).normalized(); roll = R.uniform(-.7, .7); side, up = side * math.cos(roll) + up * math.sin(roll), up * math.cos(roll) - side * math.sin(roll); F = [[a - side * .014, a + side * .014, b + side * .011, b - side * .011] for a, b in zip(p, p[1:])]; n = 24; fold = R.uniform(.12, .42); hang = R.uniform(.25, .75) * (1.8 if old else 1); ang = lambda j: (j / n - .5) * math.pi * (1.05 if old else 1.42)
    ray = lambda t, s: (d * math.cos(t) + side * math.sin(t) + up * (fold * abs(math.sin(t)) + .05 * s)).normalized()
    for j in range(n):
        if R.random() < (.25 if old else .04): continue
        t0, t1 = ang(j), ang(j + 1); tm = (t0 + t1) / 2 + R.normal(0, .02); l = r * R.uniform(.86, 1.08) * (1 - .22 * abs(math.sin(tm)) ** 3); a, b = hub + ray(t0, 1) * l * .52, hub + ray(t1, -1) * l * .52; m = hub + ray(tm, 0) * l * .78 + Vector((0, 0, -hang * r * .06)) ; e = m + (ray(tm, 0) * (1 - hang * .7) + Vector((0, 0, -hang)) + WIND * .12).normalized() * l * .30; q = (b - a) * .30; F += [[hub, hub, b, a], [a, b, m + q, m - q], [m - q, m + q, e + q * .1, e - q * .1]]
    return F
def fan_palm(x, y, top, size, lean, own, skirt=1.6):
    def make():
        c = trunk(x, y, top, .20 * size, .13 * size, lean, PALM_BARK, .025); G = {0: [], 1: [], 2: [], 3: []}; n = 50
        for i in range(n): t = i / n; a = i * 2.39996 + R.uniform(-.35, .35); e = 1.38 - 2.05 * t ** .72 + R.uniform(-.2, .2); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); G[3 if t > .9 else int(R.integers(3))] += fan(c + Vector((0, 0, .25 - .4 * t)), d, R.uniform(.50, 1.12) * size * (.62 + .38 * min(1, t * 3)), R.uniform(.66, .92) * size, 0)
        for i in range(11): a = i * 2.39996; e = R.uniform(1.12, 1.55); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); G[int(R.integers(3))] += fan(c + Vector((0, 0, .3)), d, R.uniform(.25, .55) * size, R.uniform(.55, .80) * size, 0)      # the young ones in the middle
        for i in range(int(46 * skirt)): a = R.uniform(0, 6.283); z = -.35 - skirt * size * R.random() ** 1.3; d = Vector((math.cos(a) * .42, math.sin(a) * .42, -.85)); G[3] += fan(c + Vector((0, 0, z)) + d * .1, d, R.uniform(.14, .34) * size * (1 + .5 * z / (skirt * size)), R.uniform(.34, .60) * size * (1 + .25 * z / (skirt * size)), 0, True)
        leaves('fan_leaf', G)
    grown('fan', make, x, y, (x + lean[0], y + lean[1], top + .15), 1.95 * size, own)
def tree(x, y, top, wide, own, dense=1.0, seed=1):
    """A street tree: a trunk that forks, limbs that rise and bend under their weight, leaves in loose bunches at the twigs, holes between them."""
    r = np.random.default_rng(seed)
    def make():
        S, T = [], []; base = Vector((x, y, GROUND)); high = top - GROUND; fork = high * r.uniform(.30, .38)
        def grow(p, d, l, rad, deep):
            n = 4; q = p
            for i in range(n): d = (d + Vector(r.normal(0, .13, 3)) + Vector((0, 0, .10 if deep < 3 else -.03)) + WIND * .02).normalized(); e = q + d * l / n; S.append((q, e, rad * (1 - .3 * i / n), rad * (1 - .3 * (i + 1) / n))); q = e; deep > 2 and T.append((q, d))
            if deep == 5: return
            m = 3 if r.random() < (.75 if deep < 3 else .45) else 2; a0 = r.uniform(0, 6.283); u = d.cross(Vector((.3, .2, 1))).normalized(); v = d.cross(u)
            for i in range(m): a = a0 + i * 6.283 / m + r.normal(0, .3); s = r.uniform(.45, .85); grow(q, (d * math.cos(s) + (u * math.cos(a) + v * math.sin(a)) * math.sin(s)).normalized(), l * r.uniform(.62, .84), rad * .62, deep + 1)
        q = base
        for i in range(5): e = base + Vector((.10 * math.sin(i + seed), .06 * math.sin(2 * i), fork * (i + 1) / 5)); S.append((q, e, .15 - .008 * i, .142 - .008 * i)); q = e
        for i in range(4): a = i * 1.571 + r.uniform(-.4, .4); grow(q, Vector((math.cos(a) * .72, math.sin(a) * .72, .75)).normalized(), wide * .36, .075, 1)
        k = np.array([t[0] for t in T]); scale = np.array([wide / max(np.percentile(abs(k[:, 0] - x), 96), .1), wide / max(np.percentile(abs(k[:, 1] - y), 96), .1), (top - fork - GROUND) / max(np.percentile(k[:, 2], 98) - fork - GROUND, .1)]); fit = lambda p: Vector((x + (p.x - x) * scale[0], y + (p.y - y) * scale[1], GROUND + fork + (p.z - GROUND - fork) * scale[2])) if p.z > GROUND + fork else p
        rods('limbs', [(fit(a), fit(b), c, d) for a, b, c, d in S], BARK, 6); G = {0: [], 1: [], 2: [], 3: []}
        for p, d in T:
            if r.random() > .86 * dense: continue
            p = fit(p); c = int(r.integers(3))
            for _ in range(int(r.integers(9, 22))):
                o = p + Vector(r.normal(0, 1, 3) * (.17, .17, .12)); u = (Vector(r.normal(0, 1, 3)) * .6 + d * .5 + Vector((0, 0, -.75)) + WIND * .3).normalized(); q = u.cross(Vector(r.normal(0, 1, 3))).normalized(); s = r.uniform(.055, .10); G[c].append([o, o + u * s * .5 + q * s * .27, o + u * s, o + u * s * .5 - q * s * .27])
        leaves('tree_leaf', G)
    grown('tree', make, x, y, (x, y, GROUND + (top - GROUND) * .66), wide, own)

def plants():
    fan_palm(5.95, -1.7, 8.1, 1.18, (.45, 0), .06, 1.5); feather_palm(11.7, -1.5, 1.9, 1.0, (-.35, 0), .37); fan_palm(-4.85, 6.0, 9.4, 1.15, (.5, .1), .68, 1.9); feather_palm(-9.4, -1.5, 1.6, .95, (.45, 0), .22)
    fan_palm(4.75, 25, 10.6, 1.2, (-.3, 0), .50, 1.7); fan_palm(-4.85, 31, 11.6, 1.2, (.4, 0), .90, 2.0); fan_palm(4.75, 42, 11.2, 1.2, (.5, 0), .14, 1.4); fan_palm(-4.85, 58, 12.6, 1.2, (.3, 0), .44, 1.8); fan_palm(4.75, 63, 11.8, 1.2, (-.3, 0), .76, 1.6); fan_palm(23.5, 27, 13.2, 1.35, (.6, 0), .30, 1.8); fan_palm(28.5, 34, 12.0, 1.3, (-.5, 0), .82, 1.4)
    tree(17.2, -1.5, .5, 2.5, .58, seed=3); tree(-4.75, 1.6, -.2, 2.0, .80, seed=4); tree(4.85, 8.2, .1, 1.9, .18, seed=5); tree(-4.75, 25, .4, 2.1, .62, seed=6); tree(4.85, 34, .6, 2.1, .96, seed=7); tree(-14.6, -1.5, .1, 2.5, .47, seed=8)
placed(plants, ST)

# ------------------------------------------------------------------ light: the cloud, and all the lamps above
i = bpy.data.images.load(os.path.abspath(f'{work}/sky.exr')); sw, sh = i.size; a = np.empty(sw * sh * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(sh, sw, 4)[..., :3].astype(np.float64); SA, SB = street_sky.A, street_sky.B; b = np.linspace(*SB, sh)[:, None]; al = np.linspace(*SA, sw)[None]; sm = lambda lo, hi, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - lo) / (hi - lo), 0, 1))
mid = np.median(a.reshape(-1, 3)[::31], axis=0); y = a @ (.2126, .7152, .0722); k = (y / np.median(y))[..., None]; a = a * k ** .75 * (.052 / np.median(y)); a *= (.90, .95, 1.24); a *= (.50 + .95 * np.exp(-(b / .19) ** 2))[..., None]      # darker overhead than it was photographed, the last light low behind the roofs, a little colder
even = a[(b[:, 0] > .30) & (b[:, 0] < .50)][:, (al[0] > 0) & (al[0] < .95)].mean((0, 1)); a = a + (even - a) * (sm(.235, .385, b))[..., None]                                # the page stretches the top row upwards: it has to be one tone
low = np.exp(-b / .10); a = a * (1 + .25 * low[..., None]) + (np.exp(-((al - .36) / .5) ** 2) * np.exp(-b / .09))[..., None] * np.array((.085, .046, .026)); a = a + (np.array(HAZE) - a) * (sm(.075, 0, b) * .55 + sm(.24, .02, b) * .40)[..., None]
j = bpy.data.images.new('sky', sw, sh, float_buffer=True); j.colorspace_settings.name = 'Non-Color'; j.pixels.foreach_set(np.dstack([a, np.ones((sh, sw))]).astype(np.float32).ravel()); j.pack()
w = bpy.data.worlds.new('w'); scene.world = w; s = Nodes(w); d = s('SeparateXYZ', {0: s('TexCoord').outputs['Generated']}).outputs; y = s.calc('MAXIMUM', d[1], .02); t = s('TexImage', {0: s('CombineXYZ', {0: s.calc('DIVIDE', s.calc('SUBTRACT', s.calc('DIVIDE', d[0], y), SA[0]), SA[1] - SA[0]), 1: s.calc('DIVIDE', s.calc('SUBTRACT', s.calc('DIVIDE', d[2], y), SB[0]), SB[1] - SB[0])}).outputs[0]}, extension='EXTEND'); t.image = j
e = tuple(float(x) for x in even); L = s.mix(s.ramp(d[1], .30, .12), t.outputs[0], (*e, 1)); s.L(L, s.n['Background'].inputs[0]); s.n['Background'].inputs[1].default_value = 1.0

# ------------------------------------------------------------------ camera: its frame is the picture
c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); o.location = EYE; o.rotation_euler = (math.pi / 2, 0, 0); scene.camera = o; d = BACK + FAR - EYE.y; c.sensor_fit = 'HORIZONTAL'; c.sensor_width = 36; c.lens = 36 * d / W; c.shift_x = (X0 + W / 2 - EYE.x) / W; c.shift_y = (Z0 + H / 2 - EYE.z) / W; c.clip_end = 2000
gpu('street'); k = scene.cycles; k.use_adaptive_sampling = True; k.adaptive_threshold = .01; k.max_bounces = 8; k.diffuse_bounces = 4; k.transparent_max_bounces = 32; k.sample_clamp_indirect = 3; k.use_light_tree = True; k.caustics_reflective = k.caustics_refractive = False
r = scene.render; r.resolution_x, r.resolution_y = WIDE, round(WIDE * H / W); scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'; scene.view_settings.exposure = 0; i = r.image_settings; i.file_format = 'OPEN_EXR'; i.color_depth = '16'; i.color_mode = 'RGBA'; r.filter_size = 1.3
np.save(f'{work}/spots.npy', np.array([[(p[0] - EYE.x) / (p[1] - EYE.y), (p[2] - EYE.z) / (p[1] - EYE.y), p[1] - EYE.y] for p in SPOTS])); print('faces', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'), 'lights', sum(o.type == 'LIGHT' for o in bpy.data.objects))
def shoot(part): r.filepath = os.path.abspath(f'{work}/{part}.exr'); bpy.ops.render.render(write_still=True)
def show(plants, back):
    """1 seen, 0 only as light, shadow and mirror image, -1 a hole in the picture."""
    for o in PLANTS: o.visible_camera = plants > 0; o.visible_glossy = back > 0; o.is_holdout = False                 # their mirror images stay with the panes and the asphalt
    for o in BACK_:
        if o.type == 'MESH': o.is_holdout = back < 0
    r.film_transparent = back < 0
if 'full' in PARTS: show(1, 1); k.samples = SPP; shoot('full')
if 'back' in PARTS: show(0, 1); k.samples = SPP; shoot('back')
if 'plants' in PARTS: show(1, -1); k.samples = SPP; shoot('plants')
def flat(m, s, color): s.L(s('Emission', {0: color, 1: 1.0}).outputs[0], s.n['Material Output'].inputs[0])
if 'move' in PARTS or 'ground' in PARTS:
    k.use_denoising = False; k.use_adaptive_sampling = False; k.samples = 48; scene.world = None; k.max_bounces = 0; k.diffuse_bounces = 0
    for name, (m, s, mask) in ALL.items():
        if m in (*LEAF, DRY, BARK, PALM_BARK): flat(m, s, s('Attribute', attribute_name='sway', attribute_type='GEOMETRY').outputs['Vector'])
        else: flat(m, s, s('CombineXYZ', {0: 0.0, 1: 0.0, 2: mask}).outputs[0] if mask else (0, 0, 0, 1))
    if 'move' in PARTS: show(1, -1); shoot('move')
    if 'ground' in PARTS: show(0, 1); shoot('ground')

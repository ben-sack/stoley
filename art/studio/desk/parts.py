"""Shared by the pieces in this folder: materials with the marks of use, lettering, and shapes with real edges.

Everything is built in metres round its own origin with its front to -Y, standing on z 0, as in art/studio/common.py.
Lettering is set in the site's own typeface (Special Gothic, OFL) and drawn here; no maker's file, photograph or font is used."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ART = os.path.dirname(os.path.dirname(HERE))
if ART not in sys.path: sys.path.insert(0, ART)
from studio.common import *
FONTS = os.path.dirname(ART) + "/components/proto-a/fonts/"; HERE_DESK = os.path.dirname(os.path.abspath(__file__))
UP = Matrix.Rotation(math.pi / 2, 4, 'X')                                 # a drawing in x, y becomes x, z and looks to -Y

# ------------------------------------------------------------------ materials
class Look:
    """A Principled material with a few hands' worth of node helpers."""
    def __init__(s, name, color=(.5, .5, .5), rough=.5, metal=0., spec=None, two_sided=False):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.m.use_backface_culling = not two_sided
        s.set('Base Color', (*color, 1)); s.set('Roughness', rough); s.set('Metallic', metal)
        if spec is not None: s.set('Specular IOR Level', spec)
    def put(s, sock, v): s.t.links.new(v, sock) if isinstance(v, bpy.types.NodeSocket) else setattr(sock, 'default_value', v)
    def set(s, k, v): s.put(s.b.inputs[k], v); return s
    def n(s, kind, inputs={}, **kw):
        x = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in inputs.items(): s.put(x.inputs[k], v)
        return x
    def math(s, op, a, b=0., c=0.): return s.n('Math', {0: a, 1: b, 2: c}, operation=op).outputs[0]
    def ramp(s, v, a, b, c=0., d=1.): return s.n('MapRange', {0: v, 1: a, 2: b, 3: c, 4: d}, interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b, blend='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=blend); s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b); return x.outputs[2]
    def co(s, stretch=None):
        c = s.n('TexCoord').outputs['Object']; return s.n('Mapping', {0: c, 3: stretch}).outputs[0] if stretch else c
    def noise(s, scale, detail=3., stretch=None, rough=.5): return s.n('TexNoise', {0: s.co(stretch), 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs[0]
    def up(s): return s.n('SeparateXYZ', {0: s.n('NewGeometry').outputs['Normal']}).outputs[2]
    def used(s, color, rough, dust=.10, prints=.06, edge=None, dust_color=(.30, .27, .23)):
        """Handled for a few years and looked after: a breath of dust on what looks up, dull prints, a tone that is not quite even."""
        c = s.mix(s.ramp(s.noise(7., 2.), .3, .7, 0., .06), (*color, 1), (*(q * .72 for q in color), 1)) if not isinstance(color, bpy.types.NodeSocket) else color
        if edge: c = s.mix(s.ramp(s.n('NewGeometry').outputs['Pointiness'], .515, .60, 0., .6), c, (*edge, 1))
        veil = s.math('ADD', .16, s.math('MULTIPLY', s.noise(38., 3.), .10)); speck = s.math('MULTIPLY', s.ramp(s.noise(950., 1.), .73, .78), .9); d = s.math('MULTIPLY', s.ramp(s.up(), .55, 1., 0., dust), s.math('ADD', veil, speck)); s.set('Base Color', s.mix(d, c, (*dust_color, 1)))
        r = s.math('ADD', rough, s.math('MULTIPLY', s.ramp(s.noise(22., 3.), .50, .66), prints)); s.set('Roughness', s.math('ADD', r, s.math('MULTIPLY', d, .8))); return s
    def grain(s, scale, strength, dist=.0002, stretch=None, detail=2.): s.set('Normal', s.n('Bump', {'Strength': strength, 'Distance': dist, 'Height': s.noise(scale, detail, stretch)}).outputs[0]); return s

_made = {}
def once(name, make):
    if name not in _made: _made[name] = make()
    return _made[name]
def plain(name, color, rough=.5, metal=0., **k): return once(name, lambda: Look(name, color, rough, metal, **k).m)
def lit(name, color, strength): return once(name, lambda: mat(name, color=tuple(c * .1 for c in color), rough=.4, emit=color, emit_strength=strength))
INK = lambda: plain('dk_ink', (.62, .62, .60), .55)
def rubber(): return once('dk_rubber', lambda: Look('dk_rubber', spec=.35).used((.020, .020, .021), .62, .16, .05).grain(1400., .10).m)
def moulded(name, color, rough=.46, grain=.18, dust=.10): return once(name, lambda: Look(name, spec=.45).used(color, rough, dust).grain(2600., grain, .0001).m)        # ABS with the fine spark texture of its mould
def powder(name, color, rough=.50, grain=.35, metal=0.): return once(name, lambda: Look(name, metal=metal).used(color, rough, .10).grain(1500., grain, .00015).m)     # powder coat: soft orange peel
def anodised(name, color, rough=.34, stretch=(3, 1200, 1200)): return once(name, lambda: Look(name, metal=1.).used(color, rough, .06, .08).grain(1., .06, .00004, stretch).m)
def steel(): return once('dk_steel', lambda: Look('dk_steel', metal=1.).used((.50, .49, .47), .30, .04, .08).m)
def dark_screw(): return once('dk_screw', lambda: Look('dk_screw', metal=1.).used((.055, .054, .053), .36, .05, .06, edge=(.30, .29, .27)).m)

# ------------------------------------------------------------------ shapes
def new(name, verts, faces, m, parent=None, sharp=35, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.materials.append(m) if not isinstance(m, (list, tuple)) else [me.materials.append(q) for q in m]; me.update(); me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray([uv[i] for f in faces for i in f], np.float32).ravel())
    return link(bpy.data.objects.new(name, me), parent)

def skin(name, loops, m, parent=None, cap=(False, False), sharp=35, closed=True):
    """Faces between loops of equal length. Loops run anticlockwise seen from the side the last one looks to."""
    V = [p for l in loops for p in l]; n = len(loops[0]); F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(loops) - 1) for i in range(n if closed else n - 1)]
    if cap[0]: F.append(tuple(range(n))[::-1])
    if cap[1]: F.append(tuple(range((len(loops) - 1) * n, len(loops) * n)))
    return new(name, V, F, m, parent, sharp)

def rrect(w, h, r, n=5, cx=0., cy=0.):
    """Rectangle with round corners, anticlockwise."""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6); return [(cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)) for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in (math.pi / 2 * (k + i / n) for i in range(n + 1))]

def slab(name, w, d, h, m, M=None, r=.002, bev=.0006, steps=2, n=5, parent=None, bottom=False):
    """A block w x d standing h high on its place, round in plan, its top edge rolled over by bev."""
    L = [[(x, y, 0.) for x, y in rrect(w, d, r, n)], [(x, y, h - bev) for x, y in rrect(w, d, r, n)]]
    for i in range(1, steps + 1): a = math.pi / 2 * i / steps; q = bev * (1 - math.cos(a)); L.append([(x, y, h - bev + bev * math.sin(a)) for x, y in rrect(w - 2 * q, d - 2 * q, max(r - q, .00005), n)])
    o = skin(name, L, m, parent, (bottom, True)); o.matrix_world = M or Matrix(); return o

def turned(name, prof, m, M=None, segs=64, parent=None, sharp=32): o = lathe(name, prof, (0, 0, 0), m, segs, parent, smooth=sharp); o.matrix_world = M or Matrix(); return o
def front(x, z, y=0.): return Matrix.Translation((x, y, z)) @ UP                  # something that stands on a front panel: its own z looks to -Y

_font = {}
def words(name, body, cap, m, M, font='text', align='CENTER', depth=0., track=1., sx=1., res=3, parent=None):
    """Lettering; cap is the height of a capital in metres. depth > 0 makes raised letters."""
    if font not in _font: _font[font] = bpy.data.fonts.load(FONTS + font + '.woff2')
    def make(t, size, d=0.):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = _font[font]; c.size = size; c.align_x = align; c.resolution_u = res; c.space_character = track; c.extrude = d / 2; c.fill_mode = 'BOTH' if d else 'FRONT'
        if d: c.bevel_depth = d * .16; c.bevel_resolution = 0
        o = bpy.data.objects.new('t', c); COL.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return me
    if (font, 'cap') not in _font: _font[font, 'cap'] = max(v.co.y for v in make('H', 1).vertices)
    me = make(body, cap / _font[font, 'cap'], depth)
    if not me.polygons: raise RuntimeError(f'{font} has no letters for {body!r}')
    me.transform(Matrix.Translation((0, 0, depth / 2)) @ Matrix.Diagonal((sx, 1, 1, 1))); me.materials.clear(); me.materials.append(m); me.name = name; o = link(bpy.data.objects.new(name, me), parent); o.matrix_world = M; return o

def join(name, obs):
    """One object of many; keeps places and materials."""
    obs = [o for o in obs if o.type == 'MESH']; bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT') if bpy.ops.object.select_all.poll() else None
    with bpy.context.temp_override(active_object=obs[0], object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
    obs[0].name = name; return obs[0]

def tris(obs): return sum(len(p.vertices) - 2 for o in obs if o.type == 'MESH' for p in o.data.polygons)
def cable(name, pts, r=.0032, m=None, res=8): return tube(name, pts, r, m or rubber(), None, res)

def only(light, obs, name):
    """The light reaches these pieces and nothing else in the room."""
    c = bpy.data.collections.new(name); [c.objects.link(o) for o in obs if o.type == 'MESH']; light.light_linking.receiver_collection = c; return light

def prism(name, poly, z0, z1, m, bev=.001, seg=3, parent=None, M=None, rim=None):
    """A plate with any outline (x, y), anticlockwise, from z0 up to z1, its upper edges rounded over by bev."""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in poly]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); top = [v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]
    for v in top: v.co.z = z1
    if bev: bmesh.ops.bevel(bm, geom=[g for g in bm.edges if all(v.co.z > z1 - 1e-7 for v in g.verts)], offset=bev, segments=seg, profile=.5, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = finish(bm, name, m, (0, 0, 0), parent, None, 'z', 40); o.matrix_world = M or Matrix(); return o

def cut(o, tools):
    """Takes the tools away from o."""
    bpy.context.view_layer.update()
    for t in tools:
        k = o.modifiers.new('cut', 'BOOLEAN'); k.object = t; k.solver = 'EXACT'
    bpy.context.view_layer.update(); mats = list(o.data.materials); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; me.materials.clear(); [me.materials.append(q) for q in mats]
    me.polygons.foreach_set('material_index', [min(p.material_index, len(mats) - 1) for p in me.polygons]); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(40)); [bpy.data.objects.remove(t) for t in tools]; return o

def ribbed(name, r, h, m, M, teeth=24, deep=.0004, top=None, line=None, taper=.96, parent=None, dome=.0004):
    """A knob: ribbed skirt, small round at the top edge, a cap, and a pointer line drawn from the middle outwards. line: (material, inner radius, width)."""
    n = teeth * 4; g = lambda q, k: [(q - deep * k * (.5 - .5 * math.cos(2 * math.pi * i * teeth / n))) for i in range(n)]; L = []
    for q, z, k in ((r, 0, 1), (r, h * .06, 1), (r * taper, h - .0010, 1), (r * taper - .0003, h - .0004, .6), (r * taper - .0010, h, 0)): L.append([(a * math.cos(2 * math.pi * i / n), a * math.sin(2 * math.pi * i / n), z) for i, a in enumerate(g(q, k))])
    o = skin(name, L, m, parent, (False, True)); o.matrix_world = M; out = [o]; R = r * taper - .0012
    if top: t = turned(name + '_cap', [(R, h - .0002), (R - .0004, h + .0002), (R * .5, h + dome), (0, h + dome * 1.1)], top, M, 40, parent); out.append(t)
    if line: lm, r0, w = line; out.append(skin(name + '_line', [[(-w / 2, r0, h + dome + .00025), (w / 2, r0, h + dome + .00025), (w / 2, R + .0006, h + .0004), (-w / 2, R + .0006, h + .0004)][::-1]], lm, parent, (True, False))); out[-1].matrix_world = M
    return out
def moved(before, M):
    """Everything made since `before`, moved by M."""
    bpy.context.view_layer.update(); obs = [o for o in bpy.data.objects if o not in before]
    for o in obs:
        if o.parent is None: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update(); return obs

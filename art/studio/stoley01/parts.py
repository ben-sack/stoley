"""Geometry helpers for STOLEY-01: meshes from outlines, so that every edge has a real bevel and faces stay few.
Lengths in millimetres here; mesh() writes metres. Outlines run anticlockwise seen from the outside."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, ROOT + '/art/after-hours')
from scene.kit import *

FONTS = ROOT + '/components/proto-a/fonts/'      # Special Gothic, the site's own typeface. SIL Open Font License 1.1
MM = .001
SIDEWAYS = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # (y, z, x) to (x, y, z): for profiles drawn from the side


# ------------------------------------------------------------------ outlines
def rrect(w, h, r, n=3, cx=0, cy=0):
    """Rectangle with round corners."""
    if not n: return [(cx + sx * w / 2, cy + sy * h / 2) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    r = max(r, .01); out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = math.pi / 2 * (k + i / n); out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out

def circle(r, n=32, cx=0, cy=0): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

def knurl(r, depth, teeth): return [((r - depth * (i % 2)) * math.cos(math.pi * i / teeth), (r - depth * (i % 2)) * math.sin(math.pi * i / teeth)) for i in range(2 * teeth)]

def fillet(poly, n=5):
    """Round the corners of [(x, y, radius), ...]. Works for inside corners too."""
    out = []
    for i, (x, y, r) in enumerate(poly):
        p = Vector((x, y)); a = (Vector(poly[i - 1][:2]) - p); b = (Vector(poly[(i + 1) % len(poly)][:2]) - p); la, lb = a.length, b.length; a.normalize(); b.normalize()
        half = math.acos(max(-1, min(1, a.dot(b)))) / 2
        if r <= 0 or half > math.pi / 2 - .01: out.append((x, y)); continue
        d = min(r / math.tan(half), la * .49, lb * .49); r = d * math.tan(half); c = p + (a + b).normalized() * (r / math.sin(half))
        s = p + a * d - c; e = p + b * d - c; turn = math.atan2(s.x * e.y - s.y * e.x, s.dot(e)); a0 = math.atan2(s.y, s.x)
        out += [(c.x + r * math.cos(a0 + turn * k / n), c.y + r * math.sin(a0 + turn * k / n)) for k in range(n + 1)]
    return out

def grow(poly, d):
    """Move every edge of [(x, y, radius), ...] outwards by d. Outside corners get rounder, inside ones tighter."""
    out = []
    for i, (x, y, r) in enumerate(poly):
        p, a, b = Vector((x, y)), Vector(poly[i - 1][:2]), Vector(poly[(i + 1) % len(poly)][:2])
        u, v = (p - a).normalized(), (b - p).normalized(); nu, nv = Vector((u.y, -u.x)), Vector((v.y, -v.x)); k = nu + nv
        q = p + k * (d / max(.2, 1 + nu.dot(nv))); convex = u.x * v.y - u.y * v.x > 0
        out.append((q.x, q.y, max(.05, r + (d if convex else -d)) if r else 0))
    return out


# ------------------------------------------------------------------ meshes
class Geo:
    """Collects faces of one mesh, with several materials."""
    def __init__(s): s.v, s.f, s.m, s.mats = [], [], [], []
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def face(s, pts, m):
        k = len(s.v); s.v += pts; s.f.append(list(range(k, k + len(pts)))); s.m.append(s.slot(m))
    def rings(s, rings, m, M=Matrix(), bottom=True, top=True):
        """rings: [(outline, z), ...] from bottom to top, all with the same number of points. m may be a list: bottom, each band, top."""
        k = len(s.v); n = len(rings[0][0]); j = [s.slot(q) for q in (m if isinstance(m, (list, tuple)) else [m] * (len(rings) + 1))]
        for o, z in rings:
            assert len(o) == n; s.v += [M @ Vector((x, y, z)) for x, y in o]
        for a in range(len(rings) - 1):
            for i in range(n): q = (i + 1) % n; s.f.append([k + a * n + i, k + a * n + q, k + a * n + n + q, k + a * n + n + i]); s.m.append(j[a + 1])
        if bottom: s.f.append([k + i for i in reversed(range(n))]); s.m.append(j[0])
        if top: s.f.append([k + (len(rings) - 1) * n + i for i in range(n)]); s.m.append(j[-1])
    def turned(s, prof, m, M=Matrix(), n=32, bottom=False, top=True): s.rings([(circle(max(r, .001), n), z) for r, z in prof], m, M, bottom, top)
    def slab(s, w, h, z0, z1, m, M=Matrix(), r=1, bev=.3, n=3, cx=0, cy=0, bottom=True):
        s.rings([(rrect(w, h, r, n, cx, cy), z0), (rrect(w, h, r, n, cx, cy), z1 - bev), (rrect(w - 2 * bev, h - 2 * bev, r - bev, n, cx, cy), z1)], m, M, bottom)
    def add(s, me, m, M=Matrix()):
        """A mesh that already exists, for example lettering in millimetres."""
        k = len(s.v); j = s.slot(m); s.v += [M @ v.co for v in me.vertices]
        for p in me.polygons: s.f.append([k + i for i in p.vertices]); s.m.append(j)
    def mesh(s, name, sharp=28, weighted=False, uv=.25):
        me = bpy.data.meshes.new(name); me.from_pydata([Vector(v) * MM for v in s.v], [], s.f)
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', s.m); me.update()
        return shade(me, sharp, weighted, uv)

def shade(me, sharp=28, weighted=False, uv=.25):
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if uv: uv_box(me, uv, 'x')
    if not weighted: return me
    o = bpy.data.objects.new('tmp', me); COL.objects.link(o); w = o.modifiers.new('n', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 100
    out = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); out.name = me.name
    n = me.name; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); out.name = n; return out

def cut(me, tool):
    """me minus tool, both meshes in the same space."""
    a, b = (bpy.data.objects.new(n, x) for n, x in (('cut_a', me), ('cut_b', tool))); COL.objects.link(a); COL.objects.link(b)
    d = a.modifiers.new('d', 'BOOLEAN'); d.operation = 'DIFFERENCE'; d.solver = 'EXACT'; d.material_mode = 'TRANSFER'; d.object = b
    out = bpy.data.meshes.new_from_object(a.evaluated_get(bpy.context.evaluated_depsgraph_get())); n = me.name
    for o in (a, b): bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me); bpy.data.meshes.remove(tool); out.name = n; return out

def node(name, me, M, parent, mats=None):
    """An object with its own origin. Meshes are shared, so a material that differs sits on the object, not on the mesh."""
    o = bpy.data.objects.new(name, me); o.parent = parent; o.matrix_local = Matrix.Translation(M.translation * MM) @ M.to_3x3().to_4x4(); COL.objects.link(o)
    for i, m in (mats or {}).items(): o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = m
    return o

def tris(objects): return sum(len(p.vertices) - 2 for o in objects if o.type == 'MESH' for p in o.data.polygons)


# ------------------------------------------------------------------ lettering
_font, _cap = {}, {}
def text(body, cap, font='expanded', align='CENTER', res=2, track=1.0):
    """Lettering as a flat mesh in millimetres. cap is the height of a capital letter; the baseline is at y 0."""
    if font not in _font: _font[font] = bpy.data.fonts.load(FONTS + font + '.woff2')
    def make(t, size):
        c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = _font[font]; c.size = size; c.align_x = align; c.resolution_u = res; c.fill_mode = 'FRONT'; c.space_character = track
        o = bpy.data.objects.new('t', c); COL.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return me
    if font not in _cap: _cap[font] = max(v.co.y for v in make('H', 1).vertices)
    me = make(body, cap / _cap[font])
    if not me.polygons: raise RuntimeError(f'{font} has no letters for {body!r}')
    return me

def width(me): xs = [v.co.x for v in me.vertices]; return max(xs) - min(xs)

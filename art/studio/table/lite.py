"""The DJ console for the browser. web.py calls it; the shapes come from the same functions that built the approved stills, with fewer sides and without loose print.

  names = build(out, render)      after room.build(), with STUDIO_LITE=1. Takes the old bench away, puts the console in its place and returns the names of all meshes that belong in table.glb.
                                  render: draw the pictures, too. They stay as at_*.npy in `out`; a later call takes those.
  LIVE                            meshes of table.glb without baked light, each a surface of its own: cdj1_screen, cdj2_screen, cdj1_jog_ring, cdj2_jog_ring, djm_meters
  MAT                             the three materials: table_atlas, table_light, deck_atlas
  charts(o)                       the light's coordinates: machines and records as flat charts, the rest cut up as everywhere else
  split(o)                        takes the crate out of the joined mesh, so that the page can hide it

Everything readable, every knob's top and every record's spine is one picture, seen from straight above (from the front for the records) and rendered from the full models with the shade in their corners.
What stands upright takes one plain colour from the same picture. So the whole console is one material and one draw call."""
import shutil
from contextlib import contextmanager
from .tools import *
from . import tools, console, deck, extras, player, mixer

N, ND, NL = 2048, 1024, 1024                                               # pixels: console, live deck, what shines
LIVE, MAT, OUT = [], {}, ''
raw_quad, raw_rings = Geo.face, Geo.rings


# ------------------------------------------------------------------ fewer faces
def thin(P, tol):
    """Which points of an open line are needed, so that it moves by no more than tol."""
    keep, todo = {0, len(P) - 1}, [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop(); A, d = Vector(P[a]), Vector(P[b]) - Vector(P[a]); L = d.length; best, k = tol, None
        for i in range(a + 1, b):
            q = Vector(P[i]) - A; t = max(0, min(1, q.dot(d) / L ** 2)) if L > 1e-9 else 0; e = (q - d * t).length
            if e > best: best, k = e, i
        if k: keep.add(k); todo += [(a, k), (k, b)]
    return sorted(keep)
def sides(r): return 8 if r < 4 else 12 if r < 8 else 16 if r < 13 else 24 if r < 22 else 48 if r < 62 else 96

class Lite(Geo):
    """Takes what the machines are made of and keeps what one can see from half a metre."""
    low, floor = 1.9, staticmethod(lambda p: 0)
    def seen(s, P): return max(p.z - Lite.floor(p) for p in P) > Lite.low
    def face(s, pts, m): pass
    def add(s, me, m, M=Matrix()): pass
    def quad(s, pts, m): raw_quad(s, [Vector(p) for p in pts], m)
    def bands(s, m, idx): return [m[0], *(m[j] for j in idx[1:]), m[-1]] if isinstance(m, (list, tuple)) else m
    def lathe(s, prof, m, M, bottom, top):
        if len(prof) > 2 and prof[-1][0] < .6: prof = prof[:-1]; top = True; m = m[:-1] if isinstance(m, (list, tuple)) else m
        R = max(r for r, _ in prof); zs = [z for _, z in prof]
        if max(zs) - min(zs) < .1 and max(r for r, _ in prof) - min(r for r, _ in prof) < 1: return
        if not s.seen([M @ Vector((r * a, r * b, z)) for r, z in prof for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]): return
        i = thin(prof, .3); k = sides(R); lying = abs((M.to_3x3() @ Vector((0, 0, 1))).z) < .7
        raw_rings(s, [(circle(prof[j][0], k), prof[j][1]) for j in i], s.bands(m, i), M, bottom and lying, top and prof[-1][0] > .6)
    def turned(s, prof, m, M=Matrix(), n=32, bottom=False, top=True): s.lathe(prof, m, M, bottom, top)
    def rings(s, rings, m, M=Matrix(), bottom=True, top=True):
        o = [[Vector(p) for p in q] for q, _ in rings]; area = sum(a.cross(b) for a, b in zip(o[0], o[0][1:] + o[0][:1]))
        if area * (rings[-1][1] - rings[0][1]) * M.to_3x3().determinant() < 0: o = [q[::-1] for q in o]; rings = [(q, z) for q, (_, z) in zip(o, rings)]      # drawn clockwise it would be inside out, and what looks up be taken for a side: no print on it
        mid = [sum(q, Vector((0, 0))) / len(q) for q in o]; rr = [[(p - c).length for p in q] for q, c in zip(o, mid)]
        even = max((a - b).length for a, b in zip(o[0], o[0][1:] + o[0][:1])) < .7 * max(rr[0])      # all corners of a rectangle are equally far from its middle, but not from each other
        if len(o[0]) >= 16 and even and all(min(r) > .8 * max(r) for r in rr): return s.lathe([(sum(r) / len(r), z) for r, (_, z) in zip(rr, rings)], m, M @ Matrix.Translation((*mid[0], 0)), bottom, top)
        lying = abs((M.to_3x3() @ Vector((0, 0, 1))).z) < .5; zs = [z for _, z in rings]
        if not lying and max(zs) - min(zs) < .5: return
        P = [M @ Vector((*p, z)) for q, z in zip(o, zs) for p in q]
        if not (max(p.z for p in P) > Lite.low if lying else s.seen(P)): return       # the display's housing is itself the floor its buttons stand on
        big = max(range(len(o)), key=lambda i: sum(rr[i])); P = o[big]; half = max(range(len(P)), key=lambda i: (P[i] - P[0]).length); idx = sorted({*thin(P[:half + 1], .35), *(half + i for i in thin(P[half:] + P[:1], .35) if half + i < len(P))})
        i = thin([(sum(r) / len(r), z) for r, z in zip(rr, zs)], .6) if len(rings) > 2 else [0, 1]
        raw_rings(s, [([o[j][k] for k in idx], zs[j]) for j in i], s.bands(m, i), M, bottom and lying, top)
    def slab(s, w, h, z0, z1, m, M=Matrix(), r=1, bev=.3, n=3, cx=0, cy=0, bottom=True): s.rings([(rrect(w, h, r, n, cx, cy), z0), (rrect(w, h, r, n, cx, cy), z1 - bev), (rrect(w - 2 * bev, h - 2 * bev, r - bev, n, cx, cy), z1)], m, M, False)

def put_(name, geo, M=Matrix(), parent=None, sharp=30, spin=False):
    o = bpy.data.objects.new(name, geo.mesh(name, 40, False, None) if geo.f else None); o.parent = parent; o.matrix_local = Matrix.Translation(M.translation * MM) @ M.to_3x3().to_4x4(); COL.objects.link(o)
    if name.endswith('_jog_ring'): LIVE.append(name)
    return o
def disc_(g, r, m, M=Matrix(), n=48, dip=0, rows=5, r0=.6):
    P = [M @ Vector((x, y, 0)) for x, y in circle(r, sides(r))]
    if g.seen(P): g.quad(P, m)
nothing = lambda *a, **k: None

def base(name, root, x0, x1, y0, y1, m, M=Matrix(), z=-6):
    """A machine's face as one sheet, with the edge that stands out of the wood."""
    g = Lite(); P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; g.quad([M @ Vector((*p, 0)) for p in P], m); [g.quad([M @ Vector(q) for q in ((*a, z), (*b, z), (*b, 0), (*a, 0))], m) for a, b in zip(P, P[1:] + P[:1])]; return put_(name + '_base', g, Matrix(), root)
def sheet_(name, outer, holes, z0, z1, m, parent, M=Matrix(), bevel=.45):
    if name.endswith('_plate'): x, y = zip(*outer); return base(name, parent, min(x), max(x), min(y), max(y), m, M)
    g = Lite(); g.rings([(outer, z0), (outer, z1)], m, M); return put_(name, g, Matrix(), parent)
def rim_(ring):
    """The jog wheel's edge with its 24 hollows, four steps each."""
    g = Lite(); k = 96; hollow = lambda r, i: 2.1 * max(0, 1 - ((r - 94.2) ** 2 + (94.2 * 2 * math.pi / k * min(i % 4, 4 - i % 4)) ** 2) / 8.7 ** 2) ** .8; P = [[(r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), 4.2 + 7 * min(1, (103.6 - r) / 17.5) ** .8 - hollow(r, i)) for i in range(k)] for r in (103.6, 99.4, 94.2, 89.0, 84.6)]
    g.v = [Vector(p) for row in P for p in row]; g.f = [[a * k + i, a * k + (i + 1) % k, (a + 1) * k + (i + 1) % k, (a + 1) * k + i] for a in range(4) for i in range(k)]; g.m = [g.slot(player.RIM)] * len(g.f); return g

def screen_(name, p, root, title, number, remain, seed):
    """The whole display as one sheet that shines."""
    g = Lite(); g.quad([p.T(x, y, .05).translation for x, y in ((397, 580), (1122, 580), (1122, 183), (397, 183))], player.T_W); put_(name + '_screen', g, Matrix(), root); LIVE.append(name + '_screen')
_lamps = []
def meters_(p, root, name, tag, x, on, names, lx, reds, wide=False):
    """All six meters are one mesh of 90 lamps: channels 1 to 4, left, right, each from the top down. A lamp is lit or dark by the cell its corners point at."""
    for i in range(15): y = 383 + i * 31.1; c = 2 if i < reds[0] else 1 if i < reds[0] + reds[1] else 0; _lamps.append(([p.T(a, b, .45).translation for a, b in ((x - 4.7, y + 11), (x + 4.7, y + 11), (x + 4.7, y - 11), (x - 4.7, y - 11))], (mixer.M_G, mixer.M_A, mixer.M_R)[c] if 15 - i <= on else mixer.M_OFF[c]))

def platter_(name, parent, R, top, light, z=0):
    small = R < 160; k = 96; P = Matrix.Translation((0, 0, -z)); hi = top - 3.0; r1 = R - (5.6 if small else 15.5); lo = 4.0; q = R - 7 if small else 147.5; g = Lite(); low, Lite.low = Lite.low, -1e9
    raw_rings(g, [(circle(r, k), h) for r, h in ((R - .2, 1.2), (R, 2.6), (R - 1.0, lo))], deck.ALUM, P, False, False); raw_rings(g, [(circle(r, k), h) for r, h in ((r1 + .6, hi - .8), (r1 - .5, hi), (q, hi))], deck.ALUM, P, False, False); raw_rings(g, [(circle(r, k), h) for r, h in ((q, hi), (q - .3, top))], deck.felt(light), P, False, True); raw_rings(g, [(circle(r, 12), h) for r, h in ((3.55, top - 1), (3.55, top + 9.0), (2.0, top + 11.4))], deck.CHROME2, P, False, True); put_(name + '_top', g, Matrix(), parent)
    b = Lite(); raw_rings(b, [(circle(R - 1.0, k), lo), (circle(r1 + .6, k), hi - .8)], deck.BAND, P, False, False); put_(name + '_band', b, Matrix(), parent); Lite.low = low
def body_(name, root, T, *a, _real=deck.body):
    Lite.floor = staticmethod((lambda p: T.translation.z if p.z > .6 * T.translation.z else 0) if T.translation.z > 1 else (lambda p: 0)); _real(name, root, T, *a); Lite.floor = staticmethod(lambda p: 0)
def arm_(name, par, hs, length=1.0, _real=deck.arm): low, Lite.low = Lite.low, -1e9; _real(name, par, hs, length); Lite.low = low
def tube_(name, pts, radius, m, parent=None, res=6, _real=tools.tube): return _real(name, pts, radius, m, parent, res) if radius > .0007 else None

def player_(name, M, title, number=1, remain='', seed=1, angle=20, _real=player.player):
    t = math.tan(math.radians(10.55)); y0 = (player.O[1] - 612) / player.K; Lite.floor = staticmethod(lambda p: max(0, 3.2 + t * (p.y - y0)) if p.y > y0 - 8 else 0)
    r = _real(name, M, title, number, remain, seed, 75); base(name, r, -160, 160, -198, 198, player.SIDE); Lite.floor = staticmethod(lambda p: 0); return r
def mixer_(name, M, _real=mixer.mixer):
    _lamps.clear(); r = _real(name, M); base(name, r, -166.5, 166.5, -198.2, 198.2, mixer.TOP); g = Lite(); [g.quad(*q) for q in _lamps]; put_(name + '_meters', g, Matrix(), r); LIVE.append(name + '_meters'); return r

ROWS = []
def shelf_(name, x0, x1, z, seed, *a, _real=extras.shelf, **k): ROWS.append((name, x0, x1, z, seed, k)); return _real(name, x0, x1, z, seed, *a, **k)
def sleeve_(g, M, t, tone, worn, title=None, band_=None, label=0):
    h = t / 2; o = lambda *p: M @ Vector(p); [g.quad(q, tone) for q in ([o(-h, 0, 0), o(h, 0, 0), o(h, 0, 314), o(-h, 0, 314)], [o(-h, 0, 314), o(h, 0, 314), o(h, 314, 314), o(-h, 314, 314)], [o(h, 0, 0), o(h, 314, 0), o(h, 314, 314), o(h, 0, 314)], [o(-h, 314, 0), o(-h, 0, 0), o(-h, 0, 314), o(-h, 314, 314)])]
def plank_(name, lo, hi, kind, grain='x', ease=.0008, seg=2, scale=1.5, board=None):
    o = box(name, [b - a for a, b in zip(lo, hi)], [(a + b) / 2 for a, b in zip(lo, hi)], GAP, .002 if name in ('dj_rail', 'dj_end_front_left', 'dj_end_front_right') else 0, 1, scale=None); o['grain'], o['lo'] = grain, list(lo); tools._board.setdefault(board or name, len(tools._board) + 1); return o

@contextmanager
def light_mode():
    """The builders' own names, for as long as they build for the web."""
    swap = [(m, 'Geo', Lite) for m in (tools, player, mixer, deck, extras)] + [(m, 'put', put_) for m in (player, mixer, deck, extras)] + [(m, 'disc', disc_) for m in (player, mixer, deck)] + [(m, 'text', nothing) for m in (tools, player, mixer, deck, extras)] + [(m, 'screw', nothing) for m in (player, mixer, deck)] + [(tools, 'disc', nothing), (player, 'heights', rim_), (player, 'screen', screen_), (mixer, 'meters', meters_), (mixer, 'band', nothing), (deck, 'sheet', sheet_), (deck, 'platter', platter_), (deck, 'body', body_), (deck, 'arm', arm_), (deck, 'tube', tube_), (console, 'player', player_), (console, 'mixer', mixer_), (console, 'plank', plank_), (extras, 'shelf', shelf_), (extras, 'sleeve', sleeve_), (extras, 'plant', nothing), (extras, 'label', nothing)]
    old = [(m, n, getattr(m, n)) for m, n, _ in swap]; [setattr(*q) for q in swap]
    try: yield
    finally: [setattr(*q) for q in old]


# ------------------------------------------------------------------ the pictures: which part of a model lies where. Millimetres to pixels, first row at the bottom
class Field:
    """x0, y0: the corner of the model's piece that lies at pixel X, Y; k, ky: pixels a millimetre."""
    def __init__(s, X, Y, w, h, x0, y0, k, ky=None): s.X, s.Y, s.w, s.h, s.x0, s.y0, s.k, s.ky = X, Y, w, h, x0, y0, k, ky or k
    def at(s, x, y, n): return ((s.X + min(max((x - s.x0) * s.k, .5), s.w - .5)) / n, (s.Y + min(max((y - s.y0) * s.ky, .5), s.h - .5)) / n)
WX, WY, WW = 918, 1006, 1130                                               # the wood: 2.21 m along the grain, 1 mm a pixel across it
F_ = dict(cdj=Field(0, 0, 805, 1030, -161, -200, 2.5), djm=Field(812, 0, 838, 1000, -167.6, -200, 2.5), tt2=Field(0, 1036, 910, 711, -180, -177.75, 2.0), tt=Field(0, 0, 1024, 799, -180, -177.75, 1024 / 455))
COVERS = {n: (300 * i, 1753, 292) for i, n in enumerate(('st_cover_back-to-the-funk', 'st_cover_forget-her', 'st_cover_twilight-zone'))}
WOOD = dict(top=(0, 502), rail=(502, 114.5), up=(618, 50), flat=(670, 48), walnut=(720, 160))      # rows of the wood: first millimetre, height
STROBE = dict(table=(918, 1892), deck=(0, 806)); CELLS = dict(table=(918, 1946, 70), deck=(0, 862, 64), light=(0, 984, 64)); GLASS = [Field(4, 4, 1000, 480, 0, 0, 1), Field(4, 494, 1000, 480, 0, 0, 1)]
cells = dict(table=[], deck=[], light=[])
def plainlook(m):
    """One surface as colour, roughness, metal, glow."""
    if 'look' in m: return tuple(round(q, 4) for q in m['look'])
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); v = lambda k: b.inputs[k].default_value; e = v('Emission Strength'); c = v('Base Color')[:3]; todo = [l.from_node for l in b.inputs['Base Color'].links]; tint = (1, 1, 1); tex = None
    while todo:
        n = todo.pop(); todo += [l.from_node for q in n.inputs for l in q.links]
        if n.type == 'TEX_IMAGE': tex = tex or n.image.filepath
        if n.type == 'MIX' and not n.inputs[7].links: tint = n.inputs[7].default_value[:3]
    if tex: c = to_linear(shrink(pixels(tex), 8, 8)).reshape(-1, 3).mean(0) * np.array(tint)
    return tuple(round(float(q), 4) for q in (*c, v('Roughness') if not tex else .7, v('Metallic'), *(q * e for q in v('Emission Color')[:3])))
def shrink(i, w, h): H, W = i.shape[:2]; y, x = (np.linspace(0, n, m + 1).astype(int) for n, m in ((H, h), (W, w))); return np.add.reduceat(np.add.reduceat(i, y[:-1], 0), x[:-1], 1) / (np.diff(y)[:, None, None] * np.diff(x)[None, :, None])
def cell(sheet, look, dim=1.0):
    q = (*(round(c * dim, 4) for c in look[:3]), *look[3:]); L = cells[sheet]
    if q not in L: L.append(q)
    X, Y, n = CELLS[sheet]; i = L.index(q); s = dict(table=N, deck=ND, light=NL)[sheet]; assert Y + 16 * (i // n + 1) <= s, f'{sheet}: no room for another colour'; return ((X + 16 * (i % n) + 8) / s, (Y + 16 * (i // n) + 8) / s)

# ------------------------------------------------------------------ coordinates
def dress(o, sheet, put_face, material):
    """put_face(polygon, material) gives one point for the whole face, or one for each corner, or None to leave the face as it is."""
    me = o.data; uv = me.uv_layers.active or me.uv_layers.new(name='UVMap'); uv.name = 'UVMap'; own = [s.material for s in o.material_slots] or [None]; mats, idx = [], []
    for p in me.polygons:
        m = own[min(p.material_index, len(own) - 1)]; q = put_face(p, m)
        if q is not None:
            m = material
            for i, k in enumerate(p.loop_indices): uv.data[k].uv = q[i] if isinstance(q, list) else q
        if m not in mats: mats.append(m)
        idx.append(mats.index(m))
    me.materials.clear(); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', idx)
    for s in o.material_slots: s.link = 'DATA'
def chart(o, at, name='lightat'):
    """at(point in the room, face) -> (x, y, number of the chart), in metres."""
    me = o.data; a = me.attributes.new(name, 'FLOAT_VECTOR', 'CORNER'); W = o.matrix_world
    for p in me.polygons:
        for k in p.loop_indices: a.data[k].vector = at(W @ me.vertices[me.loops[k].vertex_index].co, p)
def machine(root, field, sheet, number, strip=True):
    """Everything under root: what looks up takes the picture from above, what stands upright its plain colour, a little darker."""
    R = bpy.data.objects[root]; F = F_[field]; n = dict(table=N, deck=ND)[sheet]; M = R.matrix_world @ (Matrix.Translation((-.055, 0, .0975)) if root == 'turntable' else Matrix()); inv = M.inverted(); keep = {o.name for o in bpy.data.objects['tt_record'].children_recursive}
    for o in [o for o in R.children_recursive if o.type == 'MESH' and o.name not in LIVE and o.name not in keep]:
        W = inv @ o.matrix_world; T = W.to_3x3(); me = o.data
        if o.name.split('.')[0].endswith('_pitch'): b = bmesh.new(); b.from_mesh(me); b.normal_update(); bmesh.ops.delete(b, geom=[f for f in b.faces if (T @ f.normal).normalized().z < -.4], context='FACES'); b.to_mesh(me); b.free()      # its underside would share a place in the light map with its top, and win
        arm = any(q and q.name.endswith('_tonearm') for q in (o.parent, o.parent.parent)); pt = lambda k: W @ me.vertices[me.loops[k].vertex_index].co * 1000
        def face(p, m):
            if o.name.split('.')[0].endswith('_band'):                     # half the ring is one strip of dots
                X, Y = STROBE[sheet]; a = [math.atan2(q.y, q.x) for q in map(pt, p.loop_indices)]; c = T @ p.center; mid = math.atan2(c.y, c.x); a = [mid + (q - mid + math.pi) % (2 * math.pi) - math.pi for q in a]; turn = math.floor(mid / math.pi + 1e-6); z = [pt(k).z for k in p.loop_indices]; lo = min(z); return [((X + (q / math.pi - turn) * 1024) / n, (Y + (46 if v > lo + 1 else 2)) / n) for q, v in zip(a, z)]
            up = (T @ p.normal).normalized().z
            return [F.at(*pt(k)[:2], n) for k in p.loop_indices] if up > .45 and not arm else cell(sheet, plainlook(m), 1 if arm else .7)
        dress(o, sheet, face, MAT[sheet + '_atlas']); low = o.name.split('.')[0].endswith('_base')
        chart(o, lambda q, p: (*(inv @ q)[:2], number + (0 if low else 1)))

END = lambda: ((.41 * .66, .27 * .66, .147 * .66, .6, 0, 0, 0, 0))
def wood(o):
    """The machines' board: its top and the rail as they lie, everything else a piece of the same long planks."""
    g = 'xyz'.index(o.get('grain', 'x')); me = o.data; W = o.matrix_world; n = o.name; lo = min((W @ v.co)[g] for v in me.vertices); hi = max((W @ v.co)[g] for v in me.vertices); off = (sum(map(ord, n)) * .137 % 1) * max(0, 2.21 - hi + lo); T = W.to_3x3()
    px = lambda along, row, mm: ((WX + min(max(along / 2.21, .001), .999) * WW) / N, (WY + WOOD[row][0] + min(max(mm, 1), WOOD[row][1] - 1)) / N)
    def face(p, m):
        q = T @ p.normal; k = max(range(3), key=lambda i: abs(q[i])); P = [W @ me.vertices[me.loops[i].vertex_index].co for i in p.loop_indices]
        if k == g: return cell('table', END())
        if n.startswith('dj_top') or n == 'dj_rail':
            if k == 2: return [px(c.x - console.X0, 'top', (c.y - console.YF) * 1000) for c in P]
            if n == 'dj_rail': return [px(c.x - console.X0, 'rail', (c.z - .700) * 1000) for c in P]
            return cell('table', END(), .7)
        c_ = 3 - g - k; a = min(c[c_] for c in P); wide = max(c[c_] for c in P) - a; row = 'top' if wide > .2 else 'up' if g == 2 else 'flat'; s = min(1, WOOD[row][1] / wide / 1000)
        return [px(c[g] - lo + off, row, (c[c_] - a) * 1000 * s) for c in P]
    dress(o, 'table', face, MAT['table_atlas'])
def other(o):
    """What came with the room: crate, bag, frame, lamp. Cloth, photograph and the lamp's strip keep their own material."""
    me = o.data; W = o.matrix_world; T = W.to_3x3()
    def face(p, m):
        if m.name in ('st_canvas', 'st_photo_pinnacle', 'st_bar_on'): return None
        if m.name in COVERS: X, Y, s = COVERS[m.name]; return [((X + min(max(u.x, .003), .997) * s) / N, (Y + min(max(u.y, .003), .997) * s) / N) for u in (me.uv_layers.active.data[k].uv for k in p.loop_indices)]
        if m.name == 'st_walnut':
            q = T @ p.normal; P = [W @ me.vertices[me.loops[i].vertex_index].co for i in p.loop_indices]; g = 1 if abs(q.x) > .7 else 0; c_ = 2 if abs(q.z) < .7 else 1; return [((WX + (c[g] % 2.2) / 2.21 * WW) / N, (WY + WOOD['walnut'][0] + 2 + (c[c_] % .205) * 750) / N) for c in P] if abs(q.z) < .7 else [((WX + (c.x % 2.2) / 2.21 * WW) / N, (WY + WOOD['walnut'][0] + 80 + (c.y - P[0].y) * 180) / N) for c in P]
        return cell('table', plainlook(m))
    dress(o, 'table', face, MAT['table_atlas'])
def fronts():
    """The records: a strip for each cubby, as tall as it has to be."""
    for i, (name, x0, x1, z, *_) in enumerate(ROWS):
        F = Field(1660, 83 * i, 388, 80, x0 * 1000 - 1, z * 1000, 388 / ((x1 - x0) * 1000 + 2), 80 / 318); F_[name] = F
        for o in [o for o in bpy.data.objects if o.name in (name, name + '_cover')]:
            W = o.matrix_world; me = o.data; T = W.to_3x3(); side = lambda p: (lambda n: abs(n.x) > max(abs(n.y), abs(n.z)))(T @ p.normal)      # the side of a leaning sleeve, seen from the chair: one plain colour and light of its own, or it would repeat the ragged edge of the picture
            dress(o, 'table', lambda p, m: cell('table', plainlook(m), .7) if side(p) else [F.at(q.x * 1000, q.z * 1000, N) for q in (W @ me.vertices[me.loops[k].vertex_index].co for k in p.loop_indices)], MAT['table_atlas']); chart(o, lambda q, p: (0, 0, 0) if side(p) else (q.x, q.z, 20 + i))


# ------------------------------------------------------------------ rendering them
def passes(m):
    """The surface as three flat pictures: its colour with the shade in its corners, roughness with metal, glow."""
    t = m.node_tree; T, L = t.nodes, t.links.new; b = next(n for n in T if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in T if n.type == 'OUTPUT_MATERIAL'); I = b.inputs
    def src(k):
        if I[k].links: return I[k].links[0].from_socket
        v = I[k].default_value
        if isinstance(v, float): n = T.new('ShaderNodeValue'); n.outputs[0].default_value = v
        else: n = T.new('ShaderNodeRGB'); n.outputs[0].default_value = (*v[:3], 1)
        return n.outputs[0]
    def do(kind, op, a, b_, clamp=False):
        n = T.new(kind); n.operation = op
        if clamp: n.use_clamp = True
        for i, q in enumerate((a, b_)): L(q, n.inputs[i]) if hasattr(q, 'links') else setattr(n.inputs[i], 'default_value', q)
        return n
    ao = T.new('ShaderNodeAmbientOcclusion'); ao.samples = 16; ao.inputs['Distance'].default_value = .012; g = T.new('ShaderNodeNewGeometry'); d = do('ShaderNodeVectorMath', 'DOT_PRODUCT', g.outputs['Normal'], (-.127, .317, 1.0)); r = T.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value, r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = .2, 1.2, .40, 1.15; L(d.outputs['Value'], r.inputs[0])
    front = T.new('ShaderNodeValue'); front.name = 'front'; k = do('ShaderNodeMath', 'MULTIPLY_ADD', ao.outputs['AO'], .72); k.inputs[2].default_value = .28; mixd = T.new('ShaderNodeMix'); L(front.outputs[0], mixd.inputs[0]); L(r.outputs[0], mixd.inputs[2]); mixd.inputs[3].default_value = 1.0
    s = do('ShaderNodeMath', 'MULTIPLY', k.outputs[0], mixd.outputs[0]); v = T.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L(src('Base Color'), v.inputs[0]); L(s.outputs[0], v.inputs['Scale'])
    c = T.new('ShaderNodeCombineColor'); c.inputs[0].default_value = 1; L(src('Roughness'), c.inputs[1]); L(src('Metallic'), c.inputs[2]); w = T.new('ShaderNodeVectorMath'); w.operation = 'SCALE'; L(src('Emission Color'), w.inputs[0]); L(src('Emission Strength'), w.inputs['Scale'])
    e = [T.new('ShaderNodeEmission') for _ in range(3)]; [L(q, n.inputs[0]) for q, n in zip((v.outputs[0], c.outputs[0], w.outputs[0]), e)]; return [lambda n=n: L(n.outputs[0], out.inputs[0]) for n in e], front

def picture(name, obs, eye, w, h, W, H, front=False):
    """obs from straight above `eye` (or from the front), w x h millimetres on W x H pixels -> colour, rough and metal, glow, one above the other in the third axis."""
    f = f'{OUT}/at_{name}.npy'; r = scene.render; old = {o.name: o.hide_render for o in bpy.data.objects}; names = {o.name for o in obs}
    for o in bpy.data.objects: o.hide_render = o.name not in names
    sw = {}; mats = {s.material for o in obs for s in o.material_slots if s.material}
    for m in mats: sw[m], z = passes(m); z.outputs[0].default_value = 1.0 if front else 0.0
    c = bpy.data.cameras.new('atlas'); c.type = 'ORTHO'; c.ortho_scale = max(w, h) / 1000; c.sensor_fit = 'HORIZONTAL' if w >= h else 'VERTICAL'; c.clip_start, c.clip_end = .001, 3; cam = link(bpy.data.objects.new('atlas', c)); cam.matrix_world = Matrix.Translation(eye) @ (Matrix.Rotation(math.pi / 2, 4, 'X') if front else Matrix()); scene.camera = cam
    keep = (r.resolution_x, r.resolution_y, r.film_transparent, r.image_settings.file_format, r.pixel_aspect_x, r.pixel_aspect_y, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling, r.filter_size); r.resolution_x, r.resolution_y, r.film_transparent, r.image_settings.file_format = W, H, True, 'OPEN_EXR'; scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling, r.filter_size = 128, False, False, 1.1
    a = (w / W) / (h / H); r.pixel_aspect_x, r.pixel_aspect_y = (a, 1) if a >= 1 else (1, 1 / a)
    if w < h and abs(a - 1) > .01: raise RuntimeError('stretched pictures have to be wide')
    out = []
    for i in range(3):
        for m in mats: sw[m][i]()
        r.filepath = f'{OUT}/at_{name}_{i}.exr'; bpy.ops.render.render(write_still=True); q = bpy.data.images.load(r.filepath, check_existing=False); a_ = np.empty(W * H * 4, np.float32); q.pixels.foreach_get(a_); bpy.data.images.remove(q); a_ = a_.reshape(H, W, 4); out.append(a_[..., :3] + (1 - a_[..., 3:]) * np.array(((.006, .006, .006), (1, .8, 0), (0, 0, 0))[i], np.float32))
    r.resolution_x, r.resolution_y, r.film_transparent, r.image_settings.file_format, r.pixel_aspect_x, r.pixel_aspect_y, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling, r.filter_size = keep
    bpy.data.objects.remove(cam)
    for m in mats: T = m.node_tree.nodes; m.node_tree.links.new(next(n for n in T if n.type == 'BSDF_PRINCIPLED').outputs[0], next(n for n in T if n.type == 'OUTPUT_MATERIAL').inputs[0])      # the room uses some of them, too
    for o in bpy.data.objects: o.hide_render = old.get(o.name, False)
    np.save(f, np.concatenate(out, 2)); print('PICTURE', name, W, H, flush=True)

def heavy():
    """Builds the full models once more, far from the room, and takes their pictures."""
    D = bpy.data.objects; Z = 30.0; at = lambda i: Matrix.Translation((40 + i, 40, Z)); have = lambda n: os.path.exists(f'{OUT}/at_{n}.npy'); under = lambda r: [o for o in r.children_recursive if o.type == 'MESH']
    def shot(name, root, F, w, h, but=()): bpy.context.view_layer.update(); W = root.matrix_world.translation; picture(name, [o for o in under(root) if not any(b in o.name for b in but)], W + Vector(((F.x0 + w / 2) * MM, (F.y0 + h / 2) * MM, .5)), w, h, F.w, F.h)
    if not have('cdj'):
        for i, (title, number, remain, seed) in enumerate((('Seeking Pleasure', 1, '04:18.2', 3), ('Kilimanjaro', 2, '02:51.7', 8))):
            r = player.player(f'h_cdj{i}', at(i), title, number, remain, seed, 75); p = [f'h_cdj{i}_{k}' for k in ('screen', 'wave', 'overview', 'readout', 'pane')]
            if not i: shot('cdj', r, F_['cdj'], 322, 412, [*p, '_jog_ring'])
            q = bpy.data.objects[f'cdj{i + 1}_screen']; R = D[f'cdj{i + 1}'].matrix_world.inverted() @ q.matrix_world; x, y, _ = zip(*(R @ v.co * 1000 for v in q.data.vertices)); bpy.context.view_layer.update(); picture(f'screen{i}', [D[n] for n in p], r.matrix_world.translation + Vector(((min(x) + max(x)) / 2 * MM, (min(y) + max(y)) / 2 * MM, .5)), max(x) - min(x), max(y) - min(y), 1000, 480)
    if not have('djm'): shot('djm', mixer.mixer('h_djm', at(3)), F_['djm'], 335.2, 400, ['_meter_'])
    if not have('tt2'):
        r = deck.second('h_tt2', at(4), True); shot('tt2', r, F_['tt2'], 455, 355.5, ['_arm_'])
    if not have('tt'):
        r = bpy.data.objects.new('h_tt', None); COL.objects.link(r); r.matrix_world = at(5); bpy.context.view_layer.update(); deck.body('h_tt', r, Matrix(), (215, 85), 153.5, 253.6, 13.8, .8); deck.platter('h_tt_pl', r, 153.4, 28.65, False); shot('tt', r, F_['tt'], 455, 355)
    if not have('fronts'):
        a = []
        for i, (name, x0, x1, z, seed, k) in enumerate(ROWS):
            if not have(name): extras.shelf('h_' + name, x0, x1, z, seed, **k); bpy.context.view_layer.update(); wide = (x1 - x0) * 1000 + 2; obs = [o for o in D if o.name.startswith('h_' + name)]; picture(name, obs, Vector(((x0 + x1) / 2, .5, z + .159)), wide, 318, 388, 360, True)
            q = np.load(f'{OUT}/at_{name}.npy'); a.append(shrink(q, 388, 80))
        np.save(f'{OUT}/at_fronts.npy', np.stack(a))
    if not have('wood'):
      with stream('table wood'):
        X0, X1, T = console.X0, console.X1, console.T; pl = lambda n, lo, hi, board: tools.plank('h_' + n, lo, hi, 'oak', 'x', .0003, 2, board=board); lanes = [console.FRONT - console.G + .0004, 1.632, 1.758, console.DEEP[console.D1] + console.G, 1.997]; mid = (X0 + X1) / 2; L = (X1 - X0) * 1000
        obs = [pl('rail', (X0, console.YF, .700), (X1, console.FRONT - console.G, T), 'dj_rail')]; picture('w_rail', obs, Vector((mid, .5, .700 + .05725)), L, 114.5, WW, 114, True); obs += [pl(f'top_{i}', (X0, a, T - .02), (X1, b, T), f'top_{i}') for i, (a, b) in enumerate(zip(lanes, lanes[1:]))]; picture('w_top', obs, Vector((mid, console.YF + .251, 2)), L, 502, WW, 502)
        obs = [pl('up', (X0, 1.5, 2.5), (X1, 1.551, 2.52), 'end_left'), pl('flat', (X0, 1.5515, 2.5), (X1, 1.6, 2.52), 'dj_shelf_2')]; picture('w_more', obs, Vector((mid, 1.550, 3)), L, 100, WW, 100); o = box('h_walnut', (2.21, .16, .02), (0, 0, Z), MATS['st_walnut'], 0, 1); bpy.context.view_layer.update(); picture('w_walnut', [o], Vector((0, 0, Z + .5)), L, 160, WW, 160)
        a = np.zeros((880, WW, 9), np.float32); a[:, :, 3:5] = (1, .5); a[0:502] = np.load(f'{OUT}/at_w_top.npy'); a[502:616] = np.load(f'{OUT}/at_w_rail.npy'); a[618:718] = np.load(f'{OUT}/at_w_more.npy'); a[720:880] = np.load(f'{OUT}/at_w_walnut.npy'); a[616:618] = a[615]; a[718:720] = a[720]; np.save(f'{OUT}/at_wood.npy', a)
    old = [o for o in D if o.name.startswith('h_')]; [D.remove(o) for o in old]

def dots(w=1024, h=48):
    """Half the platter's edge, unrolled: four rows of polished dots on the dark band."""
    a = np.zeros((h, w, 9), np.float32); y, x = np.mgrid[0:h * 4, 0:w * 4] / 4.0; on = np.zeros((h * 4, w * 4), np.float32)
    for count, u, r in ((95, .125, .95), (90, .375, 1.62), (87, .645, 1.05), (84, .875, .85)): cx = (np.round(x / w * count) if False else (np.floor(x / w * count) + .5)) * w / count; on = np.maximum(on, (np.hypot((x - cx) * .47, (y - (2 + 44 * u)) * .466) < r).astype(np.float32))
    k = on.reshape(h, 4, w, 4).mean((1, 3))[..., None]; lo, hi = (np.array(plainlook(m)[:5]) for m in (deck.BAND, deck.POLISH)); a[..., :3] = lo[:3] * .8 * (1 - k) + hi[:3] * k; a[..., 3] = 1; a[..., 4:5] = lo[3] * (1 - k) + hi[3] * k; a[..., 5:6] = lo[4] * (1 - k) + hi[4] * k; return a
SPINES = 1.4                                                                # the shade between the records is in their picture and in the light map: this takes one of them back, measured on the page beside the still
def compose(render):
    """The parts put together: three pictures a sheet, eight bit, ready for the exporter."""
    get = lambda n: np.load(f'{OUT}/at_{n}.npy'); S_ = dict(table=np.zeros((N, N, 9), np.float32), deck=np.zeros((ND, ND, 9), np.float32), light=np.zeros((NL, NL, 9), np.float32)); tops = {}
    if render:
        for a in S_.values(): a[..., :3] = .01; a[..., 3:6] = (1, .6, 0)
        def paste(s, X, Y, q, pad=3):
            h, w = q.shape[:2]; n = S_[s].shape[0]
            for d in range(pad, -1, -1): S_[s][max(0, Y - d):min(n, Y + h + d), max(0, X - d):min(n, X + w + d)] = np.pad(q, ((min(d, Y), min(d, n - Y - h)), (min(d, X), min(d, n - X - w)), (0, 0)), 'edge')
        for s, n in (('table', 'cdj'), ('table', 'djm'), ('table', 'tt2'), ('deck', 'tt')): paste(s, F_[n].X, F_[n].Y, get(n))
        for i, q in enumerate(get('fronts') * np.array([SPINES] * 3 + [1] * 6, np.float32)): paste('table', 1660, 83 * i, q, 1)
        paste('table', WX, WY, get('wood')); [paste(s, *STROBE[s], dots(), 2) for s in STROBE]; [paste('light', g.X, g.Y, get(f'screen{i}')) for i, g in enumerate(GLASS)]
        for n, (X, Y, k) in COVERS.items():
            q = np.zeros((k, k, 9), np.float32); src = next(t.image.filepath for t in MATS[n].node_tree.nodes if t.type == 'TEX_IMAGE'); q[..., :3] = to_linear(shrink(pixels(src), k, k)); q[..., 3:5] = (1, .5); paste('table', X, Y, q)
        for s, L in cells.items():
            for i, c in enumerate(L): X, Y, n = CELLS[s]; S_[s][Y + i // n * 16:Y + i // n * 16 + 16, X + i % n * 16:X + i % n * 16 + 16] = (*c[:3], 1, c[3], c[4], *c[5:])
    S_['light'][..., 4] = np.maximum(S_['light'][..., 4], .55)              # the displays: smoother, the picture lamp's reflection whites out the left one, as it does not in the still
    for s, a in S_.items():
        top = 1.35                                                         # the strongest lamp; the same for all, so that bakes need not measure
        if render:
            for k, q, lin in (('color', a[..., :3], True), ('orm', a[..., 3:6], False), ('glow', a[..., 6:] / top, True)): shutil.copy(paint(f'{s}_{k}', q, lin), f'{OUT}/{s}_{k}.png')
        m = MAT['table_light' if s == 'light' else s + '_atlas']; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); T = lambda k, data=False: (lambda n: (setattr(n, 'image', img(f'{OUT}/{s}_{k}.png', data)), n)[1])(t.nodes.new('ShaderNodeTexImage')); L = t.links.new
        L(T('color').outputs[0], b.inputs['Base Color']); L(T('glow').outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = top; q = t.nodes.new('ShaderNodeSeparateColor'); L(T('orm', True).outputs[0], q.inputs[0]); L(q.outputs[1], b.inputs['Roughness']); L(q.outputs[2], b.inputs['Metallic'])


# ------------------------------------------------------------------ all of it
MINE = ('dj_', 'cdj1_', 'cdj2_', 'djm_', 'tt2_', 'lp_', 'cable_line', 'ledge_', 'pinnacle', 'pl_', 'cr_', 'bag_')
def build(out, render=False):
    global OUT; OUT = out; D = bpy.data.objects; LIVE.clear(); ROWS.clear(); [v.clear() for v in cells.values()]
    for n in ('table_atlas', 'table_light', 'deck_atlas'): MAT[n] = bpy.data.materials.new(n); MAT[n].use_nodes = True; MAT[n].use_backface_culling = True
    with light_mode(): console.build('oak')
    bpy.context.view_layer.update(); fig = [o for o in D if o.type == 'MESH' and o.name.startswith(MINE) and o.name not in LIVE and not o.name.startswith('cr_lp_back')]
    machine('cdj1', 'cdj', 'table', 1); machine('cdj2', 'cdj', 'table', 3); machine('djm', 'djm', 'table', 5); machine('tt2', 'tt2', 'table', 7); machine('turntable', 'tt', 'deck', 1); fronts()
    for o in fig:
        n = o.name
        if n.startswith(('cdj', 'djm', 'tt2', 'lp_')): continue
        if n == 'dj_backboard': o['grain'] = 'z'
        if n.startswith('ledge_') or 'grain' in o: wood(o)
        else: other(o)
        if n.startswith('cr_'): a = o.data.attributes.new('crate', 'INT', 'FACE'); a.data.foreach_set('value', [1] * len(o.data.polygons))
    for i in (1, 2):
        o = D[f'cdj{i}_screen']; g = GLASS[i - 1]; co = [v.co for v in o.data.vertices]; x0, x1 = min(c.x for c in co), max(c.x for c in co); y0, y1 = min(c.y for c in co), max(c.y for c in co); dress(o, 'light', lambda p, m: [((g.X + (c.x - x0) / (x1 - x0) * g.w) / NL, (g.Y + (c.y - y0) / (y1 - y0) * g.h) / NL) for c in (o.data.vertices[o.data.loops[k].vertex_index].co for k in p.loop_indices)], MAT['table_light'])
        o = D[f'cdj{i}_jog_ring']; dress(o, 'light', lambda p, m: cell('light', plainlook(m)), MAT['table_light'])
    dress(D['djm_meters'], 'light', lambda p, m: cell('light', plainlook(m)), MAT['table_light'])
    if render: gpu('table pictures'); heavy()
    compose(render); tri = lambda L: sum(len(p.vertices) - 2 for o in L for p in o.data.polygons); kind = {}
    for o in fig: k = o.name.split('_')[0]; kind[k] = kind.get(k, 0) + tri([o])
    print('TABLE', kind, 'live', tri([D[n] for n in LIVE]), 'deck', tri([o for o in D['turntable'].children_recursive if o.type == 'MESH' and MAT['deck_atlas'].name in [s.material.name for s in o.material_slots]]), 'cells', {k: len(v) for k, v in cells.items()}, flush=True); return {o.name for o in fig}

WEIGHT = lambda n: .67 if n >= 20 else .8 if n % 2 == 0 else 1             # records and knobs' tops need fewer points than the machines' faces
def charts(o, margin=.0016):
    """Second coordinates. Overlapping never happens: a machine's face and what stands on it are two charts. A side takes the light of its upper edge."""
    me = o.data; q = np.empty(len(me.loops) * 3, np.float32); me.attributes['lightat'].data.foreach_get('vector', q); q = q.reshape(-1, 3); start = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', start); num = q[start, 2].round().astype(int); rest = num == 0; ids = sorted(set(num[~rest]))
    lm = me.uv_layers.new(name='Lightmap'); me.uv_layers.active = lm; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; f = me.attributes.get('fine')
    def pick(): bpy.ops.object.mode_set(mode='EDIT'); bpy.context.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT'); o.data.polygons.foreach_set('select', rest); bpy.ops.object.mode_set(mode='EDIT')
    if rest.any():
        pick(); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT'); uv = o.data.uv_layers['Lightmap'].data
        if f:
            for p in o.data.polygons:
                if rest[p.index]:
                    k = o.data.attributes['fine'].data[p.index].value
                    for i in p.loop_indices: uv[i].uv = uv[i].uv * k
        pick(); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin); bpy.ops.object.mode_set(mode='OBJECT')
    me = o.data; loops = np.repeat(num, np.diff(np.append(start, len(me.loops)))); box_ = {n: (q[loops == n, :2].min(0), q[loops == n, :2].max(0)) for n in ids}; gap = 4 * margin
    def lay(d):
        x = y = tall = 0; at_ = {}
        for n in sorted(ids, key=lambda n: -(box_[n][1] - box_[n][0])[1] * WEIGHT(n)):
            w, h = (box_[n][1] - box_[n][0]) * WEIGHT(n) * d + gap
            if x + w > 1: x, y, tall = 0, y + tall, 0
            if w > 1: return None, 9
            at_[n] = (x + gap / 2, y + gap / 2); x += w; tall = max(tall, h)
        return at_, y + tall
    limit = .40 if rest.any() else 1.0; a, b = .01, 5.0
    for _ in range(40): m = (a + b) / 2; a, b = (m, b) if lay(m)[1] <= limit else (a, m)
    at_, H = lay(a); uv = np.empty(len(me.loops) * 2, np.float32); lm = me.uv_layers['Lightmap']; lm.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    if rest.any(): k = loops == 0; uv[k, 1] = H + uv[k, 1] * (1 - H)
    for n in ids: k = loops == n; uv[k] = (q[k, :2] - box_[n][0]) * WEIGHT(n) * a + np.array(at_[n])
    lm.data.foreach_set('uv', uv.ravel()); f = me.attributes.get('fine'); f and me.attributes.remove(f); me.attributes.remove(me.attributes['lightat']); me.uv_layers.active = me.uv_layers['UVMap']; me.uv_layers['UVMap'].active_render = True; print('CHARTS', o.name, len(ids), 'charts take %.0f%%, %.0f points a metre at 1024' % (H * 100, a * 1024), flush=True)

def split(o):
    """The crate as a mesh of its own below the table, with the same light map."""
    c = o.copy(); c.data = o.data.copy(); COL.objects.link(c); c.name = c.data.name = 'table_crate'; c.parent = o; c.matrix_parent_inverse = o.matrix_world.inverted()
    for q, v in ((o, 1), (c, 0)): b = bmesh.new(); b.from_mesh(q.data); k = b.faces.layers.int['crate']; bmesh.ops.delete(b, geom=[f for f in b.faces if f[k] == v], context='FACES'); b.to_mesh(q.data); b.free(); used = sorted({p.material_index for p in q.data.polygons}); M = [q.data.materials[i] for i in used]; I = [used.index(p.material_index) for p in q.data.polygons]; q.data.materials.clear(); [q.data.materials.append(m) for m in M]; q.data.polygons.foreach_set('material_index', I)
    return c

"""The entrance on the front wall, behind the arrival camera: a heavy painted door in a deep walnut frame, a mat, coats on brass hooks and a
small wall light. Everything faces +Y, into the room.

The plaster needs an opening for it: see OPENING. Skirting stops at the casing: see CASING.

Nothing here is lit at runtime. No real light reaches this wall, so normal maps would do nothing and metal would show only the room's reflection:
relief is geometry or paint, and the brass keeps part of its own colour. The lamp's light is baked from a glowing bead that is not exported,
because every lamp object in a zone turns into a real-time light.

The coats and the painted textures are made by make_entrance.py and stored under DATA."""
from ..kit import *
from ..materials import *
import numpy as np

GROUP = 'entrance'
BOUNCE_ONLY = ('ent_bead',)
PREVIEW = dict(angle=(180, 6))
REV = 'r1'
DATA = os.environ.get('AH_ENTRANCE') or f'{C}entrance/{REV}'

WALL = -4.0                                             # the plaster's face
OPENING = (.05, 1.05, 2.13)                             # x from, x to, height of the hole in the wall
CASING = (-.04, 1.14)                                   # x where the skirting stops on either side
LEAF = (.088, 1.012, .024, 2.094)                       # x0, x1, z0, z1
FRONT = WALL - .110                                     # face of the door leaf
HOOK = 1.715                                            # height of the coats' loops
HOOKS = (-.560, -.763, -.967, -1.170)
COATS = {'long': HOOKS[0], 'short': HOOKS[3]}           # apart enough that the sleeves do not meet
LAMP = (-.215, WALL + .185, 2.000)                      # middle of the glass globe
GLOBE, WATTS = .060, 44

# ------------------------------------------------------------------ places in the two painted textures, in pixels: x, y (down), width, height
SKIN, SHINE = 1024, 512
SKIN_AT = {'door': (4, 4, 416, 932), 'long': (428, 4, 592, 486), 'short': (428, 498, 592, 326), 'mat': (428, 832, 296, 188), 'plain_long': (732, 832, 140, 90), 'plain_short': (880, 832, 140, 90), 'horn': (732, 930, 60, 60), 'lining_long': (800, 930, 60, 60), 'lining_short': (868, 930, 60, 60)}
SHINE_AT = {'kick': (4, 4, 504, 150), 'glass': (4, 162, 264, 344), 'brass': (276, 162, 232, 170), 'globe': (276, 340, 110, 166), 'black': (400, 340, 100, 100)}
PATTERN = {'long': (1.06, 1.10), 'short': (1.02, .738)}   # metres of flat pattern that a coat's region covers

def spot(name, u, v):
    """0..1 inside a region, v upwards, to UV."""
    at, size = (SKIN_AT, SKIN) if name in SKIN_AT else (SHINE_AT, SHINE); x, y, w, h = at[name]
    return ((x + .5 + min(max(u, 0), 1) * (w - 1)) / size, 1 - (y + .5 + (1 - min(max(v, 0), 1)) * (h - 1)) / size)

def wood(): return mat('entrance_wood', 'walnut_veneer', (.30, .195, .130), nor=.6)
def skin(): return mat('entrance_skin', col=f'{DATA}/skin.png', rough=.74)
def shine(): return mat('entrance_shine', col=f'{DATA}/shine.png', rough=.36, metal=.55, emit=(1, 1, 1), emit_tex=f'{DATA}/glow.png', emit_strength=GLOW)
FILL = 16                                               # watts of the baked fill; the room's own has 85
GLOW = 3.0                                              # brightness of a white texel in glow.png

# ------------------------------------------------------------------ polygons in wall coordinates: x, height, distance in front of a plane
class Relief:
    def __init__(self, uv): self.v, self.f, self.t, self.uv = [], [], [], uv
    def face(self, pts, uvs=None):
        """Points run anticlockwise as seen from the room, where +x is on the left."""
        i = len(self.v); self.v += pts; self.f.append(tuple(range(i, i + len(pts)))); self.t += uvs or [self.uv(*p) for p in pts]
    def flat(self, x0, x1, z0, z1, d): self.face([(x1, z0, d), (x0, z0, d), (x0, z1, d), (x1, z1, d)])
    def ring(self, box, prof, sides=4, uv=None):
        """Sweep (outwards, height) points round a rectangle with mitred corners. Three sides leave the bottom open."""
        x0, x1, z0, z1 = box; c = lambda k, o, d: ((x0 - o, x1 + o)[k in (1, 2)], (z0 - (o if sides == 4 else 0), z1 + o)[k in (2, 3)], d)
        for (o0, d0), (o1, d1) in zip(prof, prof[1:]):
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0))[4 - sides:]:
                q = [c(b, o1, d1), c(a, o1, d1), c(a, o0, d0), c(b, o0, d0)]; self.face(q, uv and [uv(*p) for p in q])
    def make(self, name, plane, m, smooth=28):
        bm = bmesh.new(); lay = bm.loops.layers.uv.new('UVMap'); k = 0; vs = [bm.verts.new((x, plane + d, z)) for x, z, d in self.v]
        for f in self.f:
            fc = bm.faces.new([vs[i] for i in f])
            for l in fc.loops: l[lay].uv = self.t[k]; k += 1
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        return finish(bm, name, m, (0, 0, 0), None, None, 'z', smooth)

def grow(b, o): return (b[0] - o, b[1] + o, b[2] - o, b[3] + o)

# ------------------------------------------------------------------ frame
def frame():
    x0, x1, h = OPENING; W = wood(); t = .035; back, front = WALL - .160, WALL + .004; y, d = (back + front) / 2, front - back
    for x in (x0 + t / 2, x1 - t / 2): box('ent_jamb', (t, d, h - t), (x, y, (h - t) / 2), W, 0, grain='z')
    box('ent_head', (x1 - x0, d, t), ((x0 + x1) / 2, y, h - t / 2), W, 0)
    # stops hide the gap round the leaf
    s0, s1 = x0 + t, x1 - t; D = FRONT + .001
    for x in (s0 + .008, s1 - .008): box('ent_stop', (.016, .030, h - t), (x, D + .015, (h - t) / 2), W, .003, 1, grain='z')
    box('ent_stop', (s1 - s0, .030, .016), ((s0 + s1) / 2, D + .015, h - t - .008), W, .003, 1)
    box('ent_sill', (s1 - s0, .200, .022), ((s0 + s1) / 2, WALL - .060, .011), W, .005, 1)
    # moulded casing on the plaster, mitred at the top
    prof = [(-.012, -.002), (-.012, .013), (-.006, .019), (.010, .019), (.015, .012), (.050, .015), (.062, .027), (.080, .030), (.088, .026), (.090, .018), (.090, -.001)]
    r = Relief(lambda x, z, d: (0, 0)); foot = .165; a = Relief(r.uv)
    a.ring((x0, x1, foot, h), prof, 3); c = a.make('ent_casing', WALL, W, 30)
    me = c.data; uv = me.uv_layers['UVMap'].data                                    # grain along each length
    for p in me.polygons:
        top = p.center.z > h - .012 and abs(p.center.x - (x0 + x1) / 2) < (x1 - x0) / 2 + .09 - max(0, h + .09 - p.center.z)
        for l in p.loop_indices: q = me.vertices[me.loops[l].vertex_index].co; uv[l].uv = ((q.z + q.y) / 1.8 + .31, q.x / 1.8 + .17) if top else ((q.x + q.y) / 1.8 + .62, q.z / 1.8 + .05)
    for x in (x0 - .039, x1 + .039): box('ent_plinth', (.108, .038, foot), (x, WALL + .018, foot / 2), W, .004, 1, grain='z')

# ------------------------------------------------------------------ door leaf
STILE, TOP, LOCK, KICK = .118, .130, (.895, 1.060), .300
def door():
    x0, x1, z0, z1 = LEAF; w, h = x1 - x0, z1 - z0; cx = (x0 + x1) / 2
    uv = lambda x, z, d: spot('door', (x1 - x) / w + d * .35, (z - z0) / h + d * .2); r = Relief(uv); P = -.013         # boards lie this far back
    a, b = x0 + STILE, x1 - STILE; up, low = (a, b, LOCK[1], z1 - TOP), (a, b, z0 + KICK, LOCK[0])
    r.flat(x0, a, z0, z1, 0); r.flat(b, x1, z0, z1, 0)
    for q in ((z0, low[2]), (low[3], up[2]), (up[3], z1)): r.flat(a, b, *q, 0)
    lip = [(-.020, P), (-.016, P + .004), (-.012, P + .011), (-.006, P + .015), (-.001, P + .0155), (0, 0)]
    r.ring(up, lip); r.ring(low, lip)
    g = GLASS_AT; n = 6
    def boards(box, hole=None):
        """Tongue-and-groove boards with V joints; `hole` is left out for the glass."""
        bx0, bx1, bz0, bz1 = box[0] + .018, box[1] - .018, box[2] + .018, box[3] - .018; s = (bx1 - bx0) / n; e = .004
        for i in range(n):
            q0, q1 = bx0 + i * s + (e if i else 0), bx0 + (i + 1) * s - (e if i < n - 1 else 0)
            spans = [(bz0, bz1)]
            if hole and q1 > hole[0] and q0 < hole[1]: spans = [(bz0, hole[2] + .006), (hole[3] - .006, bz1)]
            for u, v in spans:
                r.flat(q0, q1, u, v, P)
                if i < n - 1: x = bx0 + (i + 1) * s; r.face([(x, u, P - e), (x - e, u, P), (x - e, v, P), (x, v, P - e)]); r.face([(x + e, u, P), (x, u, P - e), (x, v, P - e), (x + e, v, P)])
    boards(low); boards(up, grow(g, .030))
    # a heavy moulding holds the glass
    r.ring(g, [(-.004, P - .006), (-.001, P + .008), (.006, P + .019), (.018, P + .024), (.028, P + .021), (.034, P + .012), (.040, P + .009), (.043, P - .001)])
    r.make('ent_door', FRONT, skin())
    q = Relief(lambda x, z, d: spot('glass', (g[1] - x) / (g[1] - g[0]), (z - g[2]) / (g[3] - g[2]))); q.flat(g[0] - .004, g[1] + .004, g[2] - .004, g[3] + .004, 0); q.make('ent_glass', FRONT + P - .005, shine())
    k = (x0 + .055, x1 - .055, z0 + .022, z0 + .262); q = Relief(lambda x, z, d: spot('kick', (k[1] - x) / (k[1] - k[0]), (z - k[2]) / (k[3] - k[2])))
    q.flat(*grow(k, -.0015), .0025); q.ring(grow(k, -.0015), [(0, .0025), (.0015, .0012), (.0015, -.001)]); q.make('ent_kick', FRONT, shine())
GLASS_AT = (.55 - .185, .55 + .185, 1.330, 1.815)

def brassy(ob, k='brass'):
    """Lay an object into the brass by its own size, so that tarnish runs over it. Small parts take a single tone, which costs no download."""
    me = ob.data; uv = (me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')).data; u0, v0 = rng.uniform(.05, .5), rng.uniform(.05, .5)
    for l in me.loops: c = me.vertices[l.vertex_index].co; uv[l.index].uv = spot(k, u0 + (abs(c.x + c.y) * 1.2) % .45, v0 + (abs(c.z) * 1.2) % .45)
    if not ob.name.startswith(('ent_plate', 'ent_lampplate', 'ent_gallery')):
        for l in me.loops: uv[l.index].uv = spot(k, .16, .12)
    return ob

def rod(name, pts, r, m, n=8, k=3):
    """A bent rod with few triangles: `k` rings to each stretch, on a smooth curve through the points. Open at the ends."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]; C = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(k): t = i / k; C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    C.append(P[-2]); bm = bmesh.new(); rows = []; e = Vector((0, 0, 1)) if abs((C[1] - C[0]).normalized().z) < .9 else Vector((1, 0, 0))
    for i, q in enumerate(C):
        d = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); e = (e - d * e.dot(d)).normalized(); f = d.cross(e)
        rows.append([bm.verts.new(q + (e * math.cos(2 * math.pi * j / n) + f * math.sin(2 * math.pi * j / n)) * r) for j in range(n)])
    for a, b in zip(rows, rows[1:]):
        for j in range(n): bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    return brassy(finish(bm, name, m, (0, 0, 0), None, None, 'z', 60))

def handle():
    """Lever on a long plate; above it the round knob of a night latch. On the side away from the lamp: the frame shades the near side."""
    M = shine(); x, z = LEAF[1] - .056, 1.015; y = FRONT
    brassy(box('ent_plate', (.046, .0045, .235), (x, y + .002, z - .025), M, .0016, 1, scale=None))
    turn = (-math.pi / 2, 0, 0)
    brassy(lathe('ent_rose', [(.0165, 0), (.0165, .004), (.012, .009), (.0095, .012), (.0095, .046), (0, .046)], (x, y + .004, z + .035), M, 14, rot=turn, smooth=50))
    L = [(x - q, y + o, z + h) for q, o, h in ((-.004, .048, .035), (.012, .0485, .036), (.045, .049, .037), (.085, .048, .032), (.112, .044, .029))]
    rod('ent_lever', L, .0082, M, 10)
    for q, s in ((L[0], .0088), (L[-1], .0095)): brassy(lathe('ent_ball', [(0, -s), (s * .8, -s * .6), (s, 0), (s * .8, s * .6), (0, s)], q, M, 8, smooth=80))
    key = lathe('ent_key', [(.0075, 0), (.0075, .0015), (.0035, .0015), (0, .0006)], (x, y + .0045, z - .085), M, 12, rot=turn); brassy(key)
    brassy(lathe('ent_latch', [(.030, 0), (.030, .004), (.026, .007), (.013, .008), (.012, .022), (.019, .025), (.0195, .034), (.016, .037), (0, .037)], (x, y, z + .245), M, 20, rot=turn))

# ------------------------------------------------------------------ mat
def mat_():
    w, d, t = .90, .58, .013; nx, ny = 12, 8; bm = bmesh.new(); lay = bm.loops.layers.uv.new('UVMap'); V = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny; e = min(i, nx - i, j, ny - j); x, y = (u - .5) * w, (v - .5) * d
            x += .004 * math.sin(v * 9 + 1) * (i in (0, nx)); y += .003 * math.sin(u * 14) * (j in (0, ny))
            z = .001 if e == 0 else t - .0035 * math.exp(-((u - .5) / .22) ** 2 - ((v - .5) / .28) ** 2) + .0012 * math.sin(u * 8 + v * 5)       # trodden down in the middle
            if e == 1: x += (.7 * w / nx if i == 1 else -.7 * w / nx if i == nx - 1 else 0) * -1; y += (.7 * d / ny if j == 1 else -.7 * d / ny if j == ny - 1 else 0) * -1
            V[i, j] = (bm.verts.new((x, y, z)), (u if e != 1 else x / w + .5, v if e != 1 else y / d + .5))
    for i in range(nx):
        for j in range(ny):
            q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]; f = bm.faces.new([a for a, _ in q])
            for l, (_, c) in zip(f.loops, q): l[lay].uv = spot('mat', *c)
    finish(bm, 'ent_mat', skin(), (.555, -3.655, 0), None, None, 'z', 50, rot=(0, 0, math.radians(1.6)))

# ------------------------------------------------------------------ hooks and coats
def rack():
    box('ent_rack', (.87, .022, .105), (-.865, WALL + .011, 1.735), wood(), .006, 1); M = shine()
    for x in HOOKS:
        y = WALL + .022; z = HOOK + .010
        brassy(lathe('ent_hookplate', [(.017, 0), (.0165, .0025), (.012, .0050), (0, .0055)], (x, y, z), M, 14, rot=(-math.pi / 2, 0, 0), smooth=60))
        pts = [(x, y + .002, z), (x, y + .022, z - .012), (x, y + .044, z - .014), (x, y + .056, z + .006), (x, y + .060, z + .030)]
        rod('ent_hook', pts, .0042, M, 7, 2); s = .0085
        brassy(lathe('ent_hookball', [(0, -s), (s * .8, -s * .6), (s, 0), (s * .8, s * .6), (0, s)], pts[-1], M, 8, smooth=80))

def coats():
    d = np.load(f'{DATA}/coats.bin')
    for n, x in COATS.items():
        V, F, U = d[n + '_V'], d[n + '_F'], d[n + '_U']; me = bpy.data.meshes.new('ent_coat_' + n); me.from_pydata(V.tolist(), [], F.tolist()); me.materials.append(skin())
        uv = me.uv_layers.new(name='UVMap').data; uv.foreach_set('uv', U.astype(np.float32).ravel()); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(85))
        o = link(bpy.data.objects.new('ent_coat_' + n, me)); o.location = (x, WALL, HOOK)

# ------------------------------------------------------------------ wall light
def stay_here(nt, strength, full, none, power=1.):
    """Fade a light by the direction it leaves in: whole up to `full`, nothing from `none` on, both as the share of +Y, which leads into the room.
    Ben approved the arrival view before there was an entrance, and light from here must not reach what it shows."""
    g, v, r = (nt.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeMapRange')); r.interpolation_type = 'SMOOTHSTEP'
    for k, x in (('From Min', full), ('From Max', none), ('To Min', power), ('To Max', 0)): r.inputs[k].default_value = x
    # the camera of a preview still sees it glow
    c, m, a = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMath'), nt.nodes.new('ShaderNodeMath'); m.operation, a.operation = 'MULTIPLY', 'MAXIMUM'; m.inputs[1].default_value = power
    nt.links.new(g.outputs['Incoming'], v.inputs[0]); nt.links.new(v.outputs['Y'], r.inputs['Value']); nt.links.new(c.outputs['Is Camera Ray'], m.inputs[0]); nt.links.new(r.outputs['Result'], a.inputs[0]); nt.links.new(m.outputs[0], a.inputs[1])
    nt.links.new(a.outputs[0], strength)

def lamp():
    M = shine(); x, y, z = LAMP; g = GLOBE; turn = (-math.pi / 2, 0, 0)
    brassy(lathe('ent_lampplate', [(.044, 0), (.044, .004), (.038, .009), (.016, .013), (.011, .020), (0, .020)], (x, WALL, z + .085), M, 24, rot=turn))
    rod('ent_arm', [(x, WALL + .015, z + .085), (x, WALL + .060, z + .083), (x, WALL + .125, z + .112), (x, y - .006, z + .126), (x, y, z + .096)], .0055, M, 8, 4)
    brassy(lathe('ent_gallery', [(.0, .100), (.012, .099), (.016, .090), (.034, .076), (.0365, .066), (.0365, .050), (.031, .050)], (x, y, z), M, 24, smooth=60))
    a = np.linspace(-math.pi / 2, .95, 11); prof = [(g * math.cos(t), g * 1.02 * math.sin(t)) for t in a]; prof[0] = (0, prof[0][1]); prof.append((.031, .058))
    o = lathe('ent_globe', prof, (x, y, z), M, 26, smooth=60); uv = o.data.uv_layers['UVMap'].data
    for p in o.data.polygons:
        for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = spot('globe', .5, (c.z + g * 1.02) / (g * 2.02))
    # bake only: a shell just outside the glass gives the light, so the globe throws no shadow of its own. It is open towards the wall: that light
    # would only burn a flat white patch into the plaster's lightmap
    b = g + .004; m = mat('ent_bead', color=(0, 0, 0), emit=(1, .66, .37), emit_strength=WATTS / (4 * math.pi ** 2 * b * b))
    stay_here(m.node_tree, m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], .30, .72, WATTS / (4 * math.pi ** 2 * b * b))
    bead = lathe('ent_bead', [(b * math.cos(t), b * math.sin(t)) for t in np.linspace(-math.pi / 2, .82, 9)], (x, y, z), m, 20); bm = bmesh.new(); bm.from_mesh(bead.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < .12], context='FACES'); bm.to_mesh(bead.data); bm.free()
    bead.visible_camera = bead.visible_glossy = False

def fill():
    """Very soft light from the room onto its own door, so that the shadow beside the casing is not a hole. Area lights stay in the bake."""
    o = light('L_entrance_fill', 'AREA', (1.0, -1.9, 2.45), FILL, 1.8, (1, .74, .52), (.0, -4.0, .95)); o.visible_camera = o.visible_glossy = False
    o.data.use_nodes = True; nt = o.data.node_tree; stay_here(nt, next(n for n in nt.nodes if n.type == 'EMISSION').inputs['Strength'], -.35, -.05)

def glowing(): return MATS['entrance_shine'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']

def before_export():
    """The site's material needs the plain number back: a fade cannot be exported."""
    s = glowing(); s.id_data.links.remove(s.links[0]); s.default_value = GLOW

def build():
    frame(); door(); handle(); mat_(); rack(); coats(); lamp(); fill(); stay_here(glowing().id_data, glowing(), .30, .72, GLOW)

"""CRT television and its low walnut stand. Built at the origin with its front to -Y and the stand top at z STAND_H; zones.py places it.
Our own design and no brand. Poly Haven's two sets were compared and not used: AH_ASSETS/tv/comparison.md.

For components/after-hours/tv/TvSet.tsx:
  tv_screen          4:3 convex picture surface, UV 0..1 over its whole rectangle, (0,0) at the lower left in three.js.
                     glTF export flips V, so here V runs down. The dark glass (tv_glass) is just behind it,
                     so the set looks switched off whenever tv_screen is hidden. It is hidden here, or it would shade the glass in the bake
  tv_knob_channel    at rest points to 1; each channel is 30 degrees clockwise
  tv_knob_volume     at rest points to 5 of 10; 4.7 radians from end to end
  tv_knob_power      at rest points to OFF; ON is 0.55 radians clockwise
Knob origins are the dial centres on the front plate. They turn about Blender -Y, runtime +Z.
SPILL is the free part of the stand top in front of the set, for the light patch."""
from ..kit import *
from ..materials import *

GROUP = 'tv'
PIVOTS = ('tv_knob_power', 'tv_knob_channel', 'tv_knob_volume', 'tv_screen')
SEPARATE = ('tv_screen',)                              # a mesh, not an empty: it keeps its own name and UVs
PREVIEW = {'angle': (-30, 12)}

STAND_W, STAND_D, STAND_H = 1.16, .58, .42
W, H_, D, WALL = .672, .436, .300, .017                # cabinet, without feet and tube housing
FOOT = .012
FRONT = -.115                                          # y of the cabinet's front edge
BASE = STAND_H + FOOT                                  # z of the cabinet's underside
SPILL = dict(x=(-.33, .17), y=(-STAND_D / 2 + .01, FRONT - .005), z=STAND_H)

PLATE = (.132, .244)                                   # printed plate: tv/scripts/panel.py draws it from the same numbers
DIALS = {'channel': .046, 'volume': .124, 'power': .202}   # dial centre below the plate's top edge
PANEL = C + 'gen/tv_panel.png'

OPEN_W, OPEN_H = .428, .321                            # what you see of the tube
TX = -.078                                             # tube centre from cabinet centre
CURVE = 1.10                                           # radius of the glass
GLASS_Y = .012                                         # tube's highest point behind the cabinet's front edge

def rounded(w, h, r, bow=0, n=7, m=6):
    """Closed outline, counter-clockwise from the front, starting at the bottom middle. Sides bulge by `bow`. Point count depends only on n and m."""
    x, z = w / 2 - r, h / 2 - r; pts = []
    ring = [(x, -z, -90), (x, z, 0), (-x, z, 90), (-x, -z, 180)]
    for k, (cx, cz, a0) in enumerate(ring):
        arc = [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cz + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
        nx, nz, a1 = ring[(k + 1) % 4]; e = (nx + r * math.cos(math.radians(a1)), nz + r * math.sin(math.radians(a1)))
        pts += arc + [tuple(p + (q - p) * i / m for p, q in zip(arc[-1], e)) for i in range(1, m)]
    if bow:
        pts = [(a + math.copysign(bow, a) * max(0, 1 - (2 * b / h) ** 2) * (abs(a) > x), b + math.copysign(bow, b) * max(0, 1 - (2 * a / w) ** 2) * (abs(b) > z)) for a, b in pts]
    s = (4 * (n + m) - m + m // 2) % len(pts)          # seam under the middle of the bottom side
    return pts[s:] + pts[:s]

def loft(name, loops, m, parent, loc=(0, 0, 0), smooth=35, scale=1.8, cap=False):
    """Skin between outlines given as [(x, y, z)], visible from the front or outside. U runs along the profile and V around it,
    so wood grain follows the wrap. Real scale, like uv_box."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); n = len(loops[0]); o = rng.random(), rng.random()
    vs = [[bm.verts.new(p) for p in l] for l in loops]
    around = [0]; along = [0]
    for i in range(n): around.append(around[-1] + (Vector(loops[0][(i + 1) % n]) - Vector(loops[0][i])).length)
    for a, b in zip(loops, loops[1:]): along.append(along[-1] + (Vector(b[0]) - Vector(a[0])).length)
    for j in range(len(loops) - 1):
        for i in range(n):
            k = (i + 1) % n
            f = bm.faces.new((vs[j][i], vs[j][k], vs[j + 1][k], vs[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))): l[uv].uv = (along[u] / scale + o[0], around[v] / scale + o[1])
    if cap: bm.faces.new(vs[0][::-1])                    # closes the first outline, facing the back
    return finish(bm, name, m, loc, parent, None, 'z', smooth)

def at_y(pts, y, dx=0, dz=0): return [(a + dx, y(a, b) if callable(y) else y, b + dz) for a, b in pts]

def tube_y(x, z): return GLASS_Y + CURVE - math.sqrt(CURVE ** 2 - x * x - z * z)

def tube_face(name, w, h, back, m, parent, nx=20, nz=15):
    """Rectangle of tube glass, w x h, `back` metres behind the picture surface."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    g = [[bm.verts.new((x := (i / nx - .5) * w, tube_y(x, z := (j / nz - .5) * h) + back, z)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (a / nx, 1 - b / nz)
    return finish(bm, name, m, (TX, 0, H_ / 2), parent, None, 'z', 180)

def dial(name, R, r, h, loc, parent, cap):
    """Skirted knob with a ribbed grip and a turned metal cap. Local origin at the middle of its back face."""
    e = empty(name, loc, 0, parent); N = 72
    dark = mat('tv_knob', color=(.016, .014, .013), rough=.36)
    lathe('knob_skirt', [(R, .0004), (R, .0030), (R - .0012, .0042), (r, .0048)], (0, 0, 0), dark, 48, parent=e, rot=(math.pi / 2, 0, 0))
    bm = bmesh.new(); rings = []
    for q, z, rib in ((r, .0046, 1), (r * .955, h - .0014, 1), (r * .915, h, .35), (cap, h, 0)):
        rings.append([bm.verts.new(((q - .0009 * rib * (i % 3 == 0)) * math.cos(2 * math.pi * i / N), (q - .0009 * rib * (i % 3 == 0)) * math.sin(2 * math.pi * i / N), z)) for i in range(N)])
    for a, b in zip(rings, rings[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    finish(bm, 'knob_grip', dark, (0, 0, 0), e, None, 'z', 28, rot=(math.pi / 2, 0, 0))
    lathe('knob_cap', [(cap, h - .0001), (cap - .0006, h + .0007), (cap * .55, h + .0002), (0, h)], (0, 0, 0), ALU, 40, parent=e, rot=(math.pi / 2, 0, 0))
    ink = mat('tv_knob_mark', color=(.74, .66, .50), rough=.6)
    box('knob_mark', (.0016, .0006, r * .95 - cap - .0002), (0, -h - .0001, (r * .95 + cap) / 2), ink, 0, parent=e, scale=None)
    box('knob_mark', (.0016, .0006, R - r - .0014), (0, -.0047, (R + r) / 2 - .0002), ink, 0, parent=e, scale=None)

def television():
    t = empty('tv', (0, FRONT, BASE)); mz = H_ / 2; F = lambda *a, **k: rounded(*a, **k)
    black = mat('tv_moulding', color=(.022, .019, .017), rough=.46)
    lip = mat('tv_gasket', color=(.008, .008, .008), rough=.7)
    # walnut wrap: front edge, outside, and a short return inside
    r = .016
    loft('tv_case', [at_y(F(W - 2 * a, H_ - 2 * a, max(r - a, .003)), y, 0, mz) for a, y in ((WALL, .012), (WALL, .0015), (WALL - .0015, 0), (.004, 0), (.0012, .0012), (0, .004), (0, D))][::-1], WALNUT, t)
    # back of the case and the tube housing
    loft('tv_back', [at_y(F(w, h, q), y, 0, mz + dz) for w, h, q, y, dz in ((W, H_, r, D, 0), (W - .03, H_ - .03, .012, D + .002, 0), (.50, .34, .03, D + .004, -.01), (.47, .31, .03, D + .055, -.012), (.30, .20, .03, D + .098, -.02))][::-1], black, t, cap=True)
    # bright line around the front, then the moulded front with the hood around the tube
    iw, ih = W - 2 * WALL, H_ - 2 * WALL
    loft('tv_trim', [at_y(F(iw - 2 * a, ih - 2 * a, .003), y, 0, mz) for a, y in ((0, .010), (0, .0022), (.0008, .0014), (.0026, .0014), (.0034, .0022), (.0034, .010))], FACE, t)
    jw = iw - .0068; jh = ih - .0068; px = jw / 2 - PLATE[0] / 2 - .004; left = -jw / 2; right = px - PLATE[0] / 2 - .003
    cx = (left + right) / 2 - TX                       # the front moulding fills everything left of the plate
    ring = lambda a, q, b=0: F(OPEN_W + 2 * a, OPEN_H + 2 * a, q, b)
    outer = [(x + cx, z) for x, z in F(right - left, jh, .002)]
    glass = lambda k: (lambda x, z: tube_y(x, z) + k)
    loft('tv_hood', [at_y(outer, .0075, TX, mz), at_y(ring(.0275, .040, .002), .0075, TX, mz), at_y(ring(.0255, .039, .002), .0035, TX, mz), at_y(ring(.0235, .038, .002), .0020, TX, mz),
                     at_y(ring(.0205, .037, .002), .0026, TX, mz)] + [[(x + TX, .0026 + (tube_y(x, z) - .004 - .0026) * k, z + mz) for x, z in ring(.0205 - .0165 * k ** 1.25, .037 - .003 * k, .002 + .001 * k)] for k in (.35, .7, 1)], black, t, smooth=40)
    loft('tv_gasket', [[(x + TX, tube_y(x, z) + k, z + mz) for x, z in ring(a, .034, .003)] for a, k in ((.0040, -.0040), (.0022, -.0046), (0, -.0030), (0, .0060))], lip, t, smooth=50)
    glassy = mat('tv_glass', color=(.020, .024, .022), rough=.07, coat=.5)
    tube_face('tv_glass', OPEN_W + .024, OPEN_H + .024, .0016, glassy, t)
    s = tube_face('tv_screen', OPEN_W + .008, OPEN_H + .006, 0, mat('tv_screen', color=(.01, .012, .011), rough=.1), t); s.hide_render = True
    # controls: printed metal plate, three dials, speaker slots below
    top = mz + jh / 2 - .004; y0 = .0045
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); w, h = PLATE
    f = bm.faces.new([bm.verts.new(p) for p in ((-w / 2, 0, -h), (w / 2, 0, -h), (w / 2, 0, 0), (-w / 2, 0, 0))])
    for l, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = c
    finish(bm, 'tv_plate', mat('tv_plate', col=PANEL, color=(.66, .62, .55), rough=.40, metal=1), (px, y0, top), t, None, 'z')
    loft('tv_plate_edge', [at_y([(x, z - h / 2) for x, z in F(w - 2 * a, h - 2 * a, .0012)], y0 + k, px, top) for a, k in ((-.0045, .004), (0, .0002), (.0009, -.0009), (.0018, .0001))], black, t)
    for n, z in DIALS.items():
        big = n != 'power'
        dial('tv_knob_' + n, .0235 if big else .0165, .0185 if big else .0125, .0175 if big else .0150, (px, y0, top - z), t, .0118 if big else .0075)
    g1 = top - h - .008; g0 = mz - jh / 2 + .008; gm = (g0 + g1) / 2
    box('tv_grille_back', (w + .010, .002, jh), (px, .018, mz), lip, 0, parent=t, scale=None)
    loft('tv_grille_frame', [at_y(F(w + .009 - 2 * a, g1 - g0 + .017 - 2 * a, .002), y, px, gm) for a, y in ((0, .0075), (.0012, .0045), (.0065, .0045), (.0080, .0062), (.0080, .018))], black, t)
    k = round((g1 - g0) / .0088); st = (g1 - g0) / k
    for i in range(k): box('tv_slot', (w - .006, .008, .0046), (px, .0105, g0 + st * (i + .5)), black, .0012, 1, parent=t, scale=None)
    for sx in (-1, 1):
        for y in (.045, D - .035): lathe('tv_foot', [(0, -FOOT), (.015, -FOOT), (.017, .001)], (sx * (W / 2 - .06), y, 0), RUBBER, 20, parent=t)

def stand():
    r = empty('tv_stand', (0, 0, 0)); w, d, h = STAND_W, STAND_D, STAND_H; b, t = .185, .022; low = b; high = h - .026
    box('stand_top', (w, d, .026), (0, 0, h - .013), WALNUT, .003, parent=r)
    box('stand_bottom', (w - .006, d - .012, t), (0, 0, low + t / 2), WALNUT, .002, parent=r)
    box('stand_back', (w - .03, .010, high - low - t), (0, d / 2 - .02, (high + low + t) / 2), WALNUT_D, 0, parent=r)
    ih = high - low - t; mid = low + t + ih / 2
    for sx in (-1, 1): box('stand_side', (t, d - .012, ih), (sx * (w / 2 - t / 2 - .003), 0, mid), WALNUT, .002, grain='z', parent=r)
    # two sliding doors with the console's slats
    iw = w - 2 * t - .006; n = 46; st = iw / n
    box('stand_door', (iw, .008, ih), (0, -d / 2 + .028, mid), WALNUT_D, 0, parent=r, grain='z')
    for i in range(n): box('stand_slat', (.0165, .014, ih - .004), (-iw / 2 + st * (i + .5), -d / 2 + .017, mid), WALNUT, .003, 1, parent=r, grain='z')
    for sx in (-1, 1): lathe('stand_pull', [(0, 0), (.007, .001), (.006, .012), (.011, .017), (.010, .021), (0, .022)], (sx * st * 1.0, -d / 2 + .010, mid), BRASS, 20, parent=r, rot=(math.pi / 2, 0, 0))
    for sx in (-1, 1):
        box('stand_rail', (.035, d - .12, .030), (sx * (w / 2 - .13), 0, low - .015), WALNUT_D, .003, parent=r, grain='y')
        for sy in (-1, 1):
            x, y = sx * (w / 2 - .13), sy * (d / 2 - .10)
            lathe('stand_leg', [(.0112, .024), (.017, low - .001)], (x, y, 0), WALNUT_D, 20, parent=r)
            lathe('stand_foot', [(0, 0), (.0115, 0), (.0125, .024), (.0110, .025)], (x, y, 0), BRASS, 20, parent=r)

def build():
    stand(); television()

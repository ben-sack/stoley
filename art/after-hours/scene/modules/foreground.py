"""The low round table on the rug, with a candle and two books: the near layer of the arrival view.

The candle's light is baked only. It comes from a glowing bead that is not exported, because every lamp object in a zone turns into a
real-time light in the site. The candle is a node of its own so that a flicker can be added: flame and glass share one material, and the
flame's pivot is at its foot."""
from ..kit import *
from ..materials import *
import tempfile
import numpy as np

GROUP = 'props'
PIVOTS = ('candle', 'candle_flame')
HIDE_IN_BAKE = ('candle',)                             # glass lets light through: the short core below stands in for its shadow
BOUNCE_ONLY = ('candle_core', 'candle_bead')
KEEP = {'low_table_top': lambda n: n.z > -.3, 'low_book_': lambda n: n.z > -.5}      # undersides that no camera sees

X, Y, TOP, R = -.36, -.10, .38, .35                    # table centre, height and radius
POWER = 1.1                                            # candle, in watts of a Blender point light. The table lamp has 34
FLAME = (1, .55, .22)

TMP = tempfile.TemporaryDirectory(prefix='ah_foreground_')
def paint(name, a):
    """Linear RGB, first row at the bottom, to a PNG that mat() can load."""
    a = np.clip(a, 0, 1); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h); i.pixels.foreach_set(np.dstack([a, np.ones((h, w))]).astype(np.float32).ravel())
    p = i.filepath_raw = f'{TMP.name}/{name}.png'; i.file_format = 'PNG'; i.save(); bpy.data.images.remove(i)
    return p

# ------------------------------------------------------------------ table
def table():
    r, c, e = R, .009, .026                            # rounded edge, then a long bevel underneath so the top looks thin
    arc = [(r - c + c * math.sin(a), TOP - c + c * math.cos(a)) for a in (0, .4, .8, 1.2, math.pi / 2)]
    top = lathe('low_table_top', [(0, TOP), (r * .6, TOP), *arc, (r - .003, TOP - .013), (r - .045, TOP - e), (0, TOP - e)], (X, Y, 0), WALNUT, 96, smooth=40)
    uv_box(top.data, 1.8, 'x', (rng.random(), rng.random())); top.rotation_euler.z = .35
    for k in range(3):
        a = .45 + k * 2 * math.pi / 3; head, foot = (Vector((X + q * math.cos(a), Y + q * math.sin(a), z)) for q, z in ((.20, TOP - e + .004), (.285, .011)))
        L = (head - foot).length
        leg = lathe('low_table_leg', [(0, 0), (.0085, 0), (.0095, .002), (.0175, L * .8), (.0165, L), (0, L)], foot, WALNUT_D, 14, smooth=40)
        leg.rotation_euler = (head - foot).to_track_quat('Z', 'Y').to_euler(); uv_box(leg.data, 1.8, 'z', (rng.random(), rng.random()))

# ------------------------------------------------------------------ books: no titles, no names, a pattern of our own
CLOTHS = np.array((.060, .105, .080)), np.array((.25, .125, .048))
W, D = .200, .272                                      # upper book, also the area its cover texture spans
def cover_texture():
    """The upper book's cover (left 8/10), plain cloth for the lower one (1/10) and page edges (1/10). Pairs of quarter circles, turned at random cell by cell,
    join up into one wandering line."""
    n = 352; w = 256; y, x = (np.mgrid[0:n, 0:w] + .5) / n * D; x *= W / (w / n * D); g = .038; nx, ny = 4, 6
    u, v = (x - W / 2) / g + nx / 2, (y - D / 2) / g + ny / 2; inside = (u > 0) & (u < nx) & (v > 0) & (v < ny)
    i, j = (np.clip(q.astype(int), 0, m - 1) for q, m in ((u, nx), (v, ny))); flip = np.array([[rng.random() < .5 for _ in range(nx)] for _ in range(ny)])[j, i]
    fu, fv = u - i, v - j; fu = np.where(flip, 1 - fu, fu); d = np.minimum(np.hypot(fu, fv), np.hypot(1 - fu, 1 - fv))
    line = lambda dist, half: np.clip((half - dist) / .0010 + .5, 0, 1)        # metres, one texel soft
    gold = np.maximum(line(abs(d - .36) * g, .0009), line(abs(d - .64) * g, .0009)) * inside
    frame = np.maximum(abs(x - W / 2) - nx * g / 2, abs(y - D / 2) - ny * g / 2); gold = np.maximum(gold, line(abs(frame - .006), .0008))[..., None]
    r = np.random.default_rng(3); weave = lambda k, a: (1 + a * (r.normal(0, 1, (n, k)) * .5 + r.normal(0, 1, (n, 1)) * .3 + r.normal(0, 1, (1, k)) * .3))[..., None]
    leaves = np.array((.34, .235, .130)) * (1 + .20 * np.clip(r.normal(0, 1, (n, 1)), -2, 2) + .03 * r.normal(0, 1, (n, 32)))[..., None]
    return paint('low_books', np.hstack([(CLOTHS[0] * (1 - gold) + np.array((.50, .32, .12)) * gold) * weave(w, .16), CLOTHS[1] * weave(32, .07), leaves]))

def book(name, w, d, t, loc, rz, m, upper):
    """Cloth case with a rounded spine on the left, hinge grooves and boards that overhang the pages."""
    b, x0, x1 = .0026, -w / 2, w / 2
    half = [(x1 - .0006, t), (x0 + .013, t), (x0 + .009, t - .0014), (x0 + .005, t - .0004)]
    spine = [(x0 + .003 - .006 * math.sin(a), t / 2 + (t / 2 - .001) * math.cos(a)) for a in np.linspace(.25, math.pi - .25, 7)]
    out = [(x1, t - .0006), *half, *spine, *[(x, t - z) for x, z in half[::-1]], (x1, .0006), (x1, b), (x0 + .006, b), (x0 + .006, t - b), (x1, t - b)]
    bm = bmesh.new(); lay = bm.loops.layers.uv.new('UVMap'); A, B = ([bm.verts.new((x, y, z)) for x, z in out] for y in (-d / 2, d / 2))
    for i in range(len(out)): j = (i + 1) % len(out); bm.faces.new((A[i], A[j], B[j], B[i]))
    bm.faces.new(A); bm.faces.new(B[::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); k = .8
    for f in bm.faces:
        for l in f.loops:
            x, y, z = l.vert.co
            if upper: l[lay].uv = ((x / W + .5) * k, y / D + .5) if f.normal.z > .5 else (.012 + z * .3, y / D * .9 + .5)     # sides use the plain margin
            else: l[lay].uv = (k + (.1 + .8 * abs((x + z) * 9 % 2 - 1)) / 10, y / D * .9 + .5)
    finish(bm, name, m, loc, None, None, 'z', 40, rot=(0, 0, rz))
    c, s = math.cos(rz), math.sin(rz); p = .0005                    # pages: 3 mm short of the boards on three sides
    pages = box(name + '_pages', (w - .009, d - .006, t - 2 * b), (loc[0] + p * c, loc[1] + p * s, loc[2] + t / 2), m, 0, rot=(0, 0, rz))
    uv = pages.data.uv_layers['UVMap'].data                         # about 110 leaves to a book, lying flat
    for l in pages.data.loops: q = pages.data.vertices[l.vertex_index].co; uv[l.index].uv = (.95 + (q.x + q.y) * .15, .5 + q.z * 13)

def books():
    m = mat('low_books', col=cover_texture(), rough=.78)
    book('low_book_a', .214, .290, .030, (X + .100, Y + .025, TOP), .13, m, False)
    book('low_book_b', W, D, .021, (X + .094, Y + .022, TOP + .030), -.16, m, True)

# ------------------------------------------------------------------ candle
HIGH, WAX, FOOT, TALL = .086, .060, .066, .034                      # glass height, wax level, flame foot and flame height above the table
def candle_texture():
    """Emission in five strips, over V: outside of the glass, inside, wax (from the middle out), flame, unlit. Full scale is GLOW."""
    v = (np.arange(128) + .5) / 128; z = v * HIGH; ramp = lambda x, h: x[:, None] * np.clip(x, 0, 1)[:, None] ** np.array(h)
    body = np.where(z < WAX, np.exp((z - WAX) / .021), np.exp((WAX - z) / .020) * .62)      # lit wax seen through the glass, clear glass above it
    out = ramp(body * np.clip(z / .006, .25, 1), (0, .30, .8)) * np.array((1, .32, .045)) * .120
    rim = np.exp(-((z - HIGH) / .0016) ** 2)[:, None] * np.array((1, .44, .10)) * .13
    ins = np.exp(-np.abs(z - FOOT - .010) / .013)[:, None] * np.array((1, .36, .06)) * .12
    wax = ramp(.22 + .78 * np.exp(-(v / .42) ** 2), (0, .2, .5)) * np.array((1, .47, .12)) * .26
    fl = np.stack([np.interp(v, *zip(*c)) for c in ([(0, .05), (.12, .28), (.35, .95), (.7, 1), (1, .45)], [(0, .06), (.12, .14), (.35, .62), (.7, .62), (1, .16)], [(0, .16), (.12, .07), (.35, .22), (.7, .22), (1, .02)])], 1)
    return paint('candle', np.repeat(np.stack([out + rim, ins + rim, wax, fl, fl * 0], 1), 16, axis=1))
GLOW = 5

def strip(ob, pick):
    """Point every face at one strip of the candle texture; pick(centre, normal) gives the strip and the function for V."""
    uv = ob.data.uv_layers['UVMap'].data
    for p in ob.data.polygons:
        k, f = pick(p.center, p.normal)
        for l in p.loop_indices: uv[l].uv = ((k + .5) / 5, min(max(f(ob.data.vertices[ob.data.loops[l].vertex_index].co), .004), .996))

def candle(x, y):
    r = empty('candle', (x, y, TOP)); m = mat('candle', color=(.085, .030, .010), rough=.10, emit=(1, 1, 1), emit_tex=candle_texture(), emit_strength=GLOW)
    height = lambda c: c.z / HIGH; far = lambda c: math.hypot(c.x, c.y) / .0365
    glass = lathe('candle_glass', [(.0370, -.0006), (.0385, HIGH - .0012), (.0378, HIGH), (.0370, HIGH - .0010), (.0365, WAX + .0014), (.0340, WAX), (.0200, WAX - .0008), (0, WAX - .0008)], (0, 0, 0), m, 40, parent=r, smooth=50)
    strip(glass, lambda c, n: (2, far) if n.z > .5 and c.z < HIGH - .01 else (0, height) if n.x * c.x + n.y * c.y > 0 or c.z < .01 else (1, height))
    strip(lathe('candle_wick', [(.0009, WAX - .001), (.0008, FOOT + .003), (0, FOOT + .0035)], (0, 0, 0), m, 6, parent=r), lambda c, n: (4, height))
    f = empty('candle_flame', (0, 0, FOOT), parent=r)
    prof = [(0, 0), (.0024, .0015), (.0042, .0050), (.0051, .0095), (.0051, .0135), (.0043, .0185), (.0030, .0240), (.0017, .0290), (.0007, .0325), (0, TALL)]
    strip(lathe('flame', prof, (0, 0, 0), m, 14, parent=f, smooth=80), lambda c, n: (3, lambda c: c.z / TALL))
    # bake only: a bead with the light of the flame, and the part of the candle that is dense enough to block it
    b = .006; bead = lathe('candle_bead', [(b * math.sin(a), -b * math.cos(a)) for a in np.linspace(0, math.pi, 9)], (x, y, TOP + FOOT + .016),
                           mat('candle_bead', color=(0, 0, 0), emit=FLAME, emit_strength=POWER / (4 * math.pi ** 2 * b * b)), 16)
    lathe('candle_core', [(0, 0), (.035, 0), (.035, .024), (0, .024)], (x, y, TOP), mat('candle_core', color=(.30, .12, .04), rough=.6), 24)
    bead.visible_camera = bead.visible_glossy = False
    for o in r.children_recursive: o.visible_shadow = False           # for previews, where the candle itself is in the way of the bead

def build():
    table(); books(); candle(X - .145, Y - .035)

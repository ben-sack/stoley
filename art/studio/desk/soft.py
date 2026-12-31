"""The cloth of the chair, and the notebook with its pencil. The chair's frame, its place and its outline stay gear.py's own; seat and back are sewn new."""
from .parts import *
from .. import gear as G

def wool():
    """Thick two-tone wool in plain weave, a yarn every 2.3 mm: each cell shows a warp or a weft yarn that comes up and goes under. UV in metres."""
    def make():
        q = Look('ch_wool', spec=.25); uv = q.n('SeparateXYZ', {0: q.n('UVMap').outputs[0]}); P = .0023
        wob = lambda k: q.math('MULTIPLY', q.math('SUBTRACT', q.n('TexNoise', {0: q.n('UVMap').outputs[0], 'Scale': k, 'Detail': 2.}).outputs[0], .5), .55)
        x = q.math('ADD', q.math('DIVIDE', uv.outputs[0], P), q.math('ADD', wob(95.), 500.)); y = q.math('ADD', q.math('DIVIDE', uv.outputs[1], P), q.math('ADD', wob(88.), 500.)); fx, fy = q.math('FRACT', x), q.math('FRACT', y); ix, iy = q.math('FLOOR', x), q.math('FLOOR', y)
        hump = lambda f: q.math('SQRT', q.math('MAXIMUM', q.math('SINE', q.math('MULTIPLY', f, math.pi)), 0.)); a, b = hump(fx), hump(fy); up = q.math('MODULO', q.math('ADD', ix, iy), 2.)
        h1 = q.math('MULTIPLY', a, q.math('ADD', .62, q.math('MULTIPLY', b, .38))); h2 = q.math('MULTIPLY', b, q.math('ADD', .62, q.math('MULTIPLY', a, .38))); up = q.math('GREATER_THAN', up, .5); h = q.math('ADD', q.math('MULTIPLY', h1, up), q.math('MULTIPLY', h2, q.math('SUBTRACT', 1., up)))
        fib = q.n('TexNoise', {0: q.n('UVMap').outputs[0], 'Scale': 2600., 'Detail': 2.}).outputs[0]; warp = q.n('TexWhiteNoise', {1: ix}, noise_dimensions='1D').outputs[0]; weft = q.n('TexWhiteNoise', {1: q.math('ADD', iy, 977.)}, noise_dimensions='1D').outputs[0]; tone = q.math('ADD', q.math('MULTIPLY', warp, up), q.math('MULTIPLY', weft, q.math('SUBTRACT', 1., up)))
        slow = q.n('TexNoise', {0: q.n('UVMap').outputs[0], 'Scale': 210., 'Detail': 2.}).outputs[0]; mixv = q.math('ADD', q.math('MULTIPLY', tone, .55), q.math('MULTIPLY', q.ramp(slow, .38, .62), .45)); c = q.mix(mixv, (.030, .066, .055, 1), (.078, .142, .114, 1)); c = q.mix(q.ramp(h, .15, .80, .72, 0.), c, (.010, .022, .019, 1)); c = q.mix(q.ramp(fib, .55, .75, 0., .30), c, (.13, .19, .16, 1))
        q.set('Base Color', c); q.set('Roughness', .92); q.set('Sheen Weight', .35); q.set('Sheen Roughness', .45); q.set('Normal', q.n('Bump', {'Strength': .85, 'Distance': .0007, 'Height': q.math('ADD', h, q.math('MULTIPLY', fib, .35))}).outputs[0]); return q.m
    return once('ch_wool', make)

def cloth(name, rows, uvs, m, cap=True):
    """A closed skin from rows of points; uvs in metres, one row longer round than the points so that the pattern closes."""
    n = len(rows[0]); V = [p for r in rows for p in r]; F = []; U = []
    for a in range(len(rows) - 1):
        for i in range(n): j = (i + 1) % n; F.append((a * n + i, a * n + j, (a + 1) * n + j, (a + 1) * n + i)); U += [uvs(a, i), uvs(a, i + 1), uvs(a + 1, i + 1), uvs(a + 1, i)]
    k = len(rows) - 1
    if cap: F += [tuple(range(n))[::-1], tuple(range(k * n, k * n + n))]; U += [uvs(0, i) for i in range(n)][::-1] + [uvs(k, i) for i in range(n)]
    o = new(name, V, F, m, None, None); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.asarray(U, np.float32).ravel()); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.shade_smooth(); return o

def stitches(name, P, m, long=.0052, gap=.0024, r=.00055):
    """Thread that comes up and goes down along the points P (vectors, close together)."""
    d = [0.]; [d.append(d[-1] + (b - a).length) for a, b in zip(P, P[1:])]; at_ = lambda s: (lambda i: P[i].lerp(P[i + 1], (s - d[i]) / max(d[i + 1] - d[i], 1e-9)))(min(max(np.searchsorted(d, s) - 1, 0), len(P) - 2)); V, F = [], []; s = gap
    while s + long < d[-1]:
        a, b = at_(s), at_(s + long); t = (b - a).normalized(); u = t.orthogonal().normalized(); w = t.cross(u); k = len(V); ring = lambda c, q: [tuple(c + (u * math.cos(e) + w * math.sin(e)) * q) for e in (2 * math.pi * i / 6 for i in range(6))]
        for f, q in ((0, .3), (.15, .9), (.5, 1.1), (.85, .9), (1, .3)): V += ring(a.lerp(b, f), r * q)
        F += [(k + 6 * j + i, k + 6 * j + (i + 1) % 6, k + 6 * j + 6 + (i + 1) % 6, k + 6 * j + 6 + i) for j in range(4) for i in range(6)]; s += long + gap
    return new(name, V, F, m, None, None)

def chair():
    before = set(bpy.data.objects); G.chair(True); gone = ('ch_seat', 'ch_back', 'ch_piping', 'ch_back_piping')
    for o in list(bpy.data.objects):
        if o not in before and o.name.split('.')[0] in gone: bpy.data.objects.remove(o)
    m = wool(); thread = plain('ch_thread', (.105, .175, .140), .7); cord = lambda n, P: cable(n, P, .0034, once('ch_cord', lambda: Look('ch_cord', rough=.9).set('Sheen Weight', .35).grain(900., .8, .0005).set('Base Color', (.050, .098, .080, 1)).m), 8); sg = lambda t, e: math.copysign(abs(t) ** e, t); bell = lambda d, s: math.exp(-(d / s) ** 2)
    # seat: the old outline; pressed in where somebody sits, two seams from front to back
    SX = .148; A, B, H = .250, .2425, .046
    def sit(x, y, z):
        top = max(0., min(1., z / .02)); w = -.0125 * (bell(math.hypot((x - .078) * .95, y - .035), .098) + bell(math.hypot((x + .078) * .95, y - .035), .098)) - .004 * bell(math.hypot(x, y + .12), .16); d = abs(abs(x) - SX); w -= .0040 * bell(d, .0050) - .00030 * math.sin(y * 420 + 3 * math.sin(y * 37)) * bell(d, .013)
        w += .0011 * math.sin(x * 31 + 2 * math.sin(y * 17)) * math.sin(y * 26 + 1.3); return (x * (1 - .08 * (y + .24)), y, .470 + z + .018 * (x / .25) ** 2 - .022 * max(0, -y - .13) / .10 + w * top)
    nu, nv = 420, 170; ang = lambda i: 2 * math.pi * i / nu; lat = lambda j: math.pi * (j / nv - .5); raw = lambda j, i: (A * sg(math.cos(lat(j)), .34) * sg(math.cos(ang(i)), .34), B * sg(math.cos(lat(j)), .34) * sg(math.sin(ang(i)), .34), H * sg(math.sin(lat(j)), .34)); J = list(range(1, nv))
    def uv(a, i): x, y, z = raw(J[a], i % nu); return (x * (1 + .06 * (H - z) / H), y * (1 + .06 * (H - z) / H) + (0 if z > 0 else .003))
    cloth('ch_seat', [[sit(*raw(j, i)) for i in range(nu)] for j in J], uv, m); edge = lambda t: (sg(math.cos(t), .34) * .2515, sg(math.sin(t), .34) * .2440, .008); ring = [sit(*edge(2 * math.pi * i / 96)) for i in range(97)]; ring = [(x, y, z) for x, y, z in ring]; cord('ch_piping', ring)
    top = lambda x, y: sit(x, y, H * max(0., 1 - max(abs(x) / A, abs(y) / B) ** 5.9) ** .17)
    for s in (-1, 1):
        for d in (-.0052, .0052): stitches('ch_stitch', [Vector(top(s * SX + d, y)) + Vector((0, 0, .0004)) for y in np.linspace(-.225, .225, 150)], thread)
    # back: the same block bent round the sitter
    U, V = 420, 120; W = math.radians(66); SU = .46
    def place(u, th, h): a = u * W; f = 1 - .34 * abs(u) ** 2.4; z = h * f + .012 * abs(u); lean = .20 * (z + .12); rx, ry = .262 + th, .240 + th; return (rx * math.sin(a), ry * math.cos(a) + lean - .010, .688 + z)
    ee = lambda u: max(max(0, 1 - max(0, (abs(u) - .82) / .18) ** 2) ** .5, .05)
    def skin_(u, t, lift=0.):
        e = ee(u); h = .122 * (.45 + .55 * e) * sg(math.sin(t), .42); d = (abs(u) - SU) * .30; k = .0040 * bell(d, .0045) - .0008 * math.sin(h * 430 + 2 * math.sin(h * 41)) * bell(d, .013); q = .0010 * math.sin(u * 11 + 2 * math.sin(h * 19)) * math.sin(h * 33 + 1); press = .0075 * bell(math.hypot(u * .33, h - .01), .10) if math.cos(t) < 0 else 0.
        return place(u, (.033 * e - (k + q + press) * min(1, e * 1.2) + lift) * sg(math.cos(t), .55), h)
    TT = [2 * math.pi * j / V for j in range(V)]; rows = [[skin_(2 * i / U - 1, t) for t in TT] for i in range(U + 1)]
    def uvb(a, j): u = 2 * a / U - 1; t = 2 * math.pi * j / V; h = .122 * sg(math.sin(t % (2 * math.pi)), .42); return (u * .315, h + (0 if math.cos(t) >= 0 else .5))
    cloth('ch_back', rows, uvb, m); us = np.linspace(-1, 1, 81); rim = lambda u, q: place(u, 0, .1225 * q * (.45 + .55 * ee(u))); L = [rim(u, 1) for u in us] + [rim(u, -1) for u in us[::-1]]; cord('ch_back_piping', L + L[:1])
    for s in (-1, 1):
        for d in (-.016, .016):
            for t0, t1 in ((-1.35, 1.35), (math.pi - 1.35, math.pi + 1.35)): stitches('ch_stitch', [Vector(skin_(s * SU + d, t, .0005)) for t in np.linspace(t0, t1, 150)], thread)

def notebook():
    """gear.py's open book and its drawing, now with a body of paper under each page, a few loose sheets on top, and a pencil with six sides, cut by a sharpener."""
    before = set(bpy.data.objects); G.notebook(); page = plain_ = None
    for o in list(bpy.data.objects):
        if o in before: continue
        k = o.name.split('.')[0]
        if k == 'nb_pages':
            q = o.data.materials[0]; page, plain_ = (q, plain_) if q.name.startswith('st_page') and 'plain' not in q.name else (page, q)
        if k in ('nb_pages', 'nb_pencil'): bpy.data.objects.remove(o)
    w, d = .148, .210; TH = .0062; Z0 = .0042; edge = once('nb_edge', lambda: (lambda q: (q.set('Base Color', q.mix(q.ramp(q.noise(1., 1., (6, 6, 4200)), .35, .65), (.60, .55, .46, 1), (.30, .265, .21, 1))), q.set('Roughness', .95), q.set('Normal', q.n('Bump', {'Strength': .9, 'Distance': .0003, 'Height': q.noise(1., 1., (6, 6, 4200))}).outputs[0]), q.m)[-1])(Look('nb_edge')))
    arch = lambda t: math.sin(math.pi * t ** .72) ** 1.2 * (1 - .40 * t) if 0 < t < 1 else 0.; r = np.random.default_rng(8)
    def hgt(s, t, y, k=1.):
        """Height of the paper at t (0 the fold, 1 the outer edge); the last page on the right has a corner that has been turned often."""
        c = max(0., t - .80) / .20 * max(0., -y / d - .28) / .22 if s > 0 else 0.; return Z0 + TH * k * min(1, t * 14 + .25) + .0085 * arch(t) * k + .0085 * c ** 1.6 * (k > .97)
    N = 40; K = 14
    for s, T in ((1, page), (-1, plain_)):
        g = lambda i, j, k, dx: (s * (w - dx) * i / N, (d - 2 * dx * .6) * (j / K - .5), hgt(s, i / N, d * (j / K - .5), k)); V = []; F = []
        border = [(i, 0) for i in range(N)] + [(N, j) for j in range(K)] + [(i, K) for i in range(N, 0, -1)] + [(0, j) for j in range(K, 0, -1)]; lv = 9
        for a in range(lv + 1): f = a / lv; V += [(lambda p: (p[0], p[1], Z0 + (p[2] - Z0) * f))(g(i, j, .95, .0010 + .0012 * (1 - f) * (1 if s > 0 else .6) + r.uniform(0, .00012))) for i, j in border]
        n = len(border); F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i)[::s] for a in range(lv) for i in range(n)]; edge.use_backface_culling = False; new('nb_block', V, F, edge, None, 40)
        for q, (dx, k, turn) in enumerate(((.0009, .965, .35), (.0004, .982, -.25), (0., 1., 0.))):
            t0 = math.radians(turn); P = [g(i, j, k, dx) for j in range(K + 1) for i in range(N + 1)]; P = [(x * math.cos(t0) - y * math.sin(t0), x * math.sin(t0) + y * math.cos(t0), z + .0001 * q) for x, y, z in P]; F = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i)[::s] for j in range(K) for i in range(N)]
            U = [((i / N) if s > 0 else 1 - i / N, j / K) for j in range(K + 1) for i in range(N + 1)]; o = new('nb_pages' if q == 2 else 'nb_sheets', P, F, T if q == 2 else plain_, None, None, U); so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .00012
    for q in (page, plain_): q.use_backface_culling = False
    # pencil: 175 mm, over the fold of the right page
    p, q = Vector((.020, -.088, 0)), Vector((.128, .050, 0)); e = (q - p).normalized(); R = .0036; ln = .172; top = lambda x, y: hgt(1, min(max(x / w, 0), 1), y); z0, z1 = [max(top(*(p + e * ln * f)[:2]) for f in np.linspace(a, b, 40)) for a, b in ((0, .5), (.5, 1.))]; lift = 0.
    line = lambda f: z0 + (z1 - z0) * f; lift = max(top(*(p + e * ln * f)[:2]) - line(f) for f in np.linspace(0, .97, 60)) + R * .93; a_ = Vector((p.x, p.y, line(0) + lift)); b_ = Vector((*(p + e * ln)[:2], line(1) + lift)); M = Matrix.Translation(a_) @ (b_ - a_).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    lac = once('nb_lacquer', lambda: Look('nb_lacquer', spec=.6).used((.62, .235, .030), .24, .06, .14).m); wood = once('nb_wood', lambda: (lambda k: k.set('Base Color', k.mix(k.noise(1., 3., (900, 900, 60)), (.60, .37, .20, 1), (.43, .245, .125, 1))).m)(Look('nb_wood', rough=.8))); lead = plain('nb_graphite', (.055, .055, .058), .34, .3); alu_ = plain('nb_ferrule', (.62, .60, .56), .28, 1.); gum = once('nb_gum', lambda: Look('nb_gum').used((.46, .175, .155), .85, .10).grain(700., .3).m)
    n = 72; hexa = lambda a: R / math.cos((a % (math.pi / 3)) - math.pi / 6) * .955 if True else R; hx = lambda k, z, f=1.: [((min(hexa(2 * math.pi * i / n), R * 1.075) * f) * math.cos(2 * math.pi * i / n), (min(hexa(2 * math.pi * i / n), R * 1.075) * f) * math.sin(2 * math.pi * i / n), z(i) if callable(z) else z) for i in range(n)]
    tip = ln; cone = .0205; cutz = lambda i: tip - cone + (R * 1.075 - min(hexa(2 * math.pi * i / n), R * 1.075)) * 5.2 + .0002 * math.sin(i * 2.7); o = skin('nb_pencil', [hx(0, .0125), hx(0, cutz)], lac, None, sharp=20); o.matrix_world = M
    rad = lambda z: (tip - z) / cone * R * 1.075; L = [hx(0, cutz)] + [[(rad(z) * math.cos(2 * math.pi * i / n), rad(z) * math.sin(2 * math.pi * i / n), z) for i in range(n)] for z in (tip - .0150, tip - .0100, tip - .0055)]; L[0] = [(rad(cutz(i)) * math.cos(2 * math.pi * i / n), rad(cutz(i)) * math.sin(2 * math.pi * i / n), cutz(i)) for i in range(n)]
    skin('nb_pencil_cut', L, wood, None, sharp=None).matrix_world = M; turned('nb_pencil_lead', [(rad(tip - .0055), tip - .0055), (rad(tip - .0012), tip - .0012), (.00012, tip - .0003), (0, tip - .0002)], lead, M, 28)
    turned('nb_ferrule', [(.0037, .0128)] + [(.00385 - .00022 * (k % 2), .0125 - .0009 * k) for k in range(11)] + [(.0036, .0022)], alu_, M, 40); turned('nb_rubber', [(.0035, .0030), (.0035, -.0032), (.0030, -.0046), (.0016, -.0052), (0, -.0053)][::-1], gum, M, 32)

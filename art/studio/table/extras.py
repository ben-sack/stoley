"""What stands on and beside the console: a pot plant, a small dish, the records in the cubbies. Metres."""
from .tools import *

CLAY = real('pot', (.36, .33, .28), .55, grain=1.4, bump=.40, smudge=.05, dust=.05)
SOIL = real('soil', (.020, .014, .010), .95, grain=4, bump=1, smudge=0)
STALK = real('stalk', (.095, .125, .045), .5, smudge=0)
BARK = real('bark', (.115, .082, .055), .8, grain=2.5, bump=.6, smudge=0)
GLAZE = real('dish', (.42, .39, .33), .22, smudge=.06, dust=.02)

def leaf_mat():
    """A rubber fig's leaf: thick, polished, a pale rib with side veins, lighter underneath."""
    if 'dj_leaf' in bpy.data.materials: return bpy.data.materials['dj_leaf']
    m = bpy.data.materials.new('dj_leaf'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs
    def math_(op, a, b=0., clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b)):
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L(q, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, b):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'; L(f, n.inputs[0])
        for i, q in ((6, a), (7, b)):
            if isinstance(q, tuple): n.inputs[i].default_value = (*q, 1)
            else: L(q, n.inputs[i])
        return n.outputs[2]
    u = N.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; s = N.new('ShaderNodeSeparateXYZ'); L(u.outputs[0], s.inputs[0]); a = N.new('ShaderNodeAttribute'); a.attribute_name = 'tone'; side = math_('ABSOLUTE', math_('SUBTRACT', s.outputs[0], .5)); rib = math_('SUBTRACT', 1, math_('DIVIDE', side, math_('SUBTRACT', .030, math_('MULTIPLY', s.outputs[1], .020))), True)
    w = math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('SUBTRACT', math_('MULTIPLY', s.outputs[1], 9.0), math_('MULTIPLY', side, 5.0))), .5)); vein = math_('MULTIPLY', math_('SUBTRACT', 1, math_('DIVIDE', w, .055), True), math_('SUBTRACT', .55, side)); top = mix(a.outputs['Fac'], (.016, .058, .020), (.060, .150, .032)); top = mix(math_('MULTIPLY', vein, .55), top, (.105, .190, .070)); g = N.new('ShaderNodeNewGeometry'); body = mix(g.outputs['Backfacing'], top, (.085, .150, .060)); L(mix(math_('MULTIPLY', rib, .85), body, (.270, .330, .130)), I['Base Color'])
    z = N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value = 45; c = N.new('ShaderNodeTexCoord'); L(c.outputs['Object'], z.inputs[0]); q = N.new('ShaderNodeMapRange'); q.inputs['To Min'].default_value, q.inputs['To Max'].default_value = .24, .46; L(z.outputs[0], q.inputs[0]); L(q.outputs[0], I['Roughness']); h = N.new('ShaderNodeBump'); h.inputs['Strength'].default_value = .35; h.inputs['Distance'].default_value = .0008; h.invert = True; L(math_('ADD', vein, rib), h.inputs['Height']); L(h.outputs[0], I['Normal']); return m

def free(p):
    """Where a leaf may be: between the left wall and the console, 8 cm from everything the arms do (their reach is measured from the console's middle), out of the room camera's picture, where only a tip would show at its left edge."""
    from .console import X0, C
    x, y, z = p; reach = -1.170 if y < 1.6 else -1.130 if y < 1.7 else -1.080 if y < 1.8 else -1.030; edge = -1.467 + .12 * (z - .82) - .345 * (y - 1.72) - .020
    return -2.030 < x < min(edge, X0 - .020 if z < .92 else C + reach) and 1.50 < y < 1.978

def plant(at, seed=11):
    """A rubber fig of the broad-leaved kind in a tall stoneware pot, in the left corner."""
    r = np.random.default_rng(seed); X, Y = at; P = Matrix.Translation((X * 1000, Y * 1000, 0)); g = Geo(); g.turned([(68, 0), (72, 2), (74, 6), (92, 470), (93.5, 482), (93.5, 497), (92, 500), (87, 500), (85.5, 496), (84.5, 470)], CLAY, P, 96, True, False); g.turned([(85, 474), (50, 480), (.1, 477)], SOIL, P, 40, False, False); put('plant_pot', g, Matrix(), None, 40)
    V, F, U, T = [], [], [], []; count = 0
    def leaf(p, d, L, tone):
        d = d.normalized(); s = d.cross(Vector((0, 0, 1))).normalized(); s = (Matrix.Rotation(r.uniform(-.5, .5), 3, d) @ s); n = s.cross(d); rows, W, bend, fold, pts = 10, L * r.uniform(.52, .62), r.uniform(.10, .34), r.uniform(.12, .34), []
        for i in range(rows + 1):
            v = i / rows; e = v ** .88; w = W / 2 * max(.012, 1 - abs(2 * e - 1) ** 2.35) ** .56; c = p + d * (L * v) - n * (bend * L * v * v)
            for q in (-1, -.55, 0, .55, 1): pts.append((c + s * (w * q) + n * (abs(q) * w * fold + (.0016 * math.sin(i * 1.9 + q * 4 + tone * 9) if abs(q) == 1 else 0)), (.5 + q / 2, v)))
        if not all(free(q) for q, _ in pts): return False
        k = len(V); V.extend(q for q, _ in pts); U.extend(q for _, q in pts); T.extend([tone] * len(pts)); F.extend((k + i * 5 + j, k + i * 5 + j + 1, k + i * 5 + j + 6, k + i * 5 + j + 5) for i in range(rows) for j in range(4)); return True
    stem = Geo()
    for i, (bx, by, tx, ty, top) in enumerate(((.00, .00, .040, -.080, 1.40), (-.03, -.02, -.090, -.150, 1.08), (.035, -.02, .130, -.170, 1.14), (-.02, .02, -.050, -.050, 1.26), (.01, -.04, .040, -.240, .95), (-.045, .01, -.140, -.110, .90), (.045, .01, .150, -.080, .98))):
        a, b = Vector((X + bx, Y + by, .474)), Vector((X + tx, Y + ty, top)); c = a.lerp(b, .5); c.x, c.y = a.x + (b.x - a.x) * .28, a.y + (b.y - a.y) * .28; at_ = lambda t: a * (1 - t) ** 2 + c * (2 * t * (1 - t)) + b * t * t; phi, last = r.uniform(0, 6.28), 0; z = .10 / (top - .474) * (1 + .2 * i)
        while z <= 1.0:
            p = at_(z); phi += 2.4; young = z ** 2
            for tries in range(28):                                        # a leaf turns until it has room and light
                f = phi + (tries + 1) // 2 * (.22 if tries % 2 else -.22); L_ = r.uniform(.135, .180) * (1 - .22 * young) * (1 if tries < 16 else .82); d = Vector((math.cos(f), math.sin(f), r.uniform(.35, 1.0) + .5 * young)).normalized(); st = p + d * r.uniform(.035, .058)
                if leaf(st, d + Vector((0, 0, -.10)), L_, .15 + .6 * young * r.uniform(.5, 1.2) + r.uniform(0, .2)): tube('plant_twig', [tuple(p), tuple(p.lerp(st, .5) + Vector((0, 0, .003))), tuple(st)], .0017, STALK, None, 4); count += 1; last = z; break
            z += r.uniform(.030, .040) / (top - .474)
        end = min(1.0, last + .02); up = (at_(end) - at_(end - .1)).normalized()
        for tries in range(60):                                            # the youngest leaves stand up from the tip
            if leaf(at_(end), up + Vector((r.uniform(-.5, .5), r.uniform(-.6, .3), 0)), r.uniform(.085, .115), .9): break
        rings = []; N_ = 14                                                # the stem ends where its last leaf does, and thins on the way
        for t in range(N_ + 1): p = at_(end * t / N_) * 1000; rad = (5.6 - .5 * i) * (1 - .62 * t / N_) * (1 + .10 * math.sin(t * 2.6)); rings.append([p + Vector((a_, b_, 0)) for a_, b_ in circle(rad, 9)])
        k = len(stem.v); stem.v += [q for ring in rings for q in ring]; m0, m1 = stem.slot(BARK), stem.slot(STALK)
        for t in range(N_):
            for j in range(9): stem.f.append([k + t * 9 + j, k + t * 9 + (j + 1) % 9, k + (t + 1) * 9 + (j + 1) % 9, k + (t + 1) * 9 + j]); stem.m.append(m0 if t < N_ * .55 else m1)
    put('plant_stems', stem, Matrix(), None, 60); me = bpy.data.meshes.new('plant_leaves'); me.from_pydata(V, [], F); u = me.uv_layers.new(name='UVMap').data; [setattr(u[l.index], 'uv', U[l.vertex_index]) for l in me.loops]; a = me.attributes.new('tone', 'FLOAT', 'POINT'); [setattr(a.data[i], 'value', float(q)) for i, q in enumerate(T)]; me.materials.append(leaf_mat()); me.shade_smooth(); link(bpy.data.objects.new('plant_leaves', me)); print('LEAVES', count)

def label(release):
    """A printed label for the record on the live deck: the cover's own art above, title, artist, label and year below, all as they stand in lib/releases.ts. Nothing here is specific to one release but its paper colour."""
    import re
    root = os.path.dirname(os.path.dirname(os.path.dirname(HERE_))); row = next(l for l in open(os.path.join(root, 'lib', 'releases.ts'), encoding='utf-8') if f"id: '{release}'" in l); get = lambda k: re.search(k + r""":\s*(?:'([^']*)'|"([^"]*)")""", row); say = lambda k: next(q for q in get(k).groups() if q); D = bpy.data.objects; o = D['label_test-loop-a']
    m = bpy.data.materials.new('dj_label_' + release); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs; i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(root, 'public', 'covers', release + '.jpg'), check_existing=True); i.extension = 'EXTEND'; c = N.new('ShaderNodeTexCoord'); a = N.new('ShaderNodeMapping'); a.inputs['Scale'].default_value = (10, 10, 1); a.inputs['Location'].default_value = (.5, .277, 0); L(c.outputs['Object'], a.inputs[0]); L(a.outputs[0], i.inputs[0])
    px = np.empty(len(i.image.pixels), np.float32); i.image.pixels.foreach_get(px); w, h = i.image.size; px = px.reshape(h, w, 4)[:, :, :3]; edge = np.median(np.concatenate([px[int(h * .90):int(h * .97), :].reshape(-1, 3), px[:, int(w * .01):int(w * .04)].reshape(-1, 3)]), axis=0); lin = lambda q: tuple(float(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in q); paper = lin(edge)
    s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0]); k = N.new('ShaderNodeMath'); k.operation = 'GREATER_THAN'; k.inputs[1].default_value = -.0056; L(s.outputs[1], k.inputs[0]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; L(k.outputs[0], x.inputs[0]); x.inputs[6].default_value = (*paper, 1); L(i.outputs[0], x.inputs[7]); L(x.outputs[2], I['Base Color']); I['Roughness'].default_value = .62
    o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(m); g = Geo(); dark = sum(edge) / 3 < .62; ink = real('label_ink_light', (.80, .70, .52), .6, smudge=0) if dark else INK_DARK; z = 2.13
    g.turned([(49.4, z), (49.15, z)], ink, Matrix(), 96, False, False); meet(g, -49.4, -5.6, 49.4, -5.6, .35, ink, z)
    for body, cap, y, font in ((say('title').upper(), 5.2, -16.6, 'expanded'), ('STOLEY', 2.7, -23.2, 'expanded'), (say(' label'), 2.0, -29.6, 'text'), (say('type') + '  ' + say('year'), 2.0, -34.4, 'text')):
        me = text(body, cap, font); wide = max(v.co.x for v in me.vertices) - min(v.co.x for v in me.vertices); room_ = 2 * math.sqrt(47 ** 2 - (y - 1) ** 2) - 4; g.add(me, ink, Matrix.Translation((0, y, z)) @ Matrix.Diagonal((min(1, room_ / wide), min(1, room_ / wide), 1, 1)))
    q = put('label_print', g, Matrix(), o.parent); q.matrix_local = o.matrix_local; print('LABEL', release, 'paper', [round(v, 2) for v in edge])

def dish(x, y, z):
    """A small stoneware dish with the spare needle's screwdriver-free companions of a deck: a 6.3 mm adaptor and two felt pads."""
    M = Matrix.Translation((x * 1000, y * 1000, z * 1000)); g = Geo(); g.turned([(24, 0), (25, .8), (36, 8), (41.5, 14.5), (41.8, 15.6), (40.8, 15.8), (35, 10), (24, 4), (.1, 3.2)], GLAZE, M, 72, True, False); put('dish', g, Matrix(), None, 50)
    J = M @ Matrix.Translation((-6, 3, 9.2)) @ Matrix.Rotation(math.radians(38), 4, 'Z') @ Matrix.Rotation(math.radians(88), 4, 'Y'); g = Geo(); g.turned([(4.6, -14), (4.8, -13), (4.8, 1), (4.2, 1.6), (3.15, 2)], GOLD, J, 32, True, False); g.turned([(3.15, 2), (3.15, 24), (3.0, 24.4), (3.15, 24.8), (3.15, 29), (2.3, 30.2), (3.0, 32), (.4, 34.6)], GOLD, J, 28, False, True); [g.turned([(3.2, z_), (3.2, z_ + .9)], GAP, J, 28, False, False) for z_ in (15, 24)]; put('dish_adaptor', g, Matrix(), None, 40)

# ------------------------------------------------------------------ records
TONES = [((.50, .47, .40), .75), ((.030, .030, .032), .55), ((.26, .035, .022), .6), ((.030, .075, .11), .6), ((.24, .22, .19), .8), ((.58, .55, .49), .7), ((.36, .17, .035), .6), ((.012, .012, .013), .35), ((.10, .16, .11), .65), ((.40, .33, .22), .85), ((.085, .055, .10), .6), ((.62, .60, .56), .45), ((.15, .15, .155), .6), ((.32, .10, .055), .65)]
def card():
    """Printed board: scuffed where neighbours rub, grey where the edge has broken."""
    out = [real(f'lp_{i}', c, ro, smudge=.10, grain=1.1, bump=.10, dust=.02, coat=.12 if ro < .6 else 0) for i, (c, ro) in enumerate(TONES)]; return out, real('lp_worn', (.17, .152, .125), .85, smudge=0), real('lp_inner', (.66, .64, .58), .8, smudge=0), real('lp_vinyl', (.010, .010, .011), .25, smudge=.05)
def cover_mat(c):
    n = 'dj_cover_' + c
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; I = N['Principled BSDF'].inputs; i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE_))), 'public', 'covers', c + '.jpg'), check_existing=True); L(i.outputs[0], I['Base Color']); I['Roughness'].default_value = .42; I['Coat Weight'].default_value = .15; return m
TITLES = ('Seeking Pleasure', 'Annie', 'Push That', 'Brrr', 'Kilimanjaro', 'Forget Her', 'Yesu', 'Let It Whip', 'Here We Go Again', 'Lies to be Told', 'Back to the Funk', 'Slave', 'Shake That Thang!')

def sleeve(g, M, t, tone, worn, title=None, band_=None, label=0):
    """One record in its sleeve, on edge, spine to -Y; label moves its label up or down. M: its lower front edge's middle. t: thickness, in mm."""
    S = 314; e = .45; o = lambda x, y, z: M @ Vector((x, y, z)); h = t / 2
    A = [(-h, e), (-h + e, 0), (h - e, 0), (h, e), (h, S), (-h, S)]
    for i in range(6):
        a, b = A[i], A[(i + 1) % 6]; g.face([o(*a, .4), o(*b, .4), o(*b, S - .4), o(*a, S - .4)], worn if i in (0, 2) else tone)
    g.face([o(a, b, S - .4 if abs(a) == h else S) for a, b in A], worn); g.face([o(a, b, .4) for a, b in reversed(A)], worn)
    if band_: g.face([o(-h + e, -.05, 262 + label), o(h - e, -.05, 262 + label), o(h - e, -.05, 294 + label * .8), o(-h + e, -.05, 294 + label * .8)], band_)
    if title and t > 3.4: g.add(text(title, min(1.9, t * .46), 'text', 'LEFT'), INK if title_dark(tone) else INK_DARK, M @ Matrix.Translation((min(1.9, t * .46) / 2, -.08, 40)) @ Matrix(((0, -1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))) @ Matrix.Identity(4))
def title_dark(tone): return sum(TONES[int(tone.name.split('_')[-1])][0]) < .75

def shelf(name, x0, x1, z, seed, fill=1.0, lean=None, cover=None, front=1.520, out=()):
    """A cubby of records between x0 and x1, standing on z. fill: how much of it they take before the last ones fall against them; out: which stand proud, as (share along the row, mm); cover: one of our own covers on the face of the last."""
    r = np.random.default_rng(seed); tones, worn, inner, vinyl = card(); g = Geo(); x = x0 * 1000 + 1.5; end = (x0 + (x1 - x0) * fill) * 1000 - 1.5; k = 0; row = []
    while True:
        t = float(r.choice((2.9, 3.2, 3.6, 4.2, 5.4, 6.8), p=(.18, .27, .27, .16, .08, .04)))
        if x + t > end: break
        row.append((x + t / 2, t)); x += t + float(r.uniform(.15, .8))
    n = len(row); proud = {min(n - 1, int(a * n)): b for a, b in out}; block = r.integers(0, 14)
    for i, (c, t) in enumerate(row):
        if r.random() < .55: block = r.choice(14, p=np.array((9, 16, 6, 7, 9, 7, 5, 14, 5, 6, 3, 5, 6, 2)) / 100)
        y = front * 1000 + float(r.normal(0, 1.6)) - proud.get(i, float(r.uniform(5, 12)) if r.random() < .05 else 0); sl = math.radians(float(r.normal(0, .12))); M = Matrix.Translation((c, y, z * 1000 + .3)) @ Matrix.Rotation(sl, 4, 'Y'); tn = tones[block]
        sleeve(g, M, t, tn, worn, title=TITLES[r.integers(0, 13)] if r.random() < .10 else None, band_=tones[r.integers(0, 14)] if r.random() < .08 else None, label=float(r.uniform(-190, 8)))
        if r.random() < .10 or i in proud:                                 # an inner sleeve that has slid out
            d = float(r.uniform(4, 11)); g.face([M @ Vector(p) for p in ((-.5, -d, 5), (.5, -d, 5), (.5, -d, 308), (-.5, -d, 308))], inner); [g.face([M @ Vector(p) for p in ((s * .5, -d, 5), (s * .5, 1, 5), (s * .5, 1, 308), (s * .5, -d, 308))][::s], inner) for s in (-1, 1)]; g.face([M @ Vector(p) for p in ((-.5, -d, 308), (.5, -d, 308), (.5, 1, 308), (-.5, 1, 308))], inner)
    if lean:                                                               # the last ones, fallen against the row
        for i in range(lean):
            a = math.radians(9.5 + 2.3 * i + float(r.uniform(-.3, .3))); t = 3.4; foot = x + 315 * math.sin(a) + 1.5 + i * 4.6 - i * .2; y = front * 1000 + float(r.uniform(-3, 8)); M = Matrix.Translation((foot, y, z * 1000 + .4)) @ Matrix.Rotation(-a, 4, 'Y'); tn = tones[int(r.choice((0, 5, 7, 11)))]; sleeve(g, M, t, tn, worn)
            if i == lean - 1 and cover: me = bpy.data.meshes.new(name + '_cover'); q = [M @ Vector((t / 2 + .15, a_, b_)) * 1 for a_, b_ in ((2, 2), (312, 2), (312, 312), (2, 312))]; me.from_pydata([p * MM for p in q], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UVMap').data; [setattr(u[j], 'uv', c_) for j, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(cover_mat(cover)); link(bpy.data.objects.new(name + '_cover', me))
    put(name, g, Matrix(), None, 20); return n

def facing(name, x, z, cover, front=1.512, tilt=5, turn=0):
    """One of our own covers, standing in front of the row, face to the room."""
    M = Matrix.Translation((x, front, z + .0006)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(-tilt), 4, 'X'); o = box(name, (.314, .0036, .314), (0, .0018, .157), card()[1], .0005, 1, scale=None); o.matrix_world = M @ o.matrix_world
    me = bpy.data.meshes.new(name + '_face'); me.from_pydata([(a, -.00012, b) for a, b in ((-.1565, .0006), (.1565, .0006), (.1565, .3134), (-.1565, .3134))], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UVMap').data; [setattr(u[j], 'uv', c) for j, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(cover_mat(cover)); q = link(bpy.data.objects.new(name + '_face', me)); q.matrix_world = M

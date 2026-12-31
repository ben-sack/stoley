"""The television as a broadcast monitor: Sony PVM, the M4 front, in its 20-inch proportions (450 x 458 mm) made 11 per cent larger, because the picture on
the page is 428 x 321 mm and may not move or change. Glass, picture surface and their places are tv.py's own; names of nodes stay (tv, tv_screen, tv_glass, tv_knob_*).

The case under it is 81 mm lower than before, so that the glass keeps its height: this set has its controls below the tube and not beside it.
Its depth is cut to 330 mm, the real one is 500: the wall is behind it and nobody sees the back. Origin as before: under the old set's feet."""
from .parts import *
from scene.modules import tv

W, H, D, DOWN = .499, .508, .330, .081                                    # DOWN: how far this set reaches below the old one's base
STRIP = .084                                                             # the drawer with the controls
GZ = tv.H_ / 2 + DOWN                                                    # middle of the glass above this set's base

def pvm(M=Matrix(), still=None, power=2.7):
    before = set(bpy.data.objects); t = empty('tv', (0, 0, 0)); X = tv.TX; F = lambda x, z, y=0.: Matrix.Translation((x, y, z)) @ UP
    face = moulded('pv_front', (.034, .035, .037), .50, .30, .12); gloss = moulded('pv_hood', (.012, .012, .0125), .42, .22, .05); box_ = powder('pv_case', (.150, .146, .134), .46, .45); black = plain('pv_black', (.008, .008, .008), .6); ink = plain('pv_ink', (.56, .56, .54), .5)
    at_y = lambda pts, y: [(x + X, y, z) for x, z in pts]; hood = lambda a, r, b=0: [(x, z + GZ) for x, z in tv.rounded(tv.OPEN_W + 2 * a, tv.OPEN_H + 2 * a, r, b)]; full = lambda q, y0, y1, r: [(x, z + (y0 + y1) / 2) for x, z in tv.rounded(W - 2 * q, y1 - y0 - 2 * q, max(r - q, .0004))]
    lo, hi = STRIP + .0012, H; L = [at_y(full(0, lo, hi, .0040), .030), at_y(full(0, lo, hi, .0040), .0022)] + [at_y(full(.0022 * (1 - math.sin(a)), lo, hi, .0040), .0022 * (1 - math.cos(a))) for a in np.radians((60, 30, 0))][::1]
    L = [at_y(full(0, lo, hi, .0040), .030)] + [at_y(full(.0022 * (1 - math.cos(a)), lo, hi, .0040), .0022 * (1 - math.sin(a))) for a in np.radians((0, 30, 60, 90))]
    skin('tv_bezel', L + [at_y(hood(.0262, .0075), .0)], face, t, sharp=30)
    ty = tv.tube_y; H0 = [at_y(hood(.0262, .0075), .0)] + [at_y(hood(.0262 - .0012 * (1 - math.cos(a)), .0072), .0012 * math.sin(a)) for a in np.radians((45, 90))]
    for k in np.linspace(.04, 1, 9): p = tv.rounded(tv.OPEN_W + 2 * (.0250 - .0212 * k), tv.OPEN_H + 2 * (.0250 - .0212 * k), .0072 + .0258 * k, .0025 * k); H0.append([(x + X, .0014 * (1 - k) + (ty(x, z) - .0032) * k, z + GZ) for x, z in p])
    skin('tv_hood', H0, gloss, t, sharp=32); ring = lambda a, k: [(x + X, ty(x, z) + k, z + GZ) for x, z in tv.rounded(tv.OPEN_W + 2 * a, tv.OPEN_H + 2 * a, .033, .0025)]
    skin('tv_gasket', [ring(.0038, -.0032), ring(.0030, -.0036), ring(.0010, -.0030), ring(0, .0004), ring(0, .0060)], black, t, sharp=60)
    # the tube: its surface and the picture on it, untouched
    hold = empty('tv_tube', (0, 0, DOWN), 0, t); tv.tube_face('tv_glass', tv.OPEN_W + .024, tv.OPEN_H + .024, .0016, mat('tv_glass', color=(.020, .024, .022), rough=.07, coat=.5), hold); s = tv.tube_face('tv_screen', tv.OPEN_W + .008, tv.OPEN_H + .006, 0, mat('tv_screen', color=(.01, .012, .011), rough=.1), hold)
    if still:
        q = Look('pv_picture', (.010, .011, .012), .09, spec=.6); im = q.n('TexImage', image=img(still)); q.set('Emission Color', im.outputs[0]).set('Emission Strength', power).set('Roughness', q.math('ADD', .055, q.math('MULTIPLY', q.ramp(q.noise(9., 5.), .52, .70), .16))); s.data.materials.clear(); s.data.materials.append(q.m)      # wiped, not quite evenly
    else: s.hide_render = True
    # marks and tally light on the front
    y = -.0002; zt = (H + GZ + tv.OPEN_H / 2 + .0262) / 2; zb = (STRIP + GZ - tv.OPEN_H / 2 - .0262) / 2
    words('tv_mark', 'Trinitron', .0056, ink, F(X - W / 2 + .022, zt - .0028, y), 'expanded', 'LEFT', sx=.92); words('tv_mark', 'SONY', .0072, plain('pv_badge', (.70, .69, .66), .28, 1.), F(X, zb - .0036, 0), 'expanded', depth=.0008, sx=1.16)
    slab('tv_tally_rim', .041, .0165, .0012, gloss, F(X, zt), .0018, .0005); slab('tv_tally', .036, .0120, .0017, moulded('pv_tally', (.27, .27, .26), .30, .05, .05), F(X, zt), .0012, .0004)
    # the drawer: end pieces that are its handles, a sunk plate, a lip below
    for sx in (-1, 1): slab('tv_drawer_end', .0135, STRIP - .0028, .0370, face, F(X + sx * (W / 2 - .0068), (STRIP - .0016) / 2 + .0002, .0300), .0040, .0025, 4)
    pw, pc = W - .0290, (STRIP - .0016) / 2 + .0002; slab('tv_drawer', pw, STRIP - .0040, .0245, moulded('pv_panel', (.0145, .0148, .0155), .46, .22, .08), F(X, pc, .0290), .0020, .0010); P = .0043      # y of the plate's face
    Q = lambda x, z: F(X - W / 2 + x, z, P)                              # x from the left edge of the set, on the plate
    gx0, gx1 = .0230, .1230; slab('tv_grille_rim', gx1 - gx0, .0640, .0010, gloss, Q((gx0 + gx1) / 2, pc), .0030, .0004); n = 38; m_ = 15; hole = black
    G = once('pv_grille', lambda: (lambda q: (q.set('Alpha', q.math('GREATER_THAN', (lambda s: q.math('MAXIMUM', q.math('MULTIPLY', q.math('ABSOLUTE', q.math('SUBTRACT', q.math('FRACT', q.math('MULTIPLY', q.math('ADD', s.outputs[0], 5.), 420.)), .5)), 1.), q.math('ABSOLUTE', q.math('SUBTRACT', q.math('FRACT', q.math('MULTIPLY', q.math('ADD', s.outputs[1], 5.), 420.)), .5))))(q.n('SeparateXYZ', {0: q.co()})), .32)), q.m)[1])(Look('pv_grille', (.020, .020, .021), .40, .5, two_sided=True)))
    slab('tv_grille_dark', gx1 - gx0 - .0040, .0600, .0012, plain('pv_dark', (.003, .003, .003), .9), Q((gx0 + gx1) / 2, pc), .0020, .0002); slab('tv_grille', gx1 - gx0 - .0030, .0610, .0026, G, Q((gx0 + gx1) / 2, pc), .0025, .0010)
    cap = .00185; label = lambda b, x, z, c=cap, al='CENTER': words('tv_print', b, c, ink, Q(x, z) @ Matrix.Translation((0, 0, .00018)), 'text', al, res=2, track=1.04)
    key = moulded('pv_key', (.105, .106, .108), .44, .15, .08); lamp = lit('pv_key_lit', (1, .72, .36), 1.1)
    def button(x, z, on=False, w=.0088, h=.0068):
        slab('tv_key_gap', w + .0016, h + .0016, .0003, black, Q(x, z), .0010, .0001); slab('tv_key', w, h, .0030, key, Q(x, z), .0009, .0006, 3)
        if on: slab('tv_key_lamp', w * .42, .0011, .0032, lamp, Q(x, z + h * .14), .0003, .0001)
    U = (('A/RGB', 'B/COMPONENT', 'C/SDI', 'LINE/RGB', 'EXT SYNC'), ('DEGAUSS', 'BLUE ONLY', 'UNDER SCAN', 'H/V DELAY', '16:9')); zu, zl = pc + .0140, pc - .0125
    for r, (z, row) in enumerate(((zu, U[0]), (zl, U[1]))):
        for i, b in enumerate(row): x = .1395 + i * .0206; button(x, z, (r, i) in ((0, 1),)); label(b, x, z + .0068 if r == 0 else z - .0083, .00150)
    label('INPUT SELECT', .1395 + .0206, zu + .0118, .0016); 
    for x, z, b in ((.2465, zu, 'MENU'), (.2635, zu, 'ENTER'), (.2465, zl, '–'), (.2635, zl, '+')): button(x, z); label(b, x, z + .0068 if z == zu else z - .0083, .0016 if len(b) > 1 else .0022)
    line = lambda x0, x1, z: slab('tv_rule', x1 - x0, .0003, .00016, ink, Q((x0 + x1) / 2, z), .0001, .00005); line(.2400, .2700, pc + .0005)
    knob = moulded('pv_knob', (.016, .016, .017), .42, .15, .10); K = (('APERTURE', None), ('BRIGHT', None), ('CHROMA', 'tv_knob_channel'), ('PHASE', None), ('CONTRAST', None), ('VOLUME', 'tv_knob_volume'))
    for i, (b, node) in enumerate(K):
        x = .2925 + i * .0268; z = pc - .0010; e = empty(node or f'tv_knob_{b.lower()}', (0, 0, 0), 0); e.matrix_world = Q(x, z) @ Matrix.Rotation(math.radians((-20, 12, 0, 4, 28, -58)[i]), 4, 'Z'); bpy.context.view_layer.update()
        for o in ribbed('tv_knob_grip', .0078, .0125, knob, e.matrix_world, 22, .00045, line=(ink, .0020, .0010), dome=.0002): o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
        turned('tv_knob_well', [(.0099, .0001), (.0096, .0007), (.0087, .0007), (.0083, .0001)], gloss, Q(x, z), 40); label(b, x, z + .0166, .0017)
        for k, a in enumerate(np.radians(np.linspace(-135, 135, 11))): slab('tv_tick', .00032, .0014, .00016, ink, Q(x, z) @ Matrix.Rotation(-a, 4, 'Z') @ Matrix.Translation((0, .0114, 0)), .0001, .00005, 1, 2)
        for q, l in ((-1, ('PUR' if b == 'PHASE' else 'MIN')), (1, ('GRN' if b == 'PHASE' else 'MAX'))): label(l, x + q * .0074, z - .0164, .0013)
    x = .4585; button(x + .006, pc - .0010, False, .0110, .0090); e = empty('tv_knob_power', (0, 0, 0)); e.matrix_world = Q(x + .006, pc - .0010); label('POWER', x + .006, pc + .0115, .0017); turned('tv_led', [(.0016, 0), (.0013, .0008), (0, .0011)], lit('pv_led', (.05, .85, .16), 2.4), Q(x - .0065, pc - .0010), 16); turned('tv_led', [(.0012, 0), (.0009, .0005), (0, .0007)], plain('pv_led_off', (.10, .035, .010), .3), Q(x - .0065, pc - .0185), 14); label('REMOTE', x + .0045, pc - .0193, .0016)
    # steel case with slots and screws, feet
    cl = lambda q, y: [(x + X, y, z + H / 2) for x, z in rrect(W - .006 - 2 * q, H - .004 - 2 * q, max(.0030 - q, .0004), 4)]; skin('tv_case', [cl(0, .0285), cl(0, D - .0015), cl(.0015, D)], box_, None, (False, True)); vent = []
    for s in (-1, 1):
        for zc, rows in ((H - .090, 7), (.150, 6)):
            for r in range(rows):
                for k in range(3): vent.append(((.0012, .0480, .0044), (X + s * (W / 2 - .0030), .150 + k * .0560, zc - r * .0105)))
        for yy, zz in ((.052, H - .030), (.052, .110), (D - .022, H - .030), (D - .022, .050)): turned('tv_screw', [(.0046, 0), (.0046, .0008), (.0034, .0019), (.0012, .0021), (.0010, .0012), (0, .0012)], steel(), Matrix.Translation((X + s * (W / 2 - .0030), yy, zz)) @ Matrix.Rotation(s * math.pi / 2, 4, 'Y'), 20)
    boxes('tv_vents', vent, black, 0)
    for k in range(9): boxes('tv_top_vents', [((.060, .0040, .0012), (X + q * .078, .190 + k * .0120, H - .0020)) for q in (-1.5, -.5, .5, 1.5)], black, 0)
    skin('tv_back', [[(x + X, D + dy, z + H / 2 + dz) for x, z in rrect(w, h, .02)][::-1] for w, h, dy, dz in ((W - .05, H - .07, -.001, .01), (W - .07, H - .09, .030, .01))], face, t, (False, True))
    for sx in (-1, 1):
        for yy in (.045, D - .045): turned('tv_foot', [(0, -.0140), (.0140, -.0140), (.0155, -.0120), (.0165, 0)], rubber(), Matrix.Translation((X + sx * (W / 2 - .060), yy, .0002)), 28)
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                                            # one tree under `tv`
        if o not in before and o is not t and o.parent is None: w_ = o.matrix_world.copy(); o.parent = t; o.matrix_world = w_
    if still and power > 1.6: panel('L_crt', (.38, .28), (X, -.02, GZ), 2.4, (.62, .60, 1), (X, -2, .5)); l = bpy.data.objects['L_crt']; bpy.context.view_layer.update(); w_ = l.matrix_world.copy(); l.parent = t; l.matrix_world = w_
    t.matrix_world = M @ Matrix.Translation((0, -tv.D / 2, tv.FOOT - DOWN)); bpy.context.view_layer.update(); return [o for o in bpy.data.objects if o not in before]

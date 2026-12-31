"""Novation Launchkey 49 MK3: 789 x 258 mm, 62 mm high, 77 with its dials. Every key, wheel, pad, slider and word stands where the maker's own top view shows it.
Origin: middle of the front edge, on the desk, front to -Y. at(px, py) counts in the units of that view: 2043 to the width."""
from .parts import *
U = .789 / 2043; W, D = .789, .258; TOP = .0560; KEYTOP = .0545
at_ = lambda px, py, z=TOP: Matrix.Translation(((px - 1061.5) * U, (667 - py) * U, z))
# the keys turn about a line along their back end, at the height of the playing surface: 10 mm down at the front of a white one
X_ = lambda px: (px - 1061.5) * U; Y_ = lambda py: (667 - py) * U; WW = (X_(2023) - X_(284)) / 29; FRONT_W, FRONT_B, BACK_K = Y_(664), Y_(543), Y_(315); HINGE = (0, BACK_K, KEYTOP); TRAVEL = .010; PRESS = math.asin(TRAVEL / (BACK_K - FRONT_W))
C_ = {0: -7, 1: 2, 3: -9, 4: 0, 5: 9}                                       # black keys after these white ones of an octave, and how far each stands off the joint
WHITE_KEYS = [36 + 12 * (i // 7) + (0, 2, 4, 5, 7, 9, 11)[i % 7] for i in range(29)]; BLACK_KEYS = [WHITE_KEYS[i] + 1 for i in range(28) if i % 7 in C_]      # MIDI numbers in the order they are built in: C2 to C6
def keys():
    """Number -> the middle of what a finger can press (of a white key: its wide part before the black ones; of a black one: its flat top), width, length to the hinge, black or not. In the keyboard's own axes."""
    w = {n: dict(middle=(X_(284) + (i + .5) * WW, (FRONT_W + FRONT_B) / 2, KEYTOP), width=WW - .0010, length=BACK_K - FRONT_W, black=False) for i, n in enumerate(WHITE_KEYS)}; at0 = [i for i in range(28) if i % 7 in C_]
    b = {n: dict(middle=(X_(284) + (i + 1) * WW + C_[i % 7] * U, (FRONT_B + .0104 + BACK_K) / 2, KEYTOP + .0112), width=.0128, length=BACK_K - FRONT_B, black=True) for i, n in zip(at0, BLACK_KEYS)}; return dict(sorted((w | b).items()))

def launchkey(M=Matrix()):
    before = set(bpy.data.objects); body = moulded('lk_body', (.0165, .0168, .0175), .47, .30, .14); ink = plain('lk_ink', (.60, .60, .60), .5); black = plain('lk_black', (.006, .006, .006), .6); x = lambda px: (px - 1061.5) * U; y = lambda py: (667 - py) * U
    # one moulded top with the bay of the keys left open, on a tray with a visible joint
    bay = [(x(275), 0), (x(275), y(311)), (x(2032), y(311)), (x(2032), 0)]; r = .0035
    out = [(-W / 2, 0)] + bay + [(W / 2, 0), (W / 2, D - r)] + [(W / 2 - r + r * math.cos(a), D - r + r * math.sin(a)) for a in np.radians((30, 60, 90))] + [(-W / 2 + r - r * math.sin(a), D - r + r * math.cos(a)) for a in np.radians((0, 30, 60, 90))]
    prism('lk_top', out, .0190, TOP, body, .0013, 3); prism('lk_tray', [(-W / 2 + .0010, .0012), (W / 2 - .0010, .0012), (W / 2 - .0010, D - .0010), (-W / 2 + .0010, D - .0010)], .0050, .0183, moulded('lk_tray', (.011, .011, .0115), .55, .3), .0004, 1)
    [turned('lk_foot', [(0, 0), (.0085, 0), (.0090, .0010), (.0090, .0060)], rubber(), Matrix.Translation((sx * .360, yy, 0)), 24) for sx in (-1, 1) for yy in (.025, D - .025)]
    # under the keys the case is closed from wall to wall: a dark bed that falls to the front as a pressed key does, half a millimetre below it. Nothing is open when a key is down
    l, h, f, e = x(275) - .0005, x(2032) + .0005, .0072, y(311) + .0005; low, high = KEYTOP - .0014 - math.tan(PRESS) * (BACK_K - f), KEYTOP - .0014; V = [(l, f, .0183), (h, f, .0183), (h, e, .0183), (l, e, .0183), (l, f, low), (h, f, low), (h, BACK_K, high), (l, BACK_K, high), (h, e, high), (l, e, high)]
    new('lk_guide', V, [(0, 1, 5, 4), (4, 5, 6, 7), (7, 6, 8, 9), (3, 0, 4, 7, 9), (1, 2, 8, 6, 5), (2, 3, 9, 8), (3, 2, 1, 0)], black, sharp=10)
    box('lk_guide', (h - l, .0016, .0177), ((l + h) / 2, .0038, .02715), black, 0, scale=None)      # its front wall, under the keys' lips and before their fronts: a lip that is down ends 3 mm above it
    # while all keys are up: what closes the gaps between the white ones, or the lamp shines through them on to the desk's edge. In the stills and in the bakes, not in the browser's model, where it would stand beside a key that is down
    [box('lk_dark', (x(2020) - x(287), b - a, h - g), ((x(287) + x(2020)) / 2, (a + b) / 2, (g + h) / 2), black, 0, scale=None) for a, b, g, h in ((.0076, y(320), .0300, KEYTOP - .0014), (.0018, .0076, KEYTOP - .0046, KEYTOP - .0014))]
    # keys: a lip over a set-back front, each a hair different from its neighbour
    ivory = once('lk_ivory', lambda: Look('lk_ivory', spec=.5).used((.78, .765, .725), .24, .05, .10).m); ebony = once('lk_ebony', lambda: Look('lk_ebony', spec=.5).used((.0115, .0115, .012), .27, .10, .14).m)
    wx = lambda i: x(284) + (i + .5) * (x(2023) - x(284)) / 29; ww = (x(2023) - x(284)) / 29; V = []; F_ = []
    def add(loops):
        k = len(V); n = len(loops[0]); [V.extend(l) for l in loops]; F_.extend([(k + a * n + i, k + a * n + (i + 1) % n, k + (a + 1) * n + (i + 1) % n, k + (a + 1) * n + i) for a in range(len(loops) - 1) for i in range(n)]); F_.append(tuple(range(k + (len(loops) - 1) * n, k + len(loops) * n)))
    for i in range(29):
        dz = rng.uniform(-.00012, .00012); w = ww - .0010; y0, y1 = y(664), y(315); cx, cy, d = wx(i) + rng.uniform(-.00006, .00006), (y0 + y1) / 2, y1 - y0; q = lambda g, z, back=0.: [(a, b + (back if b < cy else 0), z + dz) for a, b in rrect(w - 2 * g, d - 2 * g, max(.0012 - g, .0003), 3, cx, cy)]
        add([q(.0002, .0335, .0040), q(.0002, KEYTOP - .0052, .0040), q(.0002, KEYTOP - .0048, .0004), q(0, KEYTOP - .0044)] + [q(.0011 * (1 - math.cos(a)), KEYTOP - .0011 + .0011 * math.sin(a)) for a in np.radians((0, 30, 60, 90))])
    new('lk_white', V, F_, ivory, sharp=38); V, F_ = [], []
    for i in range(28):
        if i % 7 not in C_: continue
        cx = wx(i) + ww / 2 + C_[i % 7] * U; h = .0112; y1 = y(315)
        def ring(w, y0, z, g): return [(cx + a, b, z) for a, b in rrect(w, y1 - y0, g, 4, 0, (y0 + y1) / 2)]
        f0 = y(543); add([ring(.0128, f0, KEYTOP - .012, .0008), ring(.0128, f0, KEYTOP + .0010, .0010), ring(.0119, f0 + .0036, KEYTOP + h * .52, .0013), ring(.0110, f0 + .0082, KEYTOP + h - .0014, .0016), ring(.0104, f0 + .0094, KEYTOP + h - .0005, .0016), ring(.0094, f0 + .0104, KEYTOP + h, .0014)])
    k_ = new('lk_black_keys', V, F_, ebony, sharp=32).modifiers.new('n', 'WEIGHTED_NORMAL'); k_.keep_sharp = True; k_.weight = 100      # the flat sides stay flat up to their rounded edges
    # wheels: rubber, a thumb's hollow in the middle, standing out of their wells
    for px in (114, 200):
        slab('lk_well', .0156, .0605, .0004, black, at_(px, 461), .0020, .0002); R = .0310; n = 60; L = []
        for k in range(n + 1):
            a = math.radians(-78 + 156 * k / n); dip = .0042 * math.exp(-(a / .16) ** 2) - .0011 * math.exp(-((abs(a) - .30) / .10) ** 2); q = R - dip; L.append([(sx * .0061 if abs(t) < 1 else 0, q_ * math.sin(a), q_ * math.cos(a) - .0205) for sx, t, q_ in ((-1, 0, R - .012), (-1, 0, q - .0010), (-.88, 0, q), (.88, 0, q), (1, 0, q - .0010), (1, 0, R - .012))])
        o = skin('lk_wheel', L, rubber(), None, (True, True), 40, closed=True); o.matrix_world = at_(px, 461); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
        ribs = []
        for a in np.radians(np.linspace(-52, 52, 17)):
            if abs(a) > .26: ribs.append(((.0098, .0006, .0008), (0, (R + .0001) * math.sin(a), (R + .0001) * math.cos(a) - .0205)))
        boxes('lk_wheel_ribs', ribs, rubber(), 0).matrix_world = at_(px, 461)
    T = lambda b, px, py, c=.00165, al='CENTER', f='text', **k: words('lk_print', b, c, ink, at_(px, py) @ Matrix.Translation((0, -c / 2, .00012)), f, al, res=2, **k)
    T('Pitch', 114, 552, .0019); T('Modulation', 201, 552, .0019)
    # display: a two-line blue character screen behind a clear window
    slab('lk_lcd_window', 112 * U, 48 * U, .0005, plain('lk_window', (.004, .004, .005), .08), at_(153, 64), .0010, .0002); slab('lk_lcd', 94 * U, 31 * U, .00062, lit('lk_lcd', (.035, .085, .95), .75), at_(153, 65), .0002, .00005)
    for b, py in (('Pad Mode', 58.5), ('Session', 71)): words('lk_lcd_text', b, .0030, lit('lk_lcd_text', (.72, .84, 1.), 1.5), at_(111, py) @ Matrix.Translation((0, -.0015, .00068)), 'condensed', 'LEFT', res=2, track=1.22)
    # soft keys: black rubber with a clear frame that is lit from below
    skirt = lit('lk_frame', (.58, .74, 1.), .55); rub = moulded('lk_soft', (.013, .013, .014), .55, .2, .10); red = lit('lk_rec', (1., .06, .06), 1.3); white = lit('lk_white_mark', (.80, .88, 1.), .75)
    def key(px, py, w=52, h=26, t='', c=.0017, mk=None):
        slab('lk_key_gap', (w + 3) * U, (h + 3) * U, .0002, black, at_(px, py), .0010, .0001); slab('lk_key_frame', w * U, h * U, .0009, skirt, at_(px, py), .0009, .0003); slab('lk_key', (w - 3.2) * U, (h - 3.2) * U, .0016, rub, at_(px, py), .0006, .0005, 3); up = at_(px, py, TOP + .00168)
        L = t.split('\n') if t else []
        for i, b in enumerate(L): words('lk_key_text', b, c, white, up @ Matrix.Translation((0, -c / 2 + ((len(L) - 1) / 2 - i) * c * 1.75, 0)), 'text', res=2)
        if mk: skin('lk_key_mark', [[(a, b, 0) for a, b in mk]], red if h < 30 and mk is REC else white, None, (False, True)).matrix_world = up
    tri = lambda a, s=.0019: [(s * math.cos(math.radians(a + q)), s * math.sin(math.radians(a + q))) for q in (0, 120, 240)]; REC = [(.0017 * math.cos(q), .0017 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 24, endpoint=False)]; sq = [(-.0015, -.0015), (.0015, -.0015), (.0015, .0015), (-.0015, .0015)]; bar = [(-.0040, -.0003), (.0040, -.0003), (.0040, .0003), (-.0040, .0003)]
    for px, py, t in ((121, 136, 'Shift'), (183, 136, 'Settings'), (122, 228, '...'), (184, 228, 'Fixed Chord'), (123, 288, 'Arp'), (184, 288, 'Scale'), (123, 324, '–'), (185, 324, '+'), (855, 48, 'Device Select'), (855, 81, 'Device Lock'), (1459, 228, 'Arm/Select'), (1553, 191, 'Capture MIDI'), (1615, 191, 'Quantise'), (1677, 191, 'Click'), (1739, 191, 'Undo')): key(px, py, t=t, c=.0024 if len(t) == 1 else .00160 if len(t) < 9 else .00140)
    key(122, 191, mk=tri(180)); key(184, 191, mk=tri(0)); key(1553, 228, mk=tri(0)); key(1615, 228, mk=sq); key(1677, 228, mk=REC); key(1739, 228, mk=None); [slab('lk_loop', *q, .0002, white, at_(1739, 228, TOP + .0016) @ Matrix.Translation(p), .0001, .00005) for q, p in (((.0046, .0003), (0, .0012, 0)), ((.0046, .0003), (0, -.0012, 0)), ((.0003, .0026), (-.0022, 0, 0)), ((.0003, .0026), (.0022, 0, 0)))]
    for py, a in ((152, 90), (213, -90)): key(299, py, 52, 52, mk=tri(a, .0021))
    key(855, 152, 52, 52, '>', .0032); key(855, 213, 52, 52, 'Stop\nSolo\nMute', .0019)
    for i in range(8): key(958 + 62.4 * i, 228, mk=bar)
    for px, t in ((152, 'Track'), (155, None)): 
        if t: T(t, px, 171)
    T('Octave', 155, 346); T('Latch', 123, 267, .0014); T('Scale/Root', 185, 267, .0014); rule = lambda a, b, py: slab('lk_rule', (b - a) * U, .00025, .00014, ink, at_((a + b) / 2, py), .0001, .00004)
    [rule(*q) for q in ((97, 138, 171), (167, 210, 171), (97, 136, 346), (173, 213, 346), (361, 548, 106), (609, 794, 106), (361, 548, 258), (609, 794, 258), (958, 1145, 258), (1208, 1396, 258))]
    # pads: clear rubber, lit; the light is strongest in the middle
    def pad(name, c, k):
        def make():
            q = Look(name, (.30, .30, .30), .42, spec=.4); s = q.n('SeparateXYZ', {0: q.co()}); r2 = q.math('SQRT', q.math('ADD', q.math('POWER', q.math('ABSOLUTE', s.outputs[0]), 2.), q.math('POWER', q.math('ABSOLUTE', s.outputs[1]), 2.))); q.set('Base Color', (*(.16 + .30 * v for v in c), 1)); q.set('Emission Color', (*c, 1)); q.set('Emission Strength', q.ramp(r2, .0010, .0135, k, k * .30)); return q.grain(1800., .12).m
        return once(name, make)
    A_, T_, B_, I_, O_ = (1., .30, .045), (.05, .62, .50), (.10, .26, .95), (.80, .78, .72), (.10, .10, .10); G = ((A_, A_, T_, T_, B_, O_, I_, O_), (A_, O_, T_, T_, B_, B_, I_, O_)); hot = {(0, 1), (1, 3)}
    for r_, py in enumerate((152, 213)):
        for i in range(8): c = G[r_][i]; px = 361 + 61.8 * i; slab('lk_pad_gap', 58 * U, 58 * U, .0002, black, at_(px, py), .0014, .0001); slab('lk_pad', 54.5 * U, 54.5 * U, .0022, pad(f'lk_pad_{"%d%d%d" % tuple(int(v * 9) for v in c)}{"h" if (r_, i) in hot else ""}', c, .12 if c is O_ else 1.5 if (r_, i) in hot else .55), at_(px, py), .0012, .0008, 4)
    T('Pot Mode', 578, 105); T('Pad Mode', 578, 257); [T(t, px, 115, .0014) for t, px in (('Device', 361), ('Volume', 423), ('Pan', 485), ('Sends', 547), ('Custom', 700))]; [T(t, px, 249, .0014) for t, px in (('Session', 361), ('Drum', 423), ('Scale Chord', 485), ('User Chord', 547), ('Custom', 700))]
    [T(t, px, 34, .0014) for t, px in (('Arp', 329), ('Tempo', 360), ('Swing', 422), ('Gate', 484), ('Mutate', 546), ('Deviate', 608))]; [T(t, px, 249, .0014) for t, px in (('Device', 958), ('Volume', 1020), ('Send A', 1083), ('Send B', 1145), ('Custom', 1302))]; T('Fader Mode', 1177, 257); T('Master', 1459, 187)
    # dials with a flat pointer, sliders in long slots with a scale
    grip = moulded('lk_dial', (.014, .014, .0145), .50, .12, .12)
    for i, a in enumerate((-8, 6, -20, 2, 34, -46, 12, -2)):
        P = at_(358 + 62 * i, 65); turned('lk_dial_foot', [(.0078, .0001), (.0074, .0006), (.0062, .0006)], black, P, 40); ribbed('lk_dial', .0061, .0150, grip, P @ Matrix.Rotation(math.radians(a), 4, 'Z'), 18, .00035, line=(ink, .0008, .0008), taper=.90, dome=.0001)
        for k in np.radians((-135, 135, -112, 112, -90, 90)): slab('lk_tick', .0003, .0011, .00014, ink, P @ Matrix.Rotation(k, 4, 'Z') @ Matrix.Translation((0, .0091, 0)), .0001, .00004, 1, 2)
    for i, py in enumerate((141, 90, 102, 81, 152, 103, 117, 75, 93)):
        px = 958 + 62.6 * i; slab('lk_slot', .0021, 142 * U, .00018, black, at_(px, 110), .0009, .00005); up = at_(px, py)
        slab('lk_slider_stem', .0014, .0040, .0050, black, up, .0004, .0002); L = [[(sx * w / 2, b * d / 2, z) for sx, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for w, d, z in ((.0142, .0074, .0042), (.0142, .0074, .0060), (.0136, .0064, .0084), (.0132, .0024, .0074))]
        o = skin('lk_slider', L, grip, None, (True, True), 20); o.matrix_world = up; k = o.modifiers.new('b', 'BEVEL'); k.width = .0005; k.segments = 2; k.limit_method = 'ANGLE'; k.angle_limit = math.radians(25); slab('lk_slider_line', .0128, .0007, .0003, ink, up @ Matrix.Translation((0, 0, .00735)), .0001, .0001)
        for t in range(9): [slab('lk_tick', .0032 if t in (0, 4, 8) else .0020, .00022, .00014, ink, at_(px + s * (12 if t in (0, 4, 8) else 11), 53 + t * 14.2), .0001, .00004, 1, 2) for s in (-1, 1)]
    # what Shift does with the keys: small print along the keyboard's back edge
    for px in (274, 530, 699, 842): slab('lk_rule', .00025, .0085, .00014, ink, at_(px, 296), .0001, .00004)
    T('Arp', 262, 291, .0014); [T(t, px, 291, .0014, 'LEFT') for t, px in (('Type', 279), ('Rate', 534), ('Octave', 703), ('Rhythm', 846))]; [T(t, px, 303, .00125) for t, px in (('Up', 296), ('Down', 332), ('Up/Down', 368), ('Played', 404), ('Random', 440), ('Chord', 476), ('Mutate', 511), ('1/4', 546), ('1/8', 580), ('1/16', 615), ('1/32', 649), ('Triplet', 683), ('1', 718), ('2', 754), ('3', 790), ('4', 826), ('Random', 968), ('Deviate', 1003))]
    # name, and the maker's sign put together from a square and two bars
    T('LAUNCHKEY', 1978, 54, .0036, 'RIGHT', 'expanded', sx=.80); T('49', 1981, 50, .0018, 'LEFT', 'expanded'); N = at_(2020, 57); slab('lk_sign', 33 * U, 33 * U, .0002, plain('lk_sign', (.42, .42, .42), .45), N, .0018, .0001)
    for s in (-1, 1): skin('lk_sign_bar', [[(a * s, b * s, .00024) for a, b in ((-.0042, -.0004), (-.0006, -.0042), (.0014, -.0042), (.0014, -.0024), (-.0018, .0012), (-.0042, .0012))]], black, None, (False, True)).matrix_world = N
    return moved(before, M)

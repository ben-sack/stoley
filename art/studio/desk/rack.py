"""Three pieces every producer knows: Universal Audio 1176LN (2 units), Teletronix LA-2A (3 units), Apollo Twin X.
Rack pieces: origin under the middle of the front plate, plate at y 0, front to -Y. px: positions counted on the makers' own front views."""
from .parts import *
W = .4826
def screw(M, r=.0040, m=None): m = m or steel(); turned('rk_screw', [(r, 0), (r, r * .25), (r * .75, r * .55), (r * .30, r * .66), (0, r * .66)], m, M, 20); [slab('rk_slot', r * 1.15, r * .24, .00012, plain('rk_slot', (.004, .004, .004), .8), M @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, 0, r * .665)), .0001, .00003, 1, 2) for a in (.4, .4 + math.pi / 2)]
def sign(M, w, m):
    """The maker's sign, put together from lines: a diamond, U and A run together."""
    a, b = w / 2, w * .29; t = w * .022; e = [((-a, 0), (0, b)), ((0, b), (a, 0)), ((a, 0), (0, -b)), ((0, -b), (-a, 0)), ((-.16 * w, .10 * w), (-.16 * w, -.06 * w)), ((-.16 * w, -.06 * w), (-.10 * w, -.12 * w)), ((-.10 * w, -.12 * w), (-.03 * w, -.06 * w)), ((-.03 * w, -.06 * w), (.03 * w, .14 * w)), ((.03 * w, .14 * w), (.10 * w, -.12 * w)), ((-.02 * w, 0), (.24 * w, 0))]
    for (x0, y0), (x1, y1) in e: l = math.hypot(x1 - x0, y1 - y0); slab('rk_sign', l + t * .8, t, .00016, m, M @ Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, 0)) @ Matrix.Rotation(math.atan2(y1 - y0, x1 - x0), 4, 'Z'), .00005, .00003, 1, 2)

def vu(M, w, h, value, frame, inner, name, light=1.0, deep=.0110):
    """A moving-coil meter: a sloping frame, a lit paper scale sunk behind glass, a needle with its shadow. value 0 to 1."""
    fw, fh = frame; dark = plain('vu_ink', (.030, .022, .016), .7); red = plain('vu_red', (.62, .035, .025), .6); L = [[(x, y, z) for x, y in rrect(a, b, r, 3)] for a, b, z, r in ((fw, fh, 0, .0012), (fw, fh, .0046, .0012), (fw - .0008, fh - .0008, .0050, .0010), (w + .0020, h + .0020, .0032, .0008), (w, h, .0028, .0006), (w, h, .0028 - deep, .0006))]; skin('vu_frame', L, inner).matrix_world = M
    q = Look('vu_paper', (.72, .58, .40), .8); s = q.n('SeparateXYZ', {0: q.co()}); q.set('Emission Color', (1, .60, .25, 1)); q.set('Emission Strength', q.math('MULTIPLY', q.ramp(s.outputs[1], -h * .75, h * .55, .30, 1.), light)); z = .0028 - deep + .0002; face = skin('vu_face', [[(x, y, 0) for x, y in rrect(w, h, .0004, 2)]], q.m, None, (False, True)); face.matrix_world = M @ Matrix.Translation((0, 0, z))
    P = M @ Matrix.Translation((0, 0, z + .0001)); R = w * .60; cy = h * .10 - R; A = lambda v: math.radians(35 - 70 * v); at = lambda v, r: (r * math.sin(-A(v)), cy + r * math.cos(A(v))); V = {'-20': .02, '10': .16, '7': .28, '5': .39, '3': .52, '1': .66, '0': .735, '1+': .81, '2+': .90, '3+': .985}
    def strip(v0, v1, r, t, m): n = 24; vs = np.linspace(v0, v1, n); new('vu_line', [(*at(v, r + s * t / 2), .00005) for s in (-1, 1) for v in vs], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m, sharp=None).matrix_world = P
    strip(0, .735, R, w * .006, dark); strip(.735, 1., R + w * .012, w * .030, red)
    for k, v in V.items():
        c = red if '+' in k else dark; x, y = at(v, R + w * .022); slab('vu_tick', w * .006, w * .045, .00008, c, P @ Matrix.Translation((x, y, 0)) @ Matrix.Rotation(A(v), 4, 'Z'), .00005, .00002, 1, 2); x, y = at(v, R + w * .070); words('vu_print', '+' + k[0] if '+' in k else k.lstrip('-'), w * .042, c, P @ Matrix.Translation((x, y - w * .02, .0001)), 'text', res=2)
    for k in range(0, 101, 20): x, y = at(.03 + .705 * k / 100, R - w * .060); words('vu_print', str(k), w * .030, dark, P @ Matrix.Translation((x, y - w * .015, .0001)), 'text', res=2)
    for s in (-1, 1): words('vu_print', 'VU', w * .050, dark if s < 0 else red, P @ Matrix.Translation((s * w * .41, -h * .36, .0001)), 'text', res=2)
    if name: words('vu_print', name, w * .055, dark, P @ Matrix.Translation((0, -h * .30, .0001)), 'condensed', res=2)
    a = A(value); n = R * 1.08; slab('vu_needle', w * .0055, n, .00025, dark, P @ Matrix.Translation((0, cy, .0022)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, n / 2, 0)), .0001, .00004, 1, 2) if cy + n * math.cos(a) > -h / 2 else None
    g = Look('vu_glass', (.9, .9, .9), .04); g.set('Transmission Weight', 1.); g.set('IOR', 1.12); o = skin('vu_glass', [[(x, y, 0) for x, y in rrect(w + .0010, h + .0010, .0006, 2)]], g.m, None, (False, True)); o.matrix_world = M @ Matrix.Translation((0, 0, .0027)); o.visible_shadow = False

def la2a(M=Matrix(), power=.85):
    before = set(bpy.data.objects); H = .1324; k = W / 1800; Q = lambda x, y, d=0.: Matrix.Translation(((x - 900) * k, -.0032 - d, (501 - y) * k)) @ UP; grey = powder('la_paint', (.400, .408, .400), .42, .30); ink = plain('la_ink', (.018, .018, .02), .6); red = plain('la_red', (.52, .020, .045), .55); black = moulded('la_bakelite', (.010, .010, .0105), .22, .05, .10); T = lambda t, x, y, c=.0021, m=None, f='text', al='CENTER', **o: words('la_print', t, c, m or ink, Q(x, y) @ Matrix.Translation((0, -c / 2, .00012)), f, al, res=2, **o)
    ears = [slab('la_ear', 98 * k, H - .001, .0030, grey, Q(48 if s < 0 else 1752, 250, -.0072), .0010, .0005) for s in (-1, 1)]
    for e, s in zip(ears, (-1, 1)): cut(e, [box('t', (.0150, .02, .0068), ((-W / 2 if s < 0 else W / 2), 0, z), ink, .0030, 3, scale=None) for z in ((501 - 148) * k, (501 - 358) * k)])
    slab('la_plate', 1600 * k, 468 * k, .0030, grey, Q(900, 244, -.0030), .0008, .0005); box('la_case', (.425, .180, H - .010), (0, .100, H / 2), powder('la_case', (.30, .305, .30), .5, .3), .001, 1, scale=None)
    for i in range(21): turned('la_hinge', [(.0022, -.0104), (.0022, .0104), (.0017, .0106), (0, .0106)], steel(), Matrix.Translation(((137 + i * 76.3 - 900) * k, -.0020, .0030)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), 14)
    [screw(Q(*p), .0034) for p in ((171, 40), (1625, 43), (148, 454), (652, 457), (1154, 458), (1658, 458), (1075, 91))]
    T('TELETRONIX', 302, 112, .0092, red, 'condensed', sx=1.05); T('ENGINEERING CO.', 302, 146, .0026, red, 'text', track=1.35)
    def rail(p, w=.0011): 
        for (x0, y0), (x1, y1) in zip(p, p[1:]): dx, dy = (x1 - x0) * k, (y0 - y1) * k; l = math.hypot(dx, dy); slab('la_rule', l + w * .6, w, .00014, red, Q((x0 + x1) / 2, (y0 + y1) / 2) @ Matrix.Rotation(math.atan2(dy, dx), 4, 'Z'), .0001, .00003, 1, 2)
    rail([(186, 167), (412, 167), (456, 84), (625, 84)]); rail([(186, 160), (406, 160), (449, 91), (625, 91)], .0004); T('LEVELING AMPLIFIER', 537, 113, .0028); T('MODEL LA-2A', 537, 142, .0028); sign(Q(873, 62), 90 * k, ink); T('CLASSICS', 938, 80, .0026, None, 'text')
    for o in [o for o in bpy.data.objects if o not in before and o.name.split('.')[0] in ('la_plate', 'la_case')]: cut(o, [box('t', (320 * k, .060, 160 * k), ((901 - 900) * k, 0, (501 - 213) * k), ink, 0, scale=None)])
    vu(Q(901, 213), 296 * k, 140 * k, .735, (368 * k, 210 * k), powder('la_bezel', (.080, .100, .108), .45, .2), 'TELETRONIX', power)
    def pointer(x, y, a, s=1.):
        P = Q(x, y) @ Matrix.Rotation(math.radians(a), 4, 'Z'); n = 112; L = []
        for q, z, w in ((1, 0, 1), (1, .0030, 1), (.955, .0045, 1), (.90, .0130, 1), (.86, .0142, .8), (.78, .0146, 0)): L.append([((.0143 * s * q - .0013 * w * (.5 + .5 * math.cos(8 * t)) ** 3) * math.cos(t), (.0143 * s * q - .0013 * w * (.5 + .5 * math.cos(8 * t)) ** 3) * math.sin(t), z) for t in (2 * math.pi * i / n for i in range(n))])
        skin('la_knob', L, black, None, (False, True), 40).matrix_world = P
        g = [[(b * w, y0, z) for b, y0 in ((-1, .0130 * s), (1, .0130 * s), (1, -.0165 * s), (-1, -.0165 * s))][::-1] for w, z in ((.0046, .004), (.0042, .0190), (.0032, .0198))]; o = skin('la_grip', g, black, None, (False, True), 20); o.data.flip_normals(); o.matrix_world = P; b = o.modifiers.new('b', 'BEVEL'); b.width = .0011; b.segments = 3; slab('la_line', .0010, .0145 * s, .0002, plain('la_white', (.72, .71, .68), .5), P @ Matrix.Translation((0, .0060 * s, .0198)), .0002, .00005)
    for x, y, a, t in ((524, 288, 4, 'GAIN'), (1283, 288, -38, 'PEAK REDUCTION')):
        pointer(x, y, a); T(t, x, 431, .0028)
        for i in range(101):
            q = math.radians(140 - 2.8 * i); r = .0190; l = .0021 if i % 10 == 0 else .0014 if i % 5 == 0 else .0009; slab('la_tick', .00022, l, .00012, ink, Q(x, y) @ Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((0, .0163 + l / 2, 0)), .0001, .00003, 1, 2)
            if i % 10 == 0: words('la_print', str(i), .0033, ink, Q(x, y) @ Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((0, .0190, .00012)), 'text', res=2)
    pointer(1521, 180, 8, .95); T('GAIN REDUCTION', 1519, 74, .0026); T('OUTPUT +10', 1424, 100, .0025); T('OUTPUT +4', 1618, 100, .0025)
    for x, y, up, a, b in ((192, 339, -1, 'LIMIT', 'COMPRESS'), (1521, 339, 1, 'ON', 'POWER')):
        turned('la_nut', [(.0072, 0), (.0072, .0022), (.0064, .0028), (.0044, .0028), (.0042, .0056), (0, .0056)], steel(), Q(x, y), 6 if up < 0 else 6); turned('la_lever', [(.0018, 0), (.0021, .0060), (.0030, .0130), (.0028, .0150), (0, .0160)], steel(), Q(x, y, .0040) @ Matrix.Rotation(-up * math.radians(24), 4, 'X'), 20); T(a, x + 2, 284, .0026); T(b, x + 2, 391, .0026)
    turned('la_nut', [(.0070, 0), (.0070, .0030), (.0050, .0034), (.0048, .0050), (0, .0050)], steel(), Q(285, 339), 6); turned('la_hole', [(.0014, 0), (0, 0)], ink, Q(900, 376, .0001), 16); [turned('la_foot', [(0, 0), (.007, 0), (.007, .005)], rubber(), Matrix.Translation((x, y, -.0002)), 16) for x in (-.19, .19) for y in (.03, .17)]
    return moved(before, M)

def u1176(M=Matrix(), power=.85):
    before = set(bpy.data.objects); H = .0881; k = W / 2000; Q = lambda x, y, d=0.: Matrix.Translation(((x - 1000) * k, -.0032 - d, (413 - y) * k)) @ UP; face = once('ua_face', lambda: Look('ua_face', metal=.75).used((.026, .0245, .0245), .36, .05, .06).grain(1., .22, .00007, (12, 1500, 1500)).m); ink = plain('ua_ink', (.70, .69, .66), .5); black = moulded('ua_black', (.010, .010, .0105), .34, .08, .08); T = lambda t, x, y, c=.0030, f='condensed', al='CENTER', **o: words('ua_print', t, c, ink, Q(x, y) @ Matrix.Translation((0, -c / 2, .00012)), f, al, res=2, **{'track': 1.10, **o})
    p = slab('ua_plate', W, H - .0010, .0032, face, Q(1000, 234, -.0032), .0006, .0004); cut(p, [box('t', (.0100, .02, .0068), (sx * (W / 2 - .0088), 0, z), ink, .0033, 4, scale=None) for sx in (-1, 1) for z in (.0066, .0800)]); box('ua_case', (.425, .200, H - .006), (0, .102, H / 2), powder('ua_case', (.16, .18, .19), .45, .3), .001, 1, scale=None)
    [screw(Q(*q), .0044, dark_screw()) for q in ((136, 131), (138, 340), (1861, 131), (1859, 340))]; turned('ua_trim', [(.0024, .0002), (.0016, 0), (0, -.0002)], black, Q(486, 319, .0002), 16)
    spun = once('ua_spun', lambda: Look('ua_spun', (.62, .62, .61), .26, 1.).set('Anisotropic', .75).m); b_ = spun.node_tree.nodes['Principled BSDF']; b_.inputs['Tangent'].links or spun.node_tree.links.new(spun.node_tree.nodes.new('ShaderNodeTangent').outputs[0], b_.inputs['Tangent'])
    clear = once('ua_clear', lambda: (lambda q: q.set('Alpha', .30).m)(Look('ua_clear', (.020, .020, .020), .10, spec=.6)))
    for x, a, t in ((290, 14, 'INPUT'), (683, -4, 'OUTPUT')):
        C = Q(x, 238) @ Matrix.Rotation(math.radians(a), 4, 'Z'); turned('ua_skirt', [(.0212, .0010), (.0210, .0022), (.0120, .0036), (0, .0036)], clear, C, 72); ribbed('ua_knob', .0128, .0190, black, C @ Matrix.Translation((0, 0, .0030)), 30, .0006, top=spun, dome=.0002); slab('ua_line', .0006, .0080, .0001, ink, C @ Matrix.Translation((0, .0168, .0032)), .0001, .00003, 1, 2)
        for i in range(17): q = math.radians(150 - 300 * i / 16); turned('ua_dot', [(.0006, .00012), (0, .00014)], ink, Q(x, 238) @ Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((0, .0232, 0)), 10)
        for n, dx, dy in (('∞' if False else '60', -36, 102), ('48', -97, 54), ('36', -110, -20), ('30', -73, -81), ('24', -2, -106), ('18', 71, -81), ('12', 108, -20), ('6', 90, 54), ('0', 36, 102)): T(n, x + dx, 238 + dy, .0034, track=1.)
        T(t, x, 374, .0036)
    for y, a, t, ty in ((164, 0, 'ATTACK', 76), (326, 20, 'RELEASE', 391)):
        C = Q(996, y) @ Matrix.Rotation(math.radians(a), 4, 'Z'); ribbed('ua_small', .0086, .0130, black, C, 26, .0004, top=spun, dome=.0002); turned('ua_mark', [(.0008, .01345), (0, .01345)], black, C @ Matrix.Translation((0, .0045, 0)), 12); T(t, 998, ty, .0034)
        for i in range(7): q = math.radians(135 - 45 * i); turned('ua_dot', [(.0005, .00012), (0, .00014)], ink, Q(996, y) @ Matrix.Rotation(q, 4, 'Z') @ Matrix.Translation((0, .0122, 0)), 10)
        for n, dx, dy in (('1', -41, 40), ('3', -48, -45), ('5', 48, -45), ('7', 46, 40)): T(n, 996 + dx, y + dy, .0032, track=1.)
    T('OFF', 997, 223, .0030); T('RATIO', 1256, 88, .0034); T('METER', 1752, 88, .0034)
    for x, L_, side, lit_ in ((1257, ('20', '12', '8', '4'), -1, 3), (1757, ('GR', '+8', '+4', 'OFF'), 1, 0)):
        slab('ua_well', 38 * k, 254 * k, .0010, plain('ua_dark', (.004, .004, .004), .7), Q(x, 238), .0006, .0002)
        for i, n in enumerate(L_): on = i == lit_; slab('ua_push', 31 * k, 59 * k, .0052 if on else .0086, black, Q(x, 146 + 61.5 * i), .0006, .0006, 2); T(n, x + side * (54 if side < 0 else 48), 138 + 61.5 * i, .0033, track=1.)
    for o in [o for o in bpy.data.objects if o not in before and o.name.split('.')[0] in ('ua_plate', 'ua_case')]: cut(o, [box('t', (316 * k, .060, 140 * k), (505 * k, 0, (413 - 219) * k), ink, 0, scale=None)])
    vu(Q(1505, 219), 308 * k, 122 * k, .55, (330 * k, 178 * k), black, '', power, .0095); sign(Q(1505, 94), 98 * k, ink); T('CLASSICS', 1580, 113, .0028, 'text'); T('1176LN LIMITING AMPLIFIER', 1505, 352, .0036, track=1.35); T('UNIVERSAL AUDIO', 1505, 381, .0043, 'expanded', track=1.)
    [turned('ua_foot', [(0, 0), (.007, 0), (.007, .004)], rubber(), Matrix.Translation((x, y, -.0004)), 16) for x in (-.19, .19) for y in (.03, .19)]; return moved(before, M)

def apollo(M=Matrix(), level=17):
    """Desktop interface, 160 x 150 x 66 mm. Origin on the desk under the middle of its front edge."""
    before = set(bpy.data.objects); k = .16034 / 683; w, d = .16034, .1496; z0, z1 = .0420, .0610; tilt = math.atan((z1 - z0) / d); T0 = Matrix.Translation((0, 0, z0)) @ Matrix.Rotation(tilt, 4, 'X'); Q = lambda x, y: T0 @ Matrix.Translation(((x - 503.5) * k, (717 - y) * k, 0)); body = powder('ap_body', (.42, .425, .43), .40, .16, .55); ink = plain('at_ink', (.030, .031, .033), .55); black = plain('at_window', (.004, .004, .0045), .07)
    side = [(0, z0 - .0035), (.0006, z0)] + [(y, z0 + y * math.tan(tilt)) for y in np.linspace(.004, d - .012, 6)] + [(d - .012 + .012 * math.sin(a), z1 - .0125 - .0012 + .012 * math.cos(a) + .0008) for a in np.radians((15, 35, 55, 75, 90))] + [(d, .0040), (.0050, .0040), (.0050, z0 - .0035)]
    prism('at_body', side[::-1], -w / 2, w / 2, body, .0004, 1, M=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); F = lambda x, z: Matrix.Translation((x, .0040, z)) @ UP; slab('at_front', w - .006, .0330, .0010, plain('at_front', (.010, .010, .0105), .40), F(0, .0215), .0008, .0003)
    for s in (-1, 1): turned('at_jack', [(.0062, .0010), (.0062, .0026), (.0052, .0032), (.0036, .0030), (.0033, -.0010), (0, -.0010)], steel(), F(s * .0570, .0225), 32)
    words('at_print', 'UNIVERSAL AUDIO', .0042, plain('at_white', (.60, .60, .59), .5), F(.0065, .0204) @ Matrix.Translation((0, 0, .0011)), 'condensed', track=1.25, res=2); sign(F(-.0245, .0225) @ Matrix.Translation((0, 0, .0011)), .0125, plain('at_white', (.60, .60, .59), .5)); [turned('at_foot', [(0, 0), (.0075, 0), (.0080, .0042)], rubber(), Matrix.Translation((s * .060, y, 0)), 20) for s in (-1, 1) for y in (.018, d - .018)]
    # window round the knob: a ring open below, with a wing on each side
    n = 48; r1 = 158 * k; r0 = 118 * k; a0 = math.radians(228); arc = [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(math.radians(-48), a0, n)]; new('at_window', [(*p, .00022) for p in arc] + [(r0 / r1 * x, r0 / r1 * y, .00022) for x, y in arc], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], black, sharp=None).matrix_world = Q(504, 366)
    for s in (-1, 1): slab('at_wing', 132 * k, 166 * k, .00016, black, Q(504 + s * 184, 366), .0014, .00004)
    green, amber, off = lit('at_green', (.08, .95, .10), 1.5), lit('at_amber', (1., .33, .03), 1.3), plain('at_off', (.030, .032, .030), .3)
    for i in range(27): a = math.radians(222 - 264 * i / 26); slab('at_led', .0042, .0017, .00010, green if i < level else off, Q(504, 366) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((137 * k, 0, .00022)), .0003, .00003, 1, 2)
    C = Q(504, 366); turned('at_collar', [(.0236, .0002), (.0232, .0008), (.0226, .0006)], ink, C, 64); spun = once('ua_spun', lambda: Look('ua_spun', (.62, .62, .61), .26, 1.).set('Anisotropic', .75).m); turned('at_knob', [(.0225, .0006), (.0225, .0150), (.0221, .0160), (.0213, .0166), (0, .0166)], spun, C, 96); turned('at_shine', [(.0219, .01635), (.0212, .01672)], plain('at_bright', (.8, .8, .8), .12, 1.), C, 96)
    white = lit('at_white_lit', (.82, .84, .86), .8); P = lambda t, x, y, m, c=.0019: words('at_print', t, c, m, Q(x, y) @ Matrix.Translation((0, -c / 2, .00034)), 'text', res=2)
    for x, L_ in ((287, 'CH1'), (322, 'CH2')): P(L_, x, 322, white, .0018)
    P('MONITOR', 707, 322, white, .0018); P('HEADPHONE', 707, 408, off, .0018); P('MIC', 285, 407, off, .0018); P('LINE', 324, 407, amber, .0018)
    for x, u in ((287, 3), (322, 2), (690, 4), (725, 4)):
        for i, y in enumerate((389, 377, 365, 353, 341)): slab('at_bar', 20 * k, 7 * k, .00010, (amber if i == 3 else green) if i < u else off, Q(x, y) @ Matrix.Translation((0, 0, .00018)), .0002, .00003, 1, 2)
    slab('at_strip', 306 * k, 39 * k, .00020, black, Q(505, 542), .0014, .00004)
    for i, (a, b, on) in enumerate((('INPUT', 'TALK', 0), ('LOW CUT', 'DIM', None), ('+48V', 'ALT', None), ('PAD', 'FCN', None), ('Ø', 'MONO', None), ('LINK', 'MUTE', 0))): x = 374 + 51.7 * i; P(a, x, 534, green if on == 0 else off, .0015); P(b, x, 550, off, .0015)
    btn = moulded('at_button', (.52, .52, .52), .35, .08, .06)
    for x, y in [(299, 543), (707, 543)] + [(374 + 51.7 * i, 607) for i in range(6)]: slab('at_button_gap', 42 * k, 26 * k, .00012, ink, Q(x, y), 13 * k, .00003, 1, 8); slab('at_button', 38 * k, 22 * k, .0014, btn, Q(x, y), 11 * k, .0005, 3, 8)
    Pk = lambda t, x, y, c, f, al='CENTER': words('at_print', t, c, ink, Q(x, y) @ Matrix.Translation((0, -c / 2, .00012)), f, al, res=3); Pk('PREAMP', 299, 516, .0019, 'text'); Pk('MONITOR', 707, 516, .0019, 'text'); Pk('apollo', 486, 176, .0040, 'expanded', 'RIGHT'); Pk('twin  |', 495, 176, .0040, 'text', 'LEFT'); Pk('x', 586, 176, .0040, 'expanded'); turned('at_mic', [(.0009, .0001), (0, .0001)], ink, Q(504, 489), 12)
    # what goes in at the back
    R = Matrix.Translation((0, d, 0)) @ Matrix.Rotation(math.pi, 4, 'Z') @ UP
    for x, z in ((-.002, .038), (-.002, .021), (.052, .040)): turned('at_plug', [(.0050, 0), (.0056, .001), (.0056, .018), (.0030, .026), (0, .026)], steel() if x < .02 else plain('ap_lead', (.050, .050, .052), .55), R @ Matrix.Translation((x, z, 0)), 20)
    return moved(before, M)

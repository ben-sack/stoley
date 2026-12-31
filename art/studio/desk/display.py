"""Apple Pro Display XDR on its stand (718 x 412 x 27 mm, 533 mm high at its lowest), Magic Keyboard (278.9 x 114.9 mm) and Magic Mouse. The picture is screen.webp, our own drawing."""
from .parts import *

def alu(): return once('ap_alu', lambda: Look('ap_alu', metal=1.).used((.58, .585, .59), .36, .05, .06).grain(3200., .05, .00005).m)

def display(M=Matrix(), power=1.7):
    """Origin on the shelf, middle of the glass plane above y 0. Bottom of the frame at 121 mm."""
    before = set(bpy.data.objects); w, h, d = .718, .412, .027; cz = .533 - h / 2; A = alu(); F = lambda y: Matrix.Translation((0, y, cz)) @ UP; aw, ah = .6985, .3929
    L = [[(x, y, z + cz) for x, z in rrect(w - 2 * q, h - 2 * q, r, 8)] for q, y, r in ((.0012, d, .010), (0, d - .0012, .0112), (0, .0008, .0112), (.0003, .0002, .0109), (.0010, 0, .0102), (.0014, .0003, .0098))]; o = skin('dp_frame', L[::-1], A, cap=(False, True)); o.data.flip_normals()
    glass = once('dp_glass', lambda: (lambda q: q.set('Roughness', q.math('ADD', .05, q.math('MULTIPLY', q.ramp(q.noise(7., 5.), .54, .70), .10))).m)(Look('dp_glass', (.004, .004, .0045), .05, spec=.5)))
    skin('dp_front', [[(x, .0003, z + cz) for x, z in rrect(w - .0028, h - .0028, .0098, 8)]], glass, None, (False, True))
    q = Look('dp_picture', (.004, .004, .0045), .06, spec=.5); im = img(os.path.join(HERE_DESK, 'screen.webp')); t = q.n('TexImage', image=im, interpolation='Cubic'); q.set('Emission Color', t.outputs[0]).set('Emission Strength', power).set('Roughness', q.math('ADD', .05, q.math('MULTIPLY', q.ramp(q.noise(7., 5.), .54, .70), .10)))
    p_ = link(bpy.data.objects.new('display_picture', quad('display_picture', aw / 2, ah / 2, q.m))); p_.matrix_world = Matrix.Translation((0, .00015, cz))
    # stand: a thick upright arm with two round joints, on a plate
    slab('dp_foot', .245, .200, .0110, A, Matrix.Translation((0, .055, .0008)), .0120, .0010, 3, 8); slab('dp_foot_pad', .236, .191, .0010, rubber(), Matrix.Translation((0, .055, 0)), .010, .0002)
    arm = [(.098, .0118), (.122, .0118), (.122, .330), (.110, .342), (.098, .330)]; prism('dp_arm', [(a, b) for a, b in arm], -.030, .030, A, .0015, 2, M=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    box('dp_joint', (.060, .080, .024), (0, .066, .327), A, .008, 4, scale=None); turned('dp_puck', [(.0550, 0), (.0550, .0060), (.0540, .0070), (0, .0070)], A, Matrix.Translation((0, d, cz)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'), 64)
    tube('dp_lead', [(.012, .124, .100), (.013, .150, .040), (.020, .190, .006), (.030, .235, .0045)], .0024, plain('ap_lead', (.050, .050, .052), .55), None, 10)
    return moved(before, M)

ROWS = ([('esc', 1.)] + [(f'F{i}', 1.) for i in range(1, 13)] + [('', 1.5)], [(c, 1.) for c in '`1234567890-='] + [('delete', 1.5)], [('tab', 1.5)] + [(c, 1.) for c in 'QWERTYUIOP[]\\'],
        [('caps lock', 1.75)] + [(c, 1.) for c in "ASDFGHJKL;'"] + [('return', 1.75)], [('shift', 2.25)] + [(c, 1.) for c in 'ZXCVBNM,./'] + [('shift', 2.25)], [('fn', 1.), ('control', 1.), ('option', 1.), ('command', 1.25), (' ', 5.), ('command', 1.25), ('option', 1.)])
def keyboard(M=Matrix()):
    """Origin: middle of the keyboard on the desk."""
    before = set(bpy.data.objects); W, D = .2789, .1149; tilt = math.atan((.0109 - .0041) / D); A = alu(); T = Matrix.Translation((0, -D / 2, .0036)) @ Matrix.Rotation(tilt, 4, 'X'); blk = moulded('ap_key', (.0135, .0135, .014), .48, .10, .14); ink = plain('ap_ink', (.55, .55, .55), .55)
    prism('ak_body', [(x, y + D / 2) for x, y in rrect(W, D, .0085, 8)], 0, .0022, A, .0006, 2, M=T); slab('ak_foot', .24, .010, .0070, A, Matrix.Translation((0, D / 2 - .008, 0)), .0045, .0004)
    u = .01905; y = D - .0045 - .0080; Y = [y - .0181 * i - (.0002 if i else 0) for i in range(6)]
    def cap(t, cx, cy, w, h):
        slab('ak_key', w, h, .0014, blk, T @ Matrix.Translation((cx, cy, .0022)), .0016, .0003, 2, 4).modifiers.new('n', 'WEIGHTED_NORMAL').keep_sharp = True
        if t.strip(): small = len(t) > 1; words('ak_print', t, .0014 if small else .0027, ink, T @ Matrix.Translation((cx, cy - (.0050 if small else .00135), .00372)), 'text', res=2)
    for t, cy in zip(ROWS, Y):
        x = -14.5 * u / 2
        for b, n in t: cap(b, x + n * u / 2, cy, n * u - .0026, .0158); x += n * u
    x = 14.5 * u / 2; cy = Y[5]
    for k, (dx, dy, a) in enumerate(((-2.5, -.0041, 180), (-1.5, .0041, 90), (-1.5, -.0041, -90), (-.5, -.0041, 0))):
        cap('', x + dx * u, cy + dy, u - .0026, .0076); skin('ak_print', [[(.0011 * math.cos(math.radians(a + q)), .0011 * math.sin(math.radians(a + q)), 0) for q in (0, 120, 240)]], ink, None, (False, True)).matrix_world = T @ Matrix.Translation((x + dx * u, cy + dy, .00372))
    return moved(before, M)

def mouse(M=Matrix()):
    """113.5 x 57.1 x 21.6 mm: a shallow arch on a metal foot."""
    before = set(bpy.data.objects); n = 72; L = []; W, D, H = .0571, .1135, .0216; P = lambda s: [(math.copysign(abs(math.cos(t)) ** .62, math.cos(t)) * W / 2 * s, math.copysign(abs(math.sin(t)) ** .74, math.sin(t)) * D / 2 * s) for t in (2 * math.pi * i / n for i in range(n))]
    arch = lambda y: H * (1 - .72 * abs(2 * y / D) ** 2.1); top = Look('am_top', (.012, .012, .0125), .16, spec=.5, two_sided=True).used((.012, .012, .0125), .13, .14, .22).m
    skin('mouse_base', [[(x, y, z) for x, y in P(s)] for s, z in ((.80, .0006), (.90, .0014), (.965, .0040))], alu(), None, (True, False), 60).data.flip_normals()
    for s in list(np.linspace(1, .04, 26)): L.append([(x, y, .0040 + max(0, arch(y) - .0040) * (1 - s ** 5.0) ** .55) for x, y in P(.975 * s)])
    o = skin('mouse_top', L, top, None, (False, True), None); return moved(before, M)

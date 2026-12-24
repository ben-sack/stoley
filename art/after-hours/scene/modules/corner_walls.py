"""What somebody collected along the two bare walls of the listening room, behind the arrival camera.

Front wall, on the side of the door away from the coats: umbrellas, a faded ikat hanging over a low bench, a guitar case, a leaning shelf of records and
hi-fi leftovers, and a tall paper lamp in the corner. Past the coats, a rubber plant in a basket. On the wall with the framed logo: a stack of
speaker boxes, an electric piano with a small lamp, and a noticeboard. Towards the logo the plaster stays empty.

Nothing stands where the arrival camera or somebody who has not turned round can see it: see NORTH. Solids for the walking map: SOLIDS.
Two materials, so two draw calls: cw_props (painted sheet, make_cornerwalls_textures.py) and the room's shared walnut. The two lamps are baked only,
and light `corner` and `entrance`; near() keeps their direct light out of the arrival view."""
from ..kit import *
from ..materials import *
from ..corner_kit import *

GROUP = 'cornerwalls'
PREVIEW = dict(angle=(150, 14))
FRONT, LOGO = -4.0, -2.40                               # the faces of the two walls
NORTH = -1.32                                           # nothing on the logo wall reaches further than this towards the logo
SOLIDS = {                                              # x0, y0, x1, y1, height, for AWAITED in plan.py
    'umbrellas': (1.20, -4.0, 1.44, -3.72, .92), 'bench': (1.50, -4.0, 2.46, -3.58, .62), 'guitar_case': (2.46, -4.0, 2.94, -3.56, 1.12), 'leaning_shelf': (2.96, -4.0, 3.92, -3.46, 2.12),
    'paper_lamp': (4.02, -3.25, 4.36, -2.91, 1.52), 'corner_plant': (-2.40, -4.0, -1.72, -3.36, 1.62), 'speaker_boxes': (-2.40, -3.30, -1.90, -2.66, 1.42), 'piano': (-2.40, -2.52, -1.78, -1.34, .98), 'piano_stool': (-1.94, -2.12, -1.56, -1.76, .50)}
LAMP, LAMP_W = (4.190, -3.080), 56
DOME, DOME_W = (-2.155, -2.335), 13
WARM_PAPER, WARM_DOME = (1, .66, .38), (1, .56, .26)

front = lambda x, z=0, out=0, turn=0: at(x, FRONT + out, z, math.pi + turn)            # facing +Y; local x runs to the right for somebody who looks at the wall
logo = lambda y, z=0, out=0, turn=0: at(LOGO + out, y, z, math.pi / 2 + turn)          # facing +X

def props(): return mat('cw_props', col=A + 'props.png', rough=.62, emit=(1, 1, 1), emit_tex=A + 'glow.png', emit_strength=2.6)

# ------------------------------------------------------------------ records
def upright(g, M, x, end, h=.313, d=.313, thick=(.0042, .0055, .0075, .011), jut=.012):
    """Records from x to end, spines to the room. M is the board's front edge."""
    i = 0; last = None
    while x < end:
        w = rng.choice(thick); c = rng.randrange(64); hh = h * rng.uniform(.985, 1); y = rng.uniform(0, jut); T = M @ at(x + w / 2, y + d / 2); u0, u1 = (c + .12) / 64, (c + .88) / 64; e = w * .5
        P = lambda *p: T @ Vector(p); R = T.to_3x3()
        g.face([P(-e, -d / 2, 0), P(e, -d / 2, 0), P(e, -d / 2, hh), P(-e, -d / 2, hh)], [cell('spines', u0, 0), cell('spines', u1, 0), cell('spines', u1, 1), cell('spines', u0, 1)], lambda c, n=R @ Vector((0, -1, 0)): n)
        g.face([P(-e, -d / 2, hh), P(e, -d / 2, hh), P(e, d / 2, hh), P(-e, d / 2, hh)], [cell(rng.choice(('carton', 'paper', 'bark', 'leather')))] * 4, lambda c: (0, 0, 1))
        if i == 0: g.face([P(-e, -d / 2, 0), P(-e, d / 2, 0), P(-e, d / 2, hh), P(-e, -d / 2, hh)], [cell('teal')] * 4, lambda c, n=R @ Vector((-1, 0, 0)): n)
        else:                                                                                      # where one stands out past its neighbour, its side shows: without it one looks right through the row
            y0, h0, c0 = last; S = lambda a, b, lo, hi, k, col: g.face([M @ Vector(q) for q in ((x, a, lo), (x, b, lo), (x, b, hi), (x, a, hi))], [cell('spines', (col + .5) / 64, .5)] * 4, lambda c, n=R @ Vector((k, 0, 0)): n)
            S(min(y0, y), max(y0, y) + .001, 0, h0 if y0 < y else hh, 1 if y0 < y else -1, c0 if y0 < y else c); S(max(y0, y), min(y0, y) + d, min(h0, hh) - .001, max(h0, hh), 1 if h0 > hh else -1, c0 if h0 > hh else c)
        last = (y, hh, c); x += w; i += 1
    g.face([T @ Vector(p) for p in ((e, -d / 2, 0), (e, d / 2, 0), (e, d / 2, hh), (e, -d / 2, hh))], [cell('bark')] * 4, lambda c, n=R @ Vector((1, 0, 0)): n); return x
def pile(g, M, n, top, size=.313, spread=.10, z=0):
    """Records lying flat."""
    for i in range(n):
        w = rng.choice((.0045, .006, .009)); c = rng.randrange(64); T = M @ at(rng.uniform(-.010, .010), rng.uniform(-.010, .010), z, rng.uniform(-spread, spread)); e = size / 2; R = T.to_3x3(); u0, u1 = (c + .15) / 64, (c + .85) / 64
        for a, b, q in (((-e, -e), (e, -e), (0, -1, 0)), ((e, -e), (e, e), (1, 0, 0)), ((-e, -e), (-e, e), (-1, 0, 0))): g.face([T @ Vector(p) for p in ((*a, 0), (*b, 0), (*b, w * .92), (*a, w * .92))], [cell('spines', u0, .1), cell('spines', u0, .9), cell('spines', u1, .9), cell('spines', u1, .1)], lambda c, n=R @ Vector(q): n)
        z += w
        g.face([T @ Vector(p) for p in ((-e, -e, w * .92), (e, -e, w * .92), (e, e, w * .92), (-e, e, w * .92))], [cell(top if i == n - 1 else 'paper', *q) for q in ((0, 0), (1, 0), (1, 1), (0, 1))], lambda c: (0, 0, 1))
    return z
def sleeve(g, M, tex, size=.313): g.block(M, (size, .004, size), 'paper', front=tex)
def knob(g, M, r, d, tex='chrome', n=12): g.turn(M @ at(rx=math.pi / 2), [(r, 0), (r * .92, d), (0, d)], tex, n)

# ------------------------------------------------------------------ front wall
def umbrellas(g):
    M = at(1.315, FRONT + .150); g.turn(M, [(.088, 0), (.100, .02), (.108, .46), (.112, .48), (.104, .48), (.098, .10), (0, .10)], 'brass', 18)
    for (x, y, lx, ly), h, tex, crook in (((-.03, .02, -.07, -.05), .84, 'black', 'bark'), ((.035, -.02, .055, -.07), .78, 'red', None), ((.01, .04, .02, .02), .90, None, None)):
        foot = Vector((x * .6, y * .6, .10)); up = (Vector((x + lx, y + ly, h)) - foot).normalized(); P = lambda t: M @ (foot + up * t)
        if tex: g.rod([P(.02), P(.12), P(.42), P(.60), P(.625)], [.012, .024, .034, .017, .010], tex, 8); g.rod([P(.60), P(.70)], .007, 'steel', 6)
        else: g.rod([P(0), P(h)], .011, None, 6)
        if crook: s = M.to_3x3() @ up.cross(Vector((0, 1, 0))).normalized(); q = P(.70); g.rod(curve([q, q + up * .05 + s * .004, q + up * .083 + s * .032, q + up * .07 + s * .066, q + up * .035 + s * .072], 3), .0095, crook, 6)
        elif tex: g.rod([P(.69), P(.76)], [.012, .010], 'leather', 8)

TX = (2.150, 2.285, 1.27, 1.655)                          # the hanging: middle, top, width, height
def hanging(g):
    x, top, w, h = TX; g.rod([(x - w / 2 - .09, FRONT + .034, top + .012), (x + w / 2 + .09, FRONT + .034, top + .012)], .013, None, 8)
    for s in (-1, 1): g.turn(at(x + s * (w / 2 + .09), FRONT + .034, top + .012, 0, 0, s * math.pi / 2), [(.013, 0), (.022, .012), (.018, .032), (0, .038)], None or 'leather', 8)
    peg = Vector((x + .02, FRONT + .020, top + .215)); [g.rod([(x + s * (w / 2 + .055), FRONT + .040, top + .02), peg], .0022, 'bark', 4, False) for s in (-1, 1)]; g.rod([(peg.x, FRONT, peg.z - .004), (peg.x, FRONT + .035, peg.z + .004)], .005, 'steel', 6)
    def pos(u, v):
        d = 1 - v; a = (1 - u - .5) * w; sag = .012 * abs(math.sin(u * math.pi * 7)) * math.exp(-d * 9)               # hangs a little between its loops
        fold = (.010 * math.sin(u * 19 + .6) + .006 * math.sin(u * 41 + d * 1.5)) * (.25 + .75 * d) + .010 * d * d; lift = .030 * max(0, d - .80) / .20 * max(0, u - .72) / .28          # one lower corner has begun to roll up
        return x + a * (1 - .012 * d) + .010 * d * math.sin(d * 3), FRONT + .036 + fold + lift, top - sag - h * d + lift * .5
    g.sheet(pos, 'textile', 22, 16, (0, 1, 0))
    for i in range(8): u = (i + .5) / 8; q = Vector(pos(u, 1)); g.block(at(q.x, FRONT + .034, top - .022, 0), (.030, .034, .052), 'red', skip='b')

def bench(g):
    """A low walnut bench with what never found a place: a record player without its lid, sleeves, cartons."""
    x, w, d, h = 1.980, .94, .36, .405; M = front(x, 0, .20); g.block(M @ at(0, 0, h - .034), (w, d, .034), None, bevel=.004)
    for a in (-1, 1): g.block(M @ at(a * (w / 2 - .06), 0, 0), (.036, d - .05, h - .034), None, skip='tb')
    g.block(M @ at(0, .0, .110), (w - .15, d - .08, .020), None); T = M @ at(.215, .005, h, -.05)
    g.block(T, (.43, .335, .085), None, bevel=.005, skip='b'); g.block(T @ at(0, 0, .085), (.405, .312, .004), 'steel', skip='b'); g.turn(T @ at(-.045, 0, .089), [(.142, 0), (.146, .006), (.146, .020), (.140, .024), (0, .024)], 'chrome', 26, cap='disc')
    g.turn(T @ at(.158, .100, .089), [(.028, 0), (.026, .020), (.012, .024), (.012, .046), (0, .046)], 'steel', 12); g.rod([(.158, .100, .131), (.160, -.02, .130), (.135, -.085, .122)], .0045, 'chrome', 6, True, T); g.block(T @ at(.128, -.098, .112, -.35), (.018, .030, .010), 'black'); knob(g, T @ at(.17, -.1675, .042), .013, .012); knob(g, T @ at(.13, -.1675, .042), .009, .012)
    P = M @ at(-.275, .01, h, .10); z = pile(g, P, 13, 'sleeve_1'); g.turn(P @ at(.06, .02, z), [(.030, 0), (.046, .010), (.070, .042), (.072, .045), (.067, .045), (.042, .014), (0, .010)], 'brass', 16)
    g.block(M @ at(-.225, .0, .130, .05), (.35, .25, .19), 'carton', bevel=0); upright(g, M @ at(.045, -.135, .130), 0, .165, .178, .178); pile(g, M @ at(.300, .02, .130, .2), 8, 'sleeve_0', .18)
    # an old lead, coiled on the floor in front of one foot
    g.rod([(x - .36 + (.075 + .004 * math.sin(i)) * math.cos(i * .62), FRONT + .46 + .068 * math.sin(i * .62), .007 + .0011 * i) for i in range(31)], .0045, 'black', 4)

def guitar_case(g):
    """Stands on its wide end and leans back on the wall. Outline in halves: height, half width."""
    H = 1.06; out = [(0, .115), (.018, .160), (.075, .196), (.165, .204), (.255, .180), (.330, .146), (.400, .140), (.470, .154), (.535, .150), (.590, .108), (.640, .070), (.760, .062), (.880, .066), (.980, .080), (1.035, .078), (H, .050)]
    M = front(2.700, .006, .335, .06) @ at(0, 0, 0, 0, -.235); t = .060; L = [(-w, z) for z, w in out] + [(w, z) for z, w in out[::-1]]; R = M.to_3x3(); n = len(L)
    P = lambda i, y, k=1: M @ Vector((L[i % n][0] * k, y, (L[i % n][1] - H / 2) * (1 - (1 - k) * .4) + H / 2)); uv = lambda i: cell('case', .5 + L[i % n][0] * 2.3, .02 + .96 * L[i % n][1] / H)
    for y0, k0, y1, k1 in ((-t, .93, -t + .012, 1), (-t + .012, 1, -.004, 1), (.004, 1, t - .012, 1), (t - .012, 1, t, .93)):
        for i in range(n): a, b = L[i], L[(i + 1) % n]; q = Vector((b[1] - a[1], 0, a[0] - b[0])) * -1; g.face([P(i, y0, k0), P(i + 1, y0, k0), P(i + 1, y1, k1), P(i, y1, k1)], [uv(i), uv(i + 1), uv(i + 1), uv(i)], lambda c, v=R @ (q.normalized() + Vector((0, (y0 + y1) * 4 * (k0 != k1), 0))): v)
    for i in range(n): a, b = L[i], L[(i + 1) % n]; q = Vector((b[1] - a[1], 0, a[0] - b[0])) * -1; g.face([P(i, -.004, 1.012), P(i + 1, -.004, 1.012), P(i + 1, .004, 1.012), P(i, .004, 1.012)], [cell('chrome', .3)] * 4, lambda c, v=R @ q: v)
    m = len(out)
    for i in range(m - 1): g.face([P(i, -t, .93), P(n - 1 - i, -t, .93), P(n - 2 - i, -t, .93), P(i + 1, -t, .93)], [uv(i), uv(n - 1 - i), uv(n - 2 - i), uv(i + 1)], lambda c: R @ Vector((0, -1, 0)))
    for z, w in ((.12, .204), (.42, .143), (.70, .066)): g.block(M @ at(w - .004, 0, z), (.012, .050, .034), 'brass', skip='l')
    a = [(.150, 0, .33), (.196, 0, .345), (.200, 0, .40), (.150, 0, .42)]; g.rod(curve(a, 3), .010, 'leather', 6, True, M)
    # what travelled with it: two luggage labels without a word
    for x, z, c, r in ((-.06, .20, 'ticket', .2), (.05, .48, 'red', -.3)): g.sheet(lambda u, v: (M @ at(x, -t - .0015, z, 0, 0, r)) @ Vector(((u - .5) * .10, 0, (v - .5) * .054)), c, 1, 1, R @ Vector((0, -1, 0)))

BOARDS = ((.300, .400), (.705, .360), (1.110, .315), (1.470, .265), (1.800, .215))              # height of each board's top, depth
SX, SW = 3.440, .90
def leaning_shelf(g):
    """Two rails lean on the wall, five boards get narrower on the way up. Filled by somebody who never throws anything away."""
    foot, z1 = .475, 2.10; edge = lambda z: foot - (foot - .085) * z / z1                                                # distance of the rails' front from the wall
    M = lambda i, x=0, back=0, r=0: front(SX, BOARDS[i][0], edge(BOARDS[i][0]) - back, r) @ at(x)                       # middle of a board's front edge
    for s in (-1, 1):
        for back in (0,): g.rod([(SX + s * SW / 2, FRONT + foot - .018, 0), (SX + s * SW / 2, FRONT + .085 - .018, z1)], .0185, None, 4)
    for i, (z, d) in enumerate(BOARDS):
        g.block(M(i) @ at(0, d / 2, -.022), (SW - .02, d, .022), None, bevel=.002)
        for s in (-1, 1): g.block(M(i) @ at(s * (SW / 2 - .012), d / 2, -.040), (.018, d, .046 + .02), None)
    L = -SW / 2 + .030
    # on the floor: two cartons and a box with cables
    F = front(SX, 0, .27); g.block(F @ at(-.225, .03, 0, .06), (.37, .33, .225), 'carton', bevel=0, skip='b'); g.block(F @ at(.205, .04, 0, -.05), (.40, .32, .20), 'basket', skip='bt'); g.block(F @ at(.205, .04, .175, -.05), (.39, .31, .01), 'black', skip='b')
    for k in range(3): g.rod([F @ at(.205, .04, 0) @ Vector(((.12 - .02 * k) * math.cos(t * .7 + k), (.09 - .01 * k) * math.sin(t * .7 + k), .205 + .018 * k + .02 * math.sin(t * 1.3 + k))) for t in range(10)], .005, ('black', 'cream', 'red')[k], 4)
    # records, with a gap where one is out
    x = upright(g, M(0), L, L + .47); upright(g, M(0), x + .012, L + .70); q = M(0) @ at(L + .735, .10, 0, 0, 0, .20); sleeve(g, q @ at(.0, .05), 'sleeve_0'); sleeve(g, q @ at(.012, .10), 'sleeve_1')
    x = upright(g, M(1), L, L + .30); T = M(1) @ at(.215, .10, .001, -.10, -.17); sleeve(g, T, 'cover_0'); sleeve(g, T @ at(.05, .03, 0, .06), 'sleeve_1'); pile(g, M(1) @ at(.215, .27, 0), 5, 'sleeve_0', .18)
    # hi-fi leftovers: a tuner with its dial still lit, an amplifier without its case, a loudspeaker cone
    T = M(2) @ at(-.205, .150, 0, .04); g.block(T @ at(0, 0, .012), (.43, .255, .145), None, front='tuner', bevel=0); [g.block(T @ at(s * .17, -.09, 0), (.03, .03, .012), 'black', skip='tb') for s in (-1, 1)]; pile(g, T @ at(.05, .02, .157, .15), 4, 'sleeve_1', .18)
    T = M(2) @ at(.245, .150, 0, -.06); g.block(T, (.31, .20, .055), 'steel'); [g.block(T @ at(x, .035, .055), (.075, .085, .085), 'black', bevel=.006, skip='b') for x in (-.105, .105)]
    for x in (-.110, -.055, 0, .055, .110): g.turn(T @ at(x, -.055, .055), [(.012, 0), (.012, .010), (.0165, .014), (.0165, .052), (.008, .066), (0, .068)], 'valve', 10)
    # headphones on the board's end, small things
    T = M(3) @ at(-.255, .13, 0, .12); g.block(T, (.27, .16, .175), None, front='grille_2', bevel=.006); g.rod([(-.09, .02, .175), (-.085, .02, .215), (.085, .02, .215), (.09, .02, .175)], .007, 'leather', 5, False, T)
    T = M(3) @ at(.045, .13); pile(g, T, 9, 'disc', .185, .2); g.turn(M(3) @ at(.215, .12), [(.036, 0), (.038, .09), (.033, .09), (.032, .02), (0, .02)], 'teal', 14)
    for k in range(5): a = k * 1.3; g.rod([(.215 + .008 * math.cos(a), .12 + .008 * math.sin(a), .03), (.215 + .030 * math.cos(a), .12 + .030 * math.sin(a), .155 + .012 * (k % 3))], .0032, ('red', 'black', 'ochre', 'cream', None)[k] or 'bark', 5, True, M(3))
    T = M(3) @ at(.345, .125, .067, .4, 0, 0); g.turn(T @ at(0, 0, 0, 0, math.pi / 2), [(0, -.028), (.060, -.028), (.066, -.022), (.066, .022), (.060, .028), (0, .028)], 'steel', 20, cap='grille_2')
    # top: a trailing plant, rolled posters, a small box
    T = M(4) @ at(-.27, .105); g.turn(T, [(.052, 0), (.068, .095), (.074, .097), (.074, .115), (.065, .115), (.063, .100), (0, .100)], 'terracotta', 16); trailing(g, T @ at(0, 0, .11))
    for k, (r, l, tex, y, z) in enumerate(((.026, .56, 'paper', .06, 0), (.030, .50, 'cream', .125, 0), (.022, .53, 'white', .09, .046))): Q = M(4) @ at(.13 + .01 * k, y, z + r, (.05, -.04, .02)[k], 0, math.pi / 2); g.turn(Q, [(0, -l / 2 + .02), (r * .8, -l / 2 + .02), (r * .8, -l / 2), (r, -l / 2), (r, l / 2), (r * .8, l / 2), (r * .8, l / 2 - .02), (0, l / 2 - .02)], tex, 12)

def trailing(g, M):
    out = M.to_3x3() @ Vector((0, -1, 0)); side = M.to_3x3() @ Vector((1, 0, 0)); o = M.translation
    for a, f, drop, l in ((-.9, .3, .62, 0), (-.35, 1, .42, 1), (.25, 1, .55, 2), (.75, .8, .26, 3), (-.1, -.2, -.10, 4), (.3, -.1, -.14, 5)):
        p = curve([o + Vector((0, 0, .0)), o + side * a * .05 + out * f * .04 + Vector((0, 0, .055)), o + side * a * .11 + out * f * .125 + Vector((0, 0, -.02 if drop > 0 else .10)), o + side * (a * .13 + .02) + out * f * .135 - Vector((0, 0, drop * .55)), o + side * (a * .15 - .02) + out * f * .12 - Vector((0, 0, drop))] if drop > 0 else [o, o + side * a * .10 + Vector((0, 0, -drop * .7)), o + side * a * .3 + out * .02 + Vector((0, 0, -drop))], 4); g.rod(p, .0020, 'stem', 3, False); k = 1; run = 0
        for q, r in zip(p[2:], p[3:]):
            run += (r - q).length
            if run > .046: run = 0; k = -k; g.leaf(r, side * k * rng.uniform(.6, 1) + out * rng.uniform(.2, .7) - Vector((0, 0, rng.uniform(.1, .7))), out + Vector((0, 0, .5)), rng.uniform(.045, .070), f'leaf_{int(rng.random() < .5)}', .42, False)
        g.leaf(p[-1], p[-1] - p[-3], out + Vector((0, 0, .3)), .05, 'leaf_1', .42, False)

def paper_lamp(g):
    """A tall column of paper on a small walnut foot. Its light is baked: two sources inside it, and the paper casts no shadow."""
    x, y = LAMP; M = at(x, y, 0, .3); g.turn(M, [(0, .0), (.150, 0), (.150, .018), (.142, .024), (0, .024)][1:], 'black', 24)
    for k in range(3): a = k * 2.094; g.rod([(.125 * math.cos(a), .125 * math.sin(a), .02), (.125 * math.cos(a), .125 * math.sin(a), .20)], .006, None, 5, False, M)
    r = lambda t: .150 + .010 * math.sin(t * math.pi) + (.0035 if round(t * 20) % 2 else 0); g.turn(M, [(r(i / 20), .19 + 1.30 * i / 20) for i in range(21)], 'lantern', 24); g.turn(M, [(.150, 1.49), (.128, 1.492), (.128, 1.47)], 'cream', 24)
    g.turn(M, [(.128, 1.46), (0, 1.46)], 'bulb', 12)
    g.rod(curve([(x + .08, y - .12, .012), (x + .16, y - .26, .006), (x + .10, y - .62, .006), (x + .05, FRONT + .03, .05), (x + .04, FRONT + .014, .26)], 4), .0032, 'black', 4); g.block(front(x + .04, .24, .012), (.07, .02, .07), 'cream', skip='k')
    for i, (z, k) in enumerate(((.62, .45), (1.12, .55))): near(light(f'L_paper_{i}', 'POINT', (x, y, z), LAMP_W * k, .13, WARM_PAPER), 1, .25)

# ------------------------------------------------------------------ past the coats
def corner_plant(g):
    x, y = -2.055, -3.665; M = at(x, y); g.turn(M, [(.130, 0), (.165, .06), (.185, .20), (.176, .33), (.182, .345), (.168, .345), (.160, .29), (0, .29)], 'basket', 18, wrap=2); g.turn(M, [(.163, .295), (0, .300)], 'soil', 12)
    for lean, h, turn, n in (((.02, .06), 1.62, 0, 17), ((.13, .03), 1.26, 2.0, 12), ((-.04, .13), 1.00, 4.2, 9)):
        p = curve([(x + lean[0] * .3, y + lean[1] * .3, .28), (x + lean[0] * .5, y + lean[1] * .5, h * .5), (x + lean[0] * 1.3, y + lean[1] * 1.3, h * .8), (x + lean[0] * 1.6, y + lean[1] * 1.6, h)], 5); g.rod(p, [.011 - .007 * i / (len(p) - 1) for i in range(len(p))], 'bark', 5, False)
        for i in range(n):
            t = .34 + .66 * i / (n - 1); q = p[0].lerp(p[-1], 0) if False else p[min(int(t * (len(p) - 1)), len(p) - 1)]; a = turn + i * 2.4; d = Vector((math.cos(a), math.sin(a), .45 + .5 * t)); l = rng.uniform(.21, .30) * (1.1 - .35 * t)
            d.x = max(d.x, -.55); d.y = max(d.y, -.45)                                                  # the walls keep it from growing further that way
            s = q + d.normalized() * .045; g.rod([q, s], .0035, 'stem', 3, False); g.leaf(s, d, Vector((0, 0, 1)) + d * -.2, l, f'leaf_{i % 3 == 0 and 1 or 0}', .27)

# ------------------------------------------------------------------ the wall with the logo
def speaker_boxes(g):
    M = logo(-2.985, 0, .235, .05); g.block(M @ at(0, 0, .035), (.560, .400, .720), 'tolex', bevel=.012, skip='b'); g.block(M @ at(0, -.200, .070), (.500, .012, .650), 'black', front='grille_0', skip='kb')
    for a in (-1, 1):
        for b in (-1, 1): g.turn(M @ at(a * .22, b * .14), [(.022, 0), (.026, .035)], 'black', 8)
        for z in (.035, .755): g.block(M @ at(a * .262, -.186, z - (.034 if z > .5 else 0)), (.046, .040, .036), 'chrome', skip='k')
        g.block(M @ at(a * .2805, 0, .50), (.006, .15, .055), 'black')
    N = logo(-2.955, .756, .205, -.09); g.block(N, (.470, .235, .390), 'tolex_red', bevel=.010, skip='b'); g.block(N @ at(0, -.1175, .026), (.415, .010, .262), 'black', front='grille_1', skip='kb'); g.block(N @ at(0, -.1175, .302), (.415, .010, .064), 'black', front='panel', skip='kb')
    g.rod(curve([(-.10, 0, .388), (-.085, 0, .412), (.085, 0, .412), (.10, 0, .388)], 3), .009, 'leather', 6, False, N)
    T = N @ at(-.055, .02, .428 - .036, .25); g.block(T, (.23, .16, .115), None, front='grille_2', bevel=.004); g.turn(N @ at(.150, .0, .392), [(.030, 0), (.034, .082), (.029, .082), (.028, .02), (0, .02)], 'white', 14)
    # a loose lead between the two boxes, and down to the floor
    g.rod(curve([N @ Vector((-.19, -.124, .334)), N @ Vector((-.225, -.20, .22)), N @ Vector((-.235, -.17, -.05)), M @ Vector((-.235, -.235, .40)), M @ Vector((-.20, -.25, .12)), M @ Vector((-.05, -.28, .008)), M @ Vector((.12, -.25, .007)), M @ Vector((.27, -.20, .008))], 4), .0042, 'black', 5)

def piano(g):
    """An electric piano on splayed legs. The lid is off to one side of its years: rubbed edges, a coffee ring, papers."""
    y, w, d, z = -1.930, 1.140, .520, .635; M = logo(y, z, .040 + d / 2); f = -d / 2
    g.block(M @ at(0, .0, 0), (w, d, .070), 'black', bevel=.006); g.block(M @ at(0, .120, .070), (w, d - .240, .105), 'tolex', bevel=.022, skip='b'); g.block(M @ at(0, -.0205 + .001, .072), (w - .05, .004, .062), 'steel', front='rail', skip='kbt')
    for s in (-1, 1): g.block(M @ at(s * (w / 2 - .020), f + .125, .069), (.040, .238, .052), 'black', bevel=.006, skip='bk')
    K = M @ at(0, f + .115, .070); k = w / 2 - .042; g.sheet(lambda u, v: K @ Vector(((u * 2 - 1) * k, -.098 + .200 * v, .026)), 'keys', 1, 1, (0, 0, 1)); g.block(K @ at(0, -.0995, 0), (2 * k, .004, .026), 'cream', skip='tbk')
    n = 43; kw = 2 * k / n                                                                      # the black keys stand up
    for i in range(n - 1):
        if i % 7 in (0, 1, 3, 4, 5): g.block(K @ at(-k + (i + 1) * kw, .042, .026), (.0115, .118, .011), 'black', skip='bk')
    for a in (-1, 1):
        for b in (-1, 1): g.rod([(a * (w / 2 - .10), b * (d / 2 - .09), 0), (a * (w / 2 - .035), b * (d / 2 - .035), -z)], [.0165, .0135], 'chrome', 8, True, M)
    g.rod([(-w / 2 + .066, d / 2 - .06, -.36), (w / 2 - .066, d / 2 - .06, -.36)], .007, 'chrome', 6, False, M); P = M @ at(.10, -.10, -z); g.block(P, (.085, .20, .022), 'chrome', bevel=.006, skip='b'); g.rod([(.10, .02, -z + .03), (.10, .10, -z + .22), (.10, .10, 0)], .006, 'chrome', 6, False, M)
    # on it: music leaning on the wall, a cover, headphones
    Z = .175; T = M @ at(.10, .205, Z, .03, -.24); g.sheet(lambda u, v: T @ Vector(((u - .5) * .245, -.004 * math.sin(u * 3), v * .325)), 'score', 3, 1, M.to_3x3() @ Vector((0, -1, .2)), 'paper'); T2 = M @ at(.335, .222, Z, -.05, -.20); sleeve(g, T2, 'cover_1', .305)
    g.sheet(lambda u, v: M @ at(-.10, .10, Z + .0015, .5) @ Vector(((u - .5) * .15, (v - .5) * .21, .002 * math.sin(u * 4))), 'note', 1, 1, (0, 0, 1))
    H = M @ at(.135, .085, Z + .021, .7); arc = [(.080 * math.cos(t), .095 * math.sin(t), .0) for t in [math.radians(q) for q in range(0, 181, 20)]]; g.rod(arc, .0075, 'black', 6, False, H)
    for s in (-1, 1): g.turn(H @ at(s * .080, -.018, 0, 0, 0, s * math.pi / 2), [(.036, -.016), (.040, -.004), (.038, .010), (.022, .016), (0, .016)], 'steel', 14); g.turn(H @ at(s * .080, -.018, 0, 0, 0, -s * math.pi / 2), [(.036, .014), (0, .015)], 'black', 14)
    g.rod(curve([M @ Vector((.16, .01, Z + .004)), M @ Vector((.05, -.005, Z + .004)), M @ Vector((-.03, -.012, Z - .012)), M @ Vector((-.06, -.030, .09)), M @ Vector((-.07, -.05, .06))][:3], 4), .0026, 'black', 4)
def dome_lamp(g):
    x, y = DOME; z = .635 + .175; M = at(x, y, z); g.turn(M, [(.062, 0), (.062, .010), (.020, .022), (.013, .05), (.012, .20), (.020, .215)], 'brass', 16)
    a = [i * math.pi / 2 / 7 for i in range(8)]; g.turn(M, [(.118 * math.cos(t), .185 + .098 * math.sin(t)) for t in a[:-1]] + [(0, .283)], 'dome', 22); g.turn(M, [(0, .275), *[(.112 * math.cos(t), .185 + .090 * math.sin(t)) for t in a[-2::-2]], (.118, .185)], 'bulb', 14)
    near(light('L_dome', 'POINT', (x, y, z + .165), DOME_W, .035, WARM_DOME), -1, .33); near(light('L_dome_up', 'POINT', (x + .01, y, z + .34), DOME_W * .30, .06, WARM_DOME), -1, .33)          # through the shade: the little that a thin one lets out upwards
    g.rod(curve([(x - .05, y - .03, z + .006), (x - .16, y - .05, z + .003), (LOGO + .020, y - .06, z - .06), (LOGO + .014, y - .04, .42), (LOGO + .016, y - .05, .30)], 4), .0026, 'black', 4)
def stool(g):
    M = at(-1.750, -1.945, 0); g.turn(M, [(.150, .455), (.165, .465), (.168, .485), (.158, .500), (0, .506)], 'leather', 20, cap='leather'); g.turn(M, [(0, .452), (.150, .455)][::-1][::-1], 'black', 20)
    for k in range(3): a = k * 2.094 + .5; g.rod([(.08 * math.cos(a), .08 * math.sin(a), .455), (.165 * math.cos(a), .165 * math.sin(a), 0)], [.013, .010], None, 6, True, M)
    g.rod([(.128 * math.cos(t), .128 * math.sin(t), .20) for t in [k * 2 * math.pi / 14 for k in range(15)]], .005, 'steel', 5, False, M)

def noticeboard(g):
    y, z, w, h = -1.940, 1.640, .860, .560; M = logo(y, z, 0, 0) @ at(ry=-.012); P = lambda a, b, n, r=0: M @ at(a, -n, b, 0, 0, r); want = Vector((1, 0, 0))
    g.sheet(lambda u, v: M @ Vector(((u - .5) * w, -.012, (v - .5) * h)), 'cork', 1, 1, want); f = .026
    for s in (-1, 1): g.block(M @ at(s * (w / 2 - f / 2), -.011, -h / 2), (f, .022, h), None, skip='k'); g.block(M @ at(0, -.011, s * (h / 2 - f / 2) - f / 2), (w - 2 * f, .022, f), None, skip='klr')
    items = (('photo_0', -.255, .115, .210, .145, .05, 0), ('note', -.285, -.115, .105, .150, -.07, 1), ('postcard', -.110, -.135, .148, .104, .09, 0), ('receipt', .000, .085, .066, .170, -.03, 1), ('photo_1', .150, .080, .122, .150, -.06, 0), ('ticket', .115, -.120, .112, .058, .14, 1), ('note', .310, -.050, .100, .140, .04, 1), ('receipt', .215, -.165, .058, .130, .5, 1))
    for i, (t, a, b, pw, ph, r, curl) in enumerate(items):
        o = .0136 + .0009 * (i % 4); T = P(a, b, o, r); k = .016 if curl else .003
        g.sheet(lambda u, v: T @ Vector(((u - .5) * pw, -k * (1 - v) ** 2 - .004 * (u - .5) ** 2, (v - .5) * ph)), t, 2, 3 if curl else 1, want, 'paper' if curl else None, .0008); g.turn(T @ at(0, -.0008, ph / 2 - .010, 0, math.pi / 2), [(.0052, 0), (.0046, .005), (0, .0065)], ('red', 'brass', 'teal', 'white')[i % 4], 7)
    for a, b in ((-.03, -.225), (.36, -.215), (-.37, .235), (.02, .235)): g.turn(P(a, b, .012) @ at(rx=math.pi / 2), [(.0052, 0), (.0046, .005), (0, .0065)], 'brass', 7)       # pins that hold nothing any more

def build():
    parts = dict(umbrellas=umbrellas, hanging=hanging, bench=bench, guitar_case=guitar_case, shelf=leaning_shelf, paper_lamp=paper_lamp, plant=corner_plant, speaker_boxes=speaker_boxes, piano=piano, dome_lamp=dome_lamp, stool=stool, noticeboard=noticeboard)
    for n, make in parts.items():
        g = Kit()
        with stream('cw_' + n): make(g)
        o = g.make('cw_' + n, [props(), WALNUT], smooth=40)
        if n in ('paper_lamp', 'dome_lamp'): o.visible_shadow = False                  # their light is inside them
    print('[walls] tris', sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('cw_') for p in o.data.polygons), {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.name.startswith('cw_') and o.type == 'MESH'})
